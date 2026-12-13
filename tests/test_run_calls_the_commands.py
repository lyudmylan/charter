"""Tests of the workflow `run` that calls a command of the scripts of Charter for each step of the factory, and of its
one copy in shell, the first lines of the comment of the outcome for a run with no scripts.
Intent: run-calls-the-script-commands. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test runs an agent: the step of the outcome runs with `bash -e`, the scripts of this version or no scripts, and a
stand-in for `gh` on the path.
"""

import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import charter_run as cr  # noqa: E402
from test_run import (AGENT_STEP, AGAIN_STEP, ANSWER_PUBLISH_STEP, BRANCH_STEP, BRIEF_STEP, DECIDE_STEP,  # noqa: E402
                      FETCH_STEP, FIND_STEP, FORM_STEP, GATE_STEP, INSTALL_STEP, MOVE_STEP, NO_NUMBER_STEP,
                      OUTCOME_STEP, OWN_STEP, PLANNED_STEP, PLANNER_BRIEF_STEP, PLANNER_STEP, PUBLISH_STEP, READY_STEP,
                      RECORD, RESULT_STEP, SETTINGS_STEP, TEMPLATES, WORKFLOWS, calls, fake, run_step, steps_of)
from test_workflows import run_block, step_text  # noqa: E402

FILES = {"this workflow": (WORKFLOWS / "run.yml").read_text(),
         "the template": (TEMPLATES / "run.yml").read_text()}
SCRIPTS = str(ROOT / "charter" / "scripts")
FOR_THE_DECISION = ", for the decision"
# The commands of the scripts of Charter that each step with logic of the factory calls, by script and command.
COMMANDS = {
    READY_STEP: {("charter_run.py", "ready"), ("charter_facts_github.py", "collect")},
    SETTINGS_STEP: {("charter_check.py", "source"), ("charter_check.py", "boundary"), ("charter_gate.py", "model")},
    PLANNER_BRIEF_STEP: {("charter_run.py", "brief")},
    FORM_STEP: {("charter_run.py", "form")},
    PLANNED_STEP: {("charter_run.py", "planned")},
    BRIEF_STEP: {("charter_run.py", "brief")},
    RESULT_STEP: {("charter_run.py", "result"), ("charter_run.py", "join")},
    GATE_STEP: {("charter_check.py", "source"), ("charter_gate.py", "boundary")},
    PUBLISH_STEP: {("charter_run.py", "text"), ("charter_run.py", "record")},
    ANSWER_PUBLISH_STEP: {("charter_run.py", "body"), ("charter_run.py", "record")},
    MOVE_STEP: {("charter_run.py", "moved"), ("charter_milestone.py", "small")},
    OUTCOME_STEP: {("charter_run.py", "outcome"), ("charter_run.py", "link")},
    FIND_STEP: {("charter_facts_github.py", "find")},
    DECIDE_STEP: {("charter_check.py", "source"), ("charter_facts_github.py", "collect"), ("charter_gate.py", "answer")},
}
# The steps whose shell holds no logic of the factory: the fetch of Charter, the sandbox, the copy of .git, the
# start of an agent, and the job that says that a start names no number.
NO_COMMAND = {OWN_STEP, FETCH_STEP, OWN_STEP + FOR_THE_DECISION, FETCH_STEP + FOR_THE_DECISION, INSTALL_STEP,
              BRANCH_STEP, PLANNER_STEP, AGAIN_STEP, AGENT_STEP, NO_NUMBER_STEP}
CALL = re.compile(r'python3 "\$CHARTER_SCRIPTS/(charter_\w+\.py)" (\w+)')
# The forms that the scripts write. No step writes them itself, apart from the copy of the outcome.
FORMS = ("<!-- charter", "Run:", "Closes #", "Done:", "Dropped finding:", "Small points:", "Intent:", "Models:")
COPY = ("<!-- charter-run -->", "Outcome:", "Answered commit:", "Reason:")
TOOLS = re.compile(r"(?<!--)\bjq\b|\bawk\b|\bsed\b")
HEAD = "1111111111111111111111111111111111111111"
URL = "https://example.invalid/owner/name/pull/8"


def code_of(block: str) -> str:
    """The shell of a step without its comment lines."""
    return "\n".join(line for line in block.splitlines() if not line.strip().startswith("#"))


def blocks_of(text: str) -> dict[str, str]:
    """The `run:` script of each step that has one."""
    return {name: run_block(text, name) for name in steps_of(text) if "\n        run: |\n" in step_text(text, name)}


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def outcome(self, folder: Path, charter: str, answer: bool, reason: str | None) -> str:
        """The comment that the step of the outcome posts for a blocked run or a blocked answer."""
        run = folder / "runner" / "run"
        (run / "out" / "agent").mkdir(parents=True)
        if reason is not None:
            (run / "reason").write_text(reason)
        fake(folder, "gh", RECORD.replace("$CALLS", "$GH_CALLS") + 'cp "$7" "$COMMENT"\n')
        env = {"GITHUB_TOKEN": "token-of-the-test", "ISSUE": "7", "URL": "", "GITHUB_REPOSITORY": "owner/name",
               "ANSWER": "true" if answer else "", "CHANGE_REQUEST": "8" if answer else "",
               "ANSWER_COMMIT": HEAD if answer else "", "RUNNER_TEMP": str(folder / "runner"),
               "CHARTER_SCRIPTS": charter, "GH_CALLS": str(folder / "gh.txt"), "COMMENT": str(folder / "comment.md")}
        code, out = run_step(run_block(FILES["this workflow"], OUTCOME_STEP), folder, env, folder / "bin")
        self.assertEqual(code, 0, out)
        gh = calls(folder / "gh.txt")
        self.assertEqual(len(gh), 1, gh)
        self.assertEqual(gh[0][:3], ["issue", "comment", "8" if answer else "7"])
        return (folder / "comment.md").read_text()


class Steps(Temp):
    def test_each_step_calls_its_command(self):
        """run-calls-the-script-commands, check 1."""
        for name, text in FILES.items():
            with self.subTest(file=name):
                blocks = blocks_of(text)
                self.assertEqual(set(blocks) - NO_COMMAND, set(COMMANDS))
                for step, commands in COMMANDS.items():
                    with self.subTest(step=step):
                        self.assertEqual(set(CALL.findall(blocks[step])), commands)
                for step in set(blocks) & NO_COMMAND:
                    with self.subTest(step=step):
                        self.assertEqual(CALL.findall(blocks[step]), [])
        own, template = blocks_of(FILES["this workflow"]), blocks_of(FILES["the template"])
        for step in COMMANDS:
            self.assertEqual(own[step], template[step], step)

    def test_no_step_holds_a_form_of_the_scripts(self):
        """run-calls-the-script-commands, check 2."""
        for name, text in FILES.items():
            for step, block in blocks_of(text).items():
                with self.subTest(file=name, step=step):
                    code = code_of(block)
                    self.assertIsNone(TOOLS.search(code), step)
                    if step == OUTCOME_STEP:
                        copy = [line for line in code.splitlines() if any(form in line for form in COPY)]
                        self.assertEqual(len(copy), len(COPY), copy)
                        for form in COPY:
                            self.assertEqual(sum(f'echo "{form}' in line for line in copy), 1, form)
                        code = "\n".join(line for line in code.splitlines() if line not in copy)
                    for form in FORMS:
                        self.assertNotIn(form, code)

    def test_the_copy_gives_the_lines_of_outcome(self):
        """run-calls-the-script-commands, check 3."""
        reasons = {"one line": "the intent intents/b.md is no file of the main branch\n",
                   "several lines": "boundary: fail\n  the path  .github/x.yml is closed to a run\n\n  one more line\n",
                   "no reason": None}
        for answer in (False, True):
            for case, reason in reasons.items():
                with self.subTest(answer=answer, case=case):
                    folder = self.dir / f"{'answer' if answer else 'run'}-{case.replace(' ', '-')}"
                    full = self.outcome(folder / "scripts", SCRIPTS, answer, reason).splitlines()
                    copy = self.outcome(folder / "none", "", answer, reason).splitlines()
                    self.assertEqual(copy, full[:len(copy)])
                    self.assertEqual(copy[0], cr.OUTCOME_MARKER)
                    self.assertEqual(copy[1], "Outcome: blocked")
                    self.assertEqual(len(copy), 4 if answer else 3, copy)
                    if answer:
                        self.assertEqual(copy[2], f"Answered commit: {HEAD}")
                    expected = " ".join(reason.split()) if reason else \
                        "the run stopped before its result; the log of the job names the cause"
                    self.assertEqual(copy[-1], f"Reason: {expected}")


def one_line(text: str) -> str:
    return " ".join(text.split())


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """run-calls-the-script-commands, check 4."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreater(tuple(int(part) for part in versions[0].split(".")), (0, 3, 75))
        contract = (ROOT / "docs" / "contract.md").read_text()
        section = one_line(contract[contract.index("## The run\n"):contract.index("### The answer to the findings of the reviewers\n")])
        for part in ("The workflow calls a command of the scripts of Charter for each step that holds logic of the factory",
                     "(version 0.3.76)", "The step of the outcome keeps one copy in shell",
                     "puts the reason on one line with single spaces"):
            with self.subTest(part=part):
                self.assertIn(part, section)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        rows = decisions[decisions.index("## E. Agent boundary"):decisions.index("## F.")].splitlines()
        row = [r for r in rows if r.startswith("| E38 |")]
        self.assertEqual(len(row), 1)
        for part in ("The workflow `run` calls a command", "`outcome`", "`gate_boundary`", "`answer_of`", "| 2026-12-13 |"):
            self.assertIn(part, row[0])


if __name__ == "__main__":
    unittest.main()
