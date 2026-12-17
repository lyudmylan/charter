"""Tests of the measure of a list of a local run: with the flag `lines.on` of the contract of a person, the program of a
list, `charter-local --queue`, records for each issue each step with its start, its end, its line, and its exit code,
the moment the issue became ready and the moment of its merge, and the counts that its steps report, in one JSON file
of `measures/` of the folder of the person for each list; at the end it prints the measure after the summary. The list
runs in the process of the test with a fake step in the place of `charter-local --issue N`, as in
`tests/test_lines_of_a_local_run.py`, which here also writes entries into the path of its environment and records into
`records/`, as a step does; a real step runs with the world of `tests/test_copies_of_a_local_run.py`. A clone with a
bare origin, a fake `gh`, and a fake `docker` stand in a temporary folder. No container starts and no network is used.
The tests wait for files that the fake steps write, not for a time, and a test of a time checks its order and its sum,
not a value of the clock. Intent: work-item-303. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_container as ccont  # noqa: E402
import charter_local as cl  # noqa: E402
import test_copies_of_a_local_run as tc  # noqa: E402
import test_lines_of_a_local_run as tl  # noqa: E402

VERSION = (0, 5, 15)
STEPS = ["run", "answer", "verdict"]
ONE_LINE = ("--lines", "1")
ISSUE_LINE = re.compile(r"^measure: #(\d+): start to ready (-|\d+\.\d s); ready to merged (-|\d+\.\d s); checks (\d+) "
                        r"in (\d+\.\d) s; (?:kept results \d+; )?turns on the main branch (\d+); agent starts (\d+); "
                        r"cost (\d+\.\d{4}) USD$")
LIST_LINE = re.compile(r"^measure: the list: work (\d+\.\d) s; lines (\d+); merged (\d+); waits for a person (\d+); "
                       r"not started (\d+); at a step (\d+); no issue on a line (\d+\.\d) s; checks (\d+) in "
                       r"(\d+\.\d) s; (?:kept results \d+; )?turns on the main branch (\d+); agent starts (\d+); "
                       r"cost (\d+\.\d{4}) USD$")

# The fake step of `tests/test_lines_of_a_local_run.py`, which also writes, as a step of `charter-local` does, one entry
# for each check run, agent start, turn on the main branch, and merge of its case into the file of the path of its
# environment, and one record for each cost of its case into `records/` of the folder of the person (a record of
# another issue too). Each call is recorded with the path of its entries.
FAKE_STEP = r'''#!/usr/bin/env python3
import datetime, json, os, sys, time
args = sys.argv[1:]
number = int(args[args.index("--issue") + 1])
step = "answer" if "--answer" in args else "verdict" if "--verdict" in args else "run"
folder = os.path.dirname(os.path.abspath(args[args.index("--contract") + 1]))
marks = os.environ["FAKE_MARKS"]
entries = os.environ.get("CHARTER_LOCAL_MEASURE")
with open(os.environ["FAKE_STEP_LOG"], "a") as log:
    log.write(json.dumps({"issue": number, "step": step, "root": args[args.index("--root") + 1],
                          "copy": os.environ.get("CHARTER_LOCAL_COPY"), "measure": entries}) + "\n")
default = {"run": {"lines": ["outcome: published"]}, "answer": {"lines": ["decision: closed"]},
           "verdict": {"lines": ["ready", "merge: merged at abc"]}}[step]
case = json.loads(open(os.environ["FAKE_PLAN"]).read()).get(f"{number}:{step}", default)

def now(shift=0.0):
    moment = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=shift)
    return moment.isoformat(timespec="microseconds")

def entry(kind, **values):
    if entries:
        with open(entries, "a") as out:
            out.write(json.dumps({"kind": kind, **values}) + "\n")

def record(issue, cost, index):
    os.makedirs(os.path.join(folder, "records"), exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%f") + str(index) + "Z"
    suffix = {"run": "", "answer": "-answer", "verdict": "-review"}[step]
    with open(os.path.join(folder, "records", f"{stamp}-issue-{issue}{suffix}.json"), "w") as out:
        out.write(json.dumps({"issue": issue, "cost_usd": cost}))

start = now()
for seconds in case.get("checks", []):
    began = datetime.datetime.now(datetime.timezone.utc)
    entry("check", command="true", start=began.isoformat(timespec="microseconds"),
          end=(began + datetime.timedelta(seconds=seconds)).isoformat(timespec="microseconds"), code=0)
for _ in range(case.get("agents", 0)):
    entry("agent", role="developer", start=now())
for _ in range(case.get("turns", 0)):
    entry("main branch", start=now())
for index, cost in enumerate(case.get("records", [])):
    record(number, cost, index)
for index, (other, cost) in enumerate(case.get("other", [])):
    record(other, cost, 5 + index)
for line in case.get("lines", default.get("lines", [])):
    print(line, flush=True)
open(os.path.join(marks, f"started-{number}-{step}"), "w").write(str(os.getpid()))
if case.get("hold"):
    while not os.path.exists(os.path.join(marks, f"release-{number}")):
        time.sleep(0.02)
if case.get("merge"):
    entry("merge", end=now(), commit="abc")
open(os.path.join(marks, f"ended-{number}-{step}"), "w").write("")
sys.exit(case.get("code", 0))
'''


def moment(text: str) -> datetime.datetime:
    found = datetime.datetime.fromisoformat(text)
    assert found.utcoffset() == datetime.timedelta(0), text
    return found


def seconds(first: str, last: str) -> float:
    return (moment(last) - moment(first)).total_seconds()


class Temp(tl.Temp):
    """The world of the lines, with the fake step that writes entries and records."""

    def setUp(self):
        super().setUp()
        (self.fake / "step").write_text(FAKE_STEP)

    def measure(self) -> dict:
        return json.loads(Path(self.data()["measure"]).read_text())

    def files(self) -> list[Path]:
        folder = self.folder / cl.MEASURES_DIR
        return sorted(path for path in folder.iterdir() if path.suffix == ".json") if folder.is_dir() else []

    def issues(self, measure: dict) -> dict[int, dict]:
        return {each["number"]: each for each in measure["issues"]}


class Steps(Temp):
    def test_each_step_of_each_issue_has_its_times_and_its_code(self):
        """work-item-303, check 1."""
        self.set_plan({"11:verdict": {"lines": ["ready", "merge: merged at abc"], "merge": True}})
        code, out = self.queue(10, 11, more=ONE_LINE)
        self.assertEqual(code, 0, out)
        files = self.files()
        self.assertEqual(files, [Path(self.data()["measure"])])
        self.assertEqual(files[0].parent, self.folder.resolve() / cl.MEASURES_DIR)
        measure = self.measure()
        issues = self.issues(measure)
        self.assertEqual([each["number"] for each in measure["issues"]], [10, 11])
        for number in (10, 11):
            with self.subTest(issue=number):
                steps = issues[number]["steps"]
                self.assertEqual([each["step"] for each in steps], STEPS)
                for each in steps:
                    self.assertEqual((each["line"], each["code"], each["stopped"]), (1, 0, False))
                    self.assertLessEqual(moment(each["start"]), moment(each["end"]))
                for before, after in zip(steps, steps[1:]):
                    self.assertLessEqual(moment(before["end"]), moment(after["start"]))
                self.assertEqual(issues[number]["ready"], steps[1]["end"])
                self.assertLessEqual(moment(issues[number]["ready"]), moment(issues[number]["merged"]))
                self.assertLessEqual(moment(issues[number]["merged"]), moment(steps[2]["end"]))
                self.assertEqual(issues[number]["state"], "merged")
                self.assertGreaterEqual(issues[number]["ready_to_merged_seconds"], 0)
                self.assertAlmostEqual(issues[number]["ready_to_merged_seconds"],
                                       seconds(issues[number]["ready"], issues[number]["merged"]), delta=0.001)
                self.assertGreaterEqual(issues[number]["start_to_ready_seconds"], 0)
        self.assertEqual(issues[10]["merged"], issues[10]["steps"][2]["end"], "no merge entry: the end of the verdict")
        self.assertEqual(issues[11]["merged"], issues[11]["steps"][2]["merged"], "the merge entry of the verdict")
        self.assertLess(moment(issues[10]["steps"][2]["end"]), moment(issues[11]["steps"][0]["start"]))
        self.assertLessEqual(moment(measure["start"]), moment(issues[10]["steps"][0]["start"]))
        self.assertLessEqual(moment(issues[11]["steps"][2]["end"]), moment(measure["end"]))
        self.assertEqual(measure["lines"], 1)
        self.assertEqual(len(measure["parts"]), 1)
        self.assertEqual(measure["counts"], {"merged": 2, "waits for a person": 0, "not started": 0, "at a step": 0})

    def test_an_issue_that_waits_has_no_ready_and_no_merge(self):
        """work-item-303, check 2."""
        self.set_plan({"10:answer": {"lines": ["for the person: a finding stays"], "code": 3}})
        code, out = self.queue("10", "11:99", more=ONE_LINE)
        self.assertEqual(code, 3, out)
        issues = self.issues(self.measure())
        self.assertEqual([each["step"] for each in issues[10]["steps"]], ["run", "answer"])
        self.assertEqual([each["code"] for each in issues[10]["steps"]], [0, 3])
        self.assertIsNone(issues[10]["ready"])
        self.assertIsNone(issues[10]["merged"])
        self.assertIsNone(issues[10]["start_to_ready_seconds"])
        self.assertIsNone(issues[10]["ready_to_merged_seconds"])
        self.assertEqual(issues[10]["state"], "waits for a person")
        self.assertEqual(issues[11]["steps"], [])
        self.assertEqual(issues[11]["state"], "not started")
        self.assertIsNone(issues[11]["start"])
        self.assertEqual(self.measure()["counts"],
                         {"merged": 0, "waits for a person": 1, "not started": 1, "at a step": 0})

    def test_merged_is_the_end_of_the_verdict_with_no_report(self):
        """work-item-303, check 17."""
        code, out = self.queue(10, more=ONE_LINE)
        self.assertEqual(code, 0, out)
        issue = self.issues(self.measure())[10]
        verdict = issue["steps"][2]
        self.assertEqual((verdict["step"], verdict["code"], verdict["stopped"]), ("verdict", 0, False))
        self.assertIsNone(verdict["merged"], "the verdict step reported no merge")
        self.assertEqual(issue["merged"], verdict["end"])
        self.assertEqual(issue["state"], "merged")


class Counts(Temp):
    def test_the_counts_and_the_cost_are_the_sums_over_the_steps(self):
        """work-item-303, check 3."""
        records = self.folder / cl.RECORDS_DIR
        records.mkdir()
        (records / "20260101T000000000000Z-issue-10.json").write_text(json.dumps({"issue": 10, "cost_usd": 100.0}))
        self.set_plan({
            "10:run": {"lines": ["outcome: published"], "checks": [0.5, 0.25], "agents": 1, "records": [0.25]},
            "10:answer": {"lines": ["decision: closed"], "checks": [1.0], "agents": 2, "turns": 1,
                          "records": [0.5, None], "other": [[77, 9.0]]},
            "10:verdict": {"lines": ["ready"], "checks": [0.125], "merge": True, "records": [0.0625]},
        })
        code, out = self.queue(10, more=ONE_LINE)
        self.assertEqual(code, 0, out)
        issue = self.issues(self.measure())[10]
        self.assertEqual(issue["checks"], 4)
        self.assertAlmostEqual(issue["check_seconds"], 1.875, places=3)
        self.assertEqual(issue["main_turns"], 1)
        self.assertEqual(issue["agent_starts"], 3)
        self.assertAlmostEqual(issue["cost_usd"], 0.8125, places=6)
        self.assertEqual([each["checks"] for each in issue["steps"]], [2, 1, 1])
        self.assertEqual([each["agent_starts"] for each in issue["steps"]], [1, 2, 0])
        self.assertEqual([len(each["records"]) for each in issue["steps"]], [1, 2, 1])
        self.assertFalse([name for each in issue["steps"] for name in each["records"] if "-issue-77" in name])


class Entries(unittest.TestCase):
    def test_a_step_reports_its_check_runs_and_agent_starts(self):
        """work-item-303, check 4."""
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        world = tc.World(base / "w", tc.FLAG_ON)
        written = world.contract.read_text()
        self.assertIn('quality = ["true"]', written)
        world.contract.write_text(written.replace('quality = ["true"]', 'quality = ["true", "exit 0"]'))
        entries = base / "entries.jsonl"
        result = world.local("--issue", "9", **{cl.MEASURE_VARIABLE: str(entries)})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        found = [json.loads(line) for line in entries.read_text().splitlines()]
        checks = [each for each in found if each["kind"] == cl.ENTRY_CHECK]
        self.assertEqual([each["command"] for each in checks], ["true", "exit 0"])
        for each in checks:
            self.assertEqual(each["code"], 0)
            self.assertLessEqual(moment(each["start"]), moment(each["end"]))
        agents = [each for each in found if each["kind"] == cl.ENTRY_AGENT]
        self.assertEqual(len(agents), 1)
        self.assertEqual(agents[0]["role"], cl.ROLE_DEVELOPER)
        self.assertLessEqual(moment(agents[0]["start"]), moment(checks[0]["start"]))
        alone = world.env()
        alone.pop(cl.MEASURE_VARIABLE, None)
        before = sorted(base.rglob("*.jsonl"))
        result = world.command("charter-local", *world.args("--issue", "10"), env=alone)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(sorted(base.rglob("*.jsonl")), before)
        self.assertFalse((world.folder / cl.MEASURES_DIR).exists())


class Lines(Temp):
    def test_each_step_names_its_line_and_the_idle_seconds_add_up(self):
        """work-item-303, check 5."""
        code, out = self.queue(10, 11, 12, more=("--lines", "2"))
        self.assertEqual(code, 0, out)
        measure = self.measure()
        started = {(int(n), step): int(line) for n, line, step, _ in tl.START_LINE.findall(out)}
        self.assertEqual(len(started), 9)
        named = set()
        for each in measure["issues"]:
            self.assertEqual([step["step"] for step in each["steps"]], STEPS)
            for step in each["steps"]:
                self.assertEqual(step["line"], started[(each["number"], step["step"])])
                named.add(step["line"])
        self.assertEqual(named, {1, 2})
        self.assertEqual(measure["lines"], 2)
        self.assertGreaterEqual(measure["idle_seconds"], 0)
        self.assertLessEqual(measure["idle_seconds"], measure["work_seconds"] * 2 + 0.001)
        # A line holds its issue at least while each of its steps runs: no step time is idle.
        stepped = sum(seconds(step["start"], step["end"]) for each in measure["issues"] for step in each["steps"])
        self.assertLessEqual(measure["idle_seconds"], measure["work_seconds"] * 2 - stepped + 0.01)
        self.assertAlmostEqual(measure["work_seconds"], seconds(measure["start"], measure["end"]), places=2)


class Continue(Temp):
    WAIT = 1.5

    def test_a_continue_keeps_the_measure_and_the_stop_is_no_work(self):
        """work-item-303, check 6."""
        self.set_plan({"10:answer": {"lines": ["decision: closed"], "hold": True}})
        done = {}
        thread = self.in_thread(lambda: done.update(zip(("code", "out"), self.queue(10, more=ONE_LINE))))
        self.assertTrue(self.wait_for(lambda: self.mark("started-10-answer").exists()))
        self.stop_file.write_text("stop\n")
        thread.join(60)
        self.assertEqual(done.get("code"), 1, done.get("out"))
        path = self.data()["measure"]
        first = self.measure()
        self.assertEqual([(each["step"], each["stopped"]) for each in self.issues(first)[10]["steps"]],
                         [("run", False), ("answer", True)])
        time.sleep(self.WAIT)
        self.set_plan({})
        code, out = self.queue(10, more=ONE_LINE)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.data()["measure"], path)
        self.assertEqual(self.files(), [Path(path)])
        measure = self.measure()
        self.assertEqual(len(measure["parts"]), 2)
        self.assertGreaterEqual(seconds(measure["parts"][0]["end"], measure["parts"][1]["start"]), self.WAIT)
        issue = self.issues(measure)[10]
        self.assertEqual([each["step"] for each in issue["steps"]], ["run", "answer", "answer", "verdict"])
        self.assertEqual(issue["steps"][:2], self.issues(first)[10]["steps"], "the entries of the first part stay")
        self.assertEqual([each["part"] for each in issue["steps"]], [1, 1, 2, 2])
        self.assertEqual(issue["ready"], issue["steps"][2]["end"])
        whole = seconds(issue["start"], issue["ready"])
        self.assertGreaterEqual(whole - issue["start_to_ready_seconds"], self.WAIT - 0.01)
        self.assertGreaterEqual(seconds(measure["start"], measure["end"]) - measure["work_seconds"], self.WAIT - 0.01)
        self.assertEqual(measure["start"], measure["parts"][0]["start"])
        self.assertEqual(measure["end"], measure["parts"][1]["end"])

    def test_an_add_puts_its_issues_into_the_measure(self):
        """work-item-303, check 15."""
        self.set_plan({"10:run": {"lines": ["outcome: published"], "hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("started-10-run").exists()):
                return
            seen["add"] = subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--add", "20"],
                                         capture_output=True, text=True, check=False, env=dict(os.environ),
                                         timeout=120)
            seen["state"] = self.data()
            seen["measure"] = self.measure()

        watcher = self.in_thread(watch)
        code, out = self.queue(10, more=ONE_LINE)
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("measure", seen, out)
        self.assertEqual(seen["add"].returncode, 0, seen["add"].stdout + seen["add"].stderr)
        self.assertEqual(seen["state"]["numbers"], [10, 20])
        self.assertEqual([each["number"] for each in seen["measure"]["issues"]], seen["state"]["numbers"])
        added = self.issues(seen["measure"])[20]
        self.assertEqual((added["state"], added["steps"]), ("not started", []))
        measure = self.measure()
        self.assertEqual([each["number"] for each in measure["issues"]], self.data()["numbers"])
        self.assertEqual([each["step"] for each in self.issues(measure)[20]["steps"]], STEPS)
        self.assertEqual(self.issues(measure)[20]["state"], "merged")

    def test_a_killed_part_ends_at_its_last_entry(self):
        """work-item-303, check 16."""
        self.set_plan({"10:answer": {"lines": ["decision: closed"], "hold": True}})
        script = ("import sys; sys.path.insert(0, sys.argv[1]); import charter_local as cl; "
                  "cl.STEP_PROGRAM = [sys.argv[2]]; cl.POLL_SECONDS = 0.1; sys.exit(cl.main(sys.argv[3:]))")
        program = subprocess.Popen([sys.executable, "-c", script, str(ROOT / "charter" / "scripts"),
                                    str(self.fake / "step"), "--contract", str(self.contract), "--root",
                                    str(self.clone), "--queue", "10", *ONE_LINE],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ))
        self.addCleanup(lambda: program.poll() is None and program.kill())
        self.assertTrue(self.wait_for(lambda: self.mark("started-10-answer").exists()))
        program.kill()
        program.wait(60)
        self.mark("release-10").write_text("")
        self.assertTrue(self.wait_for(lambda: self.mark("ended-10-answer").exists()))
        path = self.data()["measure"]
        killed = self.measure()
        self.assertEqual(len(killed["parts"]), 1)
        last = killed["parts"][0]["end"]
        self.assertEqual([each["step"] for each in self.issues(killed)[10]["steps"]], ["run"])
        self.assertLessEqual(moment(self.issues(killed)[10]["steps"][0]["end"]), moment(last))
        written = datetime.datetime.fromtimestamp(Path(path).stat().st_mtime, datetime.timezone.utc)
        self.assertLess(abs((written - moment(last)).total_seconds()), 5, "the end is the time of the last write")
        self.set_plan({})
        code, out = self.queue(10, more=ONE_LINE)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.data()["measure"], path)
        measure = json.loads(Path(path).read_text())
        self.assertEqual(len(measure["parts"]), 2)
        self.assertEqual(measure["parts"][0]["end"], last, "the killed part ends at its last written entry")
        self.assertLessEqual(moment(last), moment(measure["parts"][1]["start"]))
        self.assertEqual([each["step"] for each in self.issues(measure)[10]["steps"]], STEPS)
        self.assertEqual([each["part"] for each in self.issues(measure)[10]["steps"]], [1, 2, 2])

    def test_a_queue_with_no_measure_reads_as_today(self):
        """work-item-303, check 18."""
        self.state.write_text(json.dumps({"numbers": [10, 11], "pid": None, "label": "the-label",
                                          "issues": [{"number": 10, "state": "at answer", "reason": None},
                                                     {"number": 11, "state": "not started", "reason": None}]}))
        code, out = self.queue(10, 11, more=ONE_LINE)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.calls(), [(10, "answer"), (10, "verdict"), *tl.all_steps(11)])
        self.assertEqual(self.states(), {10: "merged", 11: "merged"})
        self.assertEqual(self.data()["label"], "the-label")
        measure = self.measure()
        self.assertEqual(self.files(), [Path(self.data()["measure"])])
        self.assertEqual(len(measure["parts"]), 1)
        self.assertEqual([each["step"] for each in self.issues(measure)[10]["steps"]], ["answer", "verdict"])


class File(Temp):
    def test_each_list_writes_its_own_file(self):
        """work-item-303, check 7."""
        code, out = self.queue(10, more=ONE_LINE)
        self.assertEqual(code, 0, out)
        first = Path(self.data()["measure"])
        text = first.read_bytes()
        code, out = self.queue(11, more=ONE_LINE)
        self.assertEqual(code, 0, out)
        second = Path(self.data()["measure"])
        self.assertNotEqual(second, first)
        self.assertEqual(first.read_bytes(), text)
        self.assertEqual(self.files(), sorted([first, second]))
        self.assertEqual([each["number"] for each in self.measure()["issues"]], [11])


class Print(Temp):
    def test_the_measure_is_printed_after_the_summary(self):
        """work-item-303, check 8."""
        self.set_plan({"11:answer": {"lines": ["for the person: a finding stays"], "code": 3},
                       "10:run": {"lines": ["outcome: published"], "checks": [0.5], "agents": 1, "records": [0.25]}})
        code, out = self.queue(10, 11, 12, more=ONE_LINE)
        self.assertEqual(code, 3, out)
        lines = out.splitlines()
        at = lines.index(f"queue: {self.state}")
        self.assertEqual(lines[at - 3:at], ["#10: merged", "#11: waits for a person: answer: for the person: a "
                                            "finding stays", "#12: merged"])
        shown = lines[at + 1:]
        self.assertEqual(len(shown), 5, shown)
        found = [ISSUE_LINE.match(line) for line in shown[:3]]
        self.assertTrue(all(found), shown)
        self.assertEqual([int(each.group(1)) for each in found], [10, 11, 12])
        self.assertNotEqual(found[0].group(2), "-")
        self.assertNotEqual(found[0].group(3), "-")
        self.assertEqual((found[1].group(2), found[1].group(3)), ("-", "-"))
        self.assertEqual((found[0].group(4), found[0].group(5), found[0].group(8)), ("1", "0.5", "0.2500"))
        self.assertEqual(found[0].group(7), "1")
        sums = LIST_LINE.match(shown[3])
        self.assertTrue(sums, shown[3])
        self.assertEqual(sums.group(2, 3, 4, 5, 6), ("1", "2", "1", "0", "0"))
        self.assertEqual((sums.group(8), sums.group(12)), ("1", "0.2500"))
        self.assertEqual(shown[4], f"measure: {self.data()['measure']}")
        # The same lines at a stop.
        self.reset()
        self.set_plan({"20:answer": {"lines": ["decision: closed"], "hold": True}})
        done = {}
        thread = self.in_thread(lambda: done.update(zip(("code", "out"), self.queue(20, 21, more=ONE_LINE))))
        self.assertTrue(self.wait_for(lambda: self.mark("started-20-answer").exists()))
        self.stop_file.write_text("stop\n")
        thread.join(60)
        self.assertEqual(done.get("code"), 1, done.get("out"))
        lines = done["out"].splitlines()
        at = lines.index(f"queue: {self.state}")
        self.assertEqual(lines[at - 2:at], ["#20: at answer", "#21: not started"])
        shown = lines[at + 1:]
        self.assertEqual([ISSUE_LINE.match(line).group(1, 2, 3) for line in shown[:2]], [("20", "-", "-"),
                                                                                        ("21", "-", "-")])
        self.assertEqual(LIST_LINE.match(shown[2]).group(3, 4, 5, 6), ("0", "0", "1", "1"))
        self.assertEqual(shown[3:], [f"measure: {self.data()['measure']}"])
        # The same lines at a refused start.
        self.reset()
        self.set_plan({"30:run": {"lines": [], "code": 1}})
        code, out = self.queue(30, 31, more=ONE_LINE)
        self.assertEqual(code, 1, out)
        self.assertIn("queue: the start of #30 was refused", out)
        lines = out.splitlines()
        at = lines.index(f"queue: {self.state}")
        self.assertEqual(lines[at - 2:at], ["#30: not started", "#31: not started"])
        shown = lines[at + 1:]
        self.assertEqual([ISSUE_LINE.match(line).group(1, 2, 3) for line in shown[:2]], [("30", "-", "-"),
                                                                                        ("31", "-", "-")])
        self.assertEqual(LIST_LINE.match(shown[2]).group(3, 4, 5, 6), ("0", "0", "2", "0"))
        self.assertEqual(shown[3:], [f"measure: {self.data()['measure']}"])


class Isolation(tl.Temp):
    def test_the_agent_reaches_no_file_of_the_measure(self):
        """work-item-303, check 9."""
        folder = self.folder.resolve()
        measures = folder / cl.MEASURES_DIR
        copy = folder / cl.COPIES_DIR / "20261217T000000000000Z-1"
        (copy / ".git").mkdir(parents=True)
        (measures / "20261217T000000000000Z-2").mkdir(parents=True)
        (measures / "20261217T000000000000Z-2.json").write_text("{}\n")
        entries = measures / "20261217T000000000000Z-2" / "20261217T000000000001Z-issue-7-run.jsonl"
        entries.write_text("")
        review = self.dir / "review"
        review.mkdir()
        self.addCleanup(os.environ.pop, cl.MEASURE_VARIABLE, None)
        os.environ[cl.MEASURE_VARIABLE] = str(entries)

        def inside(path: str) -> bool:
            found = Path(path)
            return found == measures or measures in found.parents or found in measures.parents

        start = cl.Start(self.contract, copy, 7)
        start.isolation = ccont.Isolation(ccont.KIND_SANDBOX, ccont.RUNTIME, ("api.anthropic.com",), (), "App")
        start.image, start.hosts, start.tokens = "", ["api.anthropic.com"], []
        cases = ((["-p", "brief"], None), ([cl.CHECK_ARG, "true"], None), (["-p", "brief"], review))
        with mock.patch.object(ccont, "claude_folders", return_value=[]), mock.patch.object(ccont, "check_user"):
            for args, folder_of_review in cases:
                with self.subTest(kind="sandbox-runtime", step=args[0], review=folder_of_review is not None):
                    with cl.isolated(start, args, [], folder_of_review) as launch:
                        files = launch.settings["filesystem"]
                        env = dict(launch.env or {})
                    self.assertIn(str(folder), files["denyRead"])
                    opened = files["allowRead"] + files["allowWrite"]
                    self.assertFalse([p for p in opened if inside(p)], opened)
                    self.assertNotIn(cl.MEASURE_VARIABLE, env)
                    self.assertFalse([value for value in env.values() if str(measures) in value])
        start.isolation = ccont.Isolation(ccont.KIND_CONTAINER, "docker", ("api.anthropic.com",), (), "App")
        start.image = "charter-run-app"
        for args, folder_of_review in cases:
            with self.subTest(kind="container", step=args[0], review=folder_of_review is not None):
                with cl.isolated(start, args, [], folder_of_review) as launch:
                    command = launch.command
                mounts = [command[i + 1] for i, a in enumerate(command) if a == "--mount"]
                self.assertTrue(mounts)
                sources = [dict(p.split("=", 1) for p in m.split(",") if "=" in p)["source"] for m in mounts]
                self.assertFalse([s for s in sources if inside(s)], sources)
                self.assertFalse([s for s in sources if s == str(folder)], sources)
                self.assertFalse([a for a in command if cl.MEASURE_VARIABLE in a or str(measures) in a], command)
        self.assertEqual(measures.parent, folder)


class Off(Temp):
    def test_with_the_flag_off_nothing_is_measured(self):
        """work-item-303, check 10."""
        for name, lines in (("absent", ""), ("false", "\n[lines]\non = false\n")):
            with self.subTest(flag=name):
                self.reset()
                self.write_contract(lines)
                code, out = self.queue(10, 11)
                self.assertEqual(code, 0, out)
                self.assertFalse((self.folder / cl.MEASURES_DIR).exists())
                data = self.data()
                self.assertEqual(sorted(data), ["issues", "label", "numbers", "pid"])
                self.assertNotIn("measure: ", out)
                self.assertEqual(out.splitlines()[-3:], ["#10: merged", "#11: merged", f"queue: {self.state}"])
                calls = self.records(self.step_log)
                self.assertEqual(len(calls), 6)
                self.assertEqual([call["measure"] for call in calls], [None] * 6)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-303, check 11."""
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        version = tuple(int(part) for part in versions.pop().split("."))
        self.assertGreater(version, (0, 5, 14))
        self.assertGreaterEqual(version, VERSION)
        contract = (ROOT / "docs" / "contract.md").read_text()
        start = contract.index("\n### The list of a local run\n")
        end = contract.index("\n### ", start + 1)
        section = " ".join(contract[start:end].split())
        for part in ("`measures/", "`ready`", "`merged`", "field `measure`", "`measure: ", "(version 0.5.15)"):
            self.assertIn(part, section)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        group_b = decisions[decisions.index("## B. Model"):decisions.index("## C. Control")]
        rows = [line for line in group_b.splitlines() if "`measures/" in line]
        self.assertEqual(len(rows), 1)
        help_text = " ".join(subprocess.run([str(BIN / "charter-local"), "--help"], capture_output=True,
                                            text=True).stdout.split())
        self.assertIn("measures/", help_text)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("the measure of a list", product)
        self.assertIn("between ready and merged", product)


if __name__ == "__main__":
    unittest.main()
