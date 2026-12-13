"""Tests of the workflow `review-code` that calls the commands of `charter_review.py` for the report, the second read,
and the report of the round, in place of its own shell.
Intent: review-code-calls-the-script-commands. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test runs the reviewer: the steps of the workflow run with `bash -e`, the scripts of this version, and a stand-in for
`gh` on the path. The outputs of an agent are the fixtures of tests/samples/code-review/.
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

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
SAMPLES = ROOT / "tests" / "samples" / "code-review"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_review as cr  # noqa: E402
from test_workflows import POST_STEP, TEMPLATES, WORKFLOWS, run_block  # noqa: E402

FILES = {"this workflow": (WORKFLOWS / "review-code.yml").read_text(),
         "the template": (TEMPLATES / "review-code.yml").read_text()}
FIRST_STEP = "Read the files that the first report did not read"
CHANGED = ["app.py", "lib.py", "intents/work.md"]
HEAD = "c" * 40
# A review script of a version before the commands: argparse refuses each command with the code 2.
OLD = "import sys\nsys.stderr.write('invalid choice\\n')\nsys.exit(2)\n"
FIRST_LINE = "the command second of Charter gave no answer, its error is above: no first report and no second read"
POST_LINE = "the command round of Charter gave no answer, its error is above: no report to post"


def one_line(text: str) -> str:
    return " ".join(text.split())


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        bin_dir = self.dir / "bin"
        bin_dir.mkdir()
        (bin_dir / "gh").write_text('#!/bin/sh\ncp "$5" "$POSTED"\n')
        (bin_dir / "gh").chmod(0o755)

    def runner(self, review: str | None = None) -> Path:
        """The folder of the runner: the scripts of Charter as the first step leaves them, with a stand-in for the
        review script when one is given, and the changed paths."""
        runner = self.dir / "runner"
        shutil.rmtree(runner, ignore_errors=True)
        scripts = runner / "charter" / "charter" / "scripts"
        shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SCRIPTS.parent / "schema", scripts.parent / "schema")
        if review is not None:
            (scripts / "charter_review.py").write_text(review)
        (runner / "changed").write_bytes("\0".join(CHANGED).encode())
        return runner

    def record(self, name: str) -> Path:
        """A copy of a fixture with the head commit, as the action leaves the record of a run."""
        path = self.dir / f"record-{name}"
        path.write_text((SAMPLES / name).read_text().replace("HEAD_COMMIT", HEAD))
        return path

    def run_step(self, step: str, runner: Path, **env: str) -> tuple[int, str, dict[str, str]]:
        output = self.dir / "output"
        output.write_text("")
        done = subprocess.run(["bash", "-e", "-c", run_block(FILES["this workflow"], step)], cwd=self.dir,
                              capture_output=True, text=True,
                              env={**os.environ, "PATH": f"{self.dir / 'bin'}:{os.environ['PATH']}", "RUNNER_TEMP": str(runner),
                                   "GITHUB_OUTPUT": str(output), "BASE_REF": "main", "PR_NUMBER": "7", "HEAD_SHA": HEAD,
                                   "POSTED": str(self.dir / "posted.md"), **env})
        outputs = dict(line.split("=", 1) for line in output.read_text().splitlines())
        return done.returncode, done.stdout + done.stderr, outputs

    def first(self, runner: Path, record: Path | None) -> tuple[int, str, dict[str, str]]:
        return self.run_step(FIRST_STEP, runner, EXECUTION_FILE=str(record) if record else "")

    def post(self, runner: Path, first: Path | None, second: Path | None = None) -> tuple[str, str | None]:
        (self.dir / "posted.md").unlink(missing_ok=True)
        code, out, _ = self.run_step(POST_STEP, runner, FIRST_FILE=str(first) if first else "",
                                     SECOND_FILE=str(second) if second else "")
        self.assertEqual(code, 0, out)
        posted = self.dir / "posted.md"
        return out, posted.read_text() if posted.exists() else None

    def command(self, *args: str) -> int:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return cr.main(list(args))


class Steps(Temp):
    def test_the_steps_call_the_commands(self):
        """review-code-calls-the-script-commands, check 1."""
        for name, text in FILES.items():
            with self.subTest(file=name):
                first, post = run_block(text, FIRST_STEP), run_block(text, POST_STEP)
                self.assertIn('python3 "$RUNNER_TEMP/charter/charter/scripts/charter_review.py" extract --result "$EXECUTION_FILE"', first)
                self.assertIn('python3 "$RUNNER_TEMP/charter/charter/scripts/charter_review.py" second --report "$RUNNER_TEMP/review/first-report.md"', first)
                self.assertIn('python3 "$RUNNER_TEMP/charter/charter/scripts/charter_review.py" extract --result "$SECOND_FILE"', post)
                self.assertIn('python3 "$RUNNER_TEMP/charter/charter/scripts/charter_review.py" extract --result "$FIRST_FILE"', post)
                self.assertIn('python3 "$RUNNER_TEMP/charter/charter/scripts/charter_review.py" round --first "$RUNNER_TEMP/review/first-report.md"', post)
                self.assertIn('python3 "$RUNNER_TEMP/charter/charter/scripts/charter_review.py" code --report "$RUNNER_TEMP/review/report.md"', post)
                for step in (first, post):
                    self.assertNotIn("awk", step)
                    self.assertNotIn('map(select(.type? == "result")) | last', step)
                self.assertNotIn("awk", text)
                self.assertNotIn("--not-read", text)
        for step in (FIRST_STEP, POST_STEP):
            self.assertEqual(run_block(FILES["this workflow"], step), run_block(FILES["the template"], step), step)

    def test_the_report_is_the_one_of_extract(self):
        """review-code-calls-the-script-commands, check 2."""
        changed = self.dir / "changed"
        changed.write_bytes("\0".join(CHANGED).encode())
        for path in sorted(SAMPLES.glob("*.json")):
            with self.subTest(fixture=path.name):
                expected = self.dir / "expected.md"
                expected.unlink(missing_ok=True)
                extracted = self.command("extract", "--result", str(self.record(path.name)), "--out", str(expected)) == 0
                saved = expected.read_text() if extracted else ""
                complete = extracted and self.command("code", "--report", str(expected), "--changed", str(changed)) == 0
                posted = expected.read_text() if complete else None
                # The step after the first read saves the report of `extract`.
                runner = self.runner()
                record = self.record(path.name)
                code, out, outputs = self.first(runner, record)
                self.assertEqual(code, 0, out)
                self.assertEqual((runner / "review" / "first-report.md").read_text(), saved, out)
                # The step that posts, after that step and with no second read, posts the report of `extract` and `code`.
                first = runner / "review" / "first-record.json" if outputs["second"] == "true" else record
                out, got = self.post(runner, first)
                self.assertEqual(got, posted, out)
                # The step that posts alone, with the record of the first read and no saved report, posts the same.
                out, got = self.post(self.runner(), self.record(path.name))
                self.assertEqual(got, posted, out)
                # The record of a second read with the marker gives the report of the round.
                if posted is not None:
                    out, got = self.post(runner, first, self.record("one-report.json"))
                    self.assertIn("the report of the round is the report of the second read", out)
                    self.assertIn("Files not read: none", got)

    def test_the_list_of_the_second_read_is_the_one_of_second(self):
        """review-code-calls-the-script-commands, check 3."""
        runner = self.runner()
        diffs = runner / "review" / "diff"
        diffs.mkdir(parents=True)
        (diffs / "index.md").write_text("The diff of each changed file.\n- 001.diff: app.py (4 lines)\n")
        record = self.record("not-read.json")
        text = record.read_text().replace("lib.py, intents/work.md, gone.py", "lib.py, intents/work.md, gone.py, app.py")
        record.write_text(text)
        report, expected = self.dir / "report.md", self.dir / "expected.md"
        self.assertEqual(self.command("extract", "--result", str(record), "--out", str(report)), 0)
        self.assertEqual(self.command("second", "--report", str(report), "--changed", str(runner / "changed"),
                                      "--diffs", str(diffs), "--base", "origin/main", "--out", str(expected)), 0)
        code, out, outputs = self.first(runner, record)
        self.assertEqual(code, 0, out)
        self.assertEqual(outputs, {"second": "true"}, out)
        self.assertIn("names 2 changed files as not read: a second read starts", out)
        listed = (runner / "review" / "not-read.md").read_text()
        self.assertEqual(listed, expected.read_text())
        self.assertEqual(listed, f"- lib.py: no diff file; read it with git diff origin/main...HEAD -- lib.py\n"
                                 f"- app.py: the diff file {diffs}/001.diff\n")
        self.assertFalse(record.exists())
        self.assertTrue((runner / "review" / "first-record.json").is_file())
        # `none`, a report with no line, and no report: no second read and no list.
        for name in ("one-report.json", "no-unread-line.json", "no-marker.json", None):
            with self.subTest(fixture=name):
                runner = self.runner()
                code, out, outputs = self.first(runner, self.record(name) if name else None)
                self.assertEqual(code, 0, out)
                self.assertEqual(outputs, {"second": "false"}, out)
                self.assertIn("no second read", out)
                self.assertFalse((runner / "review" / "not-read.md").exists(), out)

    def test_a_charter_without_the_commands_posts_nothing(self):
        """review-code-calls-the-script-commands, check 4."""
        runner = self.runner(OLD)
        record = self.record("one-report.json")
        code, out, outputs = self.first(runner, record)
        self.assertEqual(code, 0, out)
        self.assertEqual(outputs, {"second": "false"}, out)
        self.assertIn(FIRST_LINE, out.splitlines())
        self.assertIn("invalid choice", out)
        self.assertEqual((runner / "review" / "first-report.md").read_text(), "")
        out, got = self.post(runner, record)
        self.assertIsNone(got, out)
        self.assertIn(POST_LINE, out.splitlines())
        self.assertIn("no report to post", out)
        # With the scripts of this version neither line is printed.
        runner = self.runner()
        code, out, _ = self.first(runner, record)
        self.assertNotIn(FIRST_LINE, out)
        out, got = self.post(runner, record)
        self.assertNotIn(POST_LINE, out)
        self.assertIsNotNone(got)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """review-code-calls-the-script-commands, check 5."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreater(tuple(int(part) for part in versions[0].split(".")), (0, 3, 69))
        contract = (ROOT / "docs" / "contract.md").read_text()
        section = one_line(contract[contract.index("## The reviewer of the code\n"):contract.index("## The merge by the verdict\n")])
        for part in ("The workflow calls these commands", "`extract --result <file> --out <file>`",
                     "`second --report <file>", "`round --first <file> --second <file> --out <file>`",
                     "A fetched Charter without them, a version before 0.3.65, posts no report"):
            with self.subTest(part=part):
                self.assertIn(part, section)
        self.assertNotIn("the workflow does not call them yet", section)
        local = one_line(contract[contract.index("### The review of a local run\n"):contract.index("### The answers of a local run\n")])
        self.assertNotIn("does not call the new commands yet", local)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        rows = decisions[decisions.index("## E. Agent boundary"):decisions.index("## F.")].splitlines()
        row = [r for r in rows if r.startswith("| E34 |")]
        self.assertEqual(len(row), 1)
        for part in ("`extract`", "`second`", "`round`", "0.3.65", "| 2026-12-10 |"):
            self.assertIn(part, row[0])


if __name__ == "__main__":
    unittest.main()
