"""Tests of the start of a milestone. Intent: start-of-a-milestone. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host:
the reader runs against a stand-in for the class `GitHub`, and the steps of the workflow run with `bash -e`
and a fake `gh` on the path.
"""

import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_milestone as cm  # noqa: E402
import charter_setup as cs  # noqa: E402
import charter_update as cu  # noqa: E402
from test_run import RECORD, RUNS_A_FILE, calls, evaluate, fake, if_of, run_step, step_text  # noqa: E402
from test_workflows import run_block  # noqa: E402

WORKFLOWS = ROOT / ".github" / "workflows"
TEMPLATES = ROOT / "charter" / "templates"
SETUP_FLAGS = ["--repo", "sample", "--source", "https://example.com/org/rules", "--source-version", "v1",
               "--leader", "alice"]
BOT, PERSON = cf.RECORD_AUTHOR, "alice"
DECIDE_STEP, START_STEP, APPROVE_STEP = ("Decide the next work item", "Start the run of the work item",
                                         "Approve the work items of the milestone")
FETCH_STEP, OWN_STEP = "Fetch Charter at the version of the contract", "Take the scripts of Charter from the main branch"


def approval(title: str, author: str = BOT, account: str = PERSON, date: str = "2026-11-28") -> dict:
    return {cm.KEY_AUTHOR: author, cm.KEY_BODY: cm.APPROVAL.format(account=account, date=date, title=title)}


def start(author: str = BOT) -> dict:
    return {cm.KEY_AUTHOR: author, cm.KEY_BODY: cm.START}


def issue(number: int, title: str, comments: list[dict] | None = None, labels: list[str] | None = None,
          blocked_by: list[tuple[int, str]] | None = None) -> dict:
    return {cm.KEY_NUMBER: number, cm.KEY_TITLE: title, cm.KEY_LABELS: labels or [], cm.KEY_COMMENTS: comments or [],
            cm.KEY_BLOCKED_BY: [{cm.KEY_NUMBER: n, cm.KEY_STATE: s} for n, s in blocked_by or []]}


def approved(number: int, title: str, **more) -> dict:
    return issue(number, title, [approval(title)], **more)


def milestone(*issues: dict, **more) -> dict:
    return {cm.KEY_MILESTONE: "v1", cm.KEY_ISSUES: list(issues), **more}


def one_line(text: str) -> str:
    return " ".join(text.split())


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def command(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cm.main(list(argv))
        return code, out.getvalue()

    def issues_file(self, data: dict) -> Path:
        path = self.dir / "issues.json"
        path.write_text(json.dumps(data))
        return path

    def written(self, folder: Path) -> dict[int, str]:
        return {int(p.stem): p.read_text() for p in folder.glob("*.md")} if folder.is_dir() else {}


class Approval(Temp):
    def test_a_start_approves_each_title_that_has_no_approval(self):
        """start-of-a-milestone, check 1: the text of an approval holds the marker, the account, the day, and the
        title; a work item whose newest approval holds its title gets none; a changed title gets a new one."""
        data = milestone(issue(1, "A user sees the list"), approved(2, "A user sorts the list"),
                         issue(3, "A user prints the list", [approval("A user saves the list")]),
                         issue(4, "The epic of the list", labels=["epic"]))
        out = self.dir / "approvals"
        code, printed = self.command("approve", "--issues", str(self.issues_file(data)), "--by", "bob",
                                     "--date", "2026-11-29", "--out", str(out))
        self.assertEqual(code, cc.PASS, printed)
        written = self.written(out)
        self.assertEqual(sorted(written), [1, 3])
        self.assertEqual(written[1], "<!-- charter-milestone -->\nApproved by: bob\nDate: 2026-11-29\n"
                                     "Done: A user sees the list\n")
        self.assertEqual(len(written[1].splitlines()), 4)
        self.assertEqual(written[3].splitlines()[3], "Done: A user prints the list")
        self.assertEqual(printed.splitlines(), ["#1 approved: A user sees the list",
                                                "#2 has its approval: A user sorts the list",
                                                "#3 approved: A user prints the list"])
        # A started work item keeps the approval of its start, also with a new title: its run works on that line.
        running = issue(5, "A user exports the whole list", [approval("A user exports the list"), start()])
        written_now, lines = cm.approvals(milestone(running), "bob", "2026-11-29")
        self.assertEqual(written_now, {})
        self.assertEqual(lines, ["#5 is started and keeps the approval of its start: A user exports the whole list"])
        # A later start of the same day approves nothing more; a bad date cannot run.
        data[cm.KEY_ISSUES][0][cm.KEY_COMMENTS].append({cm.KEY_AUTHOR: BOT, cm.KEY_BODY: written[1]})
        data[cm.KEY_ISSUES][2][cm.KEY_COMMENTS].append({cm.KEY_AUTHOR: BOT, cm.KEY_BODY: written[3]})
        self.assertEqual(cm.approvals(data, "bob", "2026-11-29")[0], {})
        code, printed = self.command("approve", "--issues", str(self.issues_file(data)), "--by", "bob",
                                     "--date", "29.11.2026", "--out", str(out))
        self.assertEqual(code, cc.CANNOT_RUN, printed)

    def test_only_a_comment_of_the_workflow_counts(self):
        """start-of-a-milestone, check 2: a comment of another account, or one that does not begin with the
        marker, is no approval and no start."""
        title = "A user sees the list"
        late_marker = {cm.KEY_AUTHOR: BOT, cm.KEY_BODY: "A note.\n" + cm.APPROVAL.format(account=PERSON, date="2026-11-28", title=title)}
        for name, comments in (("another account", [approval(title, author=PERSON)]),
                               ("the marker later in the text", [late_marker]),
                               ("no marker", [{cm.KEY_AUTHOR: BOT, cm.KEY_BODY: f"Done: {title}\n"}])):
            with self.subTest(case=name):
                self.assertIsNone(cm.newest_approval(comments))
                data = milestone(issue(1, title, comments))
                self.assertIn(1, cm.approvals(data, PERSON, "2026-11-29")[0])
                self.assertEqual(cm.next_work_item(data)[0], None)
                self.assertIn("#1 not approved: " + title, cm.next_work_item(data)[2])
        # A start of another account, or with no marker at the start, is no start: the work item starts now.
        for name, comment in (("another account", start(author=PERSON)),
                              ("no marker at the start", {cm.KEY_AUTHOR: BOT, cm.KEY_BODY: "x\n" + cm.START})):
            with self.subTest(start=name):
                comments = [approval(title), comment]
                self.assertFalse(cm.is_started(comments))
                self.assertEqual(cm.next_work_item(milestone(issue(1, title, comments)))[0], 1)
        self.assertTrue(cm.is_started([approval(title), start()]))


class Order(Temp):
    def test_the_lowest_work_item_that_can_start_starts(self):
        """start-of-a-milestone, check 3: the lowest work item that is open, approved with its title of today,
        and blocked by no open issue starts; an issue with the label `epic` never starts."""
        data = milestone(approved(5, "A user sorts the list"), approved(3, "A user sees the list"),
                         approved(2, "The epic of the list", labels=["epic"]), issue(4, "A user saves the list"),
                         approved(1, "A user opens the list", blocked_by=[(9, "open")]),
                         approved(6, "A user prints the list", blocked_by=[(8, "closed")]))
        out = self.dir / "comments"
        code, printed = self.command("next", "--issues", str(self.issues_file(data)), "--out", str(out))
        self.assertEqual(code, cc.PASS, printed)
        lines = printed.splitlines()
        self.assertEqual(lines[-1], "start=3")
        self.assertIn("#3 starts now: A user sees the list", lines)
        self.assertIn("#5 waits for #3: A user sorts the list", lines)
        self.assertIn("#6 waits for #3: A user prints the list", lines)
        self.assertFalse(any(line.startswith("#2 ") for line in lines), "an epic is no work item")
        self.assertEqual(self.written(out), {3: "<!-- charter-milestone -->\nStarted: the run of this work item\n"})
        # With only the epic approved, nothing starts.
        self.assertIsNone(cm.next_work_item(milestone(approved(2, "The epic", labels=["Epic"])))[0])

    def test_one_work_item_at_a_time(self):
        """start-of-a-milestone, check 4: while an open work item is started, no other one starts; after it
        closes, the next one starts."""
        first = issue(2, "A user sees the list", [approval("A user sees the list"), start()])
        second = approved(3, "A user sorts the list")
        number, comments, lines = cm.next_work_item(milestone(first, second))
        self.assertIsNone(number)
        self.assertEqual(comments, {})
        self.assertEqual(lines, ["#2 started: A user sees the list", "#3 waits for #2: A user sorts the list", "start="])
        # The first closes: it is no open issue of the milestone any more, and it held an approval.
        out = self.dir / "comments"
        data = milestone(second, closed={cm.KEY_NUMBER: 2, cm.KEY_APPROVED: True})
        code, printed = self.command("next", "--issues", str(self.issues_file(data)), "--out", str(out))
        self.assertEqual(code, cc.PASS, printed)
        self.assertEqual(printed.splitlines()[-1], "start=3")
        self.assertEqual(sorted(self.written(out)), [3])
        # A closed issue with no approval starts nothing.
        number, comments, lines = cm.next_work_item(milestone(second, closed={cm.KEY_NUMBER: 7, cm.KEY_APPROVED: False}))
        self.assertIsNone(number)
        self.assertEqual(comments, {})
        self.assertEqual(lines[-1], "start=")
        # A start of the run that failed: the comment of the workflow makes it not started, and it starts again.
        failed = {cm.KEY_AUTHOR: BOT, cm.KEY_BODY: cm.FAILED}
        released = issue(2, "A user sees the list", [approval("A user sees the list"), start(), failed])
        self.assertEqual(cm.next_work_item(milestone(released, second))[0], 2)
        self.assertIsNone(cm.next_work_item(milestone(issue(2, "A user sees the list", [
            approval("A user sees the list"), start(), failed, start()]), second))[0])
        self.assertIsNone(cm.next_work_item(milestone(issue(2, "A user sees the list", [
            approval("A user sees the list"), start(), {cm.KEY_AUTHOR: PERSON, cm.KEY_BODY: cm.FAILED}]), second))[0])
        # The command writes the text of that comment for the work item that starts, and none when none starts.
        note = self.dir / "failed.md"
        self.command("next", "--issues", str(self.issues_file(milestone(first, second))), "--out", str(out), "--failed", str(note))
        self.assertFalse(note.exists())
        self.command("next", "--issues", str(self.issues_file(milestone(second))), "--out", str(out), "--failed", str(note))
        self.assertEqual(note.read_text(), "<!-- charter-milestone -->\nNot started: the start of the run failed\n"
                                           "The next decision on the milestone can start this work item again.\n")
        # A new approval after the start: the leader approved it again, and it starts again.
        again = issue(2, "A user sees the list", [approval("A user sees the list"), start(), approval("A user sees the list")])
        self.assertEqual(cm.next_work_item(milestone(again, second))[0], 2)

    def test_a_work_item_that_waits_says_why(self):
        """start-of-a-milestone, check 5: a work item that an open issue blocks waits, and the output names that
        issue; a title that changed after the approval does not start, and the output holds the text of the
        one comment."""
        blocked = approved(1, "A user sees the list", blocked_by=[(7, "open"), (8, "closed"), (9, "OPEN")])
        changed = issue(2, "A user prints the list", [approval("A user saves the list")])
        out = self.dir / "comments"
        code, printed = self.command("next", "--issues", str(self.issues_file(milestone(blocked, changed))), "--out", str(out))
        self.assertEqual(code, cc.PASS, printed)
        self.assertEqual(printed.splitlines(), ["#1 waits for #7, #9: A user sees the list",
                                                "#2 title changed after the approval: A user prints the list", "start="])
        written = self.written(out)
        self.assertEqual(sorted(written), [2])
        notice = written[2]
        self.assertTrue(notice.startswith(cm.MARKER + "\n"))
        for part in ("The title changed after the approval", "Approved title: A user saves the list",
                     "Title of today: A user prints the list", "A new start of the milestone approves"):
            self.assertIn(part, notice)
        # The notice is the newest comment of the workflow: no second one. A newer title gets a new one.
        changed[cm.KEY_COMMENTS].append({cm.KEY_AUTHOR: BOT, cm.KEY_BODY: notice})
        self.assertEqual(cm.next_work_item(milestone(changed))[1], {})
        changed[cm.KEY_TITLE] = "A user prints the whole list"
        self.assertIn("Title of today: A user prints the whole list", cm.next_work_item(milestone(changed))[1][2])


class FakeHost:
    """The code host as data: two milestones, the open issues of the second, one of them a change request,
    and the comments and the "blocked by" links of each issue."""
    REPO = "o/r"
    MILESTONES = [{"title": "v0", "number": 1}, {"title": "v1", "number": 4}]
    ISSUES = [{"number": 10, "title": "A user sees the list", "labels": [{"name": "charter-run"}], "state": "open"},
              {"number": 11, "title": "A change request", "labels": [], "pull_request": {}},
              {"number": 12, "title": "The epic", "labels": [{"name": "epic"}], "state": "open"}]
    COMMENTS = {10: [{"user": {"login": BOT}, "body": cm.START}, {"user": {"login": PERSON}, "body": "A note."}],
                12: [], 5: [{"user": {"login": BOT}, "body": cm.APPROVAL.format(account=PERSON, date="2026-11-28", title="t")}]}
    BLOCKED = {10: [{"number": 3, "state": "closed", "title": "x"}, {"number": 12, "state": "open"}]}

    def __init__(self):
        self.asked: list[str] = []

    def get(self, path: str, optional: bool = False) -> object:
        self.asked.append(path)
        base, _, query = path.partition("?")
        self.assertion(query.endswith(f"per_page={cf.PAGE_SIZE}&page=1"), path)
        if base == f"/repos/{self.REPO}/milestones":
            self.assertion("state=all" in query, path)
            return self.MILESTONES
        if base == f"/repos/{self.REPO}/issues":
            self.assertion("milestone=4&state=open" in query, path)
            return self.ISSUES
        found = re.fullmatch(rf"/repos/{self.REPO}/issues/(\d+)/(comments|dependencies/blocked_by)", base)
        self.assertion(found is not None, path)
        number = int(found.group(1))
        if found.group(2) == "comments":
            return self.COMMENTS[number]
        self.assertion(optional, path)
        return self.BLOCKED.get(number)

    @staticmethod
    def assertion(holds: bool, path: str) -> None:
        if not holds:
            raise AssertionError(f"not expected: {path}")


class Collect(Temp):
    def test_the_reader_gives_the_issues_of_a_milestone(self):
        """start-of-a-milestone, check 6: for each open issue of the milestone, its title, its labels, its
        comments with their accounts, and the issues that block it with their state."""
        host = FakeHost()
        data = cm.collect(FakeHost.REPO, "v1", host)
        self.assertEqual(data, {"milestone": "v1", "issues": [
            {"number": 10, "title": "A user sees the list", "labels": ["charter-run"],
             "comments": [{"author": BOT, "body": cm.START}, {"author": PERSON, "body": "A note."}],
             "blocked_by": [{"number": 3, "state": "closed"}, {"number": 12, "state": "open"}]},
            {"number": 12, "title": "The epic", "labels": ["epic"], "comments": [], "blocked_by": []}]})
        self.assertFalse(any("/issues/11/" in path for path in host.asked), "a change request is no issue")
        # With the closed issue: whether it holds an approval.
        self.assertEqual(cm.collect(FakeHost.REPO, "v1", FakeHost(), closed=5)["closed"], {"number": 5, "approved": True})
        self.assertEqual(cm.collect(FakeHost.REPO, "v1", FakeHost(), closed=12)["closed"], {"number": 12, "approved": False})
        # An unknown milestone is an error with a clear message and the code 2.
        with self.assertRaises(cc.CannotRun) as raised:
            cm.collect(FakeHost.REPO, "v9", FakeHost())
        self.assertIn("has no milestone with the name v9", str(raised.exception))
        out = self.dir / "issues.json"
        with mock.patch.object(cf, "GitHub", lambda token: FakeHost()), mock.patch.dict(os.environ, {cf.ENV_TOKEN: "x"}):
            code, printed = self.command("collect", "--repo", FakeHost.REPO, "--milestone", "v9", "--out", str(out))
            self.assertEqual(code, cc.CANNOT_RUN, printed)
            self.assertIn("cannot run: the repo o/r has no milestone with the name v9", printed)
            self.assertFalse(out.exists())
            code, printed = self.command("collect", "--repo", FakeHost.REPO, "--milestone", "v1", "--out", str(out))
            self.assertEqual(code, cc.PASS, printed)
            self.assertEqual([i["number"] for i in json.loads(out.read_text())["issues"]], [10, 12])


STUB = """import json, runpy, shutil, sys
args = sys.argv[1:]
with open({calls!r}, "a") as f:
    f.write(json.dumps(args) + "\\n")
if args[0] == "collect":
    shutil.copy({issues!r}, args[args.index("--out") + 1])
else:
    sys.argv = [{real!r}] + args
    runpy.run_path({real!r}, run_name="__main__")
"""


class Workflow(Temp):
    files = {"this workflow": (WORKFLOWS / "milestone.yml").read_text(),
             "the template": (TEMPLATES / "milestone.yml").read_text()}

    def decide(self, data: dict, closed: str = "", name: str = "v1") -> tuple[int, str, list[list[str]], str, list]:
        """Runs the step that decides, with a stand-in for `collect` that gives `data`, the real `next`, and a
        fake `gh` that records its calls. Returns the code, the output, the calls of `gh`, the outputs of the
        step, and the calls of the script."""
        folder = self.dir / f"case-{len(list(self.dir.iterdir()))}"
        scripts = folder / "scripts"
        scripts.mkdir(parents=True)
        (folder / "issues.json").write_text(json.dumps(data))
        (scripts / "charter_milestone.py").write_text(STUB.format(
            calls=str(folder / "script-calls"), issues=str(folder / "issues.json"),
            real=str(ROOT / "charter" / "scripts" / "charter_milestone.py")))
        fake(folder, "gh", RECORD)
        (folder / "temp").mkdir()
        env = {"MILESTONE": name, "CLOSED_ISSUE": closed, "GITHUB_REPOSITORY": "o/r", "RUNNER_TEMP": str(folder / "temp"),
               "CHARTER_SCRIPTS": str(scripts), "GITHUB_OUTPUT": str(folder / "output"), "CALLS": str(folder / "gh-calls")}
        code, out = run_step(run_block(self.files["this workflow"], DECIDE_STEP), folder, env, folder / "bin")
        output = (folder / "output").read_text() if (folder / "output").exists() else ""
        script_calls = [json.loads(line) for line in (folder / "script-calls").read_text().splitlines()] \
            if (folder / "script-calls").exists() else []
        return code, out, calls(folder / "gh-calls"), output, script_calls

    def test_the_triggers_the_stop_switch_and_the_start_of_a_run(self):
        """start-of-a-milestone, check 7: a start by hand with the name of a milestone, and the close of an
        issue; the stop switch; one group, so two decisions do not run at one time; the start of the workflow
        `run` with the number of the issue; no step runs a file of a branch."""
        for name, text in self.files.items():
            with self.subTest(file=name):
                self.assertIn("on:\n  workflow_dispatch:\n    inputs:\n      milestone:\n", text)
                self.assertRegex(text, r"      milestone:\n        description: .*\n        required: true\n")
                self.assertIn("  issues:\n    types: [closed]\n", text)
                self.assertNotIn("pull_request", text)
                self.assertIn("permissions:\n  contents: read\n  issues: write\n  actions: write", text)
                self.assertIn("concurrency:\n  group: charter-milestone\n  cancel-in-progress: false\n", text)
                self.assertEqual(text.count("concurrency:"), 1)
                # The job that decides, and the job of the record of a release (record-of-a-release).
                self.assertEqual(re.findall(r"(?m)^    runs-on: (.+)$", text), ["ubuntu-24.04", "ubuntu-24.04"])
                job_if = re.search(r"^    if: (.*)$", text, re.M).group(1)
                for context, runs in (({"github.event_name": "workflow_dispatch"}, True),
                                      ({"github.event_name": "issues"}, True),
                                      ({"vars.CHARTER_RUNS": "on", "github.event_name": "issues"}, True),
                                      ({"vars.CHARTER_RUNS": "off", "github.event_name": "workflow_dispatch"}, False),
                                      ({"vars.CHARTER_RUNS": "off", "github.event_name": "issues"}, False)):
                    with self.subTest(context=context):
                        self.assertEqual(evaluate(job_if, context), runs, job_if)
                # The checkout of the main branch only, with no credential, and no value of the event in a script.
                # One checkout in each of the two jobs that run a script (record-of-a-release added the second).
                self.assertEqual(text.count("uses: actions/checkout@"), 2)
                self.assertIn("        with:\n          ref: ${{ github.event.repository.default_branch }}\n"
                              "          persist-credentials: false\n", text)
                self.assertEqual(re.findall(r"(?m)^\s+ref: (.*)$", text), ["${{ github.event.repository.default_branch }}"] * 2)
                steps = re.findall(r"^      - name: (.*)$", text, re.M)
                for step in steps:
                    # The last step of a job ends where the next job begins: a blank line, then a line of the jobs.
                    block = re.split(r"\n\n  (?! )", step_text(text, step), 1)[0]
                    script = block.split("        run: |\n", 1)[1] if "        run: |\n" in block else ""
                    self.assertNotIn("${{", script, step)
                    self.assertIsNone(RUNS_A_FILE.search(script), step)
                    if "gh " in script:
                        self.assertIn("GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}", block, step)
                self.assertIn("MILESTONE: ${{ inputs.milestone || github.event.issue.milestone.title }}", text)
                self.assertEqual(if_of(step_text(text, APPROVE_STEP)), "github.event_name == 'workflow_dispatch'")
                self.assertIn('--by "$GITHUB_ACTOR"', run_block(text, APPROVE_STEP))
                start_if = if_of(step_text(text, START_STEP))
                self.assertFalse(evaluate(start_if, {"steps.next.outputs.start": ""}))
                self.assertTrue(evaluate(start_if, {"steps.next.outputs.start": "3"}))
        # The template and the workflow of this repo differ only in the place of the scripts of Charter.
        fetch = ("      - name: Fetch Charter at the version of the contract\n"
                 "        run: |\n"
                 "          VERSION=$(python3 -c 'import tomllib; print(tomllib.load(open(\"charter.toml\", \"rb\"))[\"charter\"][\"version\"])')\n"
                 "          git clone --quiet --depth 1 --branch \"charter--v$VERSION\" %{charter_address} \"$RUNNER_TEMP/charter\"\n")
        own = ("      - name: Take the scripts of Charter from the main branch\n"
               "        run: |\n"
               "          git worktree add --quiet --detach \"$RUNNER_TEMP/charter\" HEAD\n")
        header = ("# The scripts come from Charter, fetched at the version that the contract names.\n",
                  "# The scripts come from the main branch, in a git worktree outside the folder of the checkout.\n")
        expected = self.files["the template"]
        # The step of the scripts stands in the job that decides and in the job of the record of a release.
        for old, new, count in ((fetch, own, 2), (*header, 1)):
            self.assertEqual(expected.count(old), count, old)
            expected = expected.replace(old, new)
        self.assertEqual(self.files["this workflow"], expected)
        # The step that starts the run: the workflow `run` with the number of the issue.
        folder = self.dir / "start"
        fake(folder, "gh", RECORD)
        code, out = run_step(run_block(self.files["the template"], START_STEP), self.dir, {
            "START": "3", "GITHUB_REPOSITORY": "o/r", "CALLS": str(folder / "calls")}, folder / "bin")
        self.assertEqual(code, 0, out)
        self.assertEqual(calls(folder / "calls"), [["workflow", "run", "run.yml", "--repo", "o/r", "-f", "issue=3"]])
        # A start that the code host refuses: the comment of the failed start goes on the issue, and the step fails.
        folder = self.dir / "refused"
        fake(folder, "gh", RECORD + 'if [ "$1" = workflow ]; then exit 1; fi\n')
        (folder / "temp" / "milestone").mkdir(parents=True)
        (folder / "temp" / "milestone" / "failed.md").write_text(cm.FAILED)
        for name, text in self.files.items():
            with self.subTest(file=name):
                (folder / "calls").unlink(missing_ok=True)
                code, out = run_step(run_block(text, START_STEP), self.dir, {
                    "START": "3", "GITHUB_REPOSITORY": "o/r", "CALLS": str(folder / "calls"),
                    "RUNNER_TEMP": str(folder / "temp")}, folder / "bin")
                self.assertEqual(code, 1, out)
                self.assertIn("the run of the work item #3 did not start", out)
                self.assertEqual(calls(folder / "calls"), [
                    ["workflow", "run", "run.yml", "--repo", "o/r", "-f", "issue=3"],
                    ["issue", "comment", "3", "--repo", "o/r", "--body-file", str(folder / "temp" / "milestone" / "failed.md")]])
        # The step that decides: it posts the start comment and gives the number to the next step.
        data = milestone(approved(3, "A user sees the list"), approved(4, "A user sorts the list"))
        code, out, gh, output, script = self.decide(data)
        self.assertEqual(code, 0, out)
        self.assertIn("#3 starts now: A user sees the list", out)
        self.assertEqual(output, "start=3\n")
        self.assertEqual([call[:4] for call in gh], [["issue", "comment", "3", "--repo"]])
        self.assertEqual([call[0] for call in script], ["collect", "next"])
        self.assertNotIn("--closed", script[0])
        self.assertIn("--failed", script[1])
        # After the close of an issue that holds no approval: nothing starts, and no comment.
        code, out, gh, output, script = self.decide(milestone(*data[cm.KEY_ISSUES], closed={cm.KEY_NUMBER: 9, cm.KEY_APPROVED: False}),
                                                    closed="9")
        self.assertEqual(code, 0, out)
        self.assertEqual((output, gh), ("start=\n", []))
        self.assertEqual(script[0][script[0].index("--closed") + 1], "9")
        # No milestone: the job ends with success, and a line says so.
        code, out, gh, output, script = self.decide(data, closed="9", name="")
        self.assertEqual(code, 0, out)
        self.assertIn("in no milestone", out)
        self.assertEqual((output, gh, script), ("", [], []))


class Setup(Temp):
    def test_the_setup_writes_the_workflow_of_a_milestone(self):
        """start-of-a-milestone, check 8: the setup writes the workflow, and the update of a repo carries it."""
        self.assertEqual(cs.WRITTEN["milestone.yml"], ".github/workflows/milestone.yml")
        self.assertEqual(cu.GENERATED["milestone.yml"], ".github/workflows/milestone.yml")
        repo = self.dir / "repo"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cs.main([*SETUP_FLAGS, "--target", str(repo)]), cc.PASS)
        path = repo / cs.WORKFLOWS / "milestone.yml"
        expected = (TEMPLATES / "milestone.yml").read_text().replace("%{charter_address}", cs.CHARTER_ADDRESS)
        self.assertEqual(path.read_text(), expected)
        self.assertNotIn("%{", path.read_text())
        # A repo of a version before the workflow: the update writes it.
        old = self.dir / "old-templates"
        shutil.copytree(cs.TEMPLATES, old)
        (old / "milestone.yml").unlink()
        path.unlink()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cu.main(["--target", str(repo), "--old-templates", str(old)])
        self.assertEqual(code, cc.PASS, out.getvalue())
        self.assertIn("written: .github/workflows/milestone.yml\n", out.getvalue())
        self.assertEqual(path.read_text(), expected)


class Texts(unittest.TestCase):
    def test_the_skill_and_the_documents_hold_the_start_of_a_milestone(self):
        """start-of-a-milestone, check 9: the skill `tracker` holds the form of a milestone, and the documents
        hold the approval and the start."""
        skill_text = (ROOT / "charter-practices" / "skills" / "tracker" / "SKILL.md").read_text()
        self.assertLess(len(skill_text.splitlines()), 40)
        skill = one_line(skill_text)
        for part in ("it is the plan", 'Its title is its "done" line: one sentence that says what a user can do when the '
                     "work item is finished", "The leader approves and starts it with the workflow `milestone`"):
            self.assertIn(part, skill)
        contract = (ROOT / "docs" / "contract.md").read_text()
        section = one_line(contract[contract.index("## The start of a milestone\n"):contract.index("## On the code host\n")])
        for part in (cm.MARKER, "Approved by: <the account>", "Date: <the day>", "Done: <the title>", cm.STARTED_LINE,
                     "the lowest number starts", "no other one starts", "holds the milestone", '"blocked by"',
                     "`CHARTER_RUNS`", "`off`", "charter-milestone collect", "charter-milestone approve",
                     "charter-milestone next", "the account of the workflow wrote it and it begins with the marker"):
            self.assertIn(part, section)
        product = (ROOT / "docs" / "product.md").read_text()
        plan = re.search(r"^\| Plan \| (.*)$", product, re.M).group(1)
        self.assertIn("The leader approves and starts a milestone with one action", plan)
        build = re.search(r"^\| Build \| (.*)$", product, re.M).group(1)
        self.assertIn("The start of a milestone starts runs", build)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        for group, end, words in (("## C. Control", "## D.", ('"done" line', "`milestone`", "No file holds the plan")),
                                  ("## E. Agent boundary", "## F.", ("third way to start a run", "E11"))):
            rows = decisions[decisions.index(group):decisions.index(end)].splitlines()
            found = [row for row in rows if all(word in row for word in words)]
            self.assertEqual(len(found), 1, words)
            self.assertTrue(found[0].rstrip().endswith("| 2026-11-29 |"), found[0])
            # The new row came last in its group; planner-writes-the-intent adds the row E16 after it,
            # intent-against-the-done-line the row E17, small-points-of-a-review the row E18, files-not-read
            # the row E19, merge-by-tier the row E20, reviewer-reads-each-file the row E21,
            # small-point-on-a-planned-intent the row E22, reviewer-judges-tests-and-drops the row E23,
            # scope-of-a-release the row E24, record-of-a-release the row E25, and
            # answer-to-the-gate-of-the-documents the row E26, removed-test-file the row E27, and
            # answer-at-the-limit the row E28, second-try-of-the-intent-reviewer the row E29, and
            # model-of-each-role the row E30, person-points-stop-the-factory the row E31, and
            # move-of-charter-needs-no-intent the row E32, private-material-in-each-change the row E33,
            # review-code-calls-the-script-commands the row E34, review-intents-calls-the-script-commands the row E35,
            # work-item-253 the row E36, work-item-246 the row E37, run-calls-the-script-commands the row E38,
            # one-function-for-each-shared-rule the row E39, the-workflows-call-the-last-commands the row E40, and
            # work-item-329 the row E41.
            later = [row for row in rows if row.startswith("| ")]
            self.assertIn(found[0], later[-27:], "the new row is the last of its group, or before E16 to E41")
        for path in (ROOT / "AGENTS.md", ROOT / "charter" / "templates" / "AGENTS.md"):
            with self.subTest(file=str(path.relative_to(ROOT))):
                text = one_line(path.read_text())
                self.assertIn('The title of each issue is its "done" line', text)
                self.assertIn("The leader approves and starts a milestone with one start of the workflow `milestone`", text)

    def test_the_command_and_the_version(self):
        """start-of-a-milestone, check 10: the command `charter-milestone` is a command of the plugin, `README.md`
        names it, and both manifests name the version 0.3.23 or a later one."""
        command = ROOT / "charter" / "bin" / "charter-milestone"
        self.assertTrue(command.is_file() and command.stat().st_mode & 0o111)
        self.assertIn("scripts/charter_milestone.py", command.read_text())
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        self.assertIn("`charter-review`, and `charter-milestone`", contract)
        readme = (ROOT / "README.md").read_text()
        self.assertIn("`charter-review`, `charter-milestone` |", readme)
        self.assertIn("`collect` of `charter/scripts/charter_milestone.py`", readme)
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 23))


if __name__ == "__main__":
    unittest.main()
