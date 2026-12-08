"""Tests of the verdict that waits, and of two small points on the workflow files. Intent: verdict-waits.
Run: python3 -m unittest discover -s tests

A step of a workflow runs here as the host runs it, with `bash -e` and a `gh` on the path that writes down each
call. No test uses the network.
"""

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
import charter_check as cc  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_setup as cs  # noqa: E402
import charter_update as cu  # noqa: E402
from test_charter_gate import NO_ADDED_TEXT  # noqa: E402

SAMPLES = ROOT / "tests" / "samples"
ORG, REPO = SAMPLES / "organization.toml", SAMPLES / "repo.toml"
WORKFLOWS, TEMPLATES = ROOT / ".github" / "workflows", ROOT / "charter" / "templates"
FOLDERS = {"the workflows of this repo": WORKFLOWS, "the templates": TEMPLATES}
HEAD, OTHER = "1111111111111111111111111111111111111111", "2222222222222222222222222222222222222222"
PUBLISH_STEP = 'Publish the check "verdict" on the change request'
MERGE_STEP = "Merge, for a tier whose approver is agent"
READY_STEP = "Read the issue and decide whether it is ready"
OUTCOME_STEP = "Write the outcome on the issue"
MARK = "external_id=charter-verdict"
NO_NUMBER = "the start names no number of an issue, so no run starts"
HAS_JQ = shutil.which("jq") is not None
NEEDS_JQ = "jq is not on this computer; the runner of the host has it"
# The facts of a change of code that is ready, with a closed report of the reviewer of the code on the head commit.
FACTS = {
    cg.FACT_CHANGE_REQUEST: 23,
    cg.FACT_LINKED_ISSUES: [{cg.ISSUE_NUMBER: 22, cg.ISSUE_STATE: cg.STATE_OPEN}],
    cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md"],
    cg.FACT_REASON: None,
    cg.FACT_UNRESOLVED_THREADS: 0,
    cg.FACT_CHECKS: {"contract": cg.CHECK_PASS, "tests": cg.CHECK_PASS},
    cg.FACT_HEAD_COMMIT: HEAD,
    cg.FACT_CODE_REVIEW_REPORTS: ["low"],
    cg.FACT_CODE_REVIEW_COMMIT: HEAD,
    cg.FACT_ADDED_TEXT: NO_ADDED_TEXT,
}
SETUP_FLAGS = ["--repo", "sample", "--source", "https://example.com/org/rules", "--source-version", "v1",
               "--leader", "alice", "--quality", "python3 -m unittest discover -s tests"]
# The stand-in for `gh`: each call goes to the file `GH_CALL`, one argument on a line, after a line `--call--`.
# A read of the list of the check runs answers as the code host would: it runs the filter of the call, with
# `jq`, on the file `GH_LIST`. With `GH_LIST_FAILS` the read fails.
GH = r"""#!/bin/sh
{ echo "--call--"; printf '%s\n' "$@"; } >> "$GH_CALL"
if [ "$1" = "api" ] && [ "$3" = "--jq" ]; then
  if [ -n "$GH_LIST_FAILS" ]; then echo "the code host gave an error" >&2; exit 1; fi
  if [ -n "$GH_LIST" ]; then jq -r "$4" "$GH_LIST"; fi
fi
"""


def run_block(workflow: str, step: str) -> str:
    """The `run:` script of the named step of a workflow. The file is read as text: the standard library
    has no YAML parser."""
    lines = workflow.splitlines()
    start = lines.index(f"      - name: {step}")
    first = next(i for i in range(start + 1, len(lines)) if lines[i] == "        run: |")
    script = []
    for line in lines[first + 1:]:
        if line and not line.startswith("          "):
            break
        script.append(line[10:])
    return "\n".join(script) + "\n"


def run_step(script: str, folder: Path, env: dict[str, str], files: dict[str, str] | None = None) -> tuple[int, str, list[list[str]]]:
    """Runs the script of a step in `folder`, with `files` in it. Returns the exit code, the output, and the
    calls of `gh`, each as the list of its arguments."""
    (folder / "bin").mkdir(parents=True, exist_ok=True)
    gh = folder / "bin" / "gh"
    gh.write_text(GH)
    gh.chmod(0o755)
    for name, text in (files or {}).items():
        (folder / name).write_text(text)
    call = folder / "gh-call.txt"
    call.unlink(missing_ok=True)
    done = subprocess.run(["bash", "-e", "-c", script], cwd=folder, capture_output=True, text=True,
                          env={**env, "PATH": f"{folder / 'bin'}:{os.environ['PATH']}", "GH_CALL": str(call)})
    text = call.read_text() if call.exists() else ""
    calls = [part.strip("\n").split("\n") for part in text.split("--call--\n") if part.strip("\n")]
    return done.returncode, done.stdout + done.stderr, calls


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)


class Gate(Temp):
    """The sample repo. With `blocks`, the contract sets `review.code_blocks`, and the low tier has the approver
    `agent`, so that a ready change is one that the verdict merges."""

    def contract(self, blocks: bool = True) -> list[str]:
        text = REPO.read_text()
        if blocks:
            text = text.replace('review = "light"\napprover = "engineer"', 'review = "light"\napprover = "agent"')
            text = text.replace('[review]\nthreshold = "medium"\n', '[review]\nthreshold = "medium"\ncode_blocks = true\n')
            self.assertIn("code_blocks = true", text)
            self.assertIn('approver = "agent"', text)
        path = self.dir / "contract.toml"
        path.write_text(text)
        return [f"--{cc.ARG_CONTRACT}", str(path), f"--{cc.ARG_SOURCE}", str(ORG)]

    def verdict(self, blocks: bool = True, **changes) -> tuple[int, list[str], dict]:
        """The exit code, the lines of the output, and the record of the verdict on the facts with the changes."""
        facts, record = self.dir / "facts.json", self.dir / "record.json"
        facts.write_text(json.dumps({**FACTS, **changes}))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cg.main([cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(facts), *self.contract(blocks),
                            f"--{cg.ARG_RECORD}", str(record)])
        return code, [line.strip() for line in out.getvalue().splitlines()], json.loads(record.read_text())

    def test_the_facts_of_these_tests_are_ready(self):
        """verdict-waits, checks 1 to 4: the cases below change one thing of a verdict that is ready."""
        code, lines, record = self.verdict()
        self.assertEqual(code, cc.PASS, lines)
        self.assertEqual(lines[0], cg.VERDICT_READY)
        self.assertEqual(record[cg.JSON_KEY_VERDICT], cg.VERDICT_READY)
        self.assertEqual(record[cg.RECORD_WAITS_FOR], [])
        self.assertIs(record[cg.RECORD_MERGE_BY_VERDICT], True)

    def test_a_check_with_no_result_makes_the_verdict_wait(self):
        """verdict-waits, check 1: one check or two with no result yet, with the flag of the code review and
        without it."""
        cases = {"one check": ({"contract": cg.CHECK_PASS, "tests": cg.CHECK_PENDING}, ["tests"]),
                 "two checks": ({"contract": cg.CHECK_PASS, "tests": cg.CHECK_PENDING, "product": cg.CHECK_PENDING},
                                ["product", "tests"])}
        for name, (checks, names) in cases.items():
            for blocks in (True, False):
                with self.subTest(case=name, blocks=blocks):
                    code, lines, record = self.verdict(blocks, **{cg.FACT_CHECKS: checks})
                    self.assertEqual(code, cg.WAITS, lines)
                    self.assertEqual(cg.WAITS, 3)
                    self.assertEqual(lines[0], "waits for: " + ", ".join(names))
                    self.assertIn(f"checks with no result yet: {names}", lines)
                    self.assertFalse([line for line in lines if line.startswith("checks not passed")], lines)
                    self.assertFalse([line for line in lines if line.startswith("all checks passed")], lines)
                    self.assertNotIn(cg.VERDICT_NOT_READY, lines)
                    self.assertEqual(record[cg.JSON_KEY_VERDICT], cg.VERDICT_WAITS)
                    self.assertEqual(record[cg.RECORD_WAITS_FOR], names)
                    self.assertEqual(record[cg.FACT_CHECKS], checks)
        self.assertIn(cg.RECORD_WAITS_FOR, cg.RECORD_KEYS)

    def test_the_report_of_the_head_commit_that_is_not_there_makes_the_verdict_wait(self):
        """verdict-waits, check 2: with the flag, no report yet and a report of another commit wait, whatever
        the older report says. Without the flag the review blocks nothing, and the verdict is ready."""
        waits = {"no report yet": {cg.FACT_CODE_REVIEW_REPORTS: [], cg.FACT_CODE_REVIEW_COMMIT: None},
                 "a closed report of another commit": {cg.FACT_CODE_REVIEW_COMMIT: OTHER},
                 "an open report of another commit": {cg.FACT_CODE_REVIEW_REPORTS: ["high"], cg.FACT_CODE_REVIEW_COMMIT: OTHER},
                 "a report of another commit with a file not read": {cg.FACT_CODE_REVIEW_COMMIT: OTHER,
                                                                     cg.FACT_CODE_REVIEW_UNREAD: ["src/app.py"]}}
        for name, changes in waits.items():
            with self.subTest(case=name):
                code, lines, record = self.verdict(True, **changes)
                self.assertEqual(code, cg.WAITS, lines)
                self.assertEqual(lines[0], f"waits for: {cg.WAIT_CODE_REVIEW}")
                self.assertEqual(record[cg.RECORD_WAITS_FOR], [cg.WAIT_CODE_REVIEW])
                self.assertTrue([line for line in lines if line.startswith("code review: ")], lines)
                code, lines, record = self.verdict(False, **changes)
                self.assertEqual(code, cc.PASS, lines)
                self.assertEqual(record[cg.RECORD_WAITS_FOR], [])
        code, lines, record = self.verdict(True, **{cg.FACT_CHECKS: {"tests": cg.CHECK_PENDING}, cg.FACT_CODE_REVIEW_COMMIT: OTHER})
        self.assertEqual(code, cg.WAITS, lines)
        self.assertEqual(lines[0], f"waits for: tests, {cg.WAIT_CODE_REVIEW}")

    def test_a_report_that_blocks_is_no_wait(self):
        """verdict-waits, check 2: the report of the head commit is there, or no later report is sure to come."""
        no_review = {key: value for key, value in FACTS.items() if key not in (cg.FACT_CODE_REVIEW_REPORTS, cg.FACT_CODE_REVIEW_COMMIT)}
        cases = {"an open report on the head commit": {cg.FACT_CODE_REVIEW_REPORTS: ["high"]},
                 "a report with no severity line": {cg.FACT_CODE_REVIEW_REPORTS: [None]},
                 "a file not read": {cg.FACT_CODE_REVIEW_UNREAD: ["src/app.py"]},
                 "a report with no commit": {cg.FACT_CODE_REVIEW_COMMIT: None},
                 "a report of another commit, and the facts name no head commit": {cg.FACT_HEAD_COMMIT: None, cg.FACT_CODE_REVIEW_COMMIT: OTHER}}
        for name, changes in cases.items():
            with self.subTest(case=name):
                code, lines, record = self.verdict(True, **changes)
                self.assertEqual(code, cc.FAIL, lines)
                self.assertEqual(lines[0], cg.VERDICT_NOT_READY)
                self.assertEqual(record[cg.RECORD_WAITS_FOR], [])
        with self.subTest(case="facts with no code review"), mock.patch.dict(FACTS, clear=True, values=no_review):
            code, lines, record = self.verdict(True)
            self.assertEqual(code, cc.FAIL, lines)
            self.assertEqual(record[cg.RECORD_WAITS_FOR], [])

    def test_one_other_reason_makes_the_verdict_not_ready(self):
        """verdict-waits, check 3: next to a check with no result yet and a report that is not there, one reason
        that no later result takes away. The lines of the waiting stay, and the list of the record is empty."""
        waiting = {cg.FACT_CHECKS: {"contract": cg.CHECK_PASS, "tests": cg.CHECK_PENDING}, cg.FACT_CODE_REVIEW_COMMIT: OTHER}
        cases = {"a failed check": ({cg.FACT_CHECKS: {"contract": "fail", "tests": cg.CHECK_PENDING}}, "checks not passed: ['contract']"),
                 "a check with another state": ({cg.FACT_CHECKS: {"contract": "cancelled", "tests": cg.CHECK_PENDING}},
                                                "checks not passed: ['contract']"),
                 "an unresolved thread": ({cg.FACT_UNRESOLVED_THREADS: 2}, "2 unresolved review threads"),
                 "no linked issue": ({cg.FACT_LINKED_ISSUES: []}, None),
                 "no changed file, so no tier": ({cg.FACT_CHANGED_FILES: []}, cg.msg("no_tier"))}
        for name, (changes, line) in cases.items():
            with self.subTest(case=name):
                code, lines, record = self.verdict(True, **{**waiting, **changes})
                self.assertEqual(code, cc.FAIL, lines)
                self.assertEqual(lines[0], cg.VERDICT_NOT_READY)
                self.assertEqual(record[cg.JSON_KEY_VERDICT], cg.VERDICT_NOT_READY)
                self.assertEqual(record[cg.RECORD_WAITS_FOR], [])
                self.assertIn("checks with no result yet: ['tests']", lines)
                if line is not None:
                    self.assertIn(line, lines)
                self.assertIn("merge: a person merges: the verdict is not ready", lines)
        code, lines, record = self.verdict(True, **{cg.FACT_CHECKS: {}})
        self.assertEqual(code, cc.FAIL, lines)
        self.assertIn(cg.msg("no_checks"), lines)

    def test_a_verdict_that_waits_decides_no_merge(self):
        """verdict-waits, check 4: the line of the merge, and the value of the record."""
        for name, changes in {"a check": {cg.FACT_CHECKS: {"tests": cg.CHECK_PENDING}},
                              "the report": {cg.FACT_CODE_REVIEW_COMMIT: OTHER}}.items():
            with self.subTest(case=name):
                code, lines, record = self.verdict(True, **changes)
                self.assertEqual(code, cg.WAITS, lines)
                self.assertEqual([line for line in lines if line.startswith("merge: ")],
                                 ["merge: no decision yet: the verdict waits"])
                self.assertIs(record[cg.RECORD_MERGE_BY_VERDICT], False)

    def test_the_outcome_of_a_run_that_waits(self):
        """verdict-waits, check 4: `waits` with no open report, `flawed` with one, `manual` after a later push."""
        run = {cg.RUN_COMMIT: HEAD, cg.RUN_TURNS: 12, cg.RUN_DURATION: 65, cg.RUN_COST: 1.5}
        pending = {cg.FACT_RUN: run, cg.FACT_CHECKS: {"tests": cg.CHECK_PENDING}}
        cases = {"no open report": ({}, cg.RUN_WAITS),
                 "an open report of the intent reviewer": ({cg.FACT_REVIEW_REPORTS: ["high"]}, cg.RUN_FLAWED),
                 "a later push": ({cg.FACT_RUN: {**run, cg.RUN_COMMIT: OTHER}}, cg.RUN_MANUAL)}
        for name, (changes, outcome) in cases.items():
            with self.subTest(case=name):
                code, lines, record = self.verdict(True, **{**pending, **changes})
                self.assertEqual(code, cg.WAITS, lines)
                self.assertEqual(record[cg.FACT_RUN][cg.RUN_OUTCOME], outcome)
                self.assertTrue([line for line in lines if line.startswith(f"run: {outcome}, ")], lines)
        self.assertEqual(cg.RUN_WAITS, "waits")
        code, lines, record = self.verdict(True, **{cg.FACT_RUN: run})
        self.assertEqual(record[cg.FACT_RUN][cg.RUN_OUTCOME], cg.RUN_SUCCESS)


class Step(Temp):
    """The step of the workflow `verdict` that publishes the check."""
    ENV = {"PR_SHA": "0123abc", "GITHUB_REPOSITORY": "owner/name"}
    WAITS = "waits for: tests\n  checks with no result yet: ['tests']\n"
    LIST = "repos/owner/name/commits/0123abc/check-runs?check_name=verdict&status=in_progress&filter=all&per_page=100"
    # The check of a job with the name of the check, a finished check of the step, and a check of the step in progress.
    RUNS = [{"id": 5, "name": "verdict", "external_id": "", "status": "in_progress"},
            {"id": 70, "name": "verdict", "external_id": "charter-verdict", "status": "completed"},
            {"id": 77, "name": "verdict", "external_id": "charter-verdict", "status": "in_progress"}]

    def script(self) -> str:
        return run_block((WORKFLOWS / "verdict.yml").read_text(), PUBLISH_STEP)

    def publish(self, name: str, code: str, text: str | None, runs: list | None = None, fails: bool = False) -> tuple[int, list[list[str]]]:
        folder = self.dir / name.replace(" ", "-")
        folder.mkdir()
        env = {**self.ENV, "VERDICT_CODE": code}
        if runs is not None:
            (folder / "list.json").write_text(json.dumps({"total_count": len(runs), "check_runs": runs}))
            env["GH_LIST"] = str(folder / "list.json")
        if fails:
            env["GH_LIST_FAILS"] = "1"
        exit_code, out, calls = run_step(self.script(), folder, env, {} if text is None else {"verdict.txt": text})
        return exit_code, calls

    def test_the_step_is_one_in_the_two_files(self):
        """verdict-waits, check 5: the template and the workflow of this repo hold one script, and the step of
        the merge still runs for the exit code 0 alone."""
        for name, folder in FOLDERS.items():
            with self.subTest(file=name):
                text = (folder / "verdict.yml").read_text()
                self.assertEqual(run_block(text, PUBLISH_STEP), self.script())
                self.assertNotIn("${{", run_block(text, PUBLISH_STEP))
                merge = text.split(f"      - name: {MERGE_STEP}\n", 1)[1]
                self.assertIn("        if: success() && steps.verdict.outputs.code == '0'\n", merge)
        self.assertIn('[ "$VERDICT_CODE" = "0" ] || [ "$VERDICT_CODE" = "3" ]\n', self.script())
        self.assertIn("3) STATE=(-f status=in_progress) ;;\n", self.script())

    def test_the_check_of_a_verdict_that_waits_is_in_progress(self):
        """verdict-waits, check 5: with no check in progress, the step reads the list and makes one check. The
        check of a verdict that waits has no conclusion, and the step ends with success."""
        cases = {"waits": ("3", self.WAITS, True, ["status=in_progress", "output[title]=waits for: tests"], None),
                 "ready": ("0", "ready\n  all checks passed\n", True, ["status=completed", "conclusion=success", "output[title]=ready"], "success"),
                 "not ready": ("1", "not ready\n  plan: no plan\n", False, ["status=completed", "conclusion=failure", "output[title]=not ready"], "failure"),
                 "no verdict": ("", None, False, ["status=completed", "conclusion=failure", "output[title]=the verdict could not run"], "failure"),
                 "another code": ("2", None, False, ["status=completed", "conclusion=failure"], "failure")}
        for name, (code, text, passes, expected, conclusion) in cases.items():
            with self.subTest(case=name):
                exit_code, calls = self.publish(name, code, text)
                self.assertEqual(exit_code == 0, passes, calls)
                self.assertEqual(len(calls), 2, calls)
                self.assertEqual(calls[0][:3], ["api", self.LIST, "--jq"])
                made = calls[1]
                self.assertEqual(made[:4], ["api", "-X", "POST", "repos/owner/name/check-runs"])
                for part in ["name=verdict", "head_sha=0123abc", MARK, *expected]:
                    self.assertIn(part, made)
                self.assertEqual([part for part in made if part.startswith("conclusion=")],
                                 [] if conclusion is None else [f"conclusion={conclusion}"])
                if name == "waits":
                    self.assertIn("output[summary]=waits for: tests", made)
                    self.assertIn("  checks with no result yet: ['tests']", made)

    @unittest.skipUnless(HAS_JQ, NEEDS_JQ)
    def test_a_later_verdict_gives_the_check_in_progress_its_state(self):
        """verdict-waits, check 6: the check of the step that is in progress gets the new state, and no new
        check is made. The check of a job with the same name and a finished check are left."""
        cases = {"ready": ("0", "ready\n", True, ["status=completed", "conclusion=success"]),
                 "not ready": ("1", "not ready\n", False, ["status=completed", "conclusion=failure"]),
                 "waits again": ("3", self.WAITS, True, ["status=in_progress"])}
        for name, (code, text, passes, expected) in cases.items():
            with self.subTest(case=name):
                exit_code, calls = self.publish(name, code, text, self.RUNS)
                self.assertEqual(exit_code == 0, passes, calls)
                self.assertEqual(len(calls), 2, calls)
                changed = calls[1]
                self.assertEqual(changed[:4], ["api", "-X", "PATCH", "repos/owner/name/check-runs/77"])
                for part in expected:
                    self.assertIn(part, changed)
                self.assertEqual(len([part for part in changed if part.startswith("conclusion=")]), len(expected) - 1)
                self.assertFalse([part for part in changed if part.startswith(("head_sha=", "name="))], changed)
                self.assertTrue([part for part in changed if part.startswith("output[title]=")], changed)

    @unittest.skipUnless(HAS_JQ, NEEDS_JQ)
    def test_a_check_of_another_writer_is_no_check_of_the_step(self):
        """verdict-waits, check 6: with no check of the step in progress, a new check is made."""
        cases = {"the check of a job": self.RUNS[:1], "a finished check of the step": self.RUNS[:2], "an empty list": []}
        for name, runs in cases.items():
            with self.subTest(case=name):
                exit_code, calls = self.publish(name, "0", "ready\n", runs)
                self.assertEqual(exit_code, 0, calls)
                self.assertEqual([call[:4] for call in calls[1:]], [["api", "-X", "POST", "repos/owner/name/check-runs"]])

    def test_a_list_that_cannot_be_read_gives_a_new_check(self):
        """verdict-waits, check 6: an error of the read does not end the step before the check is made."""
        exit_code, calls = self.publish("the list fails", "3", self.WAITS, fails=True)
        self.assertEqual(exit_code, 0, calls)
        self.assertEqual([call[:4] for call in calls[1:]], [["api", "-X", "POST", "repos/owner/name/check-runs"]])
        self.assertIn("status=in_progress", calls[1])


class Repo(Temp):
    """A repo that the setup step wrote, and its update."""

    def set_up(self, templates: Path, repo: Path) -> None:
        repo.mkdir()
        with mock.patch.object(cs, "TEMPLATES", templates), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cs.main([*SETUP_FLAGS, "--target", str(repo)]), 0)

    def test_the_setup_writes_the_step_and_the_update_brings_it(self):
        """verdict-waits, check 7: the written workflow holds the step of the template; a repo whose workflow
        holds the step of an earlier version gets it with the update."""
        step = run_block((TEMPLATES / "verdict.yml").read_text(), PUBLISH_STEP)
        new = self.dir / "new"
        self.set_up(cs.TEMPLATES, new)
        self.assertEqual(run_block((new / cs.WORKFLOWS / "verdict.yml").read_text(), PUBLISH_STEP), step)
        old = self.dir / "old-templates"
        shutil.copytree(cs.TEMPLATES, old)
        text = (old / "verdict.yml").read_text()
        earlier = text.replace("            3) STATE=(-f status=in_progress) ;;\n", "")
        earlier = earlier.replace('[ "$VERDICT_CODE" = "0" ] || [ "$VERDICT_CODE" = "3" ]', '[ "$VERDICT_CODE" = "0" ]')
        self.assertNotEqual(earlier, text)
        self.assertNotIn("in_progress) ;;", earlier)
        (old / "verdict.yml").write_text(earlier)
        repo = self.dir / "repo"
        self.set_up(old, repo)
        self.assertNotEqual(run_block((repo / cs.WORKFLOWS / "verdict.yml").read_text(), PUBLISH_STEP), step)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cu.main(["--target", str(repo), "--old-templates", str(old)])
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(run_block((repo / cs.WORKFLOWS / "verdict.yml").read_text(), PUBLISH_STEP), step)


class Points(Temp):
    """The two small points on the workflow files, from the move of the adopters to 0.3.40."""
    PRINT = re.compile(r"""^ +jq -r '(\[\.\] \| flatten .*"denied: .*)' "\$[\w/.-]+" \|\| true$""", re.M)

    def test_the_print_of_a_denied_command_names_a_limit(self):
        """verdict-waits, check 8: the prints of each folder hold the limit of 200 signs. Since
        second-try-of-the-intent-reviewer, check 1, the workflow `review-intents` holds two, as `review-code` does."""
        for name, folder in FOLDERS.items():
            programs = [program for file in ("review-code.yml", "review-intents.yml")
                        for program in self.PRINT.findall((folder / file).read_text())]
            with self.subTest(file=name):
                self.assertEqual(len(programs), 4, programs)
                self.assertEqual(len(set(programs)), 1, programs)
                self.assertIn(r'"denied: \(.tool_name) \(.tool_input | tojson | .[0:200])"', programs[0])
                self.assertEqual((folder / "review-code.yml").read_text().count("denied: \\("), 2)
                self.assertEqual((folder / "review-intents.yml").read_text().count("denied: \\("), 2)

    @unittest.skipUnless(HAS_JQ, NEEDS_JQ)
    def test_the_print_of_a_denied_command_has_at_most_200_signs_of_the_input(self):
        """verdict-waits, check 8: a long input is cut, with a letter of two bytes as one sign, and a short
        input is whole."""
        program = self.PRINT.findall((WORKFLOWS / "review-code.yml").read_text())[0]
        long, short = {"command": "echo " + "é" * 500}, {"command": "git status"}
        record = [{"type": "system"}, {"type": "result", "permission_denials": [
            {"tool_name": "Bash", "tool_input": long}, {"tool_name": "Bash", "tool_input": short}]}]
        file = self.dir / "execution.json"
        file.write_text(json.dumps(record))
        done = subprocess.run(["jq", "-r", program, str(file)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        lines = done.stdout.splitlines()
        whole = json.dumps(long, ensure_ascii=False, separators=(",", ":"))
        self.assertGreater(len(whole), 200)
        self.assertEqual(lines, ["denied: Bash " + whole[:200], 'denied: Bash {"command":"git status"}'])

    def test_a_start_with_a_text_that_is_no_number_ends_with_the_reason(self):
        """verdict-waits, check 9: the first step of the job `run` ends as failed and gives the reason, in the
        log and in the summary of the run, before it asks the code host. A number goes on to the code host."""
        for name, folder in FOLDERS.items():
            script = run_block((folder / "run.yml").read_text(), READY_STEP)
            self.assertLess(script.index('if ! [[ "$ISSUE" =~ ^[0-9]+$ ]]; then'), script.index("gh issue view"))
            for issue in ("   ", "", "abc", " 12 ", "12 13", "-1", "12\n13"):
                with self.subTest(file=name, issue=issue):
                    work = Path(tempfile.mkdtemp(dir=self.dir))
                    env = {"ISSUE": issue, "RUN_TOKEN_SET": "true", "RUNNER_TEMP": str(work), "GITHUB_REPOSITORY": "owner/name",
                           "GITHUB_STEP_SUMMARY": str(work / "summary.md"), "GITHUB_OUTPUT": str(work / "output")}
                    code, out, calls = run_step(script, work, env, {"charter.toml": "schema = 1\n"})
                    self.assertEqual(code, 1, out)
                    self.assertIn(NO_NUMBER, out)
                    self.assertIn(NO_NUMBER, (work / "summary.md").read_text())
                    self.assertEqual(calls, [])
            with self.subTest(file=name, issue="12"):
                work = Path(tempfile.mkdtemp(dir=self.dir))
                env = {"ISSUE": "12", "RUN_TOKEN_SET": "true", "RUNNER_TEMP": str(work), "GITHUB_REPOSITORY": "owner/name",
                       "GITHUB_STEP_SUMMARY": str(work / "summary.md"), "GITHUB_OUTPUT": str(work / "output"),
                       "CHARTER_SCRIPTS": str(work / "no-scripts")}
                code, out, calls = run_step(script, work, env, {"charter.toml": "schema = 1\n"})
                self.assertNotIn(NO_NUMBER, out)
                self.assertEqual(calls[0][:3], ["issue", "view", "12"], out)

    def test_the_outcome_of_a_start_with_no_number_writes_no_comment(self):
        """verdict-waits, check 9: the last step of the job has no issue for its comment, and ends with
        success. With a number it writes the comment."""
        for name, folder in FOLDERS.items():
            script = run_block((folder / "run.yml").read_text(), OUTCOME_STEP)
            for issue, commented in (("   ", False), ("12", True)):
                with self.subTest(file=name, issue=issue):
                    work = Path(tempfile.mkdtemp(dir=self.dir))
                    env = {"ISSUE": issue, "URL": "", "ANSWER": "", "RUNNER_TEMP": str(work), "GITHUB_REPOSITORY": "owner/name",
                           "CHARTER_SCRIPTS": str(ROOT / "charter" / "scripts")}
                    code, out, calls = run_step(script, work, env)
                    self.assertEqual(code, 0, out)
                    self.assertIn("blocked", out)
                    self.assertEqual([call[:3] for call in calls], [["issue", "comment", "12"]] if commented else [])


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """verdict-waits, check 10."""
        text = (ROOT / "docs" / "contract.md").read_text()
        section = " ".join(text[text.index("## The verdict that waits"):text.index("## The evidence record")].split())
        for part in ("| `waits` | Each reason that blocks is a result that is not there yet | in progress, no result | success |",
                     "`checks with no result yet: <names>`",
                     "no report exists, or the newest report names a commit that is not the head commit",
                     "Its name in the list is `code review`",
                     "the ruleset on `main` blocks the merge, and the step of the merge does not run",
                     "The first line of the output is `waits for: <names>`, and it is the title of the check",
                     "The command ends with the exit code 3",
                     "the mark `charter-verdict`",
                     "A result that never comes leaves the check in progress",
                     "A new run of a check that failed before shows the earlier failure until it ends",
                     "Needs the version 0.3.42 of the core"):
            self.assertIn(part, section)
        whole = " ".join(text.split())
        for part in ("`ready`, `not ready`, or `waits for: <names>`", "`product test: no result yet`",
                     "With the line `no result yet`, the check `product` among the checks with no result yet makes the verdict wait.",
                     "The verdict decides the outcome, one of four:", "| `waits_for` |",
                     "`merge: no decision yet: the verdict waits`",
                     "For a verdict that waits, the check is in progress and the run of the workflow ends with success"):
            self.assertIn(part, whole)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("in progress while the verdict waits for a result of a check", product)
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 42))


if __name__ == "__main__":
    unittest.main()
