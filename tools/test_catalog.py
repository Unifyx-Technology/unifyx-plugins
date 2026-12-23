"""Run the selection CLI in a fresh project. No client is installed."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).with_name("catalog.py").resolve()
TEAM = '[plugins]\nprofiles = ["base", "engineering"]\n'
BASE = {"pstack", "cursor-team-kit", "agent-compatibility", "unifyx-delivery"}


class SelectionTests(unittest.TestCase):
    def setUp(self):
        path = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(path).resolve()
        subprocess.run(["git", "init", "-q", path], check=True)
        self.config = self.root / "unifyx.toml"
        self.config.write_text(TEAM)
        self.personal = self.root / ".git/unifyx-workflows.json"

    def cli(self, *args, success=True):
        self.assertTrue(CLI.is_file(), "工作流目录入口缺失")
        result = subprocess.run(
            [sys.executable, "-B", str(CLI), *args, "--project", "."],
            cwd=self.root,
            text=True,
            capture_output=True,
            stdin=subprocess.DEVNULL,
        )
        if success:
            self.assertEqual(0, result.returncode, result.stderr)
        else:
            self.assertNotEqual(0, result.returncode)
            self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def selected(self):
        return set(json.loads(self.cli("plan", "--json"))["selected"])

    def test_default_plan_references_original_documents(self):
        self.assertEqual(BASE, self.selected())
        plan = self.cli("plan")
        self.assertIn("sources/cursor-plugins/pstack/skills/poteto-mode/", plan)
        self.assertIn("bug-fix.md", plan)
        self.assertNotIn("orchestrate", plan)
        self.assertEqual(plan, self.cli("select"))
        self.assertFalse(self.personal.exists())

    def test_project_and_personal_choices_are_separate(self):
        self.config.write_text(TEAM + 'include = ["thermos"]\n')
        before = self.config.read_bytes()
        self.cli("select", "--enable", "teaching", "--disable", "pstack")
        self.assertEqual(self.selected(), (BASE - {"pstack"}) | {"thermos", "teaching"})
        self.assertTrue(self.personal.is_file())
        self.cli("restore")
        self.assertEqual(BASE | {"thermos"}, self.selected())
        self.assertEqual(self.config.read_bytes(), before)

    def test_delivery_remains_when_all_upstream_defaults_are_disabled(self):
        for name in ("pstack", "cursor-team-kit", "agent-compatibility"):
            self.cli("select", "--disable", name)
        self.assertEqual(self.selected(), {"unifyx-delivery"})
        before = self.personal.read_bytes()
        self.cli("select", "--disable", "unifyx-delivery", success=False)
        self.assertEqual(self.personal.read_bytes(), before)

    def test_unknown_restricted_and_conflicting_choices_do_not_write(self):
        for args in [
            ["--enable", "continual-learning"],
            ["--enable", "orchestrate"],
            ["--enable", "../file"],
            ["--enable", "thermos", "--disable", "thermos"],
        ]:
            with self.subTest(args=args):
                self.cli("select", *args, success=False)
                self.assertFalse(self.personal.exists())

    def test_invalid_team_policies_are_rejected(self):
        for data in [
            "",
            '[plugins]\nprofiles = ["base"]',
            TEAM + 'include = ["missing"]',
            TEAM + 'include = ["orchestrate"]',
            TEAM + 'include = "thermos"',
            TEAM + 'enabled = ["pstack"]',
        ]:
            with self.subTest(data=data):
                self.config.write_text(data)
                self.cli("check", success=False)

    def test_ci_ignores_private_data_and_restore_recovers(self):
        self.personal.write_text("not JSON")
        self.cli("check")
        self.cli("plan", success=False)
        self.cli("restore")
        self.assertEqual(self.selected(), BASE)

    def test_symlink_preference_is_never_written(self):
        other = self.root / "untouched"
        other.write_text("{}")
        self.personal.symlink_to(other)
        self.cli("select", "--enable", "thermos", success=False)
        self.cli("restore", success=False)
        self.assertEqual(other.read_text(), "{}")
