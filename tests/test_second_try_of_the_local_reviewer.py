"""Tests of the second try of the reviewer of the code of a local run: when the report of the first read is not
complete (no line `Commit: <head>`, no line `Files not read:`, or no line of the highest open severity), the program
starts the reviewer one more time for the same head commit, in `charter-local --review` and in the reviews of
`charter-local --answer`. A fake `gh` and a fake `docker` stand on the path, as in tests/test_local_review.py and
tests/test_local_answer.py: the fake `docker` logs each command and gives, for the n-th start of the reviewer, the n-th
kind of report of FAKE_REPORTS, with a cost of its own. No container starts and no network is used.
Run: python3 -m unittest discover -s tests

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

MARKER = "<!-- charter-code-review -->"
CLAUDE_VALUE = "fake-claude-" + "value-283"
TOKENS = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
TITLE = "A person sees a greeting"
ISSUE_BODY = ("## Goal\n\nA greeting.\n\n## Acceptance checks\n\n1. The app prints a greeting.\n\n"
              "## Out of scope\n\nColours.\n")
URL = "https://github.com/bob/app/pull/12"
CORRECTED = "Corrected: the greeting has no test: a test of the greeting"
SECOND_LINE = "review: the first report is not complete: {reason}: the reviewer starts a second time on {head}"
NOT_WRITTEN = "review: no report is written: the reviewer gave no complete report in two tries: first: {first}; second: {second}"
# The three causes of a second try: the kind of report of the fake reviewer, and the reason of the program.
CAUSES = {
    "no_commit": "the report has no line `Commit: {head}` directly under its marker line, so it is not of the head "
                 "commit {head}",
    "no_unread": "the report holds no line `Files not read: none` or `Files not read: <path>, <path>` before the "
                 "severity line",
    "no_severity": "the report holds no line of the highest open severity",
}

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
else:
    sys.exit(3)
'''

# The fake docker. A container with the /review mount is the reviewer: its n-th start gives the n-th kind of
# FAKE_REPORTS (the last one after the list), for the head commit of the clone, with num_turns 10 + n, duration_ms
# 1000 * (n + 1), and total_cost_usd 0.25 * (n + 1). The kinds: `complete:<severity>`, `unread:<path>` (a complete
# report that names a file as not read), `no_commit`, `no_unread`, `no_severity`, and `no_report` (no marker line).
# A container with --check ends with 0. Each other container is the developer: it changes app.py and prints an answer.
FAKE_DOCKER = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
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

workspace = mounts["/workspace"]
if "/review" in mounts:
    n = count("reviewer")
    kinds = json.loads(os.environ.get("FAKE_REPORTS", '["complete:none"]'))
    kind = kinds[min(n, len(kinds) - 1)]
    head = subprocess.run(["git", "-C", workspace, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    severity = kind.split(":", 1)[1] if kind.startswith("complete:") else "low"
    unread = kind.split(":", 1)[1] if kind.startswith("unread:") else "none"
    rows = "" if severity == "none" else "| 1 | app.py:1 | The greeting has no test. | %s |\n" % severity
    commit = "0" * 40 if kind == "no_commit" else head
    lines = ["<!-- charter-code-review -->" if kind != "no_report" else "A review.", "Commit: %s" % commit, "",
             "## Findings", "", "| # | where | finding | severity |", "|---|---|---|---|", rows]
    if kind != "no_unread":
        lines += ["Files not read: %s" % unread, ""]
    if kind != "no_severity":
        lines += ["Highest open severity: %s" % severity]
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "\n".join(lines),
                      "num_turns": 10 + n, "duration_ms": 1000 * (n + 1), "total_cost_usd": 0.25 * (n + 1)}))
elif "--check" in args:
    count("check")
else:
    n = count("developer")
    with open(os.path.join(workspace, "app.py"), "w") as handle:
        handle.write("print('answer %d')\n" % n)
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False,
                      "result": "The answer.\n" + os.environ.get("FAKE_ANSWERS", ""),
                      "num_turns": 4, "duration_ms": 12000, "total_cost_usd": 0.3}))
'''


class Temp(unittest.TestCase):
    """A clone with a bare origin, the change request of `run/7` pushed to it with two changed files, the folder of a
    person beside it, and the fake tools."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.clone, self.folder, self.home = self.dir / "clone", self.dir / "person", self.dir / "home"
        self.origin, self.fake, self.state = self.dir / "origin.git", self.dir / "fake", self.dir / "state"
        for path in (self.clone, self.home, self.fake, self.state):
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
        (self.clone / "lib.py").write_text("NAME = 'hello'\n")
        self.git("add", ".")
        self.git("commit", "-q", "-m", TITLE)
        self.git("push", "-q", "origin", "run/7")
        self.git("checkout", "-q", "main")
        self.head = self.git("rev-parse", "run/7").strip()
        result = subprocess.run([str(BIN / "charter-person"), "--folder", str(self.folder), "--target", str(self.clone),
                                 "--repo", "App", "--person", "bob", "--quality", "python3 -m unittest",
                                 "--instructions", "README.md", "--isolation", "container"],
                                capture_output=True, text=True, check=False, env=self.env())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.contract = self.folder / "charter.toml"
        built_record.write(self.contract)
        (self.fake / "gh").write_text(FAKE_GH)
        (self.fake / "docker").write_text(FAKE_DOCKER)
        for path in self.fake.iterdir():
            path.chmod(0o755)

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return subprocess.run(["git", *args], cwd=cwd or self.clone, capture_output=True, text=True,
                              check=True).stdout

    def env(self, **extra: str) -> dict:
        env = {key: value for key, value in os.environ.items() if key not in TOKENS and not key.startswith("GIT_")}
        return {**env, "HOME": str(self.home), "PATH": f"{self.fake}:{os.environ['PATH']}",
                "CLAUDE_CODE_OAUTH_TOKEN": CLAUDE_VALUE, "FAKE_GH_LOG": str(self.gh_log),
                "FAKE_DOCKER_LOG": str(self.docker_log), "FAKE_TITLE": TITLE, "FAKE_BODY": ISSUE_BODY,
                "FAKE_PR_HEAD": getattr(self, "head", ""), "FAKE_URL": URL, "FAKE_STATE": str(self.state), **extra}

    def clean(self) -> None:
        """A fresh log, count, reviews, and records, so one test can run several reviews."""
        self.docker_log.unlink(missing_ok=True)
        shutil.rmtree(self.state, ignore_errors=True)
        self.state.mkdir()
        for name in ("reviews", "records"):
            shutil.rmtree(self.folder / name, ignore_errors=True)

    def command(self, mode: str, reports: list[str], **extra: str) -> subprocess.CompletedProcess:
        self.clean()
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                               "--issue", "7", mode], capture_output=True, text=True, check=False,
                              stdin=subprocess.DEVNULL, env=self.env(FAKE_REPORTS=json.dumps(reports), **extra))

    def review(self, *reports: str) -> subprocess.CompletedProcess:
        return self.command("--review", list(reports))

    def calls(self) -> list[list[str]]:
        log = self.docker_log
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def reviewers(self) -> list[list[str]]:
        return [args for args in self.calls() if any(a.endswith("target=/review,readonly") for a in args)]

    def brief_of(self, args: list[str]) -> str:
        return args[args.index("-p") + 1]

    def reports(self) -> list[Path]:
        folder = self.folder / "reviews"
        return sorted(folder.iterdir()) if folder.is_dir() else []

    def review_records(self) -> list[dict]:
        folder = self.folder / "records"
        return [json.loads(p.read_text()) for p in sorted(folder.glob("*-review.json"))] if folder.is_dir() else []

    def assert_back(self) -> None:
        self.assertEqual(self.git("status", "--porcelain", "--ignored"), "")
        self.assertEqual(self.git("symbolic-ref", "--short", "HEAD").strip(), "main")


class Review(Temp):
    def test_a_report_that_is_not_complete_starts_the_reviewer_a_second_time(self):
        """work-item-283, check 1."""
        for kind, reason in CAUSES.items():
            with self.subTest(cause=kind):
                result = self.review(kind, "complete:low")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                reason = reason.format(head=self.head)
                self.assertIn(SECOND_LINE.format(reason=reason, head=self.head), result.stdout)
                calls = self.reviewers()
                self.assertEqual(len(calls), 2)
                # The same brief, model, turns, mounts, and head commit: the same command, in a fresh step.
                self.assertEqual(calls[0], calls[1])
                self.assertIn(f"`Commit: {self.head}`", self.brief_of(calls[1]))
                reports = self.reports()
                self.assertEqual(len(reports), 1)
                self.assertIn(f"-issue-7-{self.head}.md", reports[0].name)
                self.assertTrue(reports[0].read_text().startswith(f"{MARKER}\nCommit: {self.head}\n"))
                self.assertIn("Highest open severity: low", result.stdout)
                self.assertNotIn("no report is written", result.stdout)
                self.assert_back()

    def test_two_reports_that_are_not_complete_end_the_step(self):
        """work-item-283, check 2."""
        for first, second in (("no_unread", "no_unread"), ("no_commit", "no_severity"), ("no_severity", "no_commit")):
            with self.subTest(first=first, second=second):
                result = self.review(first, second, "complete:low")
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                line = NOT_WRITTEN.format(first=CAUSES[first].format(head=self.head),
                                          second=CAUSES[second].format(head=self.head))
                self.assertIn(line, result.stdout.splitlines())
                self.assertEqual(len(self.reviewers()), 2)
                self.assertEqual(self.reports(), [])
                self.assertEqual(result.stdout.count("the reviewer starts a second time"), 1)
                self.assert_back()

    def test_no_second_try_in_each_other_case(self):
        """work-item-283, check 3."""
        result = self.review("complete:low", "no_unread")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(self.reviewers()), 1)
        self.assertNotIn("second time", result.stdout)
        self.assertEqual(len(self.reports()), 1)
        # A final answer with no report: no second try, and the step ends as today.
        result = self.review("no_report", "complete:low")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(len(self.reviewers()), 1)
        self.assertNotIn("second time", result.stdout)
        self.assertNotIn("two tries", result.stdout)
        self.assertIn("review: no report is written: ", result.stdout)
        self.assertIn("holds no marker line", result.stdout)
        self.assertEqual(self.reports(), [])
        self.assert_back()

    def test_the_second_read_for_the_files_not_read_stays(self):
        """work-item-283, check 4."""
        result = self.review("no_unread", "unread:lib.py", "complete:medium")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = self.reviewers()
        self.assertEqual(len(calls), 3)
        self.assertIn("the reviewer starts a second time", result.stdout)
        self.assertIn("a second read starts", result.stdout)
        self.assertIn("names the files of /review/not-read.md as not read", self.brief_of(calls[2]))
        self.assertIn("the report of the second read", result.stdout)
        reports = self.reports()
        self.assertEqual(len(reports), 1)
        self.assertIn("Highest open severity: medium", reports[0].read_text())
        # A report of the round that is not complete starts no try more: the step ends as today.
        result = self.review("no_severity", "unread:lib.py", "no_unread", "complete:low")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(len(self.reviewers()), 3)
        self.assertEqual(result.stdout.count("the reviewer starts a second time"), 1)
        self.assertNotIn("two tries", result.stdout)
        self.assertIn("review: no report is written: " + CAUSES["no_unread"], result.stdout)
        self.assertEqual(self.reports(), [])
        self.assert_back()


class Record(Temp):
    def test_the_record_names_both_tries_and_their_cost(self):
        """work-item-283, check 5."""
        # The starts: the first try (cost 0.25, 10 turns, 1 s), the second try (0.5, 11, 2 s), the second read
        # (0.75, 12, 3 s).
        result = self.review("no_unread", "unread:lib.py", "complete:low")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        records = self.review_records()
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["outcome"], cl.REVIEWED)
        self.assertEqual(record["tries"], 2)
        measured = record["first_try"].pop("measured_seconds")
        self.assertIsInstance(measured, float)
        self.assertLessEqual(measured, record["measured_seconds"])
        self.assertEqual(record["first_try"], {"reason": CAUSES["no_unread"], "turns": 10, "duration_seconds": 1.0,
                                               "cost_usd": 0.25})
        self.assertEqual(record["turns"], 33)
        self.assertEqual(record["duration_seconds"], 6.0)
        self.assertAlmostEqual(record["cost_usd"], 1.5)
        # No second try: tries 1 and first_try null.
        result = self.review("complete:low")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        record = self.review_records()[0]
        self.assertEqual(record["tries"], 1)
        self.assertIsNone(record["first_try"])
        self.assertEqual(record["turns"], 10)
        self.assertAlmostEqual(record["cost_usd"], 0.25)
        # Two tries that failed: the record is written, with the reason that names both tries.
        result = self.review("no_commit", "no_severity")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        record = self.review_records()[0]
        self.assertEqual(record["outcome"], cl.FAILED_AGENT)
        self.assertEqual(record["reason"], cl.msg("two_tries", first=CAUSES["no_commit"].format(head=self.head),
                                                  second=CAUSES["no_severity"]))
        self.assertEqual(record["tries"], 2)
        self.assertEqual(record["first_try"]["reason"], CAUSES["no_commit"].format(head=self.head))
        self.assertIsNone(record["report"])
        self.assertAlmostEqual(record["cost_usd"], 0.75)
        self.assertEqual(record["turns"], 21)


class Answer(Temp):
    def test_the_review_of_an_answer_gets_the_second_try(self):
        """work-item-283, check 6: the review of step 2 and the review of step 6 of --answer."""
        result = self.command("--answer", ["no_unread", "complete:medium", "no_severity", "complete:none"],
                              FAKE_ANSWERS=CORRECTED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(self.reviewers()), 4)
        self.assertEqual(result.stdout.count("the reviewer starts a second time"), 2)
        new = self.git("rev-parse", "run/7", cwd=self.origin).strip()
        self.assertNotEqual(new, self.head)
        self.assertIn(SECOND_LINE.format(reason=CAUSES["no_unread"], head=self.head), result.stdout)
        self.assertIn(SECOND_LINE.format(reason=CAUSES["no_severity"], head=new), result.stdout)
        self.assertIn("decision: answer: round 1 of 3, open at medium or above", result.stdout)
        self.assertIn("decision: no answer: no reviewer has an open finding at medium or above", result.stdout)
        reports = self.reports()
        self.assertEqual(len(reports), 2)
        self.assertIn(f"-issue-7-{self.head}.md", reports[0].name)
        self.assertIn(f"-issue-7-{new}.md", reports[1].name)
        self.assertEqual([record["tries"] for record in self.review_records()], [2, 2])
        self.assert_back()
        # Two tries that fail in the review of an answer: the same handling of the failure as today.
        self.head = new
        result =self.command("--answer", ["no_unread", "no_unread"])
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(NOT_WRITTEN.format(first=CAUSES["no_unread"], second=CAUSES["no_unread"]),
                      result.stdout.splitlines())
        self.assertEqual(len(self.reviewers()), 2)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-283, check 7. small-points-of-iteration-7, check 2."""
        core = json.loads((ROOT / "charter" / ".claude-plugin" / "plugin.json").read_text())["version"]
        practices = json.loads((ROOT / "charter-practices" / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertEqual(core, practices)
        self.assertGreaterEqual(tuple(int(part) for part in core.split(".")), (0, 5, 7))
        contract = (ROOT / "docs" / "contract.md").read_text()
        start = contract.index("### The review of a local run")
        section = " ".join(contract[start:contract.index("\n### ", start + 1)].split())
        self.assertIn("The second try of the reviewer (version 0.5.7)", section)
        for word in ("`no_commit`", "`no_unread_line`", "`no_severity`", "`tries`", "`first_try`",
                     "`review: the first report is not complete: <reason>: the reviewer starts a second time on <head>`",
                     "`review: no report is written: the reviewer gave no complete report in two tries: first: <reason>; "
                     "second: <reason>`"):
            self.assertIn(word, section)
        help_text = subprocess.run([str(BIN / "charter-local"), "--help"], capture_output=True, text=True,
                                   check=False).stdout
        flat = " ".join(help_text.split())
        self.assertIn("starts the reviewer a second time on the same commit", flat)
        self.assertIn("one second try of the reviewer", flat)
        self.assertIn("`first_try`", flat)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("the program starts the reviewer a second time on the same commit", product)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertRegex(decisions, r"(?m)^\| B\d+ \| The reviewer of the code of a local run gets one second try")


if __name__ == "__main__":
    unittest.main()
