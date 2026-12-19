"""回归验证，变更样例全部使用内存副本。"""

import io
import json
import unittest
import zipfile

import package


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.files = package.read_files()

    def change_json(self, key, transform):
        data = json.loads(self.files[key])
        transform(data)
        self.files[key] = json.dumps(data).encode()
        with self.assertRaises(ValueError):
            package.validate(self.files)

    def test_three_clients_one_skill(self):
        version = package.validate(self.files)
        with zipfile.ZipFile(io.BytesIO(package.build(self.files))) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(set(archive.namelist()), set(self.files))
            self.assertEqual(
                sum(p.endswith("/SKILL.md") for p in archive.namelist()), 1
            )
            for path, body in self.files.items():
                self.assertEqual(archive.read(path), body)
        self.assertEqual(
            package.build(self.files),
            package.build(dict(reversed(list(self.files.items())))),
        )
        self.assertTrue(version)

    def test_stale_manifest(self):
        self.change_json(
            package.CURSOR, lambda manifest: manifest.update(version="99.0.0")
        )

    def test_wrong_release(self):
        with self.assertRaises(ValueError):
            package.validate(self.files, "99.0.0")

    def test_external_source(self):
        self.change_json(
            ".claude-plugin/marketplace.json",
            lambda data: data["plugins"][0].update(source="../elsewhere"),
        )

    def test_forced_installation(self):
        self.change_json(
            ".agents/plugins/marketplace.json",
            lambda data: data["plugins"][0]["policy"].update(
                installation="REQUIRED"
            ),
        )

    def test_alternate_plugin_root(self):
        self.change_json(
            ".cursor-plugin/marketplace.json",
            lambda data: data.update(metadata={"pluginRoot": "../other"}),
        )

    def test_catalog_owner(self):
        self.change_json(
            ".claude-plugin/marketplace.json",
            lambda data: data.pop("owner"),
        )

    def test_inline_hooks(self):
        self.change_json(package.CLAUDE, lambda data: data.update(hooks={}))

    def test_extra_file(self):
        self.files[package.ROOT + "/.mcp.json"] = b"{}"
        with self.assertRaises(ValueError):
            package.validate(self.files)

    def test_missing_reference(self):
        self.files.pop(package.SKILL + "/references/review.md")
        with self.assertRaises(ValueError):
            package.validate(self.files)

    def test_reference_escape(self):
        self.files[package.ENTRY] += b"\n[extra](../../outside.md)"
        with self.assertRaises(ValueError):
            package.validate(self.files)

    def test_inconsistent_name(self):
        self.files[package.ENTRY] = self.files[package.ENTRY].replace(
            b"name: unifyx-flow", b"name: other"
        )
        with self.assertRaises(ValueError):
            package.validate(self.files)
