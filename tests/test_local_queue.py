"""Tests of the list of a local run: `charter-local --queue N [N ...]` takes each issue, one at a time in the given
order, through the run, the answers, and the verdict, each a child process; `charter-local --stop`, or a file
`queue.stop` in the folder of the person, ends the step that works and starts no new one. The list runs in the process
of the test with a fake step in the place of `charter-local --issue N`: a script that prints and exits as each case
needs, records each call with the label of the list that its environment holds, and, when a case says so, waits with
a grandchild in its process group. A fake `docker` and a fake `gh` stand on the path and record each call. No
container starts and no network is used. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import built_record  # noqa: E402
import charter_local as cl  # noqa: E402
import test_local_run as lr  # noqa: E402

CONTAINER_ID = "c0ffee1"
PERSON_LINE = "merge: a person merges: the approver of the tier is leader; change request: x; evidence record: y"

# The fake step: the plan of the test, a JSON object of "<issue>:<step>" and a case, gives what it prints, its exit
# code, and whether it waits. Each call is recorded with the label of its environment.
FAKE_STEP = r'''#!/usr/bin/env python3
import json, os, subprocess, sys, time
args = sys.argv[1:]
number = int(args[args.index("--issue") + 1])
step = "answer" if "--answer" in args else "verdict" if "--verdict" in args else "run"
with open(os.environ["FAKE_STEP_LOG"], "a") as log:
    log.write(json.dumps({"issue": number, "step": step, "args": args,
                          "label": os.environ.get("CHARTER_LOCAL_QUEUE")}) + "\n")
default = {"run": {"lines": ["outcome: published"]}, "answer": {"lines": ["decision: closed"]},
           "verdict": {"lines": ["ready", "merge: merged at abc"]}}[step]
case = json.loads(open(os.environ["FAKE_PLAN"]).read()).get(f"{number}:{step}", default)
for line in case.get("lines", []):
    print(line, flush=True)
if case.get("wait"):
    child = subprocess.Popen(["sleep", "120"])
    with open(os.environ["FAKE_WAIT"], "w") as out:
        out.write(json.dumps({"step": os.getpid(), "child": child.pid}))
    time.sleep(120)
if case.get("ends_at_stop"):
    # A real step whose container the stop kills ends by itself, before the poll of the list sees the stop file.
    while not os.path.exists(os.environ["FAKE_STOP"]):
        time.sleep(0.005)
    print("reason: the container ended", flush=True)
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
    code = int(os.environ.get("FAKE_PR_CODE", "0"))
    if code:
        print("no pull requests found", file=sys.stderr)
        sys.exit(code)
    print(json.dumps({"state": os.environ.get("FAKE_PR_STATE", "OPEN")}))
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
    """The folder of a person with a contract file, a clone folder, the fake step, and the fake tools on the path."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()  # the program prints resolved paths; on macOS TMPDIR is a link
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.folder, self.clone, self.fake = self.dir / "person", self.dir / "clone", self.dir / "fake"
        for path in (self.folder, self.clone, self.fake):
            path.mkdir()
        self.contract = self.folder / "charter.toml"
        self.contract.write_text("[person]\nname = \"bob\"\n[isolation]\nkind = \"container\"\n"
                                 "hosts = [\"api.anthropic.com\"]\n")
        built_record.write(self.contract)
        self.state = self.folder / "queue.json"
        self.stop_file = self.folder / "queue.stop"
        self.plan, self.wait = self.dir / "plan.json", self.dir / "wait.json"
        self.step_log, self.docker_log, self.gh_log = self.dir / "step.log", self.dir / "docker.log", self.dir / "gh.log"
        self.set_plan({})
        for name, text in (("step", FAKE_STEP), ("docker", FAKE_DOCKER), ("gh", FAKE_GH)):
            (self.fake / name).write_text(text)
            (self.fake / name).chmod(0o755)
        environ = mock.patch.dict(os.environ, self.env())
        environ.start()
        self.addCleanup(environ.stop)
        for name, value in (("STEP_PROGRAM", [str(self.fake / "step")]), ("POLL_SECONDS", 0.1), ("END_SECONDS", 2.0)):
            patch = mock.patch.object(cl, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def env(self, **extra: str) -> dict:
        return {"PATH": f"{self.fake}:{os.environ['PATH']}", "FAKE_PLAN": str(self.plan), "FAKE_WAIT": str(self.wait),
                "FAKE_STEP_LOG": str(self.step_log), "FAKE_DOCKER_LOG": str(self.docker_log),
                "FAKE_GH_LOG": str(self.gh_log), "FAKE_STOP": str(self.stop_file), **extra}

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

    def calls(self) -> list[tuple[int, str]]:
        return [(c["issue"], c["step"]) for c in self.records(self.step_log)]

    def records(self, log: Path) -> list:
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def states(self) -> dict[int, str]:
        return {each["number"]: each["state"] for each in json.loads(self.state.read_text())["issues"]}

    def reset_logs(self) -> None:
        for log in (self.step_log, self.docker_log, self.gh_log):
            log.unlink(missing_ok=True)


def all_steps(*numbers: int) -> list[tuple[int, str]]:
    return [(n, step) for n in numbers for step in ("run", "answer", "verdict")]


class Order(Temp):
    def test_the_issues_run_one_at_a_time_in_the_given_order(self):
        """work-item-239, check 1."""
        code, out = self.queue(7, 8, 9)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.calls(), all_steps(7, 8, 9))
        lines = out.splitlines()
        self.assertEqual(lines[-4:], ["#7: merged", "#8: merged", "#9: merged", f"queue: {self.state}"])
        self.assertLess(out.index("merge: merged at abc"), out.index("#8: the step run starts"))
        self.assertEqual(self.states(), {7: "merged", 8: "merged", 9: "merged"})
        data = json.loads(self.state.read_text())
        self.assertEqual(data["numbers"], [7, 8, 9])
        self.assertIsNone(data["pid"])
        labels = {call["label"] for call in self.records(self.step_log)}
        self.assertEqual(labels, {data["label"]})
        self.assertTrue(data["label"])
        first = self.records(self.step_log)[0]["args"]
        self.assertEqual(first, ["--contract", str(self.contract), "--root", str(self.clone), "--issue", "7"])
        self.assertEqual([p for p in self.folder.iterdir() if p.name.endswith(".tmp")], [])


class Person(Temp):
    def test_an_issue_stopped_for_a_person_lets_the_next_one_start(self):
        """work-item-239, check 2."""
        self.set_plan({
            "7:run": {"lines": ["outcome: failed check", "reason: the check command failed with the exit code 1: t"],
                      "code": 1},
            "8:answer": {"lines": ["reason: an early line", "decision: no answer",
                                   "reason: no answer: the reviewer of the code is at round 3 of 3"], "code": 3},
            "9:verdict": {"lines": ["ready", PERSON_LINE], "code": 3},
        })
        code, out = self.queue(7, 8, 9)
        self.assertEqual(code, 3, out)
        self.assertEqual(self.calls(), [(7, "run"), (8, "run"), (8, "answer"), (9, "run"), (9, "answer"),
                                        (9, "verdict")])
        self.assertIn("#7: waits for a person: run: reason: the check command failed with the exit code 1: t", out)
        self.assertIn("#8: waits for a person: answer: reason: no answer: the reviewer of the code is at round 3 of 3",
                      out)
        self.assertIn(f"#9: waits for a person: verdict: {PERSON_LINE}", out)
        self.assertEqual(self.states(), {7: "waits for a person", 8: "waits for a person", 9: "waits for a person"})
        self.reset_logs()
        self.set_plan({"5:answer": {"lines": ["no line of a reason"], "code": 1}})
        code, out = self.queue(5)
        self.assertEqual(code, 3, out)
        self.assertIn("#5: waits for a person: answer: exit code 1", out)
        # The real answers end with the line `for the person: ...` and no line `reason: `.
        self.reset_logs()
        self.set_plan({"6:answer": {"lines": ["decision: no answer: round 3 of 3",
                                              "for the person: no answer: round 3 of 3; change request: u; report: r"],
                                    "code": 3}})
        code, out = self.queue(6)
        self.assertEqual(code, 3, out)
        self.assertIn("#6: waits for a person: answer: for the person: no answer: round 3 of 3; change request: u", out)


class Continue(Temp):
    def test_the_same_command_continues_the_list_after_a_stop_or_a_restart(self):
        """work-item-239, check 3."""
        self.set_plan({"8:answer": {"wait": True}})
        stopper = threading.Thread(target=self.stop_when_waiting)
        stopper.start()
        code, out = self.queue(7, 8, 9)
        stopper.join()
        self.assertTrue(self.stopped, "the step did not wait")
        self.assertEqual(code, 1, out)
        self.assertEqual(self.states(), {7: "merged", 8: "at answer", 9: "not started"})
        # Other numbers on a list that is not finished are refused, and the list does not change.
        before = self.state.read_text()
        code, out = self.queue(9, 8, 7)
        self.assertEqual(code, 1, out)
        self.assertIn(str(self.state), out)
        self.assertIn("7 8 9", out)
        self.assertEqual(self.state.read_text(), before)
        # The same command continues: 7 does not run again, 8 starts again at the answers, then 9.
        self.reset_logs()
        self.set_plan({})
        code, out = self.queue(7, 8, 9)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.calls(), [(8, "answer"), (8, "verdict"), *all_steps(9)])
        self.assertIn("is the stop of an earlier list: removed", out)
        self.assertFalse(self.stop_file.exists())
        # A finished list is replaced by a new one.
        self.reset_logs()
        code, out = self.queue(4)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.calls(), all_steps(4))
        self.assertEqual(self.states(), {4: "merged"})
        # An issue `at run`: on with the answers when the change request of run/<N> is open, else for a person.
        self.write_state([(5, "at run")])
        self.reset_logs()
        with mock.patch.dict(os.environ, {"FAKE_PR_CODE": "0"}):
            code, out = self.queue(5)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.calls(), [(5, "answer"), (5, "verdict")])
        self.assertIn(["pr", "view", "run/5", "--json", "state"], self.records(self.gh_log))
        self.write_state([(6, "at run")])
        self.reset_logs()
        with mock.patch.dict(os.environ, {"FAKE_PR_CODE": "1"}):
            code, out = self.queue(6)
        self.assertEqual(code, 3, out)
        self.assertEqual(self.calls(), [])
        self.assertIn("#6: waits for a person: run: the run was stopped before its change request", out)
        # A second program while the process of queue.json lives is refused.
        sleeper = subprocess.Popen(["sleep", "30"])
        self.addCleanup(sleeper.wait)
        self.addCleanup(sleeper.kill)
        self.write_state([(3, "not started")], pid=sleeper.pid)
        self.reset_logs()
        code, out = self.queue(3)
        self.assertEqual(code, 1, out)
        self.assertIn(f"the program {sleeper.pid} holds the list of {self.state}", out)
        self.assertEqual(self.calls(), [])
        sleeper.kill()
        sleeper.wait()
        code, out = self.queue(3)
        self.assertEqual(code, 0, out)
        # A stopped write leaves the old state or the new one, and no temporary file.
        old = self.state.read_text()
        queue = cl.Queue.open(self.folder, [3])
        with mock.patch.object(cl.os, "replace", side_effect=OSError("the computer stopped")):
            with self.assertRaises(OSError):
                queue.set(3, "at answer")
        self.assertEqual(self.state.read_text(), old)
        self.assertEqual(self.states(), {3: "merged"})
        self.assertEqual([p.name for p in self.folder.iterdir() if p.name.endswith(".tmp")], [])
        queue.set(3, "at verdict")
        self.assertEqual(self.states(), {3: "at verdict"})

    def stop_when_waiting(self) -> None:
        for _ in range(300):
            if self.wait.exists():
                self.stop_file.write_text("")
                self.stopped = True
                return
            time.sleep(0.05)
        self.stopped = False

    def write_state(self, issues: list, pid: int | None = None) -> None:
        self.state.write_text(json.dumps({"numbers": [n for n, _ in issues],
                                          "issues": [{"number": n, "state": s, "reason": None} for n, s in issues],
                                          "pid": pid, "label": "the-label"}))


class Stop(Temp):
    def test_one_command_or_one_file_ends_the_agent_and_starts_no_new_one(self):
        """work-item-239, check 4."""
        for by_command in (True, False):
            with self.subTest(by_command=by_command):
                self.state.unlink(missing_ok=True)
                self.stop_file.unlink(missing_ok=True)
                self.wait.unlink(missing_ok=True)
                self.stop_output = None
                self.reset_logs()
                self.set_plan({"8:answer": {"wait": True}})
                stopper = threading.Thread(target=self.stop, args=(by_command,))
                stopper.start()
                code, out = self.queue(7, 8, 9)
                stopper.join()
                self.assertEqual(code, 1, out)
                if by_command:
                    done = self.stop_output
                    self.assertIsNotNone(done, "charter-local --stop did not run")
                    self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                    self.assertIn(f"stop: written: {self.stop_file}", done.stdout)
                    self.assertIn(f"stop: docker kill: {CONTAINER_ID}", done.stdout)
                pids = json.loads(self.wait.read_text())
                self.assertTrue(dead(pids["step"]) and dead(pids["child"]), pids)
                self.assertEqual(self.calls(), [*all_steps(7), (8, "run"), (8, "answer")])
                label = json.loads(self.state.read_text())["label"]
                docker = self.records(self.docker_log)
                self.assertIn(["ps", "--quiet", "--filter", f"label=charter-local-queue={label}"], docker)
                self.assertIn(["kill", CONTAINER_ID], docker)
                self.assertEqual(self.states(), {7: "merged", 8: "at answer", 9: "not started"})
                self.assertEqual(out.splitlines()[-4:], ["#7: merged", "#8: at answer", "#9: not started",
                                                         f"queue: {self.state}"])
                self.assertTrue(self.stop_file.exists())
        # A queue.stop left from before is removed at the next start.
        self.set_plan({})
        code, out = self.queue(7, 8, 9)
        self.assertEqual(code, 0, out)
        self.assertIn(f"queue: {self.stop_file} is the stop of an earlier list: removed", out)
        self.assertFalse(self.stop_file.exists())

    def test_a_ctrl_c_of_the_program_ends_the_step_as_the_stop_does(self):
        """work-item-239, plan step 1: a Ctrl-C of the program does what the stop does."""
        previous = signal.signal(signal.SIGINT, signal.default_int_handler)
        self.addCleanup(signal.signal, signal.SIGINT, previous)
        self.set_plan({"8:answer": {"wait": True}})
        stopper = threading.Thread(target=self.interrupt)
        stopper.start()
        code, out = self.queue(7, 8, 9)
        stopper.join()
        self.assertEqual(code, 1, out)
        pids = json.loads(self.wait.read_text())
        self.assertTrue(dead(pids["step"]) and dead(pids["child"]), pids)
        self.assertIn(["kill", CONTAINER_ID], self.records(self.docker_log))
        self.assertEqual(self.calls(), [*all_steps(7), (8, "run"), (8, "answer")])
        self.assertEqual(self.states(), {7: "merged", 8: "at answer", 9: "not started"})
        self.assertIsNone(json.loads(self.state.read_text())["pid"])

    def test_a_step_that_the_stop_ends_by_itself_stays_at_its_step(self):
        """work-item-239, check 4: a step whose container the stop killed ends with a code of its own before the poll
        sees the stop file; the issue stays at its step and does not wait for a person."""
        self.set_plan({"8:answer": {"ends_at_stop": True, "code": 1}})
        stopper = threading.Thread(target=self.stop_at_answer_of_8)
        stopper.start()
        code, out = self.queue(7, 8, 9)
        stopper.join()
        self.assertEqual(code, 1, out)
        self.assertIn(["kill", CONTAINER_ID], self.records(self.docker_log))
        self.assertEqual(self.calls(), [*all_steps(7), (8, "run"), (8, "answer")])
        self.assertEqual(self.states(), {7: "merged", 8: "at answer", 9: "not started"})
        self.assertEqual(out.splitlines()[-4:], ["#7: merged", "#8: at answer", "#9: not started",
                                                 f"queue: {self.state}"])

    def stop_at_answer_of_8(self) -> None:
        for _ in range(300):
            if (8, "answer") in self.calls():
                break
            time.sleep(0.02)
        self.stop_file.write_text("")

    def interrupt(self) -> None:
        for _ in range(300):
            if self.wait.exists():
                break
            time.sleep(0.05)
        os.kill(os.getpid(), signal.SIGINT)

    def stop(self, by_command: bool) -> None:
        for _ in range(300):
            if self.wait.exists():
                break
            time.sleep(0.05)
        if by_command:
            done = subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--stop"],
                                  capture_output=True, text=True, check=False, env=dict(os.environ))
            self.stop_output = done
        else:
            self.stop_file.write_text("")


class Label(lr.Temp):
    def test_the_containers_of_a_list_carry_its_label(self):
        """work-item-239, check 5."""
        done = self.local(CHARTER_LOCAL_QUEUE="the-label-1")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        under = self.calls(self.docker_log)
        self.assertEqual(len(under), 3)                    # the agent and the two checks
        for args in under:
            self.assertEqual(args[:3], ["run", "--label", "charter-local-queue=the-label-1"])
        self.git("branch", "-D", "run/7")
        self.git("push", "-q", "origin", "--delete", "run/7")
        self.docker_log.unlink()
        done = self.local()
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        outside = self.calls(self.docker_log)
        self.assertFalse([args for args in outside if "--label" in args or any("charter-local-queue" in a for a in args)])
        self.assertEqual(outside, [[args[0], *args[3:]] for args in under])


class Refusal(Temp):
    def test_the_list_refuses_wrong_forms_and_writes_nothing_to_the_tracker(self):
        """work-item-239, check 6."""
        for more, text in ((("--issue", "7"), "--queue is refused with --issue"),
                           (("--review",), "--queue is refused with --review"),
                           (("--answer",), "--queue is refused with --answer"),
                           (("--verdict",), "--queue is refused with --verdict")):
            with self.subTest(more=more):
                code, out = self.queue(7, 8, more=more)
                self.assertEqual(code, 2, out)
                self.assertIn(text, out)
        code, out = self.queue(7, 8, 7)
        self.assertEqual((code, "--queue holds a number twice: 7" in out), (2, True), out)
        for more in (("--queue", "7"), ("--issue", "7")):
            err = io.StringIO()
            with contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
                cl.main(["--contract", str(self.contract), "--stop", *more])
            self.assertIn("--stop is refused with", err.getvalue())
        self.assertFalse(self.state.exists())
        # A refused start of an issue stops the list with exit code 1 and leaves it not started.
        self.set_plan({"8:run": {"lines": ["refused: the work tree of the clone has changes; commit or stash them "
                                           "first:\n M app.py"], "code": 1}})
        code, out = self.queue(7, 8, 9)
        self.assertEqual(code, 1, out)
        self.assertEqual(self.calls(), [*all_steps(7), (8, "run")])
        self.assertEqual(self.states(), {7: "merged", 8: "not started", 9: "not started"})
        self.assertIn("#8: not started", out)
        self.assertIn("the start of #8 was refused", out)
        # The same command continues the list after the cause is gone.
        self.set_plan({"9:answer": {"lines": ["cannot run: the tool is not on the path: docker"], "code": 2}})
        self.reset_logs()
        code, out = self.queue(7, 8, 9)
        self.assertEqual(code, 2, out)
        self.assertEqual(self.calls(), [*all_steps(8), (9, "run"), (9, "answer")])
        self.assertEqual(self.states(), {7: "merged", 8: "merged", 9: "at answer"})
        self.assertIn("#9: at answer", out)
        # No tool: the list cannot run.
        with mock.patch.dict(os.environ, {"PATH": str(self.dir / "nothing")}):
            code, out = self.queue(9)
        self.assertEqual(code, 2, out)
        # Nothing is written to the tracker.
        written = [args for args in self.records(self.gh_log)
                   if args[:2] in (["issue", "edit"], ["issue", "comment"], ["pr", "comment"], ["pr", "edit"])
                   or (args[:1] == ["api"] and args[1:2] != ["user"])]
        self.assertEqual(written, [])
        source = (ROOT / "charter" / "scripts" / "charter_local.py").read_text()
        queue_part = source[source.index("# A list of issues, one at a time"):source.index("def main(")]
        for word in ('"edit"', '"comment"', '"--add-label"', '"--milestone"', '"api"'):
            self.assertNotIn(word, queue_part)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-239, check 7."""
        core = json.loads((ROOT / "charter" / ".claude-plugin" / "plugin.json").read_text())["version"]
        practices = json.loads((ROOT / "charter-practices" / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertEqual(core, practices)
        self.assertGreater(tuple(int(part) for part in core.split(".")), (0, 3, 67))
        product = (ROOT / "docs" / "product.md").read_text()
        for word in ("`--queue`", "`--stop`"):
            self.assertIn(word, product)
        contract = (ROOT / "docs" / "contract.md").read_text()
        for word in ("`--queue`", "`--stop`", "`queue.json`", "`queue.stop`"):
            self.assertIn(word, contract)
        decisions = " ".join((ROOT / "docs" / "decisions.md").read_text().split())
        rows = [line for line in decisions.split("| B") if "list of a local run" in line and "queue.stop" in line]
        self.assertTrue(rows)
        doc = cl.__doc__
        self.assertIn("--queue", doc)
        self.assertIn("--stop", doc)


if __name__ == "__main__":
    unittest.main()
