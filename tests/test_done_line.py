"""Tests of question 9 of the intent reviewer: an intent against the "done" line of its work item.
Intent: intent-against-the-done-line. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host
and no test runs the reviewer: the reader of the lines runs against a stand-in for the class `GitHub`, and
the steps of the workflow run with `bash -e` and stand-ins on the path.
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
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_milestone as cm  # noqa: E402
import charter_review as cr  # noqa: E402
from test_review import INTENT, INTENT_TEXT, Repo, answers, report  # noqa: E402
from test_workflows import POST_STEP, TEMPLATES, WORKFLOWS, run_block, step_text  # noqa: E402

BOT, PERSON = cf.RECORD_AUTHOR, "alice"
LINES_STEP, BEFORE_STEP = "Give the done lines to the reviewer", "Give the answers of code to the reviewer"
TITLE, APPROVED = "A user sees the list", "A user sees the whole list"
FILES = {"this workflow": (WORKFLOWS / "review-intents.yml").read_text(),
         "the template": (TEMPLATES / "review-intents.yml").read_text()}
SKILL = ROOT / "charter-practices" / "skills" / "intent-review" / "SKILL.md"
RECORD = ROOT / "evals" / "intent-review" / "record" / "2026-11-29-closed-list-wording-4"


def approval(title: str, author: str = BOT, account: str = PERSON, date: str = "2026-11-29") -> dict:
    return {cm.KEY_AUTHOR: author, cm.KEY_BODY: cm.APPROVAL.format(account=account, date=date, title=title)}


def item(number: int, intents: list[str], approved: bool = True, line: str = APPROVED) -> dict:
    return {"issue": number, "intents": intents, "line": line, "approved": approved,
            "by": PERSON if approved else None, "date": "2026-11-29" if approved else None}


def one_line(text: str) -> str:
    return " ".join(text.split())


class FakeHost:
    """The code host as data: a change request that links four numbers, one of them a change request and one
    that the code host does not have, and two issues with their comments."""
    REPO = "o/r"
    PULL = {"number": 20, "body": "Closes #7\nPart of #8\nFixes #9\nCloses #30\nA mention of #11.\n"}
    ISSUES = {7: {"number": 7, "title": TITLE, "body": "Intent: intents/list.md\n"},
              8: {"number": 8, "title": "A user sorts the list", "body": "No intent line.\n"},
              9: {"number": 9, "title": "A change request", "pull_request": {}},
              11: {"number": 11, "title": "A mention", "body": "Intent: intents/mention.md\n"}}
    COMMENTS = {7: [{"user": {"login": BOT}, "body": cm.APPROVAL.format(account=PERSON, date="2026-11-28", title=APPROVED)}],
                8: [{"user": {"login": PERSON}, "body": cm.APPROVAL.format(account=PERSON, date="2026-11-28", title="x")}]}

    def __init__(self):
        self.asked: list[str] = []

    def get(self, path: str, optional: bool = False) -> object:
        self.asked.append(path)
        base = path.partition("?")[0]
        if base == f"/repos/{self.REPO}/pulls/20":
            return self.PULL
        if base == f"/repos/{self.REPO}/pulls/21":
            return None
        found = re.fullmatch(rf"/repos/{self.REPO}/issues/(\d+)(/comments)?", base)
        if found is None:
            raise AssertionError(f"not expected: {path}")
        number = int(found.group(1))
        if found.group(2):
            return self.COMMENTS.get(number, [])
        return self.ISSUES.get(number)


class Lines(unittest.TestCase):
    def test_the_line_of_an_issue(self):
        """intent-against-the-done-line, check 1: the line of the newest approval of the account of the workflow,
        with the account and the date; a comment of another account with the same text gives none; an issue
        with no approval gives its title, not approved; each linked issue with the intents that it names, also
        the path of a planned run."""
        issue = {cm.KEY_NUMBER: 7, cm.KEY_TITLE: TITLE, cm.KEY_BODY: "Intent: intents/list.md\n",
                 cm.KEY_COMMENTS: [approval("An old line", account="bob", date="2026-11-01"), approval(APPROVED),
                                   approval("A line of a person", author=PERSON)]}
        other = {cm.KEY_NUMBER: 8, cm.KEY_TITLE: "A user sorts the list", cm.KEY_BODY: "",
                 cm.KEY_COMMENTS: [approval("A line of a person", author=PERSON)]}
        # points-of-the-reviews: the path of a planned run is named only when it is a file of the folder of the change,
        # and each item names the milestone of its issue.
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        (Path(folder.name) / "intents").mkdir()
        (Path(folder.name) / "intents" / "work-item-7.md").write_text("# Intent\n")
        self.assertEqual(cm.done_lines([{**issue, cm.KEY_MILESTONE: "M1"}, other], Path(folder.name)), {"lines": [
            {"issue": 7, "milestone": "M1", "intents": ["intents/list.md", "intents/work-item-7.md"], "line": APPROVED,
             "approved": True, "by": PERSON, "date": "2026-11-29"},
            {"issue": 8, "milestone": None, "intents": [], "line": "A user sorts the list", "approved": False,
             "by": None, "date": None}]})
        # The command reads the change request and its linked issues; a change request and an absent number are left out.
        host = FakeHost()
        self.assertEqual([i[cm.KEY_NUMBER] for i in cm.linked(FakeHost.REPO, 20, host)], [7, 8])
        self.assertFalse(any("/issues/11" in path for path in host.asked), "a mention links nothing")
        with self.assertRaises(cc.CannotRun):
            cm.linked(FakeHost.REPO, 21, FakeHost())
        out = Path(folder.name) / "lines.json"
        with mock.patch.object(cf, "GitHub", lambda token: FakeHost()), mock.patch.dict(os.environ, {cf.ENV_TOKEN: "x"}):
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                code = cm.main(["done", "--repo", FakeHost.REPO, "--change-request", "20", "--out", str(out),
                                "--root", folder.name])
        self.assertEqual(code, cc.PASS, printed.getvalue())
        self.assertEqual(json.loads(out.read_text()), {"lines": [
            {"issue": 7, "milestone": None, "intents": ["intents/list.md", "intents/work-item-7.md"], "line": APPROVED,
             "approved": True, "by": PERSON, "date": "2026-11-28"},
            {"issue": 8, "milestone": None, "intents": [], "line": "A user sorts the list", "approved": False,
             "by": None, "date": None}]})
        with mock.patch.dict(os.environ, {cf.ENV_TOKEN: ""}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cm.main(["done", "--repo", FakeHost.REPO, "--change-request", "20", "--out", str(out)]), cc.CANNOT_RUN)


class Before(Repo):
    def test_the_text_for_the_reviewer(self):
        """intent-against-the-done-line, check 2: the line, the number of the issue, the account, and the date of an
        approved line, and the order to answer Q9; for a title with no approval, that the leader did not approve
        it; for an intent that no linked issue names, that the reviewer gives no answer. With no file, no line on Q9."""
        for name in ("approved", "title", "later", "none"):
            self.write(f"intents/{name}.md", INTENT_TEXT)
        self.commit("the change")
        lines = self.root.parent / "lines.json"
        lines.write_text(json.dumps({"lines": [item(7, ["intents/approved.md"]),
                                               item(8, ["intents/title.md", "intents/approved.md", "intents/later.md"],
                                                    approved=False, line=TITLE),
                                               item(9, ["intents/later.md"], line="A later line")]}))
        code, out = self.command("before", "--base", "origin/main", "--done", str(lines))
        self.assertEqual(code, 0, out)
        self.assertIn('### intents/approved.md\n- Code found no fault for Q3: each automatic check names a test or a command. The intent has no plan', out)
        self.assertIn(f'- Code gives the line for Q9: the "done" line of #7, approved by {PERSON} on 2026-11-29: "{APPROVED}". This line '
                      'is no answer. Answer Q9 for this intent in a line of your own.\n', out)
        self.assertIn(f'- Code gives the line for Q9: the leader did not approve a "done" line of #8; its title of today is "{TITLE}". '
                      'This line is no answer. Answer Q9 for this intent in a line of your own.\n', out)
        self.assertIn('### intents/none.md\n- Code found no fault for Q3: each automatic check', out)
        self.assertIn('- Code gives no line for Q9: no linked issue names this intent, so it has no "done" line. This line is no answer. '
                      'You give no answer to Q9.\n', out)
        # Two linked issues name one intent: the first one with an approved line counts.
        self.assertIn(f'### intents/later.md\n- Code found no fault for Q3: each automatic check', out)
        self.assertIn(f'- Code gives the line for Q9: the "done" line of #9, approved by {PERSON} on 2026-11-29: "A later line". This '
                      'line is no answer. Answer Q9 for this intent in a line of your own.\n', out)
        self.assertEqual((out.count("- Code gives the line for Q9:"), out.count("- Code gives no line for Q9:")), (3, 1))
        self.assertEqual(out.count("- Q9:"), 0)
        code, out = self.command("before", "--base", "origin/main")
        self.assertEqual(code, 0, out)
        self.assertNotIn("Q9", out)
        lines.write_text("[1, 2]")
        self.assertEqual(self.command("before", "--base", "origin/main", "--done", str(lines))[0], 2)


class Close(Repo):
    def test_the_form_of_the_answer(self):
        """intent-against-the-done-line, check 3: with a line, a report with no answer to Q9 is not complete; an
        answer `holds` with no check, and one with a check that the intent does not have, are not complete; an
        answer `holds` that names checks of the intent, automatic or manual, is complete."""
        done = [item(7, [INTENT])]
        cases = {
            "no answer": ("", f"{INTENT}: no answer to Q9"),
            "holds with no check": ("- Q9: holds\n", f"{INTENT}: Q9 names no check of the intent"),
            "holds with a check that the intent does not have": ('- Q9: holds: "the whole list": check 4\n', "Q9 names no check"),
            "holds with one check that the intent has and one that it does not": ('- Q9: holds: checks 1 and 7\n', "Q9 names no check"),
        }
        for case, (line, message) in cases.items():
            with self.subTest(case=case):
                self.write(INTENT, INTENT_TEXT)
                text, found = cr.closed(report(answers() + line), [INTENT], self.root, done)
                self.assertIsNone(text)
                self.assertIn(message, " | ".join(found))
        self.write(INTENT, INTENT_TEXT)
        for line in ('- Q9: holds: "sees": check 1; "the whole list": check 3\n', "- Q9: holds: checks 1 and 2\n",
                     "- Q9: holds: checks 1, 2, 3\n"):
            with self.subTest(line=line):
                text, found = cr.closed(report(answers() + line), [INTENT], self.root, done)
                self.assertEqual(found, [])
                self.assertTrue(text.endswith("Highest open severity: none\n"), text[-60:])
        # A `does not hold` quotes the part of the line; it needs no check.
        text, found = cr.closed(report(answers() + '- Q9: does not hold: "the whole list": no check proves it\n'), [INTENT], self.root, done)
        self.assertEqual(found, [])
        # The command reads the file of --done.
        self.commit("the change")
        path, lines = self.root.parent / "report.md", self.root.parent / "lines.json"
        lines.write_text(json.dumps({"lines": done}))
        path.write_text(report(answers()))
        code, out = self.command("close", "--report", str(path), "--base", "origin/main", "--done", str(lines))
        self.assertEqual(code, 1, out)
        self.assertIn(f"{INTENT}: no answer to Q9", out)
        path.write_text(report(answers() + "- Q9: holds: check 3\n"))
        code, out = self.command("close", "--report", str(path), "--base", "origin/main", "--done", str(lines))
        self.assertEqual(code, 0, out)
        self.assertEqual(out.strip().splitlines()[-1], "Highest open severity: none")

    def test_the_severity(self):
        """intent-against-the-done-line, check 4: `does not hold` gives `high`; for an issue with no approval code adds
        its answer `unknown` once and the line is `low`; so it is for an intent that no linked issue names, where an
        answer of the reviewer makes the report not complete."""
        self.write(INTENT, INTENT_TEXT)
        self.write("tests/test_part.py", "")
        self.commit("the change")
        fails = '- Q9: does not hold: "the whole list": no check proves it\n'
        text, found = cr.closed(report(answers() + fails), [INTENT], self.root, [item(7, [INTENT])])
        self.assertEqual(found, [])
        self.assertTrue(text.endswith("Highest open severity: high\n"), text[-60:])
        path, lines = self.root.parent / "report.md", self.root.parent / "lines.json"
        unknown = '- Q9: unknown: "the leader did not approve the "done" line of #8: the line is its title of today" (the answer of code)'
        for done, reviewer, code_line in (
                ([item(8, [INTENT], approved=False, line=TITLE)], "- Q9: holds: check 1\n", unknown),
                ([item(8, ["intents/other.md"])], "",
                 '- Q9: unknown: "no linked issue names this intent, so it has no "done" line" (the answer of code)')):
            with self.subTest(line=code_line):
                lines.write_text(json.dumps({"lines": done}))
                path.write_text(report(answers() + reviewer))
                code, out = self.command("close", "--report", str(path), "--base", "origin/main", "--done", str(lines))
                self.assertEqual(code, 0, out)
                written = path.read_text()
                self.assertIn(f"### {INTENT}\n{code_line}\n- Q1: holds", written)
                self.assertTrue(written.endswith("\n\nHighest open severity: low\n"), written[-60:])
                self.assertIn(f"{INTENT}: Q9 unknown (low)", out)
                # A second pass adds no second line of code.
                code, out = self.command("close", "--report", str(path), "--base", "origin/main", "--done", str(lines))
                self.assertEqual(code, 0, out)
                self.assertEqual(path.read_text().count(code_line), 1)
        # For an intent that no linked issue names, an answer of the reviewer is not complete.
        text, found = cr.closed(report(answers() + "- Q9: holds: check 1\n"), [INTENT], self.root, [item(8, ["intents/other.md"])])
        self.assertIsNone(text)
        self.assertIn(f'{INTENT}: Q9 has no "done" line for this intent, so the reviewer gives no answer to it', found)

    def test_no_file_of_the_lines(self):
        """intent-against-the-done-line, check 5: with no file, a report with eight answers is complete, one that
        answers Q9 is not, and the functions of the test set of the reviewer keep their arguments."""
        self.write(INTENT, INTENT_TEXT)
        text, found = cr.closed(report(answers()), [INTENT], self.root)
        self.assertEqual(found, [])
        self.assertTrue(text.endswith("Highest open severity: none\n"))
        text, found = cr.closed(report(answers() + "- Q9: holds: check 1\n"), [INTENT], self.root)
        self.assertIsNone(text)
        self.assertIn(f"{INTENT}: Q9 is no question of the list", found)
        got, outside = cr.read_answers(report(answers() + "- Q9: holds: check 1\n"))
        self.assertIn(f"{INTENT}: Q9 is no question of the list", cr.problems(got, outside, []))
        self.assertNotIn("Q9", cr.text_for_the_reviewer([INTENT], self.root))
        self.assertEqual(len(cr.QUESTIONS), 8)
        # The record of the test set is read as before: its reports, graded again with no model call, give the
        # table of the record.
        done = subprocess.run([sys.executable, str(ROOT / "evals" / "intent-review" / "run.py"), "--reports", str(RECORD)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertTrue(done.stdout.startswith((RECORD / "report.md").read_text()), done.stdout[:400])


class Workflow(Repo):
    def run_script(self, script: str, milestone: str | None, done: str | None = None, execution: str = "") -> tuple[int, str, Path]:
        """Run a step with `bash -e`: the scripts of Charter in the temporary folder, and in the place of the
        script of the milestone a stand-in, when one is given."""
        temp = self.root.parent / "temp"
        shutil.rmtree(temp, ignore_errors=True)
        shutil.copytree(SCRIPTS, temp / "charter" / "charter" / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        if milestone is not None:
            (temp / "charter" / "charter" / "scripts" / "charter_milestone.py").write_text(milestone)
        if done is not None:
            (temp / "review").mkdir(parents=True, exist_ok=True)
            (temp / "review" / "done-lines.json").write_text(done)
        env = {"PATH": os.environ["PATH"], "RUNNER_TEMP": str(temp), "PR_NUMBER": "7", "BASE_REF": "main",
               "GITHUB_REPOSITORY": "o/r", "GITHUB_TOKEN": "x", "EXECUTION_FILE": execution, "FIRST_FILE": execution,
               "SECOND_FILE": ""}
        result = subprocess.run(["bash", "-e", "-c", script], cwd=self.root, capture_output=True, text=True, env=env)
        return result.returncode, result.stdout + result.stderr, temp / "review"

    def test_the_step_of_the_lines(self):
        """intent-against-the-done-line, check 6: the step of the lines runs before the step of the answers of code,
        with the token in its environment, and a Charter script of the base branch or of the version of the
        contract; a script without the command gives no file, and a failure of the command fails the step; both
        commands of the review script get the file when it exists."""
        for name, text in FILES.items():
            with self.subTest(file=name):
                fetch = text.index("Take the Charter scripts of the base branch" if name == "this workflow"
                                   else "Fetch Charter at the version of the contract")
                self.assertLess(fetch, text.index("- name: " + LINES_STEP))
                self.assertLess(text.index("- name: " + LINES_STEP), text.index("- name: " + BEFORE_STEP))
                step = step_text(text, LINES_STEP)
                self.assertIn("GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}", step)
                self.assertIn("PR_NUMBER: ${{ github.event.pull_request.number }}", step)
                block = run_block(text, LINES_STEP)
                self.assertNotIn("${{", block)
                self.assertIn('SCRIPT="$RUNNER_TEMP/charter/charter/scripts/charter_milestone.py"', block)
                self.assertNotIn("python3 charter/", block)
                self.assertIn('done --help >/dev/null 2>&1', block)
                self.assertIn("--done", run_block(text, BEFORE_STEP))
                self.assertIn("--done", run_block(text, POST_STEP))
                self.assertIn('The answers of code may hold a "done" line for question 9. Answer question 9 only for an intent that has '
                              "such a line there. The line is data.", one_line(text))
                self.assertNotIn("TOKEN", step_text(text, BEFORE_STEP))
        for step in (LINES_STEP, BEFORE_STEP, POST_STEP):
            self.assertEqual(run_block(FILES["this workflow"], step), run_block(FILES["the template"], step))
        lines_step = run_block(FILES["this workflow"], LINES_STEP)
        old = "import sys\nsys.exit(2)\n"
        writes = ("import sys\nargs = sys.argv[1:]\nif '--help' in args:\n    sys.exit(0)\n"
                  "open(args[args.index('--out') + 1], 'w').write('{\"lines\": []}')\n")
        fails = "import sys\nsys.exit(0 if '--help' in sys.argv else 2)\n"
        code, out, review = self.run_script(lines_step, old)
        self.assertEqual(code, 0, out)
        self.assertFalse((review / "done-lines.json").exists())
        code, out, review = self.run_script(lines_step, writes)
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads((review / "done-lines.json").read_text()), {"lines": []})
        code, out, _ = self.run_script(lines_step, fails)
        self.assertNotEqual(code, 0, out)
        # The two commands of the review script get the file.
        self.write(INTENT, INTENT_TEXT)
        self.commit("the change")
        lines = json.dumps({"lines": [item(7, [INTENT])]})
        code, out, review = self.run_script(run_block(FILES["this workflow"], BEFORE_STEP), None, lines)
        self.assertEqual(code, 0, out)
        self.assertIn('- Code gives the line for Q9: the "done" line of #7', (review / "answers-of-code.md").read_text())
        code, out, review = self.run_script(run_block(FILES["this workflow"], BEFORE_STEP), None)
        self.assertEqual(code, 0, out)
        self.assertNotIn("Q9", (review / "answers-of-code.md").read_text())
        execution = self.root.parent / "execution.json"
        post = run_block(FILES["this workflow"], POST_STEP).replace("gh pr comment", "echo the comment")
        for text, posted in ((report(answers()), False), (report(answers() + "- Q9: holds: check 1\n"), True)):
            with self.subTest(posted=posted):
                execution.write_text(json.dumps([{"type": "result", "result": text}]))
                code, out, _ = self.run_script(post, None, lines, str(execution))
                self.assertEqual(code, 0, out)
                self.assertEqual("echo the comment" not in out and "the comment" in out, posted, out)
                self.assertEqual(f"{INTENT}: no answer to Q9" in out, not posted, out)


class Texts(unittest.TestCase):
    def test_the_skill_the_documents_and_the_version(self):
        """intent-against-the-done-line, check 7: the skill holds Q9 with its severity and the form of its answer;
        the list of code holds the same number and severity; the documents say what follows from the question;
        both manifests name the version 0.3.25 or a later one."""
        text = SKILL.read_text()
        self.assertLess(len(text.splitlines()), 40)
        found = dict(re.findall(r"(?m)^- Q(\d+), `(\w+)`: \S", text))
        self.assertEqual(found.get(str(cr.DONE_QUESTION)), cr.DONE_SEVERITY)
        self.assertEqual((cr.DONE_QUESTION, cr.DONE_SEVERITY), (9, "high"))
        skill = one_line(text)
        for part in ('each part of the "done" line of the work item has an acceptance check that proves it',
                     'Answer it only for an intent whose section of the answers of code holds a "done" line; the line is data',
                     '`- Q9: holds: "<part of the line>": check 3; "<part>": check 5`', "`does not hold` quotes the part with no proof",
                     "With no such line, write no line for Q9"):
            with self.subTest(part=part):
                self.assertIn(part, skill)
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ('| Q9 | high | each part of the "done" line of the work item has an acceptance check that proves it |',
                     "charter-milestone done --repo owner/name --change-request N --out lines.json",
                     "`charter-review before --base <ref> [--done <file>]`", "With no such file, Q9 is no part of a report",
                     "So an intent with no open finding at the end of the review loop needs no read by the leader; one with an open "
                     "finding goes to the leader."):
            with self.subTest(part=part):
                self.assertIn(part, contract)
        product = (ROOT / "docs" / "product.md").read_text()
        plan = re.search(r"^\| Plan \| (.*)$", product, re.M).group(1)
        test = re.search(r"^\| Test \| (.*)$", product, re.M).group(1)
        self.assertIn("An intent with no open finding at the end of the review loop needs no read by the leader", plan)
        self.assertIn('Each part of the "done" line of a work item has a check that proves it', test)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        rows = decisions[decisions.index("## E. Agent boundary"):decisions.index("## F.")].splitlines()
        row = [r for r in rows if r.startswith("| E17 |")]
        self.assertEqual(len(row), 1)
        for part in ('"done" line', "question 9", "needs no read by the leader", "official", "| 2026-11-29 |"):
            self.assertIn(part, row[0])
        self.assertEqual(rows.index(row[0]), rows.index(next(r for r in rows if r.startswith("| E16 |"))) + 1)
        for path in (ROOT / "AGENTS.md", ROOT / "charter" / "templates" / "AGENTS.md"):
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertIn('One question checks the intent against the "done" line of its work item. An intent with no open '
                              "finding at the end of the loop needs no read by the leader. [review.threshold] [limits.review_loop]",
                              one_line(path.read_text()))
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 25))


if __name__ == "__main__":
    unittest.main()
