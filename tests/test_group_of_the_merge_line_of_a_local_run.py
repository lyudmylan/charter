"""Tests of the group of the merge line of a local run: with the flags `lines.on` and `lines.merge_line` of the contract
of a person, the merge line of `charter-local --queue` takes each issue that is `ready` at the moment it is free as one
group, in the order in which they became ready; a group of one is the merge part of today, and a group of two or more
runs one step, `charter-local --verdict --part merge --group N N ...`, which tests the change requests as one on the
newest main branch with one run of the check commands, and merges each at its head commit.

The lists run in the process of the test with the fake step, the fake `gh`, and the fake `docker` of
`tests/test_merge_line_of_a_local_run.py` and `tests/test_lines_of_a_local_run.py`; the fake step there knows the step
of the group. The real step of the group runs in a world after `tests/test_local_verdict.py`: a bare origin with the
branches `run/10`, `run/11`, and `run/12`, the folder of a person with both flags on, evidence records that hand each
head commit to the merge line, the fake `docker` of the verdict, which also fails a check when the work tree holds the
file of FAKE_FAIL_FILE, and a fake `gh` that answers for each branch and merges on the bare origin as the code host
does: a merge commit of the head commit into `main`. No container starts and no network is used. The tests wait for
files that the fake steps write, not for a time. Intent: work-item-306. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import io
import json
import os
import re
import signal
import subprocess
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_local as cl  # noqa: E402
import test_lines_of_a_local_run as tl  # noqa: E402
import test_local_verdict as tv  # noqa: E402
import test_merge_line_of_a_local_run as tm  # noqa: E402

VERSION = (0, 5, 18)
FLAGS = tm.FLAGS
HASH = tm.HASH
GROUP_START = re.compile(r"^merge line: the group ((?:#\d+ ?)+): the test starts: (\S+)$", re.MULTILINE)
GROUP_END = re.compile(r"^merge line: the group ((?:#\d+ ?)+): the test ends with the exit code (-?\d+): (\S+)$",
                       re.MULTILINE)
STAMP = "20261217T000000000000Z"

# The fake gh of the real step of the group. `pr view run/<N>` gives the change request N open, on `main`, with the
# head commit of `run/<N>` of the origin; `pr view N --json headRefOid,mergeable` gives that head commit, `MERGEABLE`.
# `pr merge N --merge --match-head-commit H` refuses a head commit that is not `run/<N>` of the origin; with
# FAKE_STRICT, it refuses a branch whose head commit does not hold `main` of the origin, with the text of the code
# host for a branch that is not up to date; else it merges as the code host does, a merge commit of H into `main` of
# the origin, and with FAKE_OUTSIDE=N, after the merge of N, one commit of another change on `main`. Each call goes into
# FAKE_GH_LOG, and each merge with the tip of `main` after it into FAKE_MERGES.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, shutil, subprocess, sys, tempfile
args = sys.argv[1:]
origin = os.environ["FAKE_ORIGIN"]
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")

def rev(ref):
    return subprocess.run(["git", "-C", origin, "rev-parse", ref], capture_output=True, text=True).stdout.strip()

def run(work, *more):
    subprocess.run(["git", "-C", work, "-c", "user.name=host", "-c", "user.email=host@example.invalid", *more],
                   check=True, capture_output=True)

if args[:2] == ["api", "user"]:
    print("bob")
elif args[:2] == ["pr", "view"] and "mergeable" in " ".join(args):
    print(json.dumps({"headRefOid": rev("refs/heads/run/" + args[2]), "mergeable": "MERGEABLE"}))
elif args[:2] == ["pr", "view"]:
    n = args[2].split("/")[-1]
    print(json.dumps({"number": int(n), "state": "OPEN", "url": "https://github.com/bob/app/pull/" + n,
                      "headRefOid": rev("refs/heads/run/" + n), "baseRefName": "main", "title": "t", "body": "b"}))
elif args[:2] == ["pr", "merge"]:
    n = args[2]
    head = args[args.index("--match-head-commit") + 1]
    if head != rev("refs/heads/run/" + n):
        print("the head branch was modified", file=sys.stderr)
        sys.exit(1)
    main = rev("refs/heads/main")
    if os.environ.get("FAKE_STRICT") and subprocess.run(
            ["git", "-C", origin, "merge-base", "--is-ancestor", main, head]).returncode != 0:
        print("X Pull request #%s is not mergeable: the head branch is not up to date with the base branch." % n,
              file=sys.stderr)
        sys.exit(1)
    work = tempfile.mkdtemp()
    try:
        subprocess.run(["git", "clone", "-q", "-b", "main", origin, work + "/w"], check=True, capture_output=True)
        run(work + "/w", "fetch", "-q", "origin", "refs/heads/run/" + n)
        run(work + "/w", "merge", "-q", "--no-ff", "--no-edit", "-m", "Merge pull request #" + n, head)
        if os.environ.get("FAKE_OUTSIDE") == n:
            with open(work + "/w/README.md", "a") as out:
                out.write("Another change.\n")
            run(work + "/w", "commit", "-q", "-am", "another change")
        run(work + "/w", "push", "-q", "origin", "HEAD:main")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    with open(os.environ["FAKE_MERGES"], "a") as log:
        log.write(json.dumps({"number": int(n), "head": head, "main": rev("refs/heads/main")}) + "\n")
else:
    sys.exit(3)
'''

FAKE_DOCKER = tv.FAKE_DOCKER.replace(
    '''if (fail and fail in command)''',
    '''file = os.environ.get("FAKE_FAIL_FILE")
if (file and os.path.exists(os.path.join(source, file))) or (fail and fail in command)''')
assert "FAKE_FAIL_FILE" in FAKE_DOCKER
# With FAKE_PRINT, each check prints its text first, as the output of the code of a change request.
FAKE_DOCKER = FAKE_DOCKER.replace(
    '''fail = os.environ.get("FAKE_FAIL")''',
    '''if os.environ.get("FAKE_PRINT"):
    print(os.environ["FAKE_PRINT"])
fail = os.environ.get("FAKE_FAIL")''')
assert "FAKE_PRINT" in FAKE_DOCKER


class Real(tv.Temp):
    """The world of the verdict with the branches `run/10`, `run/11`, and `run/12`, each a change of a file of its own
    (with `clash`, `run/11` changes the line of `app.py` that `run/10` changes), both flags on, and an evidence record
    that hands each head commit to the merge line."""

    clash = False

    def setUp(self):
        super().setUp()
        self.contract.write_text(self.contract.read_text() + FLAGS)
        self.merges_log = self.dir / "merges.log"
        (self.fake / "gh").write_text(FAKE_GH)
        (self.fake / "docker").write_text(FAKE_DOCKER)
        self.heads = {}
        for number in (10, 11, 12):
            self.git("checkout", "-q", "-b", f"run/{number}", "main")
            if self.clash and number in (10, 11):
                (self.clone / "app.py").write_text(f"print('change {number}')\n")
            else:
                (self.clone / f"f{number}.txt").write_text(f"{number}\n")
            self.git("add", ".")
            self.git("commit", "-q", "-m", f"change {number}")
            self.git("push", "-q", "origin", f"run/{number}")
            self.heads[number] = self.git("rev-parse", "HEAD").strip()
            self.hand(number)
        self.git("checkout", "-q", "main")
        self.base = self.main()

    def hand(self, number: int) -> None:
        folder = self.folder / cl.EVIDENCE_DIR
        folder.mkdir(exist_ok=True)
        (folder / f"{STAMP}-issue-{number}.json").write_text(json.dumps({
            "verdict": "ready", "merge_by_verdict": True, "merge_outcome": cl.HANDED,
            "head_commit": self.heads[number], "reasons": []}))

    def env(self, **extra: str) -> dict:
        return super().env(FAKE_MERGES=str(self.dir / "merges.log"), **extra)

    def main(self) -> str:
        return self.git("rev-parse", "refs/heads/main", cwd=self.origin).strip()

    def origin_run(self, number: int) -> str:
        return self.git("rev-parse", f"refs/heads/run/{number}", cwd=self.origin).strip()

    def host_merges(self) -> list[dict]:
        return [json.loads(line) for line in self.merges_log.read_text().splitlines()] if self.merges_log.exists() \
            else []

    def checks(self) -> list[list[str]]:
        return [args for args in self.calls(self.docker_log) if "--check" in args]

    def newest(self, number: int) -> dict:
        folder = self.folder / cl.EVIDENCE_DIR
        return json.loads(sorted(folder.glob(f"*-issue-{number}.json"))[-1].read_text())

    def group_step(self, *numbers: int, **extra: str) -> subprocess.CompletedProcess:
        """The step of the group alone, as the merge line runs it, in a copy of its own."""
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                               "--group", *map(str, numbers), "--verdict", "--part", "merge"], capture_output=True,
                              text=True, check=False, stdin=subprocess.DEVNULL, env=self.env(**extra))

    def merge_line(self, numbers: list[int], keep: bool = False, **extra: str) -> tuple[cl.Queue, str, Path]:
        """The merge line of a list in the process of the test, with the real steps: each issue `ready` in the order of
        `numbers`, one group taken, and merged in the copy of the merge line, which stays with `keep`. Returns the
        list, the screen, and the copy."""
        out = io.StringIO()
        program = [sys.executable, str(ROOT / "charter" / "scripts" / "charter_local.py")]
        with mock.patch.dict(os.environ, self.env(**extra), clear=True), contextlib.redirect_stdout(out), \
                mock.patch.object(cl, "STEP_PROGRAM", program):
            copy, _ = cl.make_copy(self.folder, self.clone)
            if not keep:
                self.addCleanup(self.remove, copy)
            queue = cl.Queue.open(self.folder.resolve(), numbers)
            queue.merge_line = True
            for number in numbers:
                queue.set(number, cl.READY)
            group = queue.next_group()
            self.assertEqual(group, numbers)
            place = cl.Place(self.contract, copy, None, copy=str(copy), line=cl.MERGE_LINE)
            code = cl.merge_taken(queue, group, place)
        self.assertIsNone(code, out.getvalue())
        return queue, out.getvalue(), copy

    def remove(self, copy: Path) -> None:
        with contextlib.redirect_stdout(io.StringIO()):
            cl.remove_copy(self.folder, copy)

    def states(self, queue: cl.Queue) -> dict[int, str]:
        return {number: queue.states[number]["state"] for number in queue.numbers}

    def outputs(self) -> str:
        folder = self.folder.resolve() / cl.OUTPUTS_DIR
        return "\n".join(path.read_text() for path in sorted(folder.glob("*.log")))


class Clash(Real):
    clash = True


class Group(tm.Temp):
    def test_the_issues_ready_at_the_same_time_are_one_group_in_the_order_of_ready(self):
        """work-item-306, check 1."""
        # #10 holds the merge line; #12 and then #11 become ready while it merges; #13 becomes ready while the group
        # of #12 and #11 is tested, and goes into the next group.
        self.set_plan({"gh_hold": [10], "group:12-11": {"hold": True},
                       **{f"{n}:answer": {"hold": True} for n in (11, 12, 13)}})
        seen: dict = {}

        def watch():
            if not self.wait_for(lambda: self.mark("merging-10").exists()):
                return
            for number in (12, 11):
                self.mark(f"release-{number}-answer").write_text("")
                if not self.wait_for(lambda: self.states().get(number) == "ready"):
                    return
            self.mark("release-merge-10").write_text("")
            if not self.wait_for(lambda: self.mark("started-group-12-11").exists()):
                return
            seen["at the start"] = self.data()["issues"]
            self.mark("release-13-answer").write_text("")
            if not self.wait_for(lambda: self.states().get(13) == "ready"):
                return
            seen["13"] = self.states()[13]
            self.mark("release-group-12-11").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue(10, 11, 12, 13, more=("--lines", "3"))
        watcher.join()
        self.assertEqual(code, 0, out)
        self.assertIn("13", seen, out)
        issues = {each["number"]: each for each in seen["at the start"]}
        self.assertEqual({n: issues[n]["state"] for n in (11, 12)}, {11: "at merge", 12: "at merge"})
        self.assertEqual({n: issues[n].get("group") for n in (11, 12)}, {11: [12, 11], 12: [12, 11]})
        self.assertNotIn("group", issues[10])
        self.assertNotEqual(issues[13]["state"], "at merge")
        self.assertEqual(seen["13"], "ready", "#13 waits for the next group")
        groups = [c["group"] for c in self.steps() if c["step"] == "group"]
        self.assertEqual(groups, [[12, 11]])
        merging = [(c["issue"], c["step"]) for c in self.steps() if c["step"] in ("merge", "group")]
        self.assertEqual(merging, [(10, "merge"), (12, "group"), (13, "merge")])
        order = self.assert_one_at_a_time(self.merges())
        self.assertEqual(order, [10, 12, 11, 13])
        self.assertEqual(self.states(), {10: "merged", 11: "merged", 12: "merged", 13: "merged"})
        self.assertFalse([each for each in self.data()["issues"] if "group" in each])

    def test_a_group_of_one_is_the_merge_of_today(self):
        """work-item-306, check 2."""
        # In a list: one build line, so each issue becomes ready alone, and each group is of one.
        code, out = self.queue(10, 11, more=("--lines", "1"))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.states(), {10: "merged", 11: "merged"})
        self.assertFalse([c for c in self.steps() if c["step"] == "group"])
        self.assertEqual([(c["issue"], c["part"]) for c in self.steps() if c["step"] == "merge"],
                         [(10, "merge"), (11, "merge")])
        self.assertEqual(sorted(n for n, _ in tm.MERGE_START.findall(out)), ["10", "11"])
        self.assertNotIn("merge line: the group", out)
        self.assertNotIn("groups", self.measure())
        # The real step: the merge of the merge line for a group of one, and the merge part of today, give the same
        # calls of the fake `gh` and of the fake `docker`, the same commits on the origin, and the same ends.
        seen = {}
        for kind in ("today", "group of one"):
            world = Real()
            world.setUp()
            try:
                world.move_main()
                if kind == "today":
                    result = subprocess.run(
                        [str(BIN / "charter-local"), "--contract", str(world.contract), "--root", str(world.clone),
                         "--issue", "10", "--verdict", "--part", "merge"], capture_output=True, text=True,
                        check=False, stdin=subprocess.DEVNULL, env=world.env(**{cl.QUEUE_VARIABLE: "a-list"}))
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    end = "merged"
                else:
                    queue, screen, _ = world.merge_line([10])
                    end = queue.states[10]["state"]
                    self.assertNotIn("merge line: the group", screen)
                    self.assertTrue(list((world.folder / cl.OUTPUTS_DIR).glob("*-issue-10-merge.log")))

                def normal(text: str) -> str:
                    text = HASH.sub("H", text.replace(str(world.dir), "<DIR>"))
                    text = re.sub(r"charter-local-queue=[^\"]+", "charter-local-queue=<LIST>", text)
                    return re.sub(r"\d{8}T\d{12}Z-\d+", "<COPY>", text)

                parents = world.git("rev-list", "--parents", "-n", "1", "main", cwd=world.origin).split()
                seen[kind] = {"gh": [normal(json.dumps(a)) for a in world.calls(world.gh_log)],
                              "docker": [normal(json.dumps(a)) for a in world.checks()],
                              "merged": [m["number"] for m in world.host_merges()],
                              "head pushed": world.origin_run(10) != world.heads[10],
                              "parents": len(parents), "end": end,
                              "record": sorted(world.newest(10))}
            finally:
                world.doCleanups()
        self.maxDiff = None
        self.assertEqual(seen["group of one"], seen["today"])
        self.assertTrue(seen["today"]["head pushed"], "the merge part pushed the merge of the moved main branch")


class Merge(Real):
    def test_a_group_runs_the_checks_once_and_merges_each_in_order(self):
        """work-item-306, check 3."""
        queue, screen, copy = self.merge_line([10, 11, 12], keep=True)
        self.addCleanup(self.remove, copy)
        self.assertEqual(self.states(queue), {10: "merged", 11: "merged", 12: "merged"})
        output = self.outputs()
        self.assertIn(f"group: #10 #11 #12: the test on the main branch main at {self.base}", output)
        into = re.findall(r"^group: #(\d+): (\w+) merged into the test$", output, re.MULTILINE)
        self.assertEqual(into, [(str(n), self.heads[n]) for n in (10, 11, 12)])
        # One run of each check command, on the test.
        self.assertEqual(len(self.checks()), 1)
        record = self.newest(10)
        test = record["group_commit"]
        self.assertEqual(record["group_base"], self.base)
        # The test: the newest main branch, and the three head commits merged into it in the order of the group.
        chain, commit = [], test
        for _ in range(3):
            parents = self.git("rev-list", "--parents", "-n", "1", commit, cwd=copy).split()
            self.assertEqual(len(parents), 3)
            chain.insert(0, parents[2])
            commit = parents[1]
        self.assertEqual((commit, chain), (self.base, [self.heads[n] for n in (10, 11, 12)]))
        # No commit pushed: each branch of the origin is its head commit, and the test is on no ref of the origin.
        self.assertEqual({n: self.origin_run(n) for n in (10, 11, 12)}, self.heads)
        refs = self.git("for-each-ref", "--format=%(objectname)", cwd=self.origin).split()
        self.assertNotIn(test, refs)
        # The merges of the code host: in the order of the group, each at its head commit, no check after them.
        merges = [a for a in self.calls(self.gh_log) if a[:2] == ["pr", "merge"]]
        self.assertEqual(merges, [["pr", "merge", str(n), "--merge", "--match-head-commit", self.heads[n]]
                                  for n in (10, 11, 12)])
        self.assertEqual([m["number"] for m in self.host_merges()], [10, 11, 12])
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=copy).strip(), self.base, "the copy goes back")
        self.assertIn("#10: merged", screen)

    def test_a_main_branch_moved_from_outside_the_group_tests_again(self):
        """work-item-306, check 4."""
        queue, screen, _ = self.merge_line([10, 11, 12], FAKE_OUTSIDE="10")
        self.assertEqual(self.states(queue), {10: "merged", 11: "merged", 12: "merged"})
        output = self.outputs()
        moved = re.findall(r"^group: the main branch main moved to (\w+) by a merge that is not of the group: the "
                           r"test runs again for #11 #12$", output, re.MULTILINE)
        self.assertEqual(len(moved), 1, output)
        tests = re.findall(r"^group: (#[\d #]+): the test on the main branch main at (\w+)$", output, re.MULTILINE)
        self.assertEqual(tests, [("#10 #11 #12", self.base), ("#11 #12", moved[0])])
        self.assertEqual(len(self.checks()), 2, "the test of the rest runs the checks again")
        self.assertEqual([m["number"] for m in self.host_merges()], [10, 11, 12])
        self.assertEqual(self.newest(11)["group_base"], moved[0])
        self.assertEqual(self.newest(10)["group_base"], self.base)
        # A main branch that only the earlier merges of the group moved tests nothing again.
        self.assertEqual(self.host_merges()[0]["main"] != self.base, True)


class Refusal(Real):
    def test_a_branch_not_up_to_date_merges_the_rest_one_at_a_time(self):
        """work-item-306, check 5."""
        queue, screen, _ = self.merge_line([10, 11, 12], FAKE_STRICT="1")
        self.assertEqual(self.states(queue), {10: "merged", 11: "merged", 12: "merged"})
        line = ("merge line: the code host refused the merge of #11: its branch is not up to date: the rest of the "
                "group merges one at a time: #11 #12")
        self.assertEqual(screen.splitlines().count(line), 1, screen)
        group_file = next((self.folder.resolve() / cl.OUTPUTS_DIR).glob("*-group-10-11-12-merge.log"))
        self.assertEqual(group_file.read_text().splitlines().count(line), 1)
        # The rest merges by the merge part of today: one step `merge` each, with its file, the newest main branch
        # merged into its head commit and pushed, and the merge at the pushed commit.
        for number in (11, 12):
            self.assertEqual(len(list((self.folder.resolve() / cl.OUTPUTS_DIR).glob(f"*-issue-{number}-merge.log"))),
                             1)
            self.assertNotEqual(self.origin_run(number), self.heads[number])
            self.assertEqual(self.newest(number)["update_commit"], self.origin_run(number))
        self.assertEqual([m["number"] for m in self.host_merges()], [10, 11, 12])
        self.assertIn("group", self.newest(10))
        self.assertNotIn("group", self.newest(11))


class Conflict(Clash):
    def test_a_conflict_leaves_the_group_and_goes_back_to_build(self):
        """work-item-306, check 6."""
        queue, screen, _ = self.merge_line([10, 11, 12])
        self.assertEqual(self.states(queue), {10: "merged", 11: "back to build", 12: "merged"})
        state = queue.states[11]
        self.assertEqual(state["times_back"], 1)
        self.assertTrue(state["reason"].startswith("verdict: merge: back to build: the main branch main conflicts "
                                                   f"with the head commit {self.heads[11]}: "), state["reason"])
        self.assertIn("app.py", state["reason"])
        self.assertIn(f"#11: back to build: {state['reason']}", screen)
        output = self.outputs()
        tests = re.findall(r"^group: #(\d+): \w+ merged into the test$", output, re.MULTILINE)
        self.assertEqual(tests, ["10", "12"], "the first and the third are tested together")
        self.assertEqual(len(self.checks()), 1)
        self.assertEqual([m["number"] for m in self.host_merges()], [10, 12])
        self.assertEqual(self.newest(11)["merge_outcome"], "update failed")
        self.assertEqual(self.origin_run(11), self.heads[11], "nothing of #11 is pushed")

    def test_a_new_head_commit_leaves_the_group_and_the_others_merge(self):
        """work-item-306, check 6: a change request with a new head commit after its evidence record."""
        self.git("checkout", "-q", "run/11")
        (self.clone / "g11.txt").write_text("11, again\n")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "change 11, again")
        self.git("push", "-q", "origin", "run/11")
        self.git("checkout", "-q", "main")
        new = self.origin_run(11)
        self.assertNotEqual(new, self.heads[11])
        queue, screen, _ = self.merge_line([10, 11, 12])
        self.assertEqual(self.states(queue), {10: "merged", 11: "waits for a person", 12: "merged"})
        # The end of the merge part of today for a head commit that no evidence record handed to the merge line.
        reason = queue.states[11]["reason"]
        self.assertEqual(reason, "verdict: reason: " + cl.msg("not_handed", head=new, found=self.heads[11]))
        output = self.outputs()
        tests = re.findall(r"^group: #(\d+): \w+ merged into the test$", output, re.MULTILINE)
        self.assertEqual(tests, ["10", "12"], "the first and the third are tested together")
        self.assertEqual(len(self.checks()), 1)
        self.assertEqual([m["number"] for m in self.host_merges()], [10, 12])
        self.assertEqual(self.origin_run(11), new, "nothing of #11 is pushed")
        self.assertEqual(self.newest(11)["head_commit"], self.heads[11], "the group writes no record for #11")


class Channel(Real):
    def test_the_output_of_a_check_gives_no_end_and_no_screen_line(self):
        """work-item-306, check 3: the output of a check command is no line of the end of an issue of the group and
        no line of the screen."""
        # A failed check gives its output in the output of the step; the check prints a line of the end of #11.
        forged = "#11: merge: merged at forged"
        step = self.group_step(10, 11, FAKE_PRINT=forged, FAKE_FAIL_FILE="f11.txt")
        self.assertEqual(step.returncode, 0, step.stdout + step.stderr)
        lines = step.stdout.splitlines()
        self.assertTrue([line for line in lines if line.startswith(cl.GROUP_CHECK_PREFIX) and forged in line],
                        step.stdout)
        self.assertFalse([line for line in lines if "forged" in line and cl.GROUP_END.match(line.strip())])
        self.assertFalse([line for line in lines if "forged" in line and not line.startswith(cl.GROUP_CHECK_PREFIX)])
        # With no line of #11 of its own after it, as when the step fails after the checks, the line of the check
        # gives #11 no end: not `merged`, not `waits for a person`.
        checked = [line for line in lines if line.startswith(cl.GROUP_CHECK_PREFIX)]
        self.assertEqual(cl.group_ends([10, 11], checked), {})
        self.assertEqual(cl.group_ends([10, 11], [cl.GROUP_CHECK_PREFIX + "    #11: reason: forged"]), {})
        # In the list: a check that prints a line of the screen of the merge line shows nothing on the screen.
        queue, screen, _ = self.merge_line([10, 11, 12], FAKE_PRINT=cl.GROUP_SCREEN_PREFIX + "forged",
                                           FAKE_FAIL_FILE="f11.txt")
        self.assertEqual(self.states(queue), {10: "merged", 11: "back to build", 12: "merged"})
        self.assertNotIn("forged", screen)


class Failure(Real):
    def test_a_failed_check_tests_each_alone_and_merges_each_that_passes(self):
        """work-item-306, check 7."""
        queue, screen, _ = self.merge_line([10, 11, 12], FAKE_FAIL_FILE="f11.txt")
        self.assertEqual(self.states(queue), {10: "merged", 11: "back to build", 12: "merged"})
        output = self.outputs()
        self.assertIn(f"fails the check {tv.QUALITY}: each change request is tested alone", output)
        self.assertEqual(len(re.findall(r"^#(\d+): alone: ", output, re.MULTILINE)), 3)
        # Each change request alone, in the order of the group, by the merge part of today.
        files = sorted((self.folder.resolve() / cl.OUTPUTS_DIR).glob("*-issue-*-merge.log"))
        self.assertEqual([re.search(r"-issue-(\d+)-", p.name).group(1) for p in files], ["10", "11", "12"])
        reason = queue.states[11]["reason"]
        self.assertTrue(reason.startswith("verdict: merge: back to build: a check failed on the merge commit "), reason)
        self.assertIn(tv.QUALITY, reason)
        self.assertEqual(queue.states[11]["times_back"], 1)
        self.assertEqual([m["number"] for m in self.host_merges()], [10, 12])
        self.assertNotIn("group", self.newest(10), "a change request merged alone has the record of the merge part")


class Evidence(Real):
    def test_the_evidence_record_names_the_group_the_test_and_the_checks(self):
        """work-item-306, check 8."""
        queue, _, _ = self.merge_line([10, 11, 12])
        self.assertEqual(self.states(queue), {10: "merged", 11: "merged", 12: "merged"})
        commits = set()
        for number in (10, 11, 12):
            with self.subTest(number=number):
                record = self.newest(number)
                self.assertEqual(record["merge_outcome"], "merged")
                self.assertEqual(record["head_commit"], self.heads[number])
                self.assertEqual(record["group"], [10, 11, 12])
                self.assertEqual(record["group_base"], self.base)
                self.assertEqual(record["group_checks"], {tv.QUALITY: "pass"})
                self.assertRegex(record["group_commit"], r"^[0-9a-f]{40}$")
                self.assertEqual(record["change_request_url"], f"https://github.com/bob/app/pull/{number}")
                commits.add(record["group_commit"])
        self.assertEqual(len(commits), 1, "one test for the group")


class Grouped(tm.Temp):
    def grouped(self, plan: dict, *numbers: int) -> tuple[int, str]:
        """A list where #10 holds the merge line and the other issues become ready, in their order, while it merges."""
        rest = numbers[1:]
        self.set_plan({"gh_hold": [10], **{f"{n}:answer": {"hold": True} for n in rest}, **plan})

        def watch():
            if not self.wait_for(lambda: self.mark("merging-10").exists()):
                return
            for number in rest:
                self.mark(f"release-{number}-answer").write_text("")
                if not self.wait_for(lambda: self.states().get(number) == "ready"):
                    return
            self.mark("release-merge-10").write_text("")

        watcher = self.in_thread(watch)
        code, out = self.queue(*numbers, more=("--lines", str(len(numbers))))
        watcher.join()
        return code, out


class Output(Grouped):
    def test_the_output_of_a_group_is_one_file_that_names_its_issues(self):
        """work-item-306, check 9."""
        code, out = self.grouped({}, 10, 11, 12)
        self.assertEqual(code, 0, out)
        outputs = self.folder.resolve() / cl.OUTPUTS_DIR
        files = sorted(outputs.glob("*-group-*"))
        self.assertEqual(len(files), 1)
        self.assertRegex(files[0].name, r"^\d{8}T\d{12}Z-group-11-12-merge\.log$")
        self.assertEqual(GROUP_START.findall(out), [("#11 #12", str(files[0]))])
        self.assertEqual(GROUP_END.findall(out), [("#11 #12", "0", str(files[0]))])
        text = files[0].read_text()
        self.assertIn("#11: merge: merged at h11", text)
        self.assertIn("#12: merge: merged at h12", text)
        self.assertNotIn("#11: merge: merged at", out, "the output of the group is in its file only")
        start, end = out.index("merge line: the group #11 #12: the test starts"), out.index("the test ends with")
        self.assertLess(start, end)
        self.assertLess(end, out.index("#11: merged"))
        self.assertLess(out.index("#11: merged"), out.index("#12: merged"))


class Measure(Grouped):
    def test_the_measure_counts_one_run_for_a_group_and_names_its_size(self):
        """work-item-306, check 10."""
        code, out = self.grouped({}, 10, 11, 12, 13)
        self.assertEqual(code, 0, out)
        measure = self.measure()
        self.assertEqual(len(measure["groups"]), 1)
        group = measure["groups"][0]
        self.assertEqual((group["issues"], group["size"], group["checks"], group["line"]), ([11, 12, 13], 3, 1, "merge"))
        self.assertEqual(measure["checks"], 1, "one run of the check commands for the test of the group")
        issues = {each["number"]: each for each in measure["issues"]}
        merges = {each["number"]: each["time"] for each in self.merges() if each["event"] == "end"}
        for number in (11, 12, 13):
            with self.subTest(number=number):
                issue = issues[number]
                self.assertEqual(issue["checks"], 0)
                self.assertNotIn("merge", [step["step"] for step in issue["steps"]])
                self.assertIsNotNone(issue["merged"])
                self.assertLess(tm.moment(issue["ready"]), tm.moment(issue["merged"]))
                self.assertLessEqual(tm.moment(merges[number]), tm.moment(issue["merged"]))
        self.assertLess(tm.moment(issues[11]["merged"]), tm.moment(issues[12]["merged"]))
        self.assertLess(tm.moment(issues[12]["merged"]), tm.moment(issues[13]["merged"]))
        lines = [line for line in out.splitlines() if line.startswith("measure: ")]
        self.assertIn("measure: groups: #11 #12 #13 (size 3)", lines)
        self.assertLess(out.index(f"queue: {self.state}"), out.index("measure: groups:"))
        listed = [line for line in lines if line.startswith("measure: the list: ")][0]
        self.assertIn("checks 1 in", listed)


class Stop(tm.Temp):
    def stopped(self, case: str, after: bool) -> tuple[int, str]:
        """#10 holds the merge line while #11 and #12 become ready; the group of #11 and #12 is stopped during its
        test, or after the merge of #11 (`after`)."""
        group = {"hold_after": [11]} if after else {"hold": True}
        self.set_plan({"gh_hold": [10], "group:11-12": group, "11:answer": {"hold": True}, "12:answer": {"hold": True}})
        seen: dict = {}

        def stop():
            if not self.wait_for(lambda: self.mark("merging-10").exists()):
                return
            for number in (11, 12):
                self.mark(f"release-{number}-answer").write_text("")
                if not self.wait_for(lambda: self.states().get(number) == "ready"):
                    return
            self.mark("release-merge-10").write_text("")
            mark = "group-merged-11" if after else "started-group-11-12"
            if not self.wait_for(lambda: self.mark(mark).exists()):
                return
            seen["pid"] = int(self.mark("started-group-11-12").read_text())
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
        code, out = self.queue(10, 11, 12, more=("--lines", "3"))
        stopper.join()
        self.assertIn("pid", seen, out)
        self.assertTrue(tl.dead(seen["pid"]), "the step of the group ended")
        return code, out

    def test_a_group_that_a_stop_ended_is_tested_again(self):
        """work-item-306, check 11."""
        for case in ("file", "sigterm", "sigint"):
            for after in (False, True):
                with self.subTest(case=case, after=after):
                    self.reset()
                    code, out = self.stopped(case, after)
                    self.assertEqual(code, 1, out)
                    self.assertFalse(self.mark("ended-group-11-12").exists())
                    expected = {10: "merged", 11: "merged" if after else "at merge", 12: "at merge"}
                    self.assertEqual(self.states(), expected)
                    self.assertIn("queue: the step merge of #11 #12 is ended", out)
                    self.assertEqual(self.copies(), [])
                    # The continue: the same command tests the rest of the group again and merges it.
                    self.set_plan({})
                    self.step_log.unlink()
                    self.merges_log.unlink()
                    code, out = self.queue(10, 11, 12, more=("--lines", "3"))
                    self.assertEqual(code, 0, out)
                    self.assertEqual(self.states(), {10: "merged", 11: "merged", 12: "merged"})
                    merging = [(c["step"], c.get("group", [c["issue"]])) for c in self.steps()
                               if c["step"] in ("merge", "group")]
                    self.assertEqual(merging, [("merge", [12])] if after else [("group", [11, 12])])
                    self.assertEqual(self.assert_one_at_a_time(self.merges()), [12] if after else [11, 12])


class Off(tm.Temp):
    def run_list(self, lines: str) -> dict:
        self.reset()
        self.write_contract(lines)
        with mock.patch.object(cl, "merge_group", side_effect=AssertionError("no group with the flag off")):
            code, out = self.queue(10, 11, 12, more=("--lines", "3") if "on = true" in lines else ())
        data = self.data()
        measure = json.loads(Path(data["measure"]).read_text()) if "measure" in data else None
        return {"code": code, "out": out, "data": data, "states": self.states(), "measure": measure,
                "gh": sorted(json.dumps(each["args"]) for each in self.records(self.gh_log)),
                "steps": sorted((c["issue"], c["step"], c["part"]) for c in self.steps())}

    def test_with_the_flag_off_there_is_no_group(self):
        """work-item-306, check 12."""
        for flag_off in (("\n[lines]\non = true\n", "\n[lines]\non = true\nmerge_line = false\n"),
                         ("", "\n[lines]\non = false\nmerge_line = true\n")):
            runs = [self.run_list(lines) for lines in flag_off]
            for each in runs:
                with self.subTest(lines=flag_off, run=runs.index(each)):
                    self.assertEqual(each["code"], 0, each["out"])
                    self.assertEqual(each["states"], {10: "merged", 11: "merged", 12: "merged"})
                    self.assertEqual(each["steps"], sorted((n, s, None) for n in (10, 11, 12)
                                                           for s in ("run", "answer", "verdict")))
                    self.assertNotIn("merge line", each["out"])
                    self.assertFalse([e for e in each["data"]["issues"] if "group" in e or "ready_at" in e])
                    self.assertNotIn("merge_copy", each["data"])
                    self.assertFalse(list((self.folder / cl.OUTPUTS_DIR).glob("*-group-*")))
                    self.assertEqual((each["gh"], each["steps"]), (runs[0]["gh"], runs[0]["steps"]))
                    self.assertNotIn("groups", each["measure"] or {})
                    self.assertNotIn("measure: groups:", each["out"])


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-306, check 13."""
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        version = tuple(int(part) for part in versions.pop().split("."))
        self.assertGreater(version, (0, 5, 17))
        self.assertGreaterEqual(version, VERSION)
        contract = (ROOT / "docs" / "contract.md").read_text()
        start = contract.index("\n### The list of a local run\n")
        end = contract.index("\n### ", start + 1)
        section = " ".join(contract[start:end].split())
        group = section[section.index("The group of the merge line (version 0.5.18)"):]
        for part in ("one run of the check commands", "no wait", "no fixed size", "A group of one", "`group`",
                     "--group", "the proof", "the limits", "not up to date", "one at a time", "`groups`",
                     "`group_commit`", "`group_checks`"):
            self.assertIn(part, group)
        verdict = " ".join(contract[contract.index("The two parts of the verdict, for the merge line"):].split())
        self.assertIn("--group", verdict[:6000])
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        group_b = decisions[decisions.index("## B. Model"):decisions.index("## C. Control")]
        rows = [line for line in group_b.splitlines() if "one run of the check commands" in line and "group" in line]
        self.assertEqual(len(rows), 1)
        self.assertIn("6.7 minutes", rows[0])
        self.assertIn("46 percent", rows[0])
        help_text = " ".join(subprocess.run([str(BIN / "charter-local"), "--help"], capture_output=True,
                                            text=True).stdout.split())
        self.assertIn("--group", help_text)
        self.assertIn("one group", help_text)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("as one group, with one run of the check commands", product)


if __name__ == "__main__":
    unittest.main()
