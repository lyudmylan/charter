"""Tests of the scope of a release: the state of each work item of a started milestone, and the block of the
description of the milestone that holds it. Intent: scope-of-a-release. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host: the
reader and the command run against a stand-in for the class `GitHub`.
"""

import contextlib
import io
import json
import os
import re
import sys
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
from test_milestone import BOT, PERSON, TEMPLATES, WORKFLOWS, approval, approved, issue, milestone, start  # noqa: E402

LEADER_TEXT = "Goal: a user sees the list.\n\nAcceptance check: the list shows three items."


def one_line(text: str) -> str:
    return " ".join(text.split())


def closed(number: int, title: str, merged_by: list[int] | None = None, reason: str = "COMPLETED",
           labels: list[str] | None = None) -> dict:
    return {cm.KEY_NUMBER: number, cm.KEY_TITLE: title, cm.KEY_LABELS: labels or [], cm.KEY_REASON: reason,
            cm.KEY_MERGED_BY: merged_by or []}


def block(*items: str, count: str, plan: str) -> str:
    return "\n".join([cm.SCOPE_OPEN, cm.SCOPE_TITLE, "", count, "", *items, "", f"Plan at the start: {plan}", cm.SCOPE_CLOSE])


class Scope(unittest.TestCase):
    def test_each_work_item_has_its_state(self):
        """scope-of-a-release, check 1: each work item of the milestone has one line with its state: merged and by
        which change request, closed as not planned, closed with no merged change request, started, why it waits,
        not approved, and a title that changed; an issue with the label `epic` has no line; the count line names
        the merged ones of all; the release is complete only when no work item is open."""
        data = milestone(
            issue(13, "A user sorts the list", [approval("A user sorts the list"), start()]),
            approved(14, "A user filters the list", blocked_by=[(13, "open")]),
            approved(15, "A user saves the list"),
            issue(16, "A user prints the list"),
            issue(17, "A user shares the list", [approval("A user sends the list")]),
            issue(18, "The epic of the list", labels=["epic"]),
            **{cm.KEY_DONE: [closed(10, "A user sees the list", [31]), closed(11, "A user opens the list", [32, 35]),
                             closed(12, "A user exports the list", reason="NOT_PLANNED"), closed(9, "A user counts the list"),
                             closed(8, "The older epic", [30], labels=["Epic"])]})
        lines, text, complete = cm.scope(data)
        self.assertEqual(lines, [
            "- #9 closed with no merged change request: A user counts the list",
            "- #10 merged by #31: A user sees the list",
            "- #11 merged by #32, #35: A user opens the list",
            "- #12 closed as not planned: A user exports the list",
            "- #13 started: A user sorts the list",
            "- #14 waits for #13: A user filters the list",
            "- #15 waits for #13: A user saves the list",
            "- #16 not approved: A user prints the list",
            "- #17 title changed after the approval: A user shares the list",
            "2 of 9 work items are merged.",
            "complete=false",
        ])
        self.assertFalse(complete)
        self.assertEqual(text, block(*lines[:9], count="2 of 9 work items are merged.", plan="#9, #10, #11, #12, #13, #14, #15, #16, #17"))
        # A work item that can start, with none started: the decision of the workflow starts it, not this command.
        lines, _, _ = cm.scope(milestone(approved(15, "A user saves the list"), approved(16, "A user prints the list")))
        self.assertEqual(lines[:2], ["- #15 can start: A user saves the list", "- #16 waits for #15: A user prints the list"])
        # No open work item: complete. A milestone with no work item is not complete.
        lines, text, complete = cm.scope(milestone(**{cm.KEY_DONE: [closed(10, "A user sees the list", [31]),
                                                                    closed(12, "A user exports the list", reason="NOT_PLANNED")]}),
                                         "2026-12-03T14:00+00:00")
        self.assertTrue(complete)
        self.assertEqual(lines[-2:], ["1 of 2 work items are merged.", "complete=true"])
        self.assertIn("\n1 of 2 work items are merged. State of 2026-12-03T14:00+00:00.\n", text)
        lines, text, complete = cm.scope(milestone())
        self.assertFalse(complete)
        self.assertEqual(lines, ["0 of 0 work items are merged.", "complete=false"])
        self.assertIn("Plan at the start: no work item", text)

    def test_a_change_of_the_plan_shows(self):
        """scope-of-a-release, check 2: with the plan at the start in the block of the description, a work item that
        is not of the plan shows as added after the start, and one of the plan that is no longer in the milestone
        shows as left, with the milestone that holds it now; the line of the plan stays as it was written; with
        no block, no work item shows as added or as left."""
        old = LEADER_TEXT + "\n\n" + block("- #10 started: A user sees the list", count="0 of 3 work items are merged.", plan="#7, #10, #11")
        data = milestone(approved(11, "A user opens the list"), issue(12, "A user exports the list"),
                         **{cm.KEY_DESCRIPTION: old, cm.KEY_DONE: [closed(10, "A user sees the list", [31]), closed(13, "A user sorts the list", [33])],
                            cm.KEY_LEFT: [{cm.KEY_NUMBER: 7, cm.KEY_TITLE: "A user counts the list", cm.KEY_MILESTONE: "v2"},
                                          {cm.KEY_NUMBER: 99, cm.KEY_TITLE: "no issue of the plan", cm.KEY_MILESTONE: None}]})
        lines, text, complete = cm.scope(data)
        self.assertEqual(lines, [
            "- #10 merged by #31: A user sees the list",
            "- #11 can start: A user opens the list",
            "- #12 not approved, added after the start: A user exports the list",
            "- #13 merged by #33, added after the start: A user sorts the list",
            "- #7 left the milestone after the start, now in the milestone v2: A user counts the list",
            "2 of 4 work items are merged.",
            "complete=false",
        ])
        self.assertIn("\nPlan at the start: #7, #10, #11\n", text)
        self.assertEqual(cm.plan_of(old), [7, 10, 11])
        data[cm.KEY_LEFT] = [{cm.KEY_NUMBER: 7, cm.KEY_TITLE: "A user counts the list", cm.KEY_MILESTONE: None}]
        self.assertIn("- #7 left the milestone after the start: A user counts the list", cm.scope(data)[0])
        # No block: the plan is the work items of now.
        data[cm.KEY_DESCRIPTION] = LEADER_TEXT
        lines, text, _ = cm.scope(data)
        self.assertFalse([line for line in lines if "after the start" in line])
        self.assertIn("\nPlan at the start: #10, #11, #12, #13\n", text)
        for description in ("", LEADER_TEXT, cm.SCOPE_OPEN + "\nPlan at the start: #1\n", cm.SCOPE_CLOSE + "\nPlan at the start: #1\n" + cm.SCOPE_OPEN,
                            cm.SCOPE_OPEN + "\nno line of the plan\n" + cm.SCOPE_CLOSE):
            with self.subTest(description=description):
                self.assertIsNone(cm.plan_of(description))


class Block(unittest.TestCase):
    def test_the_text_of_the_leader_stays(self):
        """scope-of-a-release, check 3: the first block goes after the text of the description, and a later block
        takes the place of the block that the description holds; no character outside the block changes, also
        for a text that the leader wrote after the block; a description with no text holds the block alone."""
        first = block("- #10 started: A user sees the list", count="0 of 1 work items are merged.", plan="#10")
        second = block("- #10 merged by #31: A user sees the list", count="1 of 1 work items are merged.", plan="#10")
        written = cm.with_scope(LEADER_TEXT + "\n", first)
        self.assertEqual(written, LEADER_TEXT + "\n\n" + first + "\n")
        self.assertEqual(cm.with_scope(written, second), LEADER_TEXT + "\n\n" + second + "\n")
        after = written + "\nA note of the leader after the block.\n"
        self.assertEqual(cm.with_scope(after, second), LEADER_TEXT + "\n\n" + second + "\n\nA note of the leader after the block.\n")
        self.assertEqual(cm.with_scope("", first), first + "\n")
        self.assertEqual(cm.scope_block(after), first)
        self.assertIsNone(cm.scope_block(LEADER_TEXT))


class Host:
    """The code host as data: the milestone `v1` with its description, its open issues, the pages of its issues
    in the GraphQL form, and the issues outside the milestone."""
    REPO = "o/r"

    def __init__(self, description: str = LEADER_TEXT, open_issues: list[dict] | None = None, pages: list[list[dict]] | None = None,
                 comments: dict[int, list[dict]] | None = None, others: dict[int, dict] | None = None):
        self.description, self.open_issues, self.pages_of = description, open_issues or [], pages or [[]]
        self.comments, self.others = comments or {}, others or {}
        self.asked: list[str] = []
        self.queries: list[dict] = []
        self.sent: list[tuple[str, dict, str]] = []

    def get(self, path: str, optional: bool = False) -> object:
        self.asked.append(path)
        base = path.partition("?")[0]
        if base == f"/repos/{self.REPO}/milestones":
            return [{"title": "v0", "number": 1, "description": "another one"}, {"title": "v1", "number": 4, "description": self.description}]
        if base == f"/repos/{self.REPO}/issues":
            return self.open_issues
        found = re.fullmatch(rf"/repos/{self.REPO}/issues/(\d+)/(comments|dependencies/blocked_by)", base)
        if found:
            return self.comments.get(int(found.group(1)), []) if found.group(2) == "comments" else []
        found = re.fullmatch(rf"/repos/{self.REPO}/issues/(\d+)", base)
        if found and optional:
            return self.others.get(int(found.group(1)))
        raise AssertionError(f"not expected: {path}")

    def graphql(self, query: str, variables: dict) -> dict:
        self.queries.append(variables)
        index = 0 if variables["after"] is None else int(variables["after"])
        last = index == len(self.pages_of) - 1
        return {"repository": {"milestone": {"issues": {"nodes": self.pages_of[index],
                                                        "pageInfo": {"hasNextPage": not last, "endCursor": None if last else str(index + 1)}}}}}

    def send(self, path: str, data: dict, method: str) -> object:
        self.sent.append((path, data, method))
        return {}


def node(number: int, title: str, state: str = "CLOSED", reason: str | None = "COMPLETED", closing: list[tuple[int, bool]] | None = None,
         labels: list[str] | None = None) -> dict:
    return {"number": number, "title": title, "state": state, "stateReason": reason,
            "labels": {"nodes": [{"name": name} for name in labels or []]},
            "closedByPullRequestsReferences": {"nodes": [{"number": n, "merged": merged} for n, merged in closing or []]}}


OPEN = [{"number": 11, "title": "A user opens the list", "labels": [], "state": "open"}]
APPROVED = {11: [{"user": {"login": BOT}, "body": cm.APPROVAL.format(account=PERSON, date="2026-12-01", title="A user opens the list")}]}


class Reader(unittest.TestCase):
    def test_the_reader_gives_the_closed_work_items(self):
        """scope-of-a-release, check 4: the reader gives the open issues as the command `collect` does, each closed
        issue of each page with the reason of its close and the merged change requests that closed it, the
        description of the milestone, and each issue of the plan that is no longer in the milestone, with the
        milestone that holds it now; a change request that closed an issue and is not merged does not count."""
        old = LEADER_TEXT + "\n\n" + block(count="0 of 3 work items are merged.", plan="#7, #10, #11, #6")
        host = Host(old, OPEN, [[node(10, "A user sees the list", closing=[(31, True), (29, False)]), node(11, "A user opens the list", "OPEN", None)],
                                [node(12, "A user exports the list", reason="NOT_PLANNED", closing=[(34, False)], labels=["later"])]],
                    APPROVED, {7: {"number": 7, "title": "A user counts the list", "milestone": {"title": "v2", "number": 5}}})
        data = cm.read_scope(Host.REPO, "v1", host)
        self.assertEqual([i[cm.KEY_NUMBER] for i in data[cm.KEY_ISSUES]], [11])
        self.assertEqual(data[cm.KEY_DONE], [closed(10, "A user sees the list", [31]),
                                             closed(12, "A user exports the list", reason="NOT_PLANNED", labels=["later"])])
        self.assertEqual((data[cm.KEY_MILESTONE_NUMBER], data[cm.KEY_DESCRIPTION]), (4, old))
        self.assertEqual(data[cm.KEY_LEFT], [{cm.KEY_NUMBER: 6, cm.KEY_TITLE: "", cm.KEY_MILESTONE: None},
                                             {cm.KEY_NUMBER: 7, cm.KEY_TITLE: "A user counts the list", cm.KEY_MILESTONE: "v2"}])
        self.assertEqual(host.queries, [{"owner": "o", "name": "r", "number": 4, "after": None},
                                        {"owner": "o", "name": "r", "number": 4, "after": "1"}])
        self.assertEqual(host.sent, [])
        with self.assertRaises(cc.CannotRun):
            cm.read_scope(Host.REPO, "no such milestone", host)
        # An answer of the GraphQL API with errors cannot run, and the message names the query, not another part.
        github = cf.GitHub("x")
        for answer in ({"errors": [{"message": "no field"}]}, {"data": None}, []):
            with self.subTest(answer=answer), mock.patch.object(cf.GitHub, "_request", lambda self, url, data=None, **more: answer):
                with self.assertRaises(cc.CannotRun) as raised:
                    github.graphql(cm.GRAPHQL_SCOPE, {})
                self.assertIn("GitHub answered errors for a query of the GraphQL API", str(raised.exception))
        with mock.patch.object(cf.GitHub, "_request", lambda self, url, data=None, **more: {"data": {"repository": None}}):
            self.assertEqual(github.graphql(cm.GRAPHQL_SCOPE, {}), {"repository": None})


class Command(unittest.TestCase):
    def run_scope(self, host: Host, *more: str) -> tuple[int, str]:
        printed = io.StringIO()
        with mock.patch.object(cf, "GitHub", lambda token: host), mock.patch.dict(os.environ, {cf.ENV_TOKEN: "x"}), \
                contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = cm.main([cm.CMD_SCOPE, "--repo", Host.REPO, "--milestone", "v1", *more])
        return code, printed.getvalue()

    def test_the_command_prints_and_writes(self):
        """scope-of-a-release, check 5: the command prints the lines and writes nothing without `--write`; with
        `--write` and no block in the description it writes nothing and says so; with `--start` too it writes the
        first block after the text of the leader; a block whose lines are the lines of today is not written
        again, also at another time; a new state is written into the place of the block."""
        pages = [[node(10, "A user sees the list", closing=[(31, True)]), node(11, "A user opens the list", "OPEN", None)]]
        lines = ["- #10 merged by #31: A user sees the list", "- #11 can start: A user opens the list",
                 "1 of 2 work items are merged.", "complete=false"]
        host = Host(LEADER_TEXT, OPEN, pages, APPROVED)
        code, out = self.run_scope(host)
        self.assertEqual((code, out.splitlines()), (cc.PASS, lines))
        self.assertEqual(host.sent, [])
        code, out = self.run_scope(host, "--write", "--time", "2026-12-03T14:00+00:00")
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(out.splitlines()[-1], "the description of the milestone v1 holds no block of the scope: nothing is written; "
                                               "the start of the milestone writes the first one")
        self.assertEqual(host.sent, [])
        code, out = self.run_scope(host, "--write", "--start", "--time", "2026-12-03T14:00+00:00")
        self.assertEqual(code, cc.PASS, out)
        first = block(*lines[:2], count="1 of 2 work items are merged. State of 2026-12-03T14:00+00:00.", plan="#10, #11")
        self.assertEqual(host.sent, [(f"/repos/{Host.REPO}/milestones/4", {"description": LEADER_TEXT + "\n\n" + first + "\n"}, "PATCH")])
        self.assertEqual(out.splitlines()[-1], "the scope of the release is written to the description of the milestone v1")
        # The same state at a later time: no second write.
        same = Host(host.sent[0][1]["description"], OPEN, pages, APPROVED)
        code, out = self.run_scope(same, "--write", "--time", "2026-12-03T15:30+00:00")
        self.assertEqual((code, same.sent), (cc.PASS, []))
        self.assertEqual(out.splitlines()[-1], "the description of the milestone v1 holds this scope already")
        # A new state: the work item 11 is merged, and the work item 12 came after the start.
        later = Host(host.sent[0][1]["description"], [], [[node(10, "A user sees the list", closing=[(31, True)]),
                                                           node(11, "A user opens the list", closing=[(36, True)]),
                                                           node(12, "A user exports the list", closing=[(37, True)])]])
        code, out = self.run_scope(later, "--write", "--time", "2026-12-04T09:00+00:00")
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(out.splitlines()[-3:-1], ["3 of 3 work items are merged.", "complete=true"])
        second = block("- #10 merged by #31: A user sees the list", "- #11 merged by #36: A user opens the list",
                       "- #12 merged by #37, added after the start: A user exports the list",
                       count="3 of 3 work items are merged. State of 2026-12-04T09:00+00:00.", plan="#10, #11")
        self.assertEqual(later.sent, [(f"/repos/{Host.REPO}/milestones/4", {"description": LEADER_TEXT + "\n\n" + second + "\n"}, "PATCH")])

    def test_the_command_needs_a_repo_a_token_and_a_milestone(self):
        """scope-of-a-release, check 5: a repo with no owner, no token, and an unknown milestone cannot run."""
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            self.assertEqual(cm.main([cm.CMD_SCOPE, "--repo", "r", "--milestone", "v1"]), cc.CANNOT_RUN)
            with mock.patch.dict(os.environ, {}, clear=True):
                self.assertEqual(cm.main([cm.CMD_SCOPE, "--repo", Host.REPO, "--milestone", "v1"]), cc.CANNOT_RUN)
        host = Host()
        with mock.patch.object(cf, "GitHub", lambda token: host), mock.patch.dict(os.environ, {cf.ENV_TOKEN: "x"}), \
                contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            self.assertEqual(cm.main([cm.CMD_SCOPE, "--repo", Host.REPO, "--milestone", "v9"]), cc.CANNOT_RUN)
        self.assertEqual(host.sent, [])


class Workflow(unittest.TestCase):
    def test_the_step_writes_the_scope(self):
        """scope-of-a-release, check 6: the job `milestone` of the workflow and of its template ends with one step
        that writes the scope: after the start of the run, also when that start failed, only for an issue in a
        milestone, with `--start` only for a start by hand, and with no percent sign, which the template reads as
        a mark. The job holds the read of the change requests and no write of the contents."""
        for name in ("this workflow", "the template"):
            text = ((WORKFLOWS if name == "this workflow" else TEMPLATES) / "milestone.yml").read_text()
            with self.subTest(file=name):
                step = text[text.index("      - name: Write the scope of the release\n"):text.index("\n  test:\n")]
                self.assertNotIn("      - name:", step[10:])
                self.assertLess(text.index("      - name: Start the run of the work item\n"), text.index("      - name: Write the scope of the release\n"))
                for part in ("        if: always() && env.MILESTONE != ''\n", "          set -o pipefail\n", "BY_HAND: ${{ github.event_name == 'workflow_dispatch' }}",
                             'if [ "$BY_HAND" = "true" ]; then FIRST=(--start); fi',
                             'charter_milestone.py" scope --repo "$GITHUB_REPOSITORY" --milestone "$MILESTONE"',
                             '--write "${FIRST[@]}" --time "$(date -u -Iminutes)" | tee "$RUNNER_TEMP/scope.txt"'):
                    self.assertIn(part, step)
                self.assertNotIn("%", step)
                self.assertNotIn("contents: write", text[:text.index("\n  test:\n")])
                # The read of the change requests: without it, a private repo gets no change request that closed an issue.
                permissions = text[text.index("permissions:\n"):text.index("\n\n", text.index("permissions:\n"))]
                self.assertEqual([line.split("#")[0].strip() for line in permissions.splitlines()[1:]],
                                 ["contents: read", "issues: write", "actions: write", "pull-requests: read"])


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """scope-of-a-release, check 7: the contract document names the command, the states, the block and its two
        markers, and the plan at the start; the product document says where the leader reads the scope; the
        decisions hold the row E24; both manifests name one version, 0.3.46 or later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ("`charter-milestone scope --repo owner/name --milestone NAME`", "`<!-- charter-scope -->`", "`<!-- /charter-scope -->`", "`pull-requests: read`",
                     "`Plan at the start:`", "added after the start", "left the milestone after the start", "`complete=true`",
                     "No character of the description outside the block changes", "Needs the version 0.3.46"):
            with self.subTest(file="contract.md", part=part):
                self.assertIn(part, contract)
        product = one_line((ROOT / "docs" / "product.md").read_text())
        self.assertIn("The description of the milestone holds the scope of the release", product)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        row = [line for line in decisions.splitlines() if line.startswith("| E24 |")]
        self.assertEqual(len(row), 1)
        for part in ("description of the milestone", "plan at the start", "2026-12-03"):
            with self.subTest(file="decisions.md", part=part):
                self.assertIn(part, row[0])
        versions = [json.loads((ROOT / part / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for part in ("charter", "charter-practices")]
        self.assertEqual(len(set(versions)), 1, versions)
        self.assertGreaterEqual(tuple(int(n) for n in versions[0].split(".")), (0, 3, 46))


if __name__ == "__main__":
    unittest.main()
