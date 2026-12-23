"""Tests of work-item-315: the record of a run of an agent names the real number of turns and the real duration of the
step. The output of an agent whose work has more than one part holds one result for each part; the reader sums them,
the local run asks claude for the form that prints each part, and each local record holds the time of the step that
the program measured itself, beside the duration that the agent reports. The stand-in tools of the tests of the local
run (fake `gh`, fake `docker`) stand on the path; a wrapper of the fake `docker` prints the output of each agent as the
lines of `stream-json` with two results, and waits a known time. No model, no network, and no code host.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_facts_github as cf  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_local as cl  # noqa: E402
import charter_review as rv  # noqa: E402
import charter_run as cr  # noqa: E402
import test_local_answer as la  # noqa: E402
import test_local_main_branch as lmb  # noqa: E402
import test_local_review as lrv  # noqa: E402
import test_local_run as lr  # noqa: E402

COMMIT = "a" * 40
# The first part of the work of a stand-in agent: its result, before the result of the second part.
FIRST_PART = {"type": "result", "subtype": "success", "is_error": False, "result": "The first part.",
              "num_turns": 3, "duration_ms": 4000, "total_cost_usd": 0.1, "modelUsage": {"claude-haiku-5-5": {}}}

# The wrapper of a fake docker: a check runs the fake as it is. Each other start waits FAKE_WAIT seconds, runs the
# fake, and prints its output as the lines of `stream-json`: one message of type `system`, the result of the first part
# (FAKE_FIRST), and each message of the output of the fake, the result of the second part among them. With
# FAKE_DURATION_MS, each result reports that duration.
WRAPPER = r'''#!/usr/bin/env python3
import json, os, subprocess, sys, time
args = sys.argv[1:]
inner = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docker-inner")
if "--check" in args:
    sys.exit(subprocess.run([inner, *args]).returncode)
time.sleep(float(os.environ.get("FAKE_WAIT", "0")))
done = subprocess.run([inner, *args], capture_output=True, text=True)
sys.stderr.write(done.stderr)
try:
    data = json.loads(done.stdout)
except ValueError:
    data = None
messages = data if isinstance(data, list) else [data] if isinstance(data, dict) else []
first = json.loads(os.environ["FAKE_FIRST"])
lines = [{"type": "system", "subtype": "init"}, first, *messages]
duration = os.environ.get("FAKE_DURATION_MS")
for message in lines:
    if duration is not None and message.get("type") == "result":
        message["duration_ms"] = int(duration)
    print(json.dumps(message))
sys.exit(done.returncode)
'''


def wrap(fake: Path) -> None:
    """The fake docker of a fixture behind the wrapper."""
    (fake / "docker").rename(fake / "docker-inner")
    (fake / "docker").write_text(WRAPPER)
    (fake / "docker").chmod(0o755)


def fixture(test: unittest.TestCase, cls: type, name: str) -> unittest.TestCase:
    """A fixture of another test class, set up for this test and cleaned up at its end, with the wrapper."""
    other = cls(name)
    other.setUp()
    test.addCleanup(other.doCleanups)
    wrap(other.fake)
    return other


def lines_of(*messages: dict) -> str:
    return "".join(json.dumps(message) + "\n" for message in messages)


def run_cli(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cr.main(list(argv))
    return code, out.getvalue()


SECOND_PART = {"type": "result", "subtype": "success", "is_error": False, "result": "The second part.",
               "num_turns": 5, "duration_ms": 6000, "total_cost_usd": 0.25, "modelUsage": {"claude-opus-5-5": {}}}


class Sum(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def file(self, name: str, text: str) -> Path:
        path = self.dir / name
        path.write_text(text)
        return path

    def test_the_numbers_are_the_sums_over_each_part_of_the_work(self):
        """work-item-315, check 1."""
        system = {"type": "system", "subtype": "init"}
        assistant = {"type": "assistant", "message": {"content": []}}
        forms = {
            "a list of messages": json.dumps([system, FIRST_PART, assistant, SECOND_PART]),
            "lines of stream-json": lines_of(system, FIRST_PART, assistant, SECOND_PART),
            "lines with a cut last line": lines_of(system, FIRST_PART, assistant, SECOND_PART) + '{"type": "resu',
        }
        for form, text in forms.items():
            with self.subTest(form=form):
                path = self.file("agent.json", text)
                self.assertEqual(cr.agent_results(path), [FIRST_PART, SECOND_PART])
                whole = cr.agent_result(path)
                self.assertEqual((whole["num_turns"], whole["duration_ms"]), (8, 10000))
                self.assertAlmostEqual(whole["total_cost_usd"], 0.25)  # the last total (work-item-322)
                self.assertEqual(whole["result"], "The second part.")
                self.assertEqual(set(whole["modelUsage"]), {"claude-haiku-5-5", "claude-opus-5-5"})
                self.assertFalse(cr.agent_failed(whole))
                self.assertEqual(cr.models([path]), ["claude-haiku-5-5", "claude-opus-5-5"])
                self.assertEqual(rv.result_text(text), "The second part.")
        # The form `json`: one object, the result itself, gives the numbers of today.
        one = self.file("one.json", json.dumps(SECOND_PART))
        self.assertEqual(cr.agent_result(one), SECOND_PART)
        self.assertEqual(cr.numbers([one]), (5, 6000, 0.25))
        self.assertEqual(cr.agent_result(self.file("line.json", lines_of({"type": "system"}, SECOND_PART))),
                         SECOND_PART)
        # A failure is judged on the last result; a key that no result holds is not in the whole.
        failed = self.file("failed.json", lines_of(FIRST_PART, {"type": "result", "subtype": "error_max_turns",
                                                                "is_error": True, "num_turns": 2}))
        whole = cr.agent_result(failed)
        self.assertTrue(cr.agent_failed(whole))
        self.assertEqual(whole["num_turns"], 5)
        self.assertEqual(whole["duration_ms"], 4000)
        bare = self.file("bare.json", lines_of({"type": "result", "subtype": "success"},
                                               {"type": "result", "subtype": "success"}))
        self.assertEqual(cr.agent_result(bare), {"type": "result", "subtype": "success"})
        self.assertEqual(cr.numbers([bare]), (None, None, None))
        # Nothing: a missing file, a file that is no JSON, and an output with no result.
        for name, text in (("missing", None), ("not json", "hello\nworld\n"),
                           ("no result", lines_of({"type": "system"}, {"type": "assistant"}))):
            with self.subTest(case=name):
                path = self.dir / "nothing.json"
                path.unlink(missing_ok=True)
                if text is not None:
                    path.write_text(text)
                self.assertEqual(cr.agent_results(path), [])
                self.assertIsNone(cr.agent_result(path))
                self.assertEqual(cr.numbers([path]), (None, None, None))
        self.assertIsNone(rv.result_text("hello\nworld\n"))
        # `record` and `outcome`: the sums over both results and over each --agent; the models are the union.
        parts = self.file("parts.json", lines_of({"type": "system"}, FIRST_PART, SECOND_PART))
        other = self.file("other.json", json.dumps({**SECOND_PART, "modelUsage": {"claude-sonnet-5-5": {}}}))
        code, out = run_cli(cr.CMD_RECORD, "--agent", str(parts), "--agent", str(other), "--commit", COMMIT)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines(), [cg.RUN_MARKER,
                                            f"Run: commit={COMMIT} turns=13 duration_seconds=16 cost_usd=0.50"])
        block = cf.run_block("The change.\n\n" + out)
        self.assertEqual((block[cg.RUN_TURNS], block[cg.RUN_DURATION]), (13, 16))
        self.assertAlmostEqual(block[cg.RUN_COST], 0.5)
        code, out = run_cli(cr.CMD_OUTCOME, "--state", "published", "--agent", str(parts), "--agent", str(other),
                            "--url", "https://github.com/bob/app/pull/12")
        self.assertEqual(code, 0, out)
        for line in ("Turns: 13", "Duration: 16 s", "Cost: 0.50 USD",
                     "Models: claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5"):
            self.assertIn(line, out.splitlines())


class Local(lr.Temp):
    def setUp(self):
        super().setUp()
        wrap(self.fake)

    def test_a_run_of_two_parts_holds_the_sum(self):
        """work-item-315, check 2."""
        result = self.local(FAKE_FIRST=json.dumps(FIRST_PART))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("outcome: published", result.stdout)
        record = self.records()[0]
        # The stand-in agent of the tests of the local run reports 4 turns, 12.5 s, and 0.42 USD in its second part.
        self.assertEqual(record["turns"], 3 + 4)
        self.assertEqual(record["duration_seconds"], 4.0 + 12.5)
        self.assertAlmostEqual(record["cost_usd"], 0.42)  # the last total (work-item-322)
        args = self.agent_calls()[0]
        tail = args[args.index("charter-run-app") + 1:]
        self.assertEqual(tail[2:], ["--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions"])
        self.assertEqual(cl.CLAUDE_ARGS[:3], ("--output-format", "stream-json", "--verbose"))
        self.assertEqual(cl.REVIEW_ARGS, ("--output-format", "stream-json", "--verbose"))


WAIT = 0.6         # the seconds that the stand-in agent waits at each start
REPORTED_MS = 50   # the duration that each result of the stand-in agent reports


class Measured(unittest.TestCase):
    def env_of(self, other: unittest.TestCase) -> dict:
        return other.env(FAKE_FIRST=json.dumps(FIRST_PART), FAKE_WAIT=str(WAIT), FAKE_DURATION_MS=str(REPORTED_MS))

    def assert_measured(self, record: dict, starts: int) -> None:
        self.assertIn(cl.RECORD_MEASURED, record)
        self.assertGreaterEqual(record[cl.RECORD_MEASURED], WAIT * starts)
        self.assertEqual(record["duration_seconds"], round(2 * REPORTED_MS * starts / 1000, 3))
        self.assertLess(record["duration_seconds"], record[cl.RECORD_MEASURED])

    def test_the_record_holds_the_measured_time_of_the_step(self):
        """work-item-315, check 3."""
        run = fixture(self, lr.Run, "test_a_ready_issue_ends_as_a_change_request")
        result = run.local(env=self.env_of(run))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assert_measured(run.records()[0], 1)
        # The review: the reviewer of the fixture prints a complete report of the head commit.
        review = fixture(self, lrv.Review, "test_the_report_of_a_local_review_is_a_file_in_the_folder_of_the_person")
        result = review.review(env=self.env_of(review))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        records = [json.loads(p.read_text()) for p in sorted((review.folder / "records").glob("*-review.json"))]
        self.assertEqual(len(records), 1)
        self.assert_measured(records[0], 1)
        self.assertEqual(records[0]["tries"], 1)
        # The turns: the first part and the result of the sample of the reviewer, one-report.json.
        sample = json.loads((lrv.SAMPLES / "one-report.json").read_text())
        reported = [m for m in (sample if isinstance(sample, list) else [sample]) if m.get("type") == "result"]
        self.assertEqual(records[0]["turns"], FIRST_PART["num_turns"] + sum(m["num_turns"] for m in reported))
        # The answer: one answer of the developer, and the reviewer after it.
        answer = fixture(self, la.Container, "test_the_answer_runs_in_a_fresh_container_with_the_report_as_data")
        result = answer.answer(env=answer.env(FAKE_FIRST=json.dumps(FIRST_PART), FAKE_WAIT=str(WAIT),
                                              FAKE_DURATION_MS=str(REPORTED_MS), FAKE_SEVERITIES='["medium", "none"]',
                                              FAKE_ANSWERS=la.CORRECTED))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        answers = answer.records()
        self.assertTrue(answers)
        self.assert_measured(answers[0], 1)
        self.assertEqual(answers[0]["turns"], FIRST_PART["num_turns"] + 4)
        # The turn of the main branch: a conflict with the main branch, one turn of the agent, its sum of turns.
        main = fixture(self, lmb.Record, "test_the_record_names_the_turn_and_its_cost")
        main.move_main({"app.py": "print('main')\n"})
        result = main.review(FAKE_SEVERITIES='["none"]', FAKE_CHANGES=json.dumps({"app.py": "print('both')\n"}),
                             FAKE_FIRST=json.dumps(FIRST_PART), FAKE_WAIT=str(WAIT), FAKE_DURATION_MS=str(REPORTED_MS))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        turns = main.main_records()
        self.assertEqual(len(turns), 1)
        self.assert_measured(turns[0], 1)
        self.assertEqual(turns[0]["turns"], FIRST_PART["num_turns"] + 4)
        # A record of before, with no such field: the measure of a list reads its cost as before.
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        (folder / cl.RECORDS_DIR).mkdir()
        old = {"issue": 7, "outcome": "published", "turns": 4, "duration_seconds": 12.5, "cost_usd": 0.42}
        new = {**old, cl.RECORD_MEASURED: 20.0, "cost_usd": 0.5}
        (folder / cl.RECORDS_DIR / "1-issue-7.json").write_text(json.dumps(old))
        (folder / cl.RECORDS_DIR / "2-issue-7.json").write_text(json.dumps(new))
        self.assertAlmostEqual(cl.cost_of(folder, ["1-issue-7.json"]), 0.42)
        self.assertAlmostEqual(cl.cost_of(folder, ["1-issue-7.json", "2-issue-7.json"]), 0.92)
        self.assertEqual(cl.measured_seconds([]), None)
        self.assertEqual(cl.measured_seconds([0.1234, 1.0]), 1.123)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-315, check 4."""
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 5, 21))
        contract = (ROOT / "docs" / "contract.md").read_text()
        for text in ("version 0.5.21", "the sums over each result", "`stream-json`", "`measured_seconds`",
                     "`--verbose`"):
            self.assertIn(text, contract)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertRegex(decisions, r"(?m)^\| H4 \| .*each result.*measured.*\| .*56 issues.*\|")
        product = (ROOT / "docs" / "product.md").read_text()
        self.assertIn("measured time of the step", product)


if __name__ == "__main__":
    unittest.main()
