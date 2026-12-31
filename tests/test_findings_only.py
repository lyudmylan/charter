"""Tests of the reviewers that report only a fault with a concrete failure and write no note, and of the rule for a
finding below the threshold (work item 337, intents/work-item-337.md). Run: python3 -m unittest discover -s tests

Each test names the check of the intent that it implements, in its docstring. No test calls the code host and no test
runs a model.
"""

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import charter_facts_github as cf  # noqa: E402
import charter_local as cl  # noqa: E402
import charter_review as rv  # noqa: E402
import charter_run as cr  # noqa: E402
from test_skills import check_skill, one_line  # noqa: E402

SKILLS = ROOT / "charter-practices" / "skills"
REVIEWERS = ("change-review", "intent-review", "prototype-review")
# The seven kinds of a finding and the three things that are not reported, the same words in each reviewer skill.
KINDS = ("A finding is a fault with a concrete failure, of one of seven kinds: a wrong result, a crash, lost data, a "
         "security fault, a broken contract between parts, a stale document, or an acceptance check that is not met.")
NOT_REPORTED = ("A matter of taste, an edge case with no real way to occur, and a wish for more generality are not "
                "reported: they are no finding and no note.")
# A sentence that makes a thing a note, in the words of the skills of before.
MAKES_A_NOTE = re.compile(r"\bis a note\b|\bare notes\b|\bat most five notes\b|\bwith a note\b|\bA remark with no fault\b",
                          re.IGNORECASE)
HEAD = "a" * 40
INTENT = "intents/part.md"
MARKER = cf.REVIEW_MARKER


def text_of(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text()


def intent_report(notes: str | None, answer: str = "holds") -> str:
    """A report of the reviewer of intents with each of the eight questions; with `notes`, a section "Notes" of a
    report of an older version."""
    lines = "\n".join(f"- Q{number}: {answer if number == 2 else 'holds'}" for number in sorted(rv.QUESTIONS))
    part = f"## Notes\n\n{notes}\n\n" if notes is not None else ""
    return (f"{MARKER}\nCommit: {HEAD}\n\nChanged since the last report: none.\n\n## Answers\n\n### {INTENT}\n{lines}\n\n"
            f"{part}Highest open severity: none\n")


class Skills(unittest.TestCase):
    def test_each_reviewer_names_the_kinds_and_has_no_notes(self):
        """work-item-337, check 2: each reviewer skill names the seven kinds and the three things that are not
        reported; none has a heading `Notes`, a section `## Notes` in its form, or a sentence that makes a thing a
        note; `change-review` names no preference of wording or form; the line of `intent-review` names no note."""
        for name in REVIEWERS:
            with self.subTest(skill=name):
                text = text_of(name)
                flat = one_line(text)
                self.assertIn(KINDS, flat)
                self.assertIn(NOT_REPORTED, flat)
                self.assertNotRegex(text, r"(?m)^\s*#{1,6}\s*Notes\b")
                self.assertNotIn("## Notes", text)
                self.assertIsNone(MAKES_A_NOTE.search(flat), MAKES_A_NOTE.search(flat))
        change = one_line(text_of("change-review"))
        self.assertNotIn("a preference of wording or form", change)
        self.assertIn("`low`: a fault of the list with the least effect", change)
        for item in ("An acceptance check of the intent that the change does not meet", "A test that does not test its check",
                     "A step of the plan that the change left out, and a changed file that the plan does not name",
                     "A broken contract between parts of the system", "A document that the change made stale",
                     "A change that does not fit an architecture document that the brief names"):
            self.assertIn(item, change)
        intent = one_line(text_of("intent-review"))
        self.assertIn("A question that does not hold is a finding", intent)
        severity = intent[intent.index("The last line, exactly in this form"):]
        self.assertIn("`low` with an answer `unknown` and no such question", severity)
        self.assertNotIn("note", severity)
        prototype = one_line(text_of("prototype-review"))
        for part in ("An answer that is not `yes` is a finding at the severity `high`", "## Questions",
                     "| # | Where | Finding | Severity |", "Files not read: none", "Highest open severity: high|medium|low|none"):
            self.assertIn(part, prototype)
        self.assertNotIn("for a preference", prototype)
        for name in ("change-review", "intent-review", "review-loop", "tracker"):
            with self.subTest(size=name):
                check_skill(self, name)

    def test_the_author_side_sends_no_point_to_the_small_points(self):
        """work-item-337, check 2: the skills `review-loop` and `tracker` send no point to an issue of the small
        points, and `review-loop` holds the rule for a finding below the threshold, in the words of the scripts."""
        for name in ("review-loop", "tracker"):
            with self.subTest(skill=name):
                flat = one_line(text_of(name))
                for part in ("- [ ] #<number>: <the point>", "Small points: <n> corrected, <n> dropped, <n> moved",
                             "Each small point of this milestone", "leave it for the small points", "move it"):
                    self.assertNotIn(part, flat)
                # The only sentence on such an issue is the one that sends no point to it.
                self.assertEqual(flat.count("issue of the small points"),
                                 flat.count("No point goes to an issue of the small points"))
        loop = one_line(text_of("review-loop"))
        self.assertIn(one_line(cr.BELOW_THRESHOLD_RULE), loop)
        self.assertNotIn("one line of work", loop)

    def test_the_judgments_accept_the_drop_of_a_finding_below_the_threshold(self):
        """work-item-337, check 4: `judgments.md` accepts the reason of a dropped finding below the threshold that names
        a file of the correction that the change does not touch, or what the correction changes beyond a few lines,
        and keeps the rule on "small" and "large" for a finding at the threshold or above."""
        text = one_line((SKILLS / "change-review" / "judgments.md").read_text())
        part = text[text.index("## Dropped findings"):text.index("## The form")]
        self.assertIn("Do not accept a reason that names no fact, that only says that the point is small or the work is "
                      "large, or that you cannot check, for a finding at the threshold or above.", part)
        self.assertIn("A finding below the threshold is corrected in the same answer when the correction is cheap, a few "
                      "lines, and lies in the files that the change touches; else the agent drops it.", part)
        self.assertIn("Accept the reason of such a drop when it names which of the two does not hold, a file of the "
                      "correction that the change does not touch, or what the correction changes beyond a few lines, "
                      "and you can read in the diff and the code that this is true.", part)


class Brief(unittest.TestCase):
    def test_the_brief_of_an_answer_names_the_rule_below_the_threshold(self):
        """work-item-337, check 3: the brief of an answer on the code host and in a local run holds the rule from one
        constant, and neither holds the old words."""
        rule = one_line(cr.BELOW_THRESHOLD_RULE)
        for part in ("correct it in the same answer when the correction is cheap", "lies in the files that the change touches",
                     "`Dropped finding: <the finding, in a few words>: <the reason>`",
                     "the file of the correction that the change does not touch",
                     "what the correction changes beyond a few lines", "No point goes to an issue of the small points"):
            self.assertIn(part, rule)
        comments = [{cf.COMMENT_BODY: f"{cf.CODE_REVIEW_MARKER}\nCommit: {HEAD}\n\n- a finding\n\nHighest open severity: low\n",
                     cf.COMMENT_USER: {cf.USER_LOGIN: cf.RECORD_AUTHOR}}]
        host = cr.answer_brief({"number": 7, "title": "Add the store", "body": ""}, "intents/a.md", comments, "medium")
        with tempfile.TemporaryDirectory() as folder:
            start = cl.Start(Path(folder) / "person.toml", Path(folder), 7)
            start.instructions, start.checks = [], []
            local = cl.answer_brief(start, {"number": 7, "title": "Add the store", "body": ""}, "report", "medium", False)
        for name, brief in (("code host", host), ("local run", local)):
            with self.subTest(brief=name):
                fixed = one_line(brief.split(cr.ANSWER_DATA_LINE)[0])
                self.assertEqual(fixed.count(rule), 1)
                self.assertNotIn("leave it for the answer on the small points", fixed)
                self.assertNotIn("when it is one line of work", fixed)
        # One copy: both fixed texts take the constant, and neither script holds the words of the rule itself.
        for fixed in (cr.ANSWER_BRIEF, cl.ANSWER_BRIEF):
            self.assertIn("{below}", fixed)
            self.assertNotIn("lies in the files that the change touches", fixed)
        for script in ("charter_run.py", "charter_local.py"):
            text = one_line((ROOT / "charter" / "scripts" / script).read_text())
            self.assertLessEqual(text.count("lies in the files that the change touches"), 1, script)
        self.assertNotIn("BELOW_THRESHOLD_RULE =", (ROOT / "charter" / "scripts" / "charter_local.py").read_text())


class Report(unittest.TestCase):
    def test_a_report_with_no_notes_is_the_valid_form(self):
        """work-item-337, check 5: a report with no section "Notes" passes `problems` with no problem, and its
        severity is `none` with each question holding; an answer `unknown` alone gives `low`."""
        text = intent_report(None)
        answers, outside = rv.read_answers(text)
        self.assertEqual(rv.problems(answers, outside, [INTENT], text), [])
        self.assertEqual(rv.severity_of(text), "none")
        self.assertEqual(rv.severity_of(intent_report(None, "unknown: the issue could not be read")), "low")
        self.assertEqual(rv.severity_of(intent_report(None, 'does not hold: "a sentence": no check')), "medium")
        self.assertEqual(cl.note_items(text), [])

    def test_an_older_report_with_notes_is_read_with_no_error(self):
        """work-item-337, check 5: a report of an older version with a section "Notes" is read with no error:
        `problems` finds no problem, `severity_of` gives `low` for its note, and `note_items` returns its notes."""
        text = intent_report("- a fact in two places\n- one name for two things")
        answers, outside = rv.read_answers(text)
        self.assertEqual(list(answers), [INTENT])
        self.assertEqual(rv.problems(answers, outside, [INTENT], text), [])
        self.assertEqual(rv.severity_of(text), "low")
        self.assertEqual(cl.note_items(text), ["a fact in two places", "one name for two things"])
        self.assertEqual(rv.severity_of(intent_report("- none")), "none")


class Documents(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """work-item-337, check 6: the product document and the contract document name the kinds and the rule; item 2
        of the brief of an answer leaves no point for the answer on the small points; the row B39 follows B38;
        both manifests name one version, 0.5.29 or later."""
        kinds = ("a wrong result, a crash, lost data, a security fault, a broken contract between parts, a stale "
                 "document, or an acceptance check that is not met")
        rule = ("in the same answer when the correction is cheap, a few lines, and lies in the files that the change "
                "touches")
        product = one_line((ROOT / "docs" / "product.md").read_text())
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for name, text in (("product", product), ("contract", contract)):
            with self.subTest(document=name):
                self.assertIn(kinds, text)
                self.assertIn(rule, text)
                self.assertIn("writes no note" if name == "product" else "and no note", text)
        build = re.search(r"^\| Build \| (.*)$", (ROOT / "docs" / "product.md").read_text(), re.M).group(1)
        self.assertIn("writes no note", build)
        self.assertIn("lies in the files that the change touches", build)
        item = contract[contract.index("2. The brief of an answer: the fixed text"):contract.index("3. The step of the agent opens")]
        self.assertNotIn("is left for the answer on the small points", item)
        self.assertIn("A finding below the threshold is corrected " + rule, item)
        self.assertIn("No point goes to an issue of the small points", item)
        rows = (ROOT / "docs" / "decisions.md").read_text().splitlines()
        b38 = next(n for n, row in enumerate(rows) if row.startswith("| B38 |"))
        self.assertTrue(rows[b38 + 1].startswith("| B39 |"), rows[b38 + 1][:20])
        row = rows[b38 + 1]
        for part in ("concrete failure", "no reviewer writes a note", "#331", "| 2026-12-31 |", "BELOW_THRESHOLD_RULE"):
            self.assertIn(part, row)
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 5, 29))


if __name__ == "__main__":
    unittest.main()
