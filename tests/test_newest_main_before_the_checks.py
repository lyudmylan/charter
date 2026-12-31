"""Tests of the newest main branch before the checks of a local run: with the flag `run.newest_main` of the contract of
a person, the program merges the newest main branch into the head commit before the checks of a run and of an answer,
the checks run on that merge commit, and the push of the step sends it. The clone, the bare origin, and the folder of
the person of the tests of the answers of a local run, with a fake `gh` and a fake `docker` of this file: the
developer writes the files of FAKE_CHANGES and can move the main branch of the origin while it works (FAKE_MOVE); a
check logs its work tree, its refs, and the parents of its `HEAD`. No container starts, no `claude`, and no network
is used. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402
import charter_local as cl  # noqa: E402
import test_local_answer as tla  # noqa: E402

BIN = tla.BIN
TITLE = tla.TITLE
CHECK = "python3 -m unittest"
FIELD_LINE = "newest_main = true"
# A pattern of private material, built from its parts, so no file of the repo holds it.
DOMAIN = "@" + "example" + ".com"
MAIL = "carol" + DOMAIN
PRIVATE = "text.private_material_patterns"

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
if args[:2] == ["api", "user"]:
    print("bob")
elif args[:2] == ["issue", "view"]:
    print(json.dumps({"number": 7, "title": os.environ["FAKE_TITLE"], "body": os.environ["FAKE_BODY"], "state": "OPEN"}))
elif args[:2] == ["pr", "view"]:
    print(json.dumps({"number": 12, "state": "OPEN", "url": os.environ["FAKE_URL"],
                      "headRefOid": os.environ["FAKE_PR_HEAD"], "baseRefName": "main"}))
elif args[:2] == ["pr", "create"]:
    print(os.environ["FAKE_URL"])
elif args[:2] == ["pr", "list"]:
    print("[]")
elif args[:2] == ["pr", "edit"]:
    sys.exit(0)
else:
    sys.exit(3)
'''

# The fake docker. A container with the /review mount is the reviewer: it prints a report of the head commit of the
# work tree with the n-th severity of FAKE_SEVERITIES. A container with --check logs its work tree into checks.jsonl
# of FAKE_STATE: the status with the ignored files, the refs, HEAD, and its parents; with FAKE_NEWEST_CHECK it also
# fetches the main branch from origin and fails when HEAD does not hold it, as the check of a real repo. Each other
# container is the developer: it writes the files of FAKE_CHANGES (a JSON object, or a list with one object for each
# start), then, when FAKE_MOVE names an object for this start, one commit with those files on the main branch of the
# origin FAKE_ORIGIN, and prints a result with the lines of FAKE_ANSWERS.
FAKE_DOCKER = r'''#!/usr/bin/env python3
import json, os, subprocess, sys, tempfile
args = sys.argv[1:]
with open(os.environ["FAKE_DOCKER_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
state = os.environ["FAKE_STATE"]
mounts = {}
for i, a in enumerate(args):
    if a == "--mount":
        parts = dict(p.split("=", 1) for p in args[i + 1].split(",") if "=" in p)
        mounts[parts.get("target")] = parts.get("source")

def count(name):
    path = os.path.join(state, name)
    n = int(open(path).read()) if os.path.exists(path) else 0
    open(path, "w").write(str(n + 1))
    return n

def git(*more, cwd=None):
    return subprocess.run(["git", *more], cwd=cwd, capture_output=True, text=True)

def mark(text):
    if os.environ.get("FAKE_GIT_LOG"):
        with open(os.environ["FAKE_GIT_LOG"], "a") as log:
            log.write("--- %s\n" % text)

workspace = mounts["/workspace"]
if "/review" in mounts:
    n = count("reviewer")
    severities = json.loads(os.environ.get("FAKE_SEVERITIES", '["none"]'))
    severity = severities[min(n, len(severities) - 1)]
    head = git("-C", workspace, "rev-parse", "HEAD").stdout.strip()
    rows = "" if severity == "none" else "| 1 | app.py:1 | The greeting has no test. | %s |\n" % severity
    report = ("<!-- charter-code-review -->\nCommit: %s\n\n## Findings\n\n| # | where | finding | severity |\n"
              "|---|---|---|---|\n%s\nFiles not read: none\n\nHighest open severity: %s" % (head, rows, severity))
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": report}))
elif "--check" in args:
    mark("check")
    count("check")
    entry = {"workspace": workspace,
             "status": git("-C", workspace, "status", "--porcelain", "--ignored").stdout,
             "refs": git("-C", workspace, "for-each-ref", "--format=%(refname) %(objectname)").stdout,
             "head": git("-C", workspace, "rev-parse", "HEAD").stdout.strip(),
             "parents": git("-C", workspace, "rev-list", "--parents", "-n", "1", "HEAD").stdout.split()[1:]}
    code = 0
    if os.environ.get("FAKE_NEWEST_CHECK"):
        fetch = git("-C", workspace, "fetch", "--quiet", "origin", "main")
        holds = git("-C", workspace, "merge-base", "--is-ancestor", "origin/main", "HEAD")
        shallow = git("-C", workspace, "rev-parse", "--is-shallow-repository").stdout.strip()
        refspec = git("-C", workspace, "config", "--get", "remote.origin.fetch").stdout.strip()
        entry.update(fetch=fetch.returncode, fetch_error=fetch.stderr, holds=holds.returncode, shallow=shallow,
                     refspec=refspec)
        code = 1 if fetch.returncode or holds.returncode else 0
    with open(os.path.join(state, "checks.jsonl"), "a") as log:
        log.write(json.dumps(entry) + "\n")
    if code:
        print("FAIL: the head commit does not hold the newest main branch")
    sys.exit(code or int(os.environ.get("FAKE_CHECK_CODE", "0")))
else:
    n = count("developer")
    mark("developer")
    changes = json.loads(os.environ.get("FAKE_CHANGES", '{"app.py": "print(\'answer <n>\')\\n"}'))
    if isinstance(changes, list):
        changes = changes[min(n, len(changes) - 1)]
    for path, text in changes.items():
        target = os.path.join(workspace, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w") as handle:
            handle.write(text.replace("<n>", str(n)))
    moves = json.loads(os.environ.get("FAKE_MOVE", "[]"))
    if n < len(moves) and moves[n]:
        other = os.path.join(tempfile.mkdtemp(dir=state), "move")
        git("clone", "-q", "-b", "main", os.environ["FAKE_ORIGIN"], other)
        for path, text in moves[n].items():
            os.makedirs(os.path.dirname(os.path.join(other, path)), exist_ok=True)
            with open(os.path.join(other, path), "w") as handle:
                handle.write(text)
        git("add", ".", cwd=other)
        git("-c", "user.name=ann", "-c", "user.email=ann@example.invalid", "commit", "-q", "-m", "The main branch moves",
            cwd=other)
        git("push", "-q", "origin", "main", cwd=other)
    result = "The answer.\n" + os.environ.get("FAKE_ANSWERS", "")
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": result,
                      "num_turns": 4, "duration_ms": 12000, "total_cost_usd": 0.3}))
'''

# A git that logs each command, one line each, and then runs the real git.
FAKE_GIT = '#!/bin/sh\nprintf "%s" "$*" | tr "\\n" " " >> "$FAKE_GIT_LOG"\necho >> "$FAKE_GIT_LOG"\nexec {git} "$@"\n'


class Temp(tla.Temp):
    """The clone, the bare origin, and the folder of the person of the tests of the answers, with the fakes of this
    file. `as_run` removes the branch of the run, so `charter-local --issue 7` can start a run."""

    def setUp(self):
        super().setUp()
        (self.fake / "gh").write_text(FAKE_GH)
        (self.fake / "docker").write_text(FAKE_DOCKER)

    def env(self, **extra: str) -> dict:
        return {**super().env(), "FAKE_ORIGIN": str(getattr(self, "origin", "")), **extra}

    def turn_on(self) -> None:
        self.set_contract('answer_start = "factory"\n', f'answer_start = "factory"\n{FIELD_LINE}\n')

    def as_run(self) -> None:
        self.git("branch", "-D", "run/7")
        self.git("push", "-q", "origin", "--delete", "run/7")

    def local(self, **extra: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                               "--issue", "7"], capture_output=True, text=True, check=False,
                              stdin=subprocess.DEVNULL, env=self.env(**extra))

    def main_tip(self) -> str:
        return self.git("rev-parse", "main", cwd=self.origin).strip()

    def parents(self, commit: str) -> list[str]:
        return self.git("rev-list", "--parents", "-n", "1", commit, cwd=self.origin).split()[1:]

    def checks_log(self) -> list[dict]:
        path = self.state / "checks.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def run_records(self) -> list[dict]:
        folder = self.folder / "records"
        return [json.loads(p.read_text()) for p in sorted(folder.glob("*-issue-7.json"))] if folder.is_dir() else []

    def logging_git(self) -> Path:
        (self.fake / "git").write_text(FAKE_GIT.format(git=shutil.which("git")))
        (self.fake / "git").chmod(0o755)
        return self.dir / "git.log"

    def segment(self, log: Path) -> list[str]:
        """The git commands of the program after the first developer and before the first check."""
        lines = log.read_text().splitlines()
        start = lines.index("--- developer")
        end = lines.index("--- check", start)
        return lines[start + 1:end]


def has(lines: list[str], word: str) -> bool:
    return any(word in line.split() for line in lines)


class Off(Temp):
    def test_with_no_value_the_git_commands_are_the_commands_of_today(self):
        """work-item-347, check 2: without the field, no fetch and no merge between the agent and the checks, in a run
        and in an answer, and `main_merge` is null; with the field, the same place holds the fetch of the main branch."""
        for on in (False, True):
            with self.subTest(field=on):
                self.setUp()
                if on:
                    self.turn_on()
                log = self.logging_git()
                result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=tla.CORRECTED,
                                     FAKE_GIT_LOG=str(log))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                between = self.segment(log)
                self.assertEqual(has(between, "fetch"), on, between)
                self.assertFalse(has(between, "merge"), between)
                self.assertEqual(self.records()[-1]["main_merge"],
                                 {"branch": "main", "tip": self.main_tip(), "commit": None} if on else None)
                self.assertEqual(self.parents(self.origin_head()), [self.head])
                # The run.
                self.as_run()
                log.unlink()
                result = self.local(FAKE_CHANGES=json.dumps({"app.py": "print('run')\n"}), FAKE_GIT_LOG=str(log))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                between = self.segment(log)
                self.assertEqual(has(between, "fetch"), on, between)
                self.assertFalse(has(between, "merge"), between)
                self.assertEqual(self.run_records()[-1]["main_merge"],
                                 {"branch": "main", "tip": self.main_tip(), "commit": None} if on else None)


class Run(Temp):
    def test_the_checks_of_a_run_run_on_the_newest_main_branch(self):
        """work-item-347, check 3: the main branch moves while the agent works; the checks run on a merge commit of the
        commit of the agent and the moved tip, that commit is pushed, and the record names it."""
        self.turn_on()
        self.as_run()
        base = self.main_tip()
        result = self.local(FAKE_CHANGES=json.dumps({"app.py": "print('run')\n"}),
                            FAKE_MOVE=json.dumps([{"other.txt": "other\n"}]), FAKE_NEWEST_CHECK="1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("outcome: published", result.stdout)
        tip = self.main_tip()
        self.assertNotEqual(tip, base)
        pushed = self.origin_head()
        agent, moved = self.parents(pushed)
        self.assertEqual(moved, tip)
        self.assertEqual(self.parents(agent), [base])
        self.assertEqual(self.git("log", "-1", "--format=%B", pushed, cwd=self.origin).strip(), "Merge main into run/7")
        self.assertEqual(self.git("log", "-1", "--format=%an", pushed, cwd=self.origin).strip(), "bob")
        self.assertEqual(self.git("show", f"{pushed}:other.txt", cwd=self.origin), "other\n")
        checks = self.checks_log()
        self.assertEqual([c["head"] for c in checks], [pushed])
        self.assertEqual(checks[0]["parents"], [agent, tip])
        self.assertEqual((checks[0]["fetch"], checks[0]["holds"]), (0, 0))
        self.assertIn(f"main branch: main at {tip} is merged into {agent}: the merge commit {pushed}", result.stdout)
        record = self.run_records()[-1]
        self.assertEqual(record["main_merge"], {"branch": "main", "tip": tip, "commit": pushed})
        self.assertEqual(record["commit"], pushed)
        self.assertEqual(self.git("rev-parse", "run/7").strip(), pushed)
        # The gate read only the path of the agent.
        self.assertIn("the gate of the boundary passed: 1 paths", result.stdout)
        self.assert_back()

    def test_a_main_branch_that_did_not_move_gives_no_merge_commit(self):
        """work-item-347, check 3: with the field and a main branch that did not move, no merge commit; the checks run
        on the commit of the agent."""
        self.turn_on()
        self.as_run()
        base = self.main_tip()
        result = self.local(FAKE_CHANGES=json.dumps({"app.py": "print('run')\n"}))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        pushed = self.origin_head()
        self.assertEqual(self.parents(pushed), [base])
        self.assertEqual([c["head"] for c in self.checks_log()], [pushed])
        self.assertIn(f"main branch: main at {base} is in {pushed}: the main branch did not move", result.stdout)
        self.assertEqual(self.run_records()[-1]["main_merge"], {"branch": "main", "tip": base, "commit": None})
        self.assert_back()

    def test_each_check_starts_and_ends_with_a_clean_work_tree(self):
        """work-item-347, check 8: each check sees a clean work tree and the same refs, and after a run and an answer
        with the field the clone holds no file of the program."""
        self.set_contract('quality = ["python3 -m unittest"]', 'quality = ["python3 -m unittest", "python3 -V"]')
        self.turn_on()
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=tla.CORRECTED,
                             FAKE_MOVE=json.dumps([{"other.txt": "other\n"}]))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assert_back()
        self.as_run()
        result = self.local(FAKE_CHANGES=json.dumps({"app.py": "print('run')\n"}),
                            FAKE_MOVE=json.dumps([None, {"third.txt": "third\n"}]))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assert_back()
        checks = self.checks_log()
        self.assertEqual(len(checks), 4)
        for each in checks:
            self.assertEqual(each["status"], "", each)
        # The two commands of one step see the same refs and the same commit.
        for first, second in (checks[0:2], checks[2:4]):
            self.assertEqual((first["refs"], first["head"]), (second["refs"], second["head"]))
            self.assertEqual(len(first["parents"]), 2)


class Answer(Temp):
    def test_the_checks_after_an_answer_run_on_the_newest_main_branch(self):
        """work-item-347, check 4: a merge commit of the commit of the answer and the moved tip, pushed to run/7; an
        answer that changed no path gets the merge commit when the main branch moved, and keeps the result of today
        when it did not."""
        self.turn_on()
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=tla.CORRECTED,
                             FAKE_MOVE=json.dumps([{"other.txt": "other\n"}]), FAKE_NEWEST_CHECK="1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        tip = self.main_tip()
        pushed = self.origin_head()
        answer, moved = self.parents(pushed)
        self.assertEqual(moved, tip)
        self.assertEqual(self.parents(answer), [self.head])
        self.assertEqual(self.git("show", f"{answer}:app.py", cwd=self.origin), "print('answer 0')\n")
        self.assertEqual([c["head"] for c in self.checks_log()], [pushed])
        record = self.records()[-1]
        self.assertEqual(record["main_merge"], {"branch": "main", "tip": tip, "commit": pushed})
        self.assertEqual(record["commit"], pushed)
        self.assertIn(f"answer: the commit {pushed} is pushed to run/7 of origin", result.stdout)
        self.assertEqual(self.git("rev-parse", "run/7").strip(), pushed)
        # The next review reads the merge commit, and the main branch did not move since.
        self.assertIn(f"-issue-7-{pushed}.md", self.reports()[-1].name)
        self.assertIn(f"main branch: main at {tip} is in {pushed}: the main branch did not move", result.stdout)
        self.assert_back()

        # An answer that changed no path, with a kept result of the head commit.
        for moves in (True, False):
            with self.subTest(moved=moves):
                self.setUp()
                self.turn_on()
                kept = self.folder / "check-results" / f"{self.head}.json"
                kept.parent.mkdir(parents=True, exist_ok=True)
                kept.write_text(json.dumps({"commit": self.head, "commands": [CHECK], "isolation": "container",
                                            "results": [{"command": CHECK, "result": "pass", "seconds": 1.0,
                                                         "step": "run", "time": "2026-12-31T00:00:00+00:00"}]}))
                result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=tla.DROPPED,
                                     FAKE_CHANGES="{}", FAKE_MOVE=json.dumps([{"other.txt": "other\n"}] if moves else []))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                record = self.records()[-1]
                if moves:
                    pushed = self.origin_head()
                    self.assertEqual(self.parents(pushed), [self.head, self.main_tip()])
                    self.assertEqual([c["head"] for c in self.checks_log()], [pushed])
                    self.assertEqual(record["commit"], pushed)
                    self.assertEqual(record["check_sources"], {CHECK: "ran"})
                    self.assertEqual(record["main_merge"]["commit"], pushed)
                else:
                    self.assertEqual(self.origin_head(), self.head)
                    self.assertEqual(self.checks_log(), [])
                    self.assertIsNone(record["commit"])
                    self.assertEqual(record["check_sources"], {CHECK: "kept"})
                    self.assertEqual(record["main_merge"], {"branch": "main", "tip": self.main_tip(), "commit": None})
                self.assert_back()


class Gate(Temp):
    def test_the_gate_reads_only_the_changes_of_the_agent(self):
        """work-item-347, check 5: a closed path and a private text that come in with the main branch are no path of
        the agent and no hit; the correction of private material amends the commit of the agent, not the merge commit."""
        self.contract.write_text(self.contract.read_text()
                                 + f'\n[boundary]\nno_write = ["secret/**"]\n\n[text]\n{PRIVATE.split(".")[1]} = '
                                 + json.dumps([DOMAIN]) + "\n")
        self.turn_on()
        # An answer: the main branch brings a closed path and a private text.
        move = {"secret/key.txt": "one\n", "owners.md": f"owner: {MAIL}\n"}
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=tla.CORRECTED,
                             FAKE_MOVE=json.dumps([move]))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("answer: the gate of the boundary passed: 1 paths", result.stdout)
        self.assertEqual(self.parents(self.origin_head())[1], self.main_tip())
        # A run: the first turn adds a private text, the main branch moves again, the correction removes the text.
        self.as_run()
        (self.state / "developer").unlink()          # the starts of the developer of the run count from 0
        base = self.main_tip()
        result = self.local(FAKE_CHANGES=json.dumps([{"app.py": f"print('hello')\nowner = '{MAIL}'\n"},
                                                     {"app.py": "print('hello')\nowner = 'the team'\n"}]),
                            FAKE_MOVE=json.dumps([{"secret/more.txt": "two\n", "team.md": f"team: {MAIL}\n"}]))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("outcome: published", result.stdout)
        hits = [line for line in result.stdout.splitlines() if line.startswith("local run: private material: ")]
        self.assertEqual(hits, [f"local run: private material: app.py:2: matches a pattern of {PRIVATE}"])
        self.assertNotIn("team.md", result.stdout)
        self.assertNotIn("secret/more.txt", result.stdout)
        tip = self.main_tip()
        pushed = self.origin_head()
        agent, moved = self.parents(pushed)
        self.assertEqual(moved, tip)
        # One commit of the agent on the base, amended by the correction, then the merge commit.
        self.assertEqual(self.parents(agent), [base])
        self.assertEqual(self.git("show", f"{agent}:app.py", cwd=self.origin), "print('hello')\nowner = 'the team'\n")
        own = self.git("rev-list", f"{tip}..{pushed}", cwd=self.origin).split()
        self.assertEqual(sorted(own), sorted([agent, pushed]))
        for commit in own:
            self.assertNotIn(MAIL, self.git("show", "--format=%B", commit, cwd=self.origin))
        record = self.run_records()[-1]
        self.assertEqual((record["private_hits_before"], record["private_hits_after"]), (1, 0))
        self.assertEqual(record["main_merge"], {"branch": "main", "tip": tip, "commit": pushed})
        self.assert_back()


class Conflict(Temp):
    def test_a_conflict_gives_the_turn_and_the_line_for_a_person(self):
        """work-item-347, check 6: a conflict of the merge gives the turn of the agent on the main branch; a turn that
        resolves it gives the merge commit to the checks and the push; one that does not gives the line for a person
        with the texts of today, and pushes nothing, in a run and in an answer."""
        self.turn_on()
        # An answer whose turn leaves the mark of the conflict.
        marks = "<<<<<<< HEAD\nprint('a')\n=======\nprint('b')\n>>>>>>> main\n"
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=tla.CORRECTED,
                             FAKE_CHANGES=json.dumps([{"app.py": "print('answer')\n"}, {"app.py": marks}]),
                             FAKE_MOVE=json.dumps([{"app.py": "print('main')\n"}]))
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        answer = self.records()[-1]
        lines = [line for line in result.stdout.splitlines() if line.startswith("merge: ")]
        self.assertEqual(len(lines), 1)
        self.assertRegex(lines[0], r"^merge: a person merges: the main branch main conflicts with the head commit "
                                   r"[0-9a-f]{40}: app\.py$")
        self.assertIn(f"main branch: main at {self.main_tip()} conflicts with", result.stdout)
        self.assertEqual(self.origin_head(), self.head)
        self.assertEqual(answer["outcome"], "a person merges")
        self.assertEqual(self.checks_log(), [])
        self.assertEqual(len(self.containers("developer")), 2)
        self.assertIn("answer: the changes of the failed answer stay on the local branch run/7-answer-", result.stdout)
        self.assert_back()

        # A run whose turn resolves the conflict, then a run whose turn does not.
        for resolves in (True, False):
            with self.subTest(resolves=resolves):
                self.setUp()
                self.turn_on()
                self.as_run()
                base = self.main_tip()
                second = {"app.py": "print('both')\n"} if resolves else {"app.py": marks}
                result = self.local(FAKE_CHANGES=json.dumps([{"app.py": "print('run')\n"}, second]),
                                    FAKE_MOVE=json.dumps([{"app.py": "print('main')\n"}]))
                tip = self.main_tip()
                self.assertNotEqual(tip, base)
                self.assertEqual(len(self.containers("developer")), 2)
                agent = self.git("rev-parse", "run/7").strip()
                if resolves:
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    pushed = self.origin_head()
                    self.assertEqual(pushed, agent)
                    first, moved = self.parents(pushed)
                    self.assertEqual(moved, tip)
                    self.assertEqual(self.parents(first), [base])
                    self.assertEqual(self.git("show", f"{pushed}:app.py", cwd=self.origin), "print('both')\n")
                    self.assertEqual([c["head"] for c in self.checks_log()], [pushed])
                    self.assertEqual(self.run_records()[-1]["main_merge"]["commit"], pushed)
                else:
                    self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
                    self.assertIn("outcome: a person merges", result.stdout)
                    self.assertIn(f"merge: a person merges: the main branch main conflicts with the head commit "
                                  f"{agent}: app.py", result.stdout)
                    self.assertNotIn("reason: ", result.stdout)
                    self.assertEqual(self.git("for-each-ref", "refs/heads/run", cwd=self.origin), "")
                    self.assertFalse([a for a in self.calls(self.gh_log) if a[:2] == ["pr", "create"]])
                    # The commit of the agent stays on the local branch run/7 only.
                    self.assertEqual(self.git("rev-list", "--parents", "-n", "1", agent).split()[1:], [base])
                    self.assertEqual(self.git("show", f"{agent}:app.py"), "print('run')\n")
                    self.assertEqual(self.checks_log(), [])
                    self.assertEqual(self.run_records()[-1]["outcome"], "a person merges")
                self.assert_back()


class Copy(Temp):
    def test_the_copy_of_the_test_can_fetch_and_compare_the_main_branch(self):
        """work-item-347, check 7: in the temporary copy of the test of the main branch, a fetch of the main branch from
        the clone as the remote passes, the merged commit holds origin/main, the git folder is not shallow, and the
        fetch setting of origin is the default."""
        self.move_main()
        result = self.review(FAKE_NEWEST_CHECK="1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("with no conflict, and each check passes", result.stdout)
        checks = self.checks_log()
        self.assertEqual(len(checks), 1)
        each = checks[0]
        self.assertNotEqual(Path(each["workspace"]), self.clone.resolve())
        self.assertFalse(Path(each["workspace"]).exists())
        self.assertEqual((each["fetch"], each["holds"], each["shallow"]), (0, 0, "false"), each)
        self.assertEqual(each["refspec"], "+refs/heads/*:refs/remotes/origin/*")
        self.assertIn(f"refs/remotes/origin/main {self.main_tip()}", each["refs"])
        self.assertEqual(each["status"], "")
        self.assert_back()

    def move_main(self) -> None:
        other = self.dir / "other"
        subprocess.run(["git", "clone", "-q", "-b", "main", str(self.origin), str(other)], check=True,
                       capture_output=True)
        (other / "other.txt").write_text("other\n")
        self.git("add", ".", cwd=other)
        self.git("-c", "user.name=ann", "-c", "user.email=ann@example.invalid", "commit", "-q", "-m", "moves", cwd=other)
        self.git("push", "-q", "origin", "main", cwd=other)
        self.git("fetch", "-q", "origin")
        self.git("merge", "-q", "--ff-only", "origin/main")

    def review(self, **extra: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                               "--issue", "7", "--review"], capture_output=True, text=True, check=False,
                              stdin=subprocess.DEVNULL, env=self.env(**extra))


class Contract(Temp):
    def test_a_value_that_is_not_a_flag_is_refused(self):
        """work-item-347, check 9: the contract checks and a command of the local run refuse a value that is not a flag,
        each with a line that names the field."""
        self.set_contract('answer_start = "factory"\n', 'answer_start = "factory"\nnewest_main = "yes"\n')
        checked = subprocess.run([sys.executable, str(ROOT / "charter" / "scripts" / "charter_check.py"), "all",
                                  str(self.contract)], capture_output=True, text=True, check=False, env=self.env())
        self.assertNotEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertIn("run.newest_main", checked.stdout + checked.stderr)
        for more in ((), ("--answer",), ("--review",), ("--verdict",)):
            with self.subTest(command=more):
                result = subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root",
                                         str(self.clone), "--issue", "7", *more], capture_output=True, text=True,
                                        check=False, stdin=subprocess.DEVNULL, env=self.env())
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(f"refused: {self.contract}: field run.newest_main: expected true or false",
                              result.stdout + result.stderr)
                self.assertEqual(self.containers("developer"), [])
        # A flag reads, and no value reads as false.
        self.assertTrue(self.read(True))
        self.assertFalse(self.read(False))
        self.assertFalse(self.read(None))

    def read(self, value: bool | None) -> bool:
        path = self.dir / "flag.toml"
        line = "" if value is None else f"newest_main = {str(value).lower()}\n"
        path.write_text(f"[run]\n{line}")
        return cl.newest_main_on(path)


class Documents(unittest.TestCase):
    def test_the_schema_the_template_the_documents_and_the_version(self):
        """work-item-347, check 9."""
        schema = cc.load_toml(ROOT / "charter" / "schema" / "contract.toml")
        field = schema["fields"]["run.newest_main"]
        self.assertEqual(field["kind"], "flag")
        self.assertIn("local run only", field["note"])
        template = (ROOT / "charter" / "templates" / "person.toml").read_text()
        self.assertIn("# newest_main = true\n", template)
        self.assertNotIn("\nnewest_main", template)
        contract = (ROOT / "docs" / "contract.md").read_text()
        rows = [line for line in contract.splitlines() if line.startswith("| `run.")]
        self.assertEqual([row.split("`")[1] for row in rows][-2:], ["run.mode", "run.newest_main"])
        flat = " ".join(contract.split())
        self.assertIn("The main branch can move again between the merge of the program and the fetch of the check "
                      "command: the check then fails", flat)
        self.assertIn("a person starts the step again", flat)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("With the field `run.newest_main` of the contract of a person, the checks of a run and of an "
                      "answer run on a commit that holds the newest main branch", product)
        decisions = (ROOT / "docs" / "decisions.md").read_text().splitlines()
        ids = [line.split("|")[1].strip() for line in decisions if line.startswith("| B")]
        self.assertEqual(ids[ids.index("B40") + 1], "B41")
        row = next(line for line in decisions if line.startswith("| B41 |"))
        self.assertTrue(row.rstrip().endswith("| 2026-12-31 |"))
        self.assertIn("not a rebase", row)
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        self.assertGreaterEqual(tuple(int(x) for x in versions.pop().split(".")), (0, 5, 32))
        self.assertEqual(os.path.basename(__file__), "test_newest_main_before_the_checks.py")


if __name__ == "__main__":
    unittest.main()
