"""Tests of the record of a release: the work items of a complete milestone and the result of the tests on the main
branch, on a draft release page. Intent: record-of-a-release. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test makes a release: the reader and the command run against a stand-in for the class `GitHub`.
"""

import contextlib
import io
import json
import os
import re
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
from test_milestone import TEMPLATES, WORKFLOWS  # noqa: E402
from test_run import run_step  # noqa: E402
from test_workflows import run_block  # noqa: E402
from test_scope_of_a_release import APPROVED, LEADER_TEXT, OPEN, Host, block, closed, node, one_line  # noqa: E402

COMMIT = "c" * 40
MARK = "<!-- charter-release: milestone 4 -->"
ITEMS = ["- #10 merged by #31: A user sees the list", "- #11 merged by #36: A user opens the list"]
STARTED = LEADER_TEXT + "\n\n" + block(*ITEMS, count="2 of 2 work items are merged.", plan="#10, #11") + "\n"
DONE = [[node(10, "A user sees the list", closing=[(31, True)]), node(11, "A user opens the list", closing=[(36, True)])]]


def record(last: str, *jobs: str) -> str:
    return "\n".join([MARK, last, "", "## The work items of this release", "", *ITEMS, "", "2 of 2 work items are merged.", "",
                      "## The test of this release", "", f"The tests ran on the main branch, at the commit {COMMIT}.", "", *jobs]).rstrip() + "\n"


def data(**more: object) -> dict:
    return {cm.KEY_MILESTONE: "v1", cm.KEY_MILESTONE_NUMBER: 4, cm.KEY_ISSUES: [], cm.KEY_DESCRIPTION: STARTED,
            cm.KEY_DONE: [closed(10, "A user sees the list", [31]), closed(11, "A user opens the list", [36])], **more}


class ReleaseHost(Host):
    """The code host of the scope, with the releases of the repo and the jobs of the run 7 of a workflow."""

    def __init__(self, releases: list[dict] | None = None, jobs: list[dict] | None = None, **more: object):
        super().__init__(**more)
        self.releases, self.jobs = releases or [], jobs or []

    def get(self, path: str, optional: bool = False) -> object:
        base = path.partition("?")[0]
        if base == f"/repos/{self.REPO}/releases":
            self.asked.append(path)
            return self.releases
        if base == f"/repos/{self.REPO}/actions/runs/7/jobs":
            self.asked.append(path)
            return {"total_count": len(self.jobs), "jobs": self.jobs}
        return super().get(path, optional)


JOBS = [{"name": "milestone", "conclusion": "success", "status": "completed"},
        {"name": "test / tests", "conclusion": "success", "status": "completed"},
        {"name": "test / product", "conclusion": "success", "status": "completed"},
        {"name": "record", "conclusion": None, "status": "in_progress"}]


class Record(unittest.TestCase):
    def test_the_text_of_the_record(self):
        """record-of-a-release, check 1: the record holds the mark of the milestone, the line of each work item with
        the count line, the commit of the tests, and the result of each job; the release is ready when each job
        passed; with a job that did not pass the record names it and the release is not ready; with no result
        the release is not ready."""
        text, ready = cm.release_text(data(), [("product", "success"), ("tests", "success")], COMMIT)
        self.assertTrue(ready)
        self.assertEqual(text, record("Release: ready", "- product: success", "- tests: success"))
        text, ready = cm.release_text(data(), [("product", "failure"), ("tests", "success")], COMMIT)
        self.assertFalse(ready)
        self.assertEqual(text, record("Release: not ready: product did not pass", "- product: failure", "- tests: success"))
        text, ready = cm.release_text(data(), [("product", "cancelled"), ("tests", "in_progress")], COMMIT)
        self.assertEqual(text.splitlines()[1], "Release: not ready: product, tests did not pass")
        text, ready = cm.release_text(data(), [], COMMIT)
        self.assertFalse(ready)
        self.assertEqual(text, record("Release: not ready: the tests gave no result"))
        # A change of the plan and a work item that is closed with no merge stand in the record as in the scope.
        more = data(**{cm.KEY_DONE: [closed(10, "A user sees the list", [31]), closed(11, "A user opens the list", [36]),
                                     closed(12, "A user exports the list", reason="NOT_PLANNED")]})
        text, _ = cm.release_text(more, [("product", "success")], COMMIT)
        self.assertIn("- #12 closed as not planned, added after the start: A user exports the list\n\n2 of 3 work items are merged.\n", text)

    def test_the_results_of_the_jobs_of_the_test(self):
        """record-of-a-release, check 2: the results are the jobs of the run whose names begin with the name of the
        job that called the tests, by the name after it; a job with no conclusion has its status; a run with no
        such job gives no result."""
        host = ReleaseHost(jobs=JOBS)
        self.assertEqual(cm.test_results(Host.REPO, 7, "test", host), [("product", "success"), ("tests", "success")])
        self.assertTrue(host.asked[-1].startswith(f"/repos/{Host.REPO}/actions/runs/7/jobs?"))
        waits = ReleaseHost(jobs=[{"name": "test / product", "conclusion": None, "status": "queued"},
                                  {"name": "test / tests", "conclusion": "failure", "status": "completed"},
                                  {"name": "tester / other", "conclusion": "success", "status": "completed"}])
        self.assertEqual(cm.test_results(Host.REPO, 7, "test", waits), [("product", "queued"), ("tests", "failure")])
        self.assertEqual(cm.test_results(Host.REPO, 7, "test", ReleaseHost(jobs=JOBS[:1])), [])


class Page(unittest.TestCase):
    def test_the_draft_release_page(self):
        """record-of-a-release, check 3: with no release of the milestone, the command makes a draft, with the
        title of the milestone as its name, the title in the form of a tag, the commit, and the record; a draft
        with the mark of the milestone gets the record and the commit, and keeps its name and its tag; a
        published release with the mark is not changed; a release of another milestone is no release of this one."""
        text = record("Release: ready", "- product: success", "- tests: success")
        other = {"id": 3, "draft": True, "body": "<!-- charter-release: milestone 40 -->\nRelease: ready\n", "tag_name": "v0", "name": "v0"}
        host = ReleaseHost([other, {"id": 4, "draft": False, "body": "notes of a person", "tag_name": "v0.9", "name": "0.9"}])
        line = cm.write_release(Host.REPO, data(), text, COMMIT, host)
        self.assertEqual(line, "the draft release page of the milestone v1 is made, with the tag v1: a person publishes it")
        self.assertEqual(host.sent, [(f"/repos/{Host.REPO}/releases", {"tag_name": "v1", "target_commitish": COMMIT, "name": "v1",
                                                                       "body": text, "draft": True}, "POST")])
        draft = {"id": 9, "draft": True, "body": MARK + "\nRelease: not ready: product did not pass\n", "tag_name": "v1.0.0", "name": "The first release"}
        host = ReleaseHost([other, draft])
        line = cm.write_release(Host.REPO, data(), text, COMMIT, host)
        self.assertEqual(line, "the draft release page of the milestone v1 holds the record of today: a person publishes it")
        self.assertEqual(host.sent, [(f"/repos/{Host.REPO}/releases/9", {"body": text, "target_commitish": COMMIT}, "PATCH")])
        host = ReleaseHost([{**draft, "draft": False}])
        self.assertEqual(cm.write_release(Host.REPO, data(), text, COMMIT, host), "the release of the milestone v1 is published: nothing is written")
        self.assertEqual(host.sent, [])
        for title, tag in (("Iteration 4", "iteration-4"), ("v1.2.0", "v1.2.0"), ("  Release 2: the list!  ", "release-2-the-list"),
                           ("first_release", "first_release"), ("!!!", "release"), ("", "release")):
            with self.subTest(title=title):
                self.assertEqual(cm.tag_of(title), tag)


class Command(unittest.TestCase):
    def run_release(self, host: Host, *more: str) -> tuple[int, str]:
        printed = io.StringIO()
        with mock.patch.object(cf, "GitHub", lambda token: host), mock.patch.dict(os.environ, {cf.ENV_TOKEN: "x"}), \
                contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = cm.main([cm.CMD_RELEASE, "--repo", Host.REPO, "--milestone", "v1", "--commit", COMMIT, "--run", "7", *more])
        return code, printed.getvalue()

    def test_the_command_writes_only_for_a_complete_started_milestone(self):
        """record-of-a-release, check 4: a milestone with an open work item gets no record, and so does a milestone
        whose description holds no block of the scope; for a complete started milestone the command prints the
        record, writes nothing without `--write`, and makes the draft with it; a repo with no owner and no token
        cannot run."""
        text = record("Release: ready", "- product: success", "- tests: success")
        host = ReleaseHost(jobs=JOBS, description=STARTED, open_issues=OPEN, pages=[DONE[0][:1] + [node(11, "A user opens the list", "OPEN", None)]],
                           comments=APPROVED)
        code, out = self.run_release(host, "--write")
        self.assertEqual((code, out), (cc.PASS, "the milestone v1 holds an open work item, or no work item: no record of a release\n"))
        host = ReleaseHost(jobs=JOBS, description=LEADER_TEXT, pages=DONE)
        code, out = self.run_release(host, "--write")
        self.assertEqual((code, out), (cc.PASS, "the description of the milestone v1 holds no block of the scope: the workflow never started it, "
                                                "so it gets no record of a release\n"))
        self.assertEqual(host.sent, [])
        host = ReleaseHost(jobs=JOBS, description=STARTED, pages=DONE)
        code, out = self.run_release(host)
        self.assertEqual((code, out, host.sent), (cc.PASS, text, []))
        code, out = self.run_release(host, "--write")
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(out, text + "the draft release page of the milestone v1 is made, with the tag v1: a person publishes it\n")
        self.assertEqual([(path, sent["draft"], method) for path, sent, method in host.sent], [(f"/repos/{Host.REPO}/releases", True, "POST")])
        # Another name of the job that called the tests: no job of the run has it, so the tests gave no result.
        host = ReleaseHost(jobs=JOBS, description=STARTED, pages=DONE)
        code, out = self.run_release(host, "--job", "check")
        self.assertEqual(out.splitlines()[1], "Release: not ready: the tests gave no result")
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            self.assertEqual(cm.main([cm.CMD_RELEASE, "--repo", "r", "--milestone", "v1", "--commit", COMMIT, "--run", "7"]), cc.CANNOT_RUN)
            with mock.patch.dict(os.environ, {}, clear=True):
                self.assertEqual(cm.main([cm.CMD_RELEASE, "--repo", Host.REPO, "--milestone", "v1", "--commit", COMMIT, "--run", "7"]),
                                 cc.CANNOT_RUN)


STUB = """import os, sys
print(os.environ["LINES"])
sys.exit(int(os.environ["CODE"]))
"""


def job_text(workflow: str, name: str) -> str:
    """The text of one job of a workflow: from its line to the blank line before the next job, or to the end."""
    start = workflow.index(f"\n  {name}:\n") + 1
    return re.split(r"\n\n  (?! )", workflow[start:], 1)[0] + "\n"


class Workflow(unittest.TestCase):
    def test_the_two_jobs_of_a_release(self):
        """record-of-a-release, check 5: in the workflow `milestone` and in its template, the job that decides gives
        the line `complete` of the scope as its output; the job `test` calls the workflow `tests` of the repo,
        only for a complete milestone, with the read of the contents and no more; the job `record` runs after
        both, also after a failed test, holds the write of the contents and three reads and no more, starts no
        agent and no workflow, and runs the command `release` with the commit and the run; the workflow `tests`
        and its template can be called."""
        for name in ("this workflow", "the template"):
            folder = WORKFLOWS if name == "this workflow" else TEMPLATES
            text = (folder / "milestone.yml").read_text()
            with self.subTest(file=name):
                decides = job_text(text, "milestone")
                self.assertIn("    outputs:\n      complete: ${{ steps.scope.outputs.complete }}\n", decides)
                self.assertIn("      - name: Write the scope of the release\n        id: scope\n", decides)
                self.assertIn("""grep -x 'complete=true' "$RUNNER_TEMP/scope.txt" >> "$GITHUB_OUTPUT" || echo "complete=false" >> "$GITHUB_OUTPUT\"""", decides)
                test = job_text(text, "test")
                self.assertEqual([line.strip() for line in test.splitlines() if not line.strip().startswith("#")],
                                 ["test:", "name: test", "needs: milestone",
                                  "if: needs.milestone.outputs.complete == 'true' && github.ref_name == github.event.repository.default_branch",
                                  "permissions:", "contents: read", "uses: ./.github/workflows/tests.yml"])
                made = job_text(text, "record")
                self.assertIn("    needs: [milestone, test]\n", made)
                self.assertIn("    if: always() && needs.milestone.outputs.complete == 'true' && "
                              "github.ref_name == github.event.repository.default_branch && "
                              "(needs.test.result == 'success' || needs.test.result == 'failure')\n", made)
                permissions = made[made.index("    permissions:\n"):made.index("    env:\n")]
                self.assertEqual([line.split("#")[0].strip() for line in permissions.splitlines()[1:]],
                                 ["contents: write", "issues: read", "pull-requests: read", "actions: read"])
                self.assertEqual(re.findall(r"^      - name: (.*)$", made, re.M)[::2], ["Take the main branch", "Write the record of the release"])
                self.assertIn("          persist-credentials: false\n", made)
                self.assertIn('charter_milestone.py" release --repo "$GITHUB_REPOSITORY" --milestone "$MILESTONE" \\\n'
                              '            --commit "$GITHUB_SHA" --run "$GITHUB_RUN_ID" --job test --write\n', made)
                for word in ("claude", "gh workflow run", "CHARTER_RUN_TOKEN", "CHARTER_MERGE_TOKEN", "git push", "git tag", "%Y"):
                    self.assertNotIn(word, made)
                # The write of the contents stands in the job of the record, and in no other place.
                self.assertEqual(text.count("contents: write"), 1)
            tests = (folder / "tests.yml").read_text()
            with self.subTest(file=name, workflow="tests"):
                self.assertIn("on:\n  pull_request:\n  workflow_call:\n", tests)
                self.assertIn("permissions:\n  contents: read\n", tests)
                self.assertNotIn("secrets.", tests)


    def test_the_step_of_the_scope_gives_the_output_and_fails_with_the_script(self):
        """record-of-a-release, check 5: the step that writes the scope gives `complete=true` as its output only when
        the script printed that line, else `complete=false`; when the script fails, the step fails, and the output
        of the script is in the log; a run of another branch than the main branch starts no test and no record."""
        for name in ("this workflow", "the template"):
            text = ((WORKFLOWS if name == "this workflow" else TEMPLATES) / "milestone.yml").read_text()
            script = run_block(text, "Write the scope of the release")
            for case, lines, code, expected in (("complete", "- #10 merged by #31: A user sees the list\ncomplete=true", 0, (0, "complete=true\n")),
                                                ("not complete", "- #11 started: A user opens the list\ncomplete=false", 0, (0, "complete=false\n")),
                                                ("a title with the line in it", "- #11 started: complete=true\ncomplete=false", 0, (0, "complete=false\n")),
                                                ("the script fails", "cannot run: the code host gave no answer", 2, (2, ""))):
                with self.subTest(file=name, case=case), tempfile.TemporaryDirectory() as temp:
                    folder = Path(temp)
                    (folder / "scripts").mkdir()
                    (folder / "scripts" / "charter_milestone.py").write_text(STUB)
                    (folder / "bin").mkdir()
                    env = {"MILESTONE": "v1", "BY_HAND": "true", "GITHUB_REPOSITORY": "o/r", "RUNNER_TEMP": temp, "CHARTER_SCRIPTS": str(folder / "scripts"),
                           "GITHUB_OUTPUT": str(folder / "output"), "LINES": lines, "CODE": str(code)}
                    done, out = run_step(script, folder, env, folder / "bin")
                    output = (folder / "output").read_text() if (folder / "output").exists() else ""
                    self.assertEqual((done, output), expected, out)
                    self.assertIn(lines.splitlines()[0], out)
            for job in ("test", "record"):
                with self.subTest(file=name, job=job):
                    job_if = re.search(r"^    if: (.*)$", job_text(text, job), re.M).group(1)
                    self.assertIn("github.ref_name == github.event.repository.default_branch", job_if)


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """record-of-a-release, check 6: the contract document names the command, the record and its mark, the two
        jobs, the one job with the write of the contents, and that a person publishes the draft; the product
        document says where the record is; the decisions hold the row E25; both manifests name one version,
        0.3.47 or later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ("`charter-milestone release --repo owner/name --milestone NAME --commit SHA --run ID`", "`<!-- charter-release: milestone <number> -->`",
                     "`Release: ready`", "`Release: not ready: <names> did not pass`", "`contents: write`", "A person publishes the draft", "The first line of the text, the mark, must stay",
                     "The factory makes no tag", "`workflow_call`", "Needs the version 0.3.47"):
            with self.subTest(file="contract.md", part=part):
                self.assertIn(part, contract)
        product = one_line((ROOT / "docs" / "product.md").read_text())
        self.assertIn("the record of the release on a draft release page", product)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        row = [line for line in decisions.splitlines() if line.startswith("| E25 |")]
        self.assertEqual(len(row), 1)
        for part in ("draft release page", "write access to the contents", "publishes", "2026-12-03"):
            with self.subTest(file="decisions.md", part=part):
                self.assertIn(part, row[0])
        versions = [json.loads((ROOT / part / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for part in ("charter", "charter-practices")]
        self.assertEqual(len(set(versions)), 1, versions)
        self.assertGreaterEqual(tuple(int(n) for n in versions[0].split(".")), (0, 3, 47))


if __name__ == "__main__":
    unittest.main()
