"""Tests of the temporary copy of the test of the main branch before a review (work-item-349): the copy has the remote
`origin` with the address of `origin` of the clone, not the path of the clone, and the program fetches the two commits
from the clone itself; so a check command that fetches the main branch passes in the copy also when the isolation
closes the clone to the step. And the documents name a variable for the login of a check that `gh` and `git` do not
read. The clone, the bare origin, the folder of the person, and the fakes of the tests of the newest main branch before
the checks; the fake check of this file also logs the remotes and the settings of its work tree, and with FAKE_CLOSE
it makes that folder unreadable for the time of the step. No container starts, no `claude`, and no network is used.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import os
import re
import stat
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_newest_main_before_the_checks as tnm  # noqa: E402

# The fake docker of the tests of the newest main branch, whose check also logs the address of `origin`, the remotes,
# and the settings file of its work tree; with FAKE_CLOSE, the folder of that path is closed to each read from the
# start of the check to its end, and the check logs whether it could still read it.
START = '    mark("check")\n'
LOG = '    with open(os.path.join(state, "checks.jsonl"), "a") as log:\n'
FAKE_DOCKER = tnm.FAKE_DOCKER.replace(START, START + (
    '    closed = os.environ.get("FAKE_CLOSE")\n'
    '    if closed:\n'
    '        mode = os.stat(closed).st_mode & 0o7777\n'
    '        os.chmod(closed, 0)\n'
    '        try:\n'
    '            os.listdir(closed)\n'
    '            readable = True\n'
    '        except OSError:\n'
    '            readable = False\n'), 1).replace(LOG, (
    '    entry.update(url=git("-C", workspace, "remote", "get-url", "origin").stdout.strip(),\n'
    '                 remotes=git("-C", workspace, "remote", "-v").stdout,\n'
    '                 config=open(os.path.join(workspace, ".git", "config")).read())\n'
    '    if closed:\n'
    '        entry.update(readable=readable)\n'
    '        os.chmod(closed, mode)\n') + LOG, 1)


class Temp(tnm.Temp):
    def setUp(self):
        super().setUp()
        (self.fake / "docker").write_text(FAKE_DOCKER)

    move_main = tnm.Copy.move_main
    review = tnm.Copy.review

    def one_check(self, **extra: str) -> dict:
        self.move_main()
        result = self.review(FAKE_NEWEST_CHECK="1", **extra)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("with no conflict, and each check passes", result.stdout)
        checks = self.checks_log()
        self.assertEqual(len(checks), 1, checks)
        return checks[0]


class Copy(Temp):
    def test_the_origin_of_the_copy_is_the_origin_of_the_clone(self):
        """work-item-349, check 2: in the temporary copy, `git remote get-url origin` gives the address of `origin` of
        the clone, the bare origin; no remote and no line of `.git/config` of the copy holds the path of the clone; the
        fetch setting of `origin` is the default, and `refs/remotes/origin/main` is at the tip."""
        each = self.one_check()
        address = self.git("remote", "get-url", "origin").strip()
        self.assertEqual(address, str(self.origin))
        self.assertEqual(each["url"], address)
        clone = str(self.clone.resolve())
        self.assertNotEqual(Path(each["workspace"]).resolve(), self.clone.resolve())
        self.assertEqual(each["remotes"].split(), ["origin", address, "(fetch)", "origin", address, "(push)"])
        self.assertNotIn(clone, each["remotes"])
        # The bare origin and the clone are in one temporary folder: a line names the clone when it holds its path
        # as a whole, not as the start of a longer name.
        for line in each["config"].splitlines():
            self.assertIsNone(re.search(re.escape(clone) + r"(?![\w.-])", line), line)
        self.assertEqual(each["refspec"], "+refs/heads/*:refs/remotes/origin/*")
        self.assertIn(f"refs/remotes/origin/main {self.main_tip()}", each["refs"])
        self.assertEqual((each["fetch"], each["holds"], each["shallow"]), (0, 0, "false"), each)
        self.assert_back()


@unittest.skipIf(hasattr(os, "geteuid") and os.geteuid() == 0, "root reads a folder of mode 000")
class Closed(Temp):
    def test_a_check_fetches_the_main_branch_while_the_clone_is_closed(self):
        """work-item-349, check 3: with a clone whose `origin` is a local bare remote and a main branch that moved,
        while the folder of the clone is closed to each read of the check step (the fake check makes it mode 000 for
        the time of the step), `git fetch origin main` passes in the copy, `git merge-base --is-ancestor origin/main
        HEAD` passes, and the git folder is not shallow. The test ends with "with no conflict, and each check passes",
        and the clone has no change."""
        mode = stat.S_IMODE(self.clone.stat().st_mode)
        self.addCleanup(os.chmod, self.clone, mode)
        each = self.one_check(FAKE_CLOSE=str(self.clone))
        self.assertIs(each["readable"], False, each)
        self.assertEqual(stat.S_IMODE(self.clone.stat().st_mode), mode)
        self.assertEqual((each["fetch"], each["holds"], each["shallow"]), (0, 0, "false"), each)
        self.assertEqual(each["fetch_error"], "")
        self.assert_back()


class Documents(unittest.TestCase):
    def test_the_example_variable_is_one_that_gh_and_git_do_not_read(self):
        """work-item-349, check 4: the contract document and the template of the contract of a person give neither
        `GH_TOKEN` nor `GITHUB_TOKEN` as a name for `isolation.check_variables`, the template keeps the field as a
        comment line only, the contract document holds the sentence on the cause, and both manifests name 0.5.34."""
        template = (ROOT / "charter" / "templates" / "person.toml").read_text()
        contract = (ROOT / "docs" / "contract.md").read_text()
        for name, text in (("template", template), ("contract", contract)):
            with self.subTest(document=name):
                examples = re.findall(r"check_variables\s*=\s*\[([^\]]*)\]", text)
                for example in examples:
                    self.assertNotRegex(example, r"\b(GH_TOKEN|GITHUB_TOKEN)\b")
        self.assertIn('# check_variables = ["CHECK_READ_TOKEN"]\n', template)
        self.assertFalse(re.search(r"(?m)^check_variables\s*=", template))
        rows = [line for line in contract.splitlines() if line.startswith("| `isolation.check_variables` |")]
        self.assertEqual(len(rows), 1)
        self.assertIn("such as `CHECK_READ_TOKEN`", rows[0])
        self.assertNotRegex(rows[0], r"such as `(GH_TOKEN|GITHUB_TOKEN)`")
        flat = " ".join(contract.split())
        section = flat.split("#### The hosts and the login of a check", 1)[1].split("####", 1)[0]
        self.assertNotRegex(section, r"such as `(GH_TOKEN|GITHUB_TOKEN)`")
        self.assertIn('export GH_TOKEN="$CHECK_READ_TOKEN" && gh auth setup-git && <command>', section)
        self.assertIn("the program's own commands of the code host inherit the environment of the person, and a token "
                      "that can only read breaks the push, the creation of the change request, and the merge", section)
        newest = flat.split("#### The newest main branch before the checks of a local run", 1)[1].split("###", 1)[0]
        self.assertIn("the remote `origin` with the address that `origin` of the clone has, not the path of the clone",
                      newest)
        self.assertIn("the program fetches the head commit and the tip from the clone itself", newest)
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(versions, {"0.5.34"})


if __name__ == "__main__":
    unittest.main()
