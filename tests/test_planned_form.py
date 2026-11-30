"""Tests of the form of the intent of a planner. Intent: form-of-a-planned-intent.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and
no test runs an agent: the command `planned` runs on a folder of a test, as in `tests/test_planner.py`.
"""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_run as cr  # noqa: E402
import test_first_runs  # noqa: E402
import test_intents  # noqa: E402
import test_planner  # noqa: E402
from test_planner import GOOD, INTENT  # noqa: E402

TEMPLATE = (ROOT / "charter" / "templates" / "intent.md").read_text()
HEADINGS = ["## Goal", "## In scope", "## Out of scope", "## Acceptance checks", "## Automatic checks", "## Manual checks"]
# The intent of the run of this repo that stopped: the checks stand under "Acceptance checks" alone.
STOPPED = GOOD.replace("## Automatic checks\n\n", "").replace("\n## Manual checks\n\nNone.\n", "")


def helpers_of(base: type) -> type:
    """The class with its helpers and without its tests, so that no test of another file runs a second time here."""
    return type(f"{base.__name__}Helpers", (base,), {name: None for name in dir(base) if name.startswith("test")})


def version(plugin: str) -> tuple[int, ...]:
    text = json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
    return tuple(int(part) for part in text.split("."))


def one_line(text: str) -> str:
    return " ".join(text.split())


class Form(helpers_of(test_planner.Planned)):
    def test_an_intent_that_lacks_a_heading_stops_the_run(self):
        """form-of-a-planned-intent, check 1: the command `planned`, on a file of the planner with the checks under
        "Acceptance checks" alone, ends as blocked, and the reason names the two headings that the file lacks. No
        intent reaches its path. For each heading of the template, a file without it ends as blocked with the name
        of that heading. A file with each heading is taken."""
        self.assertEqual(cr.missing_headings(STOPPED), ["## Automatic checks", "## Manual checks"])
        root = self.repo()
        self.plan(root, STOPPED)
        code, out = self.planned(root)
        self.assertEqual(code, cc.FAIL, out)
        self.assertIn("the intent of the planner has no line `## Automatic checks`, `## Manual checks`", out)
        self.assertFalse((root / INTENT).exists())
        for heading in HEADINGS:
            with self.subTest(heading=heading):
                root = self.repo()
                self.plan(root, GOOD.replace(heading + "\n", heading.replace("## ", "## The part: ") + "\n"))
                code, out = self.planned(root)
                self.assertEqual(code, cc.FAIL, out)
                self.assertTrue(out.strip().endswith(f"the intent of the planner has no line `{heading}`"), out)
                self.assertFalse((root / INTENT).exists())
        root = self.repo()
        self.plan(root, GOOD)
        code, out = self.planned(root)
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual((root / INTENT).read_text(), GOOD)

    def test_the_headings_are_the_ones_of_the_template(self):
        """form-of-a-planned-intent, check 2: the headings that the script asks for are the headings of the intent
        template, in its order, and a heading counts only on a line of its own. The test of the intent files of
        this repo finds no fault of form in an intent that the script takes."""
        self.assertEqual(list(cr.FORM_HEADINGS), HEADINGS)
        self.assertEqual(re.findall(r"^## .*$", TEMPLATE, re.M), HEADINGS)
        self.assertEqual(cr.missing_headings(TEMPLATE), [])
        self.assertEqual(cr.missing_headings(GOOD), [])
        self.assertEqual(cr.missing_headings(GOOD.replace("## Manual checks\n", "The part ## Manual checks is empty.\n")),
                         ["## Manual checks"])
        self.assertEqual(cr.missing_headings(GOOD.replace("## Goal\n", "## Goal \t\n")), [])
        self.assertEqual(test_intents.problems_of("work-item-7.md", GOOD, done=False), [])
        self.assertTrue(test_intents.problems_of("work-item-7.md", STOPPED, done=False))


class Brief(unittest.TestCase):
    def test_the_brief_names_each_heading(self):
        """form-of-a-planned-intent, check 3: the brief of the planner names each heading of the template, says that
        a heading stands also when its part is empty, with the line `None.` under it, and says that a script
        refuses an intent that lacks a heading."""
        brief = one_line(cr.planner_brief({"number": 7, "title": "A user adds the store", "body": ""}, INTENT))
        for heading in HEADINGS:
            self.assertIn(f"`{heading}`", brief)
        self.assertIn("each with its heading on a line of its own", brief)
        self.assertIn("Write each heading also when its part is empty", brief)
        self.assertIn("the line `None.` under it", brief)
        self.assertIn("A script refuses an intent that lacks a heading.", brief)


class AnswerForm(helpers_of(test_first_runs.Answer)):
    def test_in_an_answer_the_intent_of_before_stays(self):
        """form-of-a-planned-intent, check 4: in an answer, a file of the planner that lacks a heading leaves the
        intent of the first run as it is, the command passes, and the one line for a person names the heading."""
        root, code, out, _ = self.answer(GOOD.replace("\n## Manual checks\n\nNone.\n", ""))
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual((root / INTENT).read_text(), GOOD)
        answers = (self.dir / "planner-answers.md").read_text()
        self.assertEqual(answers, "For a person: the intent: the planner gave no whole intent (the intent of the planner "
                                  "has no line `## Manual checks`), so the intent of before stays\n")


class Texts(unittest.TestCase):
    def test_the_document_and_the_version(self):
        """form-of-a-planned-intent, check 5: the document of the contract names the six headings and says that such
        a run stops before the developer works, and both manifests name the version 0.3.35 or a later one."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        self.assertIn("or that lacks a heading of the template of an intent", contract)
        self.assertIn("The headings are `## Goal`, `## In scope`, `## Out of scope`, `## Acceptance checks`, "
                      "`## Automatic checks`, and `## Manual checks`, each on a line of its own", contract)
        self.assertIn("So a run with such an intent stops before the developer works.", contract)
        self.assertIn("is no regular file, or lacks a heading of the template of an intent), the intent of before stays", contract)
        for plugin in ("charter", "charter-practices"):
            self.assertGreaterEqual(version(plugin), (0, 3, 35), plugin)


if __name__ == "__main__":
    unittest.main()
