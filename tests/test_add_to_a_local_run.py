"""Tests of the add to a list of a local run: with the flag `lines.on` of the contract of a person, `charter-local
--contract FILE --add N [N ...]` puts issues at the end of the list of the folder of the person that is not finished;
a living program of the list takes them at its poll and a free line runs them in their order; with no living program,
the add writes `queue.json` itself and prints the command of the continue. The list runs in the process of the test
with the stand-in tools of `tests/test_lines_of_a_local_run.py`: the fake step in the place of `charter-local --issue
N`, a fake `gh`, and a fake `docker`. The add runs as a process of its own, `charter/bin/charter-local`, so the program
of the list in the process of the test is a living program for it. The tests of an add to a list that runs wait for
files that the stand-in steps write, not for a time. Intent: work-item-294. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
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
import test_lines_of_a_local_run as tl  # noqa: E402

VERSION = (0, 5, 12)
COPY_LINE = tl.COPY_LINE
all_steps = tl.all_steps


class Temp(tl.Temp):
    """The folder of a person with the flag of the lines on, a clone with a bare origin, and the stand-in tools."""

    def add(self, *numbers: int) -> subprocess.CompletedProcess:
        """`charter-local --add` as a process of its own, with the environment of the test."""
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--add",
                               *map(str, numbers)], capture_output=True, text=True, check=False, env=dict(os.environ),
                              timeout=120)

    def add_here(self, *numbers: int) -> tuple[int, str]:
        """`--add` in the process of the test, for a list with no living program."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = cl.main(["--contract", str(self.contract), "--add", *map(str, numbers)])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue() + err.getvalue()

    def write_state(self, issues: list[tuple[int, str]], pid: int | None = None) -> None:
        self.state.write_text(json.dumps({"numbers": [n for n, _ in issues], "pid": pid, "label": "the-label",
                                          "issues": [{"number": n, "state": s, "reason": None} for n, s in issues]},
                                         indent=2) + "\n")

    def snapshot(self) -> dict:
        """Each file of the folder of the person with its text, and each folder."""
        found = {}
        for path in sorted(self.folder.rglob("*")):
            found[str(path.relative_to(self.folder))] = path.read_bytes() if path.is_file() else None
        return found

    def summary_of(self, out: str, numbers: list[int]) -> list[str]:
        # The lines `measure: ` of the measure of the list (work-item-303) come after the summary.
        return [line for line in out.splitlines() if not line.startswith("measure: ")][-(len(numbers) + 1):]


class Parser(Temp):
    def test_the_add_is_refused_with_another_form_and_a_number_twice(self):
        """work-item-294, check 1."""
        for other in (["--issue", "7"], ["--queue", "10"], ["--stop"], ["--lines", "2"], ["--root", str(self.clone)],
                      ["--skill", str(self.dir)], ["--review"], ["--answer"], ["--verdict"], []):
            with self.subTest(other=other):
                numbers = ["20", "20"] if not other else ["20"]
                err = io.StringIO()
                with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as ended:
                    cl.main(["--contract", str(self.contract), "--add", *numbers, *other])
                self.assertEqual(ended.exception.code, 2)
                self.assertIn("--add", err.getvalue())
                if other:
                    self.assertIn(other[0], err.getvalue().split("error:")[-1])
                else:
                    self.assertIn("twice: 20", err.getvalue())
        self.assertFalse(self.state.exists())


class Off(Temp):
    def test_the_add_is_refused_without_the_flag(self):
        """work-item-294, check 2."""
        for lines in ("\n[lines]\non = false\n", ""):
            with self.subTest(contract=lines):
                self.reset()
                self.write_contract(lines)
                self.write_state([(10, "merged"), (11, "not started")])
                before = self.snapshot()
                done = self.add(20)
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertIn("lines.on", done.stdout)
                self.assertIn("--add", done.stdout)
                self.assertEqual(self.snapshot(), before)
                self.assertFalse((self.folder / cl.ADDS_DIR).exists())


class Refusals(Temp):
    def test_the_add_refuses_a_held_number_and_a_folder_with_no_open_list(self):
        """work-item-294, check 3."""
        for state in cl.STATES:
            with self.subTest(state=state):
                self.reset()
                self.write_state([(10, state), (11, "not started")])
                before = self.snapshot()
                code, out = self.add_here(20, 10)
                self.assertEqual(code, 1, out)
                self.assertIn("#10", out)
                self.assertNotIn("#20", out)
                self.assertEqual(self.snapshot(), before)
        # A number that an add that waits for a living program holds already.
        self.reset()
        sleeper = subprocess.Popen(["sleep", "60"])
        self.addCleanup(sleeper.wait)
        self.addCleanup(sleeper.kill)
        self.write_state([(10, "at run")], pid=sleeper.pid)
        (self.folder / cl.ADDS_DIR).mkdir()
        (self.folder / cl.ADDS_DIR / "20261216T000000000000Z-1.json").write_text(json.dumps({"numbers": [20]}))
        before = self.snapshot()
        code, out = self.add_here(20)
        self.assertEqual(code, 1, out)
        self.assertIn("#20", out)
        self.assertEqual(self.snapshot(), before)
        # No queue.json, and a list whose issues are each merged or wait for a person.
        for issues in (None, [(10, "merged"), (11, "waits for a person")], [(10, "merged")]):
            with self.subTest(issues=issues):
                self.reset()
                shutil.rmtree(self.folder / cl.ADDS_DIR, ignore_errors=True)
                if issues is not None:
                    self.write_state(issues)
                before = self.snapshot()
                code, out = self.add_here(20)
                self.assertEqual(code, 1, out)
                self.assertIn("--queue", out)
                self.assertIn("no list is open", out)
                self.assertEqual(self.snapshot(), before)
        # A queue.json that holds no state of a list: the message of today.
        self.reset()
        self.state.write_text("{not json")
        before = self.snapshot()
        code, out = self.add_here(20)
        self.assertEqual(code, 1, out)
        self.assertIn("holds no state of a list", out)
        self.assertEqual(self.snapshot(), before)


class Living(Temp):
    def test_one_line_takes_the_added_issues_in_their_order(self):
        """work-item-294, check 4."""
        self.set_plan({"10:run": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("started-10-run").exists()):
                return
            began = time.monotonic()
            seen["add"] = self.add(20, 21)
            seen["seconds"] = time.monotonic() - began
            seen["state"] = self.data()
            seen["10 ended"] = self.mark("ended-10-run").exists()

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, more=("--lines", "1"))
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("add", seen, out)
        add = seen["add"]
        self.assertEqual(add.returncode, 0, add.stdout + add.stderr)
        self.assertIn("add: #20 #21: taken by the list of the program", add.stdout)
        self.assertLess(seen["seconds"], 30)
        self.assertFalse(seen["10 ended"], "the add came while the first step held")
        self.assertEqual(seen["state"]["numbers"], [10, 11, 20, 21])
        states = {each["number"]: each["state"] for each in seen["state"]["issues"]}
        self.assertEqual((states[20], states[21]), ("not started", "not started"))
        self.assertIn("queue: #20 #21: added to the list", out)
        self.assertEqual(self.calls(), all_steps(10, 11, 20, 21))
        self.assertEqual(self.states(), {10: "merged", 11: "merged", 20: "merged", 21: "merged"})
        self.assertEqual(self.summary_of(out, [10, 11, 20, 21]),
                         ["#10: merged", "#11: merged", "#20: merged", "#21: merged", f"queue: {self.state}"])
        self.assertEqual(self.copies(), [])
        self.assertFalse((self.folder / cl.ADDS_DIR).exists())

    def test_a_free_line_takes_an_added_issue(self):
        """work-item-294, check 5."""
        self.set_plan({"10:run": {"hold": True}, "20:run": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("started-10-run").exists()):
                return
            seen["copies at start"] = len(self.data()["copies"])
            seen["add"] = self.add(20, 21)
            if not self.wait_for(lambda: self.mark("started-20-run").exists()):
                return
            seen["both"] = self.data()
            seen["10 ended"] = self.mark("ended-10-run").exists()

        watcher = self.in_thread(watch)
        code, out = self.queue(10, more=("--lines", "2"))
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertEqual(seen.get("copies at start"), 1, out)
        self.assertEqual(seen["add"].returncode, 0, seen["add"].stdout + seen["add"].stderr)
        self.assertIn("both", seen, out)
        self.assertFalse(seen["10 ended"], "two issues are at work at the same time")
        both = {each["number"]: each for each in seen["both"]["issues"]}
        self.assertEqual((both[10]["state"], both[20]["state"]), ("at run", "at run"))
        self.assertEqual({both[10].get("line"), both[20].get("line")}, {1, 2})
        self.assertEqual(len(seen["both"]["copies"]), 2)
        self.assertEqual(len(COPY_LINE.findall(out)), 2, out)
        roots = {}
        for call in self.records(self.step_log):
            roots.setdefault(call["issue"], set()).add(call["root"])
        self.assertEqual({n: len(found) for n, found in roots.items()}, {10: 1, 20: 1, 21: 1})
        self.assertNotEqual(roots[10], roots[20])
        self.assertEqual(sorted(self.calls()), sorted(all_steps(10, 20, 21)))
        self.assertEqual(len(self.calls()), len(set(self.calls())), "no step of an issue runs twice")
        self.assertEqual(self.states(), {10: "merged", 20: "merged", 21: "merged"})
        self.assertEqual(self.summary_of(out, [10, 20, 21]),
                         ["#10: merged", "#20: merged", "#21: merged", f"queue: {self.state}"])
        self.assertEqual(self.copies(), [])
        self.assertFalse((self.folder / cl.COPIES_DIR).exists())

    def test_the_list_does_not_end_while_an_added_issue_is_not_started(self):
        """work-item-294, check 6."""
        self.set_plan({"11:run": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("started-11-run").exists() and self.states().get(10) == "merged"):
                return
            # The line of #10 has no next issue; it waits while the line of #11 works.
            time.sleep(0.5)
            seen["idle"] = self.data()
            seen["add"] = self.add(20)
            if not self.wait_for(lambda: self.mark("started-20-run").exists()):
                return
            seen["11 ended"] = self.mark("ended-11-run").exists()
            seen["at 20"] = self.data()

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, more=("--lines", "2"))
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("idle", seen, out)
        self.assertIsNotNone(seen["idle"]["pid"], "the list did not end while a line was at work")
        self.assertEqual(seen["add"].returncode, 0, seen["add"].stdout + seen["add"].stderr)
        self.assertIn("taken by the list of the program", seen["add"].stdout)
        self.assertIn("at 20", seen, out)
        self.assertFalse(seen["11 ended"], "the waiting line took #20 while #11 was at work")
        at = {each["number"]: each for each in seen["at 20"]["issues"]}
        self.assertNotEqual(at[20].get("line"), at[11].get("line"))
        self.assertEqual(len(COPY_LINE.findall(out)), 2, out)
        roots = {c["issue"]: c["root"] for c in self.records(self.step_log)}
        self.assertEqual(roots[20], roots[10])
        self.assertEqual(sorted(self.calls()), sorted(all_steps(10, 11, 20)))
        self.assertEqual(self.states(), {10: "merged", 11: "merged", 20: "merged"})
        self.assertEqual(self.copies(), [])
        # With an added issue `not started` and no line at work, the list takes it before its end.
        self.reset()
        self.set_plan({"10:verdict": {"hold": True}})
        seen.clear()

        def late():
            if not self.wait_for(lambda: self.mark("started-10-verdict").exists()):
                return
            seen["add"] = self.add(30)
            self.mark("release-10").write_text("")

        watcher = self.in_thread(late)
        code, out = self.queue(10, more=("--lines", "2"))
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertEqual(seen["add"].returncode, 0, seen["add"].stdout + seen["add"].stderr)
        self.assertEqual(self.calls(), all_steps(10, 30))
        self.assertEqual(self.states(), {10: "merged", 30: "merged"})

    def test_an_add_file_with_a_held_number_is_ignored(self):
        """work-item-294, check 11."""
        self.set_plan({"10:run": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("started-10-run").exists()):
                return
            # The add command refuses a held number, so the test writes the add file itself, atomic.
            adds = self.folder / cl.ADDS_DIR
            adds.mkdir(exist_ok=True)
            part = adds / "20261216T000000000000Z-1.part"
            part.write_text(json.dumps({"numbers": [10, 11, 20, 11]}))
            part.rename(adds / "20261216T000000000000Z-1.json")
            seen["taken"] = self.wait_for(lambda: not list(adds.glob("*.json")))
            seen["state"] = self.data()
            self.mark("release-10").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, more=("--lines", "1"))
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertTrue(seen.get("taken"), out)
        self.assertEqual(seen["state"]["numbers"], [10, 11, 20])
        self.assertEqual(self.data()["numbers"], [10, 11, 20])
        self.assertEqual([each["number"] for each in self.data()["issues"]], [10, 11, 20])
        self.assertIn("queue: #20: added to the list", out)
        calls = self.calls()
        self.assertEqual(len(calls), len(set(calls)), "no step of an issue runs twice")
        self.assertEqual(calls, all_steps(10, 11, 20))
        self.assertEqual(self.states(), {10: "merged", 11: "merged", 20: "merged"})


class Stopped(Temp):
    def test_an_add_with_no_program_prints_the_continue(self):
        """work-item-294, check 7."""
        self.set_plan({"10:run": {"wait": True}})

        def stop():
            if self.wait_for(lambda: self.mark("wait-10.json").exists()):
                self.stop_file.write_text("")

        stopper = self.in_thread(stop)
        code, out = self.queue(10, 11, more=("--lines", "1"))
        stopper.join()
        self.assertEqual(code, 1, out)
        self.assertEqual(self.states(), {10: "at run", 11: "not started"})
        self.assertIsNone(self.data()["pid"])
        done = self.add(20)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn(f"add: #20: written into {self.state}; no program of the list lives", done.stdout)
        command = f"charter-local --contract {self.contract} --root <CLONE> --queue 10 11 20"
        self.assertIn(command, done.stdout.splitlines()[-1])
        self.assertEqual(self.data()["numbers"], [10, 11, 20])
        self.assertEqual(self.states(), {10: "at run", 11: "not started", 20: "not started"})
        self.assertEqual(self.calls(), [(10, "run")])
        # The printed command, with the clone, continues the list to its end.
        self.set_plan({})
        self.step_log.unlink()
        args = done.stdout.splitlines()[-1].split()
        self.assertEqual(args[0], "charter-local")
        args = [str(self.clone) if arg == "<CLONE>" else arg for arg in args[1:]]
        out_io = io.StringIO()
        with contextlib.redirect_stdout(out_io):
            code = cl.main(args)
        out = out_io.getvalue()
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(self.calls()), sorted([(10, "answer"), (10, "verdict"), *all_steps(11, 20)]))
        self.assertEqual(self.states(), {10: "merged", 11: "merged", 20: "merged"})
        self.assertEqual(self.summary_of(out, [10, 11, 20]),
                         ["#10: merged", "#11: merged", "#20: merged", f"queue: {self.state}"])


    def test_a_refused_start_starts_no_step_of_an_added_issue(self):
        """work-item-294, check 10."""
        refused = {"lines": ["refused: the work tree of the clone has changes"], "code": 1}
        cannot = {"lines": ["cannot run: the tool is not on the path: docker"], "code": 2}
        for name, case, expected, state in (("refused", refused, 1, "not started"), ("cannot run", cannot, 2, "at run")):
            with self.subTest(case=name):
                self.reset()
                self.set_plan({"10:run": {"hold": True}, "11:run": case})
                seen: dict = {}

                def watch():
                    if not self.wait_for(lambda: self.mark("started-10-run").exists()):
                        return
                    seen["add"] = self.add(20)
                    self.mark("release-10").write_text("")

                watcher = self.in_thread(watch)
                code, out = self.queue(10, 11, more=("--lines", "1"))
                watcher.join()
                self.assertEqual(code, expected, out)
                self.assertEqual(seen["add"].returncode, 0, seen["add"].stdout + seen["add"].stderr)
                self.assertEqual(self.calls(), [*all_steps(10), (11, "run")])
                self.assertNotIn(20, [issue for issue, _ in self.calls()])
                self.assertEqual(self.data()["numbers"], [10, 11, 20])
                self.assertEqual(self.states(), {10: "merged", 11: state, 20: "not started"})
                self.assertIsNone(self.data()["pid"])


class Race(Temp):
    def test_an_add_at_the_end_of_the_list_is_run_once_or_refused(self):
        """work-item-294, check 8."""
        outcomes = []
        for attempt in range(8):
            with self.subTest(attempt=attempt):
                self.reset()
                self.set_plan({"10:verdict": {"hold": True}})
                seen: dict = {}

                def race():
                    if not self.wait_for(lambda: self.mark("started-10-verdict").exists()):
                        return
                    # The add starts, and the last step ends at a moment around its check: from at once to later
                    # than the start of a process, so the add comes before the end, at it, or after it.
                    add = subprocess.Popen([str(BIN / "charter-local"), "--contract", str(self.contract), "--add",
                                            "21"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                           env=dict(os.environ))
                    time.sleep(0.05 * attempt)
                    self.mark("release-10").write_text("")
                    stdout, _ = add.communicate(timeout=120)
                    seen["add"] = subprocess.CompletedProcess(add.args, add.returncode, stdout, "")

                racer = self.in_thread(race)
                code, out = self.queue(10, more=("--lines", "1"))
                racer.join()
                add = seen["add"]
                calls = self.calls()
                self.assertEqual(len(calls), len(set(calls)), "no step of an issue runs twice")
                if add.returncode == 0:
                    outcomes.append("taken")
                    self.assertEqual(code, 0, out)
                    self.assertEqual(calls, all_steps(10, 21))
                    self.assertEqual(self.states(), {10: "merged", 21: "merged"})
                else:
                    outcomes.append("refused")
                    self.assertEqual(add.returncode, 1, add.stdout + add.stderr)
                    self.assertIn("no list is open", add.stdout)
                    self.assertEqual(code, 0, out)
                    self.assertEqual(calls, all_steps(10))
                    self.assertEqual(self.data()["numbers"], [10])
                    self.assertNotIn(21, self.states())
                self.assertFalse(list((self.folder / cl.ADDS_DIR).glob("*")) if (self.folder / cl.ADDS_DIR).exists()
                                 else [])
        self.assertEqual(len(outcomes), 8)

    def test_an_add_while_a_stop_is_at_work_is_kept_for_the_continue(self):
        """work-item-294, check 9."""
        self.set_plan({"10:run": {"wait": True}, "11:run": {"wait": True}})
        seen: dict = {}

        def stop():
            if not self.wait_for(lambda: self.mark("wait-10.json").exists() and self.mark("wait-11.json").exists()):
                return
            seen["stop"] = subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--stop"],
                                          capture_output=True, text=True, check=False, env=dict(os.environ))
            seen["add"] = self.add(20)

        stopper = self.in_thread(stop)
        code, out = self.queue(10, 11, more=("--lines", "2"))
        stopper.join()
        self.assertEqual(code, 1, out)
        self.assertEqual(seen["stop"].returncode, 0, seen["stop"].stdout)
        add = seen["add"]
        self.assertEqual(add.returncode, 0, add.stdout + add.stderr)
        self.assertEqual(self.data()["numbers"], [10, 11, 20])
        self.assertEqual(self.states(), {10: "at run", 11: "at run", 20: "not started"})
        self.assertIsNone(self.data()["pid"])
        self.assertEqual(sorted(self.calls()), [(10, "run"), (11, "run")], "no step of #20 before the continue")
        # The program took the add before its end, or the add wrote it after the end and printed the continue.
        if "taken by the list of the program" in add.stdout:
            self.assertEqual(self.summary_of(out, [10, 11, 20])[2], "#20: not started")
        else:
            self.assertIn("--root <CLONE> --queue 10 11 20", add.stdout)
        self.assertFalse((self.folder / cl.ADDS_DIR).exists())
        # The continue runs it once.
        self.set_plan({})
        self.step_log.unlink()
        code, out = self.queue(10, 11, 20, more=("--lines", "2"))
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(self.calls()), sorted([(10, "answer"), (10, "verdict"), (11, "answer"),
                                                       (11, "verdict"), *all_steps(20)]))
        self.assertEqual(self.states(), {10: "merged", 11: "merged", 20: "merged"})
        self.assertEqual(self.copies(), [])


class Isolation(Temp):
    def test_the_agent_reaches_no_file_of_an_add(self):
        """work-item-294, check 12."""
        folder = self.folder.resolve()
        adds = folder / cl.ADDS_DIR
        copy = folder / cl.COPIES_DIR / "20261216T000000000000Z-1"
        (copy / ".git").mkdir(parents=True)
        adds.mkdir()
        (adds / "20261216T000000000000Z-1.json").write_text(json.dumps({"numbers": [20]}))
        review = self.dir / "review"
        review.mkdir()

        def inside(path: str) -> bool:
            found = Path(path)
            return found == adds or adds in found.parents or found in adds.parents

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
        self.assertEqual(adds.parent, folder)
        self.assertNotEqual(adds.parent, copy.parent)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-294, check 13."""
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        version = tuple(int(part) for part in versions.pop().split("."))
        self.assertGreater(version, (0, 5, 11))
        self.assertGreaterEqual(version, VERSION)
        contract = (ROOT / "docs" / "contract.md").read_text()
        start = contract.index("\n### The list of a local run\n")
        end = contract.index("\n### ", start + 1)
        section = " ".join(contract[start:end].split())
        for part in ("charter-local --contract FILE --add N [N ...]", "`--add`", "`lines.on`", "The add (version 0.5.12)",
                     "`adds/", "--root <CLONE> --queue", "The end of a list with adds", "`flock`"):
            self.assertIn(part, section)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        group_b = decisions[decisions.index("## B. Model"):decisions.index("## C. Control")]
        rows = [line for line in group_b.splitlines() if "`--add" in line]
        self.assertEqual(len(rows), 1)
        help_text = " ".join(subprocess.run([str(BIN / "charter-local"), "--help"], capture_output=True,
                                            text=True).stdout.split())
        self.assertIn("--add", help_text)
        self.assertIn("charter-local --contract FILE --add N [N ...]", help_text)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("a session adds issues to a list while it runs", product)


if __name__ == "__main__":
    unittest.main()
