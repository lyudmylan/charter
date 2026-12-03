"""Tests of three faults that the first runs of an adopter with the merge by the verdict showed: the record of
an earlier commit, a moved point in the issue that the change request closes, and a corrected finding with the
line of a dropped one. Intent: faults-with-the-merge-by-the-verdict. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host
and no test runs an agent: the commands run against a stand-in for the class `GitHub`.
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
import charter_gate as cg  # noqa: E402
import charter_milestone as cm  # noqa: E402
import charter_run as cr  # noqa: E402
from test_run import Temp, run_cli  # noqa: E402

REPO = "o/r"
HEAD, OLDER = "a" * 40, "b" * 40
BOT = cf.RECORD_AUTHOR
SENTENCE = ("A finding that the planner corrected in the intent has its answer: write no line for it. Do not write "
            "`Dropped finding:` for it")


def one_line(text: str) -> str:
    return " ".join(text.split())


def record_of(commit: object) -> dict:
    facts = {cg.FACT_CHANGE_REQUEST: 8, cg.FACT_CHECKS: {"tests": "pass"}, cg.FACT_HEAD_COMMIT: commit}
    if commit is None:
        del facts[cg.FACT_HEAD_COMMIT]
    return cg.build_record(facts, "ready", "s v1", ["a reason"], {cg.JSON_KEY_TIER: "low", cg.JSON_KEY_APPROVER: "agent"},
                           "v", "2026-12-02T19:28:22+00:00")


class RecordHost:
    """The code host as data: the change request 8 with its head commit, and its comments."""

    def __init__(self, head: str, comments: list[dict]):
        self.head, self.comments = head, comments
        self.asked: list[str] = []
        self.sent: list[tuple[str, dict, str]] = []

    def get(self, path: str, optional: bool = False) -> object:
        self.asked.append(path)
        if path == f"/repos/{REPO}/pulls/8":
            return {cf.PR_NUMBER: 8, cf.PR_HEAD: {cf.HEAD_SHA: self.head}}
        raise AssertionError(f"not expected: {path}")

    def pages(self, path: str) -> list:
        self.asked.append(path)
        if path == f"/repos/{REPO}/issues/8/comments":
            return self.comments
        raise AssertionError(f"not expected: {path}")

    def send(self, path: str, data: dict, method: str) -> object:
        self.sent.append((path, data, method))
        return {}


class Record(Temp):
    def put(self, host: RecordHost, record: dict) -> tuple[int, str]:
        path = self.dir / "record.json"
        path.write_text(json.dumps(record))
        printed = io.StringIO()
        with mock.patch.object(cf, "GitHub", lambda token: host), mock.patch.dict(os.environ, {cf.ENV_TOKEN: "x"}), \
                contextlib.redirect_stdout(printed):
            code = cf.main(["record", "--repo", REPO, "--pr", "8", "--file", str(path)])
        return code, printed.getvalue()

    def test_the_record_names_its_commit(self):
        """faults-with-the-merge-by-the-verdict, check 1: the record holds the commit of the facts under
        `head_commit`, `null` when the facts name none, and the comment shows the commit in a row."""
        record = record_of(HEAD)
        self.assertEqual(record[cg.FACT_HEAD_COMMIT], HEAD)
        body = cf.comment_body(record)
        self.assertIn(f"| Commit | {HEAD} |", body)
        self.assertEqual(cf.record_from_comment(body), record)
        none = record_of(None)
        self.assertIn(cg.FACT_HEAD_COMMIT, none)
        self.assertIsNone(none[cg.FACT_HEAD_COMMIT])
        self.assertNotIn("| Commit |", cf.comment_body(none))

    def test_a_record_of_an_earlier_commit_is_not_written(self):
        """faults-with-the-merge-by-the-verdict, check 2: the command `record` writes no record whose commit is not
        the head commit of the change request: it changes no comment, makes none, prints the two commits, and ends
        with success. The record of the head commit stays."""
        old = {cf.COMMENT_ID: 5, cf.COMMENT_USER: {cf.USER_LOGIN: BOT}, cf.COMMENT_BODY: cf.comment_body(record_of(HEAD))}
        for case, comments in (("a record of the head stands", [old]), ("no record yet", [])):
            with self.subTest(case=case):
                host = RecordHost(HEAD, comments)
                code, out = self.put(host, {**record_of(OLDER), cg.JSON_KEY_VERDICT: "not ready"})
                self.assertEqual(code, cc.PASS, out)
                self.assertEqual(host.sent, [])
                self.assertIn("record not written on change request 8", out)
                self.assertIn(f"the record is of the commit {OLDER}, and the head commit is {HEAD}", out)
                self.assertIn("The record of the head commit stays", out)

    def test_a_record_of_the_head_commit_is_written(self):
        """faults-with-the-merge-by-the-verdict, check 3: a record of the head commit takes the place of the record
        that stands, also when the two commits differ only in the case of their letters; with no record yet the
        command makes the comment. A record that names no commit, from an earlier gate, is written as before, and
        the command does not ask for the change request."""
        old = {cf.COMMENT_ID: 5, cf.COMMENT_USER: {cf.USER_LOGIN: BOT}, cf.COMMENT_BODY: cf.comment_body(record_of(OLDER))}
        record = record_of(HEAD)
        host = RecordHost(HEAD.upper(), [old])
        code, out = self.put(host, record)
        self.assertEqual((code, out), (cc.PASS, "record updated on change request 8\n"))
        self.assertEqual(host.sent, [(f"/repos/{REPO}/issues/comments/5", {cf.COMMENT_BODY: cf.comment_body(record)}, "PATCH")])
        host = RecordHost(HEAD, [])
        code, out = self.put(host, record)
        self.assertEqual((code, out), (cc.PASS, "record created on change request 8\n"))
        self.assertEqual(host.sent, [(f"/repos/{REPO}/issues/8/comments", {cf.COMMENT_BODY: cf.comment_body(record)}, "POST")])
        for case, earlier in (("no key", {k: v for k, v in record.items() if k != cg.FACT_HEAD_COMMIT}),
                              ("no value", {**record, cg.FACT_HEAD_COMMIT: None})):
            with self.subTest(case=case):
                host = RecordHost(OLDER, [old])
                code, out = self.put(host, earlier)
                self.assertEqual((code, out), (cc.PASS, "record updated on change request 8\n"))
                self.assertNotIn(f"/repos/{REPO}/pulls/8", host.asked)
        # An answer of the code host that names no head commit: the record is written, as before.
        host = RecordHost("", [old])
        code, out = self.put(host, record)
        self.assertEqual((code, out), (cc.PASS, "record updated on change request 8\n"))


class IssueHost:
    """The code host as data: the issue 76 is the issue of the small points of the milestone 3, and a run builds it."""

    def __init__(self, listed: list[dict]):
        self.listed = listed
        self.sent: list[tuple[str, dict, str]] = []

    def get(self, path: str, optional: bool = False) -> object:
        base, _, query = path.partition("?")
        if base == f"/repos/{REPO}/issues/76":
            return {"number": 76, "title": cm.SMALL_TITLE, "milestone": {"number": 3, "title": "v1"}}
        if base == f"/repos/{REPO}/issues":
            assert re.search(r"milestone=3&state=open&", query), query
            return self.listed
        raise AssertionError(f"not expected: {path}")

    def send(self, path: str, data: dict, method: str) -> object:
        self.sent.append((path, data, method))
        return {"number": 90}


class Moved(Temp):
    def small(self, host: IssueHost) -> tuple[int, str]:
        path = self.dir / "points.txt"
        path.write_text("the write to the channel can block\n")
        printed = io.StringIO()
        with mock.patch.object(cf, "GitHub", lambda token: host), mock.patch.dict(os.environ, {cf.ENV_TOKEN: "x"}), \
                contextlib.redirect_stdout(printed):
            code = cm.main(["small", "--repo", REPO, "--issue", "76", "--change-request", "85", "--points", str(path)])
        return code, printed.getvalue()

    def test_a_moved_point_does_not_go_into_the_issue_of_the_run(self):
        """faults-with-the-merge-by-the-verdict, check 4: when the run builds the issue of the small points, a
        moved point does not go into that issue, which its change request closes. With no other open issue of the
        title the command makes one in the milestone; with another one the point goes there."""
        own = {"number": 76, "title": cm.SMALL_TITLE, "body": "## The points\n\n- [ ] #70: `an old point`\n"}
        lines = cm.point_lines(85, ["the write to the channel can block"])
        host = IssueHost([own, {"number": 12, "title": "Other"}])
        code, out = self.small(host)
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(host.sent, [(f"/repos/{REPO}/issues",
                                      {"title": cm.SMALL_TITLE, "body": cm.small_issue_text(lines), "milestone": 3}, "POST")])
        self.assertIn("#90 made", out)
        other = {"number": 80, "title": cm.SMALL_TITLE, "body": "A text.\n"}
        host = IssueHost([own, other])
        code, out = self.small(host)
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(host.sent, [(f"/repos/{REPO}/issues/80", {"body": cm.with_points("A text.\n", lines)}, "PATCH")])
        self.assertIn("#80: 1 new lines", out)


class Brief(Temp):
    def test_the_developer_writes_no_line_for_a_finding_that_the_planner_corrected(self):
        """faults-with-the-merge-by-the-verdict, check 5: the brief of the developer of an answer, after an answer of
        the planner, says that a finding that the planner corrected gets no line, and no line of a dropped finding.
        The brief of an answer with no answer of the planner does not say it."""
        comments = self.dir / "comments.json"
        report = f"{cf.REVIEW_MARKER}\nCommit: {HEAD}\n\n- a finding\n\nHighest open severity: medium\n"
        comments.write_text(json.dumps([{cf.COMMENT_BODY: report, cf.COMMENT_USER: {cf.USER_LOGIN: BOT}}]))
        issue = self.dir / "issue.json"
        issue.write_text(json.dumps({"number": 7, "title": "A user sees the list", "body": "The list.\n", "state": "OPEN"}))
        out = self.dir / "brief.md"
        base = ["brief", "--issue", str(issue), "--intent", "intents/work-item-7.md", "--reports", str(comments),
                "--threshold", "medium", "--out", str(out)]
        code, printed = run_cli(*base, "--corrected")
        self.assertEqual(code, cc.PASS, printed)
        text = out.read_text()
        fixed = one_line(text[:text.index(cr.ANSWER_DATA_LINE)])
        self.assertIn(SENTENCE, fixed)
        self.assertIn("the reviewer of the code judges the reason of each one before the merge", fixed)
        self.assertLess(fixed.index(SENTENCE), fixed.index("1. Read `AGENTS.md`"))
        code, printed = run_cli(*base)
        self.assertEqual(code, cc.PASS, printed)
        text = out.read_text()
        self.assertNotIn("the planner corrected", one_line(text[:text.index(cr.ANSWER_DATA_LINE)]))


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """faults-with-the-merge-by-the-verdict, check 6: the contract document says the three rules and names the
        field `head_commit`, the product document says what the record describes, and both manifests name one
        version, 0.3.44 or later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ("the command `record` writes no record whose commit is not the head commit of the change request",
                     "A record that names no commit, from an earlier version of the gate, is written as before",
                     "and so is a record when the answer of the code host names no head commit",
                     "| `head_commit` | The commit of the change request that the record describes",
                     "The issue of the run itself is never the place",
                     "the developer writes no line for a finding that the planner corrected"):
            with self.subTest(part=part):
                self.assertIn(part, contract)
        product = one_line((ROOT / "docs" / "product.md").read_text())
        self.assertIn("a late run of the verdict for an earlier commit does not write over it", product)
        versions = [json.loads((ROOT / part / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for part in ("charter", "charter-practices")]
        self.assertEqual(len(set(versions)), 1, versions)
        self.assertGreaterEqual(tuple(int(n) for n in versions[0].split(".")), (0, 3, 44))


if __name__ == "__main__":
    unittest.main()
