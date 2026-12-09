"""Tests of the gates. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
import charter_check as cc  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_setup as cs  # noqa: E402

SAMPLES = ROOT / "tests" / "samples"
ORG = SAMPLES / "organization.toml"
REPO = SAMPLES / "repo.toml"

# The added text of a collector of the version 0.3.61 or later, with nothing in it: the gate `private` passes, and
# the merge by the verdict does not stop at it.
NO_ADDED_TEXT = {cg.ADDED_LINES: [], cg.ADDED_NOT_READ: [], cg.ADDED_TITLE: "", cg.ADDED_TEXT: "", cg.ADDED_COMMITS: []}
FACTS_READY = {
    cg.FACT_CHANGE_REQUEST: 23,
    cg.FACT_LINKED_ISSUES: [{cg.ISSUE_NUMBER: 22, cg.ISSUE_STATE: cg.STATE_OPEN}],
    cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md"],
    cg.FACT_REASON: None,
    cg.FACT_UNRESOLVED_THREADS: 0,
    cg.FACT_APPROVALS: ["alice"],
    cg.FACT_CHECKS: {"tests": cg.CHECK_PASS, "quality": cg.CHECK_PASS},
    cg.FACT_ADDED_TEXT: NO_ADDED_TEXT,
}


def run(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cg.main(list(argv))
    return code, out.getvalue()


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def facts(self, **changes) -> Path:
        path = self.dir / "facts.json"
        path.write_text(json.dumps({**FACTS_READY, **changes}))
        return path

    def contract_args(self) -> list[str]:
        return [f"--{cc.ARG_CONTRACT}", str(REPO), f"--{cc.ARG_SOURCE}", str(ORG)]


class Link(Temp):
    def test_open_linked_issue_passes(self):
        """gates, check 1."""
        code, out = run(cg.CMD_LINK, f"--{cg.ARG_FACTS}", str(self.facts()))
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("links the open issue [22]", out)

    def test_no_linked_issue_fails(self):
        """gates, check 1."""
        code, out = run(cg.CMD_LINK, f"--{cg.ARG_FACTS}", str(self.facts(**{cg.FACT_LINKED_ISSUES: []})))
        self.assertEqual(code, cc.FAIL)
        self.assertIn(cg.msg("no_linked_issue"), out)

    def test_closed_linked_issue_fails(self):
        """gates, check 1."""
        closed = [{cg.ISSUE_NUMBER: 22, cg.ISSUE_STATE: "closed"}]
        code, out = run(cg.CMD_LINK, f"--{cg.ARG_FACTS}", str(self.facts(**{cg.FACT_LINKED_ISSUES: closed})))
        self.assertEqual(code, cc.FAIL)
        self.assertIn("no open issue", out)

    def test_malformed_issue_entry_cannot_run(self):
        """gates, check 1: a wrong value gives exit code 2 with the cause."""
        path = self.facts(**{cg.FACT_LINKED_ISSUES: [{"id": 22}]})
        code, out = run(cg.CMD_LINK, f"--{cg.ARG_FACTS}", str(path))
        self.assertEqual(code, cc.CANNOT_RUN)
        self.assertIn(f"wrong value for {cg.FACT_LINKED_ISSUES}", out)

    def test_facts_file_without_a_key_cannot_run(self):
        """gates, check 1: a broken facts file gives exit code 2 with the cause."""
        path = self.dir / "facts.json"
        path.write_text(json.dumps({cg.FACT_CHANGE_REQUEST: 1}))
        code, out = run(cg.CMD_LINK, f"--{cg.ARG_FACTS}", str(path))
        self.assertEqual(code, cc.CANNOT_RUN)
        self.assertIn(f"{cc.OUT_CANNOT_RUN}: the facts file has no key", out)


class Documents(Temp):
    def test_document_changed_with_code_passes(self):
        """gates, check 1. The sample contract watches src/** and needs docs/product.md."""
        code, out = run(cg.CMD_DOCUMENTS, f"--{cg.ARG_FACTS}", str(self.facts()), *self.contract_args())
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("a necessary document changed", out)

    def test_no_code_change_passes(self):
        """gates, check 1."""
        path = self.facts(**{cg.FACT_CHANGED_FILES: ["README.md"]})
        code, out = run(cg.CMD_DOCUMENTS, f"--{cg.ARG_FACTS}", str(path), *self.contract_args())
        self.assertEqual(code, cc.PASS, out)

    def test_code_changed_without_document_or_reason_fails(self):
        """gates, check 1."""
        path = self.facts(**{cg.FACT_CHANGED_FILES: ["src/app.py"]})
        code, out = run(cg.CMD_DOCUMENTS, f"--{cg.ARG_FACTS}", str(path), *self.contract_args())
        self.assertEqual(code, cc.FAIL)
        self.assertIn("no necessary document changed and no reason is recorded", out)

    def test_no_code_paths_declared_is_said(self):
        """gates, check 1: a contract without code paths passes and says so."""
        text = REPO.read_text().replace('code_paths = ["src/**"]\n', "")
        contract = self.dir / "repo.toml"
        contract.write_text(text)
        path = self.facts(**{cg.FACT_CHANGED_FILES: ["src/app.py"]})
        code, out = run(cg.CMD_DOCUMENTS, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(contract), f"--{cc.ARG_SOURCE}", str(ORG))
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("declares no code paths", out)

    def test_code_changed_with_a_recorded_reason_passes(self):
        """gates, check 1."""
        path = self.facts(**{cg.FACT_CHANGED_FILES: ["src/app.py"], cg.FACT_REASON: "the change alters no behavior"})
        code, out = run(cg.CMD_DOCUMENTS, f"--{cg.ARG_FACTS}", str(path), *self.contract_args())
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("the recorded reason: the change alters no behavior", out)


class Quality(Temp):
    def contract_with(self, commands: list[str]) -> Path:
        text = REPO.read_text().replace('quality = ["python3 -m unittest discover -s tests"]',
                                        "quality = " + json.dumps(commands))
        path = self.dir / "repo.toml"
        path.write_text(text)
        return path

    def test_passing_commands_pass(self):
        """gates, check 1."""
        contract = self.contract_with(["python3 -c pass", "python3 -c 'import sys; sys.exit(0)'"])
        code, out = run(cg.CMD_QUALITY, f"--{cc.ARG_CONTRACT}", str(contract), f"--{cc.ARG_SOURCE}", str(ORG))
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(out.count(f"{cc.OUT_PASS}: {cg.CMD_QUALITY}: passed:"), 2)

    def test_failing_command_fails_and_names_it(self):
        """gates, check 1."""
        contract = self.contract_with(["python3 -c pass", "python3 -c 'import sys; sys.exit(3)'"])
        code, out = run(cg.CMD_QUALITY, f"--{cc.ARG_CONTRACT}", str(contract), f"--{cc.ARG_SOURCE}", str(ORG))
        self.assertEqual(code, cc.FAIL)
        self.assertIn("failed with exit code 3: python3 -c 'import sys; sys.exit(3)'", out)

    def test_shell_syntax_is_refused_with_a_clear_message(self):
        """gates, check 1."""
        contract = self.contract_with(["python3 -c pass && python3 -c pass"])
        code, out = run(cg.CMD_QUALITY, f"--{cc.ARG_CONTRACT}", str(contract), f"--{cc.ARG_SOURCE}", str(ORG))
        self.assertEqual(code, cc.FAIL)
        self.assertIn("shell syntax is not supported", out)

    def test_output_of_a_failed_check_is_shown(self):
        """gates, check 1."""
        contract = self.contract_with(["python3 -c 'print(\"the cause\"); raise SystemExit(2)'"])
        code, out = run(cg.CMD_QUALITY, f"--{cc.ARG_CONTRACT}", str(contract), f"--{cc.ARG_SOURCE}", str(ORG))
        self.assertEqual(code, cc.FAIL)
        self.assertIn("the cause", out)

    def test_repo_only_needs_no_source(self):
        """gates, check 1: a run without access to the organization source."""
        contract = self.contract_with(["python3 -c pass"])
        code, out = run(cg.CMD_QUALITY, f"--{cc.ARG_CONTRACT}", str(contract), "--repo-only")
        self.assertEqual(code, cc.PASS, out)

    def test_repo_only_refuses_an_organization_file(self):
        """code-host, check 1."""
        code, out = run(cg.CMD_QUALITY, f"--{cc.ARG_CONTRACT}", str(ORG), "--repo-only")
        self.assertEqual(code, cc.CANNOT_RUN)
        self.assertIn("not a repo contract", out)

    def test_missing_program_fails_and_names_it(self):
        """gates, check 1."""
        contract = self.contract_with(["no-such-program-xyz --version"])
        code, out = run(cg.CMD_QUALITY, f"--{cc.ARG_CONTRACT}", str(contract), f"--{cc.ARG_SOURCE}", str(ORG))
        self.assertEqual(code, cc.FAIL)
        self.assertIn("cannot run: no-such-program-xyz", out)


class Verdict(Temp):
    def verdict(self, **changes) -> tuple[int, str]:
        return run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**changes)), *self.contract_args())

    def test_ready(self):
        """gates, check 1."""
        code, out = self.verdict()
        self.assertEqual(code, cc.PASS, out)
        self.assertTrue(out.startswith(cg.VERDICT_READY + "\n"))
        self.assertIn("tier low: review light, the engineer merges (['alice'])", out)

    def test_high_tier_for_a_protected_file(self):
        """gates, check 1: the first declared tier that matches a file applies."""
        code, out = self.verdict(**{cg.FACT_CHANGED_FILES: ["scripts/x.py", "docs/product.md"]})
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("tier high: review deep, the leader merges (['alice'])", out)

    def test_tier_order_comes_from_the_repo_contract(self):
        """gates, check 1: an organization file that declares a lower tier first does not change the order."""
        org = self.dir / "org.toml"
        org.write_text(ORG.read_text().replace("[tiers.high]\n", "[tiers.low]\nreview = \"light\"\n\n[tiers.high]\n"))
        path = self.facts(**{cg.FACT_CHANGED_FILES: ["scripts/x.py", "docs/product.md"]})
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(REPO), f"--{cc.ARG_SOURCE}", str(org))
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("tier high:", out)

    def test_approvals_are_named_as_not_checked(self):
        """gates, check 1: the decision of iteration 1 is visible in the output."""
        code, out = self.verdict()
        self.assertIn("approvals are not checked in this version", out)

    def test_not_ready_names_each_reason(self):
        """gates, check 1."""
        code, out = self.verdict(**{
            cg.FACT_LINKED_ISSUES: [],
            cg.FACT_CHANGED_FILES: ["src/app.py"],
            cg.FACT_UNRESOLVED_THREADS: 2,
            cg.FACT_CHECKS: {"tests": cg.CHECK_PASS, "quality": "fail"},
        })
        self.assertEqual(code, cc.FAIL)
        self.assertTrue(out.startswith(cg.VERDICT_NOT_READY + "\n"))
        for expected in ("links no issue", "no reason is recorded", "checks not passed: ['quality']",
                         "2 unresolved review threads"):
            self.assertIn(expected, out)

    def test_first_line_is_the_verdict_and_exit_code_matches(self):
        """gates, check 2."""
        code, out = self.verdict()
        self.assertEqual((code, out.splitlines()[0]), (cc.PASS, cg.VERDICT_READY))
        code, out = self.verdict(**{cg.FACT_UNRESOLVED_THREADS: 1})
        self.assertEqual((code, out.splitlines()[0]), (cc.FAIL, cg.VERDICT_NOT_READY))

    def test_json_verdict(self):
        """gates, check 2: the JSON form for the evidence record."""
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts()), *self.contract_args(), f"--{cc.ARG_JSON}")
        self.assertEqual(code, cc.PASS, out)
        data = json.loads(out)
        self.assertEqual(data[cg.JSON_KEY_VERDICT], cg.VERDICT_READY)
        self.assertEqual(data[cg.JSON_KEY_TIER], "low")
        self.assertEqual([g[cg.JSON_KEY_GATE] for g in data[cg.JSON_KEY_GATES]], [cg.CMD_LINK, cg.CMD_DOCUMENTS, cg.CMD_PRIVATE])

    def test_plan_before_code(self):
        """plan-before-the-code, check 1."""
        with_flag = self.dir / "repo-with-plan-flag.toml"
        with_flag.write_text(REPO.read_text() + f"\n[build]\n{cg.FIELD_PLAN_BEFORE_CODE.split('.')[1]} = true\n")
        args = [f"--{cc.ARG_CONTRACT}", str(with_flag), f"--{cc.ARG_SOURCE}", str(ORG)]
        intent = {cg.INTENT_PATH: "intents/app.md", cg.INTENT_PLAN: False}

        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**{cg.FACT_INTENTS: [intent]})), *args)
        self.assertEqual(code, cc.FAIL)
        self.assertIn("plan: `plans/app.md` is missing", out)

        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**{cg.FACT_INTENTS: [{**intent, cg.INTENT_PLAN: True}]})), *args)
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("plan: plans/app.md exists", out)

        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts()), *args)
        self.assertEqual(code, cc.FAIL)
        self.assertIn("plan: no linked issue names an intent", out)

        intents_only = {cg.FACT_CHANGED_FILES: ["intents/app.md"]}
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**intents_only)), *args)
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("plan: not needed, the change is the Plan phase", out)

        code, out = self.verdict(**{cg.FACT_INTENTS: [intent]})     # the sample contract has no flag
        self.assertEqual(code, cc.PASS, out)
        self.assertNotIn("plan:", out)

    def test_a_removed_intent_needs_no_plan(self):
        """plan-before-the-code, check 4 (#71): a change request that renames an intent and its plan is ready;
        the old path needs no plan, and the reasons name both files. A deletion alone is ready too. A path
        that the change request does not touch still needs its plan."""
        with_flag = self.dir / "repo-with-plan-flag.toml"
        with_flag.write_text(REPO.read_text() + f"\n[build]\n{cg.FIELD_PLAN_BEFORE_CODE.split('.')[1]} = true\n")
        args = [f"--{cc.ARG_CONTRACT}", str(with_flag), f"--{cc.ARG_SOURCE}", str(ORG)]
        old = {cg.INTENT_PATH: "intents/a.md", cg.INTENT_PLAN: False, cg.INTENT_REMOVED: True}
        new = {cg.INTENT_PATH: "intents/b.md", cg.INTENT_PLAN: True, cg.INTENT_REMOVED: False}
        wrong = {cg.INTENT_PATH: "intents/gatez.md", cg.INTENT_PLAN: False}

        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**{cg.FACT_INTENTS: [old, new]})), *args)
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("plan: plans/b.md exists", out)
        self.assertIn("plan: intents/a.md is removed by the change request, no plan needed", out)

        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**{cg.FACT_INTENTS: [old]})), *args)
        self.assertEqual(code, cc.PASS, out)

        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**{cg.FACT_INTENTS: [old, wrong]})), *args)
        self.assertEqual(code, cc.FAIL)
        self.assertIn("plan: `plans/gatez.md` is missing", out)


class ReviewLoop(Temp):
    """The sample repo: review_loop 3, threshold medium."""

    def verdict(self, **changes) -> str:
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**changes)), *self.contract_args())
        self.assertEqual(code, cc.PASS, out)     # shadow mode: the loop changes no verdict
        return out

    def test_no_review_yet(self):
        """review-loop, check 3."""
        self.assertIn("review loop: no review yet", self.verdict())
        self.assertIn("review loop: no review yet", self.verdict(**{cg.FACT_REVIEW_ROUNDS: 0, cg.FACT_REVIEW_SEVERITY: None}))

    def test_open_below_the_limit(self):
        """review-loop, check 3."""
        out = self.verdict(**{cg.FACT_REVIEW_ROUNDS: 1, cg.FACT_REVIEW_SEVERITY: "high"})
        self.assertIn("review loop: round 1 of 3, highest open severity high: a finding at medium or above keeps the loop open", out)

    def test_limit_reached_a_person_decides(self):
        """review-loop, check 3."""
        out = self.verdict(**{cg.FACT_REVIEW_ROUNDS: 3, cg.FACT_REVIEW_SEVERITY: "medium"})
        self.assertIn("review loop: round 3 of 3, highest open severity medium: the limit is reached, a person decides", out)

    def test_closed_below_the_threshold(self):
        """review-loop, check 3."""
        for severity in ("low", "none"):
            with self.subTest(severity=severity):
                out = self.verdict(**{cg.FACT_REVIEW_ROUNDS: 2, cg.FACT_REVIEW_SEVERITY: severity})
                self.assertIn(f"review loop: round 2 of 3, highest open severity {severity}: the loop is closed", out)

    def test_a_report_without_the_line_still_shows_the_round(self):
        """review-loop, check 3."""
        out = self.verdict(**{cg.FACT_REVIEW_ROUNDS: 2, cg.FACT_REVIEW_SEVERITY: None})
        self.assertIn("review loop: round 2 of 3, no severity line in the report", out)

    def test_a_wrong_severity_or_count_cannot_run(self):
        """review-loop, check 3: the facts are validated."""
        for changes in ({cg.FACT_REVIEW_SEVERITY: "huge"}, {cg.FACT_REVIEW_ROUNDS: -1}, {cg.FACT_REVIEW_ROUNDS: "3"}):
            with self.subTest(changes=changes):
                code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**changes)), *self.contract_args())
                self.assertEqual(code, cc.CANNOT_RUN)
                self.assertIn("wrong value", out)


class Record(Temp):
    def test_record_has_the_documented_form(self):
        """evidence-record, check 1."""
        record = self.dir / "record.json"
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts()), *self.contract_args(),
                        f"--{cg.ARG_RECORD}", str(record), "--scripts-version", "abc123")
        self.assertEqual(code, cc.PASS, out)
        self.assertTrue(out.startswith(cg.VERDICT_READY + "\n"))
        data = json.loads(record.read_text())
        for key in cg.RECORD_KEYS + (cg.JSON_KEY_VERDICT, cg.JSON_KEY_SOURCE, cg.JSON_KEY_REASONS, cg.JSON_KEY_TIER,
                                     cg.JSON_KEY_APPROVER, cg.JSON_KEY_MERGES, cg.JSON_KEY_GATES, cg.FACT_CHECKS):
            self.assertIn(key, data)
        self.assertEqual(data[cg.RECORD_KEYS[0]], cg.RECORD_FORM)
        self.assertEqual(data[cg.RECORD_KEYS[1]], 23)
        self.assertEqual(data[cg.RECORD_KEYS[3]], "abc123")
        self.assertEqual(data[cg.RECORD_KEYS[4]], [])
        self.assertEqual(data[cg.RECORD_KEYS[5]], [])
        self.assertEqual(data[cg.FACT_REVIEW_ROUNDS], 0)
        self.assertIsNone(data[cg.FACT_REVIEW_SEVERITY])
        self.assertRegex(data[cg.RECORD_KEYS[2]], r"^\d{4}-\d{2}-\d{2}T")

    def test_false_failures_of_the_facts_are_in_the_record(self):
        """evidence-record, check 2."""
        record = self.dir / "record.json"
        facts = self.facts(**{cg.FACT_FALSE_FAILURES: [{cg.JSON_KEY_GATE: "documents", "reason": "the gate misread a path"}]})
        code, _ = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(facts), *self.contract_args(), f"--{cg.ARG_RECORD}", str(record))
        self.assertEqual(code, cc.PASS)
        self.assertEqual(json.loads(record.read_text())[cg.RECORD_KEYS[4]][0]["reason"], "the gate misread a path")


class Patterns(unittest.TestCase):
    def test_star_stays_in_one_segment_and_double_star_crosses(self):
        """gates, check 1: the pattern language of paths. reason-next-to-the-part, check 11: the matcher
        lives in the checker, and the gate calls it there."""
        cases = [
            ("src/*", "src/x.py", True), ("src/*", "src/a/b.py", False),
            ("*.py", "x.py", True), ("*.py", "a/x.py", False),
            ("scripts/**", "scripts/x.py", True), ("scripts/**", "scripts/a/b.py", True),
            ("docs/**/*.md", "docs/b.md", True), ("docs/**/*.md", "docs/a/b.md", True), ("docs/**/*.md", "docs/a/b.txt", False),
            ("**", "any/where.txt", True), ("charter.toml", "charter.toml", True), ("charter.toml", "x/charter.toml", False),
        ]
        for pattern, file, expected in cases:
            with self.subTest(pattern=pattern, file=file):
                self.assertEqual(cc.matches(file, [pattern]), expected)


class NoModel(unittest.TestCase):
    def test_the_gate_script_imports_no_network_or_model_library(self):
        """gates, check 3."""
        text = (ROOT / "charter" / "scripts" / "charter_gate.py").read_text()
        for name in ("anthropic", "openai", "urllib", "http.client", "requests", "socket"):
            self.assertNotIn(f"import {name}", text)
            self.assertNotIn(f"from {name}", text)


class PlanPlace(Temp):
    SETUP_FLAGS = ["--repo", "sample", "--source", "https://example.com/org/rules", "--source-version", "v1",
                   "--leader", "alice", "--quality", "python3 -m unittest discover -s tests"]

    def test_the_plan_of_an_intent_is_in_the_plans_folder(self):
        """plan-tier, check 1."""
        self.assertEqual(cg.plan_of("intents/app.md"), "plans/app.md")
        self.assertEqual(cg.plan_of("intents/sub/app.md"), "plans/sub/app.md")
        self.assertEqual(cg.old_plan_of("intents/app.md"), "intents/app.plan.md")
        self.assertEqual(cg.old_plan_of("intents/sub/app.md"), "intents/sub/app.plan.md")

    def test_the_missing_plan_names_the_new_place(self):
        """plan-tier, check 2: the message names the new place, and the old place that counts too."""
        with_flag = self.dir / "repo-with-plan-flag.toml"
        with_flag.write_text(REPO.read_text() + f"\n[build]\n{cg.FIELD_PLAN_BEFORE_CODE.split('.')[1]} = true\n")
        args = [f"--{cc.ARG_CONTRACT}", str(with_flag), f"--{cc.ARG_SOURCE}", str(ORG)]
        intent = {cg.INTENT_PATH: "intents/app.md", cg.INTENT_PLAN: False}
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**{cg.FACT_INTENTS: [intent]})), *args)
        self.assertEqual(code, cc.FAIL)
        self.assertIn("plan: `plans/app.md` is missing. A plan at the old place, `intents/app.plan.md`, counts too.", out)

    def verdict_out(self, intent: dict) -> tuple[int, str]:
        with_flag = self.dir / "repo-with-plan-flag.toml"
        with_flag.write_text(REPO.read_text() + f"\n[build]\n{cg.FIELD_PLAN_BEFORE_CODE.split('.')[1]} = true\n")
        args = [f"--{cc.ARG_CONTRACT}", str(with_flag), f"--{cc.ARG_SOURCE}", str(ORG)]
        return run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**{cg.FACT_INTENTS: [intent]})), *args)

    def test_the_verdict_names_the_place_of_the_plan(self):
        """Work item 132, check 2."""
        for found in ("plans/app.md", "intents/app.plan.md"):
            _, out = self.verdict_out({cg.INTENT_PATH: "intents/app.md", cg.INTENT_PLAN: True, cg.INTENT_PLAN_PATH: found})
            self.assertIn(f"plan: {found} exists", out)

    def test_a_fact_with_no_path_of_the_plan_still_reads(self):
        """Work item 132, check 3."""
        code, out = self.verdict_out({cg.INTENT_PATH: "intents/app.md", cg.INTENT_PLAN: True})
        self.assertNotIn("plan: `", out)
        self.assertNotEqual(code, cc.FAIL, out)
        self.assertIn("plan: plans/app.md exists", out)
        self.assertNotIn("plan: `", out)

    def test_a_change_with_its_plan_takes_the_tier_of_its_code(self):
        """plan-tier, check 3: the tiers of the contract that the setup step writes."""
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cs.main([*self.SETUP_FLAGS, "--target", str(self.dir)]), cc.PASS)
        e = cc.effective_contract(self.dir / cs.CONTRACT_FILE, cc.DEFAULT_SCHEMA, ORG, self.dir / "cache")
        self.assertEqual(e.failures, [])
        self.assertEqual(cg.tier_of(["src/app.py", "plans/app.md"], e)[0], "low")
        self.assertEqual(cg.tier_of(["src/app.py", "intents/app.plan.md"], e)[0], "high")

    def test_the_decision_is_recorded(self):
        """plan-tier, check 9: the row D18 with its reason, and the row E10 names it."""
        text = (ROOT / "docs" / "decisions.md").read_text()
        d18 = re.search(r"^\| D18 \| (.+?) \| (.+?) \| 2026-11-20 \|$", text, re.M)
        self.assertIsNotNone(d18, "no row D18")
        self.assertIn("`plans/<part>.md`", d18.group(1))
        self.assertIn("no exclusion", d18.group(2))
        e10 = re.search(r"^\| E10 \| (.+?) \|", text, re.M)
        self.assertIn("Replaced by D18", e10.group(1))

    def test_both_manifests_name_the_version(self):
        """plan-tier, check 10."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 8))


class ReviewRounds(Temp):
    """The sample repo: review_loop 3, threshold medium. The facts carry the reports, as the collector writes them."""
    OPEN = "keeps the loop open"
    CLOSED = "the loop is closed"
    LIMIT = "the limit is reached, a person decides"

    def verdict(self, reports: list, **changes) -> str:
        facts = {cg.FACT_REVIEW_REPORTS: reports, cg.FACT_REVIEW_ROUNDS: len(reports),
                 cg.FACT_REVIEW_SEVERITY: reports[-1] if reports else None, **changes}
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**facts)), *self.contract_args())
        self.assertEqual(code, cc.PASS, out)     # shadow mode: the loop changes no verdict
        return out

    def test_the_round_is_the_number_of_reports_in_the_current_loop(self):
        """review-rounds, check 1."""
        self.assertEqual(cg.current_round(["high", "medium", "blocker"], "medium"), 3)
        self.assertEqual(cg.current_round(["high"], "medium"), 1)
        self.assertEqual(cg.current_round([], "medium"), 0)
        self.assertIn("review loop: round 2 of 3, highest open severity high: a finding at medium", self.verdict(["medium", "high"]))

    def test_a_report_after_a_closed_one_starts_a_new_loop(self):
        """review-rounds, check 1."""
        self.assertEqual(cg.current_round(["high", "low", "medium"], "medium"), 1)
        self.assertEqual(cg.current_round(["high", "none", "high", "medium"], "medium"), 2)
        self.assertEqual(cg.current_round(["high", "medium", "low"], "medium"), 3)     # the closing report ends its own loop
        self.assertEqual(cg.current_round(["medium", "medium"], "high"), 1)            # the threshold of the contract decides
        self.assertEqual(cg.current_round(["medium", "medium"], "medium"), 2)
        out = self.verdict(["high", "low", "low"])
        self.assertIn("review loop: round 1 of 3, 3 reports in all, highest open severity low: " + self.CLOSED, out)

    def test_the_first_review_of_a_plan_is_round_one(self):
        """review-rounds, check 2: the case of the adopter, an intent that used three rounds and closed, then the
        first review of its plan with a medium finding."""
        out = self.verdict(["high", "medium", "low", "medium"])
        self.assertIn("review loop: round 1 of 3, 4 reports in all, highest open severity medium: a finding at medium or above " + self.OPEN, out)

    def test_a_push_after_a_closed_loop_is_no_round_above_the_limit(self):
        """review-rounds, check 2: the case of #57, pushes after a closed loop."""
        for reports in (["high", "medium", "low", "low", "none"], ["high", "high", "high", "none", "low", "none", "low"]):
            with self.subTest(reports=reports):
                out = self.verdict(reports)
                self.assertIn("review loop: round 1 of 3, ", out)
                self.assertIn(self.CLOSED, out)
                self.assertNotRegex(out, r"round [4-9] of 3")

    def test_three_open_reports_reach_the_limit(self):
        """review-rounds, check 3."""
        out = self.verdict(["high", "medium", "high"])
        self.assertIn("review loop: round 3 of 3, highest open severity high: " + self.LIMIT, out)
        out = self.verdict(["low", "high", "medium", "high"])
        self.assertIn("review loop: round 3 of 3, 4 reports in all, highest open severity high: " + self.LIMIT, out)

    def test_a_report_without_a_severity_line_counts_as_open(self):
        """review-rounds, check 3."""
        self.assertEqual(cg.current_round(["high", None, "medium"], "medium"), 3)
        self.assertEqual(cg.current_round([None, None], "medium"), 2)
        out = self.verdict(["high", None, "medium"])
        self.assertIn("review loop: round 3 of 3, highest open severity medium: " + self.LIMIT, out)
        self.assertIn("review loop: round 2 of 3, 3 reports in all, no severity line in the report", self.verdict(["low", "high", None]))

    def test_older_facts_are_read_as_before(self):
        """review-rounds, check 4: a facts file without `review_reports` takes the round from `review_rounds`."""
        older = {cg.FACT_REVIEW_ROUNDS: 2, cg.FACT_REVIEW_SEVERITY: "medium"}
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**older)), *self.contract_args())
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("review loop: round 2 of 3, highest open severity medium: a finding at medium or above " + self.OPEN, out)
        for wrong in (["huge"], "low", [1]):
            with self.subTest(reports=wrong):
                code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**{cg.FACT_REVIEW_REPORTS: wrong})),
                                *self.contract_args())
                self.assertEqual(code, cc.CANNOT_RUN)
                self.assertIn(f"wrong value for {cg.FACT_REVIEW_REPORTS}", out)

    def test_the_record_holds_the_reports_and_the_round(self):
        """review-rounds, check 7."""
        reports = ["high", "low", None, "medium"]
        record = self.dir / "record.json"
        facts = self.facts(**{cg.FACT_REVIEW_REPORTS: reports, cg.FACT_REVIEW_ROUNDS: 4, cg.FACT_REVIEW_SEVERITY: "medium"})
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(facts), *self.contract_args(), f"--{cg.ARG_RECORD}", str(record))
        self.assertEqual(code, cc.PASS, out)
        data = json.loads(record.read_text())
        self.assertEqual(data[cg.FACT_REVIEW_REPORTS], reports)
        self.assertEqual(data[cg.FACT_REVIEW_ROUNDS], 4)
        self.assertEqual(data[cg.RECORD_REVIEW_ROUND], 2)
        self.assertEqual(data[cg.FACT_REVIEW_SEVERITY], "medium")

    def test_the_contract_document_says_what_a_round_is(self):
        """review-rounds, check 9."""
        text = (ROOT / "docs" / "contract.md").read_text()
        section = " ".join(text[text.index("### The review loop"):text.index("## The evidence record")].split())
        for part in ("A round is a report of the reviewer in the current loop", "A loop starts with the first report",
                     "a report without a severity line counts as open", "Each report stays on the change request as its own comment",
                     "fails, is no round"):
            with self.subTest(part=part):
                self.assertIn(part, section)

    def test_both_manifests_name_the_version(self):
        """review-rounds, check 10."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 9))


class CodeReview(Temp):
    """The sample repo: review_loop 3, threshold medium. The facts change `src/app.py`, a file of code."""
    HEAD, OLDER = "1111111111111111111111111111111111111111", "2222222222222222222222222222222222222222"

    def test_the_contract_document_holds_the_section(self):
        """code-reviewer, check 17: the workflow, the facts, the command `tier`, and the built-in review beside it."""
        text = (ROOT / "docs" / "contract.md").read_text()
        section = " ".join(text.split("## The reviewer of the code")[1].split("\n## ")[0].split())
        for part in ("review-code", "`code_review_reports`", "`charter-gate tier --contract", "`review.code_blocks`",
                     "read from the contract of the base branch", "A repo can run them beside the reviewer of Charter"):
            with self.subTest(part=part):
                self.assertIn(part, section)

    def contract(self, blocks: bool | None) -> list[str]:
        """The sample contract, with `review.code_blocks` set to the value, or without the field for None."""
        text = REPO.read_text()
        if blocks is not None:
            text = text.replace('[review]\nthreshold = "medium"\n',
                                f'[review]\nthreshold = "medium"\ncode_blocks = {str(blocks).lower()}\n')
        path = self.dir / "repo-code.toml"
        path.write_text(text)
        return [f"--{cc.ARG_CONTRACT}", str(path), f"--{cc.ARG_SOURCE}", str(ORG)]

    def reviewed(self, reports: list, commit: str | None = HEAD) -> dict:
        return {cg.FACT_CODE_REVIEW_REPORTS: reports, cg.FACT_CODE_REVIEW_COMMIT: commit, cg.FACT_HEAD_COMMIT: self.HEAD}

    def verdict(self, blocks: bool | None, **changes) -> tuple[int, str]:
        return run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**changes)), *self.contract(blocks))

    def test_the_field_is_in_the_schema_and_in_the_contract_document(self):
        """code-reviewer, check 6."""
        fields = cc.load_schema(cc.DEFAULT_SCHEMA)
        self.assertEqual(fields[cg.FIELD_CODE_BLOCKS][cc.ATTR_KIND], "flag")
        self.assertIn(f"| `{cg.FIELD_CODE_BLOCKS}` | flag |", (ROOT / "docs" / "contract.md").read_text())
        code, out = self.verdict(True, **self.reviewed(["low"]))
        self.assertEqual(code, cc.PASS, out)

    def test_the_shadow_period_blocks_nothing(self):
        """code-reviewer, check 7: without the field, and with false."""
        for blocks in (None, False):
            for changes in (self.reviewed(["high"]), self.reviewed(["medium", "blocker"]), self.reviewed([]), {}):
                with self.subTest(blocks=blocks, changes=changes):
                    code, out = self.verdict(blocks, **changes)
                    self.assertEqual(code, cc.PASS, out)
                    self.assertIn("code review: ", out)
                    self.assertIn("the code review blocks nothing", out)
        code, out = self.verdict(None, **self.reviewed(["high"]))
        self.assertIn("code review: round 1 of 3, highest open severity high: a finding at medium or above keeps the loop open", out)

    def test_an_open_finding_at_the_threshold_blocks(self):
        """code-reviewer, check 8."""
        for severity in ("medium", "high", "blocker"):
            with self.subTest(severity=severity):
                code, out = self.verdict(True, **self.reviewed([severity]))
                self.assertEqual(code, cc.FAIL, out)
                self.assertTrue(out.startswith(cg.VERDICT_NOT_READY + "\n"))
                self.assertIn(f"code review: round 1 of 3, highest open severity {severity}: a finding at medium", out)
        code, out = self.verdict(True, **self.reviewed(["low", None]))
        self.assertEqual(code, cc.FAIL, out)
        self.assertIn("code review: round 1 of 3, 2 reports in all, no severity line in the report", out)

    def test_a_change_of_code_without_a_report_blocks(self):
        """code-reviewer, check 8: no report yet, and facts without the code review. With no report yet the
        verdict waits and is not ready to merge: verdict-waits, check 2."""
        code, out = self.verdict(True, **self.reviewed([], None))
        self.assertEqual(code, cg.WAITS, out)
        self.assertIn("code review: no review yet", out)
        code, out = self.verdict(True)
        self.assertEqual(code, cc.FAIL, out)
        self.assertIn("code review: the facts hold no code review", out)

    def test_a_finding_below_the_threshold_does_not_block(self):
        """code-reviewer, check 8."""
        for reports in (["low"], ["none"], ["high", "medium", "low"]):
            with self.subTest(reports=reports):
                code, out = self.verdict(True, **self.reviewed(reports))
                self.assertEqual(code, cc.PASS, out)
                self.assertIn(f"highest open severity {reports[-1]}: the loop is closed", out)
                self.assertNotIn("blocks nothing", out)

    def test_the_limit_of_the_rounds_goes_to_a_person(self):
        """code-reviewer, check 8: with the flag the verdict stays not ready; without it, the line says the same and blocks nothing."""
        code, out = self.verdict(True, **self.reviewed(["high", "medium", "high"]))
        self.assertEqual(code, cc.FAIL, out)
        self.assertIn("code review: round 3 of 3, highest open severity high: the limit is reached, a person decides", out)
        code, out = self.verdict(False, **self.reviewed(["high", "medium", "high"]))
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("the limit is reached, a person decides", out)

    def test_a_change_of_intents_alone_needs_no_code_review(self):
        """code-reviewer, check 9: with the flag too, and with no facts of the code review."""
        for files in (["intents/app.md"], ["intents/app.md", "plans/app.md"], ["plans/sub/app.md"]):
            with self.subTest(files=files):
                code, out = self.verdict(True, **{cg.FACT_CHANGED_FILES: files})
                self.assertEqual(code, cc.PASS, out)
                self.assertIn(cg.msg("code_review_not_needed", intents=cg.INTENTS_DIR, plans=cg.PLANS_DIR), out)
        self.assertTrue(cg.is_code("docs/intents/x.md"))
        self.assertFalse(cg.is_code("plans/app.md"))

    def test_the_record_holds_the_code_review(self):
        """code-reviewer, check 10."""
        reports = ["high", "low", "medium"]
        record = self.dir / "record.json"
        facts = self.facts(**self.reviewed(reports), **{cg.FACT_REVIEW_REPORTS: ["low"]})
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(facts), *self.contract(None), f"--{cg.ARG_RECORD}", str(record))
        self.assertEqual(code, cc.PASS, out)
        data = json.loads(record.read_text())
        self.assertEqual(data[cg.FACT_CODE_REVIEW_REPORTS], reports)
        self.assertEqual(data[cg.CODE_REVIEW_ROUND], 1)
        self.assertEqual(data[cg.CODE_REVIEW_SEVERITY], "medium")
        self.assertEqual(data[cg.FACT_REVIEW_REPORTS], ["low"])
        for key in (cg.FACT_CODE_REVIEW_REPORTS, cg.CODE_REVIEW_ROUND, cg.CODE_REVIEW_SEVERITY):
            self.assertIn(key, cg.RECORD_KEYS)

    def test_both_manifests_name_the_version(self):
        """code-reviewer, check 13."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 10))

    def test_a_report_of_an_older_commit_blocks(self):
        """code-reviewer, check 14: a push after the last report is not reviewed yet, also after a closed loop.
        A report of another commit makes the verdict wait, and a report with no commit makes it not ready:
        verdict-waits, check 2."""
        for commit, expected in ((self.OLDER, cg.WAITS), (None, cc.FAIL)):
            with self.subTest(commit=commit):
                code, out = self.verdict(True, **self.reviewed(["low"], commit))
                self.assertEqual(code, expected, out)
                self.assertIn(f"not the head commit {self.HEAD}: a push after the last report is not reviewed yet", out)
        code, out = self.verdict(False, **self.reviewed(["low"], self.OLDER))
        self.assertEqual(code, cc.PASS, out)

    def test_the_tier_command_prints_the_tier_and_the_depth(self):
        """code-reviewer, check 15: a list with NUL between the paths and a list of lines, with the source and
        with --repo-only; no tier fails."""
        changed = self.dir / "changed"
        cases = (("scripts/x.py\0README.md\0", ["high", "deep"]), ("README.md\n", ["low", "light"]),
                 ("docs/a b.md\0src/app.py\0", ["low", "light"]))
        for text, expected in cases:
            for extra in (self.contract(None), [f"--{cc.ARG_CONTRACT}", str(REPO), "--repo-only"]):
                with self.subTest(text=text, repo_only="--repo-only" in extra):
                    changed.write_text(text)
                    code, out = run(cg.CMD_TIER, *extra, f"--{cg.ARG_CHANGED}", str(changed))
                    self.assertEqual(code, cc.PASS, out)
                    self.assertEqual(out.splitlines(), expected)
        narrow = self.dir / "narrow.toml"
        narrow.write_text(REPO.read_text().replace('paths = ["**"]', 'paths = ["src/**"]'))
        changed.write_text("README.md\n")
        code, out = run(cg.CMD_TIER, f"--{cc.ARG_CONTRACT}", str(narrow), "--repo-only", f"--{cg.ARG_CHANGED}", str(changed))
        self.assertEqual(code, cc.FAIL, out)
        self.assertIn(cg.msg("no_tier"), out)


class VerdictMerges(Temp):
    """The sample repo, with the approver `agent` in the low tier. The facts change `src/app.py`, a file of code."""
    HEAD, OTHER = "1111111111111111111111111111111111111111", "2222222222222222222222222222222222222222"
    MERGES = "merge: the verdict merges"
    PERSON = "merge: a person merges: "

    def contract(self, approver: str = "agent", blocks: bool | None = True) -> list[str]:
        text = REPO.read_text().replace('review = "light"\napprover = "engineer"', f'review = "light"\napprover = "{approver}"')
        if blocks is not None:
            text = text.replace('[review]\nthreshold = "medium"\n', f'[review]\nthreshold = "medium"\ncode_blocks = {str(blocks).lower()}\n')
        path = self.dir / "repo-merge.toml"
        path.write_text(text)
        return [f"--{cc.ARG_CONTRACT}", str(path), f"--{cc.ARG_SOURCE}", str(ORG)]

    def reviewed(self, **changes) -> dict:
        return {cg.FACT_CODE_REVIEW_REPORTS: ["low"], cg.FACT_CODE_REVIEW_COMMIT: self.HEAD, cg.FACT_HEAD_COMMIT: self.HEAD, **changes}

    def verdict(self, contract: list[str], **changes) -> tuple[int, str]:
        return run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**changes)), *contract)

    def merge_lines(self, out: str) -> list[str]:
        return [line.strip() for line in out.splitlines() if line.strip().startswith("merge: ")]

    def test_the_verdict_merges_a_ready_change_of_an_agent_tier(self):
        """verdict-merges, check 1."""
        code, out = self.verdict(self.contract(), **self.reviewed())
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(len(self.merge_lines(out)), 1, out)
        self.assertTrue(self.merge_lines(out)[0].startswith(self.MERGES), out)
        self.assertIn(self.HEAD, self.merge_lines(out)[0])
        lines = [line.strip() for line in out.splitlines()]
        tier = next(i for i, line in enumerate(lines) if line.startswith("tier low:"))
        self.assertTrue(lines[tier + 1].startswith(self.MERGES), out)
        plan = {cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md", "plans/app.md"],
                cg.FACT_REVIEW_REPORTS: ["high", "low"], cg.FACT_REVIEW_COMMIT: self.HEAD}
        code, out = self.verdict(self.contract(), **self.reviewed(**plan))
        self.assertEqual(code, cc.PASS, out)
        self.assertTrue(self.merge_lines(out)[0].startswith(self.MERGES), out)

    def test_a_tier_of_a_person_is_merged_by_a_person(self):
        """verdict-merges, check 2: a tier whose approver is a person, also the high tier of a contract that
        gives the low tier to an agent."""
        for approver in ("engineer", "team_lead", "leader"):
            with self.subTest(approver=approver):
                code, out = self.verdict(self.contract(approver), **self.reviewed())
                self.assertEqual(code, cc.PASS, out)
                self.assertEqual(self.merge_lines(out), [self.PERSON + f"the approver of the tier is {approver}, not agent"])
        code, out = self.verdict(self.contract(), **self.reviewed(**{cg.FACT_CHANGED_FILES: ["scripts/x.py", "docs/product.md"]}))
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("tier high:", out)
        self.assertEqual(self.merge_lines(out), [self.PERSON + "the approver of the tier is leader, not agent"])

    def test_a_change_that_is_not_ready_is_not_merged(self):
        """verdict-merges, check 2: the readiness stays as it was. A verdict that waits for the report on the
        head commit merges nothing either: verdict-waits, check 3."""
        for changes in ({cg.FACT_UNRESOLVED_THREADS: 1}, {cg.FACT_CHECKS: {"tests": "fail"}}, {cg.FACT_LINKED_ISSUES: []},
                        {cg.FACT_CODE_REVIEW_REPORTS: ["high"]}):
            with self.subTest(changes=changes):
                code, out = self.verdict(self.contract(), **self.reviewed(**changes))
                self.assertEqual(code, cc.FAIL, out)
                self.assertTrue(out.startswith(cg.VERDICT_NOT_READY + "\n"))
                self.assertEqual(self.merge_lines(out), [self.PERSON + "the verdict is not ready"])
        code, out = self.verdict(self.contract(), **self.reviewed(**{cg.FACT_CODE_REVIEW_COMMIT: self.OTHER}))
        self.assertEqual(code, cg.WAITS, out)
        self.assertEqual(self.merge_lines(out), [cg.msg("merge_waits")])

    def test_the_shadow_period_of_the_code_review_keeps_the_merge_with_a_person(self):
        """verdict-merges, check 2: without the flag, and with false."""
        for blocks in (None, False):
            with self.subTest(blocks=blocks):
                code, out = self.verdict(self.contract(blocks=blocks), **self.reviewed())
                self.assertEqual(code, cc.PASS, out)
                self.assertEqual(self.merge_lines(out),
                                 [self.PERSON + f"{cg.FIELD_CODE_BLOCKS} is not true, so the code review is in its shadow period"])

    def test_a_plan_without_a_closed_review_at_the_head_commit_is_not_merged(self):
        """verdict-merges, check 2: the newest intent report is open, is missing, has no severity line, or names
        another commit. A missing commit agrees with no other commit, also with no other missing commit."""
        plan = ["src/app.py", "docs/product.md", "plans/app.md"]
        cases = {
            "open": ({cg.FACT_REVIEW_REPORTS: ["medium"], cg.FACT_REVIEW_COMMIT: self.HEAD}, "is open at medium"),
            "open after a closed one": ({cg.FACT_REVIEW_REPORTS: ["low", "high"], cg.FACT_REVIEW_COMMIT: self.HEAD}, "is open at high"),
            "no report": ({cg.FACT_REVIEW_REPORTS: [], cg.FACT_REVIEW_COMMIT: None}, "hold no report"),
            "no facts of the review": ({}, "hold no report"),
            "no severity line": ({cg.FACT_REVIEW_REPORTS: ["low", None], cg.FACT_REVIEW_COMMIT: self.HEAD}, "no severity line"),
            "another commit": ({cg.FACT_REVIEW_REPORTS: ["low"], cg.FACT_REVIEW_COMMIT: self.OTHER}, f"names the commit {self.OTHER}"),
            "no commit": ({cg.FACT_REVIEW_REPORTS: ["low"], cg.FACT_REVIEW_COMMIT: None}, "names the commit None"),
        }
        for name, (review, reason) in cases.items():
            for files in (plan, ["plans/app.md"]):
                with self.subTest(case=name, files=files):
                    code, out = self.verdict(self.contract(), **self.reviewed(**{cg.FACT_CHANGED_FILES: files, **review}))
                    self.assertEqual(code, cc.PASS, out)
                    lines = self.merge_lines(out)
                    self.assertEqual(len(lines), 1, out)
                    self.assertTrue(lines[0].startswith(self.PERSON), out)
                    self.assertIn(reason, lines[0])
        both_absent = {cg.FACT_REVIEW_REPORTS: ["low"], cg.FACT_CODE_REVIEW_COMMIT: None, cg.FACT_HEAD_COMMIT: None}
        for files in (plan, ["plans/app.md"]):
            with self.subTest(case="no head commit and no review commit", files=files):
                facts = {**self.reviewed(**{cg.FACT_CHANGED_FILES: files, **both_absent})}
                del facts[cg.FACT_HEAD_COMMIT]
                code, out = self.verdict(self.contract(), **facts)
                self.assertEqual(code, cc.PASS, out)
                self.assertEqual(len(self.merge_lines(out)), 1, out)
                self.assertTrue(self.merge_lines(out)[0].startswith(self.PERSON), out)
        code, out = self.verdict(self.contract(), **self.reviewed(**{cg.FACT_REVIEW_COMMIT: 7}))
        self.assertEqual(code, cc.CANNOT_RUN, out)

    def test_a_change_that_holds_an_intent_stays_with_a_person(self):
        """verdict-merges, check 2: also in a contract whose agent tier holds `intents/`, and with both reviews
        closed on the head commit. A plan at the old place is a file under `intents/` too."""
        closed = {cg.FACT_REVIEW_REPORTS: ["low"], cg.FACT_REVIEW_COMMIT: self.HEAD}
        for files in (["intents/app.md"], ["intents/app.md", "plans/app.md", "src/app.py", "docs/product.md"],
                      ["intents/app.plan.md", "src/app.py", "docs/product.md"]):
            with self.subTest(files=files):
                code, out = self.verdict(self.contract(), **self.reviewed(**{cg.FACT_CHANGED_FILES: files, **closed}))
                self.assertEqual(code, cc.PASS, out)
                self.assertIn("tier low:", out)
                self.assertEqual(self.merge_lines(out), [self.PERSON + "a file under intents/ changed, and a person approves an intent"])

    def test_a_change_of_a_plan_alone_merges_with_a_closed_intent_review(self):
        """verdict-merges, check 1: no code changed, so no report of the code review is asked for."""
        facts = {cg.FACT_CHANGED_FILES: ["plans/app.md"], cg.FACT_HEAD_COMMIT: self.HEAD,
                 cg.FACT_REVIEW_REPORTS: ["medium", "low"], cg.FACT_REVIEW_COMMIT: self.HEAD}
        code, out = self.verdict(self.contract(), **facts)
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(len(self.merge_lines(out)), 1, out)
        self.assertTrue(self.merge_lines(out)[0].startswith(self.MERGES), out)

    def test_a_change_with_code_and_a_plan_needs_both_reports(self):
        """verdict-merges, check 1: both closed on the head commit merge; one of the two open, or on another
        commit, gives a person."""
        files = {cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md", "plans/app.md"]}
        closed = {cg.FACT_REVIEW_REPORTS: ["low"], cg.FACT_REVIEW_COMMIT: self.HEAD}
        code, out = self.verdict(self.contract(), **self.reviewed(**files, **closed))
        self.assertEqual(code, cc.PASS, out)
        self.assertTrue(self.merge_lines(out)[0].startswith(self.MERGES), out)
        for name, changes in {"the plan review is open": {cg.FACT_REVIEW_REPORTS: ["high"], cg.FACT_REVIEW_COMMIT: self.HEAD},
                              "the plan review is of another commit": {cg.FACT_REVIEW_REPORTS: ["low"], cg.FACT_REVIEW_COMMIT: self.OTHER},
                              "the code review is open": {**closed, cg.FACT_CODE_REVIEW_REPORTS: ["high"]},
                              "the code review is of another commit": {**closed, cg.FACT_CODE_REVIEW_COMMIT: self.OTHER}}.items():
            with self.subTest(case=name):
                _, out = self.verdict(self.contract(), **self.reviewed(**files, **changes))
                self.assertEqual(len(self.merge_lines(out)), 1, out)
                # The code review of another commit: the verdict waits, and no merge is decided (verdict-waits, check 3).
                start = "merge: no decision yet" if name == "the code review is of another commit" else self.PERSON
                self.assertTrue(self.merge_lines(out)[0].startswith(start), out)

    def test_the_record_holds_the_merge_and_its_reason(self):
        """verdict-merges, check 4."""
        self.assertIn(cg.RECORD_MERGE_BY_VERDICT, cg.RECORD_KEYS)
        record = self.dir / "record.json"
        for blocks, merges in ((True, True), (False, False)):
            with self.subTest(blocks=blocks):
                code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**self.reviewed())),
                                *self.contract(blocks=blocks), f"--{cg.ARG_RECORD}", str(record))
                self.assertEqual(code, cc.PASS, out)
                data = json.loads(record.read_text())
                self.assertIs(data[cg.RECORD_MERGE_BY_VERDICT], merges)
                lines = [r for r in data[cg.JSON_KEY_REASONS] if r.startswith("merge: ")]
                self.assertEqual(len(lines), 1, data[cg.JSON_KEY_REASONS])
                self.assertTrue(lines[0].startswith(self.MERGES if merges else self.PERSON), lines)
        self.assertIs(cg.build_record(FACTS_READY, cg.VERDICT_READY, "", [], {}, "", "t")[cg.RECORD_MERGE_BY_VERDICT], False)

    def test_the_decision_and_the_documents_name_the_merge(self):
        """verdict-merges, check 8."""
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        control = decisions.split("\n## C. Control\n", 1)[1].split("\n## ", 1)[0]
        rows = [line for line in control.splitlines() if "approver is `agent`" in line and "CHARTER_MERGE_TOKEN" in line]
        self.assertEqual(len(rows), 1, "no row of the merge by the verdict in section C")
        cells = [cell.strip() for cell in rows[0].strip("|").split(" | ")]
        self.assertRegex(cells[0], r"^C\d+$")
        self.assertIn("`review.code_blocks`", cells[1])
        for part in ("B3", "C10", "a fact that a script reads", "the verdict runs from the main branch"):
            self.assertIn(part, cells[2])
        self.assertEqual(cells[3], "2026-11-20")
        contract = (ROOT / "docs" / "contract.md").read_text()
        section = " ".join(contract.split("## The merge by the verdict\n", 1)[1].split("\n## ", 1)[0].split())
        for part in ("With `agent`, the verdict merges", "`review.code_blocks` is true", "`review_commit`", "`merge_by_verdict`",
                     "`merge: a person merges: <the reason>`", "--match-head-commit", "`CHARTER_MERGE_TOKEN`",
                     "starts no workflow on the main branch"):
            with self.subTest(part=part):
                self.assertIn(part, section)
        row = re.search(r"^\| `tiers\.<tier>\.approver` \| choice \| (.*)$", contract, re.M)
        self.assertIn("With `agent`, the verdict merges", row.group(1))
        self.assertIn("| `merge_by_verdict` |", contract)
        deploy = re.search(r"^\| Deploy \| (.*)$", (ROOT / "docs" / "product.md").read_text(), re.M)
        self.assertIn("the verdict for a tier whose approver is `agent`", deploy.group(1))

    def test_both_manifests_name_the_version(self):
        """verdict-merges, check 9."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 11))


class RunRecord(Temp):
    """The sample repo: threshold medium, the code review in its shadow period. The facts change `src/app.py`."""
    COMMIT, OTHER = "abcdef0123456789abcdef0123456789abcdef01", "2222222222222222222222222222222222222222"
    LINE = "run: {outcome}, 12 turns, 65 s, cost 1.50 USD (an estimate of Claude Code)"

    def ran(self, **changes) -> dict:
        run = {cg.RUN_COMMIT: self.COMMIT, cg.RUN_TURNS: 12, cg.RUN_DURATION: 65, cg.RUN_COST: 1.5}
        return {cg.FACT_RUN: run, cg.FACT_HEAD_COMMIT: self.COMMIT, **changes}

    def verdict(self, **changes) -> tuple[int, list[str]]:
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**changes)), *self.contract_args())
        return code, [line.strip() for line in out.splitlines()]

    def run_lines(self, lines: list[str]) -> list[str]:
        return [line for line in lines if line.startswith("run: ")]

    def test_a_ready_change_at_the_commit_of_the_run_is_a_success(self):
        """record-of-a-run, check 3: the line comes right after the line of the merge."""
        for name, changes in {"no review": {}, "closed reviews": {cg.FACT_REVIEW_REPORTS: ["high", "low"],
                                                                  cg.FACT_CODE_REVIEW_REPORTS: ["none"]}}.items():
            with self.subTest(case=name):
                code, lines = self.verdict(**self.ran(**changes))
                self.assertEqual(code, cc.PASS, lines)
                self.assertEqual(self.run_lines(lines), [self.LINE.format(outcome=cg.RUN_SUCCESS)])
                merge = next(i for i, line in enumerate(lines) if line.startswith("merge: "))
                self.assertEqual(lines[merge + 1], self.LINE.format(outcome=cg.RUN_SUCCESS))

    def test_a_change_that_is_not_ready_or_has_an_open_finding_is_flawed(self):
        """record-of-a-run, check 3: also an open finding of a reviewer in its shadow period, and a report
        without a severity line."""
        cases = {
            "not ready": ({cg.FACT_UNRESOLVED_THREADS: 1}, cc.FAIL),
            "a failed check": ({cg.FACT_CHECKS: {"tests": "fail"}}, cc.FAIL),
            "an open intent review": ({cg.FACT_REVIEW_REPORTS: ["medium"]}, cc.PASS),
            "an open code review": ({cg.FACT_CODE_REVIEW_REPORTS: ["low", "high"]}, cc.PASS),
        }
        for name, (changes, expected) in cases.items():
            with self.subTest(case=name):
                code, lines = self.verdict(**self.ran(**changes))
                self.assertEqual(code, expected, lines)
                self.assertEqual(self.run_lines(lines), [self.LINE.format(outcome=cg.RUN_FLAWED)])

    def test_an_open_finding_in_a_shadow_period_is_flawed(self):
        """record-of-a-run, check 3: the verdict is ready, because the reviewer blocks nothing in its shadow
        period, and the run is flawed all the same. A newest report without a severity line counts as open."""
        for name, changes in {"the code review at the threshold": {cg.FACT_CODE_REVIEW_REPORTS: ["medium"]},
                              "the code review above it": {cg.FACT_CODE_REVIEW_REPORTS: ["low", "blocker"]},
                              "the code review without a severity line": {cg.FACT_CODE_REVIEW_REPORTS: ["low", None]},
                              "the intent review without a severity line": {cg.FACT_REVIEW_REPORTS: ["low", None]}}.items():
            with self.subTest(case=name):
                code, lines = self.verdict(**self.ran(**changes))
                self.assertEqual(code, cc.PASS, lines)
                self.assertEqual(self.run_lines(lines), [self.LINE.format(outcome=cg.RUN_FLAWED)])
        code, lines = self.verdict(**self.ran(**{cg.FACT_CODE_REVIEW_REPORTS: ["high", "low"], cg.FACT_REVIEW_REPORTS: ["medium", "none"]}))
        self.assertEqual(self.run_lines(lines), [self.LINE.format(outcome=cg.RUN_SUCCESS)], "a closed newest report is no finding")

    def test_a_later_push_makes_the_outcome_manual(self):
        """record-of-a-run, check 3: another head commit, or none, gives `manual`, ready or not."""
        for name, changes in {"another commit": {cg.FACT_HEAD_COMMIT: self.OTHER},
                              "another commit, not ready": {cg.FACT_HEAD_COMMIT: self.OTHER, cg.FACT_UNRESOLVED_THREADS: 1},
                              "no head commit": {cg.FACT_HEAD_COMMIT: None}}.items():
            with self.subTest(case=name):
                _, lines = self.verdict(**self.ran(**changes))
                self.assertEqual(self.run_lines(lines), [self.LINE.format(outcome=cg.RUN_MANUAL)])
        facts = self.ran()
        del facts[cg.FACT_HEAD_COMMIT]
        _, lines = self.verdict(**facts)
        self.assertEqual(self.run_lines(lines), [self.LINE.format(outcome=cg.RUN_MANUAL)])

    def test_no_run_is_none(self):
        """record-of-a-run, check 4."""
        record = self.dir / "record.json"
        code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts()), *self.contract_args(), f"--{cg.ARG_RECORD}", str(record))
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(self.run_lines([line.strip() for line in out.splitlines()]), [cg.msg("run_none")])
        self.assertIn("run: none, no agent run built this change request", out)
        data = json.loads(record.read_text())
        self.assertIn(cg.FACT_RUN, data)
        self.assertIsNone(data[cg.FACT_RUN])

    def test_the_record_holds_the_run(self):
        """record-of-a-run, check 5: the outcome and the three numbers, a number that the block does not hold
        as null, and the same readiness and merge line with the run and without it."""
        self.assertIn(cg.FACT_RUN, cg.RECORD_KEYS)
        record = self.dir / "record.json"
        unknown = {cg.RUN_COMMIT: self.COMMIT, cg.RUN_TURNS: None, cg.RUN_DURATION: None, cg.RUN_COST: 0.25}
        for name, changes, expected in (
                ("all numbers", self.ran(), {cg.RUN_OUTCOME: cg.RUN_SUCCESS, cg.RUN_TURNS: 12, cg.RUN_DURATION: 65, cg.RUN_COST: 1.5}),
                ("unknown numbers", self.ran(**{cg.FACT_RUN: unknown}),
                 {cg.RUN_OUTCOME: cg.RUN_SUCCESS, cg.RUN_TURNS: None, cg.RUN_DURATION: None, cg.RUN_COST: 0.25})):
            with self.subTest(case=name):
                code, out = run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**changes)), *self.contract_args(),
                                f"--{cg.ARG_RECORD}", str(record))
                self.assertEqual(code, cc.PASS, out)
                self.assertEqual(json.loads(record.read_text())[cg.FACT_RUN], expected)
        self.assertIn("run: success, none turns, none, cost 0.25 USD (an estimate of Claude Code)", out)
        for changes in ({}, {cg.FACT_UNRESOLVED_THREADS: 1}, {cg.FACT_CODE_REVIEW_REPORTS: ["high"]},
                        {cg.FACT_HEAD_COMMIT: self.OTHER}, {cg.FACT_REVIEW_REPORTS: [None]}):
            with self.subTest(changes=changes):
                with_run = self.verdict(**self.ran(**changes))
                without = self.verdict(**{cg.FACT_HEAD_COMMIT: self.COMMIT, **changes})
                self.assertEqual(with_run[0], without[0])
                self.assertEqual([line for line in with_run[1] if not line.startswith("run: ")],
                                 [line for line in without[1] if not line.startswith("run: ")])
        for wrong in ({cg.RUN_COMMIT: self.COMMIT}, {**unknown, cg.RUN_TURNS: "12"}, {**unknown, cg.RUN_COMMIT: 7}, "run"):
            with self.subTest(wrong=wrong):
                code, _ = self.verdict(**{cg.FACT_RUN: wrong})
                self.assertEqual(code, cc.CANNOT_RUN)

    def test_the_documents_name_the_record_of_a_run(self):
        """record-of-a-run, check 6."""
        contract = (ROOT / "docs" / "contract.md").read_text()
        self.assertLess(contract.index("## The run\n"), contract.index("## The record of a run\n"))
        section = " ".join(contract.split("## The record of a run\n", 1)[1].split("\n## ", 1)[0].split())
        for part in (cg.RUN_MARKER, "Run: commit=", "turns=", "duration_seconds=", "cost_usd=", "`none`", "`run`",
                     "`success`", "`flawed`", "`manual`", "the estimate that Claude Code prints, not a bill",
                     "decides nothing", "charter-run record"):
            with self.subTest(part=part):
                self.assertIn(part, section)
        self.assertIn("| `run` |", contract)
        maintain = re.search(r"^\| Maintain \| (.*)$", (ROOT / "docs" / "product.md").read_text(), re.M)
        self.assertIn("The record of each run", maintain.group(1))

    def test_both_manifests_name_the_version(self):
        """record-of-a-run, check 7."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 14))


if __name__ == "__main__":
    unittest.main()
