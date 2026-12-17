"""Tests of the needs of a list of a local run: with the flag `lines.on` of the contract of a person, a number of
`--queue` and of `--add` in the form `N:D1,D2` says that issue N needs the issues D1 and D2, and a free line starts it
only when each is closed: a need of the list when it is `merged` in the list, a need outside the list when the code
host gives `CLOSED` for it. The list runs in the process of the test with the stand-in tools of
`tests/test_lines_of_a_local_run.py`: the fake step in the place of `charter-local --issue N` and a fake `docker`; the
fake `gh` gives the state of an issue from a file of the test, `FAKE_ISSUES`, and logs each call with its answer. The
tests of a list that runs wait for files that the stand-in steps write, not for a time. Intent: work-item-295. Run:
python3 -m unittest discover -s tests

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
import charter_local as cl  # noqa: E402
import test_lines_of_a_local_run as tl  # noqa: E402

VERSION = (0, 5, 13)
COPY_LINE = tl.COPY_LINE
all_steps = tl.all_steps

# The fake gh: `gh issue view D --json state` gives the state of D from the file of FAKE_ISSUES, and exit 1 for a
# number that the file does not hold; `gh pr view` gives an open change request. Each call is logged with its answer.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
answer = None
code = 0
if args[:2] == ["issue", "view"]:
    states = json.loads(open(os.environ["FAKE_ISSUES"]).read())
    answer = states.get(args[2])
    if answer is None:
        code = 1
    else:
        print(json.dumps({"state": answer}))
elif args[:2] == ["pr", "view"]:
    print(json.dumps({"state": "OPEN"}))
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps({"args": args, "answer": answer}) + "\n")
sys.exit(code)
'''


class Temp(tl.Temp):
    """The folder of a person with the flag of the lines on, a clone with a bare origin, the stand-in tools, and the
    fake `gh` of the states of the issues."""

    def setUp(self):
        super().setUp()
        self.issues = self.dir / "issues.json"
        self.set_issues({})
        (self.fake / "gh").write_text(FAKE_GH)
        os.environ["FAKE_ISSUES"] = str(self.issues)
        for name, value in (("NEED_SECONDS", 0.3),):
            patch = mock.patch.object(cl, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def set_issues(self, states: dict) -> None:
        part = self.issues.with_suffix(".part")
        part.write_text(json.dumps({str(n): s for n, s in states.items()}))
        part.rename(self.issues)

    def run_main(self, *args: str) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = cl.main(["--contract", str(self.contract), *args])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue() + err.getvalue()

    def forms(self, *forms: str, more: tuple = ()) -> tuple[int, str]:
        """`--queue` with the forms as text, in the process of the test."""
        return self.run_main("--root", str(self.clone), "--queue", *forms, *more)

    def add(self, *forms: str) -> subprocess.CompletedProcess:
        """`charter-local --add` as a process of its own, with the environment of the test."""
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--add", *forms],
                              capture_output=True, text=True, check=False, env=dict(os.environ), timeout=120)

    def gh_calls(self) -> list[dict]:
        return self.records(self.gh_log)

    def questions(self, need: int) -> list[dict]:
        return [c for c in self.gh_calls() if c["args"][:3] == ["issue", "view", str(need)]]

    def write_state(self, issues: list[tuple], pid: int | None = None) -> None:
        """Each issue `(number, state)` or `(number, state, needs)`."""
        self.state.write_text(json.dumps({
            "numbers": [each[0] for each in issues], "pid": pid, "label": "the-label",
            "issues": [{"number": each[0], "state": each[1], "reason": None,
                        **({"needs": each[2]} if len(each) > 2 else {})} for each in issues]}, indent=2) + "\n")

    def snapshot(self) -> dict:
        found = {}
        for path in sorted(self.folder.rglob("*")):
            found[str(path.relative_to(self.folder))] = path.read_bytes() if path.is_file() else None
        return found

    def summary_of(self, out: str, count: int) -> list[str]:
        # The lines `measure: ` of the measure of the list (work-item-303) come after the summary.
        return [line for line in out.splitlines() if not line.startswith("measure: ")][-(count + 1):]

    def by_number(self, data: dict | None = None) -> dict[int, dict]:
        return {each["number"]: each for each in (data or self.data())["issues"]}


class Parser(Temp):
    def test_the_parser_takes_the_form_of_the_needs_and_refuses_wrong_forms(self):
        """work-item-295, check 1."""
        for option in ("--queue", "--add"):
            for value in ("20:", "20:3,", "20:x", "20:3,3"):
                with self.subTest(option=option, value=value):
                    more = ("--root", str(self.clone)) if option == "--queue" else ()
                    code, out = self.run_main(*more, option, value)
                    self.assertEqual(code, 2, out)
                    self.assertIn(repr(value), out)
                    self.assertIn(option, out)
            with self.subTest(option=option, value="20 20:3"):
                more = ("--root", str(self.clone)) if option == "--queue" else ()
                code, out = self.run_main(*more, option, "20", "20:3")
                self.assertEqual(code, 2, out)
                self.assertIn("twice: 20", out)
        self.assertFalse(self.state.exists())
        self.assertEqual(self.calls(), [])
        with mock.patch.object(cl, "run_list", return_value=0) as run_list:
            code, out = self.forms("20:3,4", "21")
        self.assertEqual(code, 0, out)
        args = run_list.call_args.args
        self.assertEqual(args[2], [20, 21])
        self.assertEqual(args[5], {20: [3, 4]})
        with mock.patch.object(cl, "add_list", return_value=0) as add_list:
            code, out = self.run_main("--add", "22:20", "23")
        self.assertEqual(code, 0, out)
        self.assertEqual(add_list.call_args.args[1:], ([22, 23], {22: [20]}))


class Off(Temp):
    def test_the_needs_are_refused_without_the_flag(self):
        """work-item-295, check 2."""
        for lines in ("\n[lines]\non = false\n", ""):
            with self.subTest(contract=lines):
                self.reset()
                self.write_contract(lines)
                code, out = self.forms("20:21", "21")
                self.assertEqual(code, 1, out)
                self.assertIn("lines.on", out)
                self.assertIn("20:21", out)
                self.assertFalse(self.state.exists())
                # A stopped list: the add changes nothing.
                self.write_state([(10, "merged"), (11, "not started")])
                before = self.snapshot()
                done = self.add("22:20")
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertIn("lines.on", done.stdout)
                self.assertEqual(self.snapshot(), before)
                self.assertFalse((self.folder / cl.ADDS_DIR).exists())
                self.assertEqual(self.gh_calls(), [])
                self.assertEqual(self.calls(), [])


class Circles(Temp):
    def test_an_issue_that_needs_itself_and_a_circle_are_refused(self):
        """work-item-295, check 3."""
        for forms, shown in ((("20:20",), "#20 needs itself"),
                             (("20:21", "21:22", "22:20"), "#20 #21 #22"),
                             (("20", "21:22", "22:23", "23:21"), "#21 #22 #23")):
            with self.subTest(forms=forms):
                self.reset()
                code, out = self.forms(*forms)
                self.assertEqual(code, 1, out)
                self.assertIn(shown, out)
                self.assertFalse(self.state.exists())
                self.assertEqual(self.calls(), [])
                self.assertEqual(self.copies(), [])
        # A circle with the needs of queue.json: an add to a stopped list, and a continue.
        self.reset()
        self.write_state([(10, "at run", [30]), (11, "not started")])
        before = self.snapshot()
        done = self.add("30:10")
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn("#10 #30", done.stdout)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.calls(), [])


class Order(Temp):
    def test_one_line_starts_an_issue_after_its_need_of_the_list_is_merged(self):
        """work-item-295, check 4."""
        code, out = self.forms("21:20", "20", more=("--lines", "1"))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.calls(), all_steps(20, 21))
        self.assertEqual(self.questions(20), [])
        self.assertEqual([c for c in self.gh_calls() if c["args"][:2] == ["issue", "view"]], [])
        self.assertEqual(self.states(), {21: "merged", 20: "merged"})
        self.assertEqual(self.summary_of(out, 2), ["#21: merged", "#20: merged", f"queue: {self.state}"])
        self.assertEqual(self.copies(), [])

    def test_a_free_line_skips_an_issue_whose_need_is_not_merged(self):
        """work-item-295, check 5."""
        self.set_plan({"20:run": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("started-22-run").exists()):
                return
            seen["calls at 22"] = self.calls()
            seen["20 ended at 22"] = self.mark("ended-20-run").exists()
            self.mark("release-20").write_text("")
            if not self.wait_for(lambda: self.mark("started-21-run").exists()):
                return
            seen["at 21"] = self.data()

        watcher = self.in_thread(watch)
        code, out = self.forms("20", "21:20", "22", more=("--lines", "2"))
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("calls at 22", seen, out)
        self.assertFalse(seen["20 ended at 22"], "the second line took #22 while #20 was at work")
        self.assertNotIn(21, [n for n, _ in seen["calls at 22"]])
        self.assertIn("at 21", seen, out)
        self.assertEqual(self.by_number(seen["at 21"])[20]["state"], "merged")
        calls = self.calls()
        self.assertLess(calls.index((20, "verdict")), calls.index((21, "run")))
        self.assertEqual(len(calls), len(set(calls)), "each issue is merged once")
        self.assertEqual(sorted(calls), sorted(all_steps(20, 21, 22)))
        self.assertEqual(self.states(), {20: "merged", 21: "merged", 22: "merged"})
        self.assertEqual(self.summary_of(out, 3), ["#20: merged", "#21: merged", "#22: merged", f"queue: {self.state}"])
        self.assertEqual([c for c in self.gh_calls() if c["args"][:2] == ["issue", "view"]], [])
        self.assertEqual(self.copies(), [])
        self.assertFalse((self.folder / cl.COPIES_DIR).exists())

    def test_a_list_with_no_needs_asks_the_code_host_nothing_more(self):
        """work-item-295, check 11."""
        for lines, more in (("\n[lines]\non = true\n", ("--lines", "2")), ("\n[lines]\non = true\n", ("--lines", "1")),
                            ("\n[lines]\non = false\n", ()), ("", ())):
            with self.subTest(contract=lines, more=more):
                self.reset()
                self.write_contract(lines)
                code, out = self.forms("10", "11", more=more)
                self.assertEqual(code, 0, out)
                self.assertEqual(sorted(self.calls()), sorted(all_steps(10, 11)))
                self.assertEqual([c for c in self.gh_calls() if c["args"][:1] == ["issue"]], [])
                self.assertEqual(self.summary_of(out, 2), ["#10: merged", "#11: merged", f"queue: {self.state}"])
                self.assertFalse([each for each in self.data()["issues"] if "needs" in each])


class End(Temp):
    def test_a_list_ends_with_three_when_no_issue_can_start(self):
        """work-item-295, check 6."""
        waits = {"lines": ["outcome: failed check", "reason: the check failed"], "code": 1}
        for lines in ("1", "2"):
            with self.subTest(lines=lines):
                self.reset()
                self.set_plan({"20:run": waits})
                code, out = self.forms("20", "21:20", more=("--lines", lines))
                self.assertEqual(code, 3, out)
                self.assertEqual(self.calls(), [(20, "run")])
                self.assertEqual(self.states(), {20: "waits for a person", 21: "not started"})
                self.assertEqual(self.summary_of(out, 2), ["#20: waits for a person: run: reason: the check failed",
                                                           "#21: waits for #20", f"queue: {self.state}"])
                self.assertEqual(self.questions(20), [])
                self.assertIsNone(self.data()["pid"])
                self.assertEqual(self.copies(), [])
        # The summary names each need that is not closed, in the order of its form.
        self.reset()
        self.set_issues({90: "OPEN", 91: "CLOSED", 92: "OPEN"})
        code, out = self.forms("20:92,91,90", more=("--lines", "1"))
        self.assertEqual(code, 3, out)
        self.assertEqual(self.summary_of(out, 1), ["#20: waits for #92 #90", f"queue: {self.state}"])

    def test_a_refused_start_and_a_step_that_cannot_run_keep_their_codes(self):
        """work-item-295, the end: with needs, a refused start and a step that cannot run keep the codes of today."""
        refused = {"lines": ["refused: the work tree of the clone has changes"], "code": 1}
        cannot = {"lines": ["cannot run: the tool is not on the path: docker"], "code": 2}
        for name, case, expected in (("refused", refused, 1), ("cannot run", cannot, 2)):
            for lines in ("1", "2"):
                with self.subTest(case=name, lines=lines):
                    self.reset()
                    self.set_plan({"20:run": case})
                    code, out = self.forms("20", "21:20", more=("--lines", lines))
                    self.assertEqual(code, expected, out)
                    self.assertEqual(self.calls(), [(20, "run")])
                    self.assertEqual(self.states()[21], "not started")


class Outside(Temp):
    def test_a_need_outside_the_list_is_asked_of_the_code_host(self):
        """work-item-295, check 7."""
        self.set_issues({90: "OPEN"})
        code, out = self.forms("20:90")
        self.assertEqual(code, 3, out)
        self.assertEqual(self.calls(), [])
        self.assertEqual(COPY_LINE.findall(out), [])
        self.assertEqual(self.copies(), [])
        self.assertIn("#20: waits for #90", out.splitlines())
        self.assertTrue(self.questions(90))
        for call in self.questions(90):
            self.assertEqual(call["args"], ["issue", "view", "90", "--json", "state"])
        # The same command continues the list when the need is closed.
        self.set_issues({90: "CLOSED"})
        code, out = self.forms("20:90")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.calls(), all_steps(20))
        self.assertEqual(self.summary_of(out, 1), ["#20: merged", f"queue: {self.state}"])
        # A close on the code host while a step of another issue runs: a line takes the issue within some seconds.
        self.reset()
        self.set_issues({90: "OPEN"})
        self.set_plan({"10:run": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("started-10-run").exists() and self.questions(90)):
                return
            seen["closed at"] = time.monotonic()
            self.set_issues({90: "CLOSED"})
            if not self.wait_for(lambda: self.mark("started-20-run").exists()):
                return
            seen["seconds"] = time.monotonic() - seen["closed at"]
            seen["10 ended"] = self.mark("ended-10-run").exists()
            self.mark("release-10").write_text("")

        watcher = self.in_thread(watch)
        began = time.monotonic()
        code, out = self.forms("10", "20:90", more=("--lines", "2"))
        took = time.monotonic() - began
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("seconds", seen, out)
        self.assertFalse(seen["10 ended"], "a line took #20 while the step of #10 ran")
        self.assertLess(seen["seconds"], 30)
        questions = self.questions(90)
        answers = [call["answer"] for call in questions]
        self.assertEqual(answers[-1], "CLOSED")
        self.assertEqual(answers.count("CLOSED"), 1, "no question after the answer CLOSED")
        self.assertLessEqual(len(questions), took / cl.NEED_SECONDS + 3, answers)
        self.assertEqual(sorted(self.calls()), sorted(all_steps(10, 20)))
        self.assertEqual(self.states(), {10: "merged", 20: "merged"})
        self.assertEqual(self.copies(), [])

    def test_the_list_asks_once_more_before_it_ends(self):
        """work-item-295, check 8."""
        self.set_issues({90: "OPEN"})
        self.set_plan({"10:run": {"hold": True}})

        def watch():
            if not self.wait_for(lambda: self.mark("started-10-run").exists() and self.questions(90)):
                return
            self.set_issues({90: "CLOSED"})

        watcher = self.in_thread(watch)
        with mock.patch.object(cl, "NEED_SECONDS", 600.0):
            code, out = self.forms("10", "20:90", more=("--lines", "1"))
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.calls(), all_steps(10, 20))
        self.assertEqual([call["answer"] for call in self.questions(90)], ["OPEN", "CLOSED"])
        self.assertEqual(self.states(), {10: "merged", 20: "merged"})


    def test_a_question_that_hangs_is_not_closed(self):
        """work-item-295, check 7: a `gh` that hangs stops after `NEED_TIMEOUT` seconds, and its need is not closed."""
        (self.fake / "gh").write_text("#!/usr/bin/env python3\nimport time\ntime.sleep(30)\n")
        queue = cl.Queue(self.folder, [20])
        queue.needs = {20: [90]}
        queue.root = self.clone
        began = time.monotonic()
        with mock.patch.object(cl, "NEED_TIMEOUT", 0.5):
            queue.ask_due(force=True)
        self.assertLess(time.monotonic() - began, 10)
        self.assertEqual(queue.waits_for(20), [90])
        self.assertIn(90, queue.asked)


class State(Temp):
    def test_the_state_holds_the_needs_and_the_continue_keeps_them(self):
        """work-item-295, check 9."""
        self.set_plan({"22:run": {"wait": True}})

        def stop():
            if self.wait_for(lambda: self.mark("wait-22.json").exists()):
                self.stop_file.write_text("")

        stopper = self.in_thread(stop)
        code, out = self.forms("21:20", "22", "20", more=("--lines", "1"))
        stopper.join()
        self.assertEqual(code, 1, out)
        issues = self.by_number()
        self.assertEqual(issues[21]["needs"], [20])
        self.assertNotIn("needs", issues[22])
        self.assertNotIn("needs", issues[20])
        self.assertEqual(self.states(), {21: "not started", 22: "at run", 20: "not started"})
        self.assertEqual(self.summary_of(out, 3), ["#21: waits for #20", "#22: at run", "#20: not started",
                                                   f"queue: {self.state}"])
        # The continue with the numbers alone keeps the needs.
        self.set_plan({})
        self.step_log.unlink()
        code, out = self.forms("21", "22", "20", more=("--lines", "1"))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.calls(), [(22, "answer"), (22, "verdict"), *all_steps(20, 21)])
        self.assertEqual(self.by_number()[21]["needs"], [20])
        self.assertEqual(self.states(), {21: "merged", 22: "merged", 20: "merged"})
        # A continue with other needs for a number is refused.
        for forms in (("21:22", "22", "20"), ("21", "22:20", "20")):
            with self.subTest(forms=forms):
                before = self.state.read_text()
                code, out = self.forms(*forms, more=("--lines", "1"))
                self.assertEqual(code, 1, out)
                number = forms[0].split(":")[0] if ":" in forms[0] else "22"
                self.assertIn(f"#{number} with the needs", out)
                self.assertIn("#20" if number == "21" else "none", out)
                self.assertEqual(self.state.read_text(), before)
        # A queue.json whose needs are no list of whole numbers.
        for needs in ("20", [20, "21"], [True], None):
            with self.subTest(needs=needs):
                self.write_state([(21, "not started", needs), (20, "not started")])
                before = self.state.read_text()
                code, out = self.forms("21", "20", more=("--lines", "1"))
                self.assertEqual(code, 1, out)
                self.assertIn("holds no state of a list", out)
                self.assertEqual(self.state.read_text(), before)


class Add(Temp):
    def test_an_add_carries_the_needs_of_its_forms(self):
        """work-item-295, check 10."""
        self.set_plan({"20:run": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("started-20-run").exists()):
                return
            seen["add"] = self.add("22:20")
            seen["state"] = self.data()
            seen["20 ended"] = self.mark("ended-20-run").exists()
            self.mark("release-20").write_text("")
            if self.wait_for(lambda: self.mark("started-22-run").exists()):
                seen["at 22"] = self.data()

        watcher = self.in_thread(watch)
        code, out = self.forms("20", more=("--lines", "2"))
        watcher.join()
        self.assertEqual(code, 0, out)
        add = seen["add"]
        self.assertEqual(add.returncode, 0, add.stdout + add.stderr)
        self.assertIn("add: #22: taken by the list of the program", add.stdout)
        self.assertFalse(seen["20 ended"], "the add came while the step of #20 held")
        self.assertEqual(self.by_number(seen["state"])[22]["needs"], [20])
        self.assertEqual(self.by_number(seen["state"])[22]["state"], "not started")
        self.assertIn("at 22", seen, out)
        self.assertEqual(self.by_number(seen["at 22"])[20]["state"], "merged")
        calls = self.calls()
        self.assertEqual(calls, all_steps(20, 22))
        self.assertEqual(self.states(), {20: "merged", 22: "merged"})
        # The add file of an add to a living program holds the needs: a stand-in program that lives, then ends.
        self.reset()
        sleeper = subprocess.Popen(["sleep", "60"])
        self.addCleanup(sleeper.wait)
        self.addCleanup(sleeper.kill)
        self.write_state([(20, "at run"), (21, "not started")], pid=sleeper.pid)
        adding = subprocess.Popen([str(BIN / "charter-local"), "--contract", str(self.contract), "--add", "22:20,21",
                                   "23"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                  env=dict(os.environ))
        adds = self.folder / cl.ADDS_DIR
        self.assertTrue(self.wait_for(lambda: adds.is_dir() and list(adds.glob("*.json"))))
        held = json.loads(next(adds.glob("*.json")).read_text())
        self.assertEqual(held, {"numbers": [22, 23], "needs": {"22": [20, 21]}})
        sleeper.kill()
        sleeper.wait()
        printed, _ = adding.communicate(timeout=120)
        self.assertEqual(adding.returncode, 0, printed)
        self.assertIn("--queue 20 21 22:20,21 23", printed)
        self.assertEqual(self.by_number()[22]["needs"], [20, 21])
        self.assertNotIn("needs", self.by_number()[23])
        # An add to a stopped list writes the need into queue.json and prints the command of the continue.
        self.reset()
        self.write_state([(20, "at run"), (21, "not started", [20])])
        done = self.add("23:20")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn(f"add: #23: written into {self.state}; no program of the list lives", done.stdout)
        command = f"charter-local --contract {self.contract} --root <CLONE> --queue 20 21:20 23:20"
        self.assertIn(command, done.stdout.splitlines()[-1])
        self.assertEqual(self.by_number()[23]["needs"], [20])
        self.assertEqual(self.by_number()[23]["state"], "not started")
        # The printed command continues the list in the rule of the needs.
        args = [str(self.clone) if arg == "<CLONE>" else arg for arg in done.stdout.splitlines()[-1].split()[1:]]
        code, out = self.run_main(*args[2:])
        self.assertEqual(code, 0, out)
        calls = self.calls()
        self.assertLess(calls.index((20, "verdict")), calls.index((21, "run")))
        self.assertLess(calls.index((20, "verdict")), calls.index((23, "run")))
        self.assertEqual(self.states(), {20: "merged", 21: "merged", 23: "merged"})


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-295, check 12."""
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        version_text = versions.pop()
        version = tuple(int(part) for part in version_text.split("."))
        self.assertGreater(version, (0, 5, 12))
        self.assertGreaterEqual(version, VERSION)
        contract = (ROOT / "docs" / "contract.md").read_text()
        start = contract.index("\n### The list of a local run\n")
        end = contract.index("\n### ", start + 1)
        section = " ".join(contract[start:end].split())
        for part in ("`N:D1,D2`", "`lines.on`", "`#N: waits for #D`", "`needs`", "`gh issue view D --json state`",
                     "The needs (version 0.5.13)"):
            self.assertIn(part, section)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        group_b = decisions[decisions.index("## B. Model"):decisions.index("## C. Control")]
        rows = [line for line in group_b.splitlines() if "`N:D1,D2`" in line]
        self.assertEqual(len(rows), 1)
        self.assertIn("`merged`", rows[0])
        help_text = " ".join(subprocess.run([str(BIN / "charter-local"), "--help"], capture_output=True,
                                            text=True).stdout.split())
        self.assertIn("N:D1,D2", help_text)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("a session names the issues that an issue of a list needs", product)


if __name__ == "__main__":
    unittest.main()
