"""Tests of the lines of a local run: with the flag `lines.on` of the contract of a person, `charter-local --queue`
works through one list of issues on a number of lines at the same time, `--lines N`, else `lines.count` of the
contract, else 3; each line in a copy of its own, a free line takes the next issue of the list, the output of each
step goes into a file of its own, and the stop ends the step of each line. The list runs in the process of the test
with a fake step in the place of `charter-local --issue N`, as in `tests/test_local_queue.py`: a script that records
each call with its `--root`, prints and exits as each case needs, and, when a case says so, holds until a release file
is there or waits with a grandchild in its process group. A clone with a bare origin, a fake `gh`, and a fake `docker`
stand in a temporary folder. No container starts and no network is used. The tests of lines at the same time wait for
files that the fake steps write, not for a time. Intent: work-item-293. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import built_record  # noqa: E402
import charter_check as cc  # noqa: E402
import charter_container as ccont  # noqa: E402
import charter_local as cl  # noqa: E402
import test_copies_of_a_local_run as tc  # noqa: E402

VERSION = (0, 5, 11)
CONTAINER_ID = "c0ffee1"
COPY_LINE = re.compile(r"^copy: (\S+): made in (\d+(?:\.\d+)?) seconds$", re.MULTILINE)
START_LINE = re.compile(r"^#(\d+): line (\d+): the step (\w+) starts: (\S+)$", re.MULTILINE)
END_LINE = re.compile(r"^#(\d+): line (\d+): the step (\w+) ends with the exit code (-?\d+): (\S+)$", re.MULTILINE)
DEFAULT_LINES = {"run": ["outcome: published"], "answer": ["decision: closed"], "verdict": ["ready", "merge: merged at abc"]}

# The fake step: the plan of the test, a JSON object of "<issue>:<step>" and a case, gives what it prints, its exit
# code, and whether it holds or waits. Each call is recorded with its `--root`, the copy and the label of its
# environment; the file `started-<issue>-<step>` says that it runs, and `ended-<issue>-<step>` that it ended by itself.
FAKE_STEP = r'''#!/usr/bin/env python3
import json, os, subprocess, sys, time
args = sys.argv[1:]
number = int(args[args.index("--issue") + 1])
step = "answer" if "--answer" in args else "verdict" if "--verdict" in args else "run"
marks = os.environ["FAKE_MARKS"]
with open(os.environ["FAKE_STEP_LOG"], "a") as log:
    log.write(json.dumps({"issue": number, "step": step, "root": args[args.index("--root") + 1],
                          "copy": os.environ.get("CHARTER_LOCAL_COPY"),
                          "label": os.environ.get("CHARTER_LOCAL_QUEUE")}) + "\n")
default = {"run": {"lines": ["outcome: published"]}, "answer": {"lines": ["decision: closed"]},
           "verdict": {"lines": ["ready", "merge: merged at abc"]}}[step]
case = json.loads(open(os.environ["FAKE_PLAN"]).read()).get(f"{number}:{step}", default)
for line in case.get("lines", default.get("lines", [])):
    print(line, flush=True)
open(os.path.join(marks, f"started-{number}-{step}"), "w").write(str(os.getpid()))
if case.get("hold"):
    while not os.path.exists(os.path.join(marks, f"release-{number}")):
        time.sleep(0.02)
if case.get("wait"):
    child = subprocess.Popen(["sleep", "120"])
    with open(os.path.join(marks, f"wait-{number}.json"), "w") as out:
        out.write(json.dumps({"step": os.getpid(), "child": child.pid}))
    time.sleep(120)
open(os.path.join(marks, f"ended-{number}-{step}"), "w").write("")
sys.exit(case.get("code", 0))
'''

FAKE_DOCKER = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_DOCKER_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
if args[:1] == ["ps"]:
    print("c0ffee1")
'''

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
if args[:2] == ["pr", "view"]:
    print(json.dumps({"state": "OPEN"}))
'''


def dead(pid: int) -> bool:
    """Whether a process ended: gone, or a zombie that waits for its parent."""
    try:
        stat = Path(f"/proc/{pid}/stat").read_text()
        return stat.rsplit(")", 1)[1].split()[0] in ("Z", "X")
    except FileNotFoundError:
        return True
    except OSError:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        return False


class Temp(unittest.TestCase):
    """The folder of a person with a contract, a clone with a bare origin, the fake step, and the fake tools."""

    lines = "\n[lines]\non = true\n"

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()  # the program prints resolved paths; on macOS TMPDIR is a link
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.folder, self.clone, self.fake = self.dir / "person", self.dir / "clone", self.dir / "fake"
        self.origin, self.marks = self.dir / "origin.git", self.dir / "marks"
        for path in (self.folder, self.clone, self.fake, self.marks):
            path.mkdir()
        (self.clone / "app.py").write_text("print('app')\n")
        for args in (["init", "-q", "-b", "main"], ["config", "user.name", "bob"],
                     ["config", "user.email", "bob@example.invalid"], ["add", "."], ["commit", "-q", "-m", "one"],
                     ["init", "-q", "--bare", str(self.origin)], ["remote", "add", "origin", str(self.origin)]):
            subprocess.run(["git", *args], cwd=self.clone, capture_output=True, check=True)
        self.contract = self.folder / "charter.toml"
        self.write_contract(self.lines)
        self.state = self.folder / cl.QUEUE_FILE
        self.stop_file = self.folder / cl.STOP_FILE
        self.plan = self.dir / "plan.json"
        self.step_log, self.docker_log, self.gh_log = self.dir / "step.log", self.dir / "docker.log", self.dir / "gh.log"
        self.set_plan({})
        for name, text in (("step", FAKE_STEP), ("docker", FAKE_DOCKER), ("gh", FAKE_GH)):
            (self.fake / name).write_text(text)
            (self.fake / name).chmod(0o755)
        environ = mock.patch.dict(os.environ, self.env())
        environ.start()
        self.addCleanup(environ.stop)
        os.environ.pop(cl.COPY_VARIABLE, None)
        for name, value in (("STEP_PROGRAM", [str(self.fake / "step")]), ("POLL_SECONDS", 0.1), ("END_SECONDS", 2.0)):
            patch = mock.patch.object(cl, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def write_contract(self, lines: str) -> None:
        self.contract.write_text("[person]\nname = \"bob\"\n[isolation]\nkind = \"container\"\n"
                                 "hosts = [\"api.anthropic.com\"]\n" + lines)
        built_record.write(self.contract)

    def env(self, **extra: str) -> dict:
        return {"PATH": f"{self.fake}:{os.environ['PATH']}", "FAKE_PLAN": str(self.plan), "FAKE_MARKS": str(self.marks),
                "FAKE_STEP_LOG": str(self.step_log), "FAKE_DOCKER_LOG": str(self.docker_log),
                "FAKE_GH_LOG": str(self.gh_log), **extra}

    def set_plan(self, plan: dict) -> None:
        self.plan.write_text(json.dumps(plan))

    def queue(self, *numbers: int, more: tuple = ()) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = cl.main(["--contract", str(self.contract), "--root", str(self.clone), "--queue",
                                *map(str, numbers), *more])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue() + err.getvalue()

    def records(self, log: Path) -> list:
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def calls(self) -> list[tuple[int, str]]:
        return [(c["issue"], c["step"]) for c in self.records(self.step_log)]

    def data(self) -> dict:
        return json.loads(self.state.read_text())

    def states(self) -> dict[int, str]:
        return {each["number"]: each["state"] for each in self.data()["issues"]}

    def copies(self) -> list[Path]:
        folder = self.folder / cl.COPIES_DIR
        return sorted(folder.iterdir()) if folder.is_dir() else []

    def mark(self, name: str) -> Path:
        return self.marks / name

    def wait_for(self, check, seconds: float = 60.0) -> bool:
        """Waits until `check()` is true; the steps write files, so the wait does not depend on the load."""
        deadline = time.monotonic() + seconds
        while not check():
            if time.monotonic() > deadline:
                return False
            time.sleep(0.02)
        return True

    def release_all(self) -> None:
        for number in range(1, 100):
            self.mark(f"release-{number}").write_text("")

    def in_thread(self, target) -> threading.Thread:
        """A helper thread of the test; it releases each held step when it ends, so a failed wait ends the list."""
        def run():
            try:
                target()
            finally:
                self.release_all()
        thread = threading.Thread(target=run)
        thread.start()
        return thread

    def reset(self) -> None:
        for path in (self.state, self.stop_file, self.step_log, self.docker_log, self.gh_log):
            path.unlink(missing_ok=True)
        shutil.rmtree(self.marks)
        self.marks.mkdir()
        shutil.rmtree(self.folder / cl.OUTPUTS_DIR, ignore_errors=True)


def summary_lines(out: str) -> list[str]:
    """The lines of the output without the lines `measure: ` of the measure of the list (work-item-303), which come
    after the summary."""
    return [line for line in out.splitlines() if not line.startswith("measure: ")]


def all_steps(*numbers: int) -> list[tuple[int, str]]:
    return [(n, step) for n in numbers for step in ("run", "answer", "verdict")]


class Field(unittest.TestCase):
    def test_the_number_of_lines_is_a_field_of_the_contract_of_a_person(self):
        """work-item-293, check 1."""
        schema = tomllib.loads((ROOT / "charter" / "schema" / "contract.toml").read_text())
        self.assertEqual(schema["fields"]["lines.count"]["kind"], "count")
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        world = tc.World(base / "w")
        written = world.contract.read_text()
        self.assertNotIn("[lines]", written, "charter-person writes the contract as before")

        def effective(text: str):
            world.contract.write_text(written + text)
            return cc.effective_contract(world.contract, cc.DEFAULT_SCHEMA, None, cc.DEFAULT_CACHE_DIR)

        def check() -> subprocess.CompletedProcess:
            return world.command("charter-check", "all", str(world.contract), "--root", str(world.clone))

        two = effective("\n[lines]\non = true\ncount = 2\n")
        self.assertEqual(two.failures, [])
        self.assertEqual(two.values["lines.count"], 2)
        self.assertEqual(cl.lines_count(world.contract), 2)
        self.assertEqual(cl.lines_number(world.contract), 2)
        self.assertEqual(cl.lines_number(world.contract, 4), 4, "--lines wins over the contract")
        done = check()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        for value in ("0", "-1", "1.5", '"two"', "true"):
            with self.subTest(value=value):
                bad = effective(f"\n[lines]\non = true\ncount = {value}\n")
                self.assertTrue(bad.failures)
                self.assertIn("lines.count", "; ".join(bad.failures))
                with self.assertRaises(cl.Refused) as refused:
                    cl.lines_count(world.contract)
                self.assertIn("lines.count", str(refused.exception))
                done = check()
                self.assertNotEqual(done.returncode, 0)
                self.assertIn("lines.count", done.stdout + done.stderr)
        for text in ("", "\n[lines]\non = true\n"):
            with self.subTest(contract=text):
                none = effective(text)
                self.assertEqual(none.failures, [])
                self.assertNotIn("lines.count", none.values)
                self.assertIsNone(cl.lines_count(world.contract))
                self.assertEqual(cl.lines_number(world.contract), 3)
                done = check()
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Option(Temp):
    def test_the_option_of_the_lines_is_refused_without_the_flag(self):
        """work-item-293, check 2."""
        for args, text in (([ "--root", str(self.clone), "--issue", "7", "--lines", "2"], "--lines needs --queue"),
                           (["--stop", "--lines", "2"], "--stop is refused with --lines"),
                           (["--root", str(self.clone), "--queue", "10", "--lines", "0"], "--lines"),
                           (["--root", str(self.clone), "--queue", "10", "--lines", "two"], "--lines"),
                           (["--root", str(self.clone), "--queue", "10", "--lines", "-2"], "--lines")):
            with self.subTest(args=args):
                err = io.StringIO()
                with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as ended:
                    cl.main(["--contract", str(self.contract), *args])
                self.assertEqual(ended.exception.code, 2)
                self.assertIn(text, err.getvalue())
        for lines in ("", "\n[lines]\non = false\n", "\n[lines]\non = false\ncount = 2\n"):
            with self.subTest(contract=lines):
                self.write_contract(lines)
                code, out = self.queue(10, 11, more=("--lines", "2"))
                self.assertEqual(code, 1, out)
                self.assertIn("lines.on", out)
                self.assertIn("--lines", out)
                self.assertFalse(self.state.exists())
                self.assertEqual(self.calls(), [])
                self.assertEqual(self.copies(), [])


class Off(Temp):
    def test_with_the_flag_off_no_command_reads_the_number(self):
        """work-item-293, check 3."""
        for lines in ("\n[lines]\non = false\ncount = 2\n", "\n[lines]\ncount = 2\n"):
            with self.subTest(contract=lines):
                self.reset()
                self.write_contract(lines)
                with mock.patch.object(cl, "lines_count", side_effect=AssertionError("lines.count was read")):
                    code, out = self.queue(10, 11)
                self.assertEqual(code, 0, out)
                self.assertEqual(self.calls(), all_steps(10, 11))
                self.assertEqual({c["root"] for c in self.records(self.step_log)}, {str(self.clone)})
                self.assertEqual({c["copy"] for c in self.records(self.step_log)}, {None})
                for line in ("queue: #10: the step run starts", "outcome: published", "merge: merged at abc",
                             "queue: #11: the step verdict starts"):
                    self.assertIn(line, out)
                self.assertNotIn(": line ", out)
                self.assertFalse((self.folder / cl.COPIES_DIR).exists())
                self.assertFalse((self.folder / cl.OUTPUTS_DIR).exists())
                data = self.data()
                self.assertNotIn("copies", data)
                self.assertNotIn("copy", data)
                self.assertFalse([each for each in data["issues"] if "line" in each])


class Lines(Temp):
    def test_two_lines_work_at_the_same_time_from_one_list(self):
        """work-item-293, check 4."""
        self.set_plan({"10:run": {"hold": True}, "11:run": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("started-10-run").exists() and self.mark("started-11-run").exists()):
                return
            seen["both"] = self.data()
            seen["calls at both"] = self.calls()
            self.mark("release-10").write_text("")
            if not self.wait_for(lambda: self.mark("started-12-run").exists()):
                return
            seen["third"] = self.data()
            seen["11 ended at third"] = self.mark("ended-11-run").exists()

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, 12, more=("--lines", "2"))
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("both", seen, out)
        both = {each["number"]: each for each in seen["both"]["issues"]}
        self.assertEqual({both[10].get("line"), both[11].get("line")}, {1, 2})
        self.assertEqual((both[10]["state"], both[11]["state"]), ("at run", "at run"))
        self.assertEqual(both[12]["state"], "not started")
        self.assertNotIn("line", both[12])
        self.assertEqual(sorted(seen["calls at both"]), [(10, "run"), (11, "run")], "the two lines start at the same time")
        copies = {each["line"]: each["path"] for each in seen["both"]["copies"]}
        self.assertEqual(len(copies), 2)
        records = self.records(self.step_log)
        roots = {}
        for call in records:
            roots.setdefault(call["issue"], set()).add(call["root"])
            self.assertEqual(call["copy"], call["root"])
        self.assertEqual({number: len(found) for number, found in roots.items()}, {10: 1, 11: 1, 12: 1},
                         "no issue is at work on two lines")
        root = {number: found.pop() for number, found in roots.items()}
        self.assertNotEqual(root[10], root[11])
        self.assertEqual(root[10], copies[both[10]["line"]])
        self.assertEqual(root[11], copies[both[11]["line"]])
        for path in copies.values():
            self.assertEqual(Path(path).parent, (self.folder / cl.COPIES_DIR).resolve())
        # The third issue starts when one line is free, in the copy of that line, while the other line still works.
        self.assertIn("third", seen, out)
        third = {each["number"]: each for each in seen["third"]["issues"]}
        self.assertFalse(seen["11 ended at third"])
        self.assertEqual(root[12], root[10])
        self.assertEqual(third[12].get("line"), both[10]["line"])
        self.assertEqual(third[11].get("line"), both[11]["line"])
        self.assertEqual(third[10]["state"], "merged")
        self.assertNotIn("line", third[10])
        self.assertEqual(sorted(self.calls()), sorted(all_steps(10, 11, 12)))
        self.assertEqual(self.states(), {10: "merged", 11: "merged", 12: "merged"})
        self.assertEqual(summary_lines(out)[-4:], ["#10: merged", "#11: merged", "#12: merged", f"queue: {self.state}"])
        self.assertEqual(len(COPY_LINE.findall(out)), 2)
        self.assertEqual(self.copies(), [])
        self.assertFalse((self.folder / cl.COPIES_DIR).exists())
        data = self.data()
        self.assertIsNone(data["pid"])
        self.assertFalse([each for each in data["issues"] if "line" in each])
        self.assertEqual({call["label"] for call in records}, {data["label"]})

    def test_the_number_comes_from_the_command_then_the_contract_then_three(self):
        """work-item-293, check 5."""
        for lines, more, numbers, made in (("count = 2\n", (), (1, 2, 3, 4, 5), 2),
                                           ("", (), (1, 2, 3, 4, 5), 3),
                                           ("count = 2\n", ("--lines", "4"), (1, 2, 3, 4, 5), 4),
                                           ("count = 4\n", ("--lines", "3"), (1, 2, 3, 4, 5), 3)):
            with self.subTest(lines=lines, more=more):
                self.reset()
                self.write_contract("\n[lines]\non = true\n" + lines)
                code, out = self.queue(*numbers, more=more)
                self.assertEqual(code, 0, out)
                self.assertEqual(len(COPY_LINE.findall(out)), made, out)
                self.assertEqual(len(self.data()["copies"]), made)
                self.assertEqual({c["root"] for c in self.records(self.step_log)},
                                 {each["path"] for each in self.data()["copies"]})
                self.assertEqual(sorted(self.calls()), sorted(all_steps(*numbers)))
                self.assertEqual(self.copies(), [])
        # Two issues not finished and three lines: two copies; no issue left: no copy.
        self.reset()
        self.write_contract("\n[lines]\non = true\n")
        self.state.write_text(json.dumps({"numbers": [1, 2, 3, 4], "pid": None, "label": "the-label",
                                          "issues": [{"number": 1, "state": "merged", "reason": None},
                                                     {"number": 2, "state": "not started", "reason": None},
                                                     {"number": 3, "state": "waits for a person", "reason": "r"},
                                                     {"number": 4, "state": "at verdict", "reason": None}]}))
        code, out = self.queue(1, 2, 3, 4)
        self.assertEqual(code, 3, out)
        self.assertEqual(len(COPY_LINE.findall(out)), 2, out)
        self.assertEqual(sorted(self.calls()), sorted([*all_steps(2), (4, "verdict")]))
        self.assertEqual(self.states(), {1: "merged", 2: "merged", 3: "waits for a person", 4: "merged"})
        self.step_log.unlink()
        code, out = self.queue(1, 2, 3, 4)
        self.assertEqual(code, 3, out)
        self.assertEqual(COPY_LINE.findall(out), [])
        self.assertEqual(self.calls(), [])
        self.assertEqual(self.data()["copies"], [])
        self.assertFalse((self.folder / cl.COPIES_DIR).exists())

    def test_a_line_whose_issue_waits_for_a_person_takes_the_next_issue(self):
        """work-item-293, check 6."""
        self.set_plan({"10:run": {"lines": ["outcome: failed check", "reason: the check failed"], "code": 1},
                       "11:run": {"hold": True}})
        seen: dict = {}

        def watch():
            if self.wait_for(lambda: self.mark("started-12-run").exists()):
                seen["11 ended"] = self.mark("ended-11-run").exists()
                seen["state"] = self.data()

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, 12, more=("--lines", "2"))
        watcher.join()
        self.assertEqual(code, 3, out)
        self.assertIn("state", seen, out)
        self.assertFalse(seen["11 ended"], "the line of #10 took #12 while #11 was at work")
        at = {each["number"]: each for each in seen["state"]["issues"]}
        self.assertEqual(at[10]["state"], "waits for a person")
        self.assertEqual(at[10]["reason"], "run: reason: the check failed")
        self.assertNotIn("line", at[10])
        self.assertNotEqual(at[11].get("line"), at[12].get("line"))
        roots = {c["issue"]: c["root"] for c in self.records(self.step_log)}
        self.assertEqual(roots[12], roots[10])
        self.assertNotEqual(roots[11], roots[10])
        self.assertIn("#10: waits for a person: run: reason: the check failed", out.splitlines())
        self.assertEqual(summary_lines(out)[-4:], ["#10: waits for a person: run: reason: the check failed",
                                                 "#11: merged", "#12: merged", f"queue: {self.state}"])
        self.assertEqual(self.copies(), [])


class Output(Temp):
    def test_each_step_writes_a_file_and_the_screen_shows_one_line_for_each_event(self):
        """work-item-293, check 7."""
        self.set_plan({"11:answer": {"lines": ["decision: no answer", "for the person: no answer: round 3 of 3"],
                                     "code": 3}})
        code, out = self.queue(10, 11, more=("--lines", "2"))
        self.assertEqual(code, 3, out)
        outputs = (self.folder / cl.OUTPUTS_DIR).resolve()
        files = sorted(outputs.iterdir())
        self.assertEqual(len(files), 5, files)
        starts = {(int(n), step): (int(line), path) for n, line, step, path in START_LINE.findall(out)}
        ends = {(int(n), step): (int(line), int(code), path) for n, line, step, code, path in END_LINE.findall(out)}
        steps = [*all_steps(10), (11, "run"), (11, "answer")]
        self.assertEqual(sorted(starts), sorted(steps))
        self.assertEqual(sorted(ends), sorted(steps))
        lines_of = {10: set(), 11: set()}
        for number, step in steps:
            line, path = starts[(number, step)]
            self.assertEqual(ends[(number, step)][0], line)
            self.assertEqual(ends[(number, step)][2], path)
            self.assertEqual(ends[(number, step)][1], 3 if (number, step) == (11, "answer") else 0)
            lines_of[number].add(line)
            self.assertEqual(Path(path).parent, outputs)
            self.assertRegex(Path(path).name, rf"^\d{{8}}T\d{{12}}Z-issue-{number}-{step}\.log$")
            expected = (["decision: no answer", "for the person: no answer: round 3 of 3"]
                        if (number, step) == (11, "answer") else DEFAULT_LINES[step])
            self.assertEqual(Path(path).read_text().splitlines(), expected)
        self.assertEqual(sorted(str(path) for path in files), sorted(path for _, path in starts.values()))
        self.assertEqual({len(found) for found in lines_of.values()}, {1})
        self.assertNotEqual(lines_of[10], lines_of[11])
        screen = out.splitlines()
        self.assertIn("#10: merged", screen[:-3])
        self.assertIn("#11: waits for a person: answer: for the person: no answer: round 3 of 3", screen[:-3])
        printed = {line for found in DEFAULT_LINES.values() for line in found}
        printed |= {"decision: no answer", "for the person: no answer: round 3 of 3"}
        self.assertFalse([line for line in screen if line.strip() in printed], out)
        self.assertNotIn("queue: #10: the step", out)
        # A step that runs again after a continue writes a new file.
        self.state.write_text(json.dumps({"numbers": [10, 11], "pid": None, "label": "the-label",
                                          "issues": [{"number": 10, "state": "merged", "reason": None},
                                                     {"number": 11, "state": "at answer", "reason": None}]}))
        self.set_plan({})
        code, again = self.queue(10, 11, more=("--lines", "2"))
        self.assertEqual(code, 0, again)
        self.assertEqual(len(list(outputs.iterdir())), 7)
        self.assertEqual(len(list(outputs.glob("*-issue-11-answer.log"))), 2)


class Stop(Temp):
    def test_a_stop_ends_both_lines_and_removes_each_copy(self):
        """work-item-293, check 8."""
        previous = signal.signal(signal.SIGINT, signal.default_int_handler)
        self.addCleanup(signal.signal, signal.SIGINT, previous)
        for case in ("command", "file", "ctrl-c", "sigterm"):
            with self.subTest(case=case):
                self.reset()
                self.set_plan({"10:run": {"wait": True}, "11:run": {"wait": True}})
                seen: dict = {}

                def stop():
                    if not self.wait_for(lambda: self.mark("wait-10.json").exists()
                                         and self.mark("wait-11.json").exists()):
                        return
                    seen["copies"] = [each["path"] for each in self.data()["copies"]]
                    seen["at work"] = self.data()
                    if case == "command":
                        seen["stop"] = subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract),
                                                       "--stop"], capture_output=True, text=True, check=False,
                                                      env=dict(os.environ))
                    elif case == "file":
                        self.stop_file.write_text("")
                    else:
                        os.kill(os.getpid(), signal.SIGINT if case == "ctrl-c" else signal.SIGTERM)

                stopper = self.in_thread(stop)
                code, out = self.queue(10, 11, 12, more=("--lines", "2"))
                stopper.join()
                self.assertEqual(code, 1, out)
                self.assertIn("copies", seen, out)
                if case == "command":
                    self.assertEqual(seen["stop"].returncode, 0, seen["stop"].stdout + seen["stop"].stderr)
                    self.assertIn(f"stop: docker kill: {CONTAINER_ID}", seen["stop"].stdout)
                lines = {each["number"]: each.get("line") for each in seen["at work"]["issues"]}
                self.assertEqual({lines[10], lines[11]}, {1, 2})
                for number in (10, 11):
                    pids = json.loads(self.mark(f"wait-{number}.json").read_text())
                    self.assertTrue(dead(pids["step"]) and dead(pids["child"]), pids)
                    self.assertFalse(self.mark(f"ended-{number}-run").exists())
                self.assertEqual(sorted(self.calls()), [(10, "run"), (11, "run")])
                self.assertEqual(self.states(), {10: "at run", 11: "at run", 12: "not started"})
                self.assertEqual(out.count("queue: the step run of #"), 2, out)
                self.assertIn(["kill", CONTAINER_ID], self.records(self.docker_log))
                for path in seen["copies"]:
                    self.assertIn(f"copy: {path}: removed", out)
                    self.assertFalse(Path(path).exists())
                self.assertEqual(self.copies(), [])
                data = self.data()
                self.assertIsNone(data["pid"])
                self.assertFalse([each for each in data["issues"] if "line" in each])
                self.assertEqual(summary_lines(out)[-4:], ["#10: at run", "#11: at run", "#12: not started",
                                                         f"queue: {self.state}"])
                # The same command continues the list: each issue `at run` has its change request open.
                self.set_plan({})
                self.step_log.unlink()
                code, out = self.queue(10, 11, 12, more=("--lines", "2"))
                self.assertEqual(code, 0, out)
                self.assertEqual(sorted(self.calls()), sorted([(10, "answer"), (10, "verdict"), (11, "answer"),
                                                               (11, "verdict"), *all_steps(12)]))
                self.assertEqual(self.states(), {10: "merged", 11: "merged", 12: "merged"})
                self.assertEqual(self.copies(), [])

    def test_a_refused_start_lets_the_other_line_end_its_step(self):
        """work-item-293, check 9."""
        refused = {"lines": ["refused: the work tree of the clone has changes"], "code": 1}
        cannot = {"lines": ["cannot run: the tool is not on the path: docker"], "code": 2}
        for name, case, expected, state in (("refused", refused, 1, "not started"), ("cannot run", cannot, 2, "at run")):
            with self.subTest(case=name):
                self.reset()
                self.set_plan({"10:run": {"hold": True}, "11:run": case})
                seen: dict = {}

                def measured_11() -> bool:
                    # The list measures the step of #11 before it halts: the release of #10 waits for that write.
                    try:
                        measure = json.loads(Path(self.data()["measure"]).read_text())
                    except (KeyError, OSError, ValueError):
                        return False
                    return any(each.get("number") == 11 and each.get("steps") for each in measure.get("issues", []))

                def watch():
                    if not self.wait_for(lambda: self.mark("ended-11-run").exists()
                                         and self.states().get(11) == state and measured_11()):
                        return
                    seen["copies"] = [each["path"] for each in self.data()["copies"]]
                    # The list does not end the step of the other line: it waits for it.
                    seen["10 alive"] = not self.mark("ended-10-run").exists()
                    self.mark("release-10").write_text("")

                watcher = self.in_thread(watch)
                code, out = self.queue(10, 11, 12, more=("--lines", "2"))
                watcher.join()
                self.assertEqual(code, expected, out)
                self.assertTrue(seen.get("10 alive"), out)
                self.assertTrue(self.mark("ended-10-run").exists(), "the step of #10 ended by itself")
                self.assertNotIn("queue: the step run of #10 is ended", out)
                self.assertEqual(sorted(self.calls()), [(10, "run"), (11, "run")])
                self.assertEqual(self.states(), {10: "at answer", 11: state, 12: "not started"})
                for path in seen["copies"]:
                    self.assertIn(f"copy: {path}: removed", out)
                self.assertEqual(self.copies(), [])
                self.assertIn("the start of #11 was refused" if name == "refused" else
                              "the step run of #11 could not run", out)


class One(Temp):
    def test_with_one_line_the_list_runs_as_with_the_copies_alone(self):
        """work-item-293, check 10."""
        for lines, more in (("count = 1\n", ()), ("count = 3\n", ("--lines", "1"))):
            with self.subTest(lines=lines, more=more):
                self.reset()
                self.write_contract("\n[lines]\non = true\n" + lines)
                code, out = self.queue(10, 11, more=more)
                self.assertEqual(code, 0, out)
                made = COPY_LINE.findall(out)
                self.assertEqual(len(made), 1, out)
                self.assertEqual(self.calls(), all_steps(10, 11))
                self.assertEqual({c["root"] for c in self.records(self.step_log)}, {made[0][0]})
                for line in ("queue: #10: the step run starts", "outcome: published", "merge: merged at abc",
                             "queue: #11: the step verdict starts"):
                    self.assertIn(line, out)
                self.assertLess(out.index("merge: merged at abc"), out.index("queue: #11: the step run starts"))
                self.assertNotIn(": line ", out)
                self.assertFalse((self.folder / cl.OUTPUTS_DIR).exists())
                data = self.data()
                self.assertEqual(data["copy"], made[0][0])
                self.assertNotIn("copies", data)
                self.assertEqual(self.copies(), [])


class Isolation(Temp):
    def test_the_agent_reaches_no_file_of_the_output(self):
        """work-item-293, check 11."""
        folder = self.folder.resolve()
        outputs = folder / cl.OUTPUTS_DIR
        copy = folder / cl.COPIES_DIR / "20261216T000000000000Z-1"
        (copy / ".git").mkdir(parents=True)
        outputs.mkdir()
        (outputs / "20261216T000000000000Z-issue-7-run.log").write_text("outcome: published\n")
        review = self.dir / "review"
        review.mkdir()

        def inside(path: str) -> bool:
            found = Path(path)
            return found == outputs or outputs in found.parents or found in outputs.parents

        start = cl.Start(self.contract, copy, 7)
        start.isolation = ccont.Isolation(ccont.KIND_SANDBOX, ccont.RUNTIME, ("api.anthropic.com",), (), "App")
        start.image, start.hosts, start.tokens = "", ["api.anthropic.com"], []
        with mock.patch.object(ccont, "claude_folders", return_value=[]), mock.patch.object(ccont, "check_user"):
            for args, folder_of_review in ((["-p", "brief"], None), ([cl.CHECK_ARG, "true"], None),
                                           (["-p", "brief"], review)):
                with self.subTest(kind="sandbox-runtime", step=args[0], review=folder_of_review is not None):
                    with cl.isolated(start, args, [], folder_of_review) as launch:
                        files = launch.settings["filesystem"]
                    self.assertIn(str(folder), files["denyRead"])
                    opened = files["allowRead"] + files["allowWrite"]
                    self.assertFalse([p for p in opened if inside(p)], opened)
        start.isolation = ccont.Isolation(ccont.KIND_CONTAINER, "docker", ("api.anthropic.com",), (), "App")
        start.image = "charter-run-app"
        for args, folder_of_review in ((["-p", "brief"], None), ([cl.CHECK_ARG, "true"], None),
                                       (["-p", "brief"], review)):
            with self.subTest(kind="container", step=args[0], review=folder_of_review is not None):
                with cl.isolated(start, args, [], folder_of_review) as launch:
                    command = launch.command
                mounts = [command[i + 1] for i, a in enumerate(command) if a == "--mount"]
                self.assertTrue(mounts)
                sources = [dict(p.split("=", 1) for p in m.split(",") if "=" in p)["source"] for m in mounts]
                self.assertFalse([s for s in sources if inside(s)], sources)
                self.assertFalse([s for s in sources if s == str(folder)], sources)
        # The files of the output are in the folder of the person, beside the copies, not in a copy.
        self.assertEqual(outputs.parent, folder)
        self.assertNotEqual(outputs.parent, copy.parent)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-293, check 12."""
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        version = tuple(int(part) for part in versions.pop().split("."))
        self.assertGreater(version, (0, 5, 10))
        self.assertGreaterEqual(version, VERSION)
        contract = (ROOT / "docs" / "contract.md").read_text()
        rows = [line for line in contract.splitlines() if line.startswith("| `lines.count` |")]
        self.assertEqual(len(rows), 1)
        self.assertIn("| count |", rows[0])
        self.assertIn("version 0.5.11", rows[0])
        start = contract.index("\n### The list of a local run\n")
        end = contract.index("\n### ", start + 1)
        section = " ".join(contract[start:end].split())
        for part in ("`--lines`", "`lines.count`", "3", "`outputs/", "the stop", "each line", "(version 0.5.11)"):
            self.assertIn(part, section)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        group_b = decisions[decisions.index("## B. Model"):decisions.index("## C. Control")]
        rows = [line for line in group_b.splitlines() if "`lines.count`" in line and "`--lines`" in line]
        self.assertEqual(len(rows), 1)
        help_text = " ".join(subprocess.run([str(BIN / "charter-local"), "--help"], capture_output=True,
                                            text=True).stdout.split())
        self.assertIn("--lines", help_text)
        self.assertIn("lines.on", help_text)
        self.assertIn("lines.count", help_text)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("on a number of lines at the same time, from one common list", product)


if __name__ == "__main__":
    unittest.main()
