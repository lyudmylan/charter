"""Tests of the line of the files that the reviewer of the code did not read.
Intent: files-not-read. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host
and no test runs the reviewer: the collector runs against a stand-in for the class `GitHub`, and the steps of
the workflow run with `bash -e` and stand-ins on the path.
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
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_review as cr  # noqa: E402
from test_charter_facts_github import FakeHost  # noqa: E402
from test_workflows import POST_STEP, TEMPLATES, WORKFLOWS, prompt_of, run_block  # noqa: E402
from test_charter_gate import NO_ADDED_TEXT  # noqa: E402

BOT, PERSON = cf.RECORD_AUTHOR, "alice"
HEAD = "a" * 40
SAMPLES = ROOT / "tests" / "samples"
ORG, REPO = SAMPLES / "organization.toml", SAMPLES / "repo.toml"
FILES = {"this workflow": (WORKFLOWS / "review-code.yml").read_text(),
         "the template": (TEMPLATES / "review-code.yml").read_text()}
TIER_STEP = "Read the tier of the change and the depth of its review"
SKILL = ROOT / "charter-practices" / "skills" / "change-review" / "SKILL.md"
CHANGED = ["src/app.py", "src/store.py", "intents/app.md", "plans/app.md"]
# A change request of code whose reviewer of the code closed at `low` on the head commit.
FACTS = {
    cg.FACT_CHANGE_REQUEST: 8,
    cg.FACT_LINKED_ISSUES: [{cg.ISSUE_NUMBER: 7, cg.ISSUE_STATE: cg.STATE_OPEN}],
    cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md"],
    cg.FACT_REASON: None,
    cg.FACT_UNRESOLVED_THREADS: 0,
    cg.FACT_CHECKS: {"tests": cg.CHECK_PASS},
    cg.FACT_HEAD_COMMIT: HEAD,
    cg.FACT_CODE_REVIEW_REPORTS: ["low"],
    cg.FACT_CODE_REVIEW_COMMIT: HEAD,
    cg.FACT_ADDED_TEXT: NO_ADDED_TEXT,
}
# The same change request as the change request of a run, for the decision on an answer.
RUN_FACTS = {
    **FACTS,
    cg.FACT_RUN: {cg.RUN_COMMIT: HEAD, cg.RUN_TURNS: 20, cg.RUN_DURATION: 84, cg.RUN_COST: 0.35},
    cg.FACT_ANSWERED: [],
    cg.FACT_HEAD_BRANCH: "run/7",
    cg.FACT_STATE: "open",
    cg.FACT_FROM_FORK: False,
}


def one_line(text: str) -> str:
    return " ".join(text.split())


def report(line: str | None, severity: str = "low", marker: str = cf.CODE_REVIEW_MARKER) -> str:
    """A report of the reviewer of the code, with the line of the files when one is given."""
    files = "" if line is None else line + "\n\n"
    return f"{marker}\nCommit: {HEAD}\n\n| item | finding |\n|---|---|\n| a test | no finding |\n\n{files}Highest open severity: {severity}\n"


def comment(body: str, author: str = BOT) -> dict:
    return {cf.COMMENT_BODY: body, cf.COMMENT_USER: {cf.USER_LOGIN: author}}


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def changed(self, paths: list[str]) -> Path:
        path = self.dir / "changed"
        path.write_bytes("\0".join(paths).encode())
        return path

    def review(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cr.main(list(args))
        return code, out.getvalue()


class Report(Temp):
    def test_the_line_of_the_files(self):
        """files-not-read, check 1: with `none`, or with paths that are changed files, the report is complete and stays
        as it is; with no line it is not complete and stays as it is; a changed file under intents/ or plans/
        leaves the line, and the output names it; a line with no path left becomes `none`; a path that is no
        changed file stays in the line, and the output names it."""
        path, changed = self.dir / "report.md", self.changed(CHANGED)
        for line in ("Files not read: none", "Files not read: src/store.py", "Files not read: `src/app.py`, src/store.py"):
            with self.subTest(line=line):
                path.write_text(report(line))
                code, out = self.review("code", "--report", str(path), "--changed", str(changed))
                self.assertEqual(code, cc.PASS, out)
                self.assertEqual(path.read_text(), report(line))
                self.assertIn(line, out)
        # No line, a line after the severity line, a line with another case, and a line with no value: not complete.
        for text in (report(None), report(None) + "Files not read: none\n", report("files not read: none"), report("Files not read:")):
            with self.subTest(text=text[-40:]):
                path.write_text(text)
                code, out = self.review("code", "--report", str(path), "--changed", str(changed))
                self.assertEqual(code, cc.FAIL, out)
                self.assertEqual(path.read_text(), text)
                self.assertIn("the report holds no line `Files not read: none` or `Files not read: <path>, <path>`", out)
                self.assertIn("the report is not complete", out)
        # A changed file under intents/ or plans/ leaves the line: this reviewer does not review it. A path that is no
        # changed file stays in the line: code cannot say which file the reviewer meant, so the review stays open.
        path.write_text(report("Files not read: src/other.py, src/store.py, intents/app.md", severity="medium"))
        code, out = self.review("code", "--report", str(path), "--changed", str(changed))
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(path.read_text(), report("Files not read: src/other.py, src/store.py", severity="medium"))
        self.assertIn("src/other.py: no changed file of the change request; it stays in the line", out)
        self.assertIn("intents/app.md: a changed file under intents/ or plans/, which this reviewer does not review", out)
        self.assertNotIn("src/store.py:", out)
        # points-of-the-reviews: a path with `./` at its start is the changed file without it.
        for written, read in (("src/other.py", "src/other.py"), ("./src/app.py", "src/app.py")):
            path.write_text(report(f"Files not read: {written}"))
            code, out = self.review("code", "--report", str(path), "--changed", str(changed))
            self.assertEqual(code, cc.PASS, out)
            self.assertEqual(path.read_text(), report(f"Files not read: {written}"))
            self.assertEqual(cg.unread_files(path.read_text()), [read])
            self.assertEqual("no changed file of the change request" in out, written == "src/other.py", out)
        path.write_text(report("Files not read: plans/app.md"))
        code, out = self.review("code", "--report", str(path), "--changed", str(changed))
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(path.read_text(), report("Files not read: none"))
        # The last line counts, and the earlier one stays as it is.
        text = report("Files not read: src/app.py\n\nFiles not read: intents/app.md")
        path.write_text(text)
        code, out = self.review("code", "--report", str(path), "--changed", str(changed))
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(path.read_text(), text.replace("Files not read: intents/app.md", "Files not read: none"))
        # A list of lines is read too; a missing list cannot run.
        lines = self.dir / "lines"
        lines.write_text("src/app.py\n")
        self.assertEqual(cr.changed_code(lines), ["src/app.py"])
        code, out = self.review("code", "--report", str(path), "--changed", str(self.dir / "missing"))
        self.assertEqual(code, cc.CANNOT_RUN, out)


class Facts(unittest.TestCase):
    def test_the_fact_of_the_files(self):
        """files-not-read, check 2: the list of the newest report of the reviewer of the code, an empty list for
        `none`, and no fact for a report with no line; a comment of another account, and a report of the intent
        reviewer, give none."""
        older = comment(report("Files not read: src/old.py"))
        cases = {
            "paths": ([older, comment(report("Files not read: src/app.py, `src/store.py`"))], ["src/app.py", "src/store.py"]),
            "none": ([older, comment(report("Files not read: none"))], []),
            "no line": ([older, comment(report(None))], None),
            "another account": ([comment(report(None)), comment(report("Files not read: src/app.py"), PERSON)], None),
            "the intent reviewer": ([comment(report(None)), comment(report("Files not read: src/app.py", marker=cf.REVIEW_MARKER))], None),
            "no report": ([], None),
        }
        for case, (comments, expected) in cases.items():
            with self.subTest(case=case):
                self.assertEqual(cf.code_review_unread(comments, BOT), expected)
        pr = {cf.PR_NUMBER: 8, cf.PR_TITLE: "t", cf.PR_BODY: "Closes #7\n"}
        self.assertEqual(cf.build_facts(pr, [], {}, 0, {}, unread=["src/app.py"])[cg.FACT_CODE_REVIEW_UNREAD], ["src/app.py"])
        self.assertEqual(cf.build_facts(pr, [], {}, 0, {}, unread=[])[cg.FACT_CODE_REVIEW_UNREAD], [])
        self.assertNotIn(cg.FACT_CODE_REVIEW_UNREAD, cf.build_facts(pr, [], {}, 0, {}))
        # The collector writes the fact with the reviewer of the code, and only then.
        comments = [comment(report("Files not read: src/app.py"))]

        class Host(FakeHost):
            def pages(self, path: str) -> list:
                return comments if path.endswith("/comments") else super().pages(path)

        facts = cf.collect(FakeHost.REPO, FakeHost.NUMBER, {}, [], Host(set()), code_review_workflow="review-code.yml")
        self.assertEqual(facts[cg.FACT_CODE_REVIEW_UNREAD], ["src/app.py"])
        facts = cf.collect(FakeHost.REPO, FakeHost.NUMBER, {}, [], Host(set()), review_workflow="review-intents.yml")
        self.assertNotIn(cg.FACT_CODE_REVIEW_UNREAD, facts)
        comments[0] = comment(report(None))
        facts = cf.collect(FakeHost.REPO, FakeHost.NUMBER, {}, [], Host(set()), code_review_workflow="review-code.yml")
        self.assertNotIn(cg.FACT_CODE_REVIEW_UNREAD, facts)


class Verdict(Temp):
    def contract(self, blocks: bool | None, approver: str = "engineer") -> list[str]:
        """The sample contract, with `review.code_blocks` set to the value, or without the field for None, and the
        approver of the low tier."""
        text = REPO.read_text().replace('review = "light"\napprover = "engineer"', f'review = "light"\napprover = "{approver}"')
        if blocks is not None:
            text = text.replace('[review]\nthreshold = "medium"\n', f'[review]\nthreshold = "medium"\ncode_blocks = {str(blocks).lower()}\n')
        path = self.dir / "repo.toml"
        path.write_text(text)
        return [f"--{cc.ARG_CONTRACT}", str(path), f"--{cc.ARG_SOURCE}", str(ORG)]

    def facts(self, base: dict, **changes: object) -> Path:
        path = self.dir / "facts.json"
        path.write_text(json.dumps({key: value for key, value in {**base, **changes}.items() if value is not ...}))
        return path

    def gate(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cg.main(list(args))
        return code, out.getvalue()

    def verdict(self, blocks: bool | None, approver: str = "engineer", **changes: object) -> tuple[int, str]:
        return self.gate(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(FACTS, **changes)), *self.contract(blocks, approver))

    def answer(self, by: str, **changes: object) -> dict:
        contract = self.contract(None)
        Path(contract[1]).write_text(Path(contract[1]).read_text() + '\n[run]\nanswer_start = "factory"\n')
        code, out = self.gate(cg.CMD_ANSWER, f"--{cg.ARG_FACTS}", str(self.facts(RUN_FACTS, **changes)), *contract, f"--{cg.ARG_BY}", by)
        self.assertEqual(code, cc.PASS, out)
        return dict(line.split("=", 1) for line in out.splitlines())

    def test_a_report_with_files_not_read_keeps_the_review_open(self):
        """files-not-read, check 3: with a file in the list, the line of the code review names the count, the loop
        is not closed, the verdict does not merge, and no answer of an agent starts for it; in the shadow period
        the line shows and the verdict stays ready. With an empty list, and with no fact, the verdict is as before."""
        unread = {cg.FACT_CODE_REVIEW_UNREAD: ["src/app.py", "src/store.py"]}
        line = "code review: round 1 of 3, 2 changed files not read: the review is open, a person decides"
        code, out = self.verdict(True, **unread)
        self.assertEqual(code, cc.FAIL, out)
        self.assertTrue(out.startswith(cg.VERDICT_NOT_READY + "\n"), out)
        self.assertIn(line, out)
        self.assertNotIn("the loop is closed", out)
        for blocks in (None, False):
            with self.subTest(blocks=blocks):
                code, out = self.verdict(blocks, **unread)
                self.assertEqual(code, cc.PASS, out)
                self.assertIn(line + " (shadow period: review.code_blocks is not true, so the code review blocks nothing)", out)
        # An older report on the head commit names its commit after the line.
        code, out = self.verdict(True, **unread, **{cg.FACT_CODE_REVIEW_COMMIT: "b" * 40})
        self.assertIn(line + "; the newest report names the commit", out)
        for changes in ({cg.FACT_CODE_REVIEW_UNREAD: []}, {}):
            with self.subTest(changes=changes):
                code, out = self.verdict(True, **changes)
                self.assertEqual(code, cc.PASS, out)
                self.assertIn("code review: round 1 of 3, highest open severity low: the loop is closed", out)
                self.assertNotIn("not read", out)
        # The merge: a person merges, with the reason of the files; the decision changes no readiness.
        merges, reason = cg.merge_decision({**FACTS, **unread}, cc.Effective({cg.FIELD_CODE_BLOCKS: True}, {}, [], "", {}),
                                           True, {cg.TIER_APPROVER: cg.APPROVER_AGENT})
        self.assertFalse(merges)
        self.assertEqual(reason, "merge: a person merges: the newest report of the code review names 2 changed files that the "
                                 "reviewer did not read")
        code, out = self.verdict(True, approver="agent")
        self.assertIn("merge: the verdict merges", out)
        code, out = self.verdict(True, approver="agent", **unread)
        self.assertIn("merge: a person merges: the verdict is not ready", out)
        # No answer of the factory, and no answer of the documents, also for a person (decision E42: a report at low
        # alone starts no answer).
        reason = "no answer: the newest report of the reviewer of the code names 2 changed files that it did not read: a person decides"
        for by in ("factory", "person"):
            with self.subTest(by=by):
                self.assertEqual(self.answer(by, **unread), {"start": "false", "reason": reason})
                self.assertEqual(self.answer(by), {"start": "false", "reason": "no answer: no reviewer has an open finding at medium or above"})
        opened = {cg.FACT_CODE_REVIEW_REPORTS: ["medium"]}
        self.assertEqual(self.answer("factory", **opened, **unread), {"start": "false", "reason": reason})
        lines = self.answer("person", **opened, **unread)
        self.assertEqual((lines["start"], lines["small"]), ("true", "false"))
        self.assertEqual(self.answer("factory", **opened)["start"], "true")
        # A wrong value of the fact cannot run.
        code, out = self.verdict(True, **{cg.FACT_CODE_REVIEW_UNREAD: "src/app.py"})
        self.assertEqual(code, cc.CANNOT_RUN, out)
        code, out = self.verdict(True, **{cg.FACT_CODE_REVIEW_UNREAD: [1]})
        self.assertEqual(code, cc.CANNOT_RUN, out)

    def test_the_record_holds_the_list(self):
        """files-not-read, check 4: the record holds the list when the facts hold it, and no such key else."""
        for changes, expected in (({cg.FACT_CODE_REVIEW_UNREAD: ["src/app.py"]}, ["src/app.py"]), ({cg.FACT_CODE_REVIEW_UNREAD: []}, [])):
            with self.subTest(expected=expected):
                record = self.dir / "record.json"
                self.gate(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(FACTS, **changes)), *self.contract(None),
                          f"--{cg.ARG_RECORD}", str(record))
                self.assertEqual(json.loads(record.read_text())[cg.FACT_CODE_REVIEW_UNREAD], expected)
        record = self.dir / "record.json"
        self.gate(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(FACTS)), *self.contract(None), f"--{cg.ARG_RECORD}", str(record))
        self.assertNotIn(cg.FACT_CODE_REVIEW_UNREAD, json.loads(record.read_text()))


class Workflow(Temp):
    def git(self, repo: Path, *args: str) -> None:
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.invalid", *args],
                       check=True, capture_output=True)

    def runner(self, review: str | None = None) -> Path:
        """The folder of the runner: the scripts of Charter as the step before leaves them, with a stand-in for the
        review script when one is given."""
        runner = self.dir / "runner"
        shutil.rmtree(runner, ignore_errors=True)
        scripts = runner / "charter" / "charter" / "scripts"
        shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SCRIPTS.parent / "schema", scripts.parent / "schema")
        if review is not None:
            (scripts / "charter_review.py").write_text(review)
        return runner

    def run_step(self, script: str, cwd: Path, env: dict[str, str]) -> tuple[int, str]:
        # the-workflows-call-the-last-commands: the step that posts of the reviewer of the code checks the head commit.
        done = subprocess.run(["bash", "-e", "-c", script], cwd=cwd, capture_output=True, text=True,
                              env={**os.environ, "HEAD_SHA": HEAD, **env})
        return done.returncode, done.stdout + done.stderr

    def test_the_limit_of_the_turns_and_the_post_step(self):
        """files-not-read, check 5: a step counts the changed files with git and gives the limit of the turns, 40 for
        no file, 2 more for each file, at most 120; the step that posts the report runs the command of the fetched
        Charter, and posts no report that is not complete. The template and this repo. review-code-calls-the-script-commands,
        check 4: a Charter without the commands posts no report."""
        for name, text in FILES.items():
            with self.subTest(file=name):
                self.assertIn("            --max-turns ${{ steps.tier.outputs.turns }}\n", text)
                self.assertNotIn("--max-turns 40", text)
                tier = run_block(text, TIER_STEP)
                self.assertIn('turns --changed "$RUNNER_TEMP/changed"', tier)
                self.assertIn('echo "turns=$TURNS" >> "$GITHUB_OUTPUT"', tier)
                post = run_block(text, POST_STEP)
                self.assertIn('code --report "$RUNNER_TEMP/review/report.md" --changed "$RUNNER_TEMP/changed"', post)
                self.assertIn("round --help >/dev/null; then", post)
                self.assertIn("Before the line of the highest open severity, the report holds the line `Files not read: none`, or "
                              "`Files not read: <path>, <path>` with each changed file whose diff you did not read.",
                              one_line(prompt_of(text)))
        for step in (TIER_STEP, POST_STEP):
            self.assertEqual(run_block(FILES["this workflow"], step), run_block(FILES["the template"], step))
        # The count: from the changed files outside intents/ and plans/.
        for count, turns in ((0, 40), (1, 42), (3, 46), (40, 120), (41, 120), (200, 120)):
            with self.subTest(count=count):
                code, out = self.review("turns", "--changed", str(self.changed([f"src/{n}.py" for n in range(count)] + CHANGED[2:])))
                self.assertEqual((code, out), (cc.PASS, f"{turns}\n"))
        # The step of the tier, in a git repo: three changed files of code and one intent give 46; a script with no
        # such command gives 40.
        repo = self.dir / "repo"
        repo.mkdir()
        self.git(repo, "init", "-q", "-b", "main")
        (repo / "charter.toml").write_text(REPO.read_text())
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", "base")
        self.git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
        for path in ("src/a.py", "src/b.py", "docs/c.md", "intents/d.md"):
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text("x\n")
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", "head")
        old = "import sys\nsys.exit(2)\n"
        for review, turns in ((None, "turns=46"), (old, "turns=40")):
            with self.subTest(turns=turns):
                runner, output = self.runner(review), self.dir / "output"
                output.write_text("")
                code, out = self.run_step(run_block(FILES["this workflow"], TIER_STEP), repo,
                                          {"BASE_REF": "main", "RUNNER_TEMP": str(runner), "GITHUB_OUTPUT": str(output)})
                self.assertEqual(code, 0, out)
                # model-of-each-role, check 6: the step also writes the model of the reviewer.
                self.assertEqual(output.read_text().splitlines(), ["tier=low", "depth=light", turns, "model=--model claude-sonnet-5-5"])
        # The step that posts: a report with no line is not posted; one with the line is, with a changed intent left
        # out and a path that is no changed file kept; a script with no command posts nothing.
        bin_dir = self.dir / "bin"
        bin_dir.mkdir()
        (bin_dir / "gh").write_text('#!/bin/sh\ncp "$5" "$POSTED"\n')
        (bin_dir / "gh").chmod(0o755)
        execution, posted = self.dir / "execution.json", self.dir / "posted.md"
        for review, text, expected in ((None, report(None), None),
                                       (None, report("Files not read: src/app.py, src/gone.py, intents/app.md"),
                                        report("Files not read: src/app.py, src/gone.py")),
                                       (None, report("Files not read: none"), report("Files not read: none")),
                                       (old, report(None), None)):
            with self.subTest(text=text[-60:], old=review is not None):
                runner = self.runner(review)
                (runner / "changed").write_bytes("\0".join(CHANGED).encode())
                execution.write_text(json.dumps([{"type": "result", "result": text}]))
                posted.unlink(missing_ok=True)
                code, out = self.run_step(run_block(FILES["this workflow"], POST_STEP), self.dir,
                                          {"PATH": f"{bin_dir}:{os.environ['PATH']}", "RUNNER_TEMP": str(runner), "PR_NUMBER": "7",
                                           "FIRST_FILE": str(execution), "POSTED": str(posted)})
                self.assertEqual(code, 0, out)
                if expected is None:
                    self.assertFalse(posted.exists(), out)
                    self.assertIn("the report is not complete", out)
                else:
                    self.assertEqual(posted.read_text().rstrip("\n"), expected.rstrip("\n"))


class Texts(unittest.TestCase):
    def test_the_skill_the_documents_and_the_version(self):
        """files-not-read, check 6: the skill `change-review` holds the line and its two forms, the documents say what
        a report with files not read does, and both manifests name the version 0.3.28 or a later one."""
        text = SKILL.read_text()
        self.assertLess(len(text.splitlines()), 40)
        skill = one_line(text)
        for part in ("Read the diff of each changed file before the report", "`Files not read: none`",
                     "`Files not read: <path>, <path>` with each changed file whose diff you did not read", "Before the last line"):
            with self.subTest(part=part):
                self.assertIn(part, skill)
        self.assertLess(skill.index("`Files not read: none`"), skill.index("The last line, exactly in this form"))
        contract = (ROOT / "docs" / "contract.md").read_text()
        section = one_line(contract[contract.index("## The reviewer of the code\n"):contract.index("## The merge by the verdict\n")])
        for part in ("`Files not read: none`", "`charter-review code --report <file> --changed <file>`", "`git diff --name-only -z`",
                     "is not complete: the step posts nothing", "stays in the line, and the log names it", "`code_review_unread`",
                     "changed files not read: the review is open, a person decides", "40, and 2 more for each changed file",
                     "at most 120", "`charter-review turns --changed <file>`", "in five cases",
                     "names a changed file that the reviewer did not read"):
            with self.subTest(part=part):
                self.assertIn(part, section)
        answer = one_line(contract[contract.index("### The answer to the findings of the reviewers\n"):contract.index("### A change request below the threshold\n")])
        self.assertIn("the factory starts no answer and no answer of the documents starts", answer)
        merge = one_line(contract[contract.index("## The merge by the verdict\n"):contract.index("## The evidence record\n")])
        self.assertIn("and it names no changed file that the reviewer did not read", merge)
        record = contract[contract.index("## The evidence record\n"):contract.index("## The setup step\n")]
        self.assertIn("| `code_review_unread` |", record)
        product = (ROOT / "docs" / "product.md").read_text()
        test = re.search(r"^\| Test \| (.*)$", product, re.M).group(1)
        self.assertIn("A report of the reviewer of the code names each changed file that it did not read", test)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        rows = decisions[decisions.index("## E. Agent boundary"):decisions.index("## F.")].splitlines()
        row = [r for r in rows if r.startswith("| E19 |")]
        self.assertEqual(len(row), 1)
        for part in ("`Files not read: none`", "a person decides", "at most 120", "| 2026-11-29 |"):
            self.assertIn(part, row[0])
        self.assertEqual(rows.index(row[0]), rows.index(next(r for r in rows if r.startswith("| E18 |"))) + 1)
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 28))


if __name__ == "__main__":
    unittest.main()
