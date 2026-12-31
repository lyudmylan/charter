"""Tests of the rules that the local run and a run on the code host both use: each one has one function in the scripts
of Charter, and both sides give the same result on the same input. Each case that changes with this work item is a
case of its own, with the side that it changes.
Intent: one-function-for-each-shared-rule. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test runs an agent: the local run runs with the fake `gh` and the fake `docker` of `tests/test_local_run.py`, and the
step of `review-code` that posts runs with `bash -e` and a stand-in for `gh`.
"""

import ast
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_container as ccont  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_local as cl  # noqa: E402
import charter_review as rv  # noqa: E402
import charter_run as cr  # noqa: E402
import test_local_run as lr  # noqa: E402
import test_review_code_calls_the_commands as rc  # noqa: E402

HEAD = "0123456789abcdef0123456789abcdef01234567"
START = types.SimpleNamespace(number=7, branch="run/7")


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Rule 1: a failed result of an agent
# ---------------------------------------------------------------------------

# Each result, the text that the agent prints, and whether it is a failure on both sides. The local run took the
# two results marked "before: taken" until this work item; the code host blocked them already.
RESULTS = {
    "no result": ("", True),
    "an error": (json.dumps({"type": "result", "subtype": "error_during_execution", "is_error": True}), True),
    "the limit of turns, is_error false (before: taken by the local run)":
        (json.dumps({"type": "result", "subtype": "error_max_turns", "is_error": False}), True),
    "a subtype of null (before: taken by the local run)":
        (json.dumps({"type": "result", "subtype": None, "is_error": False}), True),
    "no subtype": (json.dumps({"type": "result", "is_error": False}), False),
    "success": (json.dumps({"type": "result", "subtype": "success", "is_error": False}), False),
}


class FailedResult(lr.Temp):
    def local_failure(self, printed: str) -> str | None:
        """The failure that the function `agent` of the local run gives for a container that prints this text."""
        script = self.dir / "agent.py"
        script.write_text(f"import sys\nsys.stdout.write({printed!r})\n")
        start = types.SimpleNamespace(tokens=[])

        @contextlib.contextmanager
        def isolated(*args, **options):
            yield ccont.Launch([sys.executable, str(script)])

        with mock.patch.object(cl, "isolated", isolated):
            _, failure = cl.agent(start, "the brief", self.dir / "out.json")
        return failure

    def host_blocks(self, printed: str) -> bool:
        path = self.dir / "agent.json"
        path.write_text(printed)
        try:
            cr.check_agent(path)
        except cr.Blocked:
            return True
        return False

    def test_both_sides_refuse_the_same_results(self):
        """one-function-for-each-shared-rule, check 1."""
        for case, (printed, failed) in RESULTS.items():
            with self.subTest(case=case):
                self.assertEqual(self.host_blocks(printed), failed)
                failure = self.local_failure(printed)
                self.assertEqual(failure is not None, failed, failure)
                self.assertEqual(cr.agent_failed(json.loads(printed) if printed else None), failed)
        # The local run names the subtype in its own message, as before.
        self.assertEqual(self.local_failure(RESULTS["the limit of turns, is_error false (before: taken by the local run)"][0]),
                         cl.msg("agent_error", detail="error_max_turns"))

    def test_a_local_run_with_a_failed_subtype_publishes_nothing(self):
        """one-function-for-each-shared-rule, check 2: the case that changes, a whole local run whose agent ends with
        the subtype `error_max_turns`, `is_error` false, and the exit code 0."""
        subtype = "error_max_turns"
        old = '"subtype": "success", "is_error": False,'
        self.assertIn(old, lr.FAKE_DOCKER)
        (self.fake / "docker").write_text(lr.FAKE_DOCKER.replace(old, '"subtype": os.environ["FAKE_SUBTYPE"], "is_error": False,'))
        result = self.local(FAKE_SUBTYPE=subtype)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("outcome: failed agent", result.stdout)
        self.assertIn(cl.msg("agent_error", detail=subtype), result.stdout)
        self.assertEqual(self.pr_calls(), [])
        self.assertEqual(self.pushed(), "")
        failed = [record for record in self.records() if record["outcome"] == "failed agent"]
        self.assertEqual(len(failed), 1)
        self.assert_back()


# ---------------------------------------------------------------------------
# Rule 2: a line that names a tool as the author
# ---------------------------------------------------------------------------

TOOL = "Generated with [Claude Code](https://claude.com/claude-code)"
# The cases of the test of the code host, `Publish.test_the_text_holds_no_line_that_names_a_tool_as_the_author` of
# `tests/test_run.py`, apart from the closing line, which each side removes for a reason of its own.
TOOL_CASES = (
    f"The change.\n\n\U0001F916 {TOOL}\n",
    f"The change.\n\n{TOOL}\n",
    "The change.\ngenerated with Claude Code\n",
    f"The change.\n- *{TOOL}*\n",
    "The change.\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n",
    f"\U0001F916 {TOOL}\n",
    "The step installs Claude Code.\nThe file was generated with a script.\n",
    "The change.\nCo-Authored-By: Claude Opus 5 <noreply@anthropic.com>\n",
    "The change.\nCo-authored-by: Claude\n",
    "Co-Authored-By: A Person <person@example.com>\n",
    "Co-Authored-By: Claude Monet <monet@example.com>\n",
    "Generated with Claude Code, the fix is in the parser.\n",
)


class ToolAsAuthor(Folder):
    def test_both_sides_keep_the_same_lines(self):
        """one-function-for-each-shared-rule, check 3."""
        request = self.dir / "change-request.md"
        for written in TOOL_CASES:
            with self.subTest(text=written):
                request.write_text(written)
                host = cr.text(7, request).split("\n\n", 1)[1].strip()
                host = "" if host == cr.msg("no_text") else host
                local = cl.summary_of({"result": written})
                local = "" if local == cl.NO_SUMMARY else local
                self.assertEqual(host, local)
                kept = [line for line in written.splitlines() if not cr.names_a_tool(line)]
                self.assertEqual(local, "\n".join(kept).strip())


# ---------------------------------------------------------------------------
# Rule 3: the line `Commit:` of a report
# ---------------------------------------------------------------------------

CODE = cf.CODE_REVIEW_MARKER
INTENTS = cf.REVIEW_MARKER
REST = "\n\n| # | finding |\n\nFiles not read: none\n\nHighest open severity: low\n"
# Each report, the commit that each reader gives now, and the side that it changes. "host" is the fact of the code
# host, "local" the fact of the local run, and "has" the answer of `has_commit` for the head commit.
REPORTS = {
    "a real report of the reviewer of the code": (f"{CODE}\nCommit: {HEAD}{REST}", HEAD, "no change"),
    "text before the marker": (f"The report.\n{CODE}\nCommit: {HEAD}{REST}", HEAD, "no change"),
    "spaces after the commit": (f"{CODE}\nCommit: {HEAD}  \t{REST}", HEAD, "no change"),
    "capital letters": (f"{CODE}\nCommit: {HEAD.upper()}{REST}", HEAD, "no change"),
    "a blank line under the marker (before: taken by the code host and the local run)":
        (f"{CODE}\n\nCommit: {HEAD}{REST}", None, "host and local"),
    "a line of text under the marker (before: taken by the code host and the local run)":
        (f"{CODE}\nThe review of the change.\nCommit: {HEAD}{REST}", None, "host and local"),
    "the commit on the next line (before: taken by the code host)": (f"{CODE}\nCommit:\n{HEAD}{REST}", None, "host"),
    "no space (before: taken by the code host and the local run)":
        (f"{CODE}\nCommit:{HEAD}{REST}", None, "host and local"),
    "two spaces (before: taken by the code host and the local run)":
        (f"{CODE}\nCommit:  {HEAD}{REST}", None, "host and local"),
    "a tab (before: taken by the code host and the local run)": (f"{CODE}\nCommit:\t{HEAD}{REST}", None, "host and local"),
    "a commit of 6 characters (before: taken by the code host)": (f"{CODE}\nCommit: abcdef{REST}", None, "host"),
    "a commit of 65 characters (before: taken by the code host)": (f"{CODE}\nCommit: {'a' * 65}{REST}", None, "host"),
    "no line Commit:": (f"{CODE}\n{REST}", None, "no change"),
}


class CommitLine(Folder):
    def host(self, report: str, marker: str = CODE) -> str | None:
        comment = {cf.COMMENT_USER: {cf.USER_LOGIN: cf.RECORD_AUTHOR}, cf.COMMENT_BODY: report}
        return cf.report_commit([comment], cf.RECORD_AUTHOR, marker)

    def local(self, report: str) -> str | None:
        path = self.dir / "20261213T000000Z-issue-7-report.md"
        path.write_text(report)
        with mock.patch.object(cl, "earlier_reports", return_value=[path]), \
                mock.patch.object(cl, "records_of", return_value=[]):
            facts = cl.local_facts(START, {"number": 12}, {"state": "OPEN"}, ["app.py"], HEAD)
        return facts[cg.FACT_CODE_REVIEW_COMMIT]

    def test_the_three_readers_give_the_same_commit(self):
        """one-function-for-each-shared-rule, check 4."""
        for case, (report, commit, _) in REPORTS.items():
            with self.subTest(case=case):
                # the-workflows-call-the-last-commands: on the code host a comment is a report only when its body
                # starts with the marker (`is_report`), so a comment with text before the marker gives no commit. The
                # report itself names its commit, as `commit_of_report` reads it; a posted report and a report file
                # of the local run start with the marker.
                self.assertEqual(self.host(report), commit if report.startswith(CODE) else None)
                self.assertEqual(self.host(report[report.index(CODE):]), commit)
                self.assertEqual(self.local(report), commit)
                written = cf.commit_of_report(report)
                self.assertEqual(rv.has_commit(report, written or HEAD), commit is not None)
        # A real report of the intent reviewer gives its commit to the fact of the code host.
        self.assertEqual(self.host(f"{INTENTS}\nCommit: {HEAD}{REST}", INTENTS), HEAD)
        self.assertIsNone(self.host(f"{INTENTS}\n\nCommit: {HEAD}{REST}", INTENTS))
        # `has_commit` compares the commit as written, as before; a value that is no commit is never one.
        self.assertFalse(rv.has_commit(REPORTS["capital letters"][0], HEAD))
        self.assertTrue(rv.has_commit(REPORTS["capital letters"][0], HEAD.upper()))
        self.assertFalse(rv.has_commit(f"{CODE}\nCommit: abc{REST}", "abc"))
        self.assertFalse(rv.has_commit(REPORTS["a real report of the reviewer of the code"][0], ""))
        # Each marker has one text in the scripts: `charter_review.py` takes it from the facts collector and holds no
        # literal of it.
        self.assertIs(rv.CODE_MARKER, cf.CODE_REVIEW_MARKER)
        self.assertIs(rv.INTENT_MARKER, cf.REVIEW_MARKER)
        tree = ast.parse((ROOT / "charter" / "scripts" / "charter_review.py").read_text())
        literals = {node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        self.assertFalse(literals & {cf.CODE_REVIEW_MARKER, cf.REVIEW_MARKER})


# ---------------------------------------------------------------------------
# Rule 4: the forms of the answer lines
# ---------------------------------------------------------------------------

FORMS = ("Corrected: the test: it checks the value now",
         "Dropped finding: the port: the intent names 8080",
         "For a person: the token: the check needs a secret",
         "Moved: the log has no time",
         "Left on the intent: the check names no test",
         "No document change: the change adds a test only")
NO_FORM = ("False finding: the reviewer is wrong", "Dropped finding:", "The answers:", "corrected: the case")


class AnswerLines(Folder):
    def host(self, text: str) -> list[str]:
        path = self.dir / "answers.md"
        path.write_text(text)
        return cr.answer_lines(path)

    def test_both_sides_take_the_same_lines(self):
        """one-function-for-each-shared-rule, check 5. The three forms `Moved:`, `Left on the intent:`, and
        `No document change:` are answer lines of the local run since this work item (before: left out)."""
        text = "\n".join([*FORMS, *NO_FORM]) + "\n"
        self.assertEqual(self.host(text), list(FORMS))
        self.assertEqual(cl.answer_lines({"result": text}), list(FORMS))
        # The local run reads its answers out of a text with the marks of Markdown, the code host out of a file of
        # lines: a line in a list or in code marks is an answer line of the local run only, as before.
        marked = f"- {FORMS[0]}\n`{FORMS[1]}`\n"
        self.assertEqual(self.host(marked), [])
        self.assertEqual(cl.answer_lines({"result": marked}), [FORMS[0], FORMS[1]])
        # The counts of a local answer on the small points and the person points of its decision stay.
        start = types.SimpleNamespace(number=7, branch="run/7", folder=self.dir / "person")
        record = cl.AnswerRecord(start, cl.KIND_SMALL, 2, HEAD, "")
        record.lines = cl.answer_lines({"result": text})
        data = json.loads(record.write(cl.ANSWERED, "").read_text())
        self.assertEqual((data["corrected"], data["dropped"], data["answers"]), (1, 1, list(FORMS)))
        answered = [{"outcome": cl.ANSWERED, "answers": list(FORMS), "kind": cl.KIND_ANSWER}]
        with mock.patch.object(cl, "earlier_reports", return_value=[]), \
                mock.patch.object(cl, "records_of", return_value=answered):
            facts = cl.local_facts(START, {"number": 12}, {"state": "OPEN"}, ["app.py"], HEAD)
        self.assertEqual(facts[cg.FACT_PERSON_POINTS], 1)


# ---------------------------------------------------------------------------
# Rule 5: the line of the highest open severity in the check of a complete report
# ---------------------------------------------------------------------------

class Severity(rc.Temp):
    def test_both_sides_refuse_a_report_with_no_severity_line(self):
        """one-function-for-each-shared-rule, check 6. A report with no line of the highest open severity: the
        command `code` and the step of `review-code` that posts took it until this work item."""
        with_line = f"{CODE}\nCommit: {HEAD}\n\n| # | finding |\n\nFiles not read: none\n\nHighest open severity: low\n"
        without = with_line.replace("\n\nHighest open severity: low", "")
        changed = self.dir / "changed"
        changed.write_bytes(b"app.py\0")
        for report, complete in ((with_line, True), (without, False)):
            with self.subTest(complete=complete):
                path = self.dir / "report.md"
                path.write_text(report)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = rv.main(["code", "--report", str(path), "--changed", str(changed), "--commit", HEAD])
                self.assertEqual(code, cc.PASS if complete else cc.FAIL, out.getvalue())
                result = self.dir / "result.json"
                result.write_text(json.dumps({"type": "result", "subtype": "success", "result": report}))
                if complete:
                    self.assertIn("Highest open severity: low", cl.complete(result, self.dir / "out.md", ["app.py"], HEAD))
                    continue
                self.assertEqual(out.getvalue(), f"{rv.msg('no_severity')}\n{rv.msg('not_complete')}\n")
                with self.assertRaises(cl.Ended) as ended:
                    cl.complete(result, self.dir / "out.md", ["app.py"], HEAD)
                self.assertEqual(ended.exception.reason, rv.msg("no_severity"))
        # The step of `review-code` that posts posts nothing for the fixture with no severity line.
        out, posted = self.post(self.runner(), self.record("no-severity.json"))
        self.assertIsNone(posted, out)
        self.assertIn("no report to post", out)
        out, posted = self.post(self.runner(), self.record("one-report.json"))
        self.assertIsNotNone(posted, out)


# ---------------------------------------------------------------------------
# Rule 6: the line of a dropped finding of an agent
# ---------------------------------------------------------------------------

class DroppedByAgent(Folder):
    def test_both_sides_write_the_same_line(self):
        """one-function-for-each-shared-rule, check 7. A reason that starts with the words of the agent in capital
        letters: the local run wrote the words two times until this work item."""
        for reason in ("the name: the issue names it", "by the agent of a run: the name: the issue names it",
                       "By the agent of a run: the name: the issue names it"):
            with self.subTest(reason=reason):
                old, answers = self.dir / "body.md", self.dir / "answers.md"
                old.write_text("The change.\n")
                answers.write_text(f"Dropped finding: {reason}\n")
                host = [line for line in cr.body(old, answers).splitlines() if line.startswith("Dropped finding:")]
                records = [{"outcome": cl.ANSWERED, "answers": [f"Dropped finding: {reason}"]}]
                with mock.patch.object(cl, "records_of", return_value=records):
                    local = cl.dropped_lines(START)
                self.assertEqual(host, local)
                self.assertEqual(local, ["Dropped finding: " + cg.AGENT_DROP + "the name: the issue names it"])


# ---------------------------------------------------------------------------
# Command A: whether a report names a commit, for the last step of the workflows of the reviewers
# ---------------------------------------------------------------------------

OTHER = "f" * 40


def review_command(*args: str, stdin: str | None = None) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), \
            mock.patch.object(sys, "stdin", io.StringIO(stdin or "")):
        code = rv.main(list(args))
    return code, out.getvalue()


class ReportCommitCommand(Folder):
    def test_the_command_says_whether_the_report_names_the_commit(self):
        """one-function-for-each-shared-rule, check 9: for a report of each reviewer, from a file and from the
        standard input."""
        for reviewer, marker in (("code", CODE), ("intent", INTENTS)):
            other_marker = INTENTS if reviewer == "code" else CODE
            cases = {
                "names the commit": (f"{marker}\nCommit: {HEAD}{REST}", 0),
                "names another commit": (f"{marker}\nCommit: {OTHER}{REST}", 1),
                "a blank line under the marker": (f"{marker}\n\nCommit: {HEAD}{REST}", 1),
                "no space": (f"{marker}\nCommit:{HEAD}{REST}", 1),
                "no marker": (f"Commit: {HEAD}{REST}", 1),
                "the marker of the other reviewer": (f"{other_marker}\nCommit: {HEAD}{REST}", 1),
            }
            for case, (report, expected) in cases.items():
                with self.subTest(reviewer=reviewer, case=case):
                    path = self.dir / "report.md"
                    path.write_text(report)
                    code, out = review_command("commit", "--report", str(path), "--commit", HEAD, "--reviewer", reviewer)
                    self.assertEqual(code, expected, out)
                    self.assertEqual(out.strip(), rv.msg("names_commit" if expected == 0 else "no_commit", commit=HEAD))
                    self.assertEqual(review_command("commit", "--report", "-", "--commit", HEAD, "--reviewer", reviewer,
                                                    stdin=report)[0], expected)
                    self.assertEqual(code == 0, cf.commit_of_report(report, marker) == HEAD)
        # The reviewer of the code is the default; a missing file cannot run.
        path = self.dir / "report.md"
        path.write_text(f"{CODE}\nCommit: {HEAD}{REST}")
        self.assertEqual(review_command("commit", "--report", str(path), "--commit", HEAD)[0], 0)
        self.assertEqual(review_command("commit", "--report", str(self.dir / "missing.md"), "--commit", HEAD)[0], 2)


# ---------------------------------------------------------------------------
# Command B: the command `private` chooses the text of a run on the code host
# ---------------------------------------------------------------------------

class PrivateCommand(Folder):
    def setUp(self):
        super().setUp()
        self.root = self.dir / "root"
        self.root.mkdir()
        (self.root / "README.md").write_text("The app.\n")
        for args in (("init", "-q", "-b", "main"), ("add", "--all"), ("commit", "-q", "-m", "one")):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=self.root,
                           check=True, capture_output=True)
        self.folder = self.dir / "out" / "agent"
        self.folder.mkdir(parents=True)
        self.issue = self.dir / "issue.json"
        self.issue.write_text(json.dumps({"number": 7, "title": "Add the token-title of the app", "body": "", "state": "OPEN"}))

    def private(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cr.main(["private", "--contract", str(lr.ROOT / "tests" / "samples" / "repo.toml"),
                            "--source", str(lr.ROOT / "tests" / "samples" / "organization.toml"),
                            "--root", str(self.root), "--base", "HEAD", *args])
        return code, out.getvalue()

    def test_the_command_chooses_the_text_as_the_step_did(self):
        """one-function-for-each-shared-rule, check 10: the hits of --result are the hits of the options of today for
        the text that the step of the workflow `run` chose."""
        request, answers = self.folder / "change-request.md", self.folder / "answers.md"
        request.write_text("The change.\nThe key is token-abc.\n")
        answers.write_text("Corrected: the name: the token-def is gone\n")
        title = json.loads(self.issue.read_text())["title"]
        cases = {
            "a first run": (("--result", str(self.folder.parent / "agent"), "--issue", str(self.issue)),
                            ("--request", str(request), "--title", title), 2),
            "an answer": (("--result", str(self.folder), "--issue", str(self.issue), "--answer"),
                          ("--request", str(answers)), 1),
        }
        for case, (new, today, count) in cases.items():
            with self.subTest(case=case):
                code, out = self.private(*new)
                self.assertEqual((code, out), self.private(*today))
                self.assertEqual((code, out.count("hit: ")), (cc.FAIL, count), out)
        # A file that is missing, and a link in place of the file: no text, as the step gave no --request.
        outside = self.dir / "outside.md"
        outside.write_text("The key is token-ghi.\n")
        for case in ("a missing file", "a link"):
            with self.subTest(case=case):
                for path in (request, answers):
                    path.unlink(missing_ok=True)
                    if case == "a link":
                        path.symlink_to(outside)
                code, out = self.private("--result", str(self.folder), "--issue", str(self.issue))
                self.assertEqual((code, out), self.private("--title", title))
                self.assertNotIn("the text of the change request", out)
                code, out = self.private("--result", str(self.folder), "--answer")
                self.assertEqual(code, cc.PASS, out)
        # The options that do not go together cannot run: an answer with no folder, and a first run with no issue. A
        # file of the issue that is missing or no JSON cannot run, also for an answer, whose check takes no title.
        malformed = self.dir / "malformed.json"
        malformed.write_text("not json\n")
        for args in (("--answer",), ("--result", str(self.folder)), ("--issue", str(self.issue)),
                     ("--result", str(self.folder), "--issue", str(self.dir / "missing.json")),
                     ("--result", str(self.folder), "--issue", str(self.dir / "missing.json"), "--answer"),
                     ("--result", str(self.folder), "--issue", str(malformed), "--answer")):
            with self.subTest(args=args):
                self.assertEqual(self.private(*args)[0], cc.CANNOT_RUN)


# ---------------------------------------------------------------------------
# The version and the documents
# ---------------------------------------------------------------------------

def one_line(text: str) -> str:
    return " ".join(text.split())


def section(text: str, start: str, end: str) -> str:
    return one_line(text[text.index(start):text.index(end, text.index(start))])


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """one-function-for-each-shared-rule, check 12."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 78))
        contract = (ROOT / "docs" / "contract.md").read_text()
        parts = {
            ("## The run\n", "### The answer to the findings of the reviewers\n"):
                ("`agent_failed`", "`names_a_tool`"),
            ("### The answer to the findings of the reviewers\n", "### A planned run\n"):
                ("`answer_lines_in`", "`dropped_by_agent`"),
            ("## The reviewer of the code\n", "## The merge by the verdict\n"):
                ("`commit_of_report`", "directly under its first marker line", "`has_severity`",
                 "`commit --report <file> --commit <sha> [--reviewer code|intent]`"),
            ("### The local run\n", "### The review of a local run\n"): ("`agent_failed`", "`names_a_tool`"),
            ("### The review of a local run\n", "### The answers of a local run\n"):
                ("`commit_of_report`", "`has_severity`"),
            ("### The answers of a local run\n", "### The verdict of a local run\n"):
                ("`answer_lines_in`", "`dropped_by_agent`"),
            ("### Private material before a run publishes\n", "## The boundary of a run\n"):
                ("[--result DIR [--issue FILE] [--answer]]", "With `--result DIR` in place of `--request` and `--title`"),
        }
        for (start, end), words in parts.items():
            text = section(contract, start, end)
            for word in words:
                with self.subTest(section=start.strip(), word=word):
                    self.assertIn(word, text)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        rows = decisions[decisions.index("## E. Agent boundary"):decisions.index("## F.")].splitlines()
        row = [r for r in rows if r.startswith("| E39 |")]
        self.assertEqual(len(row), 1)
        for part in ("`agent_failed`", "`names_a_tool`", "`commit_of_report`", "`answer_lines_in`", "`has_severity`",
                     "`dropped_by_agent`", "`commit`", "`--result`", "| 2026-12-13 |"):
            self.assertIn(part, row[0])
        # The row E39 came last in its group; the-workflows-call-the-last-commands adds the row E40 after it, and
        # work-item-329 the row E41.
        table = [r for r in rows if r.startswith("| E")]
        self.assertEqual([r.split(" | ")[0] for r in table[table.index(row[0]) + 1:]], ["| E40", "| E41", "| E42"])


if __name__ == "__main__":
    unittest.main()
