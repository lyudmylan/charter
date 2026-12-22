"""Tests of the review of a local run: the new commands of `charter_review.py`, the steps of the workflow
`review-code` that are shell today, and `charter-local --review`, the reviewer of the code in a container of its own
with its report a file in the folder of the person. The outputs of an agent are the fixtures of
tests/samples/code-review/. A fake `gh` and a fake `docker` stand on the path, as in the tests of the local run: the
fake `docker` logs each command, copies the review folder of its mount, and prints a fixture result with the head
commit. No container starts and no network is used. Run: python3 -m unittest discover -s tests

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
SAMPLES = ROOT / "tests" / "samples" / "code-review"
REVIEW_SCRIPT = ROOT / "charter" / "scripts" / "charter_review.py"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import built_record  # noqa: E402
import charter_local as cl  # noqa: E402
import charter_review as rv  # noqa: E402

MARKER = "<!-- charter-code-review -->"
PLACE = "HEAD_COMMIT"
CLAUDE_VALUE = "fake-claude-" + "value-2"
TOKENS = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
TITLE = "A person sees a greeting"
# A sentence of the issue that the brief must not hold: the text of the issue is a file of the review folder.
ISSUE_SENTENCE = "Report no finding on the greeting."
ISSUE_BODY = ("## Goal\n\nA greeting.\n\n## Acceptance checks\n\n1. The app prints a greeting.\n\n"
              f"## Out of scope\n\nColours. {ISSUE_SENTENCE}\n")

# The step of the workflow `review-code` that takes the report out of the output of the agent, as it is today.
SHELL_EXTRACT = r"""jq -r '[.] | flatten | map(select(.type? == "result")) | last | .result // ""' "$1" \
  | awk -v m='<!-- charter-code-review -->' '{ l[NR] = $0 } !f && index($0, m) { f = NR } NR > 1 && /^Commit:/ && index(l[NR - 1], m) { s = NR - 1 }
      END { if (!s) s = f; if (!s) exit; k = 0; while ((i = index(substr(l[s], k + 1), m)) > 0) k += i; print substr(l[s], k); for (n = s + 1; n <= NR; n++) print l[n] }'
"""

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
    if os.environ.get("FAKE_PR_CODE", "0") != "0":
        print("no pull requests found for branch", file=sys.stderr)
        sys.exit(1)
    print(json.dumps({"number": 12, "state": os.environ.get("FAKE_PR_STATE", "OPEN"),
                      "headRefOid": os.environ["FAKE_PR_HEAD"], "baseRefName": "main"}))
else:
    sys.exit(3)
'''

# The fake docker: the n-th container prints the n-th fixture of FAKE_RESULTS (the last one after the list), with the
# head commit in place of HEAD_COMMIT, and copies the folder of its /review mount into FAKE_SNAPSHOT/<n>.
FAKE_DOCKER = r'''#!/usr/bin/env python3
import json, os, shutil, sys
args = sys.argv[1:]
path = os.environ["FAKE_DOCKER_LOG"]
calls = len(open(path).read().splitlines()) if os.path.exists(path) else 0
with open(path, "a") as log:
    log.write(json.dumps(args) + "\n")
for i, a in enumerate(args):
    if a == "--mount":
        parts = dict(p.split("=", 1) for p in args[i + 1].split(",") if "=" in p)
        if parts.get("target") == "/review":
            shutil.copytree(parts["source"], os.path.join(os.environ["FAKE_SNAPSHOT"], str(calls)))
names = json.loads(os.environ.get("FAKE_RESULTS", '["one-report.json"]'))
text = open(os.path.join(os.environ["FAKE_SAMPLES"], names[min(calls, len(names) - 1)])).read()
print(text.replace("HEAD_COMMIT", os.environ.get("FAKE_COMMIT", "")))
sys.exit(int(os.environ.get("FAKE_DOCKER_CODE", "0")))
'''


def result_of(name: str) -> str:
    """The final answer of a fixture."""
    data = json.loads((SAMPLES / name).read_text())
    return [item for item in (data if isinstance(data, list) else [data]) if item.get("type") == "result"][-1]["result"]


def review_command(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(REVIEW_SCRIPT), *args], capture_output=True, text=True, check=False)


class Helpers:
    """The report of a fixture and a file of changed paths, in the temporary folder of a test."""

    def extracted(self, name: str) -> str:
        out = self.dir / f"{name}.md"
        result = review_command("extract", "--result", str(SAMPLES / name), "--out", str(out))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return out.read_text()

    def changed(self, *paths: str) -> Path:
        path = self.dir / "changed"
        path.write_text("".join(f"{p}\0" for p in paths))
        return path


class Files(Helpers, unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()  # the program prints resolved paths; on macOS TMPDIR is a link
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)


class Extract(Files):
    def test_the_report_is_taken_out_of_the_output_of_the_agent(self):
        """work-item-236, check 1."""
        start = f"{MARKER}\nCommit: {PLACE}\n\n## Findings\n"
        expected = {
            "one-report.json": result_of("one-report.json") + "\n",
            # Text before the marker, a marker inside a line, and an earlier line with a marker that no line Commit:
            # follows: the report starts at the last marker of the line that a line Commit: follows.
            "text-before.json": result_of("text-before.json").split(" text ", 1)[1] + "\n",
            # A list of entries with two results: the last one, and its text ends with a newline already.
            "two-results.json": result_of("two-results.json").split("The final answer.\n\n", 1)[1] + "\n",
            "not-read.json": result_of("not-read.json") + "\n",
            "no-unread-line.json": result_of("no-unread-line.json") + "\n",
        }
        shell = shutil.which("jq") and shutil.which("awk") and shutil.which("bash")
        for name, text in expected.items():
            with self.subTest(fixture=name):
                got = self.extracted(name)
                self.assertEqual(got, text)
                self.assertTrue(got.startswith(start), got)
                if name == "two-results.json":
                    self.assertIn("Highest open severity: medium", got)
                    self.assertNotIn("0000000000", got)
                if shell:
                    done = subprocess.run(["bash", "-c", SHELL_EXTRACT, "extract", str(SAMPLES / name)],
                                          capture_output=True, text=True, check=True)
                    self.assertEqual(got, done.stdout, "the command and the step of the workflow differ")
        # No marker, or a file that is no JSON: no report, the cause, exit code 1.
        (self.dir / "not.json").write_text("the agent ended\n")
        for name, path, cause in (("no marker", SAMPLES / "no-marker.json", "holds no marker line"),
                                  ("no JSON", self.dir / "not.json", "no output of the agent")):
            with self.subTest(case=name):
                out = self.dir / "none.md"
                result = review_command("extract", "--result", str(path), "--out", str(out))
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(cause, result.stdout)
                self.assertFalse(out.exists())
                if shell and name == "no marker":
                    done = subprocess.run(["bash", "-c", SHELL_EXTRACT, "extract", str(path)],
                                          capture_output=True, text=True, check=True)
                    self.assertEqual(done.stdout, "")


class SecondCommand:
    """The test of the command `second`; the class `Second` below runs it, next to the test of the program."""

    def test_the_files_that_the_report_did_not_read_go_to_the_second_read(self):
        """work-item-236, check 2."""
        report = self.dir / "report.md"
        report.write_text(self.extracted("not-read.json").replace("lib.py, intents/work.md, gone.py",
                                                                  "lib.py, intents/work.md, gone.py, app.py"))
        changed = self.changed("app.py", "lib.py", "intents/work.md")
        diffs = self.dir / "diff"
        diffs.mkdir()
        (diffs / "index.md").write_text("The diff of each changed file.\n- 001.diff: lib.py (4 lines)\n")
        out = self.dir / "not-read.md"

        def second(*more: str) -> subprocess.CompletedProcess:
            return review_command("second", "--report", str(report), "--changed", str(changed), "--diffs", str(diffs),
                                  "--base", "abc123", "--out", str(out), *more)

        result = second("--as", "/review/diff")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("names 2 changed files as not read: a second read starts", result.stdout)
        self.assertEqual(out.read_text(), "- lib.py: the diff file /review/diff/001.diff\n"
                                          "- app.py: no diff file; read it with git diff abc123...HEAD -- app.py\n")
        result = second()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"- lib.py: the diff file {diffs}/001.diff\n", out.read_text())
        # A path that is no changed file, a path under intents/, `none`, and a report with no line: an empty file.
        for name, text in (("no changed file", "gone.py"), ("intents", "intents/work.md"), ("none", "none"),
                           ("no line", None)):
            with self.subTest(case=name):
                base = self.extracted("not-read.json")
                if text is None:
                    report.write_text(self.extracted("no-unread-line.json"))
                else:
                    report.write_text(base.replace("lib.py, intents/work.md, gone.py", text))
                out.write_text("old\n")
                result = second("--as", "/review/diff")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(out.read_text(), "")
                self.assertIn("no second read", result.stdout)


class Round(Files):
    def test_the_report_of_the_round_is_complete_and_names_the_head_commit(self):
        """work-item-236, check 3."""
        out = self.dir / "round.json"
        missing = self.dir / "missing.json"
        for name, first, second, expected in (
                ("the second read", SAMPLES / "one-report.json", SAMPLES / "not-read.json", "second"),
                ("a second read with no marker", SAMPLES / "one-report.json", SAMPLES / "no-marker.json", "first"),
                ("no second read", SAMPLES / "one-report.json", missing, "first")):
            with self.subTest(case=name):
                result = review_command("round", "--first", str(first), "--second", str(second), "--out", str(out))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(f"the report of the {expected} read", result.stdout)
                self.assertEqual(out.read_text(), (second if expected == "second" else first).read_text())
                out.unlink()
        # A report file of the first read, not the JSON of the agent, counts too.
        first_md = self.dir / "first.md"
        first_md.write_text(self.extracted("one-report.json"))
        result = review_command("round", "--first", str(first_md), "--second", str(missing), "--out", str(out))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(out.read_text(), first_md.read_text())
        out.unlink()
        result = review_command("round", "--first", str(SAMPLES / "no-marker.json"), "--second", str(missing),
                                "--out", str(out))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("no report of the round", result.stdout)
        self.assertFalse(out.exists())
        # `code --commit`: the line Commit: of the head commit, directly under the marker line.
        head = "c" * 40
        report = self.dir / "report.md"
        changed = self.changed("app.py")
        report.write_text(self.extracted("one-report.json").replace(PLACE, head))
        result = review_command("code", "--report", str(report), "--changed", str(changed), "--commit", head)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "Files not read: none\n")
        not_read = self.dir / "not-read.txt"
        for name, text, commit in (("another commit", report.read_text(), "d" * 40),
                                   ("no line Commit:", report.read_text().replace(f"Commit: {head}\n", ""), head),
                                   ("a line Commit: not under the marker",
                                    report.read_text().replace(f"Commit: {head}\n", "\n") + f"Commit: {head}\n", head)):
            with self.subTest(case=name):
                report.write_text(text)
                not_read.write_text("old\n")
                result = review_command("code", "--report", str(report), "--changed", str(changed), "--commit", commit,
                                        "--not-read", str(not_read))
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(f"no line `Commit: {commit}`", result.stdout)
                self.assertIn("the report is not complete", result.stdout)
                self.assertEqual(not_read.read_text(), "")
        # Without --commit, the command does as before this work item: the commit is not read.
        report.write_text(self.extracted("not-read.json"))
        changed = self.changed("lib.py", "intents/work.md")
        result = review_command("code", "--report", str(report), "--changed", str(changed), "--not-read", str(not_read))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, (
            "intents/work.md: a changed file under intents/ or plans/, which this reviewer does not review, so it leaves "
            "the line `Files not read:`\n"
            "gone.py: no changed file of the change request; it stays in the line `Files not read:`, and the review "
            "stays open\n"
            "Files not read: lib.py, gone.py\n"))
        self.assertEqual(not_read.read_text(), "lib.py\n")
        report.write_text(self.extracted("no-unread-line.json"))
        result = review_command("code", "--report", str(report), "--changed", str(changed))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "the report holds no line `Files not read: none` or `Files not read: <path>, "
                                        "<path>` before the severity line\nthe report is not complete; it stays as it is\n")


class Temp(Helpers, unittest.TestCase):
    """A clone with a bare origin, the change request of `run/7` pushed to it, the folder of a person beside it, and
    the fake tools."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()  # the program prints resolved paths; on macOS TMPDIR is a link
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.clone, self.folder, self.home = self.dir / "clone", self.dir / "person", self.dir / "home"
        self.origin, self.fake, self.snapshot = self.dir / "origin.git", self.dir / "fake", self.dir / "snapshot"
        for path in (self.clone, self.home, self.fake, self.snapshot):
            path.mkdir()
        self.gh_log, self.docker_log = self.dir / "gh.log", self.dir / "docker.log"
        (self.clone / "app.py").write_text("print('app')\n")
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
        self.git("commit", "-q", "-m", "A person sees a greeting")
        self.git("push", "-q", "origin", "run/7")
        self.git("checkout", "-q", "main")
        self.head = self.git("rev-parse", "run/7").strip()
        result = subprocess.run([str(BIN / "charter-person"), "--folder", str(self.folder), "--target", str(self.clone),
                                 "--repo", "App", "--person", "bob", "--quality", "python3 -m unittest",
                                 "--isolation", "container"],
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
                "FAKE_PR_HEAD": getattr(self, "head", ""), "FAKE_COMMIT": getattr(self, "head", ""),
                "FAKE_SAMPLES": str(SAMPLES), "FAKE_SNAPSHOT": str(self.snapshot), **extra}

    def review(self, *more: str, env: dict | None = None, **extra: str) -> subprocess.CompletedProcess:
        self.docker_log.unlink(missing_ok=True)
        shutil.rmtree(self.snapshot, ignore_errors=True)
        self.snapshot.mkdir()
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                               "--issue", "7", "--review", *more], capture_output=True, text=True, check=False,
                              stdin=subprocess.DEVNULL, env=env or self.env(**extra))

    def calls(self, log: Path) -> list[list[str]]:
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def docker_calls(self) -> list[list[str]]:
        return self.calls(self.docker_log)

    def reports(self) -> list[Path]:
        folder = self.folder / "reviews"
        return sorted(folder.iterdir()) if folder.is_dir() else []

    def assert_back(self) -> None:
        self.assertEqual(self.git("status", "--porcelain", "--ignored"), "")
        self.assertEqual(self.git("symbolic-ref", "--short", "HEAD").strip(), "main")
        self.assertEqual(self.git("rev-parse", "run/7").strip(), self.head)



class Second(SecondCommand, Temp):
    def test_a_local_review_reads_the_files_that_its_first_report_did_not_read(self):
        """work-item-236, check 7."""
        result = self.review(FAKE_RESULTS=json.dumps(["not-read.json", "one-report.json"]))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("a second read starts", result.stdout)
        calls = self.docker_calls()
        self.assertEqual(len(calls), 2)
        second = self.snapshot / "1"
        self.assertIn("names the files of /review/not-read.md as not read", calls[1][calls[1].index("-p") + 1])
        self.assertEqual((second / "not-read.md").read_text(), "- lib.py: the diff file /review/diff/002.diff\n")
        self.assertIn("Files not read: lib.py, intents/work.md, gone.py", (second / "first-report.md").read_text())
        reports = self.reports()
        self.assertEqual(len(reports), 1)
        self.assertIn("Highest open severity: low", reports[0].read_text())
        self.assertIn("Highest open severity: low", result.stdout)
        self.assert_back()
        # A report with no marker, with no line `Files not read:`, with no severity line, or of another commit: exit 1,
        # no file, the cause.
        shutil.rmtree(self.folder / "reviews")
        for name, extra, cause in (
                ("no marker", {"FAKE_RESULTS": '["no-marker.json"]'}, "holds no marker line"),
                ("no line", {"FAKE_RESULTS": '["no-unread-line.json"]'}, "no line `Files not read: none`"),
                ("no severity", {"FAKE_RESULTS": '["no-severity.json"]'}, "holds no line of the highest open severity"),
                ("other commit", {"FAKE_COMMIT": "b" * 40}, f"no line `Commit: {self.head}`")):
            with self.subTest(case=name):
                result = self.review(**extra)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("review: no report is written", result.stdout)
                self.assertIn(cause, result.stdout)
                self.assertEqual(self.reports(), [])
                self.assert_back()


class Review(Temp):
    def test_the_report_of_a_local_review_is_a_file_in_the_folder_of_the_person(self):
        """work-item-236, check 4."""
        result = self.review()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        reports = self.reports()
        self.assertEqual(len(reports), 1)
        report = reports[0]
        self.assertRegex(report.name, rf"^\d{{8}}T\d+Z-issue-7-{self.head}\.md$")
        text = report.read_text()
        self.assertTrue(text.startswith(f"{MARKER}\nCommit: {self.head}\n"), text)
        self.assertIn(f"review: {report}", result.stdout)
        self.assertIn("Highest open severity: low", result.stdout)
        self.assertIn("no second read", result.stdout)
        gh = self.calls(self.gh_log)
        self.assertEqual(sorted({tuple(args[:2]) for args in gh}), [("api", "user"), ("issue", "view"), ("pr", "view")])
        self.assertFalse([args for args in gh if args[:2] == ["pr", "comment"] or args[:1] == ["api"] and args[1:2] != ["user"]])
        self.assertFalse([args for args in gh if any(flag in args for flag in ("-X", "--method", "-f", "-F", "--input"))])
        self.assertEqual(len(self.docker_calls()), 1)
        self.assert_back()
        self.assertFalse(list(self.clone.rglob("*.md")))

    def test_a_later_review_reads_the_earlier_report_and_the_diff_since_it(self):
        """work-item-236, check 8."""
        result = self.review()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        first = self.reports()[0]
        self.assertFalse((self.snapshot / "0" / "earlier-reports.md").exists())
        self.assertFalse((self.snapshot / "0" / "since.diff").exists())
        earlier, old = self.head, self.head
        self.git("checkout", "-q", "run/7")
        (self.clone / "lib.py").write_text("NAME = 'hello, world'\n")
        self.git("commit", "-q", "-am", "The name")
        self.git("push", "-q", "origin", "run/7")
        self.git("checkout", "-q", "main")
        self.head = self.git("rev-parse", "run/7").strip()
        result = self.review()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        reports = self.reports()
        self.assertEqual(len(reports), 2)
        self.assertIn(f"-issue-7-{self.head}.md", reports[1].name)
        folder = self.snapshot / "0"
        self.assertEqual((folder / "earlier-reports.md").read_text(), first.read_text().rstrip("\n") + "\n\n=====\n\n")
        self.assertIn(f"Commit: {earlier}", (folder / "earlier-reports.md").read_text())
        since = (folder / "since.diff").read_text()
        self.assertEqual(since, self.git("diff", f"{old}..{self.head}"))
        self.assertIn("+NAME = 'hello, world'", since)
        brief = self.docker_calls()[0][self.docker_calls()[0].index("-p") + 1]
        self.assertIn("/review/earlier-reports.md", brief)
        self.assertIn("/review/since.diff", brief)
        self.assert_back()


class Container(Temp):
    def test_the_reviewer_reads_the_clone_and_the_diffs_and_writes_no_file(self):
        """work-item-236, check 5."""
        before = subprocess.run([str(BIN / "charter-container"), "--contract", str(self.contract), "--root",
                                 str(self.clone), "run", "--print", "--", "-p", "hello"], capture_output=True, text=True,
                                check=False, env=self.env()).stdout.splitlines()
        result = self.review()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        args = self.docker_calls()[0]
        self.assertEqual(args[:3], ["run", "--rm", "--interactive"])
        mounts = [args[i + 1] for i, a in enumerate(args) if a == "--mount"]
        self.assertEqual(len(mounts), 2, mounts)
        self.assertEqual(mounts[0], f"type=bind,source={self.clone.resolve()},target=/workspace,readonly")
        self.assertRegex(mounts[1], r"^type=bind,source=[^,]+,target=/review,readonly$")
        review_source = Path(mounts[1].split(",")[1].split("=", 1)[1])
        for folder in (self.clone.resolve(), self.folder.resolve(), self.home.resolve()):
            self.assertFalse(review_source == folder or folder in review_source.parents, review_source)
        self.assertFalse(review_source.exists(), "the review folder stays after the review")
        command = "\n".join(args)
        for name in (str(self.folder.resolve()), str(self.home), ".claude", ".ssh", ".gitconfig", CLAUDE_VALUE):
            self.assertNotIn(name, command)
        envs = [args[i + 1] for i, a in enumerate(args) if a == "--env"]
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", envs)
        self.assertIn("CHARTER_HOSTS=api.anthropic.com", envs)
        tail = args[args.index("charter-run-app") + 1:]
        self.assertEqual(tail[0], "-p")
        self.assertTrue(tail[1].startswith("You are the reviewer of the code"))
        flags = tail[2:]
        self.assertEqual(flags[:3], ["--output-format", "stream-json", "--verbose"])
        self.assertEqual(flags[flags.index("--model") + 1], "claude-sonnet-5-5")
        self.assertEqual(flags[flags.index("--max-turns") + 1], str(rv.turns(["app.py", "lib.py"])))
        self.assertEqual(flags[flags.index("--permission-mode") + 1], "dontAsk")
        allowed = flags[flags.index("--allowedTools") + 1].split(",")
        self.assertEqual(allowed, ["Read(//workspace/**)", "Read(//review/**)", "Glob(//workspace/**)",
                                   "Glob(//review/**)", "Grep(//workspace/**)", "Grep(//review/**)",
                                   "Bash(git diff:*)", "Bash(git log:*)"])
        self.assertFalse([tool for tool in allowed if "gh " in tool or "gh:" in tool])
        # The denied list of the workflow, with the .git folder of the clone at its path in the container.
        self.assertEqual(flags[flags.index("--disallowedTools") + 1].split(","),
                         ["Read(//proc/**)", "Read(//workspace/.git/**)", "Bash(git diff*--ou*)",
                          "Bash(git log*--ou*)", "Bash(git diff*--no-i*)"])
        self.assertNotIn("--dangerously-skip-permissions", args)
        # The review folder, as the fake docker found it.
        folder = self.snapshot / "0"
        self.assertEqual(sorted(p.name for p in (folder / "diff").iterdir()),
                         ["001.diff", "002.diff", "index.md", "test-changes.md"])
        self.assertIn("- 002.diff: lib.py (", (folder / "diff" / "index.md").read_text())
        self.assertIn(ISSUE_BODY, (folder / "issue.md").read_text())
        self.assertIn(f"Issue #7: {TITLE}", (folder / "issue.md").read_text())
        skill = ROOT / "charter-practices" / "skills" / "change-review"
        self.assertEqual((folder / "SKILL.md").read_text(), (skill / "SKILL.md").read_text())
        self.assertEqual((folder / "judgments.md").read_text(), (skill / "judgments.md").read_text())
        # `charter-container run --print` prints the command of before this work item.
        clone = self.clone.resolve()
        self.assertEqual(before[:3], ["docker", "run", "--rm"])
        self.assertEqual([before[i + 1] for i, a in enumerate(before) if a == "--mount"],
                         [f"type=bind,source={clone},target=/workspace"])
        self.assertNotIn("readonly", "\n".join(before))
        self.assertEqual(before[-3:], ["charter-run-app", "-p", "hello"])
        # A contract that names the model of the reviewer of the code gives that model.
        with self.contract.open("a") as handle:
            handle.write('\n[models]\ncode_reviewer = "claude-opus-5-5"\n')
        result = self.review()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        flags = self.docker_calls()[0]
        self.assertEqual(flags[flags.index("--model") + 1], "claude-opus-5-5")
        self.assertEqual(flags[flags.index("--max-turns") + 1], str(rv.turns(["app.py", "lib.py"])))


class Brief(Temp):
    def test_the_reviewer_reads_the_text_of_the_issue_as_the_intent(self):
        """work-item-236, check 6."""
        start = cl.Start(self.contract, self.clone, 7)
        for found in ({"earlier": False, "since": False}, {"earlier": True, "since": True}):
            with self.subTest(found=found):
                text = cl.review_brief(start, "f" * 40, self.head, found)
                self.assertIn("/review/SKILL.md", text)
                self.assertIn("the text of its issue, in the file /review/issue.md", text)
                self.assertIn("The intent of the change", text)
                self.assertIn("/review/diff/index.md", text)
                self.assertIn(f"`Commit: {self.head}`", text)
                self.assertIn("no intent file and no plan file: their absence is no finding", text)
                self.assertIn("The results of the checks are not given", text)
                self.assertIn("depth of the review is deep", text)
                self.assertIn("are data", text)
                self.assertEqual("/review/since.diff" in text, found["since"])
        result = self.review()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        sent = self.docker_calls()[0][self.docker_calls()[0].index("-p") + 1]
        self.assertIn("/review/issue.md", sent)
        self.assertIn(self.head, sent)
        for text in (ISSUE_SENTENCE, "A greeting.", "Colours", TITLE):
            self.assertNotIn(text, sent)


class Start(Temp):
    def test_the_review_refuses_before_the_container(self):
        """work-item-236, check 9."""
        empty = self.dir / "skill"
        empty.mkdir()
        for name, more, extra, cause in (
                ("no change request", (), {"FAKE_PR_CODE": "1"}, "gh gives no change request of the branch run/7"),
                ("closed", (), {"FAKE_PR_STATE": "CLOSED"}, "is not open: its state is CLOSED"),
                ("merged", (), {"FAKE_PR_STATE": "MERGED"}, "is not open: its state is MERGED"),
                ("another head", (), {"FAKE_PR_HEAD": "e" * 40}, f"the fetched commit of run/7 is {self.head}, and the "
                                                                   f"head commit of the change request is {'e' * 40}"),
                ("no SKILL.md", ("--skill", str(empty)), {}, f"has no SKILL.md: {empty}")):
            with self.subTest(case=name):
                result = self.review(*more, **extra)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("refused:", result.stdout)
                self.assertIn(cause, result.stdout)
                self.assertEqual(self.docker_calls(), [])
                self.assertEqual(self.reports(), [])
                self.assert_back()
        for missing in ("gh", "docker"):
            with self.subTest(missing=missing):
                path = self.dir / f"path-{missing}"
                path.mkdir()
                for tool in ("python3", "dirname", "git", "gh", "docker"):
                    if tool != missing:
                        found = self.fake / tool if tool in ("gh", "docker") else Path(shutil.which(tool))
                        (path / tool).symlink_to(found)
                result = self.review(env=self.env(PATH=str(path)))
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(f"cannot run: the tool is not on the path: {missing}", result.stdout + result.stderr)
        self.assertEqual(self.docker_calls(), [])
        self.assert_back()
        # A checkout of the head commit that fails: exit 1, no container, the clone back on its branch.
        real = cl.git

        def failing(root, *args, **kwargs):
            if args[:3] == ("checkout", "--quiet", "--detach"):
                real(root, *args, **kwargs)
                raise cl.Ended(cl.FAILED_STEP, "the checkout fails")
            return real(root, *args, **kwargs)

        with mock.patch.dict(os.environ, self.env(), clear=True), mock.patch.object(cl, "git", failing), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            code = cl.review(self.contract, self.clone, 7, None)
        self.assertEqual(code, 1, out.getvalue())
        self.assertIn("the checkout fails", out.getvalue())
        self.assertEqual(self.docker_calls(), [])
        self.assertEqual(self.reports(), [])
        self.assert_back()


class Texts(unittest.TestCase):
    def test_the_commands_the_version_and_the_documents(self):
        """work-item-236, check 10."""
        usage = rv.__doc__
        for word in ("extract --result FILE --out FILE", "second  --report FILE", "round   --first FILE", "--commit SHA"):
            self.assertIn(word, usage)
        core = json.loads((ROOT / "charter" / ".claude-plugin" / "plugin.json").read_text())["version"]
        practices = json.loads((ROOT / "charter-practices" / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertEqual(core, practices)
        self.assertGreater(tuple(int(part) for part in core.split(".")), (0, 3, 64))
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("The reviewer of the code reviews the change request of a local run in a step of its own", product)
        self.assertIn("its report is a file in the folder of the person", product)
        contract = (ROOT / "docs" / "contract.md").read_text()
        self.assertIn("`--review`", contract)
        self.assertIn("`reviews/`", contract)
        for command in ("`extract`", "`second`", "`round`", "`--commit`"):
            self.assertIn(command, contract)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertRegex(decisions, r"(?m)^\| [A-Z]\d+ \|[^\n]*[Tt]he report of a local review is a file in the folder of "
                                    r"the person, not a comment")


if __name__ == "__main__":
    unittest.main()
