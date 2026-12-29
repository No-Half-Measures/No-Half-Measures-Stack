"""Exercise launcher discovery without a browser or paid agent."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager

BOARD = Path(__file__).resolve().parents[1] / "skills/game-dashboard/scripts/board.py"


class LinkTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve() / "Game #1"
        self.project.mkdir()
        self.root = self.project / ".game-dashboard"
        self.env = dict(os.environ, NHMS_OFFLINE="1", LOCALAPPDATA=tmp.name)
        self.cli("init")
        self.cli("set", "jump", "--title", "Jump height")
        self.guid = json.loads(self.cli("get", "jump"))["item"]["guid"]
        self.suffix = "#task=" + self.guid

    def command(self, project):
        return [sys.executable, "-B", BOARD, "--project", project or self.project, "--game"]

    def cli(self, *args, project=None):
        return subprocess.check_output([*self.command(project), *args], env=self.env,
                                       text=True, timeout=12).strip()

    @contextmanager
    def launch(self, *args, project=None):
        process = subprocess.Popen([*self.command(project), "serve", "--no-browser", *args],
                                   env=self.env, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, text=True)
        try:
            address = process.stdout.readline().split()[0]
            self.assertTrue(address.startswith("http://127.0.0.1:"))
            yield address + "/"
        finally:
            process.terminate()
            process.wait(timeout=5)
            process.stdout.close()

    def test_task_links_follow_live_launcher(self):
        file_url = (self.root / "index.html").as_uri()
        self.assertEqual(self.cli("link"), file_url)
        with self.launch() as first:
            task = first + self.suffix
            self.assertEqual(self.cli("link"), first)
            self.assertEqual(self.cli("link", self.guid), task)
            self.assertEqual(self.cli("set", "jump", "--note", "Check landing"), task)
            self.assertEqual(json.loads(self.cli("get", file_url + self.suffix))["link"], task)
            listing = json.loads(self.cli("list"))
            self.assertEqual(listing["dashboard"], first)
            self.assertEqual(listing["links"]["jump"], task)
            with self.launch() as second:
                self.assertEqual(second, first)
                self.assertEqual(self.cli("link", "jump"), second + self.suffix)
            self.assertEqual(self.cli("link", "jump"), task)
        self.assertEqual(self.cli("link", task), file_url + self.suffix)
        self.assertNotIn(first, (self.root / "board.json").read_text(encoding="utf8"))
        with self.launch() as reopened:
            self.assertEqual(reopened, first)
            self.assertEqual(self.cli("link", "jump"), task)

    def test_saved_port_survives_conflict_and_clean_shutdown(self):
        with self.launch() as first:
            port = int(first.rstrip("/").rsplit(":",1)[1])
        for marker in self.root.glob("launcher-*.json"):
            marker.unlink()
        with socket.socket() as busy:
            busy.bind(("127.0.0.1", port))
            busy.listen()
            with self.launch() as temporary:
                self.assertNotEqual(first, temporary)
                self.assertEqual(self.cli("link", "jump"), temporary + self.suffix)
        with self.launch() as restored:
            self.assertEqual(first, restored)

    def test_adopt_previous_launcher_address_without_saved_preference(self):
        with self.launch() as first:
            port = int(first.rstrip("/").rsplit(":",1)[1])
        registry = self.project.parent / "NoHalfMeasuresStack/dashboard-ports/projects.json"
        registry.unlink()
        # Simulate a previous release that left only a launcher marker on disk.
        marker = next(self.root.glob("launcher-*.json"))
        with socket.socket() as probe:
            probe.bind(("127.0.0.1",0))
            old = probe.getsockname()[1]
        if old == port: self.skipTest("The OS chose the same port twice")
        record = json.loads(marker.read_bytes())
        record["port"] = old
        marker.write_text(json.dumps(record))
        with self.launch() as restored:
            self.assertEqual(restored, f"http://127.0.0.1:{old}/")

    def test_recover_old_port_and_keep_copy_separate(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1",0))
            old = probe.getsockname()[1]
        with self.launch("--port",str(old)) as first:
            self.assertEqual(first, f"http://127.0.0.1:{old}/")
            copy = self.project.parent / "Copy"
            shutil.copytree(self.project,copy)
        with self.launch(project=copy) as other:
            self.assertNotEqual(first,other)
            with self.launch() as restored:
                self.assertEqual(first,restored)

    def test_copied_project_and_malformed_marker(self):
        other = self.project.parent / "Copy"
        with self.launch():
            shutil.copytree(self.project, other)
            folder = other / ".game-dashboard"
            expected = (folder / "index.html").as_uri() + self.suffix
            self.assertEqual(self.cli("link", "jump", project=other), expected)
            marker = next(folder.glob("launcher-*.json"))
            marker.write_text("{")
            self.assertEqual(self.cli("link", "jump", project=other), expected)
