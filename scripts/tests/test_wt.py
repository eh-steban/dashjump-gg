#!/usr/bin/env python3
"""Tests for `scripts/wt remove`. Usage: python3 scripts/tests/test_wt.py

Real git repositories; docker and sudo are stand-ins on PATH.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

WT = Path(__file__).resolve().parents[1] / "wt"


class Remove(unittest.TestCase):
    def setUp(self):
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base)
        fake = base / "bin"
        fake.mkdir()
        (fake / "docker").write_text("#!/bin/sh\nexit 0\n")
        (fake / "sudo").write_text('#!/bin/sh\nexec "$@"\n')
        for tool in fake.iterdir():
            tool.chmod(0o755)
        self.env = {
            "PATH": f"{fake}:{os.environ['PATH']}",
            "HOME": str(base),
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "protocol.file.allow",
            "GIT_CONFIG_VALUE_0": "always",
        }
        for who in ("AUTHOR", "COMMITTER"):
            self.env[f"GIT_{who}_NAME"] = "t"
            self.env[f"GIT_{who}_EMAIL"] = "t@t"
        self.repo, self.tree = base / "app", base / "app-x"
        seed = base / "seed"
        self.git(base, "init", "-qb", "main", "seed")
        self.git(seed, "commit", "-qm", "a", "--allow-empty")
        self.git(base, "clone", "-q", "--bare", "seed", "private.git")
        self.git(base, "init", "-qb", "main", "app")
        (self.repo / "scripts").mkdir()
        shutil.copy(WT, self.repo / "scripts/wt")
        self.git(self.repo, "submodule", "--quiet", "add",
                 str(base / "private.git"), "private")
        self.git(self.repo, "add", ".")
        self.git(self.repo, "commit", "-qm", "a")
        self.git(self.repo, "worktree", "add", "-q", self.tree, "-b", "feat/x")
        self.git(self.tree, "submodule", "--quiet", "update", "--init")
        self.git(self.tree / "private", "checkout", "-qb", "feat/x")

    def git(self, where, *args):
        subprocess.run(["git", *map(str, args)], cwd=where, env=self.env,
                       check=True, capture_output=True)

    def remove(self):
        return subprocess.run(
            [self.repo / "scripts/wt", "remove", "x"], env=self.env,
            check=False, capture_output=True, text=True,
        )

    def test_clean_worktree_is_removed(self):
        result = self.remove()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(self.tree.exists())

    def test_unpushed_private_commit_survives(self):
        private = self.tree / "private"
        self.git(private, "commit", "-qm", "finding", "--allow-empty")
        self.git(self.tree, "commit", "-qam", "pointer")
        result = self.remove()
        self.assertEqual(result.returncode, 1)
        self.assertIn("never pushed", result.stderr)
        self.assertTrue(private.exists())
        self.git(private, "push", "-q", "origin", "feat/x")
        self.assertEqual(self.remove().returncode, 0)

    def assert_kept(self):
        result = self.remove()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("Nothing was removed", result.stderr)
        self.assertTrue(self.tree.exists())

    def git_dir(self, tree):
        return Path(subprocess.run(
            ["git", "rev-parse", "--absolute-git-dir"], cwd=tree,
            env=self.env, check=True, capture_output=True, text=True,
        ).stdout.strip())

    def test_a_failing_check_stops_the_removal(self):
        for tree in (self.tree, self.tree / "private"):
            with self.subTest(tree=tree):
                index = self.git_dir(tree) / "index"
                good = index.read_bytes()
                index.write_bytes(b"broken")
                self.assert_kept()
                index.write_bytes(good)

    def test_a_missing_git_file_stops_the_removal(self):
        for tree in (self.tree / "private", self.tree):
            with self.subTest(tree=tree):
                link = tree / ".git"
                text = link.read_text()
                link.unlink()
                self.assert_kept()
                link.write_text(text)

    def test_uninitialised_private_with_old_commits_survives(self):
        private = self.tree / "private"
        self.git(private, "commit", "-qm", "finding", "--allow-empty")
        self.git(self.tree, "submodule", "deinit", "-f", "private")
        self.assert_kept()

    def test_never_initialised_private_is_removed(self):
        self.git(self.repo, "worktree", "add", "-q",
                 self.repo.parent / "app-y", "-b", "feat/y")
        result = subprocess.run(
            [self.repo / "scripts/wt", "remove", "y"], env=self.env,
            check=False, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_private_stash_survives(self):
        private = self.tree / "private"
        (private / "new.txt").write_text("work")
        self.git(private, "stash", "-u")
        self.assert_kept()

    def test_commit_on_no_branch_survives(self):
        self.git(self.tree, "checkout", "-q", "--detach")
        self.git(self.tree, "commit", "-qm", "loose", "--allow-empty")
        self.assert_kept()

    def test_works_from_the_worktrees_own_copy(self):
        result = subprocess.run(
            [self.tree / "scripts/wt", "exec", "x", "svc", "true"],
            env=self.env, check=False, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_exec_names_a_missing_worktree(self):
        result = subprocess.run(
            [self.repo / "scripts/wt", "exec", "nope", "svc", "true"],
            env=self.env, check=False, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("No worktree", result.stderr)

    def test_uncommitted_work_survives(self):
        for where in (self.tree, self.tree / "private"):
            with self.subTest(where=where):
                (where / "new.txt").write_text("work")
                result = self.remove()
                self.assertEqual(result.returncode, 1)
                self.assertTrue((where / "new.txt").exists())
                (where / "new.txt").unlink()


if __name__ == "__main__":
    unittest.main()
