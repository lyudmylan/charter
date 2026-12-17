"""Tests of the merge line of a local run: with the flags `lines.on` and `lines.merge_line` of the contract of a person,
`charter-local --queue` works with build lines that end an issue at `ready`, the decision of the verdict with no merge,
and take the next issue, and one merge line of the program of the list, in a copy of its own, that merges the ready
change requests one at a time, in the order in which they became ready. The list runs in the process of the test with a
fake step in the place of `charter-local --issue N`, as in `tests/test_lines_of_a_local_run.py` and
`tests/test_measure_of_a_list_of_a_local_run.py`: a script that knows the two parts of the verdict, `--part decision`
(an evidence record that hands the head commit of the fake `gh` to the merge line) and `--part merge` (the merge with
the fake `gh`, which records the start and the end of each merge, its copy, and whether a token of Claude is in its
environment). The real parts of the verdict run in the world of `tests/test_local_verdict.py`, with its fake `gh` and
fake `docker`. No container starts and no network is used. The tests wait for files that the fake steps write, not for
a time. Intent: work-item-304. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import datetime
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import tomllib
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402
import charter_local as cl  # noqa: E402
import test_copies_of_a_local_run as tc  # noqa: E402
import test_lines_of_a_local_run as tl  # noqa: E402
import test_local_verdict as tv  # noqa: E402

VERSION = (0, 5, 16)
FLAGS = "\n[lines]\non = true\nmerge_line = true\n"
TWO = ("--lines", "2")
TOKEN = "CLAUDE_CODE_OAUTH_TOKEN"
MERGE_START = re.compile(r"^#(\d+): merge line: the merge starts: (\S+)$", re.MULTILINE)
MERGE_END = re.compile(r"^#(\d+): merge line: the merge ends with the exit code (-?\d+): (\S+)$", re.MULTILINE)
HASH = re.compile(r"\b[0-9a-f]{40}\b")
BACK_PREFIX = "merge: back to build: "

# The fake step: the plan of the test, a JSON object of "<issue>:<step>" and a case, gives what it prints, its exit
# code, and whether it holds until the file `release-<issue>-<step>`. The step `verdict` with `--part decision` that
# ends with 0 writes an evidence record that hands the head commit of `heads.json` to the merge line; the step `merge`
# (`--verdict --part merge`) that ends with 0 calls `gh pr merge N --merge --match-head-commit <head>` and, after it,
# writes the merge entry of the measure; with `branch`, it leaves a local branch `run/<N>` in its copy that origin does
# not hold. Each call is recorded with its part, its `--root`, its copy, and the tokens of Claude of its environment.
FAKE_STEP = r'''#!/usr/bin/env python3
import datetime, json, os, subprocess, sys, time
args = sys.argv[1:]
if "--group" in args:
    exec(open(os.environ["FAKE_GROUP_STEP"]).read())
    sys.exit(0)
number = int(args[args.index("--issue") + 1])
part = args[args.index("--part") + 1] if "--part" in args else None
if "--answer" in args:
    step = "answer"
elif "--verdict" in args:
    step = "merge" if part == "merge" else "verdict"
else:
    step = "run"
root = args[args.index("--root") + 1]
folder = os.path.dirname(os.path.abspath(args[args.index("--contract") + 1]))
marks = os.environ["FAKE_MARKS"]
entries = os.environ.get("CHARTER_LOCAL_MEASURE")
tokens = sorted(name for name in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN") if os.environ.get(name))

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="microseconds")

def head():
    path = os.environ["FAKE_HEADS"]
    heads = json.loads(open(path).read()) if os.path.exists(path) else {}
    return heads.get(str(number), "h%d" % number)

with open(os.environ["FAKE_STEP_LOG"], "a") as log:
    log.write(json.dumps({"issue": number, "step": step, "part": part, "root": root,
                          "copy": os.environ.get("CHARTER_LOCAL_COPY"), "tokens": tokens, "start": now()}) + "\n")
default = {"run": ["outcome: published"], "answer": ["decision: closed"],
           "verdict": ["ready", "merge: merged at abc"] if part is None else ["ready", "verdict: ready: handed"],
           "merge": ["merge: merged at abc"]}[step]
case = json.loads(open(os.environ["FAKE_PLAN"]).read()).get(f"{number}:{step}", {})
code = case.get("code", 0)
open(os.path.join(marks, f"started-{number}-{step}"), "w").write(str(os.getpid()))
if case.get("hold"):
    while not os.path.exists(os.path.join(marks, f"release-{number}-{step}")):
        time.sleep(0.02)
if step == "verdict" and part == "decision" and code == 0:
    os.makedirs(os.path.join(folder, "evidence"), exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    with open(os.path.join(folder, "evidence", f"{stamp}-issue-{number}.json"), "w") as out:
        out.write(json.dumps({"merge_outcome": "handed to the merge line", "head_commit": head()}))
lines = case.get("lines", default)
if step == "merge" and case.get("branch"):
    git = ["git", "-C", root, "-c", "user.name=bob", "-c", "user.email=bob@example.invalid"]
    tree = subprocess.run(git + ["rev-parse", "HEAD^{tree}"], capture_output=True, text=True).stdout.strip()
    commit = subprocess.run(git + ["commit-tree", tree, "-p", "HEAD", "-m", "work"], capture_output=True,
                            text=True).stdout.strip()
    subprocess.run(git + ["branch", f"run/{number}", commit], check=True)
if step == "merge" and code == 0:
    merged = subprocess.run(["gh", "pr", "merge", str(number), "--merge", "--match-head-commit", head()])
    if merged.returncode != 0:
        code = 1
        lines = [f"merge: a person merges: the code host refused the merge at {head()}: refused"]
    elif entries:
        with open(entries, "a") as out:
            out.write(json.dumps({"kind": "merge", "end": now(), "commit": head()}) + "\n")
for line in lines:
    print(line, flush=True)
open(os.path.join(marks, f"ended-{number}-{step}"), "w").write("")
sys.exit(code)
'''

# The fake step of a group of the merge line (work-item-306), `--verdict --part merge --group N N ...`, which the fake
# step runs: it records its call with the step `group`, writes the mark `started-group-<N>-<M>`, holds while the plan
# gives "group:<N>-<M>" a case with `hold` and no file `release-group-<N>-<M>` is there, and writes one check entry of
# the measure (the one run of the check commands of the test). Then for each issue in the order of the group, its end
# of the case (`ends`), else `alone` when the plan gives the step `merge` of the issue a case of its own or an earlier
# issue of the group went alone (as the step of the group gives the rest of the group to the merge part), else
# `merged`: `merged` calls `gh pr merge N --merge --match-head-commit <head>` and prints `#N: merge: merged at ...`, or
# the line of a refusal; `back` prints `#N: merge: back to build: ...`; `alone` prints `#N: alone: ...`. After the merge
# of an issue that the case names in `hold_after`, the mark `group-merged-<N>`, and a hold until `release-group-<N>`.
FAKE_GROUP_STEP = r'''
group = [int(n) for n in args[args.index("--group") + 1:args.index("--verdict")]]
name = "-".join(str(n) for n in group)
root = args[args.index("--root") + 1]
marks = os.environ["FAKE_MARKS"]
entries = os.environ.get("CHARTER_LOCAL_MEASURE")
tokens = sorted(key for key in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN") if os.environ.get(key))

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="microseconds")

path = os.environ["FAKE_HEADS"]
heads = json.loads(open(path).read()) if os.path.exists(path) else {}
with open(os.environ["FAKE_STEP_LOG"], "a") as log:
    log.write(json.dumps({"issue": group[0], "group": group, "step": "group", "part": "merge", "root": root,
                          "copy": os.environ.get("CHARTER_LOCAL_COPY"), "tokens": tokens, "start": now()}) + "\n")
plan = json.loads(open(os.environ["FAKE_PLAN"]).read())
case = plan.get("group:" + name, {})
open(os.path.join(marks, "started-group-" + name), "w").write(str(os.getpid()))
if case.get("hold"):
    while not os.path.exists(os.path.join(marks, "release-group-" + name)):
        time.sleep(0.02)
began = now()
if entries:
    with open(entries, "a") as out:
        out.write(json.dumps({"kind": "check", "command": "python3 -m unittest", "start": began, "end": now(),
                              "code": 0}) + "\n")
for line in case.get("lines", []):
    print(line, flush=True)
alone = False
for number in group:
    head = heads.get(str(number), "h%d" % number)
    own = plan.get("%d:merge" % number)
    end = case.get("ends", {}).get(str(number), "alone" if own or alone else "merged")
    alone = alone or end == "alone"
    if end == "merged":
        merged = subprocess.run(["gh", "pr", "merge", str(number), "--merge", "--match-head-commit", head])
        if merged.returncode != 0:
            print("#%d: merge: a person merges: the code host refused the merge at %s: refused" % (number, head),
                  flush=True)
            continue
        if entries:
            with open(entries, "a") as out:
                out.write(json.dumps({"kind": "merge", "end": now(), "commit": head, "issue": number}) + "\n")
        print("#%d: merge: merged at %s; change request: u; evidence record: e" % (number, head), flush=True)
        if number in case.get("hold_after", []):
            open(os.path.join(marks, "group-merged-%d" % number), "w").write("")
            while not os.path.exists(os.path.join(marks, "release-group-%d" % number)):
                time.sleep(0.02)
    elif end == "back":
        print("#%d: merge: back to build: the head commit %s conflicts with the test of the group: app.py; "
              "change request: u; evidence record: e" % (number, head), flush=True)
    else:
        print("#%d: alone: the test of the group failed the check python3 -m unittest" % number, flush=True)
open(os.path.join(marks, "ended-group-" + name), "w").write("")
'''

# The fake gh: `pr view` gives the change request open with the head commit of `heads.json`; `pr merge` records its
# start and its end with their times, its copy, and the tokens of Claude of its environment, into the file of
# FAKE_MERGES, writes the mark `merging-<N>`, holds while the plan names the issue in `gh_hold` and no file
# `release-merge-<N>` is there, and refuses an issue that the plan names in `gh_refuse`.
FAKE_GH = r'''#!/usr/bin/env python3
import datetime, json, os, sys, time
args = sys.argv[1:]
tokens = sorted(name for name in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN") if os.environ.get(name))
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps({"args": args, "copy": os.environ.get("CHARTER_LOCAL_COPY"), "tokens": tokens}) + "\n")
path = os.environ["FAKE_HEADS"]
heads = json.loads(open(path).read()) if os.path.exists(path) else {}

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="microseconds")

def event(name, number):
    with open(os.environ["FAKE_MERGES"], "a") as log:
        log.write(json.dumps({"event": name, "number": number, "time": now(), "args": args,
                              "copy": os.environ.get("CHARTER_LOCAL_COPY"), "tokens": tokens}) + "\n")

if args[:2] == ["pr", "view"]:
    number = args[2].split("/")[-1]
    print(json.dumps({"state": "OPEN", "headRefOid": heads.get(number, "h" + number)}))
elif args[:2] == ["pr", "merge"]:
    number = int(args[2])
    marks = os.environ["FAKE_MARKS"]
    plan = json.loads(open(os.environ["FAKE_PLAN"]).read())
    event("start", number)
    open(os.path.join(marks, f"merging-{number}"), "w").write("")
    if number in plan.get("gh_hold", []):
        while not os.path.exists(os.path.join(marks, f"release-merge-{number}")):
            time.sleep(0.02)
    time.sleep(0.1)
    event("end", number)
    sys.exit(1 if number in plan.get("gh_refuse", []) else 0)
'''


def moment(text: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(text)


class Temp(tl.Temp):
    """The world of the lines, with both flags on, the fake step of the two parts, and the fake `gh` of the merges."""

    lines = FLAGS

    def setUp(self):
        super().setUp()
        for name, text in (("step", FAKE_STEP), ("gh", FAKE_GH), ("group-step", FAKE_GROUP_STEP)):
            (self.fake / name).write_text(text)
        self.heads = self.dir / "heads.json"
        self.merges_log = self.dir / "merges.log"

    def env(self, **extra: str) -> dict:
        return super().env(FAKE_HEADS=str(self.dir / "heads.json"), FAKE_MERGES=str(self.dir / "merges.log"),
                           FAKE_GROUP_STEP=str(self.dir / "fake" / "group-step"), **extra)

    def release_all(self) -> None:
        for number in range(1, 100):
            for name in (f"release-merge-{number}", f"release-group-{number}",
                         *(f"release-{number}-{step}" for step in ("run", "answer", "verdict", "merge"))):
                self.mark(name).write_text("")

    def reset(self) -> None:
        super().reset()
        for path in (self.merges_log, self.heads):
            path.unlink(missing_ok=True)
        for name in (cl.EVIDENCE_DIR, cl.MEASURES_DIR, cl.KEPT_DIR):
            shutil.rmtree(self.folder / name, ignore_errors=True)

    def merges(self) -> list[dict]:
        return self.records(self.merges_log)

    def steps(self) -> list[dict]:
        return self.records(self.step_log)

    def measure(self) -> dict:
        return json.loads(Path(self.data()["measure"]).read_text())

    def assert_one_at_a_time(self, events: list[dict]) -> list[int]:
        """The merges of the fake `gh` never overlap: each start is followed by the end of the same issue. Returns the
        issues in the order of their merges."""
        self.assertEqual(len(events) % 2, 0, events)
        order = []
        for first, second in zip(events[0::2], events[1::2]):
            self.assertEqual((first["event"], second["event"]), ("start", "end"), events)
            self.assertEqual(first["number"], second["number"], events)
            self.assertLessEqual(moment(first["time"]), moment(second["time"]))
            order.append(first["number"])
        return order

    def ready_order(self) -> list[int]:
        issues = [each for each in self.measure()["issues"] if each["ready"]]
        return [each["number"] for each in sorted(issues, key=lambda each: moment(each["ready"]))]


def list_world() -> Temp:
    """A world of the list for a test of another world: its setUp now, its cleanups by the caller."""
    world = Temp()
    world.setUp()
    return world


class Field(unittest.TestCase):
    def test_the_flag_of_the_merge_line_is_a_flag_and_false_without_a_value(self):
        """work-item-304, check 1."""
        schema = tomllib.loads((ROOT / "charter" / "schema" / "contract.toml").read_text())
        self.assertEqual(schema["fields"]["lines.merge_line"]["kind"], "flag")
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        world = tc.World(base / "w")
        written = world.contract.read_text()

        def effective(text: str):
            world.contract.write_text(written + text)
            return cc.effective_contract(world.contract, cc.DEFAULT_SCHEMA, None, cc.DEFAULT_CACHE_DIR)

        def check() -> subprocess.CompletedProcess:
            return world.command("charter-check", "all", str(world.contract), "--root", str(world.clone))

        on = effective(FLAGS)
        self.assertEqual(on.failures, [])
        self.assertIs(on.values["lines.merge_line"], True)
        self.assertIs(cl.merge_line_on(world.contract), True)
        done = check()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        for value in ('"yes"', "1", "0"):
            with self.subTest(value=value):
                bad = effective(f"\n[lines]\non = true\nmerge_line = {value}\n")
                self.assertTrue(bad.failures)
                self.assertIn("lines.merge_line", "; ".join(bad.failures))
                with self.assertRaises(cl.Refused) as refused:
                    cl.merge_line_on(world.contract)
                self.assertIn("lines.merge_line", str(refused.exception))
                done = check()
                self.assertNotEqual(done.returncode, 0)
                self.assertIn("lines.merge_line", done.stdout + done.stderr)
        for text in ("", "\n[lines]\non = true\n"):
            with self.subTest(contract=text):
                none = effective(text)
                self.assertEqual(none.failures, [])
                self.assertNotIn("lines.merge_line", none.values)
                self.assertIs(cl.merge_line_on(world.contract), False)
                done = check()
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Handover(Temp):
    def test_build_lines_hand_over_at_ready_and_the_merge_line_merges_one_at_a_time(self):
        """work-item-304, check 2."""
        # #11 waits in its answer until the merge of #10 started, so #10 is the first issue that became ready.
        self.set_plan({"gh_hold": [10], "11:answer": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("merging-10").exists()):
                return
            self.mark("release-11-answer").write_text("")
            if not self.wait_for(lambda: self.mark("started-12-run").exists()):
                return
            seen["merges"] = self.merges()
            seen["states"] = self.states()
            seen["merge copy"] = self.data()["merge_copy"]["path"]
            seen["copy there"] = Path(seen["merge copy"]).is_dir()
            self.mark("release-merge-10").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, 12, more=TWO)
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("merges", seen, out)
        # The build line took #12 while the merge of #10 had not ended.
        self.assertEqual([(each["event"], each["number"]) for each in seen["merges"]], [("start", 10)])
        self.assertEqual(seen["states"][10], "at merge")
        self.assertTrue(seen["copy there"])
        self.assertEqual(self.states(), {10: "merged", 11: "merged", 12: "merged"})
        merge_copy = seen["merge copy"]
        build_copies = {each["path"] for each in self.data()["copies"]}
        self.assertNotIn(merge_copy, build_copies)
        # Only the merge line merges: each step `merge` and each merge of the fake `gh` came from its copy.
        for each in self.steps():
            with self.subTest(step=each):
                # work-item-306: #11 and #12 are ready at the same moment, so the merge line tests them as one group.
                if each["step"] in ("merge", "group"):
                    self.assertEqual((each["root"], each["copy"], each["part"]), (merge_copy, merge_copy, "merge"))
                else:
                    self.assertIn(each["root"], build_copies)
                    self.assertEqual(each["part"], "decision" if each["step"] == "verdict" else None)
        merges = [each for each in self.records(self.gh_log) if each["args"][:2] == ["pr", "merge"]]
        self.assertEqual(len(merges), 3)
        self.assertEqual({each["copy"] for each in merges}, {merge_copy})
        events = self.merges()
        order = self.assert_one_at_a_time(events)
        self.assertEqual(order, self.ready_order())
        self.assertEqual(sorted(order), [10, 11, 12])
        for each in events:
            self.assertEqual(each["args"], ["pr", "merge", str(each["number"]), "--merge", "--match-head-commit",
                                            f"h{each['number']}"])
        self.assertEqual(tl.summary_lines(out)[-4:], ["#10: merged", "#11: merged", "#12: merged",
                                                      f"queue: {self.state}"])

    def test_a_decision_that_does_not_pass_waits_as_today(self):
        """work-item-304, check 3."""
        person = "merge: a person merges: the approver of the tier is leader"
        self.set_plan({"11:verdict": {"lines": ["ready", person], "code": 3},
                       "12:verdict": {"lines": ["not ready", "reason: a check fails"], "code": 1}})
        code, out = self.queue(10, 11, 12, 13, more=TWO)
        self.assertEqual(code, 3, out)
        self.assertEqual(self.states(), {10: "merged", 11: "waits for a person", 12: "waits for a person",
                                         13: "merged"})
        reasons = {each["number"]: each["reason"] for each in self.data()["issues"]}
        self.assertEqual(reasons[11], f"verdict: {person}")
        self.assertEqual(reasons[12], "verdict: reason: a check fails")
        self.assertIn(f"#11: waits for a person: verdict: {person}", out)
        self.assertNotIn((11, "merge"), self.calls())
        self.assertNotIn((12, "merge"), self.calls())
        self.assertEqual(sorted(each["number"] for each in self.merges() if each["event"] == "start"), [10, 13])
        issues = {each["number"]: each for each in self.measure()["issues"]}
        self.assertIsNone(issues[11]["ready"])
        self.assertIsNone(issues[11]["merged"])
        self.assertIn((13, "run"), self.calls(), "the build line took the next issue")


class Merge(tv.Temp):
    """The real parts of the verdict, with both flags on, in the world of the verdict of a local run."""

    def setUp(self):
        super().setUp()
        self.contract.write_text(self.contract.read_text() + FLAGS)

    def newest(self) -> dict:
        return json.loads(self.evidence()[-1].read_text())

    def decided(self, **extra: str) -> None:
        self.agent_tier()
        self.write_report(self.head, "none")
        result = self.verdict("--part", "decision", **extra)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("ready", result.stdout.splitlines())
        self.assertIn(f"verdict: ready: the merge line merges {tv.URL} at {self.head}; evidence record: ",
                      result.stdout)
        self.assertEqual(self.merges(), [])
        record = self.newest()
        self.assertEqual((record["merge_outcome"], record["head_commit"], record["merge_by_verdict"]),
                         ("handed to the merge line", self.head, True))

    def person_line(self, out: str, prefix: str = tv.PERSON_PREFIX) -> str:
        """The cause of the end line with this prefix, the one such line, with each commit as H."""
        lines = [line for line in out.splitlines() if line.startswith(prefix)]
        self.assertEqual(len(lines), 1, out)
        return HASH.sub("H", lines[0][len(prefix):].split("; change request: ")[0])

    def test_the_merge_line_takes_the_newest_main_branch_in_before_the_merge(self):
        """work-item-304, check 4."""
        self.decided()
        tip = self.move_main()
        result = self.verdict("--part", "merge")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        new = self.origin_head()
        self.assertNotEqual(new, self.head)
        parents = self.git("rev-list", "--parents", "-n", "1", new, cwd=self.origin).split()
        self.assertEqual(parents[1:], [self.head, tip])
        # A push with no force: the head commit of before is in the new tip.
        self.git("merge-base", "--is-ancestor", self.head, new, cwd=self.origin)
        checks = [a for a in self.calls(self.docker_log) if "--check" in a]
        self.assertEqual(len(checks), 2, "one check on the head commit, one on the merge commit")
        asks = [a for a in self.calls(self.gh_log) if a[:2] == ["pr", "view"] and "mergeable" in " ".join(a)]
        self.assertTrue(asks)
        calls = self.calls(self.gh_log)
        self.assertLess(max(i for i, a in enumerate(calls) if a in asks), calls.index(self.merges()[0]))
        self.assertEqual(self.merges(), [["pr", "merge", "12", "--merge", "--match-head-commit", new]])
        record = self.newest()
        self.assertEqual((record["merge_outcome"], record["update_commit"], record["update_checks"],
                          record["head_commit"]), ("merged", new, {tv.QUALITY: "pass"}, self.head))
        self.assertIn(f"merge: merged at {new}; change request: {tv.URL}", result.stdout)
        self.assertEqual(len(self.evidence()), 2)
        self.assert_back()

    def test_a_merge_that_cannot_be_done_waits_for_a_person(self):
        """work-item-304, check 5."""
        causes = {"conflict": "conflicts with the head commit", "check": "a check failed on the merge commit",
                  "refusal": "the code host refused the merge"}
        for case, cause in causes.items():
            with self.subTest(case=case):
                lines = {}
                for kind in ("parts", "today"):
                    self.setUp()
                    if kind == "today":
                        self.agent_tier()
                        self.write_report(self.head, "none")
                    else:
                        self.decided()
                    if case == "conflict":
                        self.move_main("app.py", "print('other')\n")
                    elif case == "check":
                        self.move_main()
                    extra = {"check": {"FAKE_FAIL_MERGE": "1"}, "refusal": {"FAKE_MERGE_CODE": "1"}}.get(case, {})
                    args = ("--part", "merge") if kind == "parts" else ()
                    result = self.verdict(*args, **extra)
                    # work-item-305: the merge part ends a conflict and a failed check with the exit code 4 and the
                    # line `merge: back to build: <the cause of today>`; a refusal keeps its end.
                    back = kind == "parts" and case != "refusal"
                    self.assertEqual(result.returncode, 4 if back else 1, result.stdout + result.stderr)
                    lines[kind] = self.person_line(result.stdout, BACK_PREFIX if back else tv.PERSON_PREFIX)
                    self.assertIn(cause, lines[kind])
                    self.assertEqual(self.origin_head(), self.head, "nothing merged, nothing pushed")
                    if case != "refusal":
                        self.assertEqual(self.merges(), [])
                    self.assertEqual(self.newest()["merge_outcome"],
                                     "merge refused" if case == "refusal" else "update failed")
                    self.assert_back()
                self.assertEqual(lines["parts"], lines["today"], "the same end as the verdict of today")
        # In a list: the merge that cannot be done waits for a person, and the merge line merges the next ready issue.
        for case in ("conflict", "refusal"):
            with self.subTest(list=case):
                world = list_world()
                try:
                    person = "merge: a person merges: the main branch main conflicts with the head commit h10: x"
                    world.set_plan({"10:merge": {"code": 1, "lines": [person]}} if case == "conflict"
                                   else {"gh_refuse": [10]})
                    code, out = world.queue(10, 11, more=("--lines", "1"))
                    self.assertEqual(code, 3, out)
                    self.assertEqual(world.states(), {10: "waits for a person", 11: "merged"})
                    reason = {each["number"]: each["reason"] for each in world.data()["issues"]}[10]
                    expected = (f"verdict: {person}" if case == "conflict"
                                else "verdict: merge: a person merges: the code host refused the merge at h10: refused")
                    self.assertEqual(reason, expected)
                    merges = [(c["issue"], c["step"]) for c in world.steps() if c["step"] == "merge"]
                    self.assertEqual(merges, [(10, "merge"), (11, "merge")])
                finally:
                    world.doCleanups()

    def test_the_merge_line_starts_no_agent_and_gets_no_token(self):
        """work-item-304, check 6."""
        self.decided()
        before = len(self.calls(self.docker_log))
        self.move_main()
        result = self.verdict("--part", "merge")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        containers = self.calls(self.docker_log)[before:]
        self.assertTrue(containers)
        self.assertFalse([a for a in containers if "--check" not in a], "the merge part starts only check commands")
        self.assertFalse([a for a in containers if any(name in " ".join(a) for name in tv.TOKENS)])
        # In a list with a token of Claude in the environment of the program: no process of the merge line gets it.
        world = list_world()
        try:
            with mock.patch.dict(os.environ, {TOKEN: tv.CLAUDE_VALUE}):
                code, out = world.queue(10, 11, more=TWO)
            self.assertEqual(code, 0, out)
            steps = world.steps()
            # work-item-306: #10 and #11 can be ready at the same moment: the step of their group is a step of the
            # merge line too.
            merging = [c for c in steps if c["step"] in ("merge", "group")]
            self.assertEqual({tuple(c["tokens"]) for c in merging}, {()})
            self.assertEqual(sorted(n for c in merging for n in c.get("group", [c["issue"]])), [10, 11])
            self.assertEqual({tuple(c["tokens"]) for c in steps if c not in merging}, {(TOKEN,)},
                             "only the merge line takes the token out")
            merges = [each for each in world.merges() if each["event"] == "start"]
            self.assertEqual(len(merges), 2)
            self.assertEqual({tuple(each["tokens"]) for each in merges}, {()})
        finally:
            world.doCleanups()


class Needs(Temp):
    def test_a_need_is_closed_only_when_its_issue_is_merged(self):
        """work-item-304, check 7."""
        self.set_plan({"gh_hold": [9, 10], "10:answer": {"hold": True}})
        seen: dict = {}

        def watch():
            # #9 holds the merge line, so #10 stays `ready`; then #10 is `at merge`; #11 needs #10.
            if not self.wait_for(lambda: self.mark("merging-9").exists()):
                return
            self.mark("release-10-answer").write_text("")
            if not self.wait_for(lambda: self.states().get(10) == "ready"):
                return
            seen["ready"] = (self.states(), self.mark("started-11-run").exists())
            self.mark("release-merge-9").write_text("")
            if not self.wait_for(lambda: self.mark("merging-10").exists()):
                return
            seen["at merge"] = (self.states(), self.mark("started-11-run").exists())
            self.mark("release-merge-10").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue("9", "10", "11:10", more=TWO)
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("at merge", seen, out)
        self.assertEqual((seen["ready"][0][10], seen["ready"][0][11], seen["ready"][1]), ("ready", "not started", False))
        self.assertEqual((seen["at merge"][0][10], seen["at merge"][0][11], seen["at merge"][1]),
                         ("at merge", "not started", False))
        self.assertEqual(self.states(), {9: "merged", 10: "merged", 11: "merged"})
        end_of_10 = [each for each in self.merges() if each["event"] == "end" and each["number"] == 10][0]
        run_of_11 = [each for each in self.steps() if (each["issue"], each["step"]) == (11, "run")][0]
        self.assertLess(moment(end_of_10["time"]), moment(run_of_11["start"]))


class Output(Temp):
    def test_each_merge_has_its_file_and_two_lines(self):
        """work-item-304, check 8."""
        # work-item-306: #11 becomes ready only after the merge of #10 started, so no group forms: each merge alone.
        self.set_plan({"11:answer": {"hold": True}})

        def watch():
            if self.wait_for(lambda: self.mark("merging-10").exists()):
                self.mark("release-11-answer").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, more=TWO)
        watcher.join()
        self.assertEqual(code, 0, out)
        outputs = self.folder.resolve() / cl.OUTPUTS_DIR
        files = sorted(outputs.glob("*-merge.log"))
        self.assertEqual(len(files), 2)
        self.assertEqual(sorted(re.search(r"-issue-(\d+)-merge\.log$", path.name).group(1) for path in files),
                         ["10", "11"])
        starts, ends = MERGE_START.findall(out), MERGE_END.findall(out)
        self.assertEqual(sorted(starts), sorted((n, str(path)) for n, path in
                                                ((p.name.split("-issue-")[1].split("-")[0], p) for p in files)))
        self.assertEqual(sorted((n, path) for n, code_, path in ends), sorted(starts))
        self.assertEqual({code_ for _, code_, _ in ends}, {"0"})
        for path in files:
            self.assertIn("merge: merged at abc", path.read_text())
        self.assertNotIn("\nmerge: merged at abc\n", f"\n{out}\n", "the output of a merge is in its file only")


class Stop(Temp):
    def stopped(self, case: str) -> tuple[int, str]:
        """A list of #10 and #11 on two lines, stopped while the merge line merges #10 and #11 waits in `ready`."""
        self.set_plan({"gh_hold": [10], "11:answer": {"hold": True}})
        seen: dict = {}

        def stop():
            if not self.wait_for(lambda: self.mark("merging-10").exists()):
                return
            self.mark("release-11-answer").write_text("")
            if not self.wait_for(lambda: self.states().get(11) == "ready"):
                return
            seen["copies"] = [each["path"] for each in self.data()["copies"]] + [self.data()["merge_copy"]["path"]]
            seen["pid"] = int(self.mark("started-10-merge").read_text())
            if case == "file":
                self.stop_file.write_text("")
            else:
                os.kill(os.getpid(), signal.SIGINT if case == "sigint" else signal.SIGTERM)

        def stopper_run():
            # The held merge is released only when a wait failed, so the stop, not a release, ends it.
            stop()
            if "pid" not in seen:
                self.release_all()

        stopper = threading.Thread(target=stopper_run)
        stopper.start()
        code, out = self.queue(10, 11, more=TWO)
        stopper.join()
        self.assertIn("copies", seen, out)
        self.assertTrue(tl.dead(seen["pid"]), "the step of the merge line ended")
        for path in seen["copies"]:
            self.assertFalse(Path(path).exists(), path)
        return code, out

    def test_the_stop_ends_the_merge_line_with_the_build_lines(self):
        """work-item-304, check 9."""
        for case in ("file", "sigterm", "sigint"):
            with self.subTest(case=case):
                self.reset()
                code, out = self.stopped(case)
                self.assertEqual(code, 1, out)
                self.assertFalse(self.mark("ended-10-merge").exists())
                self.assertFalse([each for each in self.merges() if each["event"] == "end"])
                self.assertEqual(self.states(), {10: "at merge", 11: "ready"})
                self.assertEqual(self.copies(), [])
                self.assertIn("queue: the step merge of #10 is ended", out)
                self.assertEqual(tl.summary_lines(out)[-3:], ["#10: at merge", "#11: ready", f"queue: {self.state}"])
                data = self.data()
                self.assertIsNone(data["pid"])
                self.assertFalse([each for each in data["issues"] if "line" in each])

    def test_a_continue_gives_ready_issues_to_the_merge_line_again(self):
        """work-item-304, check 10."""
        code, out = self.stopped("file")
        self.assertEqual(code, 1, out)
        self.assertEqual(self.states(), {10: "at merge", 11: "ready"})
        # A new push to the change request of #11: its head commit is not the commit of its evidence record.
        self.heads.write_text(json.dumps({"11": "h11-new"}))
        self.set_plan({})
        self.step_log.unlink()
        self.merges_log.unlink()
        code, out = self.queue(10, 11, more=TWO)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.states(), {10: "merged", 11: "merged"})
        self.assertEqual(sorted(self.calls()), [(10, "merge"), (11, "merge"), (11, "verdict")])
        verdict = [c for c in self.steps() if c["step"] == "verdict"][0]
        self.assertEqual(verdict["part"], "decision")
        merged = {each["number"]: each["args"][-1] for each in self.merges() if each["event"] == "start"}
        self.assertEqual(merged, {10: "h10", 11: "h11-new"})
        self.assert_one_at_a_time(self.merges())


class End(Temp):
    def test_the_list_ends_after_the_last_merge(self):
        """work-item-304, check 11."""
        self.set_plan({"gh_hold": [11], "11:answer": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.state.exists() and self.states().get(10) == "merged"):
                return
            self.mark("release-11-answer").write_text("")
            if not self.wait_for(lambda: self.mark("merging-11").exists()):
                return
            seen["data"] = self.data()
            self.mark("release-merge-11").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, more=TWO)
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("data", seen, out)
        self.assertIsNotNone(seen["data"]["pid"], "the program held the list while the last merge ran")
        self.assertEqual({each["number"]: each["state"] for each in seen["data"]["issues"]},
                         {10: "merged", 11: "at merge"})
        self.assertEqual(self.states(), {10: "merged", 11: "merged"})
        summary = tl.summary_lines(out)
        self.assertEqual(summary[-3:], ["#10: merged", "#11: merged", f"queue: {self.state}"])
        last_end = max(match.start() for match in MERGE_END.finditer(out))
        self.assertLess(last_end, out.rindex("#10: merged"))


class Copy(Temp):
    def test_the_copy_of_the_merge_line_goes_with_the_save_of_its_work(self):
        """work-item-304, check 12."""
        self.set_plan({"gh_hold": [10], "10:merge": {"branch": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("merging-10").exists()):
                return
            seen["merge copy"] = self.data()["merge_copy"]
            seen["copies"] = self.copies()
            self.mark("release-merge-10").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue(10, more=("--lines", "1"))
        watcher.join()
        self.assertEqual(code, 0, out)
        copy = Path(seen["merge copy"]["path"])
        self.assertEqual(seen["merge copy"]["line"], "merge")
        self.assertEqual(copy.parent, self.folder.resolve() / cl.COPIES_DIR)
        self.assertIn(copy, seen["copies"])
        self.assertEqual(len(seen["copies"]), 2, "one copy for the build line, one for the merge line")
        self.assertIn(f"copy: {copy}: made in ", out)
        self.assertIn(f"copy: {copy}: removed", out)
        self.assertFalse(copy.exists())
        self.assertEqual(self.copies(), [])
        bundle = self.folder.resolve() / cl.KEPT_DIR / f"{copy.name}{cl.KEPT_SUFFIX}"
        self.assertTrue(bundle.is_file())
        self.assertIn(f"kept: #10: run/10: {bundle}: git fetch ", out)
        self.assertEqual(self.data()["issues"][0].get("kept"), str(bundle))
        heads = subprocess.run(["git", "bundle", "list-heads", str(bundle)], capture_output=True, text=True)
        self.assertIn("refs/heads/run/10", heads.stdout)


class Measure(Temp):
    def test_ready_and_merged_are_recorded_at_their_true_moments(self):
        """work-item-304, check 13."""
        # work-item-306: #11 becomes ready only after the merge of #10 started, so each issue has its step `merge`.
        self.set_plan({"11:answer": {"hold": True}})

        def watch():
            if self.wait_for(lambda: self.mark("merging-10").exists()):
                self.mark("release-11-answer").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, more=TWO)
        watcher.join()
        self.assertEqual(code, 0, out)
        measure = self.measure()
        for issue in measure["issues"]:
            with self.subTest(issue=issue["number"]):
                steps = issue["steps"]
                self.assertEqual([each["step"] for each in steps], ["run", "answer", "verdict", "merge"])
                self.assertEqual({each["line"] for each in steps[:3]} <= {1, 2}, True)
                self.assertEqual(steps[3]["line"], "merge")
                self.assertEqual(issue["ready"], steps[2]["end"], "ready: the end of the decision")
                self.assertIsNotNone(steps[3]["merged"])
                self.assertEqual(issue["merged"], steps[3]["merged"], "merged: the merge of the merge line")
                self.assertLess(moment(issue["ready"]), moment(issue["merged"]))
                self.assertLessEqual(moment(steps[3]["start"]), moment(issue["merged"]))
                self.assertLessEqual(moment(issue["merged"]), moment(steps[3]["end"]))
                self.assertAlmostEqual(issue["ready_to_merged_seconds"],
                                       (moment(issue["merged"]) - moment(issue["ready"])).total_seconds(), delta=0.001)
                self.assertEqual(issue["state"], "merged")
        self.assertEqual(measure["counts"]["merged"], 2)
        self.assertEqual(measure["lines"], 2)


class Alone(tv.Temp):
    def run_alone(self, flags: str) -> tuple[subprocess.CompletedProcess, list]:
        self.setUp()
        self.contract.write_text(self.contract.read_text() + flags)
        self.agent_tier()
        self.write_report(self.head, "none")
        result = self.verdict()
        calls = [[HASH.sub("H", arg) for arg in args] for args in self.calls(self.gh_log)]
        return result, calls

    def test_a_verdict_outside_a_list_works_as_today(self):
        """work-item-304, check 14."""
        today, calls_today = self.run_alone("\n[lines]\non = true\n")
        both, calls_both = self.run_alone(FLAGS)
        self.assertEqual(both.returncode, 0, both.stdout + both.stderr)
        self.assertEqual(today.returncode, 0, today.stdout + today.stderr)
        self.assertIn("ready", both.stdout.splitlines())
        self.assertIn(f"merge: merged at {self.head}; change request: {tv.URL}", both.stdout)
        self.assertNotIn("verdict: ready: the merge line", both.stdout)
        self.assertEqual(calls_both, calls_today)
        self.assertEqual(self.merges(), [["pr", "merge", "12", "--merge", "--match-head-commit", self.head]])
        record = self.newest()
        self.assertEqual(record["merge_outcome"], "merged")
        self.assertEqual(len(self.evidence()), 1, "one step: one evidence record")

    def newest(self) -> dict:
        return json.loads(self.evidence()[-1].read_text())


class Off(Temp):
    def normal(self, text: str) -> str:
        text = text.replace(str(self.dir), "<DIR>")
        text = re.sub(r"\d{8}T(\d{12}|\d{6})Z(-\d+)?", "<STAMP>", text)
        return re.sub(r"\d+\.\d+", "<N>", text)

    def run_list(self, lines: str, more: tuple) -> dict:
        self.reset()
        self.write_contract(lines)
        code, out = self.queue(10, 11, more=more)
        data = self.data()
        return {"code": code,
                "out": sorted(self.normal(line) for line in out.splitlines() if not line.startswith("measure: ")),
                "gh": sorted(json.dumps(each["args"]) for each in self.records(self.gh_log)),
                "steps": sorted((c["issue"], c["step"], c["part"]) for c in self.steps()),
                "queue": self.normal(json.dumps({key: value for key, value in data.items()
                                                 if key not in ("copy_seconds",)}, sort_keys=True)),
                "states": self.states(), "merges": self.merges()}

    def test_with_the_flag_off_each_line_merges_as_today(self):
        """work-item-304, check 15."""
        with mock.patch.object(cl, "merge_line_on", wraps=cl.merge_line_on) as read:
            for flag_off, more in ((("\n[lines]\non = true\n", "\n[lines]\non = true\nmerge_line = false\n"), TWO),
                                   (("", "\n[lines]\non = false\nmerge_line = true\n",
                                     "\n[lines]\nmerge_line = \"yes\"\n"), ())):
                runs = [self.run_list(lines, more) for lines in flag_off]
                for each in runs:
                    with self.subTest(lines=flag_off, run=runs.index(each)):
                        self.assertEqual(each["code"], 0, each["out"])
                        self.assertEqual(each["states"], {10: "merged", 11: "merged"})
                        self.assertEqual(each["merges"], [], "the verdict of today merges in its own step")
                        self.assertEqual(each["steps"], sorted((n, s, None) for n in (10, 11)
                                                               for s in ("run", "answer", "verdict")))
                        self.assertNotIn("merge_copy", each["queue"])
                        self.assertNotIn("ready_at", each["queue"])
                        self.assertNotIn("merge line", " ".join(each["out"]))
                        for key in ("out", "gh", "steps", "queue"):
                            self.assertEqual(each[key], runs[0][key], key)
            # With the flag of the lines off, no command reads the flag of the merge line.
            self.assertEqual(read.call_count, 2)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-304, check 16."""
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        version = tuple(int(part) for part in versions.pop().split("."))
        self.assertGreater(version, (0, 5, 15))
        self.assertGreaterEqual(version, VERSION)
        contract = (ROOT / "docs" / "contract.md").read_text()
        table = [line for line in contract.splitlines() if line.startswith("| `lines.merge_line` |")]
        self.assertEqual(len(table), 1)
        self.assertIn("0.5.16", table[0])
        start = contract.index("\n### The list of a local run\n")
        end = contract.index("\n### ", start + 1)
        section = " ".join(contract[start:end].split())
        for part in ("merge line", "`ready`", "`at merge`", "(version 0.5.16)", "`lines.merge_line`"):
            self.assertIn(part, section)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        group_b = decisions[decisions.index("## B. Model"):decisions.index("## C. Control")]
        rows = [line for line in group_b.splitlines() if "merge line" in line and "build lines" in line]
        self.assertEqual(len(rows), 1)
        help_text = " ".join(subprocess.run([str(BIN / "charter-local"), "--help"], capture_output=True,
                                            text=True).stdout.split())
        self.assertIn("merge_line", help_text)
        self.assertIn("merge line", help_text)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("merge line", product)


if __name__ == "__main__":
    unittest.main()
