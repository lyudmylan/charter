"""Tests of the choice of intent work-item-126: the form of the template of an intent is no finding.
Run: python3 -m unittest discover -s tests
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
import charter_run as crun  # noqa: E402

PRACTICES = ROOT / "charter-practices"


def skill(name: str) -> str:
    return " ".join((PRACTICES / "skills" / name / "SKILL.md").read_text().split())


class Skills(unittest.TestCase):
    def test_the_intent_review_says_that_the_form_of_the_template_is_no_finding(self):
        text = skill("intent-review")
        self.assertIn("This form is the form of the template: it is no finding and no note", text)
        self.assertIn("no lower level of the two headings is proposed", text)

    def test_the_change_review_says_that_the_form_of_the_template_is_no_finding(self):
        text = skill("change-review")
        self.assertIn("the form of the template is the form of the template", text)
        self.assertIn("It is no finding and no note, and no lower level of the two headings is proposed", text)

    def test_the_version_of_the_plugin_went_up(self):
        raw = json.loads((PRACTICES / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertGreater(tuple(int(p) for p in raw.split(".")), (0, 3, 38))


class Template(unittest.TestCase):
    def test_the_template_keeps_its_headings_at_one_level(self):
        text = (ROOT / "charter" / "templates" / "intent.md").read_text()
        lines = text.splitlines()
        for heading in crun.FORM_HEADINGS:
            self.assertIn(heading, lines)
        checks = lines.index("## Acceptance checks")
        self.assertEqual(lines[checks + 1], "")
        self.assertTrue(lines[checks + 2].strip() and not lines[checks + 2].startswith("#"))
        self.assertEqual(lines[checks + 3], "")
        self.assertEqual(lines[checks + 4], "## Automatic checks")
        self.assertEqual(crun.missing_headings(text), [])


if __name__ == "__main__":
    unittest.main()
