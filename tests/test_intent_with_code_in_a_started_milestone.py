"""Tests of work-item-329: a work item of a milestone that the leader started can bring its intent in the same change
request as its code, also when its issue names the intent, and the intent reviewer does not ask a person for it.
The reviewer knows the start from the line of question 9 in the answers of code: the approval comment that the
workflow `milestone` wrote on the issue. No test calls the code host and no test runs the reviewer.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
import charter_facts_github as cf  # noqa: E402
import charter_milestone as cm  # noqa: E402
import charter_review as cr  # noqa: E402

SKILL = ROOT / "charter-practices" / "skills" / "intent-review" / "SKILL.md"
TRACKER = ROOT / "charter-practices" / "skills" / "tracker" / "SKILL.md"
INTENT = "intents/work-item-7.md"
TITLE = "A user sees the whole list"
INTENT_TEXT = """# Intent: the whole list

Work item: #7. Approval: the merge of the change request that carries this file and its code.

## Goal

A user sees the whole list.

## Acceptance checks

## Automatic checks

1. The list is whole.
   test: `tests/test_list.py::List.test_whole`
"""
OLD_RULE = ("For an issue that names no intent, the planner of a run writes the intent, and the developer builds it in "
            "the same change request; the merge by the approver of the tier approves both.")
NEW_RULE = ("A work item of a milestone that the leader started can bring its intent in the same change request as its "
            "code, also when its issue names the intent: the start approved its \"done\" line, the approval comment of "
            "the workflow `milestone` on the issue shows it, and the merge by the approver of the tier approves the "
            "intent and the code together.")
QUESTION = ("An intent that comes in the same change request as its code, for a work item whose \"done\" line the "
            "answers of code give as approved by the leader (the start of its milestone), contradicts no rule on the "
            "approval of an intent before the code, also when its issue names the intent: the merge by the approver of "
            "the tier approves the intent and the code together, and this is no finding and no note. With no such line, "
            "the rule of the instruction file stays.")


def one_line(text: str) -> str:
    return " ".join(text.split())


def issue(author: str, milestone: str | None = "Iteration 10") -> dict:
    """A work item whose text names its intent, with an approval comment of the author."""
    body = cm.APPROVAL.format(account="alice", date="2026-12-30", title=TITLE)
    return {cm.KEY_NUMBER: 7, cm.KEY_TITLE: TITLE, cm.KEY_BODY: f"## Goal\n\nThe list.\n\nIntent: {INTENT}\n",
            cm.KEY_MILESTONE: milestone, cm.KEY_COMMENTS: [{cm.KEY_AUTHOR: author, cm.KEY_BODY: body}]}


class Question(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        # The change request carries the intent, its plan, and its code.
        for path, text in ((INTENT, INTENT_TEXT), ("plans/work-item-7.md", "# Plan\n"), ("tests/test_list.py", "")):
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text)

    def answers_of_code(self, item: dict) -> str:
        lines = cm.done_lines([item], self.root)
        self.assertEqual(json.loads(json.dumps(lines))["lines"][0]["intents"], [INTENT])
        return cr.text_for_the_reviewer([INTENT], self.root, lines["lines"])

    def test_the_question_holds_for_a_work_item_of_a_started_milestone(self):
        """work-item-329, check 2: the issue of a started milestone names its intent and holds the approval comment of
        the account of the workflow; the command `done` gives its line as approved, the answers of code give the line
        `approved by` that question 6 names, and question 6 says that such an intent contradicts no rule on the
        approval before the code and is no finding and no note. An approval of another account, and an issue in no
        milestone, give no approved line, so the rule of today stays for them."""
        started = cm.done_lines([issue(cf.RECORD_AUTHOR)], self.root)["lines"][0]
        self.assertTrue(started["approved"])
        self.assertEqual((started["milestone"], started["by"], started["line"]), ("Iteration 10", "alice", TITLE))
        text = self.answers_of_code(issue(cf.RECORD_AUTHOR))
        self.assertIn(f'- Code gives the line for Q9: the "done" line of #7, approved by alice on 2026-12-30: "{TITLE}".', text)
        self.assertIsNone(cr.done_reason(cr.line_of(INTENT, [started])))
        # Question 6 names that line, and says that the question holds for such a change request.
        skill = one_line(SKILL.read_text())
        q6 = re.search(r"- Q6, `high`: (.*?) - Q7, ", skill).group(1)
        self.assertIn(QUESTION, q6)
        self.assertIn("approved by", text)
        self.assertIn('"done" line the answers of code give as approved by the leader', q6)
        self.assertEqual(cr.QUESTIONS[6], "high")
        # A comment of another account with the text of an approval is no approval: no started milestone.
        other = self.answers_of_code(issue("bob"))
        self.assertIn('- Code gives the line for Q9: the leader did not approve a "done" line of #7', other)
        self.assertNotIn("approved by", other)
        # An issue in no milestone has no approval.
        none = self.answers_of_code(issue("bob", milestone=None))
        self.assertIn("- Code gives the line for Q9: the issue #7 is in no milestone, so no leader approved its", none)
        self.assertNotIn("approved by", none)
        self.assertIn("With no such line, the rule of the instruction file stays.", q6)


class Texts(unittest.TestCase):
    def test_the_rule_text_for_agents(self):
        """work-item-329, check 3: both files hold the sentence for an issue that names no intent, and the new sentence
        right after it."""
        for path in (ROOT / "AGENTS.md", ROOT / "charter" / "templates" / "AGENTS.md"):
            with self.subTest(file=str(path.relative_to(ROOT))):
                text = one_line(path.read_text())
                self.assertIn(f"{OLD_RULE} [build.plan_before_code] {NEW_RULE} [build.plan_before_code]", text)

    def test_the_version_and_the_documents(self):
        """work-item-329, check 4."""
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 5, 26))
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        self.assertIn("(version 0.5.26)", contract)
        row = re.search(r"\| Q6 \| high \| (.*?) \|", contract).group(1)
        self.assertIn('for a work item whose "done" line the leader approved, contradicts no rule on the approval of '
                      "an intent before the code", row)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        rows = decisions[decisions.index("## E. Agent boundary"):decisions.index("## F.")].splitlines()
        found = [line for line in rows if line.startswith("| E41 |")]
        self.assertEqual(len(found), 1)
        for part in ("milestone that the leader started", "also when its issue names the intent", "| 2026-12-30 |"):
            self.assertIn(part, found[0])
        self.assertLess(rows.index(next(line for line in rows if line.startswith("| E40 |"))), rows.index(found[0]))
        product = one_line((ROOT / "docs" / "product.md").read_text())
        self.assertIn("A work item of a milestone that the leader started can bring its intent with its code", product)
        tracker = one_line(TRACKER.read_text())
        self.assertIn("In a started milestone, the intent can come with its code, also when the issue names it.", tracker)


if __name__ == "__main__":
    unittest.main()
