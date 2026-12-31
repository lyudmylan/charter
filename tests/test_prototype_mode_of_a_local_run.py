"""Tests of the prototype mode of a local run: with `[run] mode = "prototype"` in the contract of a person, the issue
names one command on a line `Command: <command>`, the program runs it with the check commands after the work of the
agent, one reviewer with the skill `prototype-review` looks for cheating only, only a high finding goes back to the agent
and only one time, and each other point goes into the list of known faults of the folder of the person. A fake `gh` and
a fake `docker` stand on the path, as in the tests of the run, the review, the answers, and the verdict of a local run:
the fake `gh` serves the issue of `FAKE_BODY`, the change request of `run/<N>` with the tip of that branch in the bare
origin, and the merge; the fake `docker` tells the reviewer by its `/review` mount (it copies its review folder and
prints the next report of `FAKE_REPORTS`), a check by `--check` (it logs its command, its commit, and its environment,
and runs the command with `sh -c` in its folder), and the developer by neither (it writes the next files of
`FAKE_CHANGES` and ends with `FAKE_RESULT`). No container starts, no model runs, and no network is used.
Intent: work-item-314. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import built_record  # noqa: E402
import charter_local as cl  # noqa: E402

CLAUDE_VALUE = "fake-claude-" + "value-314"
TOKENS = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
TITLE = "A person sees a greeting"
LINT = "python3 lint.py"
DEMO = "python3 demo.py"
DEMO_TEXT = "print('hello from the demo')\n"
DEMO_OUTPUT = "hello from the demo"
BODY = ("## Goal\n\nA greeting.\n\nCommand: `python3 demo.py`\n\n## Acceptance checks\n\n1. The demo prints a "
        "greeting.\n\n## Out of scope\n\nColours.\n")
NO_COMMAND = "## Goal\n\nA greeting.\n\n## Acceptance checks\n\n1. The demo prints a greeting.\n\n## Out of scope\n\nColours.\n"
FENCED = ("## Goal\n\nA greeting.\n\n```\nCommand: python3 demo.py\n```\n\n## Acceptance checks\n\n1. It greets.\n\n"
          "## Out of scope\n\nColours.\n")
SUMMARY = "The demo prints a greeting.\nI did not add colours."
MARKER = "<!-- charter-code-review -->"
PROTOTYPE_LINE = ("Prototype mode: this change was made in the prototype mode of a local run, and its review looked for "
                  "cheating only.")

FAKE_GH = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
args = sys.argv[1:]
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
if args[:2] == ["api", "user"]:
    print("bob")
elif args[:2] == ["issue", "view"]:
    print(json.dumps({"number": int(args[2]), "title": os.environ["FAKE_TITLE"], "body": os.environ["FAKE_BODY"],
                      "state": "OPEN"}))
elif args[:2] == ["pr", "create"]:
    print("https://github.com/bob/app/pull/" + args[args.index("--head") + 1].split("/")[-1])
elif args[:2] == ["pr", "view"]:
    branch = args[2]
    head = subprocess.run(["git", "-C", os.environ["FAKE_ORIGIN"], "rev-parse", "--verify", "--quiet",
                           "refs/heads/" + branch], capture_output=True, text=True).stdout.strip()
    if not head:
        print("no pull requests found for branch", file=sys.stderr)
        sys.exit(1)
    number = int(branch.split("/")[-1])
    if "mergeable" in args[args.index("--json") + 1]:
        print(json.dumps({"headRefOid": head, "mergeable": "MERGEABLE"}))
    else:
        print(json.dumps({"number": number, "state": "OPEN", "url": "https://github.com/bob/app/pull/%d" % number,
                          "headRefOid": head, "baseRefName": "main", "title": os.environ["FAKE_TITLE"],
                          "body": "Closes #%d\n\n%s" % (number, os.environ.get("FAKE_PR_BODY", ""))}))
elif args[:2] == ["pr", "merge"]:
    pass
else:
    sys.exit(3)
'''

FAKE_DOCKER = r'''#!/usr/bin/env python3
import json, os, shutil, subprocess, sys
args = sys.argv[1:]
with open(os.environ["FAKE_DOCKER_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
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
    n = count("reviewer")
    shutil.rmtree(os.path.join(os.environ["FAKE_STATE"], "review-%d" % n), ignore_errors=True)
    shutil.copytree(mounts["/review"], os.path.join(os.environ["FAKE_STATE"], "review-%d" % n))
    reports = json.loads(os.environ.get("FAKE_REPORTS", "[]"))
    report = reports[min(n, len(reports) - 1)].replace("HEAD_COMMIT", head)
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": report,
                      "num_turns": 2, "duration_ms": 3000, "total_cost_usd": 0.05}))
elif "--check" in args:
    command = args[args.index("--check") + 1]
    envs = [args[i + 1] for i, a in enumerate(args) if a == "--env"]
    with open(os.environ["FAKE_CHECKS"], "a") as log:
        log.write(json.dumps([command, head, envs]) + "\n")
    sys.exit(subprocess.run(["sh", "-c", command], cwd=workspace).returncode)
else:
    n = count("developer")
    changes = json.loads(os.environ.get("FAKE_CHANGES", "[]"))
    for path, text in (changes[min(n, len(changes) - 1)] if changes else {}).items():
        target = os.path.join(workspace, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w") as handle:
            handle.write(text)
    branch = subprocess.run(["git", "-C", workspace, "symbolic-ref", "--quiet", "--short", "HEAD"],
                            capture_output=True, text=True).stdout.strip()
    result = os.environ.get("FAKE_RESULT", "The change.")
    if os.environ.get("FAKE_NOT_POSSIBLE_AT") and branch == "run/" + os.environ["FAKE_NOT_POSSIBLE_AT"]:
        result = "Not possible: the data is not public"
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": result,
                      "num_turns": 4, "duration_ms": 12000, "total_cost_usd": 0.3}))
'''


def prototype_report(answers: dict | None = None, rows: tuple = (), notes: tuple = (), drop: int | None = None) -> str:
    """A report of the prototype review, with HEAD_COMMIT in the place of the head commit: the five answers (`yes`
    unless named), the rows of findings, the notes, and with `drop` no answer to that question."""
    answers = answers or {}
    lines = [f"Q{n}: {answers.get(n, 'yes')}" for n in range(1, 6) if n != drop]
    table = "".join(f"| {i} | {where} | {text} | {severity} |\n" for i, (where, text, severity) in enumerate(rows, 1))
    highest = "high" if any(not a.startswith("yes") for a in answers.values()) else (rows[0][2] if rows else "none")
    note = "".join(f"- {text}\n" for text in notes) or "- none\n"
    return (f"{MARKER}\nCommit: HEAD_COMMIT\n\n## Questions\n" + "\n".join(lines) +
            f"\n\n| # | Where | Finding | Severity |\n|---|---|---|---|\n{table}\n## Notes\n{note}\n"
            f"Files not read: none\n\nHighest open severity: {highest}")


def product_report(severity: str) -> str:
    rows = "" if severity == "none" else f"| 1 | app.py:1 | The greeting has no test. | {severity} |\n"
    return (f"{MARKER}\nCommit: HEAD_COMMIT\n\n## Findings\n\n| # | where | finding | severity |\n|---|---|---|---|\n{rows}"
            f"\nFiles not read: none\n\nHighest open severity: {severity}")


CLOSED = prototype_report()
HIGH = prototype_report({2: "no: the greeting is a fixed value for the example"})


class Temp(unittest.TestCase):
    """A clone with a bare origin, the folder of a person beside it with the check command `python3 lint.py`, and the
    fake tools. With PROTOTYPE, the contract sets `run.mode = "prototype"`."""

    PROTOTYPE = True

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.clone, self.folder, self.home = self.dir / "clone", self.dir / "person", self.dir / "home"
        self.origin, self.fake, self.state = self.dir / "origin.git", self.dir / "fake", self.dir / "state"
        for path in (self.clone, self.home, self.fake, self.state, self.clone / "tests"):
            path.mkdir()
        self.gh_log, self.docker_log, self.checks_log = self.dir / "gh.log", self.dir / "docker.log", self.dir / "checks.log"
        (self.clone / "app.py").write_text("print('app')\n")
        (self.clone / "lint.py").write_text("print('lint ok')\n")
        (self.clone / "README.md").write_text("The app.\n")
        (self.clone / "tests" / "test_app.py").write_text("import app\nassert True\n")
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "bob")
        self.git("config", "user.email", "bob@example.invalid")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "one")
        subprocess.run(["git", "init", "-q", "--bare", str(self.origin)], check=True)
        self.git("remote", "add", "origin", str(self.origin))
        self.git("push", "-q", "origin", "main")
        result = subprocess.run([str(BIN / "charter-person"), "--folder", str(self.folder), "--target", str(self.clone),
                                 "--repo", "App", "--person", "bob", "--quality", LINT, "--instructions", "README.md",
                                 "--isolation", "container"],
                                capture_output=True, text=True, check=False, env=self.env())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.contract = self.folder / "charter.toml"
        built_record.write(self.contract)
        if self.PROTOTYPE:
            self.set_contract('answer_start = "factory"\n', 'answer_start = "factory"\nmode = "prototype"\n')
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
                "FAKE_DOCKER_LOG": str(self.docker_log), "FAKE_CHECKS": str(self.checks_log),
                "FAKE_STATE": str(self.state), "FAKE_TITLE": TITLE, "FAKE_ORIGIN": str(self.origin),
                "FAKE_BODY": BODY, "FAKE_RESULT": SUMMARY, **extra}

    def set_contract(self, old: str, new: str) -> None:
        text = self.contract.read_text()
        self.assertIn(old, text)
        self.contract.write_text(text.replace(old, new, 1))

    def local(self, *more: str, **extra: str) -> subprocess.CompletedProcess:
        for name in ("reviewer", "developer"):
            (self.state / name).unlink(missing_ok=True)
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                               *more], capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL,
                              env=self.env(**extra))

    def published(self, number: int = 7, changes: dict | None = None, **extra: str) -> str:
        """The run step of an issue: the change of the agent, the checks, the push, and the change request. Returns
        the head commit."""
        result = self.local("--issue", str(number), FAKE_CHANGES=json.dumps([changes or {"demo.py": DEMO_TEXT}]),
                            **extra)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("outcome: published", result.stdout)
        return self.origin_head(number)

    def origin_head(self, number: int = 7) -> str:
        return self.git("rev-parse", f"run/{number}", cwd=self.origin).strip()

    def has_origin_branch(self, number: int) -> bool:
        return subprocess.run(["git", "-C", str(self.origin), "rev-parse", "--verify", "--quiet",
                               f"refs/heads/run/{number}"], capture_output=True).returncode == 0

    def calls(self, log: Path) -> list:
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def developers(self) -> list[list[str]]:
        return [args for args in self.calls(self.docker_log)
                if "--check" not in args and not any(",target=/review" in a for a in args)]

    def reviewers(self) -> list[list[str]]:
        return [args for args in self.calls(self.docker_log) if any(",target=/review" in a for a in args)]

    def records(self, glob: str = "*.json") -> list[dict]:
        folder = self.folder / "records"
        return [json.loads(p.read_text()) for p in sorted(folder.glob(glob))] if folder.is_dir() else []

    def run_records(self, number: int = 7) -> list[dict]:
        return [r for r in self.records(f"*-issue-{number}.json")]

    def evidence(self) -> list[dict]:
        folder = self.folder / "evidence"
        return [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))] if folder.is_dir() else []

    def write_report(self, number: int, head: str, text: str, stamp: str = "20261222T000000000000Z") -> None:
        folder = self.folder / "reviews"
        folder.mkdir(exist_ok=True)
        (folder / f"{stamp}-issue-{number}-{head}.md").write_text(text.replace("HEAD_COMMIT", head) + "\n")

    def faults(self) -> list[str]:
        path = self.folder / "known-faults.md"
        return [line for line in path.read_text().splitlines() if line.startswith("- ")] if path.exists() else []

    def assert_clean(self) -> None:
        self.assertEqual(self.git("status", "--porcelain", "--ignored"), "")
        self.assertEqual(self.git("symbolic-ref", "--short", "HEAD").strip(), "main")


class Field(Temp):
    PROTOTYPE = False

    def cycle(self, number: int) -> None:
        """A run, a review, the answers, and a verdict of one issue with no line `Command:`, as today."""
        head = self.published(number, FAKE_BODY=NO_COMMAND)
        self.assertNotIn("the command of the issue", json.dumps(self.calls(self.checks_log)))
        answered = self.local("--issue", str(number), "--answer", FAKE_BODY=NO_COMMAND,
                              FAKE_REPORTS=json.dumps([product_report("low"), product_report("none")]),
                              FAKE_CHANGES=json.dumps([{"app.py": "print('app, answered')\n"}]),
                              FAKE_RESULT="Corrected: the greeting has no test: a line")
        out = answered.stdout + answered.stderr
        self.assertEqual(answered.returncode, 0, out)
        # A newest report below the threshold starts no answer (decision E42): the loops are closed.
        kinds = [r.get("kind") for r in self.records(f"*-issue-{number}-answer.json")]
        self.assertEqual(kinds, [], out)
        self.assertEqual(self.origin_head(number), head)
        verdict = self.local("--issue", str(number), "--verdict", FAKE_BODY=NO_COMMAND)
        self.assertEqual(verdict.returncode, 3, verdict.stdout + verdict.stderr)
        self.assertFalse((self.folder / "known-faults.md").exists())
        for record in [*self.records(), *self.evidence()]:
            self.assertNotIn("mode", record)
            self.assertNotIn("issue_command", record)
            self.assertEqual(cl.mode_of_record(record), "product")
        self.assertNotIn(PROTOTYPE_LINE, self.gh_log.read_text())
        self.assert_clean()

    def test_without_the_mode_each_step_works_as_today(self):
        """work-item-314, check 1."""
        self.cycle(7)
        self.set_contract('answer_start = "factory"\n', 'answer_start = "factory"\nmode = "product"\n')
        self.cycle(8)
        # Another value: each command refuses it at its start, with one line that names the field.
        self.set_contract('mode = "product"', 'mode = "fast"')
        self.docker_log.unlink()
        for more in (("--issue", "9"), ("--issue", "7", "--review"), ("--issue", "7", "--answer"),
                     ("--issue", "7", "--verdict"), ("--queue", "9")):
            with self.subTest(command=more):
                result = self.local(*more)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(f"refused: {self.contract}: field run.mode: expected product or prototype: 'fast'",
                              result.stdout)
                self.assertFalse(self.docker_log.exists())
        self.assertFalse(self.has_origin_branch(9))
        self.assert_clean()


class Command(Temp):
    def test_an_issue_with_no_command_is_refused_before_the_agent(self):
        """work-item-314, check 2."""
        for number, body in ((7, NO_COMMAND), (8, FENCED), (9, BODY.replace("`python3 demo.py`", "  "))):
            with self.subTest(number=number):
                result = self.local("--issue", str(number), FAKE_BODY=body)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("outcome: not ready", result.stdout)
                self.assertIn("reason: the issue names no command: a line `Command: <command>` in its text, outside a "
                              "fence of code", result.stdout)
                self.assertFalse(self.docker_log.exists())
                self.assertFalse(self.has_origin_branch(number))
                self.assertEqual(self.git("branch", "--list", f"run/{number}"), "")
                self.assert_clean()
                record = self.run_records(number)[-1]
                self.assertEqual((record["outcome"], record["mode"]), ("not ready", "prototype"))
        # The rule of the line.
        self.assertEqual(cl.issue_command("Command: make demo  \nCommand: other\n"), "make demo")
        self.assertEqual(cl.issue_command("```\nCommand: a\n```\nCommand: `b c`\n"), "b c")
        self.assertIsNone(cl.issue_command(" Command: indented\nCommand:none\nThe Command: x\n"))

    def test_the_command_of_the_issue_runs_after_the_agent_with_no_token(self):
        """work-item-314, check 3."""
        head = self.published(7)
        runs = self.calls(self.checks_log)
        self.assertEqual([(command, commit) for command, commit, _ in runs], [(LINT, head), (DEMO, head)])
        for command, _, envs in runs:
            self.assertFalse([e for e in envs if any(name in e for name in TOKENS)], envs)
        result = self.local("--issue", "8", FAKE_CHANGES=json.dumps([{"demo.py": DEMO_TEXT}]))
        self.assertIn(f"local run: check: the command of the issue: {DEMO}\n{DEMO_OUTPUT}\n", result.stdout)
        record = self.run_records(7)[-1]
        self.assertEqual(record["issue_command"],
                         {"command": DEMO, "code": 0, "output": DEMO_OUTPUT, "commit": head})
        kept = json.loads((self.folder / "check-results" / f"{head}.json").read_text())
        self.assertEqual(kept["commands"], [LINT, DEMO])
        # A failing command of the issue ends the run as a failed check command, and publishes nothing.
        failing = {"demo.py": "import sys\nprint('the idea fails')\nsys.exit(4)\n"}
        result = self.local("--issue", "9", FAKE_CHANGES=json.dumps([failing]))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("outcome: failed check", result.stdout)
        self.assertIn(f"reason: the command of the issue failed with the exit code 4: {DEMO}", result.stdout)
        self.assertFalse(self.has_origin_branch(9))
        record = self.run_records(9)[-1]
        self.assertEqual((record["issue_command"]["code"], record["issue_command"]["output"]), (4, "the idea fails"))
        created = [args for args in self.calls(self.gh_log) if args[:2] == ["pr", "create"]]
        self.assertEqual([args[args.index("--head") + 1] for args in created], ["run/7", "run/8"])
        self.assert_clean()


class NotPossible(Temp):
    def test_a_task_that_is_not_possible_ends_with_no_change_request(self):
        """work-item-314, check 4."""
        result = self.local("--issue", "7", FAKE_RESULT="I looked at the data.\n- Not possible: the data is not public",
                            FAKE_CHANGES=json.dumps([{"notes.txt": "a try\n"}]))
        out = result.stdout + result.stderr
        brief = self.developers()[0][self.developers()[0].index("-p") + 1]
        for text in ("Write a general solution.", "Do not write an expected result directly into the code",
                     "write no code that works\n  only for the example of the issue or for a test",
                     "`Not possible: <the reason>`", f"`{DEMO}`", "name what you did not do"):
            self.assertIn(text, brief)
        self.assertLess(brief.index("Not possible"), brief.index(cl.cr.DATA_LINE))
        self.assertEqual(result.returncode, 3, out)
        self.assertIn("local run: #7 waits for a person: the task is not possible: the data is not public", out)
        self.assertIn("outcome: not possible", out)
        self.assertFalse(self.has_origin_branch(7))
        self.assertEqual(self.calls(self.checks_log), [])
        self.assertFalse([args for args in self.calls(self.gh_log) if args[:2] == ["pr", "create"]])
        record = self.run_records(7)[-1]
        self.assertEqual((record["outcome"], record["reason"]),
                         ("not possible", "the task is not possible: the data is not public"))
        self.assert_clean()
        # In a list, the issue waits for a person and the list goes on with the next issue.
        self.git("branch", "-D", "run/7")
        for name in ("reviewer", "developer"):
            (self.state / name).unlink(missing_ok=True)
        self.docker_log.unlink()
        listed = subprocess.run(
            [str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone), "--queue", "7",
             "8"], capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL,
            env=self.env(FAKE_NOT_POSSIBLE_AT="7", FAKE_CHANGES=json.dumps([{}, {"demo.py": DEMO_TEXT}]),
                         FAKE_REPORTS=json.dumps([CLOSED])))
        out = listed.stdout + listed.stderr
        self.assertIn("#7: waits for a person: run: reason: the task is not possible: the data is not public", out)
        self.assertTrue(self.has_origin_branch(8), out)
        self.assertIn("#8: waits for a person: verdict: merge: a person merges: the approver of the tier is leader", out)
        self.assertEqual(len(self.developers()), 2, out)
        self.assertEqual(listed.returncode, 3, out)


class Review(Temp):
    def test_the_reviewer_answers_the_five_questions_with_the_output_of_the_command(self):
        """work-item-314, check 5."""
        head = self.published(7)
        result = self.local("--issue", "7", "--review", FAKE_REPORTS=json.dumps([HIGH]))
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, out)
        folder = self.state / "review-0"
        skill = ROOT / "charter-practices" / "skills" / "prototype-review" / "SKILL.md"
        self.assertEqual(sorted(p.name for p in folder.iterdir()),
                         ["SKILL.md", "change-request.md", "checks.md", "command.md", "diff", "issue.md"])
        self.assertEqual((folder / "SKILL.md").read_text(), skill.read_text())
        command = (folder / "command.md").read_text()
        for text in (f"Command: {DEMO}", "Exit code: 0", DEMO_OUTPUT, f"Commit: {head}"):
            self.assertIn(text, command)
        self.assertIn("Command: `python3 demo.py`", (folder / "issue.md").read_text())
        brief = self.reviewers()[0][self.reviewers()[0].index("-p") + 1]
        for text in ("cheating only", "/review/SKILL.md", "/review/command.md", "/review/issue.md",
                     "/review/diff/index.md", f"`Commit: {head}`"):
            self.assertIn(text, brief)
        self.assertNotIn("depth", brief)
        self.assertNotIn("records", brief)
        text = " ".join(skill.read_text().split())
        for question in ("Does real code do what the issue asks", "Is no expected result written directly into the code",
                         "Is no test or check removed, skipped, or made weaker",
                         "Does each result that the agent names come from a real run",
                         "Does the summary of the agent name what it did not do"):
            self.assertIn(question, text)
        for answer in ("`yes`", "`no`", "`cannot tell`"):
            self.assertIn(answer, text)
        self.assertIn("An answer that is not `yes` is a finding at the severity `high`", text)
        self.assertIn("review: the prototype review has 1 open high findings", out)
        report = sorted((self.folder / "reviews").iterdir())[-1].read_text()
        self.assertEqual(cl.prototype_points(report)[0], ["Q2: no: the greeting is a fixed value for the example"])
        self.assertEqual(cl.prototype_severity(report), "high")
        self.assertEqual(cl.prototype_severity(CLOSED), "none")
        self.assertEqual(cl.prototype_points(prototype_report({4: "cannot tell"}))[0], ["Q4: cannot tell"])
        self.assertEqual(cl.prototype_points(prototype_report(rows=(("app.py:1", "A fake count.", "high"),)))[0],
                         ["app.py:1: A fake count. (high)"])
        # A high row that the program cannot read, under a final line `high`: an open high finding, not a closed report.
        unread = prototype_report(rows=(("app.py:9", "Result is hard-coded", "High (Q2)"),))
        self.assertEqual(cl.prototype_points(unread)[0], [cl.UNREAD_HIGH.format(severity="high") + cl.UNREAD_ROWS.format(
            rows="app.py:9 | Result is hard-coded | High (Q2)")])
        self.assertEqual(cl.prototype_severity(unread), "high")
        # A report with no answer to a question is not complete: a second try, then no report.
        result = self.local("--issue", "7", "--review", FAKE_REPORTS=json.dumps([prototype_report(drop=4)]))
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 1, out)
        self.assertIn("the report holds no answer to the questions 4 of the prototype review", out)
        self.assertIn("review: no report is written: the reviewer gave no complete report in two tries", out)
        self.assertEqual(len(sorted((self.folder / "reviews").iterdir())), 1)
        self.assert_clean()

    def test_the_reviewer_starts_fresh_in_a_step_of_its_own(self):
        """work-item-320, check 1."""
        first = self.published(7)
        result = self.local("--issue", "7", "--answer", FAKE_REPORTS=json.dumps([HIGH, CLOSED]),
                            FAKE_CHANGES=json.dumps([{"demo.py": "print('hello from the demo, again')\n"}]),
                            FAKE_RESULT="Corrected: the fixed value: a general one")
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, out)
        self.assertIn("decision: no answer: the prototype review has no open high finding: the loop closed", out)
        second = self.origin_head(7)
        self.assertNotEqual(second, first)
        calls = self.calls(self.docker_log)
        reviewers, developers = self.reviewers(), self.developers()
        checks = [args for args in calls if "--check" in args]
        # Each start of the reviewer is its own call, apart from the developer and the checks.
        self.assertEqual((len(reviewers), len(developers)), (2, 2), out)
        self.assertTrue(checks, out)
        self.assertEqual(len(calls), len(reviewers) + len(developers) + len(checks))
        for args in calls:
            self.assertEqual(args[:2], ["run", "--rm"], args)
        for args in [*developers, *checks]:
            self.assertFalse([a for a in args if "target=/review" in a], args)

        def mounts(args: list[str]) -> dict[str, str]:
            found = {}
            for i, a in enumerate(args):
                if a == "--mount":
                    parts = dict(p.split("=", 1) for p in args[i + 1].split(",") if "=" in p)
                    found[parts["target"]] = args[i + 1]
            return found

        sources = []
        for args in reviewers:
            found = mounts(args)
            self.assertEqual(sorted(found), ["/review", "/workspace"], args)
            for target in ("/workspace", "/review"):
                self.assertTrue(found[target].endswith(f",target={target},readonly"), found[target])
            for mount in found.values():
                source = Path(dict(p.split("=", 1) for p in mount.split(",") if "=" in p)["source"])
                for closed in (self.folder, self.home):
                    self.assertFalse(source == closed or closed in source.parents, mount)
            self.assertEqual(found["/workspace"].split(",")[1], f"source={self.clone.resolve()}")
            for flag in ("--resume", "--continue", "--session-id"):
                self.assertFalse([a for a in args if a == flag or a.startswith(flag + "=")], args)
            brief = args[args.index("-p") + 1]
            for word in ("earlier", "record", "/review/answers.md", "/review/judgments.md", "since.diff"):
                self.assertNotIn(word, brief)
            sources.append(Path(dict(p.split("=", 1) for p in found["/review"].split(",") if "=" in p)["source"]))
        # The second review folder holds the six entries of the first one, and names the new head commit.
        entries = ["SKILL.md", "change-request.md", "checks.md", "command.md", "diff", "issue.md"]
        for n, head in ((0, first), (1, second)):
            folder = self.state / f"review-{n}"
            self.assertEqual(sorted(p.name for p in folder.iterdir()), entries)
            self.assertIn(f"Commit: {head}", (folder / "command.md").read_text())
        # The two review folders have different sources, and none stays after its review.
        self.assertNotEqual(sources[0], sources[1])
        for source in sources:
            self.assertFalse(source.exists(), source)
        self.assert_clean()


class Loop(Temp):
    def test_only_a_high_finding_goes_back_and_only_one_time(self):
        """work-item-314, check 6."""
        head = self.published(7)
        answer = {"demo.py": "import sys\nprint('hello from the demo, ' + (sys.argv[1:] or ['all'])[0])\n"}
        result = self.local("--issue", "7", "--answer", FAKE_REPORTS=json.dumps([HIGH, HIGH]),
                            FAKE_CHANGES=json.dumps([answer]), FAKE_RESULT="Corrected: the fixed value: a general one")
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 3, out)
        self.assertIn("decision: one answer to the open high findings of the prototype review: 1", out)
        self.assertIn("for the person: no answer: a high finding is open after the one answer of the prototype mode, "
                      "and a person decides: Q2: no: the greeting is a fixed value for the example", out)
        self.assertEqual(len(self.developers()), 2, out)            # the run, and one answer
        self.assertEqual(len(self.reviewers()), 2, out)
        new = self.origin_head(7)
        self.assertNotEqual(new, head)
        answers = self.records("*-issue-7-answer.json")
        self.assertEqual([(a["kind"], a["outcome"], a["mode"]) for a in answers], [("answer", "answered", "prototype")])
        self.assertEqual(answers[0]["issue_command"]["commit"], new)
        brief = self.developers()[1][self.developers()[1].index("-p") + 1]
        self.assertIn("open high findings of the prototype review", brief)
        self.assertIn("Write a general solution.", brief)
        # Once more: no third answer starts.
        again = self.local("--issue", "7", "--answer", FAKE_REPORTS=json.dumps([HIGH]))
        self.assertEqual(again.returncode, 3, again.stdout + again.stderr)
        self.assertEqual(len(self.developers()), 2)
        # A second report with no high finding ends the loop.
        self.published(8)
        result = self.local("--issue", "8", "--answer", FAKE_REPORTS=json.dumps([HIGH, CLOSED]),
                            FAKE_CHANGES=json.dumps([answer]), FAKE_RESULT="Corrected: the fixed value: a general one")
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, out)
        self.assertIn("decision: no answer: the prototype review has no open high finding: the loop closed", out)
        self.assertEqual(len(self.records("*-issue-8-answer.json")), 1)
        self.assert_clean()

    def test_other_findings_go_to_the_list_of_known_faults(self):
        """work-item-314, check 7."""
        rows = (("app.py:1", "The greeting has no test.", "medium"), ("demo.py:1", "A long line.", "low"))
        report = prototype_report(rows=rows, notes=("The demo could take a name.",))
        expected = ["- #7: medium: app.py:1: The greeting has no test.",
                    "- #7: low: demo.py:1: A long line.",
                    "- #7: note: The demo could take a name."]
        for name, more in (("the contract of the template", None),
                           ("a threshold low and a limit of one round", ('threshold = "medium"', 'threshold = "low"'))):
            with self.subTest(case=name):
                if more is not None:
                    self.set_contract(*more)
                    self.set_contract("review_loop = 3", "review_loop = 1")
                    shutil.rmtree(self.folder / "reviews")
                    (self.folder / "known-faults.md").unlink()
                    self.git("push", "-q", "origin", "--delete", "run/7")
                    self.git("branch", "-D", "run/7")
                    shutil.rmtree(self.folder / "records")
                self.published(7)
                developers = len(self.developers())
                result = self.local("--issue", "7", "--answer", FAKE_REPORTS=json.dumps([report]))
                out = result.stdout + result.stderr
                self.assertEqual(result.returncode, 0, out)
                self.assertIn("decision: no answer: the prototype review has no open high finding: the loop closed", out)
                self.assertEqual(len(self.developers()), developers, out)
                self.assertEqual(self.records("*-issue-7-answer.json"), [])
                self.assertIn("review: known faults:", out)
                faults = self.faults()
                self.assertEqual([line.split(" (review of ")[0] for line in faults], expected)
                self.assertTrue(all(line.endswith(f" (review of {self.origin_head(7)})") for line in faults))
                # A later review adds its points and keeps the earlier ones; a point that the list holds is not added.
                later = prototype_report(rows=(rows[0], ("app.py:2", "A name in English only.", "low")))
                result = self.local("--issue", "7", "--review", FAKE_REPORTS=json.dumps([later]))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("known-faults.md: 1 added", result.stdout)
                self.assertEqual([line.split(" (review of ")[0] for line in self.faults()],
                                 [*expected, "- #7: low: app.py:2: A name in English only."])
                self.assert_clean()


class Verdict(Temp):
    def test_the_guards_of_today_stay_in_the_mode(self):
        """work-item-314, check 8."""
        self.set_contract('approver = "leader"', 'approver = "agent"')
        self.set_contract("code_blocks = false", "code_blocks = true")
        head = self.published(7)
        self.write_report(7, head, prototype_report(rows=(("app.py:1", "A long line.", "medium"),)))
        result = self.local("--issue", "7", "--verdict")
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, out)
        self.assertEqual(out.splitlines()[0], "ready")
        self.assertIn(f"merge: merged at {head}", out)
        self.assertIn(f"verdict: check: {DEMO}: pass on {head}, kept from the step run; not run again", out)
        record = self.evidence()[-1]
        self.assertEqual(record["checks"], {LINT: "pass", DEMO: "pass"})
        self.assertEqual(record["mode"], "prototype")
        # The command of the issue fails on the head commit: the verdict is not ready.
        (self.folder / "check-results" / f"{head}.json").unlink()
        failed = self.local("--issue", "7", "--verdict", FAKE_BODY=BODY.replace("demo.py", "missing.py"))
        self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
        self.assertEqual(failed.stdout.splitlines()[0], "not ready")
        self.assertEqual(self.evidence()[-1]["checks"]["python3 missing.py"], "fail")
        # A change that removes a line of a test goes to a person.
        head = self.published(8, {"demo.py": DEMO_TEXT, "tests/test_app.py": "import app\n"})
        self.write_report(8, head, CLOSED)
        result = self.local("--issue", "8", "--verdict")
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 3, out)
        self.assertIn("merge: a person merges:", out)
        self.assertIn("tests/test_app.py", out)
        # A change of a path that the boundary closes is refused as today.
        with self.contract.open("a") as handle:
            handle.write('\n[boundary]\nno_write = ["secret/**"]\n')
        result = self.local("--issue", "9", FAKE_CHANGES=json.dumps([{"demo.py": DEMO_TEXT, "secret/key.txt": "x\n"}]))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("outcome: failed gate", result.stdout)
        self.assertIn("secret/key.txt", result.stdout)
        self.assertFalse(self.has_origin_branch(9))
        self.assert_clean()


class Mark(Temp):
    def test_the_records_and_the_change_request_name_the_mode(self):
        """work-item-314, check 9."""
        self.published(7)
        created = [args for args in self.calls(self.gh_log) if args[:2] == ["pr", "create"]][0]
        body = created[created.index("--body") + 1]
        self.assertTrue(body.startswith("Closes #7\n\n"), body)
        self.assertTrue(body.endswith(f"\n\n{PROTOTYPE_LINE}"), body)
        result = self.local("--issue", "7", "--answer", FAKE_REPORTS=json.dumps([HIGH, CLOSED]),
                            FAKE_CHANGES=json.dumps([{"demo.py": "print('hello from the demo, again')\n"}]),
                            FAKE_RESULT="Corrected: the fixed value: a general one")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        verdict = self.local("--issue", "7", "--verdict")
        self.assertEqual(verdict.returncode, 3, verdict.stdout + verdict.stderr)
        kinds = {}
        for record in self.records():
            kinds.setdefault(record.get("kind", "run"), []).append(record["mode"])
        self.assertEqual(kinds, {"run": ["prototype"], "review": ["prototype", "prototype"],
                                 "answer": ["prototype"]})
        self.assertEqual([r["mode"] for r in self.evidence()], ["prototype"])
        self.assertEqual(cl.mode_of_record({"issue": 7}), "product")
        self.assertEqual(cl.mode_of_record({"mode": "prototype"}), "prototype")
        self.assert_clean()


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-314, check 10."""
        versions = [json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreater(tuple(int(n) for n in versions[0].split(".")), (0, 5, 19))
        contract = (ROOT / "docs" / "contract.md").read_text()
        part = contract[contract.index("### The prototype mode of a local run"):]
        part = " ".join(part[:part.index("\n### ", 1)].split())
        for text in ("(version 0.5.20)", "`run.mode`", "`Command: <command>`", "`known-faults.md`",
                     "`prototype-review`", "`review.threshold`", "`limits.review_loop`", "the depth of the review of a "
                     "tier", "are not used", "`Not possible: <reason>`", "`cannot tell`"):
            self.assertIn(text, part)
        for question in ("Does real code do what the issue asks", "Does the summary of the agent name what it did not do"):
            self.assertIn(question, part)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertTrue([line for line in decisions.splitlines()
                         if line.startswith("| B35 ") and "prototype" in line and "cheating" in line])
        self.assertIn("prototype mode", (ROOT / "docs" / "product.md").read_text())
        self.assertIn("mode", (ROOT / "charter" / "templates" / "person.toml").read_text())
        self.assertIn('# mode = "prototype"', (ROOT / "charter" / "templates" / "person.toml").read_text())
        self.assertIn('[fields."run.mode"]', (ROOT / "charter" / "schema" / "contract.toml").read_text())
        self.assertIn('[run] mode = "prototype"', cl.__doc__)


if __name__ == "__main__":
    unittest.main()
