"""Tests of the faults that the first runs of adopters showed. Intent: faults-of-the-first-runs.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test starts Claude Code or
calls the code host.
"""

import contextlib
import io
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_review as crv  # noqa: E402
import charter_run as cr  # noqa: E402
from test_planner import GOOD, INTENT, PLANNER, Planned, git  # noqa: E402

CHECKS = ("# Intent: the store\n\n## Goal\n\nA user adds the store.\n\n## Acceptance checks\n\n## Automatic checks\n\n"
          "1. The store opens.\n   test: tests/test_store.py, the pin for \"it opens\"\n"
          "2. The store closes.\n   test: `tests/test_gone.py`, the case of the close.\n"
          "3. The store counts.\n   test: tests/test_store.py; see also the count.\n"
          "4. The store sorts.\n   test: tests/test_store.py.\n")


class Paths(unittest.TestCase):
    def test_a_mark_after_the_path_is_no_part_of_it(self):
        """faults-of-the-first-runs, check 1: for an intent with a plan, code gives no finding for
        `test: <file>, <words>` when the file is in the repo, and it names the path without the comma when the
        file is not."""
        import tempfile
        root = Path(tempfile.mkdtemp())
        try:
            for name, text in (("intents/store.md", CHECKS), ("plans/store.md", "# Plan\n"), ("tests/test_store.py", "")):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text(text)
            reasons = crv.answers_of_code("intents/store.md", root)
            self.assertEqual(reasons, ["check 2: the test file tests/test_gone.py is not in the repo"])
        finally:
            shutil.rmtree(root, ignore_errors=True)


class Briefs(unittest.TestCase):
    def test_the_form_of_a_check(self):
        """faults-of-the-first-runs, check 2: the brief of the planner and the brief of its answer hold the form of a
        check in marks of code, and the brief of the answer tells the planner to write each section of the intent."""
        for brief in (cr.PLANNER_BRIEF, cr.PLANNER_ANSWER_BRIEF):
            text = " ".join(brief.split())
            self.assertIn("with the name in marks of code. The line of a test: test: `<file>::<name>`. "
                          "The line of a command: command: `<command>`.", text)
        answer = " ".join(cr.PLANNER_ANSWER_BRIEF.split())
        self.assertIn("each section of the intent with its text, from the title to the last check, and not the changed lines alone", answer)

    def test_a_small_point_is_corrected(self):
        """faults-of-the-first-runs, check 4: the brief of the answer on the small points tells the agent to correct a
        point that is right and small."""
        self.assertIn("A point that is right and small is corrected, not dropped.", " ".join(cr.SMALL_BRIEF.split()))


class Answer(Planned):
    def answer(self, left: str | None) -> tuple[Path, int, str, str]:
        """An answer on a branch that holds the intent of the first run; `left` is what the planner wrote."""
        root = self.repo()
        (root / INTENT).write_text(GOOD)
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "the first run")
        shutil.rmtree(self.dir / "git")
        shutil.copytree(root / ".git", self.dir / "git", symlinks=True)
        self.plan(root, None)
        source = root / cr.RUN_FOLDER / cr.PLANNER_INTENT_FILE
        if left == "link":
            (self.dir / "elsewhere.md").write_text(GOOD)
            source.symlink_to(self.dir / "elsewhere.md")
        elif left is not None:
            source.write_text(left)
        (root / cr.RUN_FOLDER / cr.ANSWERS_FILE).write_text("Corrected: the goal: it names the title\n")
        (self.dir / "planner.json").write_text(json.dumps(PLANNER))
        log = io.StringIO()
        with contextlib.redirect_stderr(log):
            code, out = self.planned(root, "--answers-out", str(self.dir / "planner-answers.md"), "--agent", str(self.dir / "planner.json"))
        return root, code, out, log.getvalue()

    def test_the_intent_of_before_stays(self):
        """faults-of-the-first-runs, check 3: in an answer, a file of the planner with no line `## Goal`, a missing
        file, and a link in its place leave the intent of the first run as it is; the command passes, the copy for
        the gate is that intent, the answers hold the one line for a person and no line of the planner, and the log
        shows the first lines of a file with a wrong form. In a first run the same files end as blocked."""
        wrong = "Only check 7 changes.\n::error::a command of the log\n\n7. The grep finds the phrase.\n"
        cases = {"no goal": (wrong, "has no line `## Goal`, `## In scope`, `## Out of scope`, `## Acceptance checks`"),
                 "a missing file": (None, "the planner wrote no intent"),
                 "a link": ("link", "is no regular file")}
        for name, (left, reason) in cases.items():
            with self.subTest(case=name):
                root, code, out, log = self.answer(left)
                self.assertEqual(code, cc.PASS, out)
                self.assert_back(root)
                self.assertEqual((root / INTENT).read_text(), GOOD)
                self.assertEqual(git(root, "status", "--porcelain").splitlines(), [])
                self.assertEqual((self.dir / "out" / cr.PLANNED_COPY).read_text(), GOOD)
                answers = (self.dir / "planner-answers.md").read_text()
                self.assertTrue(answers.startswith("For a person: the intent: the planner gave no whole intent ("), answers)
                self.assertIn(reason, answers)
                self.assertTrue(answers.endswith("so the intent of before stays\n"), answers)
                self.assertNotIn("Corrected:", answers)
                self.assertEqual(cr.answer_lines(self.dir / "planner-answers.md"), [answers.strip()])
                if name == "no goal":
                    self.assertIn("the file of the planner begins with:\n  | Only check 7 changes.", log)
                    # No line of the planner starts a line of the log: `::error::` would be a command of the workflow log.
                    self.assertIn("\n  | ::error::a command of the log\n", log)
                    self.assertNotIn("\n::error::", log)
                    self.assertNotIn("Only check 7", out)
        # A whole corrected intent takes the place of the one of before, as today.
        corrected = GOOD.replace("A user adds the store.", "A user adds the store and sees it.")
        root, code, out, log = self.answer(corrected)
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual((root / INTENT).read_text(), corrected)
        self.assertEqual((self.dir / "planner-answers.md").read_text(), "Corrected: the goal: it names the title\n")
        # A first run has no intent of before: the same file ends as blocked, and the log shows its first lines.
        root = self.repo()
        self.plan(root, wrong)
        log = io.StringIO()
        with contextlib.redirect_stderr(log):
            code, out = self.planned(root)
        self.assertEqual(code, cc.FAIL, out)
        self.assertIn("has no line `## Goal`, `## In scope`, `## Out of scope`, `## Acceptance checks`", out)
        self.assertIn("Only check 7 changes.", log.getvalue())
        self.assertFalse((root / INTENT).exists())


class Texts(unittest.TestCase):
    def test_the_document_and_the_version(self):
        """faults-of-the-first-runs, check 5: the document says what an answer does when the planner gives no whole
        intent, and both manifests name the version 0.3.31 or a later one."""
        contract = " ".join((ROOT / "docs" / "contract.md").read_text().split())
        for part in ("gives no whole intent", "the intent of before stays", "without a mark of a sentence at its end"):
            with self.subTest(part=part):
                self.assertIn(part, contract)
        for plugin in ("charter", "charter-practices"):
            version = json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
            self.assertGreaterEqual(tuple(int(part) for part in version.split(".")), (0, 3, 31))


if __name__ == "__main__":
    unittest.main()
