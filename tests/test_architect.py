"""Tests of the skill `architect` (work item 332, intents/work-item-332.md). Run: python3 -m unittest discover -s tests"""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from test_skills import FRONT_MATTER, check_skill, one_line  # noqa: E402

SKILL = ROOT / "charter-practices" / "skills" / "architect" / "SKILL.md"
STEPS = ("Interview", "Options", "Challenge", "Record", "Milestone")


def step_lines(text: str) -> dict:
    """Each numbered line that starts with a step name, with the text of its step up to the next numbered line."""
    parts = re.split(r"^(\d+)\. ", text, flags=re.M)
    steps = {}
    for number, body in zip(parts[1::2], parts[2::2]):
        name = body.split(":", 1)[0]
        steps[name] = (int(number), one_line(body.split("\n\n", 1)[0]))
    return steps


class Skill(unittest.TestCase):
    def test_size_and_description(self):
        """work-item-332, check 2: the checks that each skill of the practices has."""
        check_skill(self, "architect")

    def test_only_a_person_starts_the_skill(self):
        """work-item-332, check 3: the front matter keeps the model from starting it, and the text says so."""
        text = SKILL.read_text()
        front = FRONT_MATTER.match(text).group(1)
        self.assertIn("\ndisable-model-invocation: true", "\n" + front)
        description = re.search(r"^description: (.*)$", front, re.M).group(1)
        self.assertIn("Do not use in a run of an agent with no person present, for the build, or for a review of a change",
                      description)
        body = one_line(text[len(FRONT_MATTER.match(text).group(0)):])
        self.assertIn("Only a person starts the architect", body)
        self.assertIn("a run of an agent with no person present does not use it", body)
        self.assertIn("the choice of the design is the person's", body)
        self.assertIn("asks, proposes, lets a fresh agent challenge the design, and records it", body)

    def test_the_five_steps_in_their_order(self):
        """work-item-332, check 4: the five steps in their order, each with its core, and no file forced on a repo."""
        text = SKILL.read_text()
        steps = step_lines(text)
        self.assertEqual([name for name in sorted(steps, key=lambda n: steps[n][0]) if name in STEPS], list(STEPS))
        self.assertEqual([steps[name][0] for name in STEPS], [1, 2, 3, 4, 5])
        cores = {
            "Interview": ("read the code and the documents of the repo", "one question at a time"),
            "Options": ("two or three designs", "its cost", "a recommendation", "The person chooses"),
            "Challenge": ("a fresh agent that did not write the design", "reasons against the design",
                          "The person sees what it found"),
            "Record": ("the epic", "the issue form that the contract of the repo names", "`issue.goal`", "`issue.checks`",
                       "`issue.out_of_scope`", 'its "done" line as its title', "its acceptance checks", "The skill `tracker`"),
            "Milestone": ("compose the milestone with the person", "the work items that change the same code",
                          "do not run side by side"),
        }
        for name, parts in cores.items():
            for part in parts:
                with self.subTest(step=name, part=part):
                    self.assertIn(part, steps[name][1])
        self.assertIn("The architect forces no file on a repo: a repo that keeps its design in the tracker and in its own "
                      "documents keeps it there.", one_line(text))


class Documents(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-332, check 5: one version of the two manifests, the Design phase, and the row D22."""
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 5, 27))
        product = (ROOT / "docs" / "product.md").read_text()
        design = re.search(r"^\| Design \| (.*) \| (.*) \| (\w+) \|$", product, re.M)
        self.assertIsNotNone(design, "no row of the Design phase")
        self.assertIn("The skill `architect` of the practices, which only a person starts", design.group(1))
        self.assertEqual(design.group(3), "Partly")
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        group = decisions.split("## D. Lifecycle", 1)[1].split("\n## ", 1)[0]
        ids = re.findall(r"^\| (D\d+) \|", group, re.M)
        self.assertEqual(ids[ids.index("D21") + 1], "D22")
        row = re.search(r"^\| D22 \| (.*) \| (.*) \| 2026-12-30 \|$", group, re.M)
        self.assertIsNotNone(row, "no row D22 dated 2026-12-30")
        self.assertIn("The architect designs with the leader, and the leader decides", row.group(1))
        self.assertIn("Charter has its own architect", row.group(1))
        for part in ("Anthropic", "OpenAI agrees in direction", "rests on Anthropic only"):
            with self.subTest(part=part):
                self.assertIn(part, row.group(2))


if __name__ == "__main__":
    unittest.main()
