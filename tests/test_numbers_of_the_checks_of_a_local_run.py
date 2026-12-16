"""Tests of the numbers of the checks of a local run: the program splits the part of the issue under the heading of
the checks into checks and numbers them, so the agent of the run, the reviewer of the code, and the agent of the answer
name a check by the same number, also when the checks of the issue have no numbers. The fakes of `gh` and `docker` are
the ones of the tests of the local run and of its answers: no container starts and no network is used.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402
import charter_local as cl  # noqa: E402
import charter_run as cr  # noqa: E402
import test_local_answer as la  # noqa: E402
import test_local_run as lr  # noqa: E402

HEADING = "## Acceptance checks"
# The version of the manifests that brought the numbers of the checks, as the contract document names it.
NUMBERS_VERSION = "0.5.6"
LABEL = (f"The acceptance checks of the issue, the part under `{HEADING}`, each with its number, in the order of the "
         "issue:")
DASHES = "- The app prints a greeting.\n- The greeting ends with a full stop."


def issue_body(checks: str | None) -> str:
    """An issue with the three headings of today and this part under the heading of the checks; None: no heading."""
    middle = f"{HEADING}\n\n{checks}\n\n" if checks is not None else ""
    return f"## Goal\n\nA greeting.\n\n{middle}## Out of scope\n\nColours.\n"


def numbers(part: str) -> list[tuple[int | None, str]]:
    """The number and the lines of each block of the split, the lines joined."""
    return [(number, "\n".join(lines)) for number, lines in cl.numbered_checks(part)]


class Numbers(unittest.TestCase):
    def test_each_check_gets_a_number_in_the_order_of_the_issue(self):
        """work-item-282, check 1."""
        fence = "```\n- not an item\n\n1. not an item\n```"
        for name, part, expected in (
                ("dashes", "- one\n- two\n- three", [(1, "- one"), (2, "- two"), (3, "- three")]),
                ("stars and pluses", "* one\n+ two\n* three", [(1, "* one"), (2, "+ two"), (3, "* three")]),
                ("numbers 1 to n", "1. one\n2. two\n3. three", [(1, "1. one"), (2, "2. two"), (3, "3. three")]),
                ("numbers from 3", "3. one\n4) two\n7. three", [(3, "3. one"), (4, "4) two"), (7, "7. three")]),
                ("1. on each item", "1. one\n1. two\n1. three", [(1, "1. one"), (2, "1. two"), (3, "1. three")]),
                ("mixed marks", "2. one\n- two\n5. three", [(1, "2. one"), (2, "- two"), (3, "5. three")]),
                ("indented lines and a fence",
                 f"- one\n  more of one\n\n  a paragraph of one\n- two\n{fence}\n- three",
                 [(1, "- one\n  more of one\n\n  a paragraph of one"), (2, f"- two\n{fence}"), (3, "- three")]),
                ("paragraphs", "The app prints\na greeting.\n\nThe greeting ends.\n\n" + fence,
                 [(1, "The app prints\na greeting."), (2, "The greeting ends."), (3, fence)]),
                ("a paragraph before a list", "Each check is one line.\n\n- one\n- two\n\nA note.",
                 [(None, "Each check is one line."), (1, "- one"), (2, "- two"), (None, "A note.")]),
                ("nothing", "", [])):
            with self.subTest(case=name):
                self.assertEqual(numbers(part), expected)

    def test_the_block_names_each_check_by_its_number(self):
        """work-item-282, check 2."""
        part = "A note first.\n\n- The app prints a greeting.\n  It is short.\n- The greeting ends."
        self.assertEqual(cl.checks_block({"body": issue_body(part)}, None),
                         f"{LABEL}\n\nA note first.\n\nCheck 1: The app prints a greeting.\n  It is short.\n\n"
                         "Check 2: The greeting ends.\n")
        self.assertEqual(cl.checks_block({"body": issue_body("3. One.\n4. Two.")}, None),
                         f"{LABEL}\n\nCheck 3: One.\n\nCheck 4: Two.\n")
        self.assertEqual(cl.checks_block({"body": issue_body("One.\n\nTwo.")}, None),
                         f"{LABEL}\n\nCheck 1: One.\n\nCheck 2: Two.\n")
        # With no text under the heading: the label of today and the line of no part, with no number.
        for body in (f"## Goal\n\nA greeting.\n\n{HEADING}\n\n## Out of scope\n\nColours.\n", issue_body(None)):
            block = cl.checks_block({"body": body}, None)
            self.assertEqual(block, f"The acceptance checks of the issue, the part under `{HEADING}`:\n\n"
                                    "(the issue has no text under this heading)\n")
            self.assertNotIn("Check ", block)
        # The heading of the contract of a person.
        headings = cc.issue_headings({"issue.checks": "### Done when"})
        block = cl.checks_block({"body": "### Done when\n\n- It greets.\n"}, headings)
        self.assertTrue(block.startswith("The acceptance checks of the issue, the part under `### Done when`, each "
                                         "with its number"), block)
        self.assertIn("\n\nCheck 1: It greets.\n", block)


class Briefs(la.Temp):
    def test_the_run_the_reviewer_and_the_answer_read_the_same_numbers(self):
        """work-item-282, check 3."""
        text = issue_body(DASHES)
        block = f"{LABEL}\n\nCheck 1: The app prints a greeting.\n\nCheck 2: The greeting ends with a full stop.\n"
        self.assertEqual(cl.checks_block({"body": text}, None), block)
        # The review and the answer: two reviews, with one answer between them.
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=la.CORRECTED, FAKE_BODY=text)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        reviewers, developers = self.containers("reviewer"), self.containers("developer")
        self.assertEqual((len(reviewers), len(developers)), (2, 1))
        for n in (0, 1):
            self.assertEqual((self.state / f"review-{n}" / "checks.md").read_text(), block)
        for args in reviewers:
            line = " ".join(self.brief_of(args).split())
            self.assertIn("/review/checks.md, each acceptance check with its number, in the order of the issue. Name an "
                          "acceptance check by that number, also in the line `Test change: <path>: follows check <n>`.",
                          line)
        self.assertTrue(self.brief_of(developers[0]).split(cr.ANSWER_DATA_LINE)[1].endswith(f"\n\n{text}\n\n{block}"))
        # The second read of a review says the same.
        start = cl.Start(self.contract, self.clone, 7)
        second = " ".join(cl.second_brief(start, self.head).split())
        self.assertIn("each acceptance check with its number", second)
        self.assertIn("also in the line `Test change: <path>: follows check <n>`", second)
        # The brief of a correction of private material.
        start.instructions, start.checks = [], []
        private = cl.private_brief(start, {"number": 7, "title": la.TITLE, "body": text}, ["app.py:1: matches"])
        self.assertTrue(private.endswith(f"\n\n{text}\n\n{block}"))
        # The brief of the agent of the run: the clone has no local branch `run/7`, so a run starts.
        self.git("branch", "-D", "run/7")
        self.git("checkout", "-q", "main")
        before = len(self.containers("developer"))
        run = subprocess.run(
            [str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone), "--issue", "7"],
            capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL, env=self.env(FAKE_BODY=text))
        runs = self.containers("developer")[before:]
        self.assertEqual(len(runs), 1, run.stdout + run.stderr)
        self.assertTrue(self.brief_of(runs[0]).split(cr.DATA_LINE)[1].endswith(f"\n\n{text}\n\n{block}"))


class Ready(lr.Temp):
    def test_no_issue_that_is_ready_today_becomes_not_ready(self):
        """work-item-282, check 4."""
        for name, part in (("dashes", DASHES), ("paragraphs", "It greets.\n\nIt ends."),
                           ("numbers", "1. It greets.\n2. It ends."), ("no text", "")):
            with self.subTest(case=name):
                body = f"## Goal\n\nA greeting.\n\n{HEADING}\n\n{part}\n\n## Out of scope\n\nColours.\n"
                self.assertIsNone(cl.ready({"state": "OPEN", "body": body}))
        with self.assertRaises(cl.Ended) as ended:
            cl.ready({"state": "OPEN", "body": issue_body(None)})
        self.assertEqual(ended.exception.outcome, "not ready")
        self.assertEqual(ended.exception.reason, "the text of the issue lacks the headings: `## Acceptance checks`")
        # A run on an issue with no numbers is ready and publishes; one that lacks a heading is not ready.
        self.set_issue(body=issue_body(DASHES))
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("outcome: published", result.stdout)
        self.git("branch", "-D", "run/7")
        self.git("push", "-q", "origin", "--delete", "run/7")
        self.set_issue(body=issue_body(None))
        result = self.local()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("reason: the text of the issue lacks the headings: `## Acceptance checks`\n", result.stdout)


class Texts(unittest.TestCase):
    def test_the_judgments_name_the_number_of_a_local_run(self):
        """work-item-282, check 5."""
        text = (ROOT / "charter-practices" / "skills" / "change-review" / "judgments.md").read_text()
        section = text.split("## Changed tests", 1)[1].split("\n## ", 1)[0]
        line = " ".join(section.split())
        self.assertIn("In a local run, whose intent is the text of an issue, `<n>` is the number of the check in "
                      "`/review/checks.md`, the number that the program gives, also when the issue has no numbers; in "
                      "a run with an intent file, `<n>` is the number of the check in the intent.", line)
        result = subprocess.run([sys.executable, "-m", "unittest", "-q", "test_skills"], cwd=ROOT / "tests",
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_the_version_and_the_documents(self):
        """work-item-282, check 6."""
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        version = versions.pop()
        self.assertGreater(tuple(int(part) for part in version.split(".")), (0, 5, 5))
        contract = (ROOT / "docs" / "contract.md").read_text()
        # The numbers came with the version 0.5.6; a later version keeps that version in these two phrases.
        numbers = NUMBERS_VERSION
        for name, numbered in (("The local run", f"The numbers of the checks (version {numbers})"),
                               ("The review of a local run", f"each check with its number (version {numbers}")):
            section = " ".join(contract.split(f"\n### {name}\n", 1)[1].split("\n### ", 1)[0].split())
            with self.subTest(section=name):
                self.assertIn("checks.md", section)
                self.assertIn(numbered, section)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("The program gives each check a number in the order of the issue, also when the issue has no "
                      "numbers, and the agent of the run, the reviewer, and the agent of the answer read the same "
                      "numbers", product)
        rows = [row for row in (ROOT / "docs" / "decisions.md").read_text().splitlines()
                if re.match(r"\| B\d+ \|", row) and "numbers the acceptance checks" in row]
        self.assertEqual(len(rows), 1)
        self.assertIn("The ready check does not ask for numbers", rows[0])


if __name__ == "__main__":
    unittest.main()
