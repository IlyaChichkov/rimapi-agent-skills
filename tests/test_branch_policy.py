"""Check merge policy against actual temporary git histories."""

import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_branch_policy.py"
SPEC = importlib.util.spec_from_file_location("branch_policy", SCRIPT)
POLICY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(POLICY)


class BranchPolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_cwd = Path.cwd()
        os.chdir(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        self.addCleanup(os.chdir, self.old_cwd)
        self.env = patch.dict(os.environ, {
            "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
        })
        self.env.start()
        self.addCleanup(self.env.stop)
        self.git("init", "-b", "master")
        self.commit("bootstrap")
        self.root = self.git("rev-parse", "HEAD")
        self.git("switch", "-c", "develop")
        self.commit("first skill")

    def git(self, *args):
        return subprocess.check_output(["git", *args], text=True, stderr=subprocess.DEVNULL).strip()

    def commit(self, message):
        self.git("-c", "commit.gpgsign=false", "commit", "--allow-empty", "-m", message)

    def test_linear_develop_and_bootstrap_are_allowed(self):
        self.commit("refine skill")
        self.assertEqual(POLICY.check_history("develop", self.root, "HEAD"), [])
        self.assertEqual(POLICY.check_history("master", "0" * 40, self.root), [])

    def test_master_release_merge_and_next_develop_change_are_allowed(self):
        self.git("switch", "master")
        self.git("-c", "commit.gpgsign=false", "merge", "--no-ff", "develop", "-m", "release")
        self.assertEqual(POLICY.check_history("master", self.root, "HEAD", "develop"), [])
        release = self.git("rev-parse", "HEAD")
        self.git("switch", "develop")
        before = self.git("rev-parse", "HEAD")
        self.commit("next change")
        self.assertEqual(POLICY.check_history("develop", before, "HEAD"), [])
        event = {"pull_request": {
            "base": {"ref": "master", "sha": release},
            "head": {"ref": "develop", "sha": self.git("rev-parse", "HEAD"), "repo": {"full_name": "owner/repo"}},
        }}
        self.assertEqual(POLICY.check_event(event, "pull_request", "owner/repo", "master"), [])

    def test_develop_merge_commit_is_rejected(self):
        self.git("switch", "-c", "feature")
        self.commit("feature change")
        self.git("switch", "develop")
        self.commit("parallel change")
        self.git("-c", "commit.gpgsign=false", "merge", "--no-ff", "feature", "-m", "bad merge")
        self.assertTrue(POLICY.check_history("develop", self.root, "HEAD"))

    def test_master_fast_forward_is_rejected(self):
        self.git("switch", "master")
        self.git("merge", "--ff-only", "develop")
        self.assertTrue(POLICY.check_history("master", self.root, "HEAD", "develop"))

    def test_master_merge_from_unintegrated_branch_is_rejected(self):
        self.git("switch", "-c", "feature", "master")
        self.commit("unintegrated feature")
        self.git("switch", "master")
        self.git("-c", "commit.gpgsign=false", "merge", "--no-ff", "feature", "-m", "bad release")
        self.assertTrue(POLICY.check_history("master", self.root, "HEAD", "develop"))

    def test_rewritten_history_is_rejected(self):
        before = self.git("rev-parse", "HEAD")
        self.assertTrue(POLICY.check_history("develop", before, self.root))

    def test_master_pr_requires_same_repository_develop(self):
        for repository, head in (("owner/fork", "develop"), ("owner/repo", "feature")):
            event = {"pull_request": {
                "base": {"ref": "master", "sha": self.root},
                "head": {"ref": head, "sha": self.git("rev-parse", "HEAD"), "repo": {"full_name": repository}},
            }}
            self.assertTrue(POLICY.check_event(event, "pull_request", "owner/repo", "master"))


if __name__ == "__main__":
    unittest.main()
