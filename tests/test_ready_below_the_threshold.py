"""Tests of a change request whose newest reports are below the threshold: it is ready with no further answer, no
answer on the small points starts, and a fault of the gate of the documents starts one answer of its own, the answer
of the documents. Intent: work-item-338. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test starts an agent: the local run uses the fixture of `tests/test_local_answer.py`, a fake `gh` and a fake `docker`
on the path, with a stand-in reviewer and a stand-in developer.
"""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_local as cl  # noqa: E402
import charter_run as cr  # noqa: E402
import test_charter_facts_github as tfg  # noqa: E402
import test_local_answer as la  # noqa: E402
import test_merge_by_tier as mbt  # noqa: E402
import test_small_points as small  # noqa: E402
import test_small_points_round_off_of_a_local_run as ro  # noqa: E402

HEAD = small.HEAD
BOT, PERSON = cf.RECORD_AUTHOR, "alice"
CLOSED = "no answer: no reviewer has an open finding at medium or above"
DOCUMENTS = "answer: round 2 of 3, closed below medium: the gate of the documents fails"
DONE = ("no answer: the gate of the documents fails, and the answer of the documents ran on this change request "
        "already: a person decides")
# Each newest report at `low` on the head commit; the text holds a reason, so the gate of the documents passes.
LOW = {cg.FACT_REVIEW_REPORTS: ["medium", "low"], cg.FACT_CODE_REVIEW_REPORTS: ["low"]}
FAULT = {**LOW, cg.FACT_REASON: None}
DOCUMENTS_CONTRACT = '\n[documents]\ncode_paths = ["**"]\nnecessary = ["docs/notes.md"]\n'


def one_line(text: str) -> str:
    return " ".join(text.split())


def comment(body: str, author: str = BOT) -> dict:
    return {cf.COMMENT_BODY: body, cf.COMMENT_USER: {cf.USER_LOGIN: author}}


def report(marker: str, severity: str | None) -> dict:
    line = f"Highest open severity: {severity}\n" if severity else "no line\n"
    return comment(f"{marker}\nCommit: {HEAD}\n\n- a finding\n\n{line}")


def answer_comment(author: str = BOT) -> dict:
    return comment(f"{cg.RUN_MARKER}\nAnswered commit: {HEAD}\n\n- Corrected: a name: renamed\n", author)


class Decision(mbt.Temp):
    # The lines of the command `answer` for the facts of a run, as the tests of the small points read them.
    answer = small.Decision.answer

    def test_reports_below_the_threshold_start_no_answer(self):
        """work-item-338, check 2: with each newest report at `low` on the head commit and no other fault, the
        decision starts no answer, for the factory and for a person, prints no `small=true`, and gives the reason of
        the closed loops; at the limit of rounds the result is the same; a facts file that holds
        `small_points_answered` gives the same result."""
        cases = {
            "the factory": ({}, "factory"),
            "a person": ({}, "person"),
            "at the limit, the factory": ({cg.FACT_REVIEW_REPORTS: ["medium", "high", "low"]}, "factory"),
            "at the limit, a person": ({cg.FACT_REVIEW_REPORTS: ["medium", "high", "low"]}, "person"),
            "an older collector, true": ({"small_points_answered": True}, "factory"),
            "an older collector, false": ({"small_points_answered": False}, "person"),
        }
        for case, (changes, by) in cases.items():
            with self.subTest(case=case):
                lines = self.answer(by=by, **{**LOW, **changes})
                self.assertEqual(lines, {"start": "false", "reason": CLOSED})
        # Each start prints `small=false`: no decision is the answer on the small points.
        lines = self.answer(**{**LOW, cg.FACT_CODE_REVIEW_REPORTS: ["medium"]})
        self.assertEqual((lines["start"], lines["small"]), ("true", "false"))

    def test_a_fault_of_the_documents_gate_starts_one_answer(self):
        """work-item-338, check 3: with no open finding and a fault of the documents gate, the decision starts one
        answer of the developer, with `small=false`, `documents=true`, and a reason that names the gate of the
        documents; it starts none at the limit of rounds and none with a changed file that the reviewer of the code
        did not read, also for a person; with an open loop the answer of that loop starts as today; a value of the
        new fact in another form ends with the code 2."""
        for by in ("factory", "person"):
            with self.subTest(by=by):
                lines = self.answer(by=by, **FAULT)
                self.assertEqual(lines, {"start": "true", "reason": DOCUMENTS, "issue": "7", "branch": "run/7",
                                         "commit": HEAD, "round": "2", "threshold": "medium", "small": "false",
                                         "documents": "true"})
                at_limit = self.answer(by=by, **{**FAULT, cg.FACT_REVIEW_REPORTS: ["medium", "high", "low"]})
                self.assertEqual(at_limit, {"start": "false",
                                            "reason": "no answer: the reviewer of intents is at round 3 of 3: a person decides"})
                unread = self.answer(by=by, **{**FAULT, cg.FACT_CODE_REVIEW_UNREAD: ["src/app.py"]})
                self.assertEqual(unread["start"], "false")
                self.assertIn("names 1 changed files that it did not read", unread["reason"])
        # With no limit, a person starts it; the factory starts none.
        lines = self.answer(by="person", limit=False, **FAULT)
        self.assertEqual(lines["reason"], "answer: round 2, no limit in the contract, closed below medium: the gate of the documents fails")
        self.assertEqual(self.answer(limit=False, **FAULT)["start"], "false")
        # The factory answered the head commit already: no second answer.
        self.assertEqual(self.answer(**{**FAULT, cg.FACT_ANSWERED: [HEAD]})["start"], "false")
        # An open loop: the answer of that loop, and the decision names the fault.
        lines = self.answer(**{**FAULT, cg.FACT_CODE_REVIEW_REPORTS: ["medium"]})
        self.assertEqual((lines["start"], lines["small"], lines["documents"]), ("true", "false", "true"))
        self.assertEqual(lines["reason"], "answer: round 1 of 3, open at medium or above: the reviewer of the code")
        # A value of the fact in another form cannot run, and the message names the fact.
        for bad in ("yes", ["low"], [{"other": "low"}], [{cg.ANSWER_CODE_REVIEW: "big"}]):
            with self.subTest(bad=bad):
                path = self.dir / "bad.json"
                path.write_text(json.dumps({**small.FACTS, **FAULT, cg.FACT_ANSWER_REPORTS: bad}))
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    code = cg.main([cg.CMD_ANSWER, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(small.REPO),
                                    f"--{cc.ARG_SOURCE}", str(small.ORG)])
                self.assertEqual(code, cc.CANNOT_RUN, out.getvalue())
                self.assertIn(cg.FACT_ANSWER_REPORTS, out.getvalue())

    def test_a_second_fault_on_the_same_change_request_starts_none(self):
        """work-item-338, check 3: a second fault of the documents gate after an answer of the documents ran, an
        answer while each reviewer that takes part had its newest report below the threshold, starts none, also for
        a person; an answer of an open loop, one before the first report of a reviewer that takes part, and one after
        a report with no severity line is no answer of the documents."""
        ran = [{cg.ANSWER_CODE_REVIEW: "high"}, {cg.ANSWER_INTENT_REVIEW: "none", cg.ANSWER_CODE_REVIEW: "low"}]
        for by in ("factory", "person"):
            with self.subTest(by=by):
                self.assertEqual(self.answer(by=by, **{**FAULT, cg.FACT_ANSWER_REPORTS: ran}), {"start": "false", "reason": DONE})
        for case, items in {"an answer of an open loop": [{cg.ANSWER_INTENT_REVIEW: "medium", cg.ANSWER_CODE_REVIEW: "low"}],
                            "a reviewer with no report before it": [{cg.ANSWER_CODE_REVIEW: "low"}],
                            "a report with no severity line": [{cg.ANSWER_INTENT_REVIEW: None, cg.ANSWER_CODE_REVIEW: "low"}],
                            "no answer": []}.items():
            with self.subTest(case=case):
                self.assertEqual(self.answer(**{**FAULT, cg.FACT_ANSWER_REPORTS: items})["reason"], DOCUMENTS)
        # No fault: the item changes nothing.
        self.assertEqual(self.answer(**{**LOW, cg.FACT_ANSWER_REPORTS: ran}), {"start": "false", "reason": CLOSED})


class Verdict(mbt.Temp):
    def factory(self) -> Path:
        path = self.contract_path()
        path.write_text(path.read_text() + '\n[run]\nanswer_start = "factory"\n')
        return path

    def test_reports_below_the_threshold_are_ready_and_name_no_answer(self):
        """work-item-338, check 2: the verdict of a change request of a run whose newest reports are at `low` is ready,
        prints no line on the small points, and the merge by the verdict of a tier whose approver is `agent` does not
        wait, also at the limit of rounds and with a facts file that holds `small_points_answered`."""
        e = cg.effective(type("Args", (), {"contract": self.factory(), "schema": cc.DEFAULT_SCHEMA, "source": mbt.ORG,
                                           "cache_dir": self.dir / "cache"})())
        self.assertEqual(e.failures, [])
        for case, changes in {"low": {}, "at the limit": {cg.FACT_REVIEW_REPORTS: ["medium", "high", "low"]},
                              "an older collector": {"small_points_answered": False}}.items():
            with self.subTest(case=case):
                facts = {**mbt.PLANNED, **changes}
                ready, reasons, _ = cg.gate_verdict(facts, e)
                self.assertTrue(ready, reasons)
                self.assertFalse([r for r in reasons if "small points" in r], reasons)
                merges, line = cg.merge_decision(facts, e, True, {cg.TIER_APPROVER: cg.APPROVER_AGENT})
                self.assertTrue(merges, line)
        # Through the command: ready, the merge, and no line on the small points.
        path = self.dir / "facts.json"
        path.write_text(json.dumps({**mbt.PLANNED, "small_points_answered": True}))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cg.main([cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(self.factory()),
                            f"--{cc.ARG_SOURCE}", str(mbt.ORG)])
        self.assertEqual(code, cc.PASS, out.getvalue())
        self.assertTrue(out.getvalue().startswith("ready"), out.getvalue())
        self.assertIn("merge: the verdict merges", out.getvalue())
        self.assertNotIn("small points", out.getvalue())


class Facts(unittest.TestCase):
    def test_the_collector_reads_the_reports_before_each_answer(self):
        """work-item-338, check 4: the facts collector writes no `small_points_answered`, and writes the new fact: one
        item for each comment of an answer of an agent, with the severity of the newest report of each reviewer before
        it; a comment of another account gives no item."""
        comments = [answer_comment(),
                    report(cf.REVIEW_MARKER, "medium"), report(cf.CODE_REVIEW_MARKER, "high"),
                    answer_comment(), answer_comment(PERSON),
                    report(cf.REVIEW_MARKER, None), report(cf.CODE_REVIEW_MARKER, "low"),
                    comment(f"{cf.CODE_REVIEW_MARKER}\nCommit: {HEAD}\n\nHighest open severity: blocker\n", PERSON),
                    answer_comment(),
                    comment(f"{cg.RUN_MARKER}\nThe run of the issue.\n")]
        expected = [{}, {cg.ANSWER_INTENT_REVIEW: "medium", cg.ANSWER_CODE_REVIEW: "high"},
                    {cg.ANSWER_INTENT_REVIEW: None, cg.ANSWER_CODE_REVIEW: "low"}]
        self.assertEqual(cf.answer_reports(comments, BOT), expected)
        self.assertEqual(cf.answer_reports([], BOT), [])

        class Host(tfg.FakeHost):
            def pages(self, path: str) -> list:
                return comments if path.endswith("/comments") else super().pages(path)

        facts = cf.collect(tfg.FakeHost.REPO, tfg.FakeHost.NUMBER, {}, [], Host(set()), review_workflow="review-intents.yml",
                           code_review_workflow="review-code.yml")
        self.assertEqual(facts[cg.FACT_ANSWER_REPORTS], expected)
        self.assertNotIn("small_points_answered", facts)
        # The collector read no comments: no fact.
        self.assertNotIn(cg.FACT_ANSWER_REPORTS, cf.collect(tfg.FakeHost.REPO, tfg.FakeHost.NUMBER, {}, [], Host(set())))
        # The gate reads the fact that the collector wrote.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "facts.json"
            path.write_text(json.dumps({**small.FACTS, cg.FACT_ANSWER_REPORTS: expected}))
            self.assertEqual(cg.load_facts(path)[cg.FACT_ANSWER_REPORTS], expected)


class Local(ro.Answer):
    def documents(self) -> None:
        self.contract.write_text(self.contract.read_text() + DOCUMENTS_CONTRACT)

    def test_a_local_run_follows_the_new_rule(self):
        """work-item-338, check 5: in a local run, the facts hold no `small_points_answered` and hold the new fact;
        with each newest report at `low` and no fault, `charter-local --answer` starts no agent and ends with the code
        0; a fault of the documents gate with no open finding starts one answer whose brief names the fault, and not
        a second one; with `review.small_points = "list"`, the points still go into `small-points.md` one time and a
        fault of the documents gate goes to a person."""
        # Each newest report at low, no fault: no agent, the code 0.
        result = self.answer(FAKE_SEVERITIES='["low"]', FAKE_ANSWERS=la.CORRECTED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"decision: {CLOSED}", result.stdout)
        self.assertEqual(self.containers("developer"), [])
        start = cl.Start(self.contract, self.clone, 7)
        facts = cl.local_facts(start, {"number": 12}, {"state": "OPEN"}, ["app.py"], self.head)
        self.assertNotIn("small_points_answered", facts)
        self.assertEqual(facts[cg.FACT_ANSWER_REPORTS], [])
        # A fault of the gate of the documents: one answer, whose brief names the fault; after it the gate still fails,
        # and no second answer starts: a person decides.
        self.setUp()
        self.documents()
        result = self.answer(FAKE_SEVERITIES='["low", "low"]', FAKE_ANSWERS=la.CORRECTED)
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 3, out)
        self.assertIn("decision: answer: round 1 of 3, closed below medium: the gate of the documents fails", result.stdout)
        self.assertIn(f"decision: {DONE}", result.stdout)
        developers = self.containers("developer")
        self.assertEqual(len(developers), 1, out)
        fixed = self.brief_of(developers[0]).split(cr.ANSWER_DATA_LINE)[0]
        self.assertIn(cr.DOCUMENTS_FAULT.strip(), fixed)
        self.assertEqual([r["kind"] for r in self.records()], ["answer"])
        start = cl.Start(self.contract, self.clone, 7)
        facts = cl.local_facts(start, {"number": 12}, {"state": "OPEN"}, ["app.py"], self.origin_head())
        self.assertEqual(facts[cg.FACT_ANSWER_REPORTS], [{cg.ANSWER_CODE_REVIEW: "low"}])
        self.assertNotIn("small_points_answered", facts)
        # The verdict facts hold the fact too, and no `small_points_answered`.
        verdict = cl.verdict_facts(start, {"number": 12}, {"state": "OPEN"}, self.head, self.origin_head(), {})
        self.assertNotIn("small_points_answered", verdict)
        self.assertEqual(verdict[cg.FACT_ANSWER_REPORTS], [{cg.ANSWER_CODE_REVIEW: "low"}])
        # The round for the small points off: the points go into the list one time, no agent starts, and the fault of
        # the gate of the documents goes to a person.
        self.setUp()
        self.round_off()
        self.documents()
        result = self.answer(FAKE_SEVERITIES='["low"]', FAKE_NOTES=ro.NOTES)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("the gate of the documents failed, and the round for the small points is off", result.stdout)
        self.assertEqual(self.containers("developer"), [])
        lines = self.list_lines()
        self.assertEqual(len(lines), 2)
        again = self.answer(FAKE_SEVERITIES='["low"]', FAKE_NOTES=ro.NOTES)
        self.assertEqual(again.returncode, 3, again.stdout + again.stderr)
        self.assertEqual(self.list_lines(), lines)
        self.assertEqual(self.containers("developer"), [])
        # With no fault and the round off, the list is written and the loop ends closed.
        self.setUp()
        self.round_off()
        result = self.answer(FAKE_SEVERITIES='["low"]', FAKE_NOTES=ro.NOTES)
        self.assert_listed(result, 2)
        self.assertEqual(self.containers("developer"), [])


class Code(unittest.TestCase):
    def test_the_parts_of_the_small_points_are_gone(self):
        """work-item-338, check 6: `charter_gate.py` holds no `small_points_at_limit`, no message `small_not_started`,
        `merge_small_first`, `answer_small`, or `answer_small_done`, and no `FACT_SMALL_POINTS`;
        `charter_facts_github.py` holds no `small_points_answered`."""
        gate = (SCRIPTS / "charter_gate.py").read_text()
        for name in ("small_points_at_limit", "small_not_started", "merge_small_first", '"answer_small"',
                     "answer_small_done", "answer_small_no_limit", "FACT_SMALL_POINTS"):
            with self.subTest(name=name):
                self.assertNotIn(name, gate)
        self.assertFalse(hasattr(cg, "small_points_at_limit"))
        self.assertNotIn("answer_small", " ".join(cg.MSG))
        facts = (SCRIPTS / "charter_facts_github.py").read_text()
        self.assertNotIn("small_points_answered", facts)
        self.assertNotIn("SMALL_POINTS_LINE", facts)
        local = (SCRIPTS / "charter_local.py").read_text()
        for name in ("small_points_at_limit", "small_at_limit", "FACT_SMALL_POINTS"):
            with self.subTest(name=name):
                self.assertNotIn(name, local)


class Documents(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """work-item-338, check 7: `docs/product.md` and `docs/contract.md` say that a change request whose newest
        reports are below the threshold is ready with no further answer and that a fault of the documents gate starts
        one answer of its own; `docs/decisions.md` holds the row E42 after E41, dated 2026-12-31, that names E26,
        E23, C12, E28, and B20; both manifests name one version, 0.5.30 or later."""
        product = one_line((ROOT / "docs" / "product.md").read_text())
        for part in ("A change request whose newest reports are below the threshold is ready with no further answer",
                     "A fault of the documents gate with no open finding starts one answer of its own"):
            with self.subTest(file="product.md", part=part):
                self.assertIn(part, product)
        self.assertNotIn("small points get one answer after the loop closes", product)
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ("a change request whose newest reports are below the threshold is ready with no further answer",
                     "### The answer of the documents", "`answer_reports`", "`small=false`", "`documents=true`",
                     "The answer of the documents does not start at the limit, also not for a person",
                     "No answer of the documents ran on this change request before, also for a person",
                     "since the version 0.5.30 no decision reaches them"):
            with self.subTest(file="contract.md", part=part):
                self.assertIn(part, contract)
        for gone in ("merge: no merge yet: the answer on the small points", "answer on the small points: not started",
                     "`small_points_at_limit`"):
            with self.subTest(gone=gone):
                self.assertNotIn(gone, contract)
        rows = [line for line in (ROOT / "docs" / "decisions.md").read_text().splitlines() if line.startswith("| E")]
        ids = [row.split("|")[1].strip() for row in rows]
        self.assertEqual(ids[ids.index("E41") + 1], "E42")
        row = rows[ids.index("E42")]
        self.assertTrue(row.endswith("| 2026-12-31 |"), row)
        for name in ("E26", "E23", "C12", "E28", "B20", "#331"):
            with self.subTest(row=name):
                self.assertIn(name, row)
        versions = {json.loads((ROOT / part / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for part in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        self.assertGreaterEqual(tuple(int(n) for n in versions.pop().split(".")), (0, 5, 30))


if __name__ == "__main__":
    unittest.main()
