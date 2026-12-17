"""Tests of the verdict of a local run: `charter-local --verdict`, the checks on the head commit, the decision of
`charter_gate.gate_verdict` on facts from the folder of the person, the evidence record as a file in `evidence/` of
that folder, and the merge under the login of the person when the tier gives it to `agent`. A fake `gh` and a fake
`docker` stand on the path, as in the tests of the answers of a local run: the fake `docker` runs or fails a check
command by its text, and the fake `gh` records each call and answers `pr view` and `pr merge`. The reports and the
records are fixtures in the folder of the person, and the origin is a bare git repo in a temporary folder. No
container starts and no network is used. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
GATE_SCRIPT = ROOT / "charter" / "scripts" / "charter_gate.py"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import built_record  # noqa: E402
import charter_check as cc  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_local as cl  # noqa: E402

MARKER = "<!-- charter-code-review -->"
CLAUDE_VALUE = "fake-claude-" + "value-4"
TOKENS = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
TITLE = "A person sees a greeting"
ISSUE_BODY = ("## Goal\n\nA greeting.\n\n## Acceptance checks\n\n1. The app prints a greeting.\n\n"
              "## Out of scope\n\nColours.\n")
URL = "https://github.com/bob/app/pull/12"
QUALITY = "python3 -m unittest"
STAMP = "20261210T000000000000Z"
OTHER = "b" * 40
DROPPED = "Dropped finding: the name is short: the issue names this name"
PERSON_PREFIX = "merge: a person merges: "

# The fake gh. `pr view` with the field `mergeable` answers the state of the change request for the wait before the
# merge: the states of FAKE_MERGEABLE, separated by commas, one for each ask in order, the last one again after the
# end; a state with the prefix `old:` names the head commit of before, else the head commit is `run/7` of the origin.
# With no FAKE_MERGEABLE each answer is `MERGEABLE`. With FAKE_MERGEABLE set, `pr merge` is refused, as the code host
# refuses it, until the last answer was `MERGEABLE` at `run/7` of the origin.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
args = sys.argv[1:]
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")

def asked():
    with open(os.environ["FAKE_GH_LOG"]) as log:
        return sum(1 for line in log if "mergeable" in line and json.loads(line)[:2] == ["pr", "view"])

def state(n):
    states = os.environ.get("FAKE_MERGEABLE", "MERGEABLE").split(",")
    value = states[min(max(n - 1, 0), len(states) - 1)]
    if value.startswith("old:"):
        return os.environ["FAKE_PR_HEAD"], value[len("old:"):]
    head = subprocess.run(["git", "-C", os.environ["FAKE_ORIGIN"], "rev-parse", "refs/heads/run/7"],
                          capture_output=True, text=True).stdout.strip()
    return head, value

if args[:2] == ["pr", "view"] and "--json" in args and "mergeable" in args[args.index("--json") + 1]:
    head, value = state(asked())
    print(json.dumps({"headRefOid": head, "mergeable": value}))
elif args[:2] == ["api", "user"]:
    print("bob")
elif args[:2] == ["issue", "view"]:
    print(json.dumps({"number": 7, "title": os.environ["FAKE_TITLE"], "body": os.environ["FAKE_BODY"], "state": "OPEN"}))
elif args[:2] == ["pr", "view"]:
    print(json.dumps({"number": 12, "state": os.environ.get("FAKE_PR_STATE", "OPEN"), "url": os.environ["FAKE_URL"],
                      "headRefOid": os.environ["FAKE_PR_HEAD"], "baseRefName": "main"}))
elif args[:2] == ["pr", "merge"]:
    code = int(os.environ.get("FAKE_MERGE_CODE", "0"))
    if code:
        print("the head branch was modified", file=sys.stderr)
    elif os.environ.get("FAKE_MERGEABLE"):
        n = asked()
        head, value = state(n)
        if not n or value != "MERGEABLE" or head != args[args.index("--match-head-commit") + 1]:
            print("GraphQL: Pull Request is not mergeable (mergePullRequest)", file=sys.stderr)
            code = 1
    sys.exit(code)
else:
    sys.exit(3)
'''

# The fake docker. A container with --check runs the check: it fails when the command holds the text of FAKE_FAIL, or
# when FAKE_FAIL_MERGE is set and the commit of the clone is a merge commit. Each other container is an error: the
# verdict starts no agent.
FAKE_DOCKER = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
args = sys.argv[1:]
with open(os.environ["FAKE_DOCKER_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
if "--check" not in args:
    sys.exit(9)
command = args[args.index("--check") + 1]
mount = next(args[i + 1] for i, a in enumerate(args) if a == "--mount" and ",target=/workspace" in args[i + 1])
source = mount.split(",")[1].split("=", 1)[1]
parents = subprocess.run(["git", "-C", source, "rev-list", "--parents", "-n", "1", "HEAD"], capture_output=True,
                         text=True).stdout.split()
fail = os.environ.get("FAKE_FAIL")
if (fail and fail in command) or (os.environ.get("FAKE_FAIL_MERGE") and len(parents) > 2):
    print("FAILED: " + command)
    sys.exit(1)
open(os.path.join(source, "left-by-the-check.txt"), "w").write("x")
print("OK: " + command)
'''


def report_text(commit: str, severity: str, unread: str = "none", drops: str | None = None) -> str:
    rows = "" if severity == "none" else f"| 1 | app.py:1 | The greeting has no test. | {severity} |\n"
    drop_line = f"Dropped findings of the agent: {drops}\n\n" if drops else ""
    return (f"{MARKER}\nCommit: {commit}\n\n## Findings\n\n| # | where | finding | severity |\n|---|---|---|---|\n{rows}\n"
            f"{drop_line}Files not read: {unread}\n\nHighest open severity: {severity}\n")


class Temp(unittest.TestCase):
    """A clone with a bare origin, the change request of `run/7` pushed to it, the folder of a person beside it with
    the record of the run, and the fake tools."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()  # the program prints resolved paths; on macOS TMPDIR is a link
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.clone, self.folder, self.home = self.dir / "clone", self.dir / "person", self.dir / "home"
        self.origin, self.fake = self.dir / "origin.git", self.dir / "fake"
        for path in (self.clone, self.home, self.fake):
            path.mkdir()
        self.gh_log, self.docker_log = self.dir / "gh.log", self.dir / "docker.log"
        (self.clone / "app.py").write_text("print('app')\n")
        (self.clone / "README.md").write_text("The app.\n")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "bob")
        self.git("config", "user.email", "bob@example.invalid")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "one")
        subprocess.run(["git", "init", "-q", "--bare", str(self.origin)], check=True)
        self.git("remote", "add", "origin", str(self.origin))
        self.git("push", "-q", "origin", "main")
        self.git("checkout", "-q", "-b", "run/7")
        (self.clone / "app.py").write_text("print('hello')\n")
        self.git("commit", "-q", "-am", TITLE)
        self.git("push", "-q", "origin", "run/7")
        self.git("checkout", "-q", "main")
        self.head = self.git("rev-parse", "run/7").strip()
        result = subprocess.run([str(BIN / "charter-person"), "--folder", str(self.folder), "--target", str(self.clone),
                                 "--repo", "App", "--person", "bob", "--quality", QUALITY, "--instructions", "README.md",
                                 "--isolation", "container"],
                                capture_output=True, text=True, check=False, env=self.env())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.contract = self.folder / "charter.toml"
        built_record.write(self.contract)
        (self.fake / "gh").write_text(FAKE_GH)
        (self.fake / "docker").write_text(FAKE_DOCKER)
        for path in self.fake.iterdir():
            path.chmod(0o755)
        self.write_run_record()

    # -- fixtures --

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return subprocess.run(["git", *args], cwd=cwd or self.clone, capture_output=True, text=True,
                              check=True).stdout

    def env(self, **extra: str) -> dict:
        env = {key: value for key, value in os.environ.items() if key not in TOKENS and not key.startswith("GIT_")}
        return {**env, "HOME": str(self.home), "PATH": f"{self.fake}:{os.environ['PATH']}",
                "CLAUDE_CODE_OAUTH_TOKEN": CLAUDE_VALUE, "FAKE_GH_LOG": str(self.gh_log),
                "FAKE_DOCKER_LOG": str(self.docker_log), "FAKE_TITLE": TITLE, "FAKE_BODY": ISSUE_BODY,
                "FAKE_PR_HEAD": self.head, "FAKE_URL": URL, "FAKE_ORIGIN": str(self.origin), **extra}

    def agent_tier(self, blocks: bool = True) -> None:
        self.set_contract('approver = "leader"', 'approver = "agent"')
        if blocks:
            self.set_contract("code_blocks = false", "code_blocks = true")

    def set_contract(self, old: str, new: str) -> None:
        text = self.contract.read_text()
        self.assertIn(old, text)
        self.contract.write_text(text.replace(old, new))

    def write_report(self, commit: str, severity: str, **more: str) -> Path:
        folder = self.folder / "reviews"
        folder.mkdir(exist_ok=True)
        path = folder / f"{STAMP}-issue-7-{commit}.md"
        path.write_text(report_text(commit, severity, **more))
        return path

    def write_run_record(self) -> None:
        folder = self.folder / "records"
        folder.mkdir(exist_ok=True)
        (folder / f"{STAMP}-issue-7.json").write_text(json.dumps({
            "issue": 7, "branch": "run/7", "outcome": "published", "reason": "", "turns": 3, "duration_seconds": 9.0,
            "cost_usd": 0.25, "commit": self.head, "url": URL, "started": "2026-12-10T00:00:00+00:00"}))

    def write_answer_record(self, lines: list[str]) -> None:
        (self.folder / "records" / f"20261209T000000000000Z-issue-7-answer.json").write_text(json.dumps({
            "issue": 7, "branch": "run/7", "outcome": "answered", "reason": "", "kind": "answer", "round": 1,
            "answered": "c" * 40, "answers": lines, "commit": self.head, "turns": 2, "duration_seconds": 5.0,
            "cost_usd": 0.1, "url": URL, "started": "2026-12-09T00:00:00+00:00"}))

    def move_main(self, path: str = "README.md", text: str = "The app, moved.\n") -> str:
        """A commit on the main branch of the origin after the merge base."""
        work = self.dir / "other"
        subprocess.run(["git", "clone", "-q", "-b", "main", str(self.origin), str(work)], check=True, capture_output=True)
        (work / path).write_text(text)
        for args in (["-c", "user.name=carol", "-c", "user.email=carol@example.invalid", "commit", "-q", "-am", "moved"],
                     ["push", "-q", "origin", "main"]):
            subprocess.run(["git", *args], cwd=work, check=True, capture_output=True)
        return self.git("rev-parse", "main", cwd=self.origin).strip()

    # -- runs and reads --

    def verdict(self, *more: str, env: dict | None = None, **extra: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                               "--issue", "7", "--verdict", *more], capture_output=True, text=True, check=False,
                              stdin=subprocess.DEVNULL, env=env or self.env(**extra))

    def calls(self, log: Path) -> list[list[str]]:
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def merges(self) -> list[list[str]]:
        return [args for args in self.calls(self.gh_log) if args[:2] == ["pr", "merge"]]

    def evidence(self) -> list[Path]:
        folder = self.folder / "evidence"
        return sorted(folder.glob("*.json")) if folder.is_dir() else []

    def record(self) -> dict:
        found = self.evidence()
        self.assertEqual(len(found), 1, found)
        self.assertRegex(found[0].name, r"^\d{8}T\d{6}\d+Z-issue-7\.json$")
        return json.loads(found[0].read_text())

    def origin_head(self) -> str:
        return self.git("rev-parse", "run/7", cwd=self.origin).strip()

    def origin_refs(self) -> str:
        return self.git("for-each-ref", "--format=%(refname) %(objectname)", cwd=self.origin)

    def assert_back(self) -> None:
        self.assertEqual(self.git("status", "--porcelain", "--ignored"), "")
        self.assertEqual(self.git("symbolic-ref", "--short", "HEAD").strip(), "main")

    def assert_reads_only(self, merge: bool) -> None:
        reads = (["api", "user"], ["issue", "view"], ["pr", "view"])
        allowed = reads + ((["pr", "merge"],) if merge else ())
        calls = self.calls(self.gh_log)
        self.assertTrue(calls)
        self.assertFalse([a for a in calls if a[:2] not in [list(x) for x in allowed]], calls)
        self.assertFalse([a for a in calls if any(flag in a for flag in ("-X", "--method", "-f", "-F", "--input"))], calls)


class Merge(Temp):
    def test_a_ready_change_of_an_agent_tier_is_merged_under_the_login_of_the_person(self):
        """work-item-238, check 1."""
        self.agent_tier()
        self.write_report(self.head, "none")
        refs = self.origin_refs()
        result = self.verdict()
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, out)
        self.assertEqual(result.stdout.splitlines()[0], "ready")
        record = self.record()
        self.assertEqual(record["verdict"], "ready")
        self.assertIs(record["merge_by_verdict"], True)
        self.assertEqual(record["head_commit"], self.head)
        self.assertEqual(record["merge_outcome"], "merged")
        self.assertEqual(record["checks"], {QUALITY: "pass"})
        self.assertIsNone(record["update_commit"])
        self.assertEqual(self.merges(), [["pr", "merge", "12", "--merge", "--match-head-commit", self.head]])
        self.assertIn(f"merge: merged at {self.head}; change request: {URL}; evidence record: {self.evidence()[0]}",
                      result.stdout)
        # The main branch did not move: no push.
        self.assertEqual(self.origin_refs(), refs)
        self.assert_back()


class Tier(Temp):
    def test_each_other_tier_and_a_change_that_is_not_ready_leave_the_merge_to_a_person(self):
        """work-item-238, check 2."""
        # The tier of the template: a person merges, exit 3.
        self.write_report(self.head, "none")
        result = self.verdict()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual(result.stdout.splitlines()[0], "ready")
        self.assertEqual(self.merges(), [])
        lines = [line for line in result.stdout.splitlines() if line.startswith(PERSON_PREFIX)]
        self.assertEqual(len(lines), 1, result.stdout)
        self.assertIn("the approver of the tier is leader", lines[0])
        self.assertTrue(lines[0].endswith(f"; change request: {URL}; evidence record: {self.evidence()[0]}"), lines[0])
        record = self.record()
        self.assertEqual((record["verdict"], record["merge_by_verdict"], record["merge_outcome"], record["tier"]),
                         ("ready", False, "a person merges", "all"))
        self.assert_back()
        # An agent tier with a change that is not ready: no merge, exit 1, the record with its reasons.
        cases = (
            ("open at the threshold", dict(commit=None, severity="high"), {}, "not ready",
             "highest open severity high"),
            ("another commit", dict(commit=OTHER, severity="none"), {}, "waits", "code review"),
            ("a failed quality command", dict(commit=None, severity="none"), {"FAKE_FAIL": "unittest"}, "not ready",
             "checks not passed"),
        )
        for name, report, extra, verdict, reason in cases:
            with self.subTest(case=name):
                self.setUp()
                self.agent_tier()
                self.write_report(report["commit"] or self.head, report["severity"])
                result = self.verdict(**extra)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertEqual(self.merges(), [])
                record = self.record()
                self.assertEqual(record["verdict"], verdict)
                self.assertNotEqual(record["verdict"], "ready")
                self.assertIs(record["merge_by_verdict"], False)
                self.assertEqual(record["merge_outcome"], "a person merges")
                self.assertTrue(any(reason in r for r in record["reasons"]), record["reasons"])
                self.assertIn(PERSON_PREFIX, result.stdout)
                self.assert_back()


class Decision(Temp):
    def local_facts(self, fail: bool) -> dict:
        """The facts that the program builds from the folder of the person, with the clone at the head commit."""
        start = cl.Start(self.contract, self.clone, 7)
        pr = {"number": 12, "state": "OPEN", "headRefOid": self.head, "baseRefName": "main", "url": URL}
        base = self.git("merge-base", "main", self.head).strip()
        self.git("checkout", "-q", "--detach", self.head)
        try:
            return cl.verdict_facts(start, pr, {"state": "OPEN"}, base, self.head, {QUALITY: "fail" if fail else "pass"})
        finally:
            self.git("checkout", "-q", "main")

    def test_the_local_verdict_takes_the_decision_of_today(self):
        """work-item-238, check 3."""
        cases = (
            # name, the contract, the report, the answer lines, a failed check, the verdict, merge_by_verdict
            ("ready in an agent tier", "agent", dict(severity="none"), None, False, "ready", True),
            ("a tier of a person", "leader", dict(severity="none"), None, False, "ready", False),
            ("the shadow period", "shadow", dict(severity="high"), None, False, "ready", False),
            ("an open report", "agent", dict(severity="medium"), None, False, "not ready", False),
            ("a report on another commit", "agent", dict(severity="none", commit=OTHER), None, False, "waits", False),
            ("files not read", "agent", dict(severity="none", unread="app.py"), None, False, "not ready", False),
            ("a failed quality check", "agent", dict(severity="none"), None, True, "not ready", False),
            ("a dropped finding accepted", "agent", dict(severity="none", drops="1 accepted, 0 not accepted"),
             [DROPPED], False, "ready", True),
            ("a dropped finding not accepted", "agent", dict(severity="none", drops="0 accepted, 1 not accepted"),
             [DROPPED], False, "ready", False),
        )
        for name, tier, report, answers, fail, verdict, merges in cases:
            with self.subTest(case=name):
                self.setUp()
                if tier != "leader":
                    self.agent_tier(blocks=tier == "agent")
                commit = report.pop("commit", None) or self.head
                self.write_report(commit, **report)
                if answers:
                    self.write_answer_record(answers)
                extra = {"FAKE_FAIL": "unittest"} if fail else {}
                result = self.verdict(**extra)
                record = self.record()
                # The facts of the program, from the folder of the person, give the decision of gate_verdict.
                facts = self.local_facts(fail)
                self.assertNotIn("labels", json.dumps(facts[cg.FACT_LINKED_ISSUES]))
                self.assertNotIn("approved", json.dumps(facts[cg.FACT_LINKED_ISSUES]))
                # The dropped findings come from the records of the answers, in the form of the dropped finding of an agent.
                self.assertEqual(facts.get(cg.FACT_DROPPED_FINDINGS) or [],
                                 [cg.AGENT_DROP + line[len("Dropped finding:"):].strip() for line in answers or []])
                e = cc.effective_contract(self.contract, cc.DEFAULT_SCHEMA, None, cc.DEFAULT_CACHE_DIR)
                passed, reasons, detail = cg.gate_verdict(facts, e)
                self.assertEqual(record["reasons"], reasons)
                self.assertEqual(record["merge_by_verdict"], detail[cg.RECORD_MERGE_BY_VERDICT])
                self.assertEqual((record["verdict"], record["merge_by_verdict"]), (verdict, merges), record["reasons"])
                self.assertEqual(result.returncode, 0 if merges else 3 if verdict == "ready" else 1,
                                 result.stdout + result.stderr)
                # The command of the code host gives the same output and the same record for the same facts.
                facts_file, out = self.dir / "facts.json", self.dir / "record.json"
                facts_file.write_text(json.dumps(facts))
                gate = subprocess.run([sys.executable, str(GATE_SCRIPT), "verdict", "--facts", str(facts_file),
                                       "--contract", str(self.contract), "--record", str(out)],
                                      capture_output=True, text=True, check=False)
                self.assertEqual(gate.returncode, 0 if passed else 3 if detail[cg.RECORD_WAITS_FOR] else 1, gate.stdout)
                printed = result.stdout.splitlines()
                first = printed.index(gate.stdout.splitlines()[0])
                self.assertEqual(printed[first:first + len(gate.stdout.splitlines())], gate.stdout.splitlines())
                theirs = json.loads(out.read_text())
                built = cg.build_record(facts, record["verdict"], e.origin, reasons, detail, "", "now")
                local = {"time", "scripts_version", cl.RECORD_URL, cl.RECORD_MERGE, cl.RECORD_UPDATE,
                         cl.RECORD_UPDATE_CHECKS, cl.RECORD_CHECK_SOURCES}
                for each in (theirs, built):
                    self.assertEqual({k: v for k, v in record.items() if k not in local},
                                     {k: v for k, v in each.items() if k not in local})


class Update(Temp):
    def test_a_moved_main_branch_is_taken_in_and_checked_again_before_the_merge(self):
        """work-item-238, check 4."""
        self.agent_tier()
        self.write_report(self.head, "none")
        tip = self.move_main()
        result = self.verdict()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        new = self.origin_head()
        self.assertNotEqual(new, self.head)
        parents = self.git("rev-list", "--parents", "-n", "1", new, cwd=self.origin).split()
        self.assertEqual(parents[1:], [self.head, tip])
        # A push with no force: the head commit of before is an ancestor of the new tip.
        self.assertEqual(self.git("log", "-1", "--format=%an", new, cwd=self.origin).strip(), "bob")
        checks = [a for a in self.calls(self.docker_log) if "--check" in a]
        self.assertEqual(len(checks), 2)
        self.assertEqual(self.merges(), [["pr", "merge", "12", "--merge", "--match-head-commit", new]])
        record = self.record()
        self.assertEqual((record["merge_outcome"], record["update_commit"], record["update_checks"],
                          record["head_commit"]), ("merged", new, {QUALITY: "pass"}, self.head))
        self.assert_back()
        # A failed check on the merge commit, and a main branch that conflicts: nothing pushed, no merge, exit 1.
        for case in ("check", "conflict"):
            with self.subTest(case=case):
                self.setUp()
                self.agent_tier()
                self.write_report(self.head, "none")
                if case == "conflict":
                    self.move_main("app.py", "print('other')\n")
                else:
                    self.move_main()
                result = self.verdict(**({"FAKE_FAIL_MERGE": "1"} if case == "check" else {}))
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertEqual(self.origin_head(), self.head)
                self.assertEqual(self.merges(), [])
                record = self.record()
                self.assertEqual(record["merge_outcome"], "update failed")
                cause = "a check failed on the merge commit" if case == "check" else "conflicts with the head commit"
                lines = [line for line in result.stdout.splitlines() if line.startswith(PERSON_PREFIX)]
                self.assertEqual(len(lines), 1, result.stdout)
                self.assertIn(cause, lines[0])
                if case == "check":
                    self.assertEqual(record["update_checks"], {QUALITY: "fail"})
                    self.assertTrue(record["update_commit"])
                self.assert_back()


class Host(Temp):
    def test_the_verdict_writes_no_check_and_no_comment_on_the_code_host(self):
        """work-item-238, check 5."""
        # An agent tier: the reads, and `pr merge`; no push when the main branch did not move.
        self.agent_tier()
        self.write_report(self.head, "none")
        refs = self.origin_refs()
        self.assertEqual(self.verdict().returncode, 0)
        self.assert_reads_only(merge=True)
        self.assertEqual(self.origin_refs(), refs)
        # A tier of a person: the reads only, and no push.
        self.setUp()
        self.write_report(self.head, "none")
        refs = self.origin_refs()
        self.assertEqual(self.verdict().returncode, 3)
        self.assert_reads_only(merge=False)
        self.assertEqual(self.origin_refs(), refs)
        # The only push is the update: only run/7 of the origin moves.
        self.setUp()
        self.agent_tier()
        self.write_report(self.head, "none")
        self.move_main()
        refs = dict(line.split()[::-1] for line in self.origin_refs().splitlines())
        self.assertEqual(self.verdict().returncode, 0)
        after = dict(line.split()[::-1] for line in self.origin_refs().splitlines())
        moved = {ref for ref in set(refs.values()) | set(after.values())
                 if {v: k for k, v in refs.items()}.get(ref) != {v: k for k, v in after.items()}.get(ref)}
        self.assertEqual(moved, {"refs/heads/run/7"})
        self.assert_reads_only(merge=True)


class Record(Temp):
    def test_the_evidence_record_is_a_file_in_the_folder_of_the_person(self):
        """work-item-238, check 6."""
        self.agent_tier()
        self.write_report(self.head, "high")
        records_before = sorted(p.name for p in (self.folder / "records").iterdir())
        result = self.verdict()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        # The containers of the checks hold no token of Claude.
        docker = self.calls(self.docker_log)
        self.assertEqual(len(docker), 1)
        text = json.dumps(docker)
        for name in ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", CLAUDE_VALUE):
            self.assertNotIn(name, text)
        self.assertIn("--check", docker[0])
        # The record of a verdict that is not ready, in the form of build_record.
        record = self.record()
        form = cg.build_record({cg.FACT_CHANGE_REQUEST: 12, cg.FACT_CHECKS: {}}, "x", "", [], {}, "", "")
        self.assertTrue(set(form) <= set(record), set(form) - set(record))
        self.assertEqual((record["record_form"], record["change_request"], record["head_commit"], record["verdict"],
                          record[cl.RECORD_URL], record[cl.RECORD_MERGE]),
                         (cg.RECORD_FORM, 12, self.head, "not ready", URL, "a person merges"))
        self.assertTrue(record["source"])
        # records/ and the clone hold no evidence record.
        self.assertEqual(sorted(p.name for p in (self.folder / "records").iterdir()), records_before)
        self.assert_back()
        self.assertFalse(list(self.clone.rglob("*issue-7*.json")))
        # --verdict with --review or with --answer is refused, and --skill with --verdict.
        for other in ("--review", "--answer", "--skill"):
            with self.subTest(other=other):
                done = self.verdict(*([other, str(self.dir)] if other == "--skill" else [other]))
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
                self.assertIn("--skill needs" if other == "--skill" else "--verdict is refused with", done.stderr)
        # The verdict needs no token of Claude.
        env = self.env()
        env.pop("CLAUDE_CODE_OAUTH_TOKEN")
        self.assertEqual(self.verdict(env=env).returncode, 1)
        self.assertEqual(len(self.evidence()), 2)
        # No gh or no docker on the path: exit 2, the tool named.
        for missing in ("gh", "docker"):
            with self.subTest(missing=missing):
                path = self.dir / f"path-{missing}"
                path.mkdir()
                for tool in ("python3", "dirname", "git", "gh", "docker"):
                    if tool != missing:
                        found = self.fake / tool if tool in ("gh", "docker") else Path(shutil.which(tool))
                        (path / tool).symlink_to(found)
                done = self.verdict(env=self.env(PATH=str(path)))
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
                self.assertIn(f"cannot run: the tool is not on the path: {missing}", done.stdout + done.stderr)
        # A change request that is not open: refused before any container.
        self.docker_log.unlink()
        for state in ("CLOSED", "MERGED"):
            with self.subTest(state=state):
                done = self.verdict(FAKE_PR_STATE=state)
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertIn(f"refused: the change request of the branch run/7 is not open: its state is {state}",
                              done.stdout)
                self.assertEqual(self.calls(self.docker_log), [])
        # A code host that refuses the merge: the outcome `merge refused`, exit 1.
        self.setUp()
        self.agent_tier()
        self.write_report(self.head, "none")
        done = self.verdict(FAKE_MERGE_CODE="1")
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertEqual(self.record()[cl.RECORD_MERGE], "merge refused")
        self.assertIn("the code host refused the merge", done.stdout)
        self.assert_back()


class Wait(Temp):
    """The wait before the merge, after the push of a merge commit. The verdict runs in this process, so the tests set
    the seconds between two asks to 0 and no test sleeps."""

    def verdict_here(self, tries: int | None = None, **extra: str) -> tuple[int, str]:
        out = io.StringIO()
        patches = [mock.patch.dict(os.environ, self.env(**extra), clear=True),
                   mock.patch.object(cl, "MERGE_WAIT_SECONDS", 0)]
        if tries is not None:
            patches.append(mock.patch.object(cl, "MERGE_WAIT_TRIES", tries))
        with contextlib.ExitStack() as stack:
            for patch in patches:
                stack.enter_context(patch)
            stack.enter_context(contextlib.redirect_stdout(out))
            stack.enter_context(contextlib.redirect_stderr(out))
            try:
                code = cl.main(["--contract", str(self.contract), "--root", str(self.clone), "--issue", "7",
                                "--verdict"])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def asks(self) -> list[list[str]]:
        """The asks of the wait: `pr view` with the field `mergeable`."""
        return [args for args in self.calls(self.gh_log) if args[:2] == ["pr", "view"] and "mergeable" in " ".join(args)]

    def moved(self) -> None:
        self.agent_tier()
        self.write_report(self.head, "none")
        self.move_main()

    def test_the_merge_waits_until_the_code_host_can_merge_the_pushed_commit(self):
        """local-run-on-a-real-computer, check 3."""
        self.moved()
        # The code host gives first the head commit of before, then no state for the pushed commit, then MERGEABLE.
        code, out = self.verdict_here(FAKE_MERGEABLE="old:MERGEABLE,UNKNOWN,MERGEABLE")
        self.assertEqual(code, 0, out)
        new = self.origin_head()
        self.assertNotEqual(new, self.head)
        self.assertEqual(self.asks(), [["pr", "view", "12", "--json", "headRefOid,mergeable"]] * 3)
        self.assertEqual(self.merges(), [["pr", "merge", "12", "--merge", "--match-head-commit", new]])
        calls = self.calls(self.gh_log)
        self.assertLess(max(i for i, a in enumerate(calls) if a in self.asks()), calls.index(self.merges()[0]))
        waits = [line for line in out.splitlines() if line.startswith("verdict: the merge waits")]
        self.assertEqual(waits, [f"verdict: the merge waits until the code host gives the state of {new}, up to 0 seconds"])
        self.assertLess(out.index(f"is pushed to run/7 of origin"), out.index(waits[0]))
        record = self.record()
        self.assertEqual((record["merge_outcome"], record["update_commit"]), ("merged", new))
        self.assertIn(f"merge: merged at {new}; change request: {URL}", out)
        self.assert_back()

    def test_a_conflict_that_the_code_host_reports_merges_nothing(self):
        """local-run-on-a-real-computer, check 4."""
        self.moved()
        code, out = self.verdict_here(FAKE_MERGEABLE="UNKNOWN,CONFLICTING,MERGEABLE")
        self.assertEqual(code, 1, out)
        new = self.origin_head()
        self.assertEqual(len(self.asks()), 2, "the wait ends at the conflict")
        self.assertEqual(self.merges(), [])
        record = self.record()
        self.assertEqual((record["merge_outcome"], record["update_commit"]), ("merge refused", new))
        lines = [line for line in out.splitlines() if line.startswith(PERSON_PREFIX)]
        self.assertEqual(lines, [f"{PERSON_PREFIX}the code host reports a conflict at {new}; change request: {URL}; "
                                 f"evidence record: {self.evidence()[0].resolve()}"])
        self.assert_back()

    def test_at_the_limit_the_merge_is_asked_one_time(self):
        """local-run-on-a-real-computer, check 5."""
        # The default wait is about one minute.
        self.assertTrue(45 <= (cl.MERGE_WAIT_TRIES - 1) * cl.MERGE_WAIT_SECONDS <= 75,
                        (cl.MERGE_WAIT_TRIES, cl.MERGE_WAIT_SECONDS))
        self.moved()
        code, out = self.verdict_here(tries=4, FAKE_MERGEABLE="UNKNOWN")
        self.assertEqual(code, 1, out)
        new = self.origin_head()
        self.assertEqual(len(self.asks()), 4)
        self.assertEqual(self.merges(), [["pr", "merge", "12", "--merge", "--match-head-commit", new]])
        # The result of the merge is reported as before the wait: the code host refused it.
        self.assertEqual(self.record()["merge_outcome"], "merge refused")
        lines = [line for line in out.splitlines() if line.startswith(PERSON_PREFIX)]
        self.assertEqual(len(lines), 1, out)
        self.assertIn(f"the code host refused the merge at {new}: GraphQL: Pull Request is not mergeable", lines[0])
        self.assert_back()

    def test_with_a_main_branch_that_did_not_move_the_merge_does_not_wait(self):
        """local-run-on-a-real-computer, check 6."""
        self.agent_tier()
        self.write_report(self.head, "none")
        code, out = self.verdict_here()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.asks(), [])
        self.assertNotIn("the merge waits", out)
        self.assertEqual(self.merges(), [["pr", "merge", "12", "--merge", "--match-head-commit", self.head]])
        self.assertEqual(self.record()["merge_outcome"], "merged")
        self.assert_back()


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents_of_the_wait(self):
        """local-run-on-a-real-computer, check 7."""
        core = json.loads((ROOT / "charter" / ".claude-plugin" / "plugin.json").read_text())["version"]
        practices = json.loads((ROOT / "charter-practices" / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertEqual(core, practices)
        self.assertGreater(tuple(int(part) for part in core.split(".")), (0, 3, 68))
        contract = " ".join((ROOT / "docs" / "contract.md").read_text().split())
        for words in ("`gh pr view <number> --json headRefOid,mergeable`", "the code host reports a conflict at",
                      "the error stream"):
            self.assertIn(words, contract)
        decisions = " ".join((ROOT / "docs" / "decisions.md").read_text().split())
        rows = [line for line in decisions.split("| B") if "waits" in line and "`MERGEABLE`" in line]
        self.assertTrue(rows)
        self.assertIn("a wait of up to one minute", cl.__doc__)

    def test_the_template_the_version_and_the_documents(self):
        """work-item-238, check 7."""
        template = (ROOT / "charter" / "templates" / "person.toml").read_text()
        self.assertRegex(template, r'(?m)^# .*\n(# .*\n)*\[tiers\.all\]\npaths = \["\*\*"\]\nreview = "deep"\n'
                                   r'approver = "leader"\napprovals = 1$')
        self.assertRegex(template, r"(?m)^# .*\ncode_blocks = false$")
        work = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        clone, folder = work / "clone", work / "person"
        clone.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=clone, check=True)
        done = subprocess.run([str(BIN / "charter-person"), "--folder", str(folder), "--target", str(clone), "--repo",
                               "App", "--person", "bob", "--quality", QUALITY, "--isolation", "container"],
                              capture_output=True, text=True,
                              check=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        done = subprocess.run([str(BIN / "charter-check"), "all", str(folder / "charter.toml"), "--root", str(clone)],
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        values = cc.effective_contract(folder / "charter.toml", cc.DEFAULT_SCHEMA, None, cc.DEFAULT_CACHE_DIR).values
        self.assertEqual((values.get("tiers.all.approver"), values.get("review.code_blocks")), ("leader", False))
        core = json.loads((ROOT / "charter" / ".claude-plugin" / "plugin.json").read_text())["version"]
        practices = json.loads((ROOT / "charter-practices" / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertEqual(core, practices)
        self.assertGreater(tuple(int(part) for part in core.split(".")), (0, 3, 66))
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("The verdict of a local run", product)
        self.assertIn("`--verdict`", product)
        contract = (ROOT / "docs" / "contract.md").read_text()
        self.assertIn("`--verdict`", contract)
        self.assertIn("`evidence/`", contract)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertRegex(decisions, r"(?m)^\| [A-Z]\d+ \|[^\n]*[Tt]he evidence record of a local run is a file in the "
                                    r"folder of the person")


if __name__ == "__main__":
    unittest.main()
