import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import install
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
        self.assertEqual([r["status"] for r in result],["already installed","occupied"])
        self.assertEqual(custom.read_text(),"Local edits")
        self.assertEqual(self.fetch.call_count,2)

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

    def test_published_catalog(self):
        for slug,entry in install.catalog().items():
            folder = Path(install.__file__).parent/"skills"/slug
            self.assertEqual(stack.metadata(folder)["version"],entry["version"])
