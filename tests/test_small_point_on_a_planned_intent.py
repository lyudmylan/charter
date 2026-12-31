"""Tests of a small point on the intent of a planned run: the answer on the small points leaves it, and the
verdict still merges. Intent: small-point-on-a-planned-intent. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host
and no test runs an agent.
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
import charter_gate as cg  # noqa: E402
import charter_run as cr  # noqa: E402
from test_run import Temp, run_cli  # noqa: E402
from test_charter_gate import NO_ADDED_TEXT  # noqa: E402

SAMPLES = ROOT / "tests" / "samples"
ORG = SAMPLES / "organization.toml"
REPO = SAMPLES / "repo.toml"
HEAD = "a" * 40
BOT = cf.RECORD_AUTHOR
URL = "https://example.invalid/owner/name/pull/8"
AGENT = {"type": "result", "subtype": "success", "is_error": False, "num_turns": 5, "duration_ms": 40000, "total_cost_usd": 0.1}
PLANNED = "intents/work-item-7.md"
LEFT = "Left on the intent: the intent does not name the edit of the old test"
ANSWERS = ("Corrected: the name of the test: renamed\n"
           "Corrected: the comment: says the rule now\n"
           f"{LEFT}\n")
TEXT = "Closes #7\n\nDone: A user sees the list\n\n## For the leader\n\nEach check holds.\n"
SENTENCE = ("`{intent}` is the intent of a planned run, and no later run can change it. A small point that only a "
            "change of that intent corrects is not dropped and not moved: write one line `Left on the intent:` for it.")
FORM = "`Left on the intent: <the point, in a few words>`"
# The change request of the planned run of issue 7, ready, in a tier whose approver is `agent`: the intent of the
# run, its plan, and code; both reviewers below the threshold on the head commit.
FACTS = {
    cg.FACT_CHANGE_REQUEST: 8,
    cg.FACT_LINKED_ISSUES: [{cg.ISSUE_NUMBER: 7, cg.ISSUE_STATE: cg.STATE_OPEN, "labels": [], "approved": True,
                             "approved_tier": None}],
    cg.FACT_CHANGED_FILES: [PLANNED, "plans/work-item-7.md", "src/app.py"],
    cg.FACT_CHANGED_DETAILS: [{"path": path, "status": status, "previous_path": None, "deleted_lines": 0}
                              for path, status in ((PLANNED, "added"), ("plans/work-item-7.md", "added"),
                                                   ("src/app.py", "modified"))],
    cg.FACT_REASON: None,
    cg.FACT_UNRESOLVED_THREADS: 0,
    cg.FACT_CHECKS: {},
    cg.FACT_HEAD_COMMIT: HEAD,
    cg.FACT_REVIEW_REPORTS: ["low"],
    cg.FACT_REVIEW_COMMIT: HEAD,
    cg.FACT_CODE_REVIEW_REPORTS: ["low", "none"],
    cg.FACT_CODE_REVIEW_COMMIT: HEAD,
    cg.FACT_RUN: {cg.RUN_COMMIT: HEAD, cg.RUN_TURNS: 20, cg.RUN_DURATION: 84, cg.RUN_COST: 0.35},
    cg.FACT_HEAD_BRANCH: "run/7",
    cg.FACT_STATE: "open",
    cg.FACT_FROM_FORK: False,
    cg.FACT_ADDED_TEXT: NO_ADDED_TEXT,
}


def one_line(text: str) -> str:
    return " ".join(text.split())


def comment(body: str, author: str = BOT) -> dict:
    return {cf.COMMENT_BODY: body, cf.COMMENT_USER: {cf.USER_LOGIN: author}}


def report(marker: str, severity: str) -> str:
    return f"{marker}\nCommit: {HEAD}\n\n- a note\n\nHighest open severity: {severity}\n"


class Brief(Temp):
    def brief(self, intent: str, number: object = 7) -> str:
        comments = self.dir / "comments.json"
        comments.write_text(json.dumps([comment(report(cf.REVIEW_MARKER, "low")), comment(report(cf.CODE_REVIEW_MARKER, "low"))]))
        issue = self.dir / "issue.json"
        issue.write_text(json.dumps({"number": number, "title": "A user sees the list", "body": "The list.\n", "state": "OPEN"}))
        out = self.dir / "brief.md"
        code, printed = run_cli("brief", "--issue", str(issue), "--intent", intent, "--reports", str(comments),
                                "--threshold", "medium", "--small", "--out", str(out))
        self.assertEqual(code, cc.PASS, printed)
        text = out.read_text()
        return one_line(text[:text.index(cr.ANSWER_DATA_LINE)])

    def test_the_brief_of_a_planned_run_names_the_form(self):
        """small-point-on-a-planned-intent, check 1: for the intent of the planned run of the issue, the brief of
        the answer on the small points says that a point on that intent is left, and names the fourth form. It
        no longer tells the agent to drop such a point."""
        fixed = self.brief(PLANNED)
        self.assertIn(SENTENCE.format(intent=PLANNED), fixed)
        self.assertIn("A point that a change of another file corrects is no such point.", fixed)
        self.assertIn(FORM, fixed)
        for part in ("`Corrected: <the point, in a few words>: <what changed>`",
                     "`Dropped finding: <the point, in a few words>: <the reason>`", "`Moved: <the point, in a few words>`",
                     "The reviewer of the code reads the reason of each dropped finding", "Mark no finding as false"):
            with self.subTest(part=part):
                self.assertIn(part, fixed)
        self.assertNotIn("is dropped with the reason that no later run can change the intent", fixed)
        self.assertNotIn("{", fixed.replace("${{", ""))

    def test_the_brief_of_another_intent_names_no_such_form(self):
        """small-point-on-a-planned-intent, check 2: a script decides whether the form exists. For an intent that
        a person approved, for the planned intent of another issue, and for an issue with no number, the brief
        names three forms, and a point on a closed file is moved."""
        for case, intent, number in (("an intent of a person", "intents/a.md", 7),
                                     ("the planned intent of another issue", "intents/work-item-8.md", 7),
                                     ("an issue with no number", PLANNED, None)):
            with self.subTest(case=case):
                fixed = self.brief(intent, number)
                self.assertNotIn("Left on the intent", fixed)
                self.assertNotIn("planned run", fixed)
                self.assertIn("is moved. The intent is such a file. Change no such file. 4. Mark no finding as false", fixed)
                self.assertIn("`Moved: <the point, in a few words>` 8. When the work cannot be finished", fixed)
        # The brief of an answer to a finding at the threshold names no such form either.
        self.assertNotIn("Left on the intent", cr.ANSWER_BRIEF)
        self.assertNotIn("Left on the intent", cr.PLANNER_ANSWER_BRIEF)


class Answer(Temp):
    def files(self, answers: str) -> tuple[Path, Path, Path, Path]:
        said = self.dir / "answers.md"
        said.write_text(answers)
        old = self.dir / "old.md"
        old.write_text(TEXT)
        changed = self.dir / "changed"
        changed.write_bytes(b"")
        agent = self.dir / "agent.json"
        agent.write_text(json.dumps(AGENT))
        return said, old, changed, agent

    def test_the_counts_name_the_points_left_on_the_intent(self):
        """small-point-on-a-planned-intent, check 3: the line of the counts ends with the count of the points left
        on the intent when the answer holds such a line, in the text of the change request and in the comment of
        the answer; with no such line the counts are the three of before. The comment names the point; the
        collector reads no line of the counts any more (decision E42), and the comment is one answer of the fact
        `answer_reports`."""
        said, old, changed, agent = self.files(ANSWERS)
        line = "Small points: 2 corrected, 0 dropped, 0 moved, 1 left on the intent of the run"
        self.assertEqual(cr.small_line(cr.answer_lines(said)), line)
        text = cr.body(old, said, changed, small=True)
        self.assertIn(line, text.splitlines())
        self.assertEqual(text.count("Small points:"), 1)
        posted = cr.outcome(cr.STATE_ANSWERED, "", agent, URL, HEAD, said, small=True)
        self.assertIn(line, posted.splitlines())
        self.assertIn(f"- {LEFT}", posted.splitlines())
        self.assertEqual(cf.answer_reports([comment(posted)], BOT), [{}])
        code, printed = run_cli("body", "--body", str(old), "--answers", str(said), "--changed", str(changed), "--small")
        self.assertEqual((code, printed), (cc.PASS, text))
        said.write_text("Corrected: the name of the test: renamed\nMoved: the log has no time\n")
        self.assertEqual(cr.small_line(cr.answer_lines(said)), "Small points: 1 corrected, 0 dropped, 1 moved")
        # A second answer replaces the line of the counts, with its end.
        old.write_text(text)
        self.assertNotIn("left on the intent", cr.body(old, said, changed, small=True))

    def test_a_point_left_on_the_intent_is_no_dropped_finding_and_no_moved_point(self):
        """small-point-on-a-planned-intent, check 4: the text of the change request gets no line `Dropped finding:`
        for a point left on the intent, the facts read no dropped finding from it, and no such point goes to the
        issue of the small points. An answer that only left points is an answer."""
        said, old, changed, _ = self.files(ANSWERS)
        text = cr.body(old, said, changed, small=True)
        self.assertNotIn("Dropped finding", text)
        self.assertNotIn(cg.AGENT_DROP.strip(), text)
        self.assertNotIn("Left on the intent:", text)
        self.assertEqual(cf.finding_lines(text), ([], []))
        self.assertEqual(cr.moved_points(said), [])
        said.write_text(f"{LEFT}\n")
        only = cr.body(old, said, changed, small=True)
        self.assertIn("Small points: 0 corrected, 0 dropped, 0 moved, 1 left on the intent of the run", only.splitlines())
        said.write_text("")
        with self.assertRaises(cr.Blocked):
            cr.body(old, said, changed, small=True)


class Merge(Temp):
    def contract(self) -> cc.Effective:
        contract = self.dir / "charter.toml"
        text = REPO.read_text().replace('[review]\nthreshold = "medium"\n', '[review]\nthreshold = "medium"\ncode_blocks = true\n')
        self.assertIn("code_blocks = true", text)
        contract.write_text(text)
        e = cc.effective_contract(contract, cc.DEFAULT_SCHEMA, ORG, self.dir)
        self.assertEqual(e.failures, [])
        return e

    def test_the_verdict_merges_after_a_point_left_on_the_intent(self):
        """small-point-on-a-planned-intent, check 5: with the text of the change request after an answer that
        left a point on the intent, the decision of the merge names the verdict; with the text after an answer
        that dropped a finding, it names a person, as before."""
        e, spec = self.contract(), {cg.TIER_APPROVER: cg.APPROVER_AGENT}
        said = self.dir / "answers.md"
        old = self.dir / "old.md"
        old.write_text(TEXT)
        changed = self.dir / "changed"
        changed.write_bytes(b"")
        said.write_text(ANSWERS)
        dropped = cf.finding_lines(cr.body(old, said, changed, small=True))[0]
        merges, line = cg.merge_decision({**FACTS, cg.FACT_DROPPED_FINDINGS: dropped}, e, True, spec)
        self.assertTrue(merges, line)
        self.assertTrue(line.startswith("merge: the verdict merges"), line)
        said.write_text(ANSWERS + "Dropped finding: the port: the intent names 8080\n")
        dropped = cf.finding_lines(cr.body(old, said, changed, small=True))[0]
        self.assertEqual(dropped, [cg.AGENT_DROP + "the port: the intent names 8080"])
        merges, line = cg.merge_decision({**FACTS, cg.FACT_DROPPED_FINDINGS: dropped}, e, True, spec)
        self.assertFalse(merges)
        self.assertEqual(line, "merge: a person merges: an agent of a run dropped a finding, and a person reads the reason")
        # The intent review must still be below the threshold on the head commit.
        merges, line = cg.merge_decision({**FACTS, cg.FACT_DROPPED_FINDINGS: [], cg.FACT_REVIEW_REPORTS: ["medium"]}, e, True, spec)
        self.assertFalse(merges, line)


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """small-point-on-a-planned-intent, check 6: the contract document, the product document, and the list of
        the decisions say the rule, and both manifests name one version, 0.3.43 or later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        section = contract[contract.index("### The commands of the small points "):contract.index("### A planned run ")]
        for part in ("`Left on the intent: <the point>`", "The point is not dropped and not moved",
                     "Such a line is no dropped finding, so it alone gives no merge to a person",
                     "The brief names this form only for the intent of a planned run",
                     "No script checks that a point with this form is a point on the intent, or that the run is a planned one",
                     "the counts end with `, <n> left on the intent of the run`", "Needs the version 0.3.43 of the core"):
            with self.subTest(part=part):
                self.assertIn(part, section)
        self.assertIn("A small point that only a change of that intent corrects is left", contract)
        product = one_line((ROOT / "docs" / "product.md").read_text())
        self.assertIn("A point on the intent of a planned run is left, because no later run changes that intent; it is no dropped finding.", product)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        row = next(line for line in decisions.splitlines() if line.startswith("| E22 |"))
        self.assertIn("`Left on the intent:`", row)
        self.assertIn("| 2026-12-02 |", row)
        versions = [json.loads((ROOT / part / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for part in ("charter", "charter-practices")]
        self.assertEqual(len(set(versions)), 1, versions)
        self.assertGreaterEqual(tuple(int(n) for n in versions[0].split(".")), (0, 3, 43))


if __name__ == "__main__":
    unittest.main()
