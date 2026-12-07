"""Tests of the test files to judge in the list of the diff files. Intent: test-changes-in-the-index.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test starts an agent.
"""

import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_review as cr  # noqa: E402
import test_reviewer_judges_tests_and_drops as judges  # noqa: E402
import test_reviewer_reads as reads  # noqa: E402
from test_merge_by_tier import Temp  # noqa: E402
from test_reviewer_judges_tests_and_drops import one_line  # noqa: E402

DIFF_TITLE = "The diff of each changed file outside intents/ and plans/ against origin/main, one file each, in the order of the paths."
TITLE = ("The test files of this change that lose a line, have a new name, or are removed, against origin/main. "
         "The report holds one line `Test change:` for each.")
NONE = "No test file of this change loses a line, has a new name, or is removed, against {base}. The report holds no line `Test change:`."
SKILL = ROOT / "charter-practices" / "skills" / "change-review"


class Index(Temp):
    git, repo, listed = judges.Diffs.git, judges.Diffs.repo, judges.Diffs.listed

    def index(self) -> list[str]:
        return (self.dir / "out" / cr.DIFF_INDEX).read_text().splitlines()

    def test_the_list_of_the_diff_files_holds_the_test_files_to_judge(self):
        """test-changes-in-the-index, check 1: after the lines of the diff files and one empty line, the list
        `index.md` holds the first line and each line of the list `test-changes.md`, the same text in the same
        order; the lines of the diff files stay as they were."""
        tests = self.listed(self.repo())
        index = self.index()
        self.assertEqual(tests, [TITLE, "- tests/test_gone.py: removed, 2 deleted lines", "- tests/test_lines.py: 2 deleted lines",
                                 "- tests/test_renamed.py: renamed from tests/test_old.py, 0 deleted lines"])
        self.assertEqual(index[0], DIFF_TITLE)
        diffs = index[1:8]
        self.assertEqual([line.split(": ", 1)[0] for line in diffs], [f"- {number:03d}.diff" for number in range(1, 8)])
        self.assertTrue(all(line.endswith(" lines)") for line in diffs), diffs)
        self.assertEqual(index[8], "")
        self.assertEqual(index[9:], tests)
        self.assertEqual(index.count(""), 1)

    def test_the_test_paths_of_the_contract(self):
        """test-changes-in-the-index, check 1: with `checks.test_paths` in the contract at the base, the end of the
        list `index.md` names the test files of those paths, as the list `test-changes.md` does."""
        tests = self.listed(self.repo('[checks]\ntest_paths = ["checks/**"]\n'))
        self.assertEqual(tests[1:], ["- checks/app_check.py: 1 deleted lines"])
        self.assertEqual(self.index()[-2:], tests)

    def test_no_test_file_to_judge(self):
        """test-changes-in-the-index, check 2: with no test file that loses a line, has a new name, or is removed,
        the list `index.md` ends with the line that says so, after the empty line; also for a change with no
        changed file."""
        repo = self.repo()
        self.git(repo, "checkout", "-q", "-b", "small", "origin/main")
        (repo / "tests/test_more.py").write_text("a = 1\nb = 2\n")
        self.git(repo, "commit", "-q", "-a", "-m", "one more line")
        self.assertEqual(self.listed(repo), [NONE.format(base="origin/main")])
        index = self.index()
        self.assertEqual(index[0], DIFF_TITLE)
        self.assertEqual(len(index), 4, index)
        self.assertTrue(index[1].startswith("- 001.diff: tests/test_more.py ("), index)
        self.assertEqual(index[2:], ["", NONE.format(base="origin/main")])
        shutil.rmtree(self.dir / "out")
        self.assertEqual(cr.main(["diffs", "--base", "HEAD", "--out", str(self.dir / "out"), "--root", str(repo)]), cc.PASS)
        self.assertEqual(self.index()[1:], ["", NONE.format(base="HEAD")])


class SecondRead(reads.Temp):
    first = reads.Workflow.first

    @unittest.skipUnless(shutil.which("jq"), "jq is not on this computer; the runner of the host has it")
    def test_the_step_after_the_first_read_finds_the_diff_file(self):
        """test-changes-in-the-index, check 3: with the test files to judge at the end of the list `index.md`, the
        step of the workflow `review-code` after the first read still names the diff file of each file that the
        reviewer did not read, also for a test file that has a line in both parts of the list."""
        index = "\n".join([DIFF_TITLE, "- 001.diff: src/a.py (4 lines)", "- 002.diff: src/b.py (9 lines)",
                           "- 003.diff: tests/test_a.py (5 lines)", "", TITLE, "- tests/test_a.py: 2 deleted lines",
                           "- tests/test_b.py: renamed from src/b.py, 3 deleted lines"]) + "\n"
        runner = self.runner()
        code, out, outputs = self.first(runner, reads.report("Files not read: tests/test_a.py, src/b.py"), index)
        self.assertEqual(code, 0, out)
        self.assertEqual(outputs, {"second": "true"}, out)
        self.assertEqual((runner / "review" / "not-read.md").read_text(),
                         f"- tests/test_a.py: the diff file {runner}/review/diff/003.diff\n"
                         f"- src/b.py: the diff file {runner}/review/diff/002.diff\n")


class Texts(unittest.TestCase):
    def test_the_skill_names_the_place_of_the_test_files_to_judge(self):
        """test-changes-in-the-index, check 4: the skill `change-review` says that the list of the diff files,
        `index.md`, holds the test files to judge at its end, in the form of the report and in the judgments; the
        prompt of the workflow `review-code` and of its template names that list with its full path."""
        self.assertIn("for each test file that the list `test-changes.md` names (the list of the diff files, `index.md`, holds the "
                      "same lines at its end)", one_line((SKILL / "SKILL.md").read_text()))
        judgments = one_line((SKILL / "judgments.md").read_text())
        self.assertIn("The list of the diff files, `index.md`, names at its end, after an empty line, each test file that existed "
                      "before the change and that loses a line, has a new name, or is removed.", judgments)
        self.assertIn("The file `test-changes.md` in the same folder holds the same lines.", judgments)
        for path in (ROOT / ".github" / "workflows" / "review-code.yml", ROOT / "charter" / "templates" / "review-code.yml"):
            with self.subTest(file=path.name):
                self.assertIn("listed in ${{ runner.temp }}/review/diff/index.md.", path.read_text())

    def test_the_document_and_the_version(self):
        """test-changes-in-the-index, check 5: the contract document says that the list `index.md` holds the same
        lines at its end, and both manifests name one version, 0.3.52 or later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        self.assertIn("Since the version 0.3.52 the list `index.md` holds the same lines at its end, after an empty line", contract)
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 3, 52))


if __name__ == "__main__":
    unittest.main()
