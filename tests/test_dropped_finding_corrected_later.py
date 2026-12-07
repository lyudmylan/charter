"""Tests of the dropped finding that the same change request corrected later. Intent: dropped-finding-corrected-later.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test starts an agent.
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_run as cr  # noqa: E402
from test_small_points import comment, one_line, report  # noqa: E402
from test_run import run_cli  # noqa: E402
from test_merge_by_tier import Temp  # noqa: E402

RULE = ("A finding that only a change of the plan, the code, or the tests corrects, such as a test that a check names and "
        "that does not exist, gets no line of yours: the developer answers after you and reads the same report. Do not write "
        "`Dropped finding:` for it. That line says that a finding is wrong, it stays in the text of the change request, and a "
        "reason that promises a later change is no reason.")
SKILL = ROOT / "charter-practices" / "skills" / "change-review" / "judgments.md"


class Brief(Temp):
    def brief(self, *flags: str, severity: str = "high") -> tuple[str, str]:
        """The printed line and the brief that the command writes for an issue whose change request holds one report
        of each reviewer, the one of the reviewer of intents at the given severity."""
        issue, comments, out = self.dir / "issue.json", self.dir / "comments.json", self.dir / "brief.md"
        issue.write_text(json.dumps({"number": 7, "title": "A user sees the list", "body": "Goal.\n", "state": "OPEN"}))
        comments.write_text(json.dumps([comment(report(cf.REVIEW_MARKER, severity)), comment(report(cf.CODE_REVIEW_MARKER, "low"))]))
        out.unlink(missing_ok=True)
        code, printed = run_cli("brief", "--issue", str(issue), "--intent", "intents/work-item-7.md", "--reports", str(comments),
                                "--threshold", "medium", "--out", str(out), *flags)
        self.assertEqual(code, cc.PASS, printed)
        return printed, out.read_text() if out.is_file() else ""

    def test_the_brief_of_the_answer_of_the_planner_names_the_rule(self):
        """dropped-finding-corrected-later, check 1: the brief of the answer of the planner says, one time and
        before the line that marks the data, that a finding that only a change of the plan, the code, or the
        tests corrects gets no line of the planner and no line `Dropped finding:`."""
        printed, text = self.brief("--role", "planner")
        self.assertEqual(printed, "planner=true\n")
        fixed = one_line(text[:text.index(cr.ANSWER_DATA_LINE)])
        self.assertEqual(fixed.count(RULE), 1, fixed)
        self.assertNotIn("{", fixed)
        self.assertLess(fixed.index(RULE), fixed.index("3. Write the whole corrected intent"))

    def test_the_developer_reads_the_report_of_the_reviewer_of_intents(self):
        """dropped-finding-corrected-later, check 2: the brief of the developer after the planner holds the newest
        report of the reviewer of intents under the line that marks the data, so the developer reads the finding
        that the planner left to it; the rule of the planner is not in the briefs of the developer."""
        for name, flags in (("an answer after the planner", ("--corrected",)), ("an answer", ()), ("the small points", ("--small",))):
            with self.subTest(brief=name):
                _, text = self.brief(*flags, severity="high" if name != "the small points" else "low")
                data = text[text.index(cr.ANSWER_DATA_LINE):]
                self.assertIn(cr.REPORT_HEADING[cf.REVIEW_MARKER], data)
                self.assertIn(cf.REVIEW_MARKER, data)
                self.assertNotIn("gets no line of yours", one_line(text))
        self.assertNotIn("gets no line of yours", one_line(cr.PLANNER_BRIEF))


class Texts(unittest.TestCase):
    def test_the_skill_judges_a_line_against_the_head_commit(self):
        """dropped-finding-corrected-later, check 3: the file `judgments.md` of the skill `change-review` says that
        the reviewer judges each line of a dropped finding against the head commit, that a line whose finding a
        later answer corrected counts as accepted, and that the count `not accepted` holds only lines whose finding
        is open."""
        text = one_line(SKILL.read_text())
        for words in ("Judge each line against the head commit, and not against the commit of the answer that wrote it: a line "
                      "stays in the text after a later answer corrected its finding.",
                      "Such a line counts as accepted, also when its reason was not true when the agent wrote it.",
                      "The count `not accepted` is the count of the lines whose finding is open at the head commit.",
                      "so a line whose finding is closed is never in that count."):
            self.assertIn(words, text)
        self.assertLess(text.index("Judge each line against the head commit"), text.index("Do not accept a reason that names no fact"))

    def test_the_skill_names_a_renamed_file(self):
        """dropped-finding-corrected-later, check 4: for a removed test file, the skill says that the named file
        is one that the change adds, changes, or renames, as the verdict and the contract document say."""
        text = one_line(SKILL.read_text())
        self.assertIn("The named file is one test file that this change adds, changes, or renames;", text)
        self.assertNotIn("this change adds or changes", text)

    def test_the_document_and_the_version(self):
        """dropped-finding-corrected-later, check 5: the contract document says both rules, and both manifests
        name one version, 0.3.53 or later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for words in ("It judges each line against the head commit: a line stays in the text after a later answer corrected its "
                      "finding, and such a line counts as accepted, so the count `not accepted` holds only lines whose finding is open",
                      "gets no line of the planner: the developer corrects it, and a line `Dropped finding:` of the planner for it "
                      "would stay in the text and give the merge to a person"):
            self.assertIn(words, contract)
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 3, 53))


if __name__ == "__main__":
    unittest.main()
