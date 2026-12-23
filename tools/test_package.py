"""Only the reviewed index, provenance and company license may ship."""

import io
import tomllib
import unittest
import zipfile
from pathlib import Path

import package


class DistributionTest(unittest.TestCase):
    def test_release_contains_only_an_index_of_pinned_sources(self):
        self.assertTrue(hasattr(package, "index_files"), "缺少工作流索引构建")
        files = package.index_files()
        data = package.build(files)
        self.assertEqual(data, package.build(dict(reversed(list(files.items())))))
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(
                set(archive.namelist()), {"README.md", "registry.toml", "LICENSE"}
            )
            index = archive.read("README.md").decode()
            self.assertRegex(
                index, r"github.com/cursor/plugins/blob/[a-f0-9]{40}/pstack/"
            )
            version = tomllib.loads(archive.read("registry.toml").decode())["version"]
            for stage in ("intake", "planning", "delivery"):
                self.assertIn(
                    "https://github.com/Unifyx-Technology/unifyx-plugins/"
                    f"blob/v{version}/plugins/unifyx_plugins/unifyx-delivery/{stage}.md",
                    index,
                )
            self.assertNotIn("/blob/main/", index)
            self.assertNotIn(str(Path.home()), index)

    def test_cannot_bundle_external_or_private_files(self):
        for name in ("plugins/cursor_plugins/raw.md", ".env", "hooks.json", "../stray"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                package.build({name: b"data"})
