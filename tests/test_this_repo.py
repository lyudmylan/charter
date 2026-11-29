"""Tests of this repo as a user of its own factory. Intent: this-repo-builds-itself.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. The tests read the contract and
the workflow files of this repo. No test calls the code host.
"""

import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"
CLOSED = ["charter.toml", "AGENTS.md", "CLAUDE.md", "intents/**", ".github/**", ".claude/**"]
SECRETS = {"CHARTER_RUN_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN", "CHARTER_ORG_TOKEN"}


class Contract(unittest.TestCase):
    def test_a_run_of_the_factory_can_work_here(self):
        """this-repo-builds-itself, check 1: the factory starts an answer, the review loop has a limit, the boundary
        closes the six paths, and the contract names the quality checks and the product test."""
        contract = tomllib.loads((ROOT / "charter.toml").read_text())
        self.assertEqual(contract["run"]["answer_start"], "factory")
        self.assertGreaterEqual(contract["limits"]["review_loop"], 1)
        for path in CLOSED:
            with self.subTest(path=path):
                self.assertIn(path, contract["boundary"]["no_write"])
        self.assertTrue(contract["checks"]["quality"])
        self.assertTrue(contract["checks"]["product"])


class Workflows(unittest.TestCase):
    def test_the_workflows_of_a_run_are_here(self):
        """this-repo-builds-itself, check 2: the workflows `run` and `milestone` are in this repo, and the workflow
        `run` names the three secrets of a run."""
        run = (WORKFLOWS / "run.yml").read_text()
        self.assertTrue((WORKFLOWS / "milestone.yml").is_file())
        self.assertLessEqual(SECRETS, set(re.findall(r"secrets\.(\w+)", run)))


if __name__ == "__main__":
    unittest.main()
