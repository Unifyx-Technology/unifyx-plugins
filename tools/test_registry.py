"""Check trusted paths, policy inheritance and first-party extensions."""

import tempfile
import unittest
from pathlib import Path

import catalog

SAMPLE = """version = "2.0.0"
[profiles]
base = ["demo"]
engineering = ["demo"]
[entries.demo]
origin = "unifyx"
policy = "required"
about = "Company reference"
paths = ["guide.md"]
"""


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.index = self.root / "registry.toml"
        self.index.write_text(SAMPLE)
        self.item = self.root / "plugins/unifyx_plugins/demo"
        self.item.mkdir(parents=True)
        (self.item / "guide.md").write_text("# Demo")

    def test_company_reference_is_available_offline(self):
        registry = catalog.read_registry(self.root, False)
        self.assertEqual(
            registry["entries"]["demo"]["paths"], ["plugins/unifyx_plugins/demo/guide.md"]
        )
        required, selected = catalog.resolve(
            registry, {"profiles": ["base", "engineering"]}
        )
        self.assertEqual(required, {"demo"})
        self.assertEqual(required, selected)

    def test_project_delivery_stages_resolve_locally_without_cursor(self):
        registry = catalog.read_registry(catalog.ROOT, False)
        required, _ = catalog.resolve(
            registry, {"profiles": ["base", "engineering"]}
        )
        self.assertIn("unifyx-delivery", required)
        self.assertEqual(
            registry["entries"]["unifyx-delivery"]["paths"],
            [
                "plugins/unifyx_plugins/unifyx-delivery/intake.md",
                "plugins/unifyx_plugins/unifyx-delivery/planning.md",
                "plugins/unifyx_plugins/unifyx-delivery/delivery.md",
            ],
        )

    def test_disallow_non_document_paths_and_policy_mistakes(self):
        for path in (
            "../private.md",
            "hooks/run.sh",
            "foo//file.md",
            "/abs.md",
            "a\\\\b.md",
        ):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.index.write_text(
                    SAMPLE.replace("guide.md", path).replace("unifyx", "cursor")
                )
                catalog.read_registry(self.root, False)
        for policy in ("restricted", "blocked", "invalid"):
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                self.index.write_text(SAMPLE.replace("required", policy))
                catalog.read_registry(self.root, False)

    def test_provider_is_reviewed_and_cannot_fall_back_to_another(self):
        self.index.write_text(SAMPLE.replace("unifyx", "unknown"))
        with self.assertRaises(ValueError):
            catalog.read_registry(self.root, False)
        self.index.write_text(SAMPLE.replace("unifyx", "cursor"))
        registry = catalog.read_registry(self.root, False)
        self.assertEqual(
            registry["entries"]["demo"]["paths"], ["plugins/cursor_plugins/demo/guide.md"]
        )
        with self.assertRaises(ValueError):
            catalog.read_registry(self.root, True)

    def test_source_absent_is_distinct_from_missing_document(self):
        self.index.write_text(SAMPLE.replace("unifyx", "cursor"))
        catalog.read_registry(self.root, False)
        with self.assertRaises(ValueError):
            catalog.read_registry(self.root, True)

    def test_path_cannot_follow_directory_link(self):
        (self.item / "link").symlink_to(self.item, target_is_directory=True)
        self.index.write_text(SAMPLE.replace("guide.md", "link/guide.md"))
        with self.assertRaises(ValueError):
            catalog.read_registry(self.root, False)

    def test_no_hooks_or_shell_fields_in_registry(self):
        self.index.write_text(SAMPLE + 'command = "launch"\n')
        with self.assertRaises(ValueError):
            catalog.read_registry(self.root, False)
