"""Tests of the round for the small points of a local run turned off: `[review] small_points = "list"` in the contract
of a person. With it, `charter-local --answer` starts no agent for the small points of the reviewer of the code; each
finding below the threshold and each note goes into `small-points.md` of the folder of the person, and the verdict of
the local run waits for no answer on them (decision E42). The decisions of the code host do not change. The fixtures are those
of the tests of the answers and of the verdict of a local run: a fake `gh`, a fake `docker` with a stand-in reviewer and
a stand-in developer, and a bare origin in a temporary folder. No container starts and no network is used.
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
GATE_SCRIPT = ROOT / "charter" / "scripts" / "charter_gate.py"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_local as cl  # noqa: E402
import test_local_answer as la  # noqa: E402
import test_local_verdict as lv  # noqa: E402

ROUND_OFF = 'code_blocks = false\nsmall_points = "list"'
NOTE = "The name of the greeting is short."
NOTES = f"## Notes\n\n- {NOTE}\n\n"
LOW_TEXT = "app.py:1: The greeting has no test."
SMALL_FIRST = "merge: no merge yet: the answer on the small points of the reviewers comes first"
NOT_STARTED = "answer on the small points: not started"
# The stand-in reviewer of the tests of the answers, with the notes of FAKE_NOTES before the line of the files not read.
FAKE_DOCKER = la.FAKE_DOCKER.replace(
    '    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": report}))',
    '    report = report.replace("Files not read:", os.environ.get("FAKE_NOTES", "") + "Files not read:")\n'
    '    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": report}))')
assert FAKE_DOCKER != la.FAKE_DOCKER


class Answer(la.Temp):
    """The fixture of the answers of a local run, with a stand-in reviewer that can write notes."""

    def setUp(self):
        super().setUp()
        (self.fake / "docker").write_text(FAKE_DOCKER)

    def round_off(self) -> None:
        self.set_contract("code_blocks = false", ROUND_OFF)

    def list_lines(self) -> list[str]:
        path = self.folder / "small-points.md"
        return [line for line in path.read_text().splitlines() if line.startswith("- #")] if path.exists() else []

    def list_records(self) -> list[dict]:
        folder = self.folder / "records"
        return [json.loads(p.read_text()) for p in sorted(folder.glob("*-small-points.json"))] if folder.is_dir() else []

    def assert_listed(self, result: subprocess.CompletedProcess, count: int) -> None:
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, out)
        path = self.folder / "small-points.md"
        self.assertIn(f"answer: the round for the small points is off (review.small_points = list): {path}: {count} "
                      "added", result.stdout)
        end = [line for line in result.stdout.splitlines() if line.startswith("for the person: ")]
        self.assertEqual(len(end), 1, out)
        self.assertIn("the round for the small points is off", end[0])
        self.assertIn("the next step is the verdict, charter-local --verdict", end[0])


class Field(Answer):
    def test_without_the_field_the_round_runs_as_today(self):
        """work-item-316, check 1, on the rule of ready-below-the-threshold (decision E42): without the field, or
        with `answer`, a newest report below the threshold starts no agent, writes no list, and the verdict merges
        with no wait for an answer on the small points."""
        for name, change in (("no value", None), ("answer", 'code_blocks = false\nsmall_points = "answer"')):
            with self.subTest(case=name):
                self.setUp()
                if change:
                    self.set_contract("code_blocks = false", change)
                result = self.answer(FAKE_SEVERITIES='["low"]', FAKE_NOTES=NOTES, FAKE_ANSWERS=la.CORRECTED)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("decision: no answer: no reviewer has an open finding at medium or above", result.stdout)
                self.assertEqual(self.containers("developer"), [])
                self.assertEqual(self.records(), [])
                self.assertEqual(self.origin_head(), self.head)
                self.assertFalse((self.folder / "small-points.md").exists())
                self.assertEqual(self.list_records(), [])
                self.assertNotIn("round for the small points is off", result.stdout)
        # The verdict: ready, and the merge, with no wait for an answer on the small points.
        verdict = Verdict("test_the_round_off_counts_as_answered_small_points")
        verdict.setUp()
        try:
            verdict.agent_tier()
            verdict.write_report(verdict.head, "low")
            done = verdict.verdict()
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertNotIn(SMALL_FIRST, done.stdout)
            self.assertEqual(len(verdict.merges()), 1)
        finally:
            verdict.doCleanups()
        # Another value is refused at the start, with one line that names the field.
        self.setUp()
        self.set_contract("code_blocks = false", 'code_blocks = false\nsmall_points = "skip"')
        result = self.answer(FAKE_SEVERITIES='["low"]')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(f"refused: {self.contract}: field review.small_points: expected answer or list: 'skip'",
                      result.stdout + result.stderr)
        self.assertEqual(self.calls(self.docker_log), [])
        # The verdict, another command that reads the contract, refuses it too, and merges nothing.
        verdict = Verdict("test_the_round_off_counts_as_answered_small_points")
        verdict.setUp()
        try:
            verdict.agent_tier()
            verdict.set_contract("code_blocks = true", 'code_blocks = true\nsmall_points = "skip"')
            verdict.write_report(verdict.head, "low")
            done = verdict.verdict()
            self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
            self.assertIn(f"refused: {verdict.contract}: field review.small_points: expected answer or list: 'skip'",
                          done.stdout + done.stderr)
            self.assertEqual(verdict.merges(), [])
        finally:
            verdict.doCleanups()


class List(Answer):
    def test_each_small_point_goes_into_the_list_and_no_agent_starts(self):
        """work-item-316, check 2."""
        self.round_off()
        refs = self.git("for-each-ref", cwd=self.origin)
        local = self.git("for-each-ref")
        result = self.answer(FAKE_SEVERITIES='["low"]', FAKE_NOTES=NOTES, FAKE_ANSWERS=la.CORRECTED)
        self.assert_listed(result, 2)
        self.assertEqual(self.containers("developer"), [])
        self.assertEqual(len(self.containers("reviewer")), 1)
        # No commit and no push, and the clone stays on main with no change.
        self.assertEqual(self.git("for-each-ref", cwd=self.origin), refs)
        self.assertEqual(self.git("for-each-ref"), local)
        self.assert_back()
        self.assertEqual(self.records(), [])
        self.assertEqual(self.list_lines(), [f"- #7: low: {LOW_TEXT} (review of {self.head})",
                                             f"- #7: note: {NOTE} (review of {self.head})"])

    def test_the_list_keeps_earlier_points_and_holds_each_once(self):
        """work-item-316, check 3."""
        self.round_off()
        earlier = "- #5: medium: an earlier point (review of " + "c" * 40 + ")"
        (self.folder / "small-points.md").write_text(f"# The small points\n\n{earlier}\n")
        result = self.answer(FAKE_SEVERITIES='["medium", "medium", "low"]', FAKE_NOTES=NOTES,
                             FAKE_ANSWERS=la.CORRECTED)
        self.assert_listed(result, 2)
        # Two answers of the open loop, then the limit with only small points open: no answer on the small points.
        self.assertEqual(len(self.containers("developer")), 2)
        self.assertEqual([r["kind"] for r in self.records()], ["answer", "answer"])
        head = self.origin_head()
        lines = self.list_lines()
        self.assertEqual(lines, [earlier, f"- #7: low: {LOW_TEXT} (review of {head})",
                                 f"- #7: note: {NOTE} (review of {head})"])
        record = self.list_records()[0]
        self.assertEqual((record["round"], record["answered"]), (3, head))
        # A second run on the same report adds no line twice and keeps the earlier lines.
        self.pr_head = head
        again = self.answer(FAKE_SEVERITIES='["low"]', FAKE_NOTES=NOTES, FAKE_ANSWERS=la.CORRECTED)
        self.assert_listed(again, 0)
        self.assertEqual(self.list_lines(), lines)
        self.assertEqual(len(self.containers("developer")), 2)
        self.assertEqual(len(self.containers("reviewer")), 3)
        self.assert_back()

    def test_a_finding_at_the_threshold_still_gets_its_answer(self):
        """work-item-316, check 4."""
        self.round_off()
        result = self.answer(FAKE_SEVERITIES='["medium", "low"]', FAKE_NOTES=NOTES, FAKE_ANSWERS=la.CORRECTED)
        self.assert_listed(result, 2)
        self.assertIn("decision: answer: round 1 of 3, open at medium or above", result.stdout)
        self.assertEqual(len(self.containers("developer")), 1)
        self.assertEqual([r["kind"] for r in self.records()], ["answer"])
        self.assertEqual(len(self.list_lines()), 2)
        self.assertFalse([line for line in self.list_lines() if ": medium: " in line])


class Record(Answer):
    def test_the_record_names_the_round_off_and_the_count(self):
        """work-item-316, check 5."""
        self.round_off()
        measure = self.dir / "entries.jsonl"
        result = self.answer(FAKE_SEVERITIES='["low"]', FAKE_NOTES=NOTES, CHARTER_LOCAL_MEASURE=str(measure))
        self.assert_listed(result, 2)
        records = self.list_records()
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual((record["kind"], record["small_points"], record["listed"], record["points"], record["outcome"]),
                         ("small points list", "list", 2, 2, "listed"))
        self.assertEqual(record["list"], str(self.folder / "small-points.md"))
        self.assertEqual(record["answered"], self.head)
        for key in ("turns", "duration_seconds", "measured_seconds", "cost_usd", "commit"):
            self.assertIsNone(record[key], key)
        self.assertIn("the round for the small points is off", record["reason"])
        name = sorted((self.folder / "records").glob("*-small-points.json"))[0]
        self.assertIn(f"record: {name}", result.stdout)
        # The measure of a list counts the start of the reviewer only: no agent start for the list.
        entries = [json.loads(line) for line in measure.read_text().splitlines()]
        agents = [e for e in entries if e.get("kind") == cl.ENTRY_AGENT]
        self.assertEqual([e["role"] for e in agents], [cl.ROLE_REVIEWER])
        # No step counts the record as an answer or as the run.
        start = cl.Start(self.contract, self.clone, 7)
        self.assertEqual(cl.records_of(start), [])
        self.assertIsNone(cl.run_of(start))


class Verdict(lv.Temp):
    def reasons(self) -> list[str]:
        return lv.Temp.record(self)["reasons"]

    def write_reports(self, severities: list[str]) -> None:
        folder = self.folder / "reviews"
        folder.mkdir(exist_ok=True)
        for i, severity in enumerate(severities):
            commit = self.head if i == len(severities) - 1 else lv.OTHER
            (folder / f"2026121{i}T000000000000Z-issue-7-{commit}.md").write_text(lv.report_text(commit, severity))

    def test_the_round_off_counts_as_answered_small_points(self):
        """work-item-316, check 6, on the rule of ready-below-the-threshold (decision E42): with the round off or on,
        the verdict names no answer on the small points and merges."""
        cases = (("before the merge", ["low"]), ("at the limit", ["medium", "medium", "low"]))
        for name, severities in cases:
            for off in (False, True):
                with self.subTest(case=name, off=off):
                    self.setUp()
                    self.agent_tier()
                    if off:
                        self.set_contract("code_blocks = true", 'code_blocks = true\nsmall_points = "list"')
                    self.write_reports(severities)
                    result = self.verdict()
                    out = result.stdout + result.stderr
                    reasons = self.reasons()
                    self.assertEqual(lv.Temp.record(self)["verdict"], "ready", reasons)
                    small = [r for r in reasons + result.stdout.splitlines()
                             if SMALL_FIRST in r or NOT_STARTED in r]
                    # No reason on the small points, and the merge, with the round off or on.
                    self.assertEqual(small, [], out)
                    self.assertEqual(result.returncode, 0, out)
                    self.assertEqual(len(self.merges()), 1)
                    self.assert_back()
        # The same verdict as with an answered small point: the record of an answer on the small points, round on.
        self.setUp()
        self.agent_tier()
        self.write_reports(["low"])
        (self.folder / "records" / "20261209T000000000000Z-issue-7-answer.json").write_text(json.dumps({
            "issue": 7, "branch": "run/7", "outcome": "answered", "reason": "", "kind": "small points", "round": 1,
            "answered": "c" * 40, "answers": [], "commit": None, "url": lv.URL}))
        answered = self.verdict()
        answered_reasons = [re.sub(r"[0-9a-f]{40}", "<commit>", r) for r in self.reasons()]
        self.setUp()
        self.agent_tier()
        self.set_contract("code_blocks = true", 'code_blocks = true\nsmall_points = "list"')
        self.write_reports(["low"])
        listed = self.verdict()
        self.assertEqual([re.sub(r"[0-9a-f]{40}", "<commit>", r) for r in self.reasons()], answered_reasons)
        self.assertEqual(listed.returncode, answered.returncode)
        # A failed gate of the documents is still not ready with the round off.
        self.setUp()
        self.agent_tier()
        self.set_contract("code_blocks = true", 'code_blocks = true\nsmall_points = "list"')
        self.contract.write_text(self.contract.read_text()
                                 + '\n[documents]\nnecessary = ["README.md"]\ncode_paths = ["**"]\n')
        self.write_reports(["low"])
        result = self.verdict()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(lv.Temp.record(self)["verdict"], "not ready")
        self.assertEqual(self.merges(), [])


class Documents(Answer):
    def test_a_failed_gate_of_the_documents_goes_to_a_person(self):
        """work-item-316, check 6: with the round off, a failed gate of the documents goes into no list; no agent
        starts, and a person decides (exit code 3)."""
        self.round_off()
        self.contract.write_text(self.contract.read_text()
                                 + '\n[documents]\nnecessary = ["README.md"]\ncode_paths = ["**"]\n')
        result = self.answer(FAKE_SEVERITIES='["low"]', FAKE_NOTES=NOTES)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("the gate of the documents failed, and the round for the small points is off", result.stdout)
        self.assertEqual(self.containers("developer"), [])
        self.assertEqual(len(self.list_lines()), 2)
        self.assertFalse([line for line in self.list_lines() if "document" in line])
        self.assert_back()


class CodeHost(Answer):
    def test_the_decisions_of_the_code_host_do_not_change(self):
        """work-item-316, check 7."""
        head = "a" * 40
        facts = {"change_request": 1, "linked_issues": [{"number": 1, "state": "open"}],
                 "changed_files": ["src/app.py"], "reason_for_no_document_change": None,
                 "unresolved_review_threads": 0, "checks": {"python3 -m unittest": "pass"}, "head_commit": head,
                 "code_review_reports": ["medium", "low"], "code_review_commit": head,
                 "run": {"commit": "b" * 40, "turns": None, "duration_seconds": None, "cost_usd": None},
                 "answered": ["b" * 40], "head_branch": "run/1", "state": "open", "from_fork": False}
        limit = {**facts, "code_review_reports": ["medium", "medium", "low"]}
        path = self.dir / "facts.json"
        self.set_contract('approver = "leader"', 'approver = "agent"')
        self.set_contract("code_blocks = false", "code_blocks = true")
        original = self.contract.read_text()

        def outputs() -> list[tuple[int, str]]:
            found = []
            for each in (facts, limit):
                path.write_text(json.dumps(each))
                for command in ("answer", "verdict"):
                    done = subprocess.run([sys.executable, str(GATE_SCRIPT), command, "--facts", str(path),
                                           "--contract", str(self.contract)], capture_output=True, text=True,
                                          check=False)
                    found.append((done.returncode, done.stdout + done.stderr))
            return found

        today = outputs()
        # ready-below-the-threshold (decision E42): no answer on the small points, no wait, and no line on them.
        self.assertIn("start=false", today[0][1])
        self.assertNotIn("small=true", today[0][1])
        self.assertNotIn(SMALL_FIRST, today[1][1])
        self.assertNotIn(NOT_STARTED, today[3][1])
        for value in ("list", "answer"):
            with self.subTest(value=value):
                self.contract.write_text(original.replace("code_blocks = true",
                                                          f'code_blocks = true\nsmall_points = "{value}"'))
                self.assertEqual(outputs(), today)
                e = cc.effective_contract(self.contract, cc.DEFAULT_SCHEMA, None, cc.DEFAULT_CACHE_DIR)
                self.assertEqual(e.values.get(cl.FIELD_SMALL_POINTS), value)
                self.assertFalse(cg.answer_of(facts, e, False)[0])
        # The scripts of the code host never read the field.
        for name in ("charter_gate.py", "charter_run.py", "charter_facts_github.py"):
            self.assertNotIn("small_points\"", (ROOT / "charter" / "scripts" / name).read_text().replace(
                "small_points_answered\"", ""))
            self.assertNotIn("review.small_points", (ROOT / "charter" / "scripts" / name).read_text())


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-316, check 8."""
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        self.assertGreaterEqual(tuple(int(p) for p in versions.pop().split(".")), (0, 5, 22))
        contract = (ROOT / "docs" / "contract.md").read_text()
        self.assertRegex(contract, r"\| `review\.small_points` \| text \|.*`answer`.*`list`.*local run only")
        section = contract[contract.index("### The list of the small points of a local run"):]
        section = section[:section.index("\n### ", 5)]
        for text in ("(version 0.5.22)", "`review.small_points`", "`answer`", "`list`", "local run only",
                     "`small-points.md`", "`- #N: <severity>: <text> (review of <commit>)`", "`small points list`",
                     "`listed`", "the verdict", "code host"):
            self.assertIn(text, section)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertRegex(decisions, r"(?m)^\| B36 \| .*`review\.small_points.*local run only.*\| .*56 issues.*\|")
        self.assertIn("review.small_points", (ROOT / "docs" / "product.md").read_text())
        for name in ("person.toml", "charter.toml"):
            text = (ROOT / "charter" / "templates" / name).read_text()
            self.assertRegex(text, r"(?m)^# small_points = ")
            self.assertNotRegex(text, r"(?m)^small_points")
            self.assertIn("local run only", text)
        schema = cc.load_toml(ROOT / "charter" / "schema" / "contract.toml")
        field = schema["fields"]["review.small_points"]
        self.assertEqual(field["kind"], "text")
        self.assertIn("local run only", field["note"])
        self.assertIn("review.small_points", cl.__doc__)
        self.assertIn("`list`", cl.__doc__)
        # The contract of this repo does not change: no value of the field.
        self.assertNotIn("small_points", (ROOT / "charter.toml").read_text())


if __name__ == "__main__":
    unittest.main()
