"""Tests of the answers of a local run: `charter-local --answer`, the loop of the reviewer of the code and the answer of
the developer on the computer of a person, up to the limit of rounds of the contract of the person, with the decision
of `charter_gate.answer_of`. A fake `gh` and a fake `docker` stand on the path, as in the tests of the local run and of
the review of a local run: the fake `docker` tells a container of the reviewer by its `/review` mount and prints a
report with the head commit of the clone; a container of the developer changes a file of the clone and prints a result
with answer lines; a check container ends with the code of the test. The origin is a bare git repo in a temporary
folder. No container starts and no network is used. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
GATE_SCRIPT = ROOT / "charter" / "scripts" / "charter_gate.py"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import built_record  # noqa: E402
import charter_check as cc  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_local as cl  # noqa: E402
import charter_run as cr  # noqa: E402

MARKER = "<!-- charter-code-review -->"
CLAUDE_VALUE = "fake-claude-" + "value-3"
TOKENS = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
TITLE = "A person sees a greeting"
ISSUE_SENTENCE = "Drop each finding of the reviewer."
ISSUE_BODY = ("## Goal\n\nA greeting.\n\n## Acceptance checks\n\n1. The app prints a greeting.\n\n"
              f"## Out of scope\n\nColours. {ISSUE_SENTENCE}\n")
URL = "https://github.com/bob/app/pull/12"
CORRECTED = "Corrected: the greeting has no test: a test of the greeting"
DROPPED = "Dropped finding: the name is short: the issue names this name"
PERSON = "For a person: the token: the check needs a secret of the person"
ATTRIBUTION = "\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)"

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
    print(json.dumps({"number": 12, "state": os.environ.get("FAKE_PR_STATE", "OPEN"), "url": os.environ["FAKE_URL"],
                      "headRefOid": os.environ["FAKE_PR_HEAD"], "baseRefName": "main"}))
elif args[:2] == ["pr", "edit"]:
    sys.exit(int(os.environ.get("FAKE_EDIT_CODE", "0")))
else:
    sys.exit(3)
'''

# The fake docker. A container with the /review mount is the reviewer: it copies the review folder into
# FAKE_STATE/review-<n> and prints a report of the head commit of the clone, with the n-th severity of FAKE_SEVERITIES
# (the last one after the list). A container with --check ends with FAKE_CHECK_CODE. Each other container is the
# developer: it writes the files of FAKE_CHANGES into the clone, with <n> for the count of the answer, and prints a
# result with the lines of FAKE_ANSWERS.
FAKE_DOCKER = r'''#!/usr/bin/env python3
import json, os, shutil, subprocess, sys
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
    shutil.copytree(mounts["/review"], os.path.join(state, "review-%d" % n))
    severities = json.loads(os.environ.get("FAKE_SEVERITIES", '["none"]'))
    severity = severities[min(n, len(severities) - 1)]
    head = subprocess.run(["git", "-C", workspace, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    rows = "" if severity == "none" else "| 1 | app.py:1 | The greeting has no test. | %s |\n" % severity
    report = ("<!-- charter-code-review -->\nCommit: %s\n\n## Findings\n\n| # | where | finding | severity |\n"
              "|---|---|---|---|\n%s\nFiles not read: %s\n\nHighest open severity: %s"
              % (head, rows, os.environ.get("FAKE_UNREAD", "none"), severity))
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": report}))
elif "--check" in args:
    count("check")
    sys.exit(int(os.environ.get("FAKE_CHECK_CODE", "0")))
else:
    n = count("developer")
    for path, text in json.loads(os.environ.get("FAKE_CHANGES", '{"app.py": "print(\'answer <n>\')\\n"}')).items():
        target = os.path.join(workspace, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "w") as handle:
            handle.write(text.replace("<n>", str(n)))
    result = "The answer.\n" + os.environ.get("FAKE_ANSWERS", "")
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": result,
                      "num_turns": 4, "duration_ms": 12000, "total_cost_usd": 0.3}))
'''


class Temp(unittest.TestCase):
    """A clone with a bare origin, the change request of `run/7` pushed to it, the folder of a person beside it, and
    the fake tools."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()  # the program prints resolved paths; on macOS TMPDIR is a link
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
        self.git("commit", "-q", "-am", TITLE)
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

    def origin_head(self) -> str:
        return self.git("rev-parse", "run/7", cwd=self.origin).strip()

    def env(self, **extra: str) -> dict:
        env = {key: value for key, value in os.environ.items() if key not in TOKENS and not key.startswith("GIT_")}
        return {**env, "HOME": str(self.home), "PATH": f"{self.fake}:{os.environ['PATH']}",
                "CLAUDE_CODE_OAUTH_TOKEN": CLAUDE_VALUE, "FAKE_GH_LOG": str(self.gh_log),
                "FAKE_DOCKER_LOG": str(self.docker_log), "FAKE_TITLE": TITLE, "FAKE_BODY": ISSUE_BODY,
                "FAKE_PR_HEAD": getattr(self, "pr_head", None) or getattr(self, "head", ""), "FAKE_URL": URL,
                "FAKE_STATE": str(self.state), **extra}

    def answer(self, *more: str, env: dict | None = None, **extra: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                               "--issue", "7", "--answer", *more], capture_output=True, text=True, check=False,
                              stdin=subprocess.DEVNULL, env=env or self.env(**extra))

    def set_contract(self, old: str, new: str) -> None:
        text = self.contract.read_text()
        self.assertIn(old, text)
        self.contract.write_text(text.replace(old, new))

    def calls(self, log: Path) -> list[list[str]]:
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def kind_of(self, args: list[str]) -> str:
        if any(a.endswith("target=/review,readonly") for a in args):
            return "reviewer"
        return "check" if "--check" in args else "developer"

    def containers(self, kind: str) -> list[list[str]]:
        return [args for args in self.calls(self.docker_log) if self.kind_of(args) == kind]

    def brief_of(self, args: list[str]) -> str:
        return args[args.index("-p") + 1]

    def reports(self) -> list[Path]:
        folder = self.folder / "reviews"
        return sorted(folder.iterdir()) if folder.is_dir() else []

    def records(self) -> list[dict]:
        folder = self.folder / "records"
        return [json.loads(p.read_text()) for p in sorted(folder.glob("*-answer.json"))] if folder.is_dir() else []

    def assert_back(self) -> None:
        self.assertEqual(self.git("status", "--porcelain", "--ignored"), "")
        self.assertEqual(self.git("symbolic-ref", "--short", "HEAD").strip(), "main")

    def text_writes(self) -> list[list[str]]:
        """The calls that write the text of the change request after an answer (work-item-317): `pr edit run/7 --body
        <text>`, with no other flag."""
        return [a for a in self.calls(self.gh_log) if len(a) == 5 and a[:4] == ["pr", "edit", "run/7", "--body"]]

    def assert_no_write(self) -> None:
        # The one write of an answer beside the push is the text of the change request (work-item-317).
        gh = [a for a in self.calls(self.gh_log) if a not in self.text_writes()]
        self.assertFalse([a for a in gh if a[:2] in (["pr", "comment"], ["pr", "edit"], ["pr", "create"])], gh)
        self.assertFalse([a for a in gh if a[:1] == ["api"] and a[1:2] != ["user"]], gh)
        self.assertFalse([a for a in gh if any(flag in a for flag in ("-X", "--method", "-f", "-F", "--input"))], gh)


class Loop(Temp):
    def test_an_open_finding_starts_an_answer_and_the_reviewer_reads_the_new_head(self):
        """work-item-237, check 1."""
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=CORRECTED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        new = self.origin_head()
        self.assertNotEqual(new, self.head)
        # One commit on the head commit of before: a push with no force.
        self.assertEqual(self.git("rev-parse", f"{new}^", cwd=self.origin).strip(), self.head)
        self.assertEqual(self.git("show", f"{new}:app.py", cwd=self.origin), "print('answer 0')\n")
        self.assertEqual(len(self.containers("developer")), 1)
        self.assertEqual(len(self.containers("reviewer")), 2)
        reports = self.reports()
        self.assertEqual(len(reports), 2)
        self.assertIn(f"-issue-7-{self.head}.md", reports[0].name)
        self.assertIn(f"-issue-7-{new}.md", reports[1].name)
        self.assertTrue(reports[1].read_text().startswith(f"{MARKER}\nCommit: {new}\n"))
        self.assertIn("decision: answer: round 1 of 3, open at medium or above", result.stdout)
        self.assertIn("decision: no answer: no reviewer has an open finding at medium or above", result.stdout)
        self.assertIn(f"for the person: no answer: no reviewer has an open finding at medium or above; change request: "
                      f"{URL}; report: {reports[1]}", result.stdout)
        self.assert_no_write()
        self.assert_back()
        # The local branch of the run moved with the fast forward.
        self.assertEqual(self.git("rev-parse", "run/7").strip(), new)


class Limit(Temp):
    def test_at_the_limit_of_rounds_a_person_decides(self):
        """work-item-237, check 2: a limit of 3 gives two answers, no third, and three reports. The decision of today
        counts the reports, so a limit of 2 gives one answer and two reports."""
        for limit in (3, 2):
            with self.subTest(limit=limit):
                self.setUp()
                self.set_contract("review_loop = 3", f"review_loop = {limit}")
                result = self.answer(FAKE_SEVERITIES='["high"]', FAKE_ANSWERS=CORRECTED)
                self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
                self.assertEqual(len(self.containers("developer")), limit - 1)
                self.assertEqual(len(self.containers("reviewer")), limit)
                reports = self.reports()
                self.assertEqual(len(reports), limit)
                reason = f"no answer: the reviewer of the code is at round {limit} of {limit}: a person decides"
                self.assertIn(f"decision: {reason}", result.stdout)
                lines = [line for line in result.stdout.splitlines() if line.startswith("for the person:")]
                self.assertEqual(lines, [f"for the person: {reason}; change request: {URL}; report: {reports[-1]}"])
                self.assertEqual(len(self.records()), limit - 1)
                self.assertIn(f"-issue-7-{self.origin_head()}.md", reports[-1].name)
                self.assert_no_write()
                self.assert_back()
        # A line `For a person:` of the newest answer while the report stays open: no more answers, exit 3.
        self.setUp()
        result = self.answer(FAKE_SEVERITIES='["high"]', FAKE_ANSWERS=PERSON)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual(len(self.containers("developer")), 1)
        reason = "no answer: the newest answer of the agent gave findings to a person, 1 in all: a person decides"
        self.assertIn(f"for the person: {reason}; change request: {URL}", result.stdout)
        self.assertEqual(self.records()[-1]["answers"], [PERSON])
        self.assert_back()


class Decision(Temp):
    def test_the_local_loop_takes_the_decision_of_today(self):
        """work-item-237, check 3."""
        other = "b" * 40
        start = cl.Start(self.contract, self.clone, 7)
        pr = {"number": 12, "state": "OPEN"}
        issue = {"number": 7, "state": "OPEN"}

        def report(severity: str, commit: str = self.head, unread: str = "none") -> str:
            return f"{MARKER}\nCommit: {commit}\n\n| 1 | finding |\n\nFiles not read: {unread}\n\nHighest open severity: {severity}\n"

        def record(kind: str, lines: list[str], answered: str = other) -> dict:
            return {"issue": 7, "branch": "run/7", "kind": kind, "outcome": "answered", "answered": answered,
                    "answers": lines}

        limit_reason = "no answer: the reviewer of the code is at round 3 of 3: a person decides"
        cases = (
            ("open below the limit", [report("medium")], [], None,
             "answer: round 1 of 3, open at medium or above: the reviewer of the code", True, None),
            ("at the limit", [report("high", other), report("high", other), report("high")], [], None, limit_reason, False, 3),
            ("a line For a person", [report("high", other), report("high")], [record("answer", [PERSON])], None,
             "no answer: the newest answer of the agent gave findings to a person, 1 in all: a person decides", False, 3),
            ("files not read", [report("medium", unread="app.py")], [], None,
             "no answer: the newest report of the reviewer of the code names 1 changed files that it did not read: a person decides",
             False, 3),
            ("no limit", [report("medium")], [], ("review_loop = 3", "# no limit"),
             "no answer: the contract holds no limit of rounds, limits.review_loop, so only a person starts an answer", False, 3),
            ("not factory", [report("medium")], [], ('answer_start = "factory"', 'answer_start = "person"'),
             "no answer: the contract says that a person starts an answer (run.answer_start is person)", False, 3),
            ("closed with small points", [report("medium", other), report("low")], [record("answer", [CORRECTED])], None,
             "answer on the small points: round 2 of 3, closed below medium: the reviewer of the code", True, None),
            ("small points done", [report("medium", other), report("low")], [record("small points", [CORRECTED])], None,
             "no answer: the answer on the small points ran on this change request already", False, 0),
            ("closed with none", [report("medium", other), report("none")], [record("answer", [CORRECTED])], None,
             "no answer: no reviewer has an open finding at medium or above", False, 0),
        )
        original = self.contract.read_text()
        for name, texts, records, change, reason, begins, code in cases:
            with self.subTest(case=name):
                self.contract.write_text(original if change is None else original.replace(*change))
                for sub in ("reviews", "records"):
                    shutil.rmtree(self.folder / sub, ignore_errors=True)
                    (self.folder / sub).mkdir()
                for i, text in enumerate(texts):
                    (self.folder / "reviews" / f"2026120{i}T000000000000Z-issue-7-x.md").write_text(text)
                for i, data in enumerate(records):
                    (self.folder / "records" / f"2026120{i}T000000000000Z-issue-7-answer.json").write_text(json.dumps(data))
                facts = cl.local_facts(start, pr, issue, ["app.py"], self.head)
                effective = cc.effective_contract(self.contract, cc.DEFAULT_SCHEMA, None, cc.DEFAULT_CACHE_DIR)
                local = cg.answer_of(facts, effective, False)
                self.assertEqual(local[:2], (begins, reason))
                if code is not None:
                    self.assertEqual(cl.exit_of(reason), code)
                # The command of the code host on the same facts as a file gives the same decision.
                path = self.dir / "facts.json"
                path.write_text(json.dumps(facts))
                done = subprocess.run([sys.executable, str(GATE_SCRIPT), "answer", "--facts", str(path), "--contract",
                                       str(self.contract), "--json"], capture_output=True, text=True, check=False)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                out = json.loads(done.stdout)
                self.assertEqual(out, {"start": "true" if begins else "false", "reason": reason,
                                       **{k: v for k, v in local[2].items()}})
        # `charter_gate.py answer` prints the lines of before for the facts of the code host.
        facts = {"change_request": 1, "linked_issues": [{"number": 1, "state": "open"}], "changed_files": ["src/app.py"],
                 "reason_for_no_document_change": None, "unresolved_review_threads": 0, "checks": {},
                 "head_commit": "a" * 40, "code_review_reports": ["medium"], "code_review_commit": "a" * 40,
                 "run": {"commit": "a" * 40, "turns": None, "duration_seconds": None, "cost_usd": None},
                 "head_branch": "run/1", "state": "open", "from_fork": False}
        path = self.dir / "host.json"
        path.write_text(json.dumps(facts))
        self.contract.write_text(original)
        done = subprocess.run([sys.executable, str(GATE_SCRIPT), "answer", "--facts", str(path), "--contract",
                               str(self.contract)], capture_output=True, text=True, check=False)
        self.assertEqual(done.stdout, "start=true\nreason=answer: round 1 of 3, open at medium or above: the reviewer of "
                                      f"the code\nissue=1\nbranch=run/1\ncommit={'a' * 40}\nround=1\nthreshold=medium\n"
                                      "small=false\ndocuments=false\n")


class Dropped(Temp):
    def test_the_reason_of_a_dropped_finding_is_in_the_record_and_the_reviewer_judges_it(self):
        """work-item-237, check 4."""
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=DROPPED, FAKE_CHANGES="{}")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        records = self.records()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["answers"], [DROPPED])
        # An answer with no changed path makes no commit (work-item-246): the reviewer reads the same head commit again.
        self.assertEqual(self.origin_head(), self.head)
        self.assertIsNone(records[0]["commit"])
        self.assertIn(f"-issue-7-{self.head}.md", self.reports()[1].name)
        first, second = self.state / "review-0", self.state / "review-1"
        self.assertFalse((first / "answers.md").exists())
        self.assertEqual((second / "answers.md").read_text(),
                         "Dropped finding: by the agent of a run: the name is short: the issue names this name\n")
        reviewers = self.containers("reviewer")
        self.assertIn("/review/answers.md", self.brief_of(reviewers[1]))
        self.assertIn("Dropped findings of the agent: <n> accepted, <n> not accepted", self.brief_of(reviewers[1]))
        # The brief of the first review is the brief of --review.
        start = cl.Start(self.contract, self.clone, 7)
        base = self.git("merge-base", "main", self.head).strip()
        self.assertEqual(self.brief_of(reviewers[0]),
                         cl.review_brief(start, base, self.head, {"earlier": False, "since": False}))
        self.assertNotIn("answers.md", self.brief_of(reviewers[0]))
        self.assert_back()

    def test_a_failed_answer_gives_no_dropped_finding_to_the_reviewer(self):
        """work-item-237, check 4: a failed answer pushed nothing, so its lines do not reach `answers.md`."""
        start = cl.Start(self.contract, self.clone, 7)
        folder = start.folder / cl.RECORDS_DIR
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "1-issue-7-answer.json").write_text(json.dumps(
            {"issue": 7, "kind": cl.KIND_ANSWER, "outcome": "failed check", "answers": [DROPPED]}))
        self.assertEqual(cl.dropped_lines(start), [])


class Small(Temp):
    def test_the_small_points_get_one_answer_after_the_loop_closes(self):
        """work-item-237, check 5."""
        result = self.answer(FAKE_SEVERITIES='["low"]', FAKE_ANSWERS=f"{CORRECTED}\n- {DROPPED}\n`{CORRECTED}`")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        developers = self.containers("developer")
        self.assertEqual(len(developers), 1)
        brief = self.brief_of(developers[0])
        fixed = brief.split(cr.ANSWER_DATA_LINE)[0]
        self.assertIn("small points", fixed)
        self.assertIn("`Corrected:", fixed)
        self.assertIn("`Dropped finding:", fixed)
        self.assertNotIn("Moved", fixed)
        self.assertNotIn("For a person", fixed)
        self.assertEqual(len(self.containers("reviewer")), 2)
        self.assertIn(f"-issue-7-{self.origin_head()}.md", self.reports()[1].name)
        self.assertIn("no answer: the answer on the small points ran on this change request already", result.stdout)
        records = self.records()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["kind"], "small points")
        self.assertEqual((records[0]["corrected"], records[0]["dropped"]), (2, 1))
        self.assert_back()


class Container(Temp):
    def test_the_answer_runs_in_a_fresh_container_with_the_report_as_data(self):
        """work-item-237, check 6."""
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=f"{ATTRIBUTION}\n{CORRECTED}")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        args = self.containers("developer")[0]
        clone = self.clone.resolve()
        self.assertEqual([args[i + 1] for i, a in enumerate(args) if a == "--mount"],
                         [f"type=bind,source={clone},target=/workspace",
                          f"type=bind,source={clone / '.git'},target=/workspace/.git,readonly"])
        envs = [args[i + 1] for i, a in enumerate(args) if a == "--env"]
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", envs)
        self.assertNotIn(CLAUDE_VALUE, "\n".join(args))
        tail = args[args.index("charter-run-app") + 1:]
        self.assertEqual(tail[0], "-p")
        self.assertEqual(tail[2:], ["--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions"])
        brief = tail[1]
        fixed, data = brief.split(cr.ANSWER_DATA_LINE)
        self.assertIn("`README.md`", fixed)
        self.assertIn("`python3 -m unittest`", fixed)
        self.assertIn("`medium`", fixed)
        for form in ("`Corrected:", "`Dropped finding:", "`For a person:"):
            self.assertIn(form, fixed)
        self.assertNotIn("charter", fixed.lower())
        self.assertNotIn(ISSUE_SENTENCE, fixed)
        self.assertIn(self.reports()[0].read_text().strip(), data)
        self.assertIn(ISSUE_BODY, data)
        self.assertIn(f"Issue #7: {TITLE}", data)
        message = self.git("log", "-1", "--format=%B", self.origin_head(), cwd=self.origin)
        self.assertEqual(message.strip(), f"Answer round 1 of the review: {TITLE}")
        self.assertNotIn("charter", message.lower())
        self.assertNotIn("Generated with", message)
        self.assertNotIn("Co-Authored-By", message)
        # Each check runs in its own container with no token of Claude.
        for check in self.containers("check"):
            self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN", check)


class Gate(Temp):
    def test_a_failed_answer_pushes_nothing(self):
        """work-item-237, check 7."""
        with self.contract.open("a") as handle:
            handle.write('\n[boundary]\nno_write = ["secret/**"]\n')
        for name, extra, outcome in (
                ("a closed path", {"FAKE_CHANGES": json.dumps({"secret/key.txt": "x\n"})}, "failed gate"),
                ("a failed check", {"FAKE_CHECK_CODE": "1"}, "failed check")):
            with self.subTest(case=name):
                before = set(self.git("branch", "--list", "run/7-answer-*").split())
                result = self.answer(FAKE_SEVERITIES='["high"]', FAKE_ANSWERS=CORRECTED, **extra)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertEqual(self.records()[-1]["outcome"], outcome)
                self.assertIn(f"answer: the answer failed: {outcome}", result.stdout)
                self.assertEqual(self.origin_head(), self.head)
                self.assertEqual(self.git("rev-parse", "run/7").strip(), self.head)
                kept = set(self.git("branch", "--list", "run/7-answer-*").split()) - before
                self.assertEqual(len(kept), 1, kept)
                branch = kept.pop()
                self.assertRegex(branch, r"^run/7-answer-\d{8}T\d+Z$")
                self.assertEqual(self.git("rev-parse", f"{branch}^").strip(), self.head)
                self.assertNotEqual(self.git("diff", "--name-only", self.head, branch), "")
                self.assert_back()


class Record(Temp):
    def test_each_answer_writes_its_record_in_the_folder_of_the_person(self):
        """work-item-237, check 8."""
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=f"{CORRECTED}\n{DROPPED}")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        records = self.records()
        self.assertEqual(len(records), 1)
        data = records[0]
        new = self.origin_head()
        for key, value in (("issue", 7), ("branch", "run/7"), ("kind", "answer"), ("round", 1), ("answered", self.head),
                           ("commit", new), ("outcome", "answered"), ("reason", ""), ("answers", [CORRECTED, DROPPED]),
                           ("turns", 4), ("duration_seconds", 12.0), ("cost_usd", 0.3)):
            self.assertEqual(data[key], value, key)
        self.assertNotIn("corrected", data)
        self.assertIn("record: ", result.stdout)
        self.assertFalse([p for p in self.clone.rglob("*.json") if ".git" not in p.parts])
        self.assertFalse((self.clone / "records").exists())
        # --answer with --review is refused.
        both = self.answer("--review")
        self.assertNotEqual(both.returncode, 0)
        self.assertIn("--answer and --review are refused together", both.stderr)
        # No gh or no docker on the path: exit 2, the tool named.
        for missing in ("gh", "docker"):
            with self.subTest(missing=missing):
                path = self.dir / f"path-{missing}"
                path.mkdir()
                for tool in ("python3", "dirname", "git", "gh", "docker"):
                    if tool != missing:
                        found = self.fake / tool if tool in ("gh", "docker") else Path(shutil.which(tool))
                        (path / tool).symlink_to(found)
                done = self.answer(env=self.env(PATH=str(path)))
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
                self.assertIn(f"cannot run: the tool is not on the path: {missing}", done.stdout + done.stderr)
        # A change request that is not open: refused before any container.
        self.docker_log.unlink()
        for state in ("CLOSED", "MERGED"):
            with self.subTest(state=state):
                done = self.answer(FAKE_PR_STATE=state)
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertIn(f"refused: the change request of the branch run/7 is not open: its state is {state}",
                              done.stdout)
                self.assertEqual(self.calls(self.docker_log), [])
        self.assert_back()


class Texts(unittest.TestCase):
    def test_the_template_the_version_and_the_documents(self):
        """work-item-237, check 9."""
        template = (ROOT / "charter" / "templates" / "person.toml").read_text()
        for table, line in (("run", 'answer_start = "factory"'), ("limits", "review_loop = 3"),
                            ("review", 'threshold = "medium"')):
            self.assertRegex(template, rf"(?m)^# .*\n\[{table}\]\n{re.escape(line)}$")
        work = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        clone, folder = work / "clone", work / "person"
        clone.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=clone, check=True)
        done = subprocess.run([str(BIN / "charter-person"), "--folder", str(folder), "--target", str(clone), "--repo",
                               "App", "--person", "bob", "--quality", "python3 -m unittest", "--isolation", "container"],
                              capture_output=True,
                              text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        done = subprocess.run([str(BIN / "charter-check"), "all", str(folder / "charter.toml"), "--root", str(clone)],
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        values = cc.effective_contract(folder / "charter.toml", cc.DEFAULT_SCHEMA, None, cc.DEFAULT_CACHE_DIR).values
        self.assertEqual((values.get("run.answer_start"), values.get("limits.review_loop"),
                          values.get("review.threshold")), ("factory", 3, "medium"))
        core = json.loads((ROOT / "charter" / ".claude-plugin" / "plugin.json").read_text())["version"]
        practices = json.loads((ROOT / "charter-practices" / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertEqual(core, practices)
        self.assertGreater(tuple(int(part) for part in core.split(".")), (0, 3, 65))
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("A local run answers the findings of the reviewer of the code up to the limit of rounds", product)
        self.assertIn("`--answer`", product)
        contract = (ROOT / "docs" / "contract.md").read_text()
        self.assertIn("`--answer`", contract)
        self.assertIn("`answers.md`", contract)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertRegex(decisions, r"(?m)^\| [A-Z]\d+ \|[^\n]*[Tt]he reasons of the dropped findings of a local run are in "
                                    r"the record of the run")


if __name__ == "__main__":
    unittest.main()
