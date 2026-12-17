"""Tests of the way back of the merge line of a local run: with the flags `lines.on` and `lines.merge_line` of the
contract of a person, a merge part (`charter-local --verdict --part merge`) that ends with a conflict of the newest
main branch or with a failed check on the merged commit ends with the exit code 4, and the list gives the issue the
state `back to build`; a free build line takes it before an issue that is not started, through the steps `review`
(the test of the main branch with its turn, and the review of the new head commit), `answer`, and `verdict` (the
decision), and the issue is `ready` again, two times back at most. The list runs in the process of the test with the
fake step, the fake `gh`, and the fake `docker` of `tests/test_merge_line_of_a_local_run.py` and
`tests/test_lines_of_a_local_run.py`; the fake step here knows the step `review`, a stand-in of the turn on the main
branch that writes the entry of a turn of the measure, and its plan gives a step one case or a list of cases, one for
each call. The real parts of the verdict run in the world of `tests/test_local_verdict.py`. No container starts and no
network is used. The tests wait for files that the fake steps write, not for a time. Intent: work-item-305. Run:
python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import os
import signal
import subprocess
import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_local as cl  # noqa: E402
import test_lines_of_a_local_run as tl  # noqa: E402
import test_local_verdict as tv  # noqa: E402
import test_merge_line_of_a_local_run as tm  # noqa: E402

VERSION = (0, 5, 17)
FLAGS = tm.FLAGS
TWO, ONE = ("--lines", "2"), ("--lines", "1")
BACK_PREFIX = "merge: back to build: "
HASH = tm.HASH


def conflict(number: int) -> dict:
    """The end of a merge part with a conflict, as the merge part prints it, with the exit code 4."""
    return {"code": 4, "lines": [f"{BACK_PREFIX}the main branch main conflicts with the head commit h{number}: "
                                 f"CONFLICT (content): Merge conflict in app.py; change request: u; evidence record: e"]}


def failed_check(number: int) -> dict:
    return {"code": 4, "lines": [f"{BACK_PREFIX}a check failed on the merge commit m{number}: python3 -m unittest; "
                                 f"change request: u; evidence record: e"]}


# The fake step of the way back: the fake step of the merge line, with the step `review` (`--review`), and a plan whose
# value for "<issue>:<step>" is one case or a list of cases, the case of each call in its order (the last one again
# after the end). The step `review` writes the entry of a turn on the main branch of the measure, as the turn of the
# review step does. Each call writes `started-<issue>-<step>` and `started-<issue>-<step>-<call>`.
FAKE_STEP = tm.FAKE_STEP.replace(
    '''if "--answer" in args:
    step = "answer"''', '''if "--review" in args:
    step = "review"
elif "--answer" in args:
    step = "answer"''').replace(
    '''default = {"run": ["outcome: published"], "answer": ["decision: closed"],''',
    '''default = {"run": ["outcome: published"], "answer": ["decision: closed"],
           "review": ["main branch: one turn of the agent on the merge", "review: written"],''').replace(
    '''case = json.loads(open(os.environ["FAKE_PLAN"]).read()).get(f"{number}:{step}", {})''',
    '''case = json.loads(open(os.environ["FAKE_PLAN"]).read()).get(f"{number}:{step}", {})
counter = os.path.join(marks, f"count-{number}-{step}")
call = int(open(counter).read()) + 1 if os.path.exists(counter) else 1
open(counter, "w").write(str(call))
open(os.path.join(marks, f"started-{number}-{step}-{call}"), "w").write("")
if isinstance(case, list):
    case = case[min(call, len(case)) - 1] if case else {}
if step == "review" and entries and case.get("code", 0) in (0, 3):
    with open(entries, "a") as out:
        out.write(json.dumps({"kind": "main branch", "start": now()}) + "\\n")''')
assert FAKE_STEP.count("counter") > 1 and '"review"' in FAKE_STEP


class Temp(tm.Temp):
    """The world of the merge line, with the fake step of the way back."""

    def setUp(self):
        super().setUp()
        (self.fake / "step").write_text(FAKE_STEP)

    def release_all(self) -> None:
        super().release_all()
        for number in range(1, 100):
            self.mark(f"release-{number}-review").write_text("")

    def issue(self, number: int) -> dict:
        return {each["number"]: each for each in self.data()["issues"]}[number]

    def of(self, number: int) -> list[str]:
        """The steps of one issue, in the order of their calls. work-item-306: the step of a group of the merge line
        that holds the issue is its step `merge`, unless the merge part of the issue alone follows it."""
        found = [("merge" if c["step"] == "group" else c["step"], c["step"] == "group") for c in self.steps()
                 if (number in c["group"] if c["step"] == "group" else c["issue"] == number)]
        return [step for i, (step, group) in enumerate(found)
                if not (group and i + 1 < len(found) and found[i + 1] == ("merge", False))]

    def merged_order(self) -> list[int]:
        """The issues in the order of their merges by the fake `gh`."""
        return [each["number"] for each in self.merges() if each["event"] == "start"]

    def last_ready(self) -> dict[int, str]:
        """The end of the last decision of each issue that ended with 0, by the measure."""
        found = {}
        for issue in self.measure()["issues"]:
            ends = [s["end"] for s in issue["steps"] if s["step"] == "verdict" and s["code"] == 0]
            if ends:
                found[issue["number"]] = ends[-1]
        return found


class Back(Temp):
    def back_and_ready(self, case: dict, word: str) -> None:
        self.set_plan({"10:merge": [case, {}], "gh_hold": [11]})

        def watch():
            # #11 merges only when #12 is ready, so the merge line holds a ready issue while #10 goes back.
            if not self.wait_for(lambda: self.state.exists() and self.states().get(12) in ("ready", "at merge")):
                return
            self.mark("release-merge-11").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, 12, more=ONE)
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.states(), {10: "merged", 11: "merged", 12: "merged"})
        # The first merge of #10 merged nothing: one merge of the fake `gh` for #10, after its way back.
        self.assertEqual(self.merged_order().count(10), 1)
        self.assertEqual(self.of(10), ["run", "answer", "verdict", "merge", "review", "answer", "verdict", "merge"])
        lines = [line for line in out.splitlines() if line.startswith("#10: back to build: ")]
        self.assertEqual(len(lines), 1, out)
        self.assertIn(f"verdict: {BACK_PREFIX}", lines[0])
        self.assertIn(word, lines[0])
        self.assertFalse([line for line in tl.summary_lines(out) if ": waits for a person" in line], out)
        self.assertEqual(self.issue(10).get("times_back"), 1)
        # The merge line takes the ready issues in the order of their last decision: #10 at the end of the order.
        ready = self.last_ready()
        self.assertEqual(self.merged_order(), sorted(ready, key=lambda n: tm.moment(ready[n])))
        self.assertLess(tm.moment(ready[11]), tm.moment(ready[10]), "#11 was ready before the second decision of #10")
        self.assertLess(self.merged_order().index(11), self.merged_order().index(10))

    def test_a_conflict_goes_back_to_a_build_line_and_comes_back_ready(self):
        """work-item-305, check 1."""
        self.back_and_ready(conflict(10), "conflicts with the head commit h10")

    def test_a_failed_check_goes_back_to_a_build_line_and_comes_back_ready(self):
        """work-item-305, check 2."""
        self.back_and_ready(failed_check(10), "a check failed on the merge commit m10: python3 -m unittest")

    def test_the_merge_line_goes_on_while_a_build_line_works_on_the_way_back(self):
        """work-item-305, check 3."""
        self.set_plan({"10:merge": [conflict(10), {}], "10:review": {"hold": True}, "11:answer": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("started-10-review").exists()):
                return
            self.mark("release-11-answer").write_text("")
            if not self.wait_for(lambda: self.states().get(11) == "merged"):
                return
            seen["review ended"] = self.mark("ended-10-review").exists()
            seen["states"] = self.states()
            self.mark("release-10-review").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, more=TWO)
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("states", seen, out)
        self.assertFalse(seen["review ended"], "the merge of #11 ended while the way back of #10 ran")
        self.assertEqual(seen["states"], {10: "at review", 11: "merged"})
        start_11 = [each for each in self.merges() if each["event"] == "start" and each["number"] == 11][0]
        review_10 = [c for c in self.steps() if (c["issue"], c["step"]) == (10, "review")][0]
        self.assertLess(tm.moment(review_10["start"]), tm.moment(start_11["time"]))
        self.assertEqual(self.states(), {10: "merged", 11: "merged"})


class Order(Temp):
    def test_a_free_build_line_takes_an_issue_back_to_build_first(self):
        """work-item-305, check 4."""
        self.set_plan({"10:merge": [conflict(10), {}], "11:run": {"hold": True}})

        def watch():
            if not self.wait_for(lambda: self.state.exists() and self.states().get(10) == "back to build"):
                return
            self.mark("release-11-run").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, 12, more=ONE)
        watcher.join()
        self.assertEqual(code, 0, out)
        calls = self.calls()
        self.assertLess(calls.index((10, "review")), calls.index((12, "run")), calls)
        self.assertEqual(self.states(), {10: "merged", 11: "merged", 12: "merged"})

    def test_the_way_back_answers_findings_and_waits_as_today(self):
        """work-item-305, check 5."""
        turn = "merge: a person merges: the main branch main conflicts with the head commit h11: app.py"
        self.set_plan({"10:merge": [conflict(10), {}],
                       "10:answer": [{}, {"lines": ["answer: round 1 of the review: 1 finding", "decision: closed"]}],
                       "11:merge": conflict(11), "11:review": {"code": 3, "lines": ["main branch: the turn failed",
                                                                                    turn]},
                       "12:merge": conflict(12),
                       "12:verdict": [{}, {"code": 1, "lines": ["not ready", "reason: a check fails"]}]})
        code, out = self.queue(10, 11, 12, more=TWO)
        self.assertEqual(code, 3, out)
        self.assertEqual(self.states(), {10: "merged", 11: "waits for a person", 12: "waits for a person"})
        self.assertEqual(self.of(10), ["run", "answer", "verdict", "merge", "review", "answer", "verdict", "merge"])
        self.assertEqual(self.of(11), ["run", "answer", "verdict", "merge", "review"])
        self.assertEqual(self.of(12), ["run", "answer", "verdict", "merge", "review", "answer", "verdict"])
        self.assertEqual(self.issue(11)["reason"], f"review: {turn}")
        self.assertEqual(self.issue(12)["reason"], "verdict: reason: a check fails")
        self.assertIn(f"#11: waits for a person: review: {turn}", out)


class Limit(Temp):
    def test_the_third_time_waits_for_a_person_with_the_count(self):
        """work-item-305, check 6."""
        self.set_plan({"10:merge": conflict(10)})
        code, out = self.queue(10, 11, more=TWO)
        self.assertEqual(code, 3, out)
        self.assertEqual(self.states(), {10: "waits for a person", 11: "merged"})
        self.assertEqual(self.of(10).count("merge"), 3)
        self.assertEqual(self.of(10).count("review"), 2)
        issue = self.issue(10)
        self.assertEqual(issue["times_back"], 2)
        self.assertTrue(issue["reason"].startswith(f"back to build 3 times: verdict: {BACK_PREFIX}"), issue["reason"])
        self.assertIn("conflicts with the head commit h10", issue["reason"])
        self.assertEqual(len([line for line in out.splitlines() if line.startswith("#10: back to build: ")]), 2)
        self.assertIn("#10: waits for a person: back to build 3 times: ", out)
        self.assertEqual(cl.BACK_LIMIT, 2, "the limit is a constant of the program")

    def test_a_refusal_of_the_code_host_waits_as_today(self):
        """work-item-305, check 7."""
        # In a list: a merge step that ends with 1, the end of today, and a refusal of the fake `gh`.
        for case in ("refused", "gh"):
            with self.subTest(list=case):
                self.reset()
                person = "merge: a person merges: the code host refused the merge at h10: a rule of the branch"
                self.set_plan({"10:merge": {"code": 1, "lines": [person]}} if case == "refused"
                              else {"gh_refuse": [10]})
                code, out = self.queue(10, 11, more=ONE)
                self.assertEqual(code, 3, out)
                self.assertEqual(self.states(), {10: "waits for a person", 11: "merged"})
                issue = self.issue(10)
                self.assertNotIn("times_back", issue)
                self.assertTrue(issue["reason"].startswith("verdict: merge: a person merges: "), issue["reason"])
                self.assertNotIn("review", self.of(10))
                self.assertNotIn("back to build", out)
        # The real merge part: a refused push, a rule of the branch, and a closed change request end as today.
        world = RealParts()
        world.setUp()
        try:
            world.refusals(self)
        finally:
            world.doCleanups()


class RealParts(tv.Temp):
    """The real parts of the verdict, with both flags on, in the world of the verdict of a local run."""

    def setUp(self):
        super().setUp()
        self.contract.write_text(self.contract.read_text() + FLAGS)

    def decided(self) -> None:
        self.agent_tier()
        self.write_report(self.head, "none")
        result = self.verdict("--part", "decision")
        assert result.returncode == 0, result.stdout + result.stderr

    def refusals(self, test: unittest.TestCase) -> None:
        for case in ("push", "rule", "closed"):
            with test.subTest(part=case):
                self.doCleanups()
                self.setUp()
                self.decided()
                extra: dict = {}
                if case == "push":
                    self.move_main()
                    hook = self.origin / "hooks" / "pre-receive"
                    hook.write_text("#!/bin/sh\necho refused by a rule >&2\nexit 1\n")
                    hook.chmod(0o755)
                elif case == "rule":
                    extra = {"FAKE_MERGE_CODE": "1"}
                else:
                    extra = {"FAKE_PR_STATE": "CLOSED"}
                result = self.verdict("--part", "merge", **extra)
                out = result.stdout + result.stderr
                test.assertEqual(result.returncode, 1, out)
                test.assertNotIn("back to build", out)
                test.assertEqual(self.origin_head(), self.head, "nothing pushed")
                if case == "push":
                    test.assertIn(f"{tv.PERSON_PREFIX}the push of the merge commit", out)
                elif case == "rule":
                    test.assertIn(f"{tv.PERSON_PREFIX}the code host refused the merge at {self.head}", out)


class Stop(Temp):
    def stopped(self, case: str) -> tuple[int, str]:
        """A list of #10 and #11 on one build line, stopped while #10 is at the step `review` of its way back and #11
        is `back to build`."""
        self.set_plan({"10:merge": [conflict(10), {}], "11:merge": [conflict(11), {}], "10:review": {"hold": True},
                       "11:run": {"hold": True}})
        seen: dict = {}

        def stop():
            if not self.wait_for(lambda: self.state.exists() and self.states().get(10) == "back to build"):
                return
            self.mark("release-11-run").write_text("")
            if not self.wait_for(lambda: self.states() == {10: "at review", 11: "back to build"}
                                 and self.mark("started-10-review").exists()):
                return
            seen["pid"] = int(self.mark("started-10-review").read_text())
            if case == "file":
                self.stop_file.write_text("")
            else:
                os.kill(os.getpid(), signal.SIGINT if case == "sigint" else signal.SIGTERM)

        def stopper_run():
            stop()
            if "pid" not in seen:
                self.release_all()

        stopper = threading.Thread(target=stopper_run)
        stopper.start()
        code, out = self.queue(10, 11, more=ONE)
        stopper.join()
        self.assertIn("pid", seen, out)
        self.assertTrue(tl.dead(seen["pid"]), "the step of the way back ended")
        return code, out

    def test_the_continue_gives_an_issue_back_to_build_to_a_build_line(self):
        """work-item-305, check 8."""
        for case in ("file", "sigterm", "sigint"):
            with self.subTest(case=case):
                self.reset()
                code, out = self.stopped(case)
                self.assertEqual(code, 1, out)
                self.assertFalse(self.mark("ended-10-review").exists())
                self.assertEqual(self.states(), {10: "at review", 11: "back to build"})
                summary = tl.summary_lines(out)
                self.assertEqual(summary[-3][:len("#10: at review")], "#10: at review")
                self.assertTrue(summary[-2].startswith(f"#11: back to build: verdict: {BACK_PREFIX}"), summary)
                self.assertEqual({n: self.issue(n).get("times_back") for n in (10, 11)}, {10: 1, 11: 1})
                self.assertEqual(self.copies(), [])
                # The continue, with the same command: both to a build line, with their counts kept.
                self.set_plan({"10:merge": [conflict(10), {}], "11:merge": [conflict(11), {}]})
                self.step_log.unlink()
                code, out = self.queue(10, 11, more=ONE)
                self.assertEqual(code, 0, out)
                self.assertEqual(self.states(), {10: "merged", 11: "merged"})
                self.assertEqual(self.of(10), ["review", "answer", "verdict", "merge"])
                self.assertEqual(self.of(11), ["review", "answer", "verdict", "merge"])
                self.assertEqual({n: self.issue(n).get("times_back") for n in (10, 11)}, {10: 1, 11: 1})

    def test_a_queue_with_no_count_reads_as_today(self):
        """work-item-305, check 9."""
        self.heads.write_text(json.dumps({}))
        evidence = self.folder / cl.EVIDENCE_DIR
        evidence.mkdir()
        (evidence / "20261217T000000000000Z-issue-10.json").write_text(
            json.dumps({"merge_outcome": "handed to the merge line", "head_commit": "h10"}))
        self.state.write_text(json.dumps({
            "numbers": [10, 11, 12],
            "issues": [{"number": 10, "state": "ready", "reason": None, "ready_at": "2026-12-17T00:00:00+00:00"},
                       {"number": 11, "state": "at answer", "reason": None},
                       {"number": 12, "state": "not started", "reason": None}],
            "pid": None, "label": "20261217T000000Z-1"}))
        code, out = self.queue(10, 11, 12, more=TWO)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.states(), {10: "merged", 11: "merged", 12: "merged"})
        self.assertEqual(self.of(10), ["merge"])
        self.assertEqual(self.of(11), ["answer", "verdict", "merge"])
        self.assertEqual(self.of(12), ["run", "answer", "verdict", "merge"])
        self.assertFalse([each for each in self.data()["issues"] if "times_back" in each])
        self.assertNotIn("back to build", out)


class End(Temp):
    def test_the_list_ends_after_the_way_back_and_a_need_waits_for_the_merge(self):
        """work-item-305, check 10."""
        self.set_plan({"10:merge": [conflict(10), {}], "10:review": {"hold": True}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("started-10-review").exists()):
                return
            seen["review"] = (self.states(), self.mark("started-11-run").exists())
            self.mark("release-10-review").write_text("")
            if not self.wait_for(lambda: self.states().get(10) in ("ready", "at merge", "merged")):
                return
            seen["ready"] = self.states()

        watcher = self.in_thread(watch)
        code, out = self.queue("10", "11:10", more=TWO)
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("ready", seen, out)
        self.assertEqual((seen["review"][0][10], seen["review"][0][11], seen["review"][1]),
                         ("at review", "not started", False))
        self.assertEqual(self.states(), {10: "merged", 11: "merged"})
        end_of_10 = [each for each in self.merges() if each["event"] == "end" and each["number"] == 10][0]
        run_of_11 = [each for each in self.steps() if (each["issue"], each["step"]) == (11, "run")][0]
        self.assertLess(tm.moment(end_of_10["time"]), tm.moment(run_of_11["start"]))
        last_end = max(match.start() for match in tm.MERGE_END.finditer(out))
        self.assertLess(last_end, out.rindex("#10: merged"))
        # An issue that goes back at the limit waits for a person; the issue that needs it never starts.
        self.reset()
        self.set_plan({"10:merge": conflict(10)})
        code, out = self.queue("10", "11:10", more=TWO)
        self.assertEqual(code, 3, out)
        self.assertEqual(self.states(), {10: "waits for a person", 11: "not started"})
        self.assertIn("#11: waits for #10", out)
        self.assertNotIn((11, "run"), self.calls())


class Measure(Temp):
    def test_the_measure_counts_the_way_back(self):
        """work-item-305, check 11."""
        self.set_plan({"10:merge": [conflict(10), {}]})
        code, out = self.queue(10, more=ONE)
        self.assertEqual(code, 0, out)
        issue = {each["number"]: each for each in self.measure()["issues"]}[10]
        steps = issue["steps"]
        self.assertEqual([each["step"] for each in steps],
                         ["run", "answer", "verdict", "merge", "review", "answer", "verdict", "merge"])
        self.assertEqual([each["line"] for each in steps], [1, 1, 1, "merge", 1, 1, 1, "merge"])
        self.assertEqual(steps[4]["main_turns"], 1, "the turn on the main branch of the way back")
        self.assertEqual(issue["main_turns"], 1)
        self.assertEqual(issue["times_back"], 1)
        self.assertEqual(issue["ready"], steps[2]["end"], "ready: the first decision that passed")
        self.assertIsNone(steps[3]["merged"])
        self.assertEqual(issue["merged"], steps[7]["merged"])
        self.assertLess(tm.moment(steps[6]["end"]), tm.moment(issue["merged"]))
        self.assertAlmostEqual(issue["ready_to_merged_seconds"],
                               (tm.moment(issue["merged"]) - tm.moment(issue["ready"])).total_seconds(), delta=0.001)
        lines = [line for line in out.splitlines() if line.startswith("measure: #10: ")]
        self.assertEqual(len(lines), 1, out)
        self.assertIn("turns on the main branch 1;", lines[0])
        self.assertTrue(lines[0].endswith("; times back 1"), lines[0])


class Alone(RealParts):
    def test_the_verdict_outside_a_list_works_as_today(self):
        """work-item-305, check 12."""
        for case in ("conflict", "check"):
            with self.subTest(case=case):
                ends = {}
                for kind in ("today", "decision", "merge"):
                    self.doCleanups()
                    self.setUp()
                    extra = {"FAKE_FAIL_MERGE": "1"} if case == "check" else {}
                    if kind == "merge":
                        self.decided()
                    else:
                        self.agent_tier()
                        self.write_report(self.head, "none")
                    if case == "conflict":
                        self.move_main("app.py", "print('other')\n")
                    else:
                        self.move_main()
                    args = {"today": (), "decision": ("--part", "decision"), "merge": ("--part", "merge")}[kind]
                    result = self.verdict(*args, **extra)
                    out = result.stdout + result.stderr
                    ends[kind] = (result.returncode, out)
                    self.assertEqual(self.origin_head(), self.head, "nothing merged, nothing pushed")
                    self.assertEqual(self.merges(), [])
                    self.assert_back()
                code, out = ends["today"]
                self.assertEqual(code, 1, out)
                self.assertNotIn("back to build", out)
                today = [line for line in out.splitlines() if line.startswith(tv.PERSON_PREFIX)]
                self.assertEqual(len(today), 1, out)
                code, out = ends["decision"]
                self.assertEqual(code, 0, out)
                self.assertIn("verdict: ready: the merge line merges", out)
                self.assertNotIn("back to build", out)
                code, out = ends["merge"]
                self.assertEqual(code, cl.BACK_TO_BUILD, out)
                self.assertEqual(code, 4)
                back = [line for line in out.splitlines() if line.startswith(BACK_PREFIX)]
                self.assertEqual(len(back), 1, out)
                self.assertNotIn(tv.PERSON_PREFIX, out)
                cause = HASH.sub("H", back[0][len(BACK_PREFIX):].split("; change request: ")[0])
                self.assertEqual(cause, HASH.sub("H", today[0][len(tv.PERSON_PREFIX):].split("; change request: ")[0]))

    def test_the_merge_part_with_the_flag_off_ends_as_today(self):
        """work-item-305, the scope: with the flag of the merge line off, the merge part run by hand on a conflict
        ends with the exit code 1 and the line `merge: a person merges: ...`, as before."""
        self.decided()
        self.move_main("app.py", "print('other')\n")
        self.contract.write_text(self.contract.read_text().replace(FLAGS, ""))
        result = self.verdict("--part", "merge")
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 1, out)
        self.assertNotIn("back to build", out)
        self.assertIn(tv.PERSON_PREFIX, out)
        self.assertEqual(self.origin_head(), self.head, "nothing merged, nothing pushed")


class Off(Temp):
    def run_list(self, lines: str, more: tuple) -> dict:
        self.reset()
        self.write_contract(lines)
        person = "merge: a person merges: the main branch main conflicts with the head commit h10: app.py"
        self.set_plan({"10:verdict": {"code": 1, "lines": ["ready", person]}})
        code, out = self.queue(10, 11, more=more)
        data = self.data()
        normal = tm.Off.normal
        return {"code": code,
                "out": sorted(normal(self, line) for line in out.splitlines() if not line.startswith("measure: ")),
                "gh": sorted(json.dumps(each["args"]) for each in self.records(self.gh_log)),
                "steps": sorted((c["issue"], c["step"], c["part"]) for c in self.steps()),
                "queue": normal(self, json.dumps({key: value for key, value in data.items()
                                                  if key not in ("copy_seconds",)}, sort_keys=True)),
                "states": self.states(), "reason": {each["number"]: each["reason"] for each in data["issues"]}}

    def test_with_the_flag_off_nothing_goes_back(self):
        """work-item-305, check 13."""
        person = "merge: a person merges: the main branch main conflicts with the head commit h10: app.py"
        for flag_off, more in ((("\n[lines]\non = true\n", "\n[lines]\non = true\nmerge_line = false\n"), TWO),
                               (("", "\n[lines]\non = false\nmerge_line = true\n"), ())):
            runs = [self.run_list(lines, more) for lines in flag_off]
            for each in runs:
                with self.subTest(lines=flag_off, run=runs.index(each)):
                    self.assertEqual(each["code"], 3, each["out"])
                    self.assertEqual(each["states"], {10: "waits for a person", 11: "merged"})
                    self.assertEqual(each["reason"][10], f"verdict: {person}")
                    self.assertEqual(each["steps"], sorted((n, s, None) for n in (10, 11)
                                                           for s in ("run", "answer", "verdict")))
                    self.assertNotIn("times_back", each["queue"])
                    self.assertNotIn("back to build", each["queue"])
                    self.assertNotIn("back to build", " ".join(each["out"]))
                    for key in ("out", "gh", "steps", "queue"):
                        self.assertEqual(each[key], runs[0][key], key)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-305, check 14."""
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        version = tuple(int(part) for part in versions.pop().split("."))
        self.assertGreater(version, (0, 5, 16))
        self.assertGreaterEqual(version, VERSION)
        contract = (ROOT / "docs" / "contract.md").read_text()
        start = contract.index("\n### The list of a local run\n")
        end = contract.index("\n### ", start + 1)
        section = " ".join(contract[start:end].split())
        merge_line = section[section.index("The merge line (version 0.5.16)"):]
        for part in ("`back to build`", "two times at most", "(version 0.5.17)", "`times_back`",
                     "`back to build 3 times: <reason>`"):
            self.assertIn(part, merge_line)
        verdict = " ".join(contract[contract.index("The two parts of the verdict, for the merge line"):].split())
        self.assertIn("exit code 4", verdict[:3000])
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        group_b = decisions[decisions.index("## B. Model"):decisions.index("## C. Control")]
        rows = [line for line in group_b.splitlines() if "back to build" in line and "merge line" in line]
        self.assertEqual(len(rows), 1)
        self.assertIn("19 of 56", rows[0])
        help_text = " ".join(subprocess.run([str(BIN / "charter-local"), "--help"], capture_output=True,
                                            text=True).stdout.split())
        self.assertIn("back to build", help_text)
        self.assertIn("Two times back at most", help_text)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("goes back to a build line", product)


if __name__ == "__main__":
    unittest.main()
