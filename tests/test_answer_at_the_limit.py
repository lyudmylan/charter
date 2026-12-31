"""Tests of the answer of an agent that a person starts at the limit of review rounds. Intent: answer-at-the-limit.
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
import charter_gate as cg  # noqa: E402
from test_answer import FACTS, HEAD, OLDER, ORG, REPO, gate, one_line  # noqa: E402
from test_merge_by_tier import MERGES, PLANNED, Temp  # noqa: E402

# The change request of a run whose reviewer of the code is open at round 3 of 3, and whose reviewer of intents
# closed at `low`, both on the head commit.
OPEN = ["medium", "high", "medium"]
AT_LIMIT = {**FACTS, cg.FACT_REVIEW_REPORTS: ["low"], cg.FACT_CODE_REVIEW_REPORTS: OPEN}
STARTED = "at the limit, by the start of a person, open at medium or above"
PERSON_DECIDES = "is at round 3 of 3: a person decides"
PERSON_CAN = ("and the factory starts no answer: a person can start one more answer of the agent, with a start of the "
              "workflow `run` by hand for this change request")


class Decision(Temp):
    def answer(self, by: str, start: str | None = "factory", **changes: object) -> dict:
        """The lines of the decision for the facts, with `run.answer_start` set to the value, or with no such
        field for None, under the limit of 3 rounds of the sample organization."""
        contract = self.dir / "r.toml"
        contract.write_text(REPO.read_text() + (f'\n[run]\nanswer_start = "{start}"\n' if start else ""))
        self.assertEqual(ORG.read_text().count("review_loop = 3\n"), 1)
        path = self.dir / "facts.json"
        path.write_text(json.dumps({key: value for key, value in {**AT_LIMIT, **changes}.items() if value is not ...}))
        code, out = gate(cg.CMD_ANSWER, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(contract),
                         f"--{cc.ARG_SOURCE}", str(ORG), f"--{cg.ARG_BY}", by)
        self.assertEqual(code, cc.PASS, out)
        return dict(line.split("=", 1) for line in out.splitlines())

    def test_a_person_starts_one_more_answer_at_the_limit(self):
        """answer-at-the-limit, check 1: with a reviewer open at the limit of rounds, a start by a person starts
        an answer that is no answer on the small points, in the round of that reviewer, with each value of
        `run.answer_start`; also beyond the limit, and for each reviewer."""
        for start in ("factory", "person", None):
            with self.subTest(start=start):
                lines = self.answer("person", start=start)
                self.assertEqual((lines["start"], lines["small"], lines["round"]), ("true", "false", "3"))
                self.assertEqual(lines["reason"], f"answer: round 3 of 3, {STARTED}: the reviewer of the code")
        cases = {
            "beyond the limit": ({cg.FACT_CODE_REVIEW_REPORTS: OPEN + ["medium"]}, "4", "the reviewer of the code"),
            "the reviewer of intents": ({cg.FACT_REVIEW_REPORTS: OPEN, cg.FACT_CODE_REVIEW_REPORTS: ["low"]}, "3",
                                        "the reviewer of intents"),
            "both reviewers": ({cg.FACT_REVIEW_REPORTS: ["medium"]}, "3", "the reviewer of intents, the reviewer of the code"),
            "a report with no severity line": ({cg.FACT_CODE_REVIEW_REPORTS: ["medium", "medium", None]}, "3",
                                               "the reviewer of the code"),
            "a second answer for the same commit": ({cg.FACT_ANSWERED: [HEAD]}, "3", "the reviewer of the code"),
        }
        for case, (changes, round_, reviewers) in cases.items():
            with self.subTest(case=case):
                lines = self.answer("person", **changes)
                self.assertEqual((lines["start"], lines["small"], lines["round"]), ("true", "false", round_))
                self.assertEqual(lines["reason"], f"answer: round {round_} of 3, {STARTED}: {reviewers}")

    def test_below_the_limit_the_words_of_the_start_do_not_change(self):
        """answer-at-the-limit, check 1: below the limit, the reason of a start by a person does not name the
        limit."""
        lines = self.answer("person", **{cg.FACT_CODE_REVIEW_REPORTS: ["medium", "medium"]})
        self.assertEqual(lines["reason"], "answer: round 2 of 3, open at medium or above: the reviewer of the code")

    def test_the_factory_starts_no_answer_at_the_limit(self):
        """answer-at-the-limit, check 2: the factory starts no answer at the limit, and none beyond it, so each
        answer after the limit needs a start by a person."""
        for case, reports in {"at the limit": OPEN, "beyond the limit": OPEN + ["medium"]}.items():
            with self.subTest(case=case):
                lines = self.answer("factory", **{cg.FACT_CODE_REVIEW_REPORTS: reports})
                self.assertEqual(lines["start"], "false")
                self.assertEqual(lines["reason"],
                                 f"no answer: the reviewer of the code is at round {len(reports)} of 3: a person decides")
                self.assertNotIn("round", {key for key in lines if key != "reason"})

    def test_the_answer_on_the_small_points_does_not_start_at_the_limit(self):
        """answer-at-the-limit, check 3: with each newest report below the threshold and a reviewer at the limit,
        no answer starts for anyone, also not for a person (ready-below-the-threshold, decision E42: the loops are
        closed); with a failed gate of the documents, the answer of the documents does not start at the limit."""
        for by in ("person", "factory"):
            with self.subTest(by=by):
                lines = self.answer(by, **{cg.FACT_CODE_REVIEW_REPORTS: ["medium", "medium", "low"]})
                self.assertEqual(lines["start"], "false")
                self.assertEqual(lines["reason"], "no answer: no reviewer has an open finding at medium or above")
                lines = self.answer(by, **{cg.FACT_CODE_REVIEW_REPORTS: ["medium", "medium", "low"], cg.FACT_REASON: None})
                self.assertEqual(lines["start"], "false")
                self.assertEqual(lines["reason"], f"no answer: the reviewer of the code {PERSON_DECIDES}")

    def test_each_other_condition_of_an_answer_holds_at_the_limit(self):
        """answer-at-the-limit, check 4: at the limit, a start by a person starts no answer for a change request
        that no run built, for a report that is not for the head commit, for a change request that is not open,
        for one from a fork, for a branch that is no branch of a run, and for one that does not link the open
        issue of its run."""
        cases = {
            "no run": ({cg.FACT_RUN: ...}, "no agent run built this change request"),
            "a report of another commit": ({cg.FACT_CODE_REVIEW_COMMIT: OLDER}, "is not for the head commit"),
            "a closed change request": ({cg.FACT_STATE: "closed"}, "closed"),
            "a fork": ({cg.FACT_FROM_FORK: True}, "not known to come from a branch of this repo"),
            "another branch": ({cg.FACT_HEAD_BRANCH: "work-item-7"}, "work-item-7"),
            "a closed issue": ({cg.FACT_LINKED_ISSUES: [{cg.ISSUE_NUMBER: 7, cg.ISSUE_STATE: "closed"}]}, "does not link the open issue 7"),
        }
        for case, (changes, words) in cases.items():
            with self.subTest(case=case):
                lines = self.answer("person", **changes)
                self.assertEqual(lines["start"], "false")
                self.assertIn(words, lines["reason"])


class Verdict(Temp):
    def facts(self, code: list, **changes: object) -> dict:
        """The change request of the planned run of issue 7, with these reports of the reviewer of the code."""
        return {**PLANNED, cg.FACT_CODE_REVIEW_REPORTS: code, **changes}

    def test_the_verdict_says_what_a_person_can_do_at_the_limit(self):
        """answer-at-the-limit, check 5: for the change request of a run with a reviewer open at the limit, the
        verdict is not ready, and one line says that a person can start one more answer of the agent, and how."""
        code, out = self.verdict(self.facts(OPEN))
        self.assertEqual(code, cc.FAIL, out)
        self.assertIn("the limit is reached, a person decides", out)
        self.assertEqual(one_line(out).count(f"answer: the reviewer of the code is at round 3 of 3, {PERSON_CAN}"), 1, out)
        code, out = self.verdict(self.facts(["low"], **{cg.FACT_REVIEW_REPORTS: ["high"] * 4}))
        self.assertEqual(one_line(out).count(f"answer: the reviewer of intents is at round 4 of 3, {PERSON_CAN}"), 1, out)

    def test_the_verdict_holds_no_such_line_in_each_other_case(self):
        """answer-at-the-limit, check 5: the line is absent below the limit, with a closed report at the limit,
        for a change request that no run built, for one that is not open, for facts that hold no state, for a fork,
        and for a report of another commit."""
        cases = {
            "below the limit": self.facts(["medium", "medium"]),
            "closed at the limit": self.facts(["medium", "medium", "low"]),
            "closed at none": self.facts(["medium", "medium", "none"]),
            "no run": {key: value for key, value in self.facts(OPEN).items() if key != cg.FACT_RUN},
            "not open": self.facts(OPEN, **{cg.FACT_STATE: "merged"}),
            "no state": {key: value for key, value in self.facts(OPEN).items() if key != cg.FACT_STATE},
            "a fork": self.facts(OPEN, **{cg.FACT_FROM_FORK: True}),
            "a report of another commit": self.facts(OPEN, **{cg.FACT_CODE_REVIEW_COMMIT: OLDER}),
        }
        for case, facts in cases.items():
            with self.subTest(case=case):
                self.assertNotIn("a person can start one more answer", one_line(self.verdict(facts)[1]))

    def test_the_verdict_merges_after_the_answer_closed_the_loop(self):
        """answer-at-the-limit, check 6: after an answer at the limit, the head commit is the commit of the run.
        With a newest report below the threshold on it, in round 4 of 3, the review of the code is closed, the tier
        of the planned run stays low, and the verdict merges. With a head commit that is no commit of the run, as
        after a commit of a person, the same change request is in the high tier and a person merges."""
        for severity in ("none", "low"):
            with self.subTest(severity=severity):
                code, out = self.verdict(self.facts(OPEN + [severity]))
                self.assertEqual(code, cc.PASS, out)
                self.assertIn("code review: round 4 of 3", out)
                self.assertNotIn("the limit is reached", out)
                self.assertIn("tier low", out)
                self.assertTrue(self.merge_line(out).startswith(MERGES), out)
        run = {**PLANNED[cg.FACT_RUN], cg.RUN_COMMIT: OLDER}
        code, out = self.verdict(self.facts(OPEN + ["none"], **{cg.FACT_RUN: run}), high='"contract.toml", "scripts/**", "intents/**"')
        self.assertIn("tier high", out)
        self.assertTrue(self.merge_line(out).startswith("merge: a person merges"), out)


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """answer-at-the-limit, check 7: the contract document, the product document, and the decisions say the
        rule, and both manifests name one version, 0.3.51 or later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for words in ("At the limit the factory starts no answer, and a person can start one more answer of an open loop",
                      "answer: <reviewer> is at round <n> of <limit>, and the factory starts no answer: a person can start one more "
                      "answer of the agent, with a start of the workflow `run` by hand for this change request",
                      "The answer of the documents does not start at the limit, also not for a person"):
            self.assertIn(words, contract)
        product = one_line((ROOT / "docs" / "product.md").read_text())
        self.assertIn("At that limit a person decides, and one start by a person runs one more answer of the agent", product)
        rows = [line for line in (ROOT / "docs" / "decisions.md").read_text().splitlines() if line.startswith("| E28 |")]
        self.assertEqual(len(rows), 1)
        self.assertIn("one more answer of the agent", rows[0])
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 3, 51))


if __name__ == "__main__":
    unittest.main()
