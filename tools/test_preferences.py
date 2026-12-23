"""Test preference ownership and the interactive boundary on real Git trees."""

import json
import os
import pty
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

CLI = Path(__file__).with_name("catalog.py").resolve()
PREF = "unifyx-workflows.json"


class PreferenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "PATH": os.environ["PATH"],
                    "HOME": str(self.tmp),
                    "TMPDIR": str(self.tmp),
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_ALLOW_PROTOCOL": "file",
                },
                clear=True,
            )
        )
        self.project = self.tmp / "project"
        self.git("init", "-q", str(self.project))
        (self.project / "unifyx.toml").write_text(
            '[plugins]\nprofiles = ["base", "engineering"]\n'
        )
        self.prefs = self.project / ".git" / PREF

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.tmp, text=True, capture_output=True, check=True
        ).stdout.strip()

    def cli(self, root, *args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE):
        return subprocess.run(
            [sys.executable, "-B", str(CLI), *args, "--project", "."],
            cwd=root,
            stdin=stdin,
            stdout=stdout,
            stderr=subprocess.PIPE,
            text=True,
            timeout=20,
        )

    def test_foreign_gitfile_cannot_reset_someone_elses_selection(self):
        self.prefs.write_text('{"enable":["teaching"]}')
        other = self.tmp / "other"
        other.mkdir()
        (other / ".git").write_text(f"gitdir: {self.project / '.git'}\n")
        (other / "unifyx.toml").write_text((self.project / "unifyx.toml").read_text())
        result = self.cli(other, "restore")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.prefs.read_text(), '{"enable":["teaching"]}')

    def test_worktree_and_submodule_use_their_own_metadata(self):
        self.git("-C", self.project, "add", "unifyx.toml")
        self.git(
            "-C",
            self.project,
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-qm",
            "Template",
        )
        linked = self.tmp / "linked"
        self.git("-C", self.project, "worktree", "add", "-q", "--detach", linked)
        result = self.cli(linked, "select", "--enable", "teaching")
        self.assertEqual(result.returncode, 0, result.stderr)
        metadata = Path(self.git("-C", linked, "rev-parse", "--absolute-git-dir"))
        self.assertEqual(
            json.loads((metadata / PREF).read_text())["enable"], ["teaching"]
        )
        self.assertFalse(self.prefs.exists())
        self.git("-C", self.project, "submodule", "add", "-q", self.project, "nested")
        result = self.cli(self.project / "nested", "plan", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("pstack", json.loads(result.stdout)["selected"])

    def test_json_and_redirected_select_do_not_consume_interactive_choices(self):
        def drain(master):
            try:
                while os.read(master, 4096):
                    pass
            except OSError:
                pass  # Linux signals EOF on the PTY master with EIO.

        for flags, redirected in [(("--json",), False), ((), True), ((), False)]:
            with self.subTest(flags=flags, redirected=redirected):
                master, slave = pty.openpty()
                self.addCleanup(os.close, master)
                os.write(master, b"s\n")
                with ThreadPoolExecutor(1) as executor:
                    executor.submit(drain, master)
                    try:
                        result = self.cli(
                            self.project,
                            "select",
                            *flags,
                            stdin=slave,
                            stdout=subprocess.PIPE if redirected else slave,
                        )
                    finally:
                        os.close(slave)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.prefs.exists(), not flags and not redirected)
