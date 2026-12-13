"""Tests of the workflow `review-intents` that calls the commands `extract` and `round` of `charter_review.py` for the
report and the report of the round, in place of its own shell.
Intent: review-intents-calls-the-script-commands. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test runs the reviewer: the steps of the workflow run with `bash -e`, the scripts of this version, and a stand-in for
`gh` on the path, in a repo with one changed intent.
"""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_review as cr  # noqa: E402
from test_review import INTENT, INTENT_TEXT, MARKER, Repo, answers, report  # noqa: E402
from test_workflows import CODE_MARKER, POST_STEP, TEMPLATES, WORKFLOWS, run_block, with_scripts  # noqa: E402

FILES = {"this workflow": (WORKFLOWS / "review-intents.yml").read_text(),
         "the template": (TEMPLATES / "review-intents.yml").read_text()}
FIRST_STEP = "Check the report of the first try"
# A review script of a version before the option: the help of each command holds no `--reviewer`, and each command
# that runs ends with the code 2, as argparse does for an option that it does not know.
OLD = ("import sys\nif '--help' in sys.argv:\n    print('usage: charter_review.py extract --result RESULT --out OUT')\n"
       "    sys.exit(0)\nsys.stderr.write('unrecognized arguments: --reviewer intent\\n')\nsys.exit(2)\n")
FIRST_LINE = "the command extract of Charter gave no answer, or it has no option --reviewer: no first report and no second try"
POST_LINE = "the command round of Charter gave no answer, or it has no option --reviewer: no report to post"


def one_line(text: str) -> str:
    return " ".join(text.split())


def record_of(result: str) -> str:
    return json.dumps([{"type": "system"}, {"type": "result", "result": result}])


# The final answers of the reviewer: each rule of the marker, and the answers with no report.
COMPLETE = report(answers())
OPEN = report(answers({2: '"a sentence": no check names it'}))
WORDLESS = report(answers().replace("- Q3: holds\n", "- Q3: the named tests exist and each one can fail\n"))
RECORDS = {
    "a sentence before the marker line": record_of("Here it is.\n" + COMPLETE),
    "a sentence before the marker on its line": record_of("I read the files; next I write the report." + COMPLETE),
    "two markers": record_of(f"{MARKER}\nI write the report now, and it starts at {MARKER} below.\n{OPEN}"),
    "one object": json.dumps({"type": "result", "result": COMPLETE}),
    "two results, the last one counts": json.dumps([{"type": "result", "result": "I found nothing."},
                                                    {"type": "result", "result": COMPLETE}]),
    "a report that is not complete": record_of(WORDLESS),
    "no marker": record_of("I found nothing to report."),
    "the marker of the reviewer of the code": record_of(COMPLETE.replace(MARKER, CODE_MARKER)),
    "no result": json.dumps([{"type": "system"}]),
    "no JSON": "the run stopped\n",
}


class Steps(Repo):
    def setUp(self):
        super().setUp()
        self.write(INTENT, INTENT_TEXT)
        self.commit("the change")
        self.host = self.root.parent / "host"
        (self.host / "bin").mkdir(parents=True)
        gh = self.host / "bin" / "gh"
        gh.write_text('#!/bin/sh\ncp "$5" "$POSTED"\n')
        gh.chmod(0o755)
        self.execution = self.host / "execution.json"

    def runner(self, review: str | None = None) -> Path:
        """The folder of the runner: the scripts of Charter as the first step leaves them, with a stand-in for the
        review script when one is given."""
        runner = self.root.parent / "runner"
        shutil.rmtree(runner, ignore_errors=True)
        with_scripts(runner)
        if review is not None:
            (runner / "charter" / "charter" / "scripts" / "charter_review.py").write_text(review)
        return runner

    def run_step(self, step: str, runner: Path, **env: str) -> tuple[int, str, dict[str, str]]:
        output = self.host / "output"
        output.write_text("")
        done = subprocess.run(["bash", "-e", "-c", run_block(FILES["this workflow"], step)], cwd=self.root,
                              capture_output=True, text=True,
                              env={**os.environ, "PATH": f"{self.host / 'bin'}:{os.environ['PATH']}", "RUNNER_TEMP": str(runner),
                                   "GITHUB_OUTPUT": str(output), "BASE_REF": "main", "PR_NUMBER": "7",
                                   "POSTED": str(self.host / "posted.md"), **env})
        outputs = dict(line.split("=", 1) for line in output.read_text().splitlines())
        return done.returncode, done.stdout + done.stderr, outputs

    def first(self, runner: Path, record: str | None) -> tuple[int, str, dict[str, str]]:
        self.execution.unlink(missing_ok=True)
        if record is not None:
            self.execution.write_text(record)
        return self.run_step(FIRST_STEP, runner, EXECUTION_FILE=str(self.execution) if record is not None else "")

    def post(self, runner: Path, second: str | None = None) -> tuple[str, str | None]:
        """Runs the step that posts. The record of the first try is at the place of the records unless the step
        before moved it; with `second`, the record at that place is the one of the second try."""
        (self.host / "posted.md").unlink(missing_ok=True)
        if second is not None:
            self.execution.write_text(second)
        code, out, _ = self.run_step(POST_STEP, runner, FIRST_FILE=str(self.execution),
                                     SECOND_FILE=str(self.execution) if second is not None else "")
        self.assertEqual(code, 0, out)
        posted = self.host / "posted.md"
        return out, posted.read_text() if posted.exists() else None

    def command(self, *args: str) -> int:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return cr.main([*args, "--root", str(self.root)])

    def expected(self, record: str) -> tuple[str, str | None]:
        """The first report of the command `extract --reviewer intent`, empty for none, and the report that the
        command `close` passes, or None."""
        path, report_path = self.host / "record.json", self.host / "expected.md"
        path.write_text(record)
        report_path.unlink(missing_ok=True)
        if self.command("extract", "--reviewer", "intent", "--result", str(path), "--out", str(report_path)) != 0:
            return "", None
        saved = report_path.read_text()
        closed = self.command("close", "--report", str(report_path), "--base", "origin/main") == 0
        return saved, report_path.read_text() if closed else None

    def test_the_steps_call_the_commands(self):
        """review-intents-calls-the-script-commands, check 1."""
        script = 'python3 "$SCRIPT" '
        for name, text in FILES.items():
            with self.subTest(file=name):
                first, post = run_block(text, FIRST_STEP), run_block(text, POST_STEP)
                self.assertIn('SCRIPT="$RUNNER_TEMP/charter/charter/scripts/charter_review.py"', first)
                self.assertIn('SCRIPT="$RUNNER_TEMP/charter/charter/scripts/charter_review.py"', post)
                self.assertIn(script + 'extract --help | grep -- "--reviewer" >/dev/null', first)
                self.assertIn(script + 'extract --reviewer intent --result "$EXECUTION_FILE" --out "$RUNNER_TEMP/review/first-report.md"', first)
                self.assertIn(script + 'round --help | grep -- "--reviewer" >/dev/null', post)
                self.assertIn(script + 'extract --reviewer intent --result "$SECOND_FILE" --out "$RUNNER_TEMP/review/second-report.md"', post)
                self.assertIn(script + 'extract --reviewer intent --result "$FIRST_FILE" --out "$RUNNER_TEMP/review/first-report.md"', post)
                self.assertIn(script + 'round --reviewer intent --first "$RUNNER_TEMP/review/first-report.md" '
                              '--second "$RUNNER_TEMP/review/second-report.md"', post)
                self.assertIn(script + 'close --report "$RUNNER_TEMP/review/report.md"', post)
                for step in (first, post):
                    self.assertNotIn("awk", step)
                    self.assertNotIn('map(select(.type? == "result")) | last', step)
                    self.assertNotIn("<!-- charter-intent-review -->", step)
                self.assertNotIn("awk", text)
        for step in (FIRST_STEP, POST_STEP):
            self.assertEqual(run_block(FILES["this workflow"], step), run_block(FILES["the template"], step), step)

    def test_the_report_is_the_one_of_extract(self):
        """review-intents-calls-the-script-commands, check 2."""
        for case, record in RECORDS.items():
            with self.subTest(case=case):
                saved, posted = self.expected(record)
                # The step of the first try saves the report of `extract`; a second try starts when `close` does not pass.
                runner = self.runner()
                code, out, outputs = self.first(runner, record)
                self.assertEqual(code, 0, out)
                self.assertEqual((runner / "review" / "first-report.md").read_text(), saved, out)
                self.assertEqual(outputs, {"second": "false" if posted is not None else "true"}, out)
                # The step that posts, after that step and with no second try, posts the report that `close` passed.
                # After a second try that left no record it posts nothing.
                out, got = self.post(runner)
                self.assertEqual(got, posted, out)
                if posted is None:
                    self.assertIn("no report to post", out)
                # The step that posts alone, with the record of the first try and no saved report, posts the same.
                self.execution.write_text(record)
                out, got = self.post(self.runner())
                self.assertEqual(got, posted, out)
        # With the marker of the other reviewer, the command takes no report.
        self.assertEqual(self.expected(RECORDS["the marker of the reviewer of the code"]), ("", None))
        self.assertEqual(self.expected(RECORDS["a sentence before the marker line"])[0].rstrip("\n"), COMPLETE.rstrip("\n"))

    def test_the_report_of_the_round_is_the_one_of_round(self):
        """review-intents-calls-the-script-commands, check 3."""
        cases = {"a complete second report": (record_of("Done.\n" + OPEN), "second", OPEN),
                 "a second report that is not complete": (record_of(WORDLESS), "second", None),
                 "a second final answer with no marker": (record_of("I wrote it above."), "first", None)}
        for case, (second, chosen, posted) in cases.items():
            with self.subTest(case=case):
                runner = self.runner()
                self.assertEqual(self.first(runner, record_of(WORDLESS))[2], {"second": "true"})
                out, got = self.post(runner, second)
                self.assertIn(f"the report of the round is the report of the {chosen} try", out.splitlines())
                if posted is None:
                    self.assertIsNone(got, out)
                else:
                    self.assertTrue(got.startswith(MARKER) and got.endswith("\nHighest open severity: medium\n"), got)
                    self.assertIn('- Q2: does not hold: "a sentence": no check names it', got)
                # The command alone, on the same two reports, gives the same choice.
                review = runner / "review"
                self.assertEqual(self.command("round", "--reviewer", "intent", "--first", str(review / "first-report.md"),
                                              "--second", str(review / "second-report.md"), "--out", str(self.host / "round.md")), 0)
                self.assertEqual((self.host / "round.md").read_text(),
                                 (review / ("second-report.md" if chosen == "second" else "first-report.md")).read_text())
        # A first final answer with no marker and a second one with no marker: no report of the round, nothing posted.
        runner = self.runner()
        self.assertEqual(self.first(runner, RECORDS["no marker"])[2], {"second": "true"})
        out, got = self.post(runner, record_of("I wrote it above."))
        self.assertIsNone(got, out)
        self.assertNotIn("the report of the round", out)
        self.assertIn("no report to post", out)
        # No second try started, and no record: the line of the run with no record.
        runner = self.runner()
        self.assertEqual(self.first(runner, None)[2], {"second": "false"})
        out, got = self.post(runner)
        self.assertIsNone(got, out)
        self.assertIn("the run of the reviewer left no record: no report to post", out.splitlines())

    def test_a_charter_without_the_option_posts_nothing(self):
        """review-intents-calls-the-script-commands, check 4."""
        for case, review in {"a version without the option": OLD, "no review script": None}.items():
            with self.subTest(case=case):
                runner = self.runner(review)
                if review is None:
                    (runner / "charter" / "charter" / "scripts" / "charter_review.py").unlink()
                code, out, outputs = self.first(runner, record_of(COMPLETE))
                self.assertEqual(code, 0, out)
                self.assertEqual(outputs, {"second": "false"}, out)
                self.assertIn(FIRST_LINE, out.splitlines())
                self.assertEqual((runner / "review" / "first-report.md").read_text(), "")
                self.assertTrue(self.execution.is_file())
                out, got = self.post(runner)
                self.assertIsNone(got, out)
                self.assertIn(POST_LINE, out.splitlines())
                self.assertIn("no report to post", out)
        # With the scripts of this version neither line is printed.
        runner = self.runner()
        code, out, _ = self.first(runner, record_of(COMPLETE))
        self.assertNotIn(FIRST_LINE, out)
        out, got = self.post(runner)
        self.assertNotIn(POST_LINE, out)
        self.assertIsNotNone(got)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """review-intents-calls-the-script-commands, check 5."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreater(tuple(int(part) for part in versions[0].split(".")), (0, 3, 71))
        contract = (ROOT / "docs" / "contract.md").read_text()
        intents = one_line(contract[contract.index("## The intent reviewer\n"):contract.index("### The review loop\n")])
        for part in ("`charter-review extract --reviewer intent`", "`charter-review round --reviewer intent`",
                     FIRST_LINE, POST_LINE, "(version 0.3.72)", "a version before 0.3.71, posts no report"):
            with self.subTest(part=part):
                self.assertIn(part, intents)
        code = one_line(contract[contract.index("## The reviewer of the code\n"):contract.index("## The merge by the verdict\n")])
        self.assertIn("`--reviewer intent` (version 0.3.71)", code)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        rows = decisions[decisions.index("## E. Agent boundary"):decisions.index("## F.")].splitlines()
        row = [r for r in rows if r.startswith("| E35 |")]
        self.assertEqual(len(row), 1)
        for part in ("`review-intents`", "`extract`", "`round`", "`--reviewer intent`", "0.3.71"):
            self.assertIn(part, row[0])


if __name__ == "__main__":
    unittest.main()
