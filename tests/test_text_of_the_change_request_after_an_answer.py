"""Tests of the text of the change request after an answer of a local run (work-item-317): the agent of an answer ends
with a new summary of the whole change after one line `Summary:`, and `charter-local --answer` writes the text of the
change request again from the form `request.body` of the contract of the person and that summary, with `gh pr edit
run/<N> --body <text>`, after the check of private material. The fixture is the one of `tests/test_local_answer.py`:
a fake `gh` and a fake `docker` on the path, a stand-in agent and a stand-in reviewer, and a bare origin in a
temporary folder. No model, no network, and no code host. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import sys
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_local_answer import ATTRIBUTION, CORRECTED, ROOT, TITLE, Temp, cl, cr  # noqa: E402

SUMMARY = "The app prints a greeting, and a test checks it.\nThe test runs with the check command of the repo."
FORM_OLD = 'body = "Closes #{number}\\n\\n{summary}"'
FORM_NEW = 'body = "Closes #{number}\\n\\n## What changes\\n\\n{summary}\\n\\nWork item: {title}"'
PRIVATE = "text.private_material_patterns"


def text_of(summary: str) -> str:
    """The text that the form FORM_NEW gives for issue 7."""
    return f"Closes #7\n\n## What changes\n\n{summary}\n\nWork item: {TITLE}"


class Fixture(Temp):
    def setUp(self):
        super().setUp()
        self.set_contract(FORM_OLD, FORM_NEW)

    def written(self) -> list[str]:
        """The text of each call that writes the text of the change request."""
        return [call[4] for call in self.text_writes()]

    def edits(self) -> list[list[str]]:
        return [call for call in self.calls(self.gh_log) if call[:2] == ["pr", "edit"]]


class Text(Fixture):
    def test_an_answer_writes_the_text_from_the_form_and_the_new_summary(self):
        """work-item-317, check 1."""
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=f"{CORRECTED}\n\nSummary:\n{SUMMARY}")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        # One call of `gh` that changes only the text: no title, no other flag.
        self.assertEqual(self.edits(), [["pr", "edit", "run/7", "--body", text_of(SUMMARY)]])
        self.assertTrue(self.written()[0].startswith("Closes #7\n"))
        self.assertNotIn("--title", [a for call in self.calls(self.gh_log) for a in call])
        self.assertIn("answer: the text of the change request is written again from the form and the new summary: "
                      "https://github.com/bob/app/pull/12", result.stdout)
        # The answer lines are read as today.
        self.assertEqual(self.records()[0]["answers"], [CORRECTED])
        # The brief of the answer asks for the summary of the whole change.
        brief = self.brief_of(self.containers("developer")[0]).split(cr.ANSWER_DATA_LINE)[0]
        self.assertIn("one line `Summary:`", brief)
        self.assertIn("a new summary of the whole change", brief)
        self.assert_no_write()
        self.assert_back()

    def test_the_answer_on_the_small_points_writes_the_text_too(self):
        """work-item-317, check 2, on the rule of ready-below-the-threshold (decision E42): the answer of the
        documents, in the place of the answer on the small points, writes the text too, and its brief names the
        fault of the gate of the documents."""
        self.contract.write_text(self.contract.read_text()
                                 + '\n[documents]\ncode_paths = ["**"]\nnecessary = ["docs/notes.md"]\n')
        result = self.answer(FAKE_SEVERITIES='["low", "low"]', FAKE_ANSWERS=f"{CORRECTED}\n- **Summary:** {SUMMARY}",
                             FAKE_CHANGES='{"docs/notes.md": "The notes of the app.\\n"}')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([r["kind"] for r in self.records()], ["answer"])
        self.assertIn("closed below medium: the gate of the documents fails", result.stdout)
        self.assertEqual(self.written(), [text_of(SUMMARY)])
        brief = self.brief_of(self.containers("developer")[0]).split(cr.ANSWER_DATA_LINE)[0]
        self.assertIn(cr.DOCUMENTS_FAULT.strip(), brief)
        self.assertIn("one line `Summary:`", brief)
        for fixed in (cl.ANSWER_BRIEF, cl.SMALL_BRIEF, cl.PROTOTYPE_ANSWER_BRIEF):
            flat = " ".join(fixed.split())
            self.assertIn("end with one line `Summary:` and, under it, a new summary of the whole change as it is after "
                          "your answer, not of the answer alone", flat)
            self.assertIn("Write no sentence on your own work", flat)
        self.assert_no_write()

    def test_the_summary_passes_the_filter_of_the_run(self):
        """work-item-317, check 3."""
        kept = "The greeting has a test."
        lines = [kept, ATTRIBUTION, "Closes #9", "The text names Charter.", "Nothing is committed or pushed.",
                 "<!-- a mark -->"]
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]',
                             FAKE_ANSWERS=CORRECTED + "\nSummary:\n" + "\n".join(lines))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.written(), [text_of(kept)])
        # The same filter as at the creation.
        self.assertEqual(cl.answer_summary({"result": "Summary:\n" + "\n".join(lines)}),
                         cl.summary_of({"result": "\n".join(lines)}))
        # A summary that is empty after the filter is no new summary.
        self.assertIsNone(cl.answer_summary({"result": "Summary:\n" + "\n".join(lines[1:])}))


class NoSummary(Fixture):
    def test_no_new_summary_leaves_the_text(self):
        """work-item-317, check 4."""
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=CORRECTED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.edits(), [])
        lines = [line for line in result.stdout.splitlines() if "text of the change request" in line]
        self.assertEqual(lines, ["answer: the answer gave no new summary: the text of the change request stays as it "
                                 "is"])
        self.assertEqual(self.records()[0]["request_text"], "no summary")
        self.assertIsNone(cl.answer_summary({"result": CORRECTED}))
        self.assert_back()


class Private(Fixture):
    def test_a_text_with_private_material_is_not_written(self):
        """work-item-317, check 5."""
        domain = "@" + "example" + ".com"
        value = "owner" + domain
        with self.contract.open("a") as handle:
            handle.write(f"\n[text]\n{PRIVATE.split('.')[1]} = {json.dumps([domain])}\n")
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]',
                             FAKE_ANSWERS=f"{CORRECTED}\nSummary:\nThe app greets the {value} at its start.")
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual(self.edits(), [])
        self.assertIn("answer: the new text of the change request holds private material: the text of the change "
                      f"request: matches a pattern of {PRIVATE}", result.stdout)
        self.assertNotIn(value, result.stdout + result.stderr)
        self.assertIn("for the person: the new text of the change request holds private material, and it is not "
                      "written: a person corrects the text of the change request: 1 hits", result.stdout)
        record = self.records()[0]
        self.assertEqual((record["outcome"], record["request_text"]), ("answered", "refused"))
        # The answer itself stands: its commit is pushed.
        self.assertNotEqual(self.origin_head(), self.head)
        # A contract with no text pattern writes the text as at the creation.
        self.assertIsNone(cr.private_check(cl.cc.Effective({}, {}, [], "", {}),
                                           {"lines": [], "not_read": [], "title": "", "text": value, "commits": []}))
        self.assert_back()


class Record(Fixture):
    def test_the_record_says_if_the_text_changed(self):
        """work-item-317, check 6."""
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=f"{CORRECTED}\nSummary: {SUMMARY}")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.records()[0]["request_text"], "written")
        self.assertEqual(self.written(), [text_of(SUMMARY)])
        # A failed answer writes no text, and its record holds null.
        self.gh_log.unlink()
        for report in self.reports():
            report.unlink()
        failed = self.answer(FAKE_SEVERITIES='["high"]', FAKE_ANSWERS=f"{CORRECTED}\nSummary:\n{SUMMARY}",
                             FAKE_CHECK_CODE="1", FAKE_PR_HEAD=self.origin_head())
        self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
        newest = self.records()[-1]
        self.assertEqual((newest["outcome"], newest["request_text"]), ("failed check", None))
        self.assertEqual(self.edits(), [])
        # A record of before, with no such field, reads as before.
        folder = self.folder / "records"
        old = dict(self.records()[0])
        old.pop("request_text")
        old["answers"] = ["Dropped finding: the name: the issue names it"]
        (folder / "20200101T000000000000Z-issue-7-answer.json").write_text(json.dumps(old))
        start = types.SimpleNamespace(folder=self.folder, number=7)
        self.assertIn(old, cl.records_of(start))
        self.assertEqual(len(cl.dropped_lines(start)), 1)


class Failed(Fixture):
    def test_a_failed_write_of_the_text_leaves_the_answer(self):
        """work-item-317, check 6: a call of `gh` that fails writes no text; the push stands, and the loop goes on."""
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=f"{CORRECTED}\nSummary:\n{SUMMARY}",
                             FAKE_EDIT_CODE="1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("answer: the text of the change request is not written: ", result.stdout)
        record = self.records()[0]
        self.assertEqual((record["outcome"], record["request_text"]), ("answered", "failed"))
        self.assertNotEqual(self.origin_head(), self.head)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-317, check 7."""
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        version = versions.pop()
        self.assertGreater(tuple(int(part) for part in version.split(".")), (0, 5, 22))
        contract = (ROOT / "docs" / "contract.md").read_text()
        part = contract.split("### The answers of a local run\n", 1)[1].split("\n### ", 1)[0]
        flat = " ".join(part.split())
        for text in ("`Summary:`", "`request.body`", "`gh pr edit run/<N> --body <text>`", "the title stays",
                     "private material", "`request_text`", "`written`", "`no summary`", "`refused`",
                     "changed by hand", "the one write to the code host of an answer beside the push",
                     "(version 0.5.23)"):
            self.assertIn(text, flat)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("the text of the change request of a local run follows the answers", product)


if __name__ == "__main__":
    unittest.main()
