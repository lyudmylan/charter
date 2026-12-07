"""Tests of the answer line of the intent reviewer that holds no answer word. Intent: answer-word-of-the-intent-reviewer.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test starts an agent.
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_review as cr  # noqa: E402
from test_review import INTENT, INTENT_TEXT, Repo, answers, report  # noqa: E402

SKILL = ROOT / "charter-practices" / "skills" / "intent-review" / "SKILL.md"
NO_WORD = "no answer to Q{n}: its line holds none of the words `holds`, `closed`, `unknown`, `does not hold` after the question, so it is no answer"
# The line of code of the versions before this work item, as a reviewer copied it into its report.
COPIED = "- Q3: each automatic check names a test or a command, and each named test file is in the repo. I read the tests."


def one_line(text: str) -> str:
    return " ".join(text.split())


def with_line(line: str, keep: bool = False) -> str:
    """The answers of a report whose line of question 3 is the given line; with `keep`, the line `holds` stays too."""
    lines = answers().splitlines()
    at = lines.index("- Q3: holds")
    lines[at:at + 1] = [line, "- Q3: holds"] if keep else [line]
    return "\n".join(lines) + "\n"


class Commands(Repo):
    def command(self, *args: str) -> tuple[int, str]:
        done = subprocess.run([sys.executable, str(SCRIPTS / "charter_review.py"), *args, "--root", str(self.root)],
                              capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr


class Before(Commands):
    def test_a_line_of_code_that_is_no_answer_does_not_start_as_an_answer(self):
        """answer-word-of-the-intent-reviewer, check 1: in the answers of code, each line on question 3 that
        starts as an answer holds an answer word; the line for an intent with no fault, for an intent with no
        plan, and for an intent with no part of the checks says that it is no answer and that the reviewer writes
        its own line; the first lines say that the reviewer copies no other line."""
        self.write(INTENT, INTENT_TEXT.replace("   command: `python3 tools/check.py`\n", ""))
        self.write("intents/fine.md", INTENT_TEXT)
        self.write("intents/free.md", "# Intent\n\nA text in another form.\n")
        self.write("intents/built.md", INTENT_TEXT)
        self.write("plans/built.md", "# Plan\n")
        self.write("tests/test_part.py", "")
        self.commit("the change")
        code, out = self.command("before", "--base", "origin/main")
        self.assertEqual(code, 0, out)
        started = [line for line in out.splitlines() if cr.QUESTION_LINE.match(line)]
        self.assertEqual(started, ['- Q3: does not hold: "check 2 names no test and no command" (the answer of code)'])
        self.assertTrue(all(cr.ANSWER.match(line) for line in started))
        for heading, start in (("intents/fine.md", "- Code found no fault for Q3: each automatic check names a test or a command. The intent has no plan"),
                               ("intents/built.md", "- Code found no fault for Q3: each automatic check names a test or a command, and each named test file is in the repo."),
                               ("intents/free.md", '- Code gives no answer for Q3: it found no part "Automatic checks" in this intent.')):
            with self.subTest(intent=heading):
                line = out[out.index(f"### {heading}\n") + len(f"### {heading}\n"):].splitlines()[0]
                self.assertTrue(line.startswith(start), line)
                self.assertIn("This line is no answer.", line)
                self.assertIn("in a line of your own, with `holds` or `does not hold`", line)
        self.assertIn("Copy no other line of this file: each other line tells you what code read, and you write your own answer.",
                      out.split("###")[0])


class Close(Commands):
    def close(self, text: str) -> tuple[int, str, str]:
        path = self.root.parent / "report.md"
        path.write_text(text)
        code, out = self.command("close", "--report", str(path), "--base", "origin/main")
        return code, out, path.read_text()

    def setUp(self):
        super().setUp()
        self.write(INTENT, INTENT_TEXT)
        self.commit("the change")

    def test_the_reason_names_a_line_with_no_answer_word(self):
        """answer-word-of-the-intent-reviewer, check 2: a report whose only line of a question holds no answer
        word is not complete, it stays as it is, and the reason says that the line holds none of the words; the
        reason holds no word of that line. Also for the line that a reviewer copied from the answers of code of
        an earlier version, and for a line with marks of emphasis."""
        for line in (COPIED, "- Q3: the earlier finding on check 12 is answered by the added test", "- **Q3**: the named tests exist",
                     "* Q3. I read the tests"):
            with self.subTest(line=line):
                before = report(with_line(line))
                code, out, after = self.close(before)
                self.assertEqual(code, 1, out)
                self.assertIn(f"{INTENT}: " + NO_WORD.format(n=3), out)
                self.assertIn("the report is not complete", out)
                self.assertEqual(after, before)
                self.assertNotIn(line.split(":", 1)[-1].strip()[:20], out)

    def test_a_question_with_no_line_keeps_its_reason(self):
        """answer-word-of-the-intent-reviewer, check 3: a question with no line at all keeps the reason `no answer
        to Q<n>` with no word on a line; a line with no answer word beside a line with one is text, and the report
        is complete."""
        code, out, _ = self.close(report(answers(leave_out=4)))
        self.assertEqual(code, 1, out)
        self.assertIn(f"{INTENT}: no answer to Q4\n", out)
        self.assertNotIn("its line holds none of the words", out)
        code, out, after = self.close(report(with_line(COPIED, keep=True)))
        self.assertEqual(code, 0, out)
        self.assertTrue(after.endswith("Highest open severity: none\n"), after[-60:])

    def test_the_lines_with_no_word_of_a_report(self):
        """answer-word-of-the-intent-reviewer, check 2: the function reads a line under the heading of an intent
        that starts as an answer and holds no answer word, for each intent apart; a line under no such heading,
        a line with an answer word, and a sentence that only names a question are no such line."""
        text = report(with_line(COPIED), answers(intent="intents/two.md") + "The answer to Q5 stays.\n- Q7 is open\n",
                      notes="- Q3: a note that names a question")
        self.assertEqual(cr.lines_with_no_word(text), {INTENT: {3}})
        self.assertEqual(cr.lines_with_no_word(report(answers())), {})


class Texts(unittest.TestCase):
    def test_the_skill_the_document_and_the_version(self):
        """answer-word-of-the-intent-reviewer, check 4: the skill `intent-review` says that each answer line
        holds one of the four words and that a line with none is no answer; the contract document says both
        rules; both manifests name one version, 0.3.54 or later."""
        skill = one_line(SKILL.read_text())
        self.assertIn("Each answer line holds one of the four words right after the question: a line such as `- Q3: the named tests "
                      "exist` is no answer, a finding that the change corrected is `- Q3: holds: <what corrected it>`, and a report with "
                      "a question that has no such line is not posted.", skill)
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for words in ("A line of that file on Q3 that is no answer does not start as an answer: it starts with `- Code found no fault "
                      "for Q3:` or `- Code gives no answer for Q3:`",
                      "For a question whose line holds none of the four answer words after the question, the reason says so, and it "
                      "holds no word of the report"):
            self.assertIn(words, contract)
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 3, 54))


if __name__ == "__main__":
    unittest.main()
