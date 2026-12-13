"""Tests of the workflows that call the last two commands of the work item #240: the last step of `review-code` and of
`review-intents` calls `charter_review.py commit` in place of a `grep`, the step that posts of `review-code` calls
`code` with `--commit`, and the two steps of the check of private material of `run` call `charter_run.py private` with
`--result`, `--issue`, and `--answer` in place of the shell that chose the text. The collector of the facts takes a
comment as a report by the two conditions of the `--jq` filters of the workflows, with `is_report`.
Intent: the-workflows-call-the-last-commands. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test runs an agent: the real step text of both files of each workflow runs with `bash -e`, the scripts of this version,
and stand-ins for `gh` on the path, as in the earlier test files of the work item.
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
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_facts_github as cf  # noqa: E402
import charter_review as rv  # noqa: E402
from test_private_material_before_publish import MAIL, no_value  # noqa: E402
from test_run_checks_private_material import (CORRECTED_STEP, FIELD, NO_COMMAND, PRIVATE_STEP, TITLE,  # noqa: E402
                                              Flow)
from test_run import GATE_STEP  # noqa: E402
from test_workflows import (BEFORE_STEP, CODE_MARKER, EARLIER_STEP, GUARD_STEP, HEAD, MARKER, NO_REPORT, OTHER,  # noqa: E402
                            POST_STEP, TEMPLATES, WORKFLOWS, run_block, run_shell, with_scripts)

REVIEWERS = {"review-code.yml": ("code", CODE_MARKER), "review-intents.yml": ("intent", MARKER)}
SCRIPT = '"$RUNNER_TEMP/charter/charter/scripts/charter_review.py"'
COMMIT_LINE = ("the command commit of Charter gave no answer, its error is above: no check of the line Commit: of the "
               "newest report, so the run fails and is no round")
RESULT_LINE = "the command private of Charter has no option --result, a version before 0.3.78: the run stops"
# A review script of a version before 0.3.78: argparse refuses the command `commit` with the code 2.
OLD_REVIEW = ("import sys\nsys.stderr.write(\"charter_review.py: error: argument command: invalid choice: 'commit'\\n\")\n"
              "sys.exit(2)\n")
# A run script of the version 0.3.77: its command `private` has the options `--request` and `--title` and no
# `--result`. A call of the command after its help writes a file, so a test sees that the step did not call it.
OLD_RUN = ("import sys\nfrom pathlib import Path\n"
           "if sys.argv[1:3] == ['private', '--help']:\n"
           "    print('usage: charter_run private [-h] --contract CONTRACT --root ROOT --base BASE [--request REQUEST] '\n"
           "          '[--title TITLE] [--schema SCHEMA] [--source SOURCE] [--cache-dir CACHE_DIR]')\n"
           "    sys.exit(0)\n"
           "Path(__file__).with_name('called').write_text(' '.join(sys.argv[1:]))\n"
           "sys.exit(3)\n")


def files_of(name: str) -> dict[str, str]:
    return {"this workflow": (WORKFLOWS / name).read_text(), "the template": (TEMPLATES / name).read_text()}


def report(marker: str, commit_line: str) -> str:
    """A report of a reviewer with the line of its commit as given, directly under the marker line."""
    return f"{marker}\n{commit_line}\n\n| item | finding |\n\nFiles not read: none\n\nHighest open severity: low\n"


def command_code(text: str, reviewer: str) -> int:
    """The exit code of the command `commit` itself for the report, the answer that the last step takes."""
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
            mock_stdin(text):
        return rv.main(["commit", "--report", "-", "--commit", HEAD, "--reviewer", reviewer])


@contextlib.contextmanager
def mock_stdin(text: str):
    old = sys.stdin
    sys.stdin = io.StringIO(text)
    try:
        yield
    finally:
        sys.stdin = old


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def guard(self, text: str, before: str, gh_answer: str, runner: Path | None = None) -> tuple[int, str]:
        """Runs the last step of a workflow of a reviewer with a `gh` that answers with the number of the reports and
        the newest report; the folder of the runner holds the scripts of this version, or the one given."""
        folder = self.dir / "guard"
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
        env = {"BEFORE": before, "GH_ANSWER": gh_answer, "PR_NUMBER": "7", "GITHUB_REPOSITORY": "owner/name",
               "HEAD_SHA": HEAD, "EXECUTION_FILE": ""}
        if runner is not None:
            env["RUNNER_TEMP"] = str(runner)
        return run_shell(run_block(text, GUARD_STEP), folder, env)


class Reviewers(Temp):
    def test_the_last_step_calls_the_command_commit(self):
        """the-workflows-call-the-last-commands, check 1: the step text, in both files of both workflows."""
        for name, (reviewer, marker) in REVIEWERS.items():
            files = files_of(name)
            self.assertEqual(run_block(files["this workflow"], GUARD_STEP), run_block(files["the template"], GUARD_STEP))
            for where, text in files.items():
                with self.subTest(file=name, where=where):
                    step = run_block(text, GUARD_STEP)
                    self.assertIn(f"python3 {SCRIPT} commit --help >/dev/null", step)
                    self.assertIn(f'| python3 {SCRIPT} commit --report - --commit "$HEAD_SHA" --reviewer {reviewer}', step)
                    self.assertLess(step.index("commit --help"), step.index("commit --report -"))
                    self.assertNotIn("grep", step)
                    self.assertNotIn("Commit: $HEAD_SHA[", step)
                    self.assertIn(COMMIT_LINE, step)
        # The step that posts of the reviewer of the code passes the head commit to `code`, in both files.
        for where, text in files_of("review-code.yml").items():
            with self.subTest(where=where):
                step = run_block(text, POST_STEP)
                self.assertIn('code --report "$RUNNER_TEMP/review/report.md" --changed "$RUNNER_TEMP/changed" \\\n'
                              '    --commit "$HEAD_SHA"; then', step)
                self.assertIn("          HEAD_SHA: ${{ github.event.pull_request.head.sha }}\n",
                              text.split("      - name: " + POST_STEP + "\n", 1)[1].split("        run: |", 1)[0])

    def test_the_last_step_takes_the_answer_of_the_command(self):
        """the-workflows-call-the-last-commands, check 2: for each report, the last step passes exactly when the
        command `commit` passes on the same report; the cases of a report of another commit and of a malformed line
        fail the run with the line of the step, and a run with no new report fails before the command."""
        for name, (reviewer, marker) in REVIEWERS.items():
            other = REVIEWERS["review-intents.yml" if reviewer == "code" else "review-code.yml"][1]
            cases = {
                "names the head commit": (report(marker, f"Commit: {HEAD}"), True),
                "names another commit": (report(marker, f"Commit: {OTHER}"), False),
                "a short form of the head commit": (report(marker, f"Commit: {HEAD[:12]}"), False),
                # Cases whose result changes: the `grep` took the line anywhere in the report.
                "a blank line under the marker": (report(marker, f"\nCommit: {HEAD}"), False),
                "a line of text under the marker": (report(marker, f"The review.\nCommit: {HEAD}"), False),
                "no space after the colon": (report(marker, f"Commit:{HEAD}"), False),
                "the marker of the other reviewer": (report(other, f"Commit: {HEAD}"), False),
                "no line Commit:": (report(marker, "No commit line."), False),
            }
            for where, text in files_of(name).items():
                for case, (body, passes) in cases.items():
                    with self.subTest(file=name, where=where, case=case):
                        self.assertEqual(command_code(body, reviewer) == 0, passes)
                        code, out = self.guard(text, "1", f"2\n{body}")
                        self.assertEqual(code == 0, passes, out)
                        self.assertNotIn(NO_REPORT, out)
                        if passes:
                            self.assertIn(rv.msg("names_commit", commit=HEAD), out)
                            self.assertIn(f"report 2 names the head commit {HEAD}", out)
                        else:
                            self.assertEqual(code, 1, out)
                            self.assertIn(rv.msg("no_commit", commit=HEAD), out)
                            self.assertIn(f"has no line Commit: {HEAD}, the head commit: the run fails and is no round", out)
                with self.subTest(file=name, where=where, case="no report"):
                    code, out = self.guard(text, "1", "1\n" + cases["names the head commit"][0])
                    self.assertEqual(code, 1, out)
                    self.assertIn(NO_REPORT, out)
                    self.assertNotIn(rv.msg("names_commit", commit=HEAD), out)

    def test_an_older_charter_fails_the_last_step_with_one_line(self):
        """the-workflows-call-the-last-commands, check 3: a fetched Charter with no command `commit`."""
        runner = self.dir / "old"
        scripts = runner / "charter" / "charter" / "scripts"
        scripts.mkdir(parents=True)
        (scripts / "charter_review.py").write_text(OLD_REVIEW)
        for name, (reviewer, marker) in REVIEWERS.items():
            for where, text in files_of(name).items():
                with self.subTest(file=name, where=where):
                    code, out = self.guard(text, "1", f"2\n{report(marker, f'Commit: {HEAD}')}", runner)
                    self.assertEqual(code, 1, out)
                    self.assertIn(COMMIT_LINE, out.splitlines())
                    self.assertIn("invalid choice: 'commit'", out)
                    self.assertNotIn("names the head commit", out)
                    # With the scripts of this version the same report passes, and the line is not printed.
                    code, out = self.guard(text, "1", f"2\n{report(marker, f'Commit: {HEAD}')}")
                    self.assertEqual(code, 0, out)
                    self.assertNotIn(COMMIT_LINE, out)

    def post(self, text: str, body: str, reviewer_close_passes: bool = False) -> tuple[str, str | None]:
        """Runs the step that posts with the record of a first read that holds the report, and the scripts of this
        version; returns the log and the posted report, or None."""
        folder = self.dir / "post"
        shutil.rmtree(folder, ignore_errors=True)
        (folder / "bin").mkdir(parents=True)
        (folder / "bin" / "gh").write_text('#!/bin/sh\ncp "$5" "$POSTED"\n')
        (folder / "bin" / "gh").chmod(0o755)
        runner = with_scripts(folder / "runner", ["app.py"], close_passes=reviewer_close_passes)
        record = folder / "record.json"
        record.write_text(json.dumps([{"type": "result", "result": body}]))
        done = subprocess.run(["bash", "-e", "-c", run_block(text, POST_STEP)], cwd=folder, capture_output=True, text=True,
                              env={**os.environ, "PATH": f"{folder / 'bin'}:{os.environ['PATH']}",
                                   "RUNNER_TEMP": str(runner), "PR_NUMBER": "7", "FIRST_FILE": str(record),
                                   "SECOND_FILE": "", "BASE_REF": "main", "HEAD_SHA": HEAD,
                                   "POSTED": str(folder / "posted.md")})
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        posted = folder / "posted.md"
        return done.stdout + done.stderr, posted.read_text() if posted.exists() else None

    def test_the_step_that_posts_passes_the_head_commit_to_code(self):
        """the-workflows-call-the-last-commands, check 4: the step that posts of `review-code` posts a complete report
        of the head commit, and posts no report of another commit and no report whose line `Commit:` is not directly
        under its marker line; the last step then fails the run with no report. The step that posts of
        `review-intents` keeps its rule: `close` has no option of the commit, so it posts the report of another commit,
        and the last step fails the run."""
        cases = {"the head commit": (f"Commit: {HEAD}", True),
                 "another commit": (f"Commit: {OTHER}", False),
                 "a blank line under the marker": (f"\nCommit: {HEAD}", False)}
        for where, text in files_of("review-code.yml").items():
            for case, (line, posts) in cases.items():
                with self.subTest(where=where, case=case):
                    body = report(CODE_MARKER, line)
                    out, posted = self.post(text, body)
                    self.assertEqual(posted is not None, posts, out)
                    if posts:
                        self.assertEqual(posted.rstrip("\n"), body.rstrip("\n"))
                    else:
                        self.assertIn(rv.msg("no_commit", commit=HEAD), out)
                        self.assertIn("no report to post", out)
                        # Nothing was posted, so the count of the reports did not grow.
                        code, out = self.guard(text, "1", "1\n" + report(CODE_MARKER, f"Commit: {HEAD}"))
                        self.assertEqual(code, 1, out)
                        self.assertIn(NO_REPORT, out)
        for where, text in files_of("review-intents.yml").items():
            with self.subTest(where=where, case="review-intents, another commit"):
                body = report(MARKER, f"Commit: {OTHER}")
                out, posted = self.post(text, body, reviewer_close_passes=True)
                self.assertIsNotNone(posted, out)
                code, out = self.guard(text, "1", f"2\n{posted}")
                self.assertEqual(code, 1, out)
                self.assertIn(rv.msg("no_commit", commit=HEAD), out)


class Reports(unittest.TestCase):
    """The comments that are reports of a reviewer: the same two conditions in the `--jq` filters of the workflows of
    the reviewers and in the function `is_report` of `charter_facts_github.py`."""

    @staticmethod
    def samples(marker: str, other: str) -> list[dict]:
        """Comments of the code host: a real report, the same text of a person, comments of the account of the workflow
        that quote the marker in their text, a report of the other reviewer, and a newer real report."""
        def comment(login: str, body: str) -> dict:
            return {cf.COMMENT_USER: {cf.USER_LOGIN: login}, cf.COMMENT_BODY: body}
        real = f"{marker}\nCommit: {HEAD}\n\n| item | finding |\n\nHighest open severity: medium\n"
        return [comment(cf.RECORD_AUTHOR, real),
                comment("alice", real.replace("medium", "low")),
                comment(cf.RECORD_AUTHOR, f"A note that quotes {marker} in its text.\nCommit: {OTHER}\nHighest open severity: high\n"),
                comment(cf.RECORD_AUTHOR, f"The review.\n{marker}\nCommit: {OTHER}\nHighest open severity: high\n"),
                comment(cf.RECORD_AUTHOR, f" {marker}\nCommit: {OTHER}\nHighest open severity: high\n"),
                comment(cf.RECORD_AUTHOR, f"{other}\nCommit: {OTHER}\nHighest open severity: high\n"),
                comment(cf.RECORD_AUTHOR, real.replace("medium", "low")),
                comment(cf.RECORD_AUTHOR, f"An answer of a run that quotes {marker}.\nCommit: {OTHER}\n")]

    def test_a_comment_that_quotes_a_marker_is_no_report(self):
        """the-workflows-call-the-last-commands, check 10: for both reviewers, a comment of the account of the workflow
        that holds the marker in its text and does not start with it is no report for `review_reports`,
        `report_commit`, and `newest_report`; the real reports count as before."""
        for marker, other in ((MARKER, CODE_MARKER), (CODE_MARKER, MARKER)):
            with self.subTest(marker=marker):
                comments = self.samples(marker, other)
                self.assertEqual(cf.review_reports(comments, cf.RECORD_AUTHOR, marker), ["medium", "low"])
                self.assertEqual(cf.report_commit(comments, cf.RECORD_AUTHOR, marker), HEAD)
                self.assertEqual(cf.newest_report(comments, cf.RECORD_AUTHOR, marker), comments[6][cf.COMMENT_BODY])
                # Each comment that quotes the marker alone, after a real report: the real report stays the newest.
                for quoted in (comments[2], comments[3], comments[4], comments[7]):
                    alone = [comments[0], quoted]
                    self.assertEqual(cf.review_reports(alone, cf.RECORD_AUTHOR, marker), ["medium"])
                    self.assertEqual(cf.report_commit(alone, cf.RECORD_AUTHOR, marker), HEAD)
                    self.assertEqual(cf.newest_report(alone, cf.RECORD_AUTHOR, marker), comments[0][cf.COMMENT_BODY])
                    self.assertEqual(cf.review_reports([quoted], cf.RECORD_AUTHOR, marker), [])
                    self.assertIsNone(cf.report_commit([quoted], cf.RECORD_AUTHOR, marker))
                    self.assertIsNone(cf.newest_report([quoted], cf.RECORD_AUTHOR, marker))
        self.assertEqual(cf.highest_severity(self.samples(MARKER, CODE_MARKER), cf.RECORD_AUTHOR), "low")

    def test_the_filters_and_the_function_choose_the_same_comments(self):
        """the-workflows-call-the-last-commands, check 11: the `--jq` filter of the steps of the earlier reports, of the
        count before the review, and of the last step, in both files of both workflows of the reviewers, selects with
        the account of the workflow and `startswith` of the marker; run with `jq` on the samples, when `jq` is on the
        path, each filter takes the comments that `is_report` takes."""
        steps = (EARLIER_STEP, BEFORE_STEP, GUARD_STEP)
        for name, (reviewer, marker) in REVIEWERS.items():
            other = MARKER if marker == CODE_MARKER else CODE_MARKER
            samples = self.samples(marker, other)
            chosen = [c[cf.COMMENT_BODY] for c in samples if cf.is_report(c, cf.RECORD_AUTHOR, marker)]
            self.assertEqual(len(chosen), 2)
            api = json.dumps([{"user": {"login": c[cf.COMMENT_USER][cf.USER_LOGIN]}, "body": c[cf.COMMENT_BODY]}
                              for c in samples])
            for where, text in files_of(name).items():
                for step in steps:
                    with self.subTest(file=name, where=where, step=step):
                        filters = re.findall(r"--jq '([^']*)'", run_block(text, step))
                        self.assertEqual(len(filters), 1, step)
                        jq_filter = filters[0]
                        self.assertIn(f'select(.user.login == "{cf.RECORD_AUTHOR}") | select(.body | startswith("{marker}"))',
                                      jq_filter)
                        if not shutil.which("jq"):
                            continue
                        out = subprocess.run(["jq", "-r", jq_filter], input=api, capture_output=True, text=True,
                                             check=True).stdout
                        if step == EARLIER_STEP:
                            self.assertEqual(out.splitlines().count("====="), len(chosen))
                            self.assertEqual(out, "".join(f"{body}\n\n=====\n\n" for body in chosen))
                        elif step == BEFORE_STEP:
                            self.assertEqual(out.strip(), str(len(chosen)))
                        else:
                            self.assertEqual(out, f"{len(chosen)}\n{chosen[-1]}\n")


class Run(Flow):
    def title(self, title: str) -> None:
        """The issue that the step "Read the issue and decide whether it is ready" saved, with the title given."""
        issue = json.loads((self.run_dir / "issue.json").read_text())
        (self.run_dir / "issue.json").write_text(json.dumps({**issue, "title": title}))

    def failing_gh(self) -> None:
        (self.bin / "gh").write_text('#!/bin/sh\necho "$*" >> "$SEEN/gh"\necho "gh: the request failed" >&2\nexit 1\n')

    def older_form(self, title: str | None, request: Path | None) -> tuple[int, str]:
        """The command `private` with the options of the version 0.3.77, as the step of that version called it."""
        args = ["private", "--contract", str(self.run_dir / "charter.toml"), "--root", ".", "--base", self.base]
        if title is not None:
            args += ["--title", title]
        if request is not None:
            args += ["--request", str(request)]
        done = subprocess.run([sys.executable, str(SCRIPTS / "charter_run.py"), *args], cwd=self.work, capture_output=True,
                              text=True, env={"PATH": os.environ["PATH"], "HOME": str(self.dir / "home"),
                                              "CHARTER_CACHE_DIR": str(self.cache)})
        return done.returncode, done.stdout

    def test_each_step_calls_the_command_with_the_folder_of_the_result(self):
        """the-workflows-call-the-last-commands, check 5: the step text, in both files."""
        call = ('python3 "$CHARTER_SCRIPTS/charter_run.py" private --contract "$RUN/charter.toml" --root . --base "$BASE" \\\n'
                '  --result "$RUN/out/agent" --issue "$RUN/issue.json" "${ANSWERED[@]}" > "$RUN/{out}" || CODE=$?\n')
        files = files_of("run.yml")
        for step, out in ((PRIVATE_STEP, "private.txt"), (CORRECTED_STEP, "private-after.txt")):
            self.assertEqual(run_block(files["this workflow"], step), run_block(files["the template"], step), step)
            for where, text in files.items():
                with self.subTest(step=step, where=where):
                    block = run_block(text, step)
                    self.assertIn(call.replace("{out}", out), block)
                    self.assertIn('if [ "${ANSWER:-}" = "true" ]; then ANSWERED=(--answer); fi', block)
                    for gone in ("gh issue view", "--title", "--request", "answers.md", "change-request.md", "FILE=",
                                 '[ -f "$FILE" ]', "TITLE"):
                        self.assertNotIn(gone, block)
                    self.assertNotIn("GITHUB_TOKEN", text.split(f"      - name: {step}\n", 1)[1].split("        run: |", 1)[0])
        block = run_block(files["this workflow"], PRIVATE_STEP)
        self.assertIn('if [[ "$HELP" != *"--result"* ]]; then', block)
        self.assertIn(RESULT_LINE, block)
        self.assertLess(block.index("invalid choice: 'private'"), block.index('*"--result"*'))
        self.assertLess(block.index('*"--result"*'), block.index("--result \"$RUN/out/agent\""))

    def test_a_first_run_takes_the_title_from_the_issue_of_the_run(self):
        """the-workflows-call-the-last-commands, check 6: a first run checks the text of the change request and the
        title of the saved issue, with a `gh` that fails on each call: the step calls the code host never, and its
        output and exit code are the ones of the options of the version 0.3.77 for the same text and title."""
        title = f"Add the owner {MAIL}"
        self.start()
        self.first_turn({"src/app.py": "x = 1\n"}, request="The app.\n")
        self.title(title)
        self.failing_gh()
        expected = self.older_form(title, self.run_dir / "out" / "agent" / "change-request.md")
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual((code, outputs), (0, {"again": "true"}), out)
        self.assertEqual(expected[0], 1)
        self.assertIn(expected[1], out)
        self.assertIn(f"hit: the title: matches a pattern of {FIELD}", out)
        self.assertNotIn("the text of the change request", out)
        self.assertFalse((self.seen / "gh").exists(), "the step calls the code host")
        no_value(self, out)
        self.assertFalse(self.clone.exists())
        # The step after the correction reads the same title: the agent cannot change it, so the hit stays, the step
        # passes with its line, and it calls the code host never.
        code, out = self.correction("printf 'x = 2\\n' > src/app.py\n")
        self.assertEqual(code, 0, out)
        self.assertIn(f"hit: the title: matches a pattern of {FIELD}", out)
        self.assertIn("private material stays after the correction", out)
        self.assertFalse((self.seen / "gh").exists(), "the step after the correction calls the code host")
        self.assertFalse(self.clone.exists())

    def test_an_answer_reads_its_answers_and_no_title(self):
        """the-workflows-call-the-last-commands, check 6: an answer checks the file of its answers and no title, also
        when the saved title holds a sample value; the output is the one of the options of the version 0.3.77."""
        self.start(answer=True)
        self.first_turn({}, answers=f"Dropped finding: the owner stays {MAIL}\n")
        self.title(f"Add the owner {MAIL}")
        self.failing_gh()
        expected = self.older_form(None, self.run_dir / "out" / "agent" / "answers.md")
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual((code, outputs), (0, {"again": "true"}), out)
        self.assertEqual(expected[0], 1)
        self.assertIn(expected[1], out)
        self.assertIn(f"hit: the text of the change request: matches a pattern of {FIELD}", out)
        self.assertNotIn("the title", out)
        self.assertFalse((self.seen / "gh").exists())

    def test_a_missing_file_and_a_link_add_no_text(self):
        """the-workflows-call-the-last-commands, check 7: a first run with no file of the text of the change request,
        and one whose file is a link to a file with a sample value, add no text: the step finds no hit, as the
        options of the version 0.3.77 with no file find none."""
        for case in ("a missing file", "a link"):
            with self.subTest(case=case):
                shutil.rmtree(self.dir / "runner", ignore_errors=True)
                shutil.rmtree(self.dir / "work", ignore_errors=True)
                self.start()
                self.first_turn({"src/app.py": "x = 1\n"})
                folder = self.run_dir / "out" / "agent"
                folder.mkdir(parents=True, exist_ok=True)
                (folder / "change-request.md").unlink(missing_ok=True)
                if case == "a link":
                    outside = self.dir / "outside.md"
                    outside.write_text(f"The owner is {MAIL}.\n")
                    (folder / "change-request.md").symlink_to(outside)
                expected = self.older_form(TITLE, None)
                code, out, outputs = self.step(PRIVATE_STEP)
                self.assertEqual((code, outputs), (0, {"again": "false"}), out)
                self.assertEqual(expected[0], 0)
                self.assertIn(expected[1], out)
                self.assertIn("no added text matches a text pattern of the contract", out)
                no_value(self, out)

    def test_an_older_charter_stops_or_publishes_with_one_line(self):
        """the-workflows-call-the-last-commands, check 8: a fetched Charter whose command `private` has no option
        `--result`, the version 0.3.77, stops the run with one line in the file of the reason and calls the command
        no more; one with no command `private` publishes with its line, as before."""
        self.start()
        self.first_turn({"src/app.py": f"owner = '{MAIL}'\n"}, request="The app.\n")
        old = self.dir / "old-0.3.77" / "scripts"
        shutil.copytree(SCRIPTS, old, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SCRIPTS.parent / "schema", old.parent / "schema")
        (old / "charter_run.py").write_text(OLD_RUN)
        self.scripts = old
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual((code, outputs), (2, {}), out)
        self.assertEqual((self.run_dir / "reason").read_text(), RESULT_LINE + "\n")
        self.assertFalse((old / "called").exists(), "the step called the command of the older form")
        self.assertFalse(self.clone.exists())
        self.assertFalse((self.run_dir / "private-brief.md").exists())
        # A Charter with no command `private`: the line of before, and the run publishes.
        self.scripts = self.old_charter()
        code, out, outputs = self.step(GATE_STEP)
        self.assertEqual(code, 0, out)
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual((code, outputs), (0, {"again": "false"}), out)
        self.assertIn(NO_COMMAND, out)
        self.assertNotIn(RESULT_LINE, out)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """the-workflows-call-the-last-commands, check 9."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 79))
        contract = " ".join((ROOT / "docs" / "contract.md").read_text().split())
        for part in ("`charter-review commit --report - --commit <head commit>`", COMMIT_LINE,
                     "`charter-review code --report <file> --changed <file>` with `--commit <head commit>`",
                     "With `--commit` (version 0.3.79)", "`--result out/agent`, `--issue issue.json`, and `--answer`",
                     "that path no longer exists", RESULT_LINE, "That step calls it in place of its `grep` (version 0.3.79)",
                     "with the function `is_report` of `charter_facts_github.py` (version 0.3.79)"):
            with self.subTest(part=part):
                self.assertIn(part, contract)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        rows = decisions[decisions.index("## E. Agent boundary"):decisions.index("## F.")].splitlines()
        row = [r for r in rows if r.startswith("| E40 |")]
        self.assertEqual(len(row), 1)
        self.assertEqual(row[0].count(" | "), 3)
        for part in ("`commit`", "`--commit <head commit>`", "`--result`", "No fallback in shell", "`is_report`",
                     "| 2026-12-13 |"):
            self.assertIn(part, row[0])


if __name__ == "__main__":
    unittest.main()
