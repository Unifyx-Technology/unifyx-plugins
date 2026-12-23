"""Exercise nested source checkouts using only isolated local repositories."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import source


def git(root, *args):
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


class SourceTest(unittest.TestCase):
    def setUp(self):
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "PATH": os.environ["PATH"],
                    "HOME": str(tmp),
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_ALLOW_PROTOCOL": "file",
                    "GIT_AUTHOR_NAME": "Test",
                    "GIT_AUTHOR_EMAIL": "git@example.invalid",
                    "GIT_COMMITTER_NAME": "Test",
                    "GIT_COMMITTER_EMAIL": "git@example.invalid",
                },
                clear=True,
            )
        )
        self.upstream = tmp / "fixtures"
        self.enterContext(patch.object(source, "URL", self.upstream.as_uri()))
        self.root = tmp / "catalog"
        self.path = "plugins/cursor_plugins"
        for root in (self.upstream, self.root):
            git(tmp, "init", "-b", "main", str(root))
        self.first = self.commit(self.upstream, "first")
        self.latest = self.commit(self.upstream, "second")
        (self.root / ".gitmodules").write_text(
            '[submodule "cursor-plugins"]\n'
            f"    path = {self.path}\n    url = {self.upstream.as_uri()}\n"
            "    shallow = true\n"
        )
        git(self.root, "add", ".gitmodules")
        self.pin(self.first)
        git(self.root, "commit", "-m", "Catalog")
        self.checkout = self.root / self.path

    def commit(self, root, value):
        (root / "README.md").write_text(value)
        git(root, "add", "README.md")
        git(root, "commit", "-m", value)
        return git(root, "rev-parse", "HEAD")

    def pin(self, sha):
        git(
            self.root,
            "update-index",
            "--add",
            "--cacheinfo",
            f"160000,{sha},{self.path}",
        )

    def test_nested_pin_initialization_and_update(self):
        project = self.root.parent / "project"
        git(self.root.parent, "init", "-b", "main", str(project))
        git(project, "submodule", "add", str(self.root), "plugins/catalog")
        self.root = project / "plugins/catalog"
        self.checkout = self.root / self.path
        self.assertEqual(source.pin(self.root), self.first)
        self.assertFalse(source.ready(self.root))
        source.fetch(self.root)
        self.assertTrue(source.ready(self.root))
        self.assertEqual((self.checkout / "README.md").read_text(), "first")
        self.assertFalse(git(self.root, "status", "--porcelain"))
        self.pin(self.latest)
        with self.assertRaises(ValueError):
            source.ready(self.root)
        source.fetch(self.root)
        source.fetch(self.root)
        self.assertEqual(git(self.checkout, "rev-parse", "HEAD"), self.latest)

    def test_linked_worktree_and_detached_shallow_pin(self):
        work = self.root.parent / "other"
        git(self.root, "worktree", "add", "--detach", str(work))
        self.root = work
        checkout = work / self.path
        git(work, "submodule", "update", "--init", "--checkout", "--", self.path)
        self.assertEqual(git(checkout, "rev-parse", "--is-shallow-repository"), "true")
        self.assertEqual(git(checkout, "rev-parse", "HEAD"), self.first)
        self.assertEqual(git(checkout, "branch", "--show-current"), "")
        self.assertEqual(git(checkout, "branch", "-r", "--contains", "HEAD"), "")
        self.pin(self.latest)
        git(work, "commit", "-m", "Update upstream pin")
        source.fetch(work)
        self.assertTrue(source.ready(work))
        self.assertEqual(git(checkout, "rev-parse", "HEAD"), self.latest)
        git(work, "checkout", "--detach", "HEAD~")
        source.fetch(work)
        self.assertEqual(git(checkout, "rev-parse", "HEAD"), self.first)

    def test_reject_wrong_source_and_overrides_before_fetch(self):
        name = "submodule.cursor-plugins.url"
        git(self.root, "config", name, "https://example.invalid/catalog")
        with self.assertRaises(ValueError):
            source.fetch(self.root)
        git(self.root, "config", "--unset", name)
        git(self.root, "config", "-f", ".gitmodules", name, "other")
        with self.assertRaises(ValueError):
            source.pin(self.root)
        self.assertFalse(self.checkout.exists())

    def test_reject_duplicate_or_parent_module(self):
        for path in ("plugins", self.path):
            with self.subTest(path=path):
                git(self.root, "config", "-f", ".gitmodules", "submodule.extra.path", path)
                with self.assertRaises(ValueError):
                    source.pin(self.root)
        self.assertFalse(self.checkout.exists())

    def test_reject_missing_pin_and_symlink(self):
        git(
            self.root,
            "update-index",
            "--cacheinfo",
            "100644," + git(self.root, "rev-parse", ":.gitmodules") + "," + self.path,
        )
        with self.assertRaises(ValueError):
            source.pin(self.root)
        self.pin(self.first)
        self.checkout.parent.symlink_to(self.upstream)
        with self.assertRaises(ValueError):
            source.fetch(self.root)

    def test_existing_directory_is_preserved(self):
        self.checkout.mkdir(parents=True)
        note = self.checkout / "local.md"
        note.write_text("draft")
        with self.assertRaises(ValueError):
            source.fetch(self.root)
        self.assertEqual(note.read_text(), "draft")
        self.assertFalse((self.checkout / ".git").exists())

    def test_reject_foreign_remote_and_modified_checkout(self):
        source.fetch(self.root)
        git(self.checkout, "remote", "set-url", "origin", "foreign")
        with self.assertRaises(ValueError):
            source.ready(self.root)
        git(self.checkout, "remote", "set-url", "origin", self.upstream.as_uri())
        self.pin(self.latest)
        draft = self.checkout / "README.md"
        draft.write_text("draft")
        with self.assertRaises(ValueError):
            source.fetch(self.root)
        self.assertEqual(draft.read_text(), "draft")

    def test_reject_unpublished_commit(self):
        source.fetch(self.root)
        local = self.commit(self.checkout, "private")
        with self.assertRaises(ValueError):
            source.fetch(self.root)
        self.assertEqual(git(self.checkout, "rev-parse", "HEAD"), local)
