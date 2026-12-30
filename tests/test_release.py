"""Exercise the extracted distribution with Python and Git, without launching an agent."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from package import build


class ReleaseTest(unittest.TestCase):
    def test_install_and_git_privacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with zipfile.ZipFile(build()) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(len(archive.namelist()), 16)
                archive.extractall(folder)
            skill = folder / "game-dashboard"
            instructions = (skill / "SKILL.md").read_text(encoding="utf8")
            for guide in ("themes", "video", "agent-sessions"):
                path = f"references/{guide}.md"
                self.assertIn(f"({path})", instructions)
                self.assertTrue((skill / path).read_text(encoding="utf8").strip())
            readme = (skill / "README.md").read_text(encoding="utf8")
            self.assertNotIn("docs/", readme)
            self.assertIn("(SKILL.md)", readme)
            script = skill / "scripts" / "board.py"
            project = folder / "My Game"
            project.mkdir()
            root = project / ".game-dashboard"

            def run(*args):
                import os
                return subprocess.check_output(args, cwd=project, text=True,
                    env=dict(os.environ, LOCALAPPDATA=str(folder / "state"))).strip()

            def board(*args):
                return run(sys.executable, "-B", script, *args)

            run("git", "init", "-q")
            run(sys.executable, "-B", skill / "scripts/stack_update.py", "mode", "manual")
            self.assertFalse(json.loads(board("mode"))["enabled"])
            self.assertFalse(root.exists())
            (project / "project.godot").touch()
            (project / ".gitignore").write_bytes(b"private/\n")
            board("init", "--name", "Test game")
            board("set", "jump", "--title", "Jump height")
            board("ask", "jump", "Test a jump")
            board("feedback", "jump", "Still low")
            self.assertIn("Still low", board("get", "jump"))
            media = Path(__file__).resolve().parents[1] / "examples" / "drift-ridge"
            for name in ("morning", "dusk"):
                board("shot", media / (name + ".png"), "--item", "jump", "--caption", name)
            def shots():
                return json.loads(board("get", "jump"))["shots"]
            after, before = shots()
            self.assertNotIn("before", after)
            pair = ("compare", before["src"], after["src"])
            board(*pair)
            self.assertEqual(shots()[0]["before"], before["src"])
            board("shot", media / "morning.png", "--caption", "Unrelated")
            other = json.loads(board("list"))["recent"][0]
            for src in (other["src"], after["src"], "screenshots/missing.png"):
                result = subprocess.run([sys.executable, "-B", script, "compare", after["src"], src],
                                        cwd=project, capture_output=True)
                self.assertNotEqual(result.returncode, 0)
            board(*pair, "--remove")
            self.assertEqual(shots(), [after, before])
            self.assertNotIn("/*STUDIO_JS*/", (root / "index.html").read_text(encoding="utf8"))
            self.assertEqual((project / ".gitignore").read_bytes(), b"private/\n")
            ignore = root / ".gitignore"
            self.assertEqual(ignore.read_bytes().splitlines()[-1], b"*")
            ignore.write_bytes(b"# Existing rule\r\n!board.json")
            board("render")
            updated = ignore.read_bytes()
            self.assertTrue(updated.startswith(b"# Existing rule\r\n!board.json"))
            board("render")
            self.assertEqual(ignore.read_bytes(), updated)
            for name in ("agent-sessions.sqlite", "agent-sessions.sqlite-wal", "screenshots/frame.png",
                         "clips/moment.mp4", "request-test.json", "seen.json", "future/new.format"):
                path = root / name
                path.parent.mkdir(exist_ok=True)
                path.touch()
            run("git", "add", "--all")
            files = set(run("git", "ls-files").splitlines())
            self.assertEqual(files, {".gitignore", "project.godot"})
            run("git", "add", "-f", ".game-dashboard/board.json")
            board("render")
            self.assertIn(".game-dashboard/board.json", run("git", "ls-files"))

