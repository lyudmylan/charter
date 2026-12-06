"""Tests of the sentence of the briefs on a changed file that the plan does not name. Intent: plan-names-each-changed-file.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test starts an agent.
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_run as cr  # noqa: E402
from test_small_points import comment, one_line, report  # noqa: E402
from test_run import run_cli  # noqa: E402
from test_merge_by_tier import Temp  # noqa: E402

RULE = ("add that file to the plan `plans/work-item-7.md`: the reviewer of the code gives a finding for a changed file "
        "that the plan does not name")


class Brief(Temp):
    def brief(self, *flags: str, reports: bool = True) -> str:
        issue, comments, out = self.dir / "issue.json", self.dir / "comments.json", self.dir / "brief.md"
        issue.write_text(json.dumps({"number": 7, "title": "A user sees the list", "body": "Goal.\n", "state": "OPEN"}))
        comments.write_text(json.dumps([comment(report(cf.CODE_REVIEW_MARKER, "low"))]))
        more = ("--reports", str(comments), "--threshold", "medium") if reports else ()
        code, printed = run_cli("brief", "--issue", str(issue), "--intent", "intents/work-item-7.md", *more, "--out", str(out), *flags)
        self.assertEqual(code, cc.PASS, printed)
        return out.read_text()

    def test_each_brief_of_the_developer_names_the_rule(self):
        """plan-names-each-changed-file, check 1: the brief of a first run, the brief of an answer, and the brief
        of the answer on the small points say that a changed file that the plan does not name goes into the plan,
        with the path of the plan, one time, and before the line that marks the data."""
        for name, text, line in (("a first run", self.brief(reports=False), cr.DATA_LINE),
                                 ("an answer", self.brief(), cr.ANSWER_DATA_LINE),
                                 ("an answer after the planner", self.brief("--corrected"), cr.ANSWER_DATA_LINE),
                                 ("the small points", self.brief("--small"), cr.ANSWER_DATA_LINE),
                                 ("the small points with the fault of the documents", self.brief("--small", "--documents"), cr.ANSWER_DATA_LINE)):
            with self.subTest(brief=name):
                fixed = one_line(text[:text.index(line)])
                self.assertEqual(fixed.count(RULE), 1, fixed)
                self.assertNotIn("{", fixed.replace("${{", ""))

    def test_the_brief_of_the_planner_holds_no_such_sentence(self):
        """plan-names-each-changed-file, check 1: the planner writes the intent and no plan, so its brief holds no
        such sentence."""
        issue, out = self.dir / "issue.json", self.dir / "brief.md"
        issue.write_text(json.dumps({"number": 7, "title": "A user sees the list", "body": "Goal.\n", "state": "OPEN"}))
        settings = self.dir / "settings.json"
        settings.write_text("{}")
        code, printed = run_cli("brief", "--role", "planner", "--issue", str(issue), "--intent", "intents/work-item-7.md",
                                "--root", str(ROOT), "--settings", str(settings), "--out", str(out))
        self.assertEqual(code, cc.PASS, printed)
        self.assertNotIn("the plan does not name", one_line(out.read_text()))


class Texts(unittest.TestCase):
    def test_the_document_and_the_version(self):
        """plan-names-each-changed-file, check 2: the contract document says the rule in the steps of a run and in
        the steps of an answer; both manifests name one version, 0.3.50 or later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ("adds each changed file that the plan does not name to the plan (the brief says so since the version 0.3.50)",
                     "A correction that changes a file that the plan does not name adds that file to the plan"):
            with self.subTest(part=part):
                self.assertIn(part, contract)
        versions = [json.loads((ROOT / part / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for part in ("charter", "charter-practices")]
        self.assertEqual(len(set(versions)), 1, versions)
        self.assertGreaterEqual(tuple(int(n) for n in versions[0].split(".")), (0, 3, 50))


if __name__ == "__main__":
    unittest.main()
