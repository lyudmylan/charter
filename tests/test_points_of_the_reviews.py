"""Tests of the points that the reviews of the first step left open. Intent: points-of-the-reviews.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and
no test runs an agent: the steps of the workflows run with `bash -e` and stand-ins on the path, and the reader of
the "done" lines runs against a stand-in for the class `GitHub`.
"""

import contextlib
import io
import json
import os
import shutil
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
import charter_gate as cg  # noqa: E402
import charter_milestone as cm  # noqa: E402
import charter_review as cr  # noqa: E402
import charter_run as crun  # noqa: E402
import charter_setup as cs  # noqa: E402
from test_done_line import FakeHost  # noqa: E402
from test_merge_by_tier import CODE, MERGES, PERSON_MERGES, PLANNED, Temp as TierTemp, detail, issue  # noqa: E402
from test_review import INTENT, INTENT_TEXT, Repo, answers, report  # noqa: E402
from test_run import RECORD, calls, fake, run_step  # noqa: E402
from test_workflows import GUARD_STEP, POST_STEP, TEMPLATES, WORKFLOWS, run_block, with_scripts  # noqa: E402

MARKERS = {"review-intents.yml": "<!-- charter-intent-review -->", "review-code.yml": "<!-- charter-code-review -->"}
FIRST_STEP = "Read the files that the first report did not read"
START_STEP = "Start the run of the work item"
HEAD = "1" * 40
BOT = cf.RECORD_AUTHOR
SETUP_FLAGS = ["--repo", "sample", "--source", "https://example.com/org/rules", "--source-version", "v1",
               "--leader", "alice"]
SENTENCE = "Each check proves one sentence of the goal or of the scope."
# A stand-in for `gh` that answers `gh api ... --jq <filter>` with the filter on the comments of $COMMENTS.
GH_COMMENTS = 'while [ $# -gt 0 ]; do if [ "$1" = --jq ]; then shift; exec jq -r "$1" "$COMMENTS"; fi; shift; done\nexit 1\n'


def files(name: str) -> dict[str, str]:
    return {"this workflow": (WORKFLOWS / name).read_text(), "the template": (TEMPLATES / name).read_text()}


def version(plugin: str) -> tuple[int, ...]:
    text = json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
    return tuple(int(part) for part in text.split("."))


def one_line(text: str) -> str:
    return " ".join(text.split())


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def folder(self, name: str) -> Path:
        folder = self.dir / name
        shutil.rmtree(folder, ignore_errors=True)
        (folder / "bin").mkdir(parents=True)
        (folder / "temp").mkdir()
        return folder


class Reports(Temp):
    @unittest.skipUnless(shutil.which("jq"), "jq is not on this computer; the runner of the host has it")
    def test_a_report_with_two_markers(self):
        """points-of-the-reviews, check 1: the post step of each reviewer workflow, with a result that holds the marker,
        a sentence, the marker again, and a report, posts the report from the second marker on; with one marker, from
        that marker on. A marker that the report quotes in its text does not move the start. The reviewer of the code
        cuts its first report and the report of its second read by the same rule. review-code-calls-the-script-commands,
        check 4: the steps of the reviewer of the code run with the scripts of this version, and its report holds the
        line of the files not read. review-intents-calls-the-script-commands, check 4: the step of the intent reviewer
        runs with the scripts of this version too, with a command `close` that passes, because the report holds no
        answers. the-workflows-call-the-last-commands: the step that posts of the reviewer of the code passes the head
        commit to the command `code`, so it posts no report with no line `Commit:` of the head commit under its marker;
        the step of its first read still saves that report."""
        for name, marker in MARKERS.items():
            report = f"{marker}\nCommit: {HEAD}\n\n| item | finding |\nA line that quotes {marker} in its text.\n\nHighest open severity: low"
            cases = {"two markers": (f"{marker}\nI write the report now, and it starts at {marker} below.\n{report}", report),
                     "two markers on one line": (f"{marker} The report follows. {marker}\nCommit: {HEAD}\nHighest open severity: low",
                                                 f"{marker}\nCommit: {HEAD}\nHighest open severity: low"),
                     "one marker": (f"I read the files.{report}", report),
                     "no line Commit:": (f"Text.\n{marker}\nNo commit line.\n{marker}\nHighest open severity: low",
                                         f"{marker}\nNo commit line.\n{marker}\nHighest open severity: low")}
            if name == "review-code.yml":
                line = "Highest open severity: low"
                cases = {case: (result.replace(line, "Files not read: none\n" + line), posted.replace(line, "Files not read: none\n" + line))
                         for case, (result, posted) in cases.items()}
            for where, text in files(name).items():
                step = run_block(text, POST_STEP)
                code = name == "review-code.yml"
                for case, (result, posted) in cases.items():
                    with self.subTest(file=name, where=where, case=case):
                        sent = None if code and case == "no line Commit:" else posted
                        self.assertEqual(self.post(step, result, close_passes=not code), sent)
                        if code:
                            self.assertEqual(self.post(step, result, second=True), sent)
                            self.assertEqual(self.first(run_block(text, FIRST_STEP), result), posted)

    def record(self, folder: Path, result: str) -> Path:
        path = folder / "execution.json"
        path.write_text(json.dumps([{"type": "system"}, {"type": "result", "result": result}]))
        return path

    def post(self, step: str, result: str, second: bool = False, close_passes: bool = False) -> str | None:
        """Runs the post step with a record of the reviewer and the scripts of this version; with `second`, the record
        is the one of the second read; with `close_passes`, the command `close` of the review script passes."""
        folder = self.folder("post")
        with_scripts(folder / "temp", close_passes=close_passes)
        fake(folder, "gh", 'cp "$5" "$POSTED"\n')
        record = self.record(folder, result)
        env = {"RUNNER_TEMP": str(folder / "temp"), "PR_NUMBER": "7", "EXECUTION_FILE": str(record), "POSTED": str(folder / "posted"),
               "FIRST_FILE": "" if second else str(record), "SECOND_FILE": str(record) if second else "", "HEAD_SHA": HEAD}
        code, out = run_step(step, folder, env, folder / "bin")
        self.assertEqual(code, 0, out)
        return (folder / "posted").read_text().rstrip("\n") if (folder / "posted").exists() else None

    def first(self, step: str, result: str) -> str:
        """Runs the step of the first read of the reviewer of the code and gives the first report that it saved."""
        folder = self.folder("first")
        with_scripts(folder / "temp")
        env = {"RUNNER_TEMP": str(folder / "temp"), "BASE_REF": "main", "EXECUTION_FILE": str(self.record(folder, result)),
               "GITHUB_OUTPUT": str(folder / "output")}
        code, out = run_step(step, folder, env, folder / "bin")
        self.assertEqual(code, 0, out)
        return (folder / "temp" / "review" / "first-report.md").read_text().rstrip("\n")


class DoneLines(Repo):
    def test_the_planned_intent_is_named_when_it_is_a_file(self):
        """points-of-the-reviews, check 2: the file of the "done" lines names the planned intent of an issue when that
        file is in the folder of the change, and it does not name it when the file is not there. The command takes the
        folder with --root, and the current folder without it."""
        planned = cg.planned_path_of(7)
        issue_7 = {cm.KEY_NUMBER: 7, cm.KEY_TITLE: "A user sees the list", cm.KEY_BODY: "", cm.KEY_COMMENTS: []}
        self.assertEqual(cm.done_lines([issue_7], self.root)["lines"][0][cm.KEY_INTENTS], [])
        self.write(planned, INTENT_TEXT)
        self.assertEqual(cm.done_lines([issue_7], self.root)["lines"][0][cm.KEY_INTENTS], [planned])
        # The command: FakeHost links the issues 7 and 8. The folder holds the planned intent of 7 only.
        out = self.root.parent / "lines.json"
        for argv, cwd, named in ((["--root", str(self.root)], ROOT, [planned]), ([], self.root, [planned]),
                                 ([], self.root.parent, [])):
            with self.subTest(argv=argv, cwd=str(cwd)):
                printed = io.StringIO()
                with mock.patch.object(cf, "GitHub", lambda token: FakeHost()), \
                        mock.patch.dict(os.environ, {cf.ENV_TOKEN: "x"}), contextlib.redirect_stdout(printed), \
                        contextlib.chdir(cwd):
                    code = cm.main(["done", "--repo", FakeHost.REPO, "--change-request", "20", "--out", str(out), *argv])
                self.assertEqual(code, cc.PASS, printed.getvalue())
                items = json.loads(out.read_text())["lines"]
                self.assertEqual(items[0][cm.KEY_INTENTS], ["intents/list.md", *named])
                self.assertEqual(items[1][cm.KEY_INTENTS], [])
        # The workflow runs the command in the folder of the checkout, which holds the files of the change.
        for where, text in files("review-intents.yml").items():
            with self.subTest(where=where):
                step = run_block(text, "Give the done lines to the reviewer")
                self.assertIn('python3 "$SCRIPT" done --repo "$GITHUB_REPOSITORY" --change-request "$PR_NUMBER"', step)
                self.assertNotIn("cd ", step)

    def test_the_reason_for_an_issue_in_no_milestone(self):
        """points-of-the-reviews, check 3: for an issue in no milestone, the answer of code to question 9 holds the
        reason with the words `is in no milestone`. For an issue in a milestone with no approval, and for a file of an
        older form with no key of the milestone, the reason is the one of today. The reader gives the title of the
        milestone of each linked issue."""
        self.write(INTENT, INTENT_TEXT)
        self.write("tests/test_part.py", "")
        self.commit("the change")
        line = {"issue": 8, "intents": [INTENT], "line": "A user sees the list", "approved": False, "by": None, "date": None}
        none = 'the issue #8 is in no milestone, so no leader approved its "done" line'
        today = 'the leader did not approve the "done" line of #8: the line is its title of today'
        for case, item, reason in (("no milestone", {**line, "milestone": None}, none),
                                   ("a milestone", {**line, "milestone": "v1"}, today),
                                   ("an older file", line, today)):
            with self.subTest(case=case):
                text, found = cr.closed(report(answers() + "- Q9: holds: check 1\n"), [INTENT], self.root, [item])
                self.assertEqual(found, [])
                self.assertIn(f'- Q9: unknown: "{reason}" (the answer of code)', text)
                self.assertEqual("is in no milestone" in text, case == "no milestone")
                before = cr.text_for_the_reviewer([INTENT], self.root, [item])
                self.assertEqual("is in no milestone" in before, case == "no milestone")
        host = FakeHost()
        host.ISSUES = {**FakeHost.ISSUES, 7: {**FakeHost.ISSUES[7], "milestone": {"title": "v1", "number": 3}},
                       8: {**FakeHost.ISSUES[8], "milestone": None}}
        self.assertEqual([i[cm.KEY_MILESTONE] for i in cm.linked(FakeHost.REPO, 20, host)], ["v1", None])
        self.assertEqual([i[cm.KEY_MILESTONE] for i in cm.done_lines(cm.linked(FakeHost.REPO, 20, host), self.root)["lines"]],
                         ["v1", None])


class Verdict(TierTemp):
    def test_the_line_on_the_files_not_read(self):
        """points-of-the-reviews, check 4: the verdict says `1 changed file not read` for one file, also when the
        reviewer wrote it as `./<path>` and when it wrote it two times, and `2 changed files not read` for two files.
        The count comes from the report as the collector reads it."""
        marker = MARKERS["review-code.yml"]
        for line, words in (("src/app.py", "1 changed file not read:"), ("./src/app.py", "1 changed file not read:"),
                            ("src/app.py, ./src/app.py, `src/app.py`", "1 changed file not read:"),
                            ("src/app.py, docs/product.md", "2 changed files not read:"),
                            ("./src/app.py, docs/product.md, src/app.py", "2 changed files not read:")):
            with self.subTest(line=line):
                body = f"{marker}\nCommit: {CODE[cg.FACT_HEAD_COMMIT]}\n\nFiles not read: {line}\n\nHighest open severity: low\n"
                unread = cf.code_review_unread([{"user": {"login": BOT}, "body": body}], BOT)
                code, out = self.verdict({**CODE, cg.FACT_CODE_REVIEW_UNREAD: unread})
                self.assertIn(words, out)
                self.assertNotIn("1 changed files", out)
        # The word `none` is read as the reviewer wrote it: `./none` is the path of a file.
        self.assertEqual(cg.unread_paths("none"), [])
        self.assertEqual(cg.unread_paths("./none"), ["none"])

    def test_a_branch_of_a_run_links_its_issue(self):
        """points-of-the-reviews, check 5: a change request of a branch `run/7` with no block of a run in its text,
        which does not link the open issue 7, goes to a person with the reason of the linked issue. With the link, the
        rule holds and the verdict merges."""
        reason = PERSON_MERGES + "the change request of the branch run/7 does not link the open issue #7 of its run"
        facts = {**CODE, cg.FACT_HEAD_BRANCH: "run/7", cg.FACT_LINKED_ISSUES: [issue(9)]}
        self.assertNotIn(cg.FACT_RUN, facts)
        code, out = self.verdict(facts)
        self.assertEqual(self.merge_line(out), reason)
        code, out = self.verdict({**facts, cg.FACT_LINKED_ISSUES: [issue(7, state="closed"), issue(9)]})
        self.assertEqual(self.merge_line(out), reason)
        code, out = self.verdict({**facts, cg.FACT_LINKED_ISSUES: [issue(7)]})
        self.assertTrue(self.merge_line(out).startswith(MERGES), out)
        # A branch that is no branch of a run keeps the merge.
        code, out = self.verdict({**facts, cg.FACT_HEAD_BRANCH: "work-item-7"})
        self.assertTrue(self.merge_line(out).startswith(MERGES), out)

    def test_an_intent_with_the_name_of_a_planned_one(self):
        """points-of-the-reviews, check 9: a change of a file `intents/work-item-9.md` on a branch that is no branch of
        a run is in the high tier, with a contract whose high tier holds `intents/**`: the file is no planned intent,
        so it gives the tier of its path. On the branch of its run, the same file is a planned intent."""
        e = self.effective(high='"contract.toml", "scripts/**", "intents/**"')
        path = "intents/work-item-9.md"
        planned = {**PLANNED, cg.FACT_LINKED_ISSUES: [issue(9)], cg.FACT_HEAD_BRANCH: "run/9",
                   cg.FACT_CHANGED_FILES: ["src/app.py", path],
                   cg.FACT_CHANGED_DETAILS: [detail("src/app.py"), detail(path, "added")]}
        self.assertTrue(cg.is_planned_intent(path, planned))
        self.assertEqual(cg.tier_of_change(planned, e)[0], "low")
        for branch in ("work-item-9", "feature/9", "run/9/more"):
            with self.subTest(branch=branch):
                facts = {**planned, cg.FACT_HEAD_BRANCH: branch}
                self.assertFalse(cg.is_planned_intent(path, facts))
                self.assertEqual(cg.tier_of_change(facts, e)[0], "high")


    def facts_of_a_run(self, reports: list) -> dict:
        return {**CODE, cg.FACT_RUN: PLANNED[cg.FACT_RUN], cg.FACT_CODE_REVIEW_REPORTS: reports,
                cg.FACT_CODE_REVIEW_COMMIT: CODE[cg.FACT_HEAD_COMMIT]}

    def test_the_line_on_the_small_points_not_started_at_the_limit(self):
        """points-of-the-reviews-2, check 1, on the rule of ready-below-the-threshold (decision E42): with each newest
        report below the threshold and a reviewer at the limit of rounds, the verdict prints no line on the small
        points, as no answer on the small points starts; nor with a reviewer below the limit, with reports at `none`,
        with a facts file of an older collector, or with no run."""
        code, out = self.verdict(self.facts_of_a_run(["medium", "medium", "low"]))
        self.assertNotIn("small points", out)
        self.assertIn("ready", out.splitlines()[0])
        for case, facts in {"below the limit": self.facts_of_a_run(["medium", "low"]),
                            "at none": self.facts_of_a_run(["medium", "medium", "none"]),
                            "open": self.facts_of_a_run(["low", "medium", "medium"]),
                            "an older collector": {**self.facts_of_a_run(["medium", "medium", "low"]), "small_points_answered": True},
                            "no run": {key: value for key, value in self.facts_of_a_run(["medium", "medium", "low"]).items()
                                       if key != cg.FACT_RUN}}.items():
            with self.subTest(case=case):
                self.assertNotIn("small points", self.verdict(facts)[1])

    def test_the_line_of_a_loop_names_all_reports(self):
        """points-of-the-reviews-2, check 2: a loop that started again after a report below the threshold names the
        count of all reports; a loop that holds all reports names none."""
        code, out = self.verdict(self.facts_of_a_run(["low", "low", "medium"]))
        self.assertIn("code review: round 1 of 3, 3 reports in all, highest open severity medium", out)
        code, out = self.verdict(self.facts_of_a_run(["medium", "low"]))
        self.assertIn("code review: round 2 of 3, highest open severity low", out)
        code, out = self.verdict({**CODE, cg.FACT_REVIEW_REPORTS: ["low", "low", "medium"], cg.FACT_REVIEW_COMMIT: "1" * 40,
                                  cg.FACT_REVIEW_SEVERITY: "medium"})
        self.assertIn("review loop: round 1 of 3, 3 reports in all, highest open severity medium", out)


class Workflows(Temp):
    def test_a_refused_start_is_printed_first(self):
        """points-of-the-reviews, check 7: in the workflow `milestone`, with a stand-in for `gh` that fails on the start
        of the run and on the comment, the step prints that the run did not start and ends with the exit code 1. The
        step tries the comment after the line is printed."""
        for where, text in files("milestone.yml").items():
            with self.subTest(where=where):
                folder = self.folder("refused")
                fake(folder, "gh", RECORD + 'echo "the code host refused: $1"\nexit 1\n')
                (folder / "temp" / "milestone").mkdir(parents=True)
                (folder / "temp" / "milestone" / "failed.md").write_text(cm.FAILED)
                code, out = run_step(run_block(text, START_STEP), folder, {
                    "START": "3", "GITHUB_REPOSITORY": "o/r", "CALLS": str(folder / "calls"),
                    "RUNNER_TEMP": str(folder / "temp")}, folder / "bin")
                self.assertEqual(code, 1, out)
                self.assertIn("the run of the work item #3 did not start", out)
                self.assertLess(out.index("the run of the work item #3 did not start"), out.index("the code host refused: issue"))
                self.assertEqual([call[:3] for call in calls(folder / "calls")],
                                 [["workflow", "run", "run.yml"], ["issue", "comment", "3"]])

    @unittest.skipUnless(shutil.which("jq"), "jq is not on this computer; the runner of the host has it")
    def test_a_comment_of_another_account_is_no_report(self):
        """points-of-the-reviews, check 10: the last step of each reviewer workflow, run with a stand-in for `gh` whose
        only comment with the marker is the comment of another account, ends with a failure. The same comment of the
        account of the workflow passes. the-workflows-call-the-last-commands: the step runs with the scripts of this
        version, whose command `commit` it calls."""
        for name, marker in MARKERS.items():
            for where, text in files(name).items():
                step = run_block(text, GUARD_STEP)
                for author, passes in (("alice", False), (BOT, True)):
                    with self.subTest(file=name, where=where, author=author):
                        folder = self.folder("guard")
                        with_scripts(folder / "temp")
                        fake(folder, "gh", GH_COMMENTS)
                        comments = folder / "comments.json"
                        comments.write_text(json.dumps([
                            {"user": {"login": BOT}, "body": "A comment of the workflow with no marker."},
                            {"user": {"login": author}, "body": f"{marker}\nCommit: {HEAD}\n\nHighest open severity: low\n"}]))
                        code, out = run_step(step, folder, {"BEFORE": "0", "PR_NUMBER": "7", "GITHUB_REPOSITORY": "o/r",
                                                            "HEAD_SHA": HEAD, "EXECUTION_FILE": "", "COMMENTS": str(comments),
                                                            "RUNNER_TEMP": str(folder / "temp")},
                                             folder / "bin")
                        self.assertEqual(code == 0, passes, out)
                        self.assertEqual("the reviewer posted no report" in out, not passes, out)


class Texts(Temp):
    def test_the_template_of_an_intent(self):
        """points-of-the-reviews, check 6: the intent template holds the sentence under the heading "Acceptance
        checks", before the heading "Automatic checks", and the setup step writes it. The readers of the form of an
        intent still read the template."""
        template = (TEMPLATES / "intent.md").read_text()
        self.assertIn(f"## Acceptance checks\n\n{SENTENCE}\n\n## Automatic checks\n", template)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cs.main([*SETUP_FLAGS, "--target", str(self.dir / "repo")])
        self.assertEqual(code, cc.PASS, out.getvalue())
        written = (self.dir / "repo" / cs.INTENT_TEMPLATE).read_text()
        self.assertIn(f"## Acceptance checks\n\n{SENTENCE}\n\n## Automatic checks\n", written)
        self.assertEqual(crun.missing_headings(written), [])
        self.assertEqual([number for number, _ in cr.check_blocks(written)], ["1", "2"])

    def test_the_brief_names_the_scenario(self):
        """points-of-the-reviews, check 8: the brief of the planner names the scenario of the product test."""
        brief = one_line(crun.planner_brief({"number": 7, "title": "A user sees the list", "body": ""}, "intents/work-item-7.md"))
        self.assertIn("`checks.product`", brief)
        self.assertIn("the intent names the scenario of the product test that shows the change", brief)

    def test_the_brief_names_who_runs_the_contract_checks(self):
        """points-of-the-reviews-2, check 3: the brief of the developer says that the code host runs the contract
        checks, and that the leader is not asked to confirm them."""
        brief = one_line(crun.brief({"number": 7, "title": "A user sees the list", "body": ""}, "intents/work-item-7.md"))
        self.assertIn("The code host runs the contract checks, so do not ask the leader to confirm them", brief)

    def test_the_documents_and_the_version_of_the_small_points(self):
        """points-of-the-reviews-2, check 5: the skill `tracker` says that a person adds a point as a line of the text
        of the issue; step 2 of the run has the sentence on the blocked run before the sentence on the secret; both
        manifests name one version, 0.3.40 or later."""
        tracker = one_line((ROOT / "charter-practices" / "skills" / "tracker" / "SKILL.md").read_text())
        # The skill sends no point to the issue of the small points (work-item-337, check 2): the sentence on a point
        # that a person adds to that issue went with it.
        self.assertNotIn("issue of the small points", tracker)
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        self.assertLess(contract.index("Else the run ends as blocked, with the reason on the issue."),
                        contract.index("the step reads whether the secret `CHARTER_RUN_TOKEN` has a value"))
        self.assertEqual(version("charter"), version("charter-practices"))
        self.assertGreaterEqual(version("charter"), (0, 3, 40))

    def test_the_documents_and_the_version(self):
        """points-of-the-reviews, check 11: the document holds the sentence of Q3 and the account of the default token,
        the two older files hold their corrections, the out-of-scope part of this intent names each of the two
        dropped points with its reason, and both manifests name the version 0.3.33 or a later one."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        self.assertIn("A named test may be absent while the work item has no plan", contract)
        self.assertIn("the account of the default token of a workflow, `github-actions[bot]`", contract)
        self.assertIn("A report is a comment that the account of the workflow wrote and that begins with the marker", contract)
        small = (ROOT / "intents" / "small-points-of-a-review.md").read_text()
        scope = small[small.index("## In scope"):small.index("## Out of scope")]
        self.assertIn("`README.md`", scope)
        plan = (ROOT / "plans" / "merge-by-tier.md").read_text()
        steps = one_line(plan[plan.index("## Steps"):plan.index("## Files")])
        self.assertIn("the rule that the change request of a run links the open issue of its branch", steps)
        choices = one_line(plan[plan.index("## Choices"):])
        self.assertIn("A change with no file outside `intents/` and `plans/` keeps the tier of the path of its intent", choices)
        self.assertIn("the Plan phase of a person", choices)
        intent = (ROOT / "intents" / "points-of-the-reviews.md").read_text()
        out_of_scope = one_line(intent[intent.index("## Out of scope"):intent.index("## Acceptance checks")])
        for point, reason in (("reads a file that its earlier report named as not read\" is dropped.",
                               "the workflow starts a second read of each such file in the same run"),
                              ("the line `Intent:` of its issue is dropped.",
                               "They know the planned intent by the number of the issue")):
            with self.subTest(point=point):
                self.assertIn(point, out_of_scope)
                self.assertIn(reason, out_of_scope)
        for plugin in ("charter", "charter-practices"):
            with self.subTest(plugin=plugin):
                self.assertGreaterEqual(version(plugin), (0, 3, 33))


if __name__ == "__main__":
    unittest.main()
