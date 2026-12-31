"""Tests of the answer of an agent to a failed gate of the documents. Intent: answer-to-the-gate-of-the-documents.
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
import charter_gate as cg  # noqa: E402
import charter_run as cr  # noqa: E402
import test_small_points as small  # noqa: E402
from test_small_points import comment, one_line, report  # noqa: E402
from test_run import run_cli  # noqa: E402
from test_merge_by_tier import Temp  # noqa: E402

WORKFLOWS = ROOT / ".github" / "workflows"
TEMPLATES = ROOT / "charter" / "templates"
FAULT = "The gate of the documents fails for this change request"
FORM = "`No document change: <the reason>`"
BODY = "Closes #7\n\nThe change.\n\n<!-- charter-run -->\nRun: commit=abc1234 turns=20 duration_seconds=84 cost_usd=0.35\n"


class Decision(Temp):
    # The lines of the command `answer` for the facts of a run, as the tests of the small points read them.
    answer = small.Decision.answer

    def test_the_decision_names_the_fault_and_the_fault_starts_an_answer(self):
        """answer-to-the-gate-of-the-documents, check 1, on the rule of ready-below-the-threshold (decision E42): the
        decision on an answer says whether the gate of the documents fails; with no open finding, the fault starts the
        answer of the documents, with `small=false`, and the reason names the gate; not a second time; with a reason
        in the text, or with a changed necessary document, the decision names no fault, and reports below the
        threshold start no answer."""
        none = {cg.FACT_REVIEW_REPORTS: ["none"], cg.FACT_CODE_REVIEW_REPORTS: ["none"]}
        gate = "answer: round 2 of 3, closed below medium: the gate of the documents fails"
        # An open finding and a fault: the answer of the loop starts, and the decision names the fault.
        lines = self.answer(**{cg.FACT_REASON: None, cg.FACT_REVIEW_REPORTS: ["medium"]})
        self.assertEqual((lines["start"], lines["small"], lines["documents"]), ("true", "false", "true"))
        # A report at low and a fault: the answer of the documents.
        lines = self.answer(**{cg.FACT_REASON: None})
        self.assertEqual((lines["start"], lines["small"], lines["documents"], lines["reason"]), ("true", "false", "true", gate))
        # The fault alone.
        lines = self.answer(**{cg.FACT_REASON: None, **none})
        self.assertEqual((lines["start"], lines["small"], lines["documents"]), ("true", "false", "true"))
        self.assertTrue(lines["reason"].endswith("closed below medium: the gate of the documents fails"), lines["reason"])
        # Not a second time: an answer that ran with each newest report below the threshold.
        lines = self.answer(**{cg.FACT_REASON: None, cg.FACT_ANSWER_REPORTS: [{cg.ANSWER_INTENT_REVIEW: "none", cg.ANSWER_CODE_REVIEW: "low"}], **none})
        self.assertEqual(lines, {"start": "false", "reason": "no answer: the gate of the documents fails, and the answer of "
                                                             "the documents ran on this change request already: a person decides"})
        # No fault: a reason in the text, a changed necessary document, and no changed file under a code path.
        for name, changes in (("a reason", {}), ("a changed document", {cg.FACT_REASON: None, cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md"]})):
            with self.subTest(case=name):
                self.assertEqual(self.answer(**changes, **{cg.FACT_CODE_REVIEW_REPORTS: ["medium"]})["documents"], "false")
                self.assertEqual(self.answer(**changes, **none), {"start": "false", "reason": "no answer: no reviewer has an open finding at medium or above"})
        # No changed file under a code path: no fault, and reports at `none` start no answer.
        self.assertEqual(self.answer(**{cg.FACT_REASON: None, cg.FACT_CHANGED_FILES: ["plans/a.md"], **none}),
                         {"start": "false", "reason": "no answer: no reviewer has an open finding at medium or above"})
        # A person starts each answer: the factory starts none for the fault.
        self.assertEqual(self.answer(start=None, **{cg.FACT_REASON: None, **none})["start"], "false")


class Brief(Temp):
    def brief(self, *flags: str) -> str:
        issue, comments, out = self.dir / "issue.json", self.dir / "comments.json", self.dir / "brief.md"
        issue.write_text(json.dumps({"number": 7, "title": "A user sees the list", "body": "Goal.\n", "state": "OPEN"}))
        comments.write_text(json.dumps([comment(report(cf.CODE_REVIEW_MARKER, "low"))]))
        code, printed = run_cli("brief", "--issue", str(issue), "--intent", "intents/work-item-7.md", "--reports", str(comments),
                                "--threshold", "medium", "--out", str(out), *flags)
        self.assertEqual(code, cc.PASS, printed)
        text = out.read_text()
        return text[:text.index(cr.ANSWER_DATA_LINE)]

    def test_the_brief_names_the_fault_and_the_two_ways(self):
        """answer-to-the-gate-of-the-documents, check 2: with the flag, the brief of an answer and the brief of the
        answer on the small points name the fault, the two ways to answer it, and the form of the line, before
        the paragraph on the sandbox and so before the line that marks the data; without the flag they do not."""
        for flags in ((), ("--small",), ("--corrected",)):
            with self.subTest(flags=flags):
                fixed = self.brief(*flags, "--documents")
                text = one_line(fixed)
                for part in (FAULT, "change that document", FORM, "`documents.necessary`",
                             "The reviewer of the code reads each necessary document against the change"):
                    self.assertIn(part, text)
                self.assertLess(fixed.index(FAULT), fixed.index(cr.SANDBOX_START))
                self.assertEqual(fixed.count(FAULT), 1)
                self.assertNotIn("{", fixed.replace("${{", ""))
                plain = self.brief(*flags)
                self.assertNotIn(FAULT, plain)
                self.assertEqual(fixed.replace(cr.DOCUMENTS_FAULT, ""), plain)


class Text(Temp):
    def body(self, text: str, answers: str, changed: bytes = b"", *more: str) -> tuple[int, str]:
        (self.dir / "body.md").write_text(text)
        (self.dir / "answers.md").write_text(answers)
        (self.dir / "changed").write_bytes(changed)
        return run_cli("body", "--body", str(self.dir / "body.md"), "--answers", str(self.dir / "answers.md"),
                       "--changed", str(self.dir / "changed"), *more)

    def test_the_line_of_the_reason_reaches_the_text(self):
        """answer-to-the-gate-of-the-documents, check 3: a line `No document change:` of the answers goes into a
        text that holds none, with the words that name the agent, and the gate of the documents reads it there;
        an answer with this line alone and no changed path is an answer; of two such lines the first one goes; a
        text that holds a reason gets no second one; an answer with no such line adds none."""
        answers = "No document change: the change is inside the function, and no document names it\nNo document change: a second one\n"
        code, out = self.body(BODY, answers)
        self.assertEqual(code, cc.PASS, out)
        line = "No document change: by the agent of a run: the change is inside the function, and no document names it"
        self.assertEqual(out, BODY.rstrip() + f"\n\n{line}\n")
        self.assertEqual(cf.recorded_reason(out), "by the agent of a run: the change is inside the function, and no document names it")
        self.assertEqual(cf.finding_lines(out), ([], []))
        # The agent cannot double the words.
        code, out = self.body(BODY, "No document change: By the agent of a run: x\n")
        self.assertIn("\nNo document change: by the agent of a run: x\n", out)
        # With a dropped finding, and in the answer on the small points with its line of the counts.
        code, out = self.body(BODY, "Dropped finding: the port: the intent names 8080\nNo document change: no document names the port\n", b"", "--small")
        self.assertEqual(code, cc.PASS, out)
        for part in ("Dropped finding: by the agent of a run: the port: the intent names 8080\nNo document change: by the agent of a run: no document names the port\n",
                     "Small points: 0 corrected, 1 dropped, 0 moved"):
            self.assertIn(part, out)
        # A text that holds a reason, of a person or of an earlier answer, gets no second one.
        held = BODY + "\nNo document change: the leader says so\n"
        code, out = self.body(held, "No document change: another reason\n", b"src/a.py\0")
        self.assertEqual((code, out), (cc.PASS, held))
        # No such line in the answers: none is added, and an answer that changed no path and holds no line of a
        # dropped finding or of a reason is no answer, as before.
        code, out = self.body(BODY, "Corrected: the name: renamed\n", b"src/a.py\0")
        self.assertEqual((code, out), (cc.PASS, BODY))
        code, out = self.body(BODY, "Corrected: the name: renamed\n")
        self.assertEqual(code, cc.FAIL, out)


class Workflow(unittest.TestCase):
    def test_the_workflow_gives_the_fault_to_the_brief(self):
        """answer-to-the-gate-of-the-documents, check 4: in the workflow `run` and in its template, the job of the
        decision gives the line `documents` as an output, and the step of the brief of the developer gives the
        flag to the command only when that output is `true`."""
        for name in ("this workflow", "the template"):
            text = ((WORKFLOWS if name == "this workflow" else TEMPLATES) / "run.yml").read_text()
            with self.subTest(file=name):
                self.assertEqual(text.count("      documents: ${{ steps.answer.outputs.documents }}\n"), 1)
                self.assertEqual(text.count("          DOCUMENTS: ${{ needs.decide.outputs.documents }}\n"), 1)
                self.assertEqual(text.count('            if [ "${DOCUMENTS:-}" = "true" ]; then KIND+=(--documents); fi\n'), 1)
                flag = text.index('KIND+=(--documents)')
                self.assertLess(flag, text.index('--out "$RUN/brief.md" "${CORRECTED[@]}" "${KIND[@]}"'))
                # work-item-334, check 2: the list of the flags starts empty, with no flag of the small points before it.
                self.assertLess(text.index("            KIND=()\n", flag - 300), flag)
                self.assertNotIn("--small", text)


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """answer-to-the-gate-of-the-documents, check 5: the contract document says that an answer reads the failed
        gate of the documents, the two ways to answer it, and that the fault alone starts the answer of the documents
        (decision E42); the decisions hold the row E26; both manifests name one version, 0.3.48 or later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ("the gate of the documents fails for the change request", "`documents=true`", "`--documents`",
                     "`No document change: by the agent of a run: <reason>`", "the fault alone starts one answer of the developer, the answer of the documents",
                     "Needs the version 0.3.48"):
            with self.subTest(file="contract.md", part=part):
                self.assertIn(part, contract)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        row = [line for line in decisions.splitlines() if line.startswith("| E26 |")]
        self.assertEqual(len(row), 1)
        for part in ("gate of the documents", "No document change", "2026-12-03"):
            with self.subTest(file="decisions.md", part=part):
                self.assertIn(part, row[0])
        versions = [json.loads((ROOT / part / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for part in ("charter", "charter-practices")]
        self.assertEqual(len(set(versions)), 1, versions)
        self.assertGreaterEqual(tuple(int(n) for n in versions[0].split(".")), (0, 3, 48))


if __name__ == "__main__":
    unittest.main()
