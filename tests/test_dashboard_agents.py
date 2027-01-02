"""Run the dashboard worker against offline CLI fixtures. No provider credentials needed."""
import hashlib
import os
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "skills/game-dashboard/scripts/agents.py"
spec = importlib.util.spec_from_file_location("dashboard_agents", MODULE)
agents = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agents)

FAKE = r"""
import sys, json
from pathlib import Path
args = sys.argv[1:]
sid = 'aaaabbbb-2222-4333-8444-555566667777'
resume = '--resume' in args
if resume:
    assert args[args.index('--resume')+1] == sid
assert not any(x in args for x in ('--force','--yolo','--trust','--continue'))
answer = 'Fixed.' if resume else 'DASHBOARD_QUESTION: Which route?\nDASHBOARD_OPTION: Left'
if '--prompt-file' in args:
    assert 'streaming-json' in args
    path = Path(args[args.index('--prompt-file')+1])
    Path('prompt-path').write_text(str(path))
    prompt = path.read_text(encoding='utf8')
    events = [dict(type='thought',data='ignore'),dict(type='text',data=answer[:9]),
              dict(type='text',data=answer[9:]), dict(type='end',stopReason='end_turn',sessionId=sid)]
else:
    assert '--print' in args and 'stream-json' in args
    prompt = sys.stdin.buffer.read().decode('utf8')
    events = [dict(type='system',session_id=sid),dict(type='result',subtype='success',result=answer)]
assert 'task-guid' in prompt and ('Left & right' if resume else 'Choose a path') in prompt
assert not any('Left & right' in arg or 'Choose a path' in arg for arg in args)
for event in events:
    print(json.dumps(event))
"""


class AgentTest(unittest.TestCase):
    def test_installed_agent_detection(self):
        with patch.object(sys, "path", [str(MODULE.parent), *sys.path]):
            import board
        with patch.object(board.agents, "locate", return_value=None) as locate, \
             patch.object(board.t3bridge, "find_cli", return_value=None) as cli, \
             patch.object(board.t3bridge, "desktop_found", return_value=False) as desktop, \
             patch.object(subprocess, "Popen") as start:
            self.assertEqual(board.detected_agents(MODULE.parent), "")
            desktop.return_value = True
            self.assertEqual(board.detected_agents(MODULE.parent), "t3")
            desktop.return_value = False
            cli.return_value = Path("t3")
            locate.side_effect = lambda root, key: key == "grok"
            self.assertEqual(board.detected_agents(MODULE.parent), "grok,t3")
            start.assert_not_called()

    def test_external_session_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            project = home / "My Game"
            project.mkdir()
            sid = "aaaabbbb-2222-4333-8444-555566667777"
            key = hashlib.md5(str(project).encode(), usedforsecurity=False).hexdigest()
            store = home / "chats" / key / sid / "store.db"
            store.parent.mkdir(parents=True)
            store.write_bytes(b"chat")
            summary = home / "sessions" / "encoded" / sid / "summary.json"
            summary.parent.mkdir(parents=True)
            summary.write_text(json.dumps({"info":{"cwd":str(project),"id":sid}}))
            env = {k:v for k,v in os.environ.items() if k not in (*agents.SESSION_ENV.values(), "T3CODE_THREAD_ID")}
            env.update(CURSOR_CONFIG_DIR=temp, GROK_HOME=temp, NHMS_OFFLINE="1")
            for provider in ("cursor", "grok"):
                active = {**env, agents.SESSION_ENV[provider]:sid}
                with self.subTest(provider=provider), patch.dict(os.environ,active,clear=True):
                    self.assertEqual(agents.standalone(project),(provider,sid))
                    self.assertIsNone(agents.standalone(home))
                    self.assertIsNone(agents.standalone(project,provider+":unknown"))
                    os.environ["CODEX_THREAD_ID"]="ambiguous"
                    self.assertIsNone(agents.standalone(project))
                    del os.environ["CODEX_THREAD_ID"]
                    os.environ["T3CODE_THREAD_ID"]="nested"
                    self.assertIsNone(agents.standalone(project))
                def board(*args):
                    return subprocess.check_output([sys.executable,"-B",MODULE.with_name("board.py"),
                        "--project",project,"--game",*args],env=active)
                board("set",provider,"--title","Check jump")
                board("set",provider,"--status","active")
                runs = json.loads(board("get",provider))["sessions"]
                self.assertEqual([(r["provider"],r["session"]) for r in runs],[(provider,sid)])
            summary.write_text(json.dumps({"info":{"cwd":str(project),"id":"wrong"}}))
            with patch.dict(os.environ,env,clear=True):
                self.assertFalse(agents.belongs(project,"grok",sid))

    def test_cursor_and_grok_handoff(self):
        for provider in ("cursor", "grok"):
            with self.subTest(provider=provider), tempfile.TemporaryDirectory() as temp:
                project = Path(temp)
                root = project / ".game-dashboard"
                root.mkdir()
                (root / "board.json").write_text(json.dumps(dict(projectId="game", items={
                    "jump": dict(guid="task-guid", title="Choose a path")})))
                script = project / "fake.py"
                script.write_text(FAKE)
                popen = subprocess.Popen
                def fake_process(args, **kwargs):
                    return popen([sys.executable, "-I", str(script), *args[1:]], **kwargs)
                entry = dict(projectId="game", provider=provider, guid="task-guid")
                def request(action, **payload):
                    with patch.object(agents.subprocess, "Popen"):
                        return agents.request(root, dict(entry, action=action, **payload), "http://localhost/")
                with patch.object(agents, "locate", return_value=script):
                    run = request("start", previous=0)["run"]
                    for turn in (1, 2):
                        with patch.object(agents.subprocess, "Popen", side_effect=fake_process):
                            agents.work(root, run, "http://localhost/")
                        data = request("read", run=run)
                        if provider == "grok":
                            self.assertFalse(Path((project / "prompt-path").read_text()).exists())
                        if turn == 1:
                            self.assertEqual(data["phase"], "input")
                            self.assertEqual(data["messages"][-1]["text"], "Which route?")
                            self.assertEqual(data["messages"][-1]["options"], ["Left"])
                            request("reply", run=run, revision=data["revision"], answer="Left & right")
                        else:
                            self.assertEqual(data["phase"], "finished")
                            self.assertEqual(data["messages"][-1]["text"], "Fixed.")
                            self.assertEqual(agents.command(provider,data["session"],True),["--resume",data["session"]])

    def test_failure_and_session_checks(self):
        self.assertTrue(agents.extract("cursor", dict(type="result", is_error=True))[3])
        self.assertTrue(agents.extract("grok", dict(type="error",message="login"))[3])
        self.assertTrue(agents.extract("grok", dict(type="end",stopReason="cancelled"))[3])
        for provider in ("cursor","grok"):
            with self.assertRaises(ValueError):
                agents.command(provider, "--continue")
