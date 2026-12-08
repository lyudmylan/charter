"""Tests of the paths closed to a read in the brief of a planner. Intent: small-points-of-the-workflows.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and
no test runs an agent: the settings come from the contract checker on a contract in a temporary folder. The tests
of the two lines of the workflow `review-intents` are in `tests/test_second_try_of_the_intent_reviewer.py`.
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
import charter_run as cr  # noqa: E402
import test_boundary  # noqa: E402
from test_boundary import DEFAULT_NO_READ, DEFAULT_NO_WRITE, boundary  # noqa: E402
from test_closed_paths import FIRST_SENTENCE, ISSUE, helpers_of, one_line, shown  # noqa: E402
from test_planner import INTENT  # noqa: E402
from test_run import run_cli  # noqa: E402

READ_SENTENCE = ("A run with no person cannot read a file under the paths below. Plan no file under them: a run can "
                 "write a new file there, and no later run can read it back to correct it.")


class Planner(helpers_of(test_boundary.Settings)):
    def file(self, data: object) -> Path:
        path = self.dir / "settings.json"
        path.write_text(json.dumps(data))
        return path

    def test_the_paths_closed_to_a_read_are_the_patterns_of_the_contract(self):
        """small-points-of-the-workflows, check 4: from settings that the contract checker built, the reader gives
        each pattern of `boundary.no_read`, in its order and in the form of the contract. A rule of an edit and a
        rule of a read outside the folder give nothing; settings with no such rule give an empty list."""
        settings = self.settings(boundary(DEFAULT_NO_WRITE, DEFAULT_NO_READ))
        self.assertEqual(cr.unread_paths(self.file(settings), self.dir), DEFAULT_NO_READ)
        self.assertEqual(cr.closed_paths(self.file(settings), self.dir), DEFAULT_NO_WRITE)
        self.assertEqual(cr.unread_paths(self.file(self.settings(boundary(DEFAULT_NO_WRITE))), self.dir), [])
        base = self.dir.as_posix()
        rules = [cc.RULE_READ.format(path=f"{base}/.env.*"), cc.RULE_EDIT.format(path=f"{base}/docs/**"),
                 cc.RULE_READ.format(path="/elsewhere/.env"), cc.RULE_READ.format(path=f"{base}/")]
        self.assertEqual(cr.unread_paths(self.file({cc.SET_PERMISSIONS: {cc.SET_DENY: rules}}), self.dir), [".env.*"])

    def test_the_brief_names_the_paths_closed_to_a_read(self):
        """small-points-of-the-workflows, check 5: with paths closed to a read, the brief of the planner names each
        one after the sentence of the scope, after the paths closed to a write, and above the line that marks the
        issue as data. With none, the brief holds no such sentence. The command `brief` gives the part with
        `--settings` and `--root`, also for settings that close no path to a write."""
        brief = cr.planner_brief(ISSUE, INTENT, None, DEFAULT_NO_WRITE, DEFAULT_NO_READ)
        fixed = brief[:brief.index(cr.DATA_LINE)]
        self.assertIn(READ_SENTENCE, one_line(fixed))
        self.assertIn(shown(DEFAULT_NO_READ), fixed)
        self.assertLess(fixed.index(FIRST_SENTENCE), fixed.index("A run with no person cannot read"))
        for none in (None, []):
            self.assertNotIn("cannot read a file", cr.planner_brief(ISSUE, INTENT, None, DEFAULT_NO_WRITE, none))
        self.assertEqual(cr.planner_brief(ISSUE, INTENT, None, DEFAULT_NO_WRITE, []),
                         cr.planner_brief(ISSUE, INTENT, None, DEFAULT_NO_WRITE))
        issue = self.dir / "issue.json"
        issue.write_text(json.dumps({**ISSUE, "state": "OPEN"}))
        out = self.dir / "brief.md"
        for no_write, no_read in ((DEFAULT_NO_WRITE, DEFAULT_NO_READ), ([], [".env.*"]), (DEFAULT_NO_WRITE, [])):
            with self.subTest(no_write=no_write, no_read=no_read):
                self.file(self.settings(boundary(no_write, no_read)))
                code, printed = run_cli("brief", "--role", "planner", "--issue", str(issue), "--intent", INTENT,
                                        "--root", str(self.dir), "--settings", str(self.dir / "settings.json"),
                                        "--out", str(out))
                self.assertEqual((code, printed), (cc.PASS, "planner=true\n"))
                text = out.read_text()
                fixed = text[:text.index(cr.DATA_LINE)]
                if no_read:
                    self.assertIn(READ_SENTENCE, one_line(fixed))
                    self.assertIn(shown(no_read), fixed)
                else:
                    self.assertNotIn("cannot read a file", text)
                self.assertEqual(FIRST_SENTENCE in fixed, bool(no_write))


class Texts(unittest.TestCase):
    def test_the_document_and_the_version(self):
        """small-points-of-the-workflows, check 6: the contract document says the two new lines of the workflow and
        the paths closed to a read in the brief of the planner, and both manifests name one version, 0.3.57 or
        later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for words in ("When `close` ends with another code than 0 or 1, the step of the first try prints that code "
                      "(version 0.3.57).",
                      "When a second try started and left no record, the step that posts says that the second try left no "
                      "record (version 0.3.57).",
                      "The brief also names the paths that the settings close to a read, as the contract gives them in "
                      "`boundary.no_read`, and says that the planner plans no file under them",
                      "(version 0.3.57). With no such path, the brief holds no such part."):
            with self.subTest(words=words[:40]):
                self.assertIn(words, contract)
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 3, 57))


if __name__ == "__main__":
    unittest.main()
