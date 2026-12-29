"""Exercise launcher discovery without a browser or paid agent."""
import json
import os
from pathlib import Path
import shutil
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
    def launch(self):
        process = subprocess.Popen([*self.command(None), "serve", "--no-browser"],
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
                self.assertEqual(self.cli("link", "jump"), second + self.suffix)
            self.assertEqual(self.cli("link", "jump"), task)
        self.assertEqual(self.cli("link", task), file_url + self.suffix)
        self.assertNotIn(first, (self.root / "board.json").read_text(encoding="utf8"))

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
