"""Tests of the kept result of the check commands of a local run: each run of the check commands on a commit keeps its
result in `check-results/<commit>.json` of the folder of the person; an answer that changed no path and the verdict use
the kept result of the head commit again, and run no check command, only when the commit, the list of the commands in
its order, and the kind of the isolation are the same and each command passed. A fake `gh` and a fake `docker` stand on
the path, as in the tests of the answers, of the verdict, and of the lines of a local run: the fake `gh` serves the
issue, the change request of `run/7` with the tip of that branch in the bare origin, and the merge; the fake `docker`
tells the reviewer by its `/review` mount, the developer by no `--check`, and a check by `--check`; each check writes one
line, its command and the commit of its folder, into a file, so a test counts the runs of the check commands. No
container starts and no network is used. Intent: work-item-307. Run: python3 -m unittest discover -s tests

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
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import built_record  # noqa: E402
import charter_local as cl  # noqa: E402

CLAUDE_VALUE = "fake-claude-" + "value-307"
TOKENS = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
TITLE = "A person sees a greeting"
URL = "https://github.com/bob/app/pull/7"
UNIT, LINT = "python3 -m unittest", "python3 lint.py"
DROPPED = "Dropped finding: the name is short: the issue names this name"
MARKER = "<!-- charter-code-review -->"
FLAG_ON = "\n[lines]\non = true\ncount = 1\n"
KEPT_LINE = "{prefix}: check: {command}: pass on {commit}, kept from the step {step}; not run again"

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
args = sys.argv[1:]
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
body = "## Goal\n\nA greeting.\n\n## Acceptance checks\n\n1. The app prints a greeting.\n\n## Out of scope\n\nColours.\n"
if args[:2] == ["api", "user"]:
    print("bob")
elif args[:2] == ["issue", "view"]:
    print(json.dumps({"number": 7, "title": os.environ["FAKE_TITLE"], "body": body, "state": "OPEN"}))
elif args[:2] == ["pr", "create"]:
    print(os.environ["FAKE_URL"])
elif args[:2] == ["pr", "view"]:
    head = subprocess.run(["git", "-C", os.environ["FAKE_ORIGIN"], "rev-parse", "--verify", "--quiet",
                           "refs/heads/run/7"], capture_output=True, text=True).stdout.strip()
    if not head:
        print("no pull requests found for branch", file=sys.stderr)
        sys.exit(1)
    if "mergeable" in args[args.index("--json") + 1]:
        print(json.dumps({"headRefOid": head, "mergeable": "MERGEABLE"}))
    else:
        print(json.dumps({"number": 7, "state": "OPEN", "url": os.environ["FAKE_URL"], "headRefOid": head,
                          "baseRefName": "main", "title": os.environ["FAKE_TITLE"], "body": "Closes #7"}))
elif args[:2] == ["pr", "merge"]:
    pass
else:
    sys.exit(3)
'''

# The fake docker. The reviewer (a `/review` mount) prints a report of the head commit of its folder, with the n-th
# severity of FAKE_SEVERITIES, the last one after the list. A check (`--check`) writes one line, its command and the
# commit of its folder, into FAKE_CHECKS, and fails when its command holds the text of FAKE_FAIL. Each other container
# is the developer: it writes the files of FAKE_CHANGES into its folder and prints a result with FAKE_ANSWERS.
FAKE_DOCKER = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
args = sys.argv[1:]
mounts = {}
for i, a in enumerate(args):
    if a == "--mount":
        parts = dict(p.split("=", 1) for p in args[i + 1].split(",") if "=" in p)
        mounts[parts.get("target")] = parts.get("source")
workspace = mounts["/workspace"]
head = subprocess.run(["git", "-C", workspace, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()

def count(name):
    path = os.path.join(os.environ["FAKE_STATE"], name)
    n = int(open(path).read()) if os.path.exists(path) else 0
    open(path, "w").write(str(n + 1))
    return n

if "/review" in mounts:
    severities = json.loads(os.environ.get("FAKE_SEVERITIES", '["none"]'))
    severity = severities[min(count("reviewer"), len(severities) - 1)]
    rows = "" if severity == "none" else "| 1 | app.py:1 | The greeting has no test. | %s |\n" % severity
    report = ("<!-- charter-code-review -->\nCommit: %s\n\n## Findings\n\n| # | where | finding | severity |\n"
              "|---|---|---|---|\n%s\nFiles not read: none\n\nHighest open severity: %s" % (head, rows, severity))
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": report}))
elif "--check" in args:
    command = args[args.index("--check") + 1]
    with open(os.environ["FAKE_CHECKS"], "a") as log:
        log.write(json.dumps([command, head]) + "\n")
    fail = os.environ.get("FAKE_FAIL")
    if fail and fail in command:
        print("FAILED: " + command)
        sys.exit(1)
    print("OK: " + command)
else:
    for path, text in json.loads(os.environ.get("FAKE_CHANGES", "{}")).items():
        with open(os.path.join(workspace, path), "w") as handle:
            handle.write(text)
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False,
                      "result": "The change.\n" + os.environ.get("FAKE_ANSWERS", ""),
                      "num_turns": 4, "duration_ms": 12000, "total_cost_usd": 0.3}))
'''


def report_text(commit: str, severity: str) -> str:
    rows = "" if severity == "none" else f"| 1 | app.py:1 | The greeting has no test. | {severity} |\n"
    return (f"{MARKER}\nCommit: {commit}\n\n## Findings\n\n| # | where | finding | severity |\n|---|---|---|---|\n{rows}\n"
            f"Files not read: none\n\nHighest open severity: {severity}\n")


class Temp(unittest.TestCase):
    """A clone with a bare origin, the folder of a person beside it with the check commands of QUALITY, and the fake
    tools. `published` runs the run step of issue 7, which pushes `run/7` and opens its change request."""

    QUALITY = (UNIT,)

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.clone, self.folder, self.home = self.dir / "clone", self.dir / "person", self.dir / "home"
        self.origin, self.fake, self.state = self.dir / "origin.git", self.dir / "fake", self.dir / "state"
        for path in (self.clone, self.home, self.fake, self.state):
            path.mkdir()
        self.gh_log, self.checks_log = self.dir / "gh.log", self.dir / "checks.log"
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
        quality = [arg for command in self.QUALITY for arg in ("--quality", command)]
        result = subprocess.run([str(BIN / "charter-person"), "--folder", str(self.folder), "--target", str(self.clone),
                                 "--repo", "App", "--person", "bob", *quality, "--instructions", "README.md",
                                 "--isolation", "container"],
                                capture_output=True, text=True, check=False, env=self.env())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.contract = self.folder / "charter.toml"
        built_record.write(self.contract)
        (self.fake / "gh").write_text(FAKE_GH)
        (self.fake / "docker").write_text(FAKE_DOCKER)
        for path in self.fake.iterdir():
            path.chmod(0o755)

    # -- fixtures --

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return subprocess.run(["git", *args], cwd=cwd or self.clone, capture_output=True, text=True,
                              check=True).stdout

    def env(self, **extra: str) -> dict:
        env = {key: value for key, value in os.environ.items() if key not in TOKENS and not key.startswith("GIT_")}
        return {**env, "HOME": str(self.home), "PATH": f"{self.fake}:{os.environ['PATH']}",
                "CLAUDE_CODE_OAUTH_TOKEN": CLAUDE_VALUE, "FAKE_GH_LOG": str(self.gh_log),
                "FAKE_CHECKS": str(self.checks_log), "FAKE_STATE": str(self.state), "FAKE_TITLE": TITLE,
                "FAKE_URL": URL, "FAKE_ORIGIN": str(self.origin), **extra}

    def set_contract(self, old: str, new: str) -> None:
        text = self.contract.read_text()
        self.assertIn(old, text)
        self.contract.write_text(text.replace(old, new))

    def lines_on(self) -> None:
        self.contract.write_text(self.contract.read_text() + FLAG_ON)

    def local(self, *more: str, **extra: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                               *more], capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL,
                              env=self.env(**extra))

    def published(self) -> str:
        """The run step of issue 7: one change of the agent, the check commands on its commit, the push, and the
        change request. Returns the head commit."""
        result = self.local("--issue", "7", FAKE_CHANGES=json.dumps({"app.py": "print('hello')\n"}))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("outcome: published", result.stdout)
        return self.origin_head()

    def answer(self, changes: dict | None = None, **extra: str) -> subprocess.CompletedProcess:
        """The answers: the first review gives `medium`, the answer drops the finding (or changes `changes`), and the
        review after it gives `none`."""
        return self.local("--issue", "7", "--answer", FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=DROPPED,
                          FAKE_CHANGES=json.dumps(changes or {}), **extra)

    def verdict(self, *more: str, **extra: str) -> subprocess.CompletedProcess:
        return self.local("--issue", "7", "--verdict", *more, **extra)

    def origin_head(self) -> str:
        return self.git("rev-parse", "run/7", cwd=self.origin).strip()

    def runs(self) -> list[list[str]]:
        """Each run of a check command: its command and the commit of its folder."""
        return ([json.loads(line) for line in self.checks_log.read_text().splitlines()]
                if self.checks_log.exists() else [])

    def kept_path(self, commit: str) -> Path:
        return self.folder / "check-results" / f"{commit}.json"

    def kept(self, commit: str) -> dict:
        return json.loads(self.kept_path(commit).read_text())

    def kept_lines(self, out: str, prefix: str) -> list[str]:
        return [line for line in out.splitlines() if line.startswith(f"{prefix}: check: ")]

    def answer_records(self) -> list[dict]:
        return [json.loads(p.read_text()) for p in sorted((self.folder / "records").glob("*-answer.json"))]

    def evidence(self) -> list[dict]:
        folder = self.folder / "evidence"
        return [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))] if folder.is_dir() else []

    def assert_clean(self) -> None:
        self.assertEqual(self.git("status", "--porcelain", "--ignored"), "")
        self.assertEqual(self.git("symbolic-ref", "--short", "HEAD").strip(), "main")


class Use(Temp):
    def test_the_answer_and_the_verdict_use_the_result_of_the_head_commit(self):
        """work-item-307, check 1."""
        head = self.published()
        self.assertEqual(self.runs(), [[UNIT, head]])
        answered = self.answer()
        out = answered.stdout + answered.stderr
        self.assertEqual(answered.returncode, 0, out)
        self.assertEqual(self.origin_head(), head, out)
        self.assertEqual(self.runs(), [[UNIT, head]], out)
        self.assertEqual(self.kept_lines(answered.stdout, "answer"),
                         [KEPT_LINE.format(prefix="answer", command=UNIT, commit=head, step="run")])
        self.assertNotIn(f"local run: check: {UNIT}", answered.stdout)
        verdict = self.verdict()
        self.assertEqual(self.runs(), [[UNIT, head]], verdict.stdout)
        self.assertEqual(self.kept_lines(verdict.stdout, "verdict"),
                         [KEPT_LINE.format(prefix="verdict", command=UNIT, commit=head, step="run")])
        # The verdict ends as today: the same first line and exit code as a verdict that runs the commands.
        self.kept_path(head).unlink()
        today = self.verdict()
        self.assertEqual(self.runs(), [[UNIT, head], [UNIT, head]])
        self.assertEqual(self.kept_lines(today.stdout, "verdict"), [f"verdict: check: {UNIT}: pass"])
        self.assertEqual((verdict.returncode, verdict.stdout.splitlines()[0]),
                         (today.returncode, today.stdout.splitlines()[0]), verdict.stdout + today.stdout)
        self.assertEqual(self.evidence()[0]["checks"], self.evidence()[1]["checks"])
        self.assert_clean()

    def test_a_new_commit_runs_the_commands_and_the_verdict_uses_its_result(self):
        """work-item-307, check 2."""
        head = self.published()
        answered = self.answer({"app.py": "print('hello, answered')\n"})
        self.assertEqual(answered.returncode, 0, answered.stdout + answered.stderr)
        new = self.origin_head()
        self.assertNotEqual(new, head)
        self.assertEqual(self.runs(), [[UNIT, head], [UNIT, new]])
        self.assertEqual(self.kept_lines(answered.stdout, "answer"), [])
        self.assertEqual(self.kept(new)["results"][0]["step"], "answer")
        verdict = self.verdict()
        self.assertEqual(self.runs(), [[UNIT, head], [UNIT, new]], verdict.stdout)
        self.assertEqual(self.kept_lines(verdict.stdout, "verdict"),
                         [KEPT_LINE.format(prefix="verdict", command=UNIT, commit=new, step="answer")])
        self.assert_clean()

    def test_a_failed_result_is_never_used_again(self):
        """work-item-307, check 3."""
        self.set_contract(f'quality = ["{UNIT}"]', f'quality = ["{UNIT}", "{LINT}"]')
        head = self.published()
        data = self.kept(head)
        data["results"][1]["result"] = "fail"
        self.kept_path(head).write_text(json.dumps(data))
        # The answer with no commit runs each command again, and keeps the new result, a failed one.
        answered = self.answer(FAKE_FAIL="lint")
        self.assertEqual(answered.returncode, 1, answered.stdout + answered.stderr)
        self.assertEqual(self.runs()[2:], [[UNIT, head], [LINT, head]])
        self.assertEqual([(r["result"], r["step"]) for r in self.kept(head)["results"]],
                         [("pass", "answer"), ("fail", "answer")])
        # The verdict runs each command again, and keeps its result.
        verdict = self.verdict(FAKE_FAIL="lint")
        self.assertEqual(self.runs()[4:], [[UNIT, head], [LINT, head]], verdict.stdout)
        self.assertEqual([(r["result"], r["step"]) for r in self.kept(head)["results"]],
                         [("pass", "verdict"), ("fail", "verdict")])
        self.assertEqual(self.kept_lines(verdict.stdout, "verdict")[:2],
                         [f"verdict: check: {UNIT}: pass", f"verdict: check: {LINT}: fail"])
        # Once each command passes, its result is used again.
        self.verdict()
        self.assertEqual(len(self.runs()), 8)
        again = self.verdict()
        self.assertEqual(len(self.runs()), 8, again.stdout)
        self.assertEqual(self.kept_lines(again.stdout, "verdict"),
                         [KEPT_LINE.format(prefix="verdict", command=command, commit=head, step="verdict")
                          for command in (UNIT, LINT)])


class Failed(Temp):
    QUALITY = (UNIT, LINT)


class Key(Failed):
    def test_another_list_or_isolation_or_a_bad_file_runs_the_commands(self):
        """work-item-307, check 4."""
        head = self.published()
        good = self.kept(head)
        self.kept_path(head).unlink()
        today = self.verdict()
        base = len(self.runs())
        cases = {
            "another list": json.dumps({**good, "commands": [UNIT], "results": good["results"][:1]}),
            "another order": json.dumps({**good, "commands": [LINT, UNIT], "results": good["results"][::-1]}),
            "another isolation": json.dumps({**good, "isolation": "sandbox-runtime"}),
            "another commit": json.dumps({**good, "commit": "c" * 40}),
            "a result with no step": json.dumps({**good, "results": [{**r, "step": None} for r in good["results"]]}),
            "no JSON": "{ this is no JSON",
            "a list": json.dumps([good]),
            "no text": b"\xff\xfe\x00",
        }
        for name, text in cases.items():
            with self.subTest(case=name):
                path = self.kept_path(head)
                if isinstance(text, bytes):
                    path.write_bytes(text)
                else:
                    path.write_text(text)
                result = self.verdict()
                self.assertEqual(self.runs()[base:], [[UNIT, head], [LINT, head]], result.stdout + result.stderr)
                base = len(self.runs())
                self.assertEqual(self.kept_lines(result.stdout, "verdict"),
                                 [f"verdict: check: {UNIT}: pass", f"verdict: check: {LINT}: pass"])
                self.assertEqual((result.returncode, result.stdout.splitlines()[0]),
                                 (today.returncode, today.stdout.splitlines()[0]))
                # The commands ran, and their new result is kept in the form.
                self.assertEqual(self.kept(head)["commands"], [UNIT, LINT])
        # Another list of the contract: the kept result of the list of before holds no more.
        self.set_contract(f'quality = ["{UNIT}", "{LINT}"]', f'quality = ["{LINT}", "{UNIT}"]')
        result = self.verdict()
        self.assertEqual(self.runs()[base:], [[LINT, head], [UNIT, head]], result.stdout + result.stderr)
        self.untracked_file_keeps_no_result()

    def untracked_file_keeps_no_result(self):
        """An untracked file in the work tree when the run step starts its check commands: the commands run, and no
        result of the commit is kept. The start refuses a work tree with changes, so the file comes after it."""
        self.git("checkout", "-q", "main")
        commit = self.git("rev-parse", "HEAD").strip()
        self.assertFalse(self.kept_path(commit).exists())
        with unittest.mock.patch.dict(os.environ, self.env(), clear=True):
            start = cl.check_start(self.contract, self.clone, 8, token=False)
            (self.clone / "notes.txt").write_text("not of the commit\n")
            base = len(self.runs())
            cl.checks(start)
        self.assertEqual(self.runs()[base:], [[command, commit] for command in start.checks])
        self.assertFalse(self.kept_path(commit).exists())
        (self.clone / "notes.txt").unlink()


class Place(Temp):
    def test_the_result_is_kept_in_the_folder_of_the_person(self):
        """work-item-307, check 5."""
        before = datetime.datetime.now(datetime.timezone.utc)
        head = self.published()
        self.assertEqual(sorted(p.name for p in (self.folder / "check-results").iterdir()), [f"{head}.json"])
        data = self.kept(head)
        self.assertEqual((data["commit"], data["commands"], data["isolation"]), (head, [UNIT], "container"))
        self.assertEqual(len(data["results"]), 1)
        result = data["results"][0]
        self.assertEqual((result["command"], result["result"], result["step"]), (UNIT, "pass", "run"))
        self.assertIsInstance(result["seconds"], float)
        self.assertGreaterEqual(datetime.datetime.fromisoformat(result["time"]), before)
        # No file of it is under the clone.
        self.assertEqual([p for p in self.clone.rglob("*") if "check-results" in p.parts or p.name == f"{head}.json"],
                         [])
        self.assert_clean()


class New(Temp):
    def test_the_merge_of_the_main_branch_runs_the_commands(self):
        """work-item-307, check 6."""
        head = self.published()
        self.set_contract('approver = "leader"', 'approver = "agent"')
        self.set_contract("code_blocks = false", "code_blocks = true")
        folder = self.folder / "reviews"
        folder.mkdir(exist_ok=True)
        (folder / f"20261217T000000000000Z-issue-7-{head}.md").write_text(report_text(head, "none"))
        work = self.dir / "other"
        subprocess.run(["git", "clone", "-q", "-b", "main", str(self.origin), str(work)], check=True,
                       capture_output=True)
        (work / "README.md").write_text("The app, moved.\n")
        for args in (["-c", "user.name=carol", "-c", "user.email=carol@example.invalid", "commit", "-q", "-am", "moved"],
                     ["push", "-q", "origin", "main"]):
            subprocess.run(["git", *args], cwd=work, check=True, capture_output=True)
        result = self.verdict()
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, out)
        merge = self.origin_head()
        self.assertNotEqual(merge, head)
        self.assertEqual(len(self.git("rev-list", "--parents", "-n", "1", merge, cwd=self.origin).split()), 3)
        # The head commit came from its kept result; the merge commit ran the commands.
        self.assertEqual(self.runs(), [[UNIT, head], [UNIT, merge]], out)
        self.assertEqual(self.kept_lines(result.stdout, "verdict"),
                         [KEPT_LINE.format(prefix="verdict", command=UNIT, commit=head, step="run"),
                          f"verdict: check: {UNIT}: pass"])
        self.assertEqual(self.kept(merge)["results"][0]["step"], "merge")
        record = self.evidence()[-1]
        self.assertEqual((record["merge_outcome"], record["update_commit"], record["update_checks"]),
                         ("merged", merge, {UNIT: "pass"}))


class Records(Temp):
    def test_the_records_say_if_each_command_ran_or_was_kept(self):
        """work-item-307, check 7."""
        self.published()
        # An answer with a new commit runs the commands.
        self.assertEqual(self.answer({"app.py": "print('hello, answered')\n"}).returncode, 0)
        self.assertEqual(self.answer_records()[-1][cl.RECORD_CHECK_SOURCES], {UNIT: "ran"})
        head = self.origin_head()
        self.verdict()
        self.assertEqual(self.evidence()[-1][cl.RECORD_CHECK_SOURCES], {UNIT: "kept"})
        self.kept_path(head).unlink()
        self.verdict()
        self.assertEqual(self.evidence()[-1][cl.RECORD_CHECK_SOURCES], {UNIT: "ran"})
        # A newer report with an open finding: the answer with no commit takes the kept result of the verdict.
        (self.folder / "reviews" / f"29991231T000000000000Z-issue-7-{head}.md").write_text(report_text(head, "medium"))
        answered = self.answer()
        self.assertIn("answer: the answer changed no path", answered.stdout, answered.stdout + answered.stderr)
        self.assertEqual(self.answer_records()[-1][cl.RECORD_CHECK_SOURCES], {UNIT: "kept"})
        self.assertEqual(self.kept_lines(answered.stdout, "answer"),
                         [KEPT_LINE.format(prefix="answer", command=UNIT, commit=head, step="verdict")])
        # A record of today with no such field reads as today.
        start = cl.Start(self.contract, self.clone, 7)
        old = self.folder / "records" / "20261201T000000000000Z-issue-7-answer.json"
        old.write_text(json.dumps({"issue": 7, "branch": "run/7", "outcome": "answered", "reason": "",
                                   "kind": "answer", "round": 1, "answered": "c" * 40, "answers": [DROPPED],
                                   "commit": None}))
        found = cl.records_of(start)
        self.assertEqual(found[0]["answered"], "c" * 40)
        self.assertEqual(len(found), len(self.answer_records()))
        self.assertIn(cl.cr.dropped_by_agent("the name is short: the issue names this name"), cl.dropped_lines(start))
        evidence = self.folder / "evidence" / "20991231T000000000000Z-issue-7.json"
        evidence.write_text(json.dumps({"head_commit": head, "merge_outcome": cl.HANDED}))
        self.assertEqual(cl.handed_record(self.folder, 7)["head_commit"], head)


class Copies(Temp):
    def test_the_kept_result_holds_across_copies(self):
        """work-item-307, check 8."""
        self.lines_on()
        result = self.local("--issue", "7", FAKE_CHANGES=json.dumps({"app.py": "print('hello')\n"}))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        head = self.origin_head()
        first = re.findall(r"^copy: (\S+): made in", result.stdout, re.MULTILINE)
        verdict = self.verdict()
        second = re.findall(r"^copy: (\S+): made in", verdict.stdout, re.MULTILINE)
        self.assertEqual(len(first), 1)
        self.assertEqual(len(second), 1)
        self.assertNotEqual(first, second)
        self.assertEqual(self.runs(), [[UNIT, head]], verdict.stdout)
        self.assertEqual(self.kept_lines(verdict.stdout, "verdict"),
                         [KEPT_LINE.format(prefix="verdict", command=UNIT, commit=head, step="run")])
        self.assertTrue(self.kept_path(head).is_file())
        # No file of the kept result is under a copy or the clone.
        copies = self.folder / "copies"
        self.assertEqual([p for p in copies.rglob("*") if "check-results" in p.parts] if copies.exists() else [], [])
        self.assert_clean()


class Measure(Temp):
    def test_the_measure_counts_runs_and_kept_results_apart(self):
        """work-item-307, check 9."""
        self.lines_on()
        result = self.local("--queue", "7", "--lines", "1", FAKE_CHANGES=json.dumps({"app.py": "print('hello')\n"}),
                            FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=DROPPED)
        out = result.stdout + result.stderr
        head = self.origin_head()
        # The run step ran the commands; the answer with no commit and the verdict took the kept result.
        self.assertEqual(self.runs(), [[UNIT, head]], out)
        measure = json.loads(Path(json.loads((self.folder / "queue.json").read_text())["measure"]).read_text())
        issue = measure["issues"][0]
        self.assertEqual([(s["step"], s["checks"], s["kept_checks"]) for s in issue["steps"]],
                         [("run", 1, 0), ("answer", 0, 1), ("verdict", 0, 1)], out)
        self.assertEqual((issue["checks"], issue["kept_checks"]), (1, 2))
        self.assertEqual(measure["kept_checks"], 2)
        line = [each for each in result.stdout.splitlines() if each.startswith("measure: #7: ")]
        self.assertEqual(len(line), 1, out)
        self.assertRegex(line[0], r"; checks 1 in \d+\.\d s; kept results 2; turns on the main branch 0; ")
        listed = [each for each in result.stdout.splitlines() if each.startswith("measure: the list: ")]
        self.assertEqual(len(listed), 1, out)
        self.assertRegex(listed[0], r"; checks 1 in \d+\.\d s; kept results 2; turns on the main branch 0; ")


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-307, check 10."""
        versions = [json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreater(tuple(int(n) for n in versions[0].split(".")), (0, 5, 18))
        contract = (ROOT / "docs" / "contract.md").read_text()
        part = contract[contract.index("### The kept result of the check commands of a local run"):]
        part = part[:part.index("\n### ", 1)]
        for text in ("(version 0.5.19)", "check-results/<commit>.json", "is never used again", "`check_sources`",
                     "kept from the step", "`kept results <n>`"):
            self.assertIn(text, part)
        for heading in ("### The answers of a local run", "### The verdict of a local run"):
            section = contract[contract.index(heading):]
            section = section[:section.index("\n### ", 1)]
            self.assertIn("kept result", section)
        self.assertIn("kept results", contract[contract.index("### The list of a local run"):])
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertTrue([line for line in decisions.splitlines()
                         if line.startswith("| B34 ") and "kept result" in line and "same commit" in line])
        self.assertIn("kept result of the check commands", (ROOT / "docs" / "product.md").read_text())
        self.assertIn("check-results/<commit>.json", cl.__doc__)


if __name__ == "__main__":
    unittest.main()
