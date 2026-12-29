import io
import json
import os
import shutil
import package
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from package import ROOT, build
from shared import stack_update as updater


class UpdateTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.root = self.home / "game-dashboard"
        self.raw = build().read_bytes()
        with zipfile.ZipFile(io.BytesIO(self.raw)) as archive:
            archive.extractall(self.home)
        info = updater.metadata(self.root)
        self.latest = info["version"]
        self.old = "0.0.1"
        info["version"] = self.old
        (self.root / "stack.json").write_text(json.dumps(info))
        self.entry = dict(version=self.latest, notes="Changes", sha256=updater.sha(self.raw),
                          url=updater.release_url("game-dashboard", self.latest))
        self.contacts = []
        self.start(patch.object(updater, "state_folder", return_value=self.home / "state"))
        self.start(patch.dict(os.environ, {"NHMS_OFFLINE":"0"}))
        self.start(patch.object(updater, "fetch", side_effect=self.fetch))

    def start(self, mock):
        mock.start()
        self.addCleanup(mock.stop)

    def fetch(self, url, limit):
        self.contacts.append(url)
        if url == updater.MANIFEST:
            return json.dumps({"skills":{"game-dashboard": self.entry}}).encode()
        self.assertEqual(url, self.entry["url"])
        return self.raw

    def call(self, *args):
        return updater.run(*args, root=self.root)

    def test_notify_daily_manual_and_later(self):
        with patch.object(updater.time, "time", return_value=100000):
            self.assertTrue(self.call()["notify"])
            self.assertFalse(self.call("later")["notify"])
            self.assertFalse(self.call()["notify"])
            self.assertEqual(self.contacts, [updater.MANIFEST])
        with patch.object(updater.time, "time", return_value=186401):
            self.assertTrue(self.call()["notify"])
            self.call("mode","manual")
        self.assertFalse(self.call()["notify"])
        self.assertEqual(len(self.contacts), 2)
        self.assertEqual(self.call("check")["current"], self.old)
        self.assertEqual(len(self.contacts), 3)

    def test_install_and_offline_restore(self):
        result = self.call("install")
        self.assertEqual(result["current"], self.latest, result)
        self.assertTrue(result["backup"])
        with patch.object(updater, "fetch", side_effect=OSError("offline")):
            restored = self.call("rollback")
            self.assertEqual(restored["mode"], "manual")
            self.assertEqual(updater.metadata(self.root)["version"], self.old)
            self.assertTrue(self.call("check")["error"])

    def test_automatic(self):
        self.call("mode","automatic")
        with patch.dict(os.environ, {"NHMS_OFFLINE":"1"}):
            self.assertEqual(self.call()["current"], self.old)
            self.assertFalse(self.contacts)
        self.assertEqual(self.call()["current"], self.latest)
        self.call()
        self.assertEqual(len(self.contacts), 2)

    def test_keep_local_edits(self):
        custom = self.root / "SKILL.md"
        custom.write_text("My instructions")
        self.assertTrue(self.call("install")["error"])
        self.assertEqual(custom.read_text(), "My instructions")

    def test_reject_mismatch_and_traversal(self):
        self.entry["sha256"] = "0" * 64
        self.assertTrue(self.call("install")["error"])
        raw = io.BytesIO()
        with zipfile.ZipFile(raw,"w") as z:
            z.writestr("game-dashboard/../outside", "x")
        self.raw = raw.getvalue()
        self.entry["sha256"] = updater.sha(self.raw)
        self.assertTrue(self.call("install")["error"])
        self.assertEqual(updater.metadata(self.root)["version"], self.old)
        self.assertFalse((self.home / "outside").exists())

    def test_failure_during_swap(self):
        rename = Path.rename
        def fail(stage, dest):
            if stage.name == "new":
                raise OSError("simulated rename failure")
            return rename(stage, dest)
        with patch.object(Path, "rename", fail):
            self.assertTrue(self.call("install")["error"])
        updater.verify(self.root, updater.metadata(self.root))
        self.assertEqual(updater.metadata(self.root)["version"], self.old)

    def test_source_and_release_match(self):
        skill = ROOT / "skills/game-dashboard"
        updater.verify(skill, updater.metadata(skill))
        self.assertEqual((skill / "scripts/stack_update.py").read_bytes().replace(b"\r\n",b"\n"),
                         Path(updater.__file__).read_bytes().replace(b"\r\n",b"\n"))
        self.assertGreater(updater.version("1.0.0"),updater.version("1.0.0-beta.99"))
        self.assertGreater(updater.version("1.0.0-beta.10"),updater.version("1.0.0-beta.9"))

    def test_independent_second_skill(self):
        repo = self.home / "sample"
        skill = repo / "skills/example-tool"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("Example")
        (skill / "README.md").write_text("Install")
        shutil.copytree(ROOT / "shared", repo / "shared")
        shutil.copyfile(ROOT / "LICENSE", repo / "LICENSE")
        shutil.copyfile(ROOT / "manifest.json", repo / "manifest.json")
        spec = dict(title="Example", description="Test a second skill.", version="1.0.0",
                    notes="Initial", files=["SKILL.md"])
        with patch.object(package, "ROOT", repo), patch.dict(package.SKILLS, {"example-tool":spec}):
            archive = build("example-tool",publish=True)
        feed = json.loads((repo / "manifest.json").read_bytes())["skills"]
        self.assertIn("game-dashboard", feed)
        self.assertEqual(feed["example-tool"]["sha256"],updater.sha(archive.read_bytes()))
        updater.unpack(archive.read_bytes(), self.home / "stage", "example-tool", "1.0.0")
        self.assertEqual(updater.metadata(self.root)["version"], self.old)
