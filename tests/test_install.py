import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import install
from package import build
from shared import stack_update as stack


class GuidedInstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name).resolve() / "skills"
        self.catalog = {}
        self.downloads = {}
        for slug in ("first", "second", "third"):
            buf = io.BytesIO()
            files = {"SKILL.md":b"Sample", "scripts/stack_update.py":b"# sample"}
            info = dict(name=slug, version="1.0.0", files={k:[stack.sha(v)] for k,v in files.items()})
            with zipfile.ZipFile(buf,"w") as archive:
                for key, value in files.items():
                    archive.writestr(slug + "/" + key,value)
                archive.writestr(slug + "/stack.json",json.dumps(info))
            url = stack.release_url(slug, "1.0.0")
            self.downloads[url] = buf.getvalue()
            self.catalog[slug] = dict(title=slug.title(), description="Example", version="1.0.0",
                                      url=url, sha256=stack.sha(buf.getvalue()))
        mock = patch.object(stack, "fetch", side_effect=lambda url, limit:self.downloads[url])
        self.fetch = mock.start()
        self.addCleanup(mock.stop)
        state = patch.object(stack, "state_folder", side_effect=lambda root:self.dest.parent/"state"/root.name)
        state.start()
        self.addCleanup(state.stop)

    def test_list_is_read_only(self):
        self.assertEqual(len(install.menu(self.catalog,self.dest)),3)
        self.assertFalse(self.dest.exists())
        self.fetch.assert_not_called()

    def test_select_subset_and_preserve_existing(self):
        result = install.install(self.catalog,["third","first","first"],self.dest)
        self.assertEqual([r["status"] for r in result],["installed","installed"])
        self.assertEqual(self.fetch.call_count,2)
        self.assertFalse((self.dest/"second").exists())
        custom = self.dest/"first/SKILL.md"
        custom.write_text("Local edits")
        (self.dest/"second").mkdir()
        result = install.install(self.catalog,["first","second"],self.dest)
        self.assertEqual([r["status"] for r in result],["up to date","occupied"])
        self.assertEqual(custom.read_text(),"Local edits")
        self.assertEqual(self.fetch.call_count,2)

    def set_version(self, slug, version):
        path = self.dest / slug / "stack.json"
        info = json.loads(path.read_bytes())
        info["version"] = version
        path.write_text(json.dumps(info))

    def test_explicit_update_preserves_preferences_and_supports_rollback(self):
        install.install(self.catalog, ["first","second","third"], self.dest)
        self.set_version("first","1.0.0-beta.9")
        self.set_version("second","1.0.1")
        self.fetch.reset_mock()
        self.catalog["first"]["notes"] = "New controls"
        rows = install.menu(self.catalog,self.dest)
        self.assertEqual([r["status"] for r in rows],["update available","newer than catalog","up to date"])
        self.assertEqual(rows[0]["installedVersion"],"1.0.0-beta.9")
        self.assertEqual(rows[0]["notes"],"New controls")
        self.assertFalse((self.dest.parent/"state").exists())
        self.assertEqual(install.install(self.catalog,["first"],self.dest)[0]["status"],"update available")
        self.fetch.assert_not_called()
        root = self.dest/"first"
        stack.run("mode","manual",root=root)
        results = install.install(self.catalog, list(self.catalog), self.dest, update=True)
        self.assertEqual([r["status"] for r in results],["updated","newer than catalog","up to date"])
        self.assertEqual(self.fetch.call_count,1)
        self.assertEqual(stack.run("status",root=root)["mode"],"manual")
        self.assertEqual(stack.metadata(root)["version"],"1.0.0")
        self.assertEqual(stack.run("rollback",root=root)["current"],"1.0.0-beta.9")

    def test_update_skips_unknown_missing_and_protects_local_edits(self):
        install.install(self.catalog, ["first","second"], self.dest)
        self.set_version("first","0.9.0")
        custom = self.dest/"first/SKILL.md"
        custom.write_text("Local edits")
        (self.dest/"second/stack.json").write_text("{}")
        self.fetch.reset_mock()
        results = install.install(self.catalog,list(self.catalog),self.dest,update=True)
        self.assertEqual([r["status"] for r in results],["failed","installed, version unknown","not installed"])
        self.assertEqual(custom.read_text(),"Local edits")
        self.assertFalse((self.dest/"third").exists())
        self.fetch.assert_not_called()

    def test_no_implicit_selection(self):
        for names in ([], ["first","../invalid"], ["all"]):
            with self.assertRaises(ValueError):
                install.install(self.catalog,names,self.dest)
        self.fetch.assert_not_called()

    def test_checksum_error(self):
        self.catalog["first"]["sha256"] = "0"*64
        result = install.install(self.catalog,["first"],self.dest)
        self.assertEqual(result[0]["status"],"failed")
        self.assertFalse((self.dest/"first").exists())

    def test_make_no_mistakes_release(self):
        slug = "make-no-mistakes"
        catalog = install.catalog()
        self.downloads[catalog[slug]["url"]] = build(slug).read_bytes()
        result, = install.install(catalog, [slug], self.dest)
        self.assertEqual(result["status"], "installed", result)
        folder = self.dest / slug
        stack.verify(folder, stack.metadata(folder))
        for key in ("SKILL.md", "agents/openai.yaml", "scripts/stack_update.py"):
            self.assertTrue((folder / key).is_file())
        self.assertFalse((self.dest / "game-dashboard").exists())

    def test_published_catalog(self):
        for slug,entry in install.catalog().items():
            folder = Path(install.__file__).parent/"skills"/slug
            self.assertEqual(stack.metadata(folder)["version"],entry["version"])
