"""Tests of the check of the secret of a run, before an agent works. Intent: secret-before-the-agent.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and
no test runs an agent: the steps of the workflow run with `bash -e` and a stand-in for `gh` on the path.
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_run as cr  # noqa: E402
from test_run import (AGENT_STEP, ANSWER_PUBLISH_STEP, OUTCOME_STEP, PLANNER_STEP, PUBLISH_STEP, READY_STEP, RECORD,  # noqa: E402
                      Temp, calls, env_of, fake, if_of, run_step, step_text, steps_of)
from test_workflows import TEMPLATES, WORKFLOWS, run_block  # noqa: E402

FILES = {"this workflow": (WORKFLOWS / "run.yml").read_text(), "the template": (TEMPLATES / "run.yml").read_text()}
REASON = "the secret CHARTER_RUN_TOKEN has no value, so no agent starts and nothing is published"
QUESTION = "${{ secrets.CHARTER_RUN_TOKEN != '' }}"
HEAD = "1" * 40
# A stand-in for `gh` that records its call and fails: the step ends at its first call of the code host.
GH_STOPS = RECORD + "exit 9\n"
# A stand-in for `gh` that records its call and copies the file of the comment, the 7th argument, to $COMMENT.
GH_COMMENTS = RECORD + 'cp "$7" "$COMMENT"\n'


def version(plugin: str) -> tuple[int, ...]:
    text = json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
    return tuple(int(part) for part in text.split("."))


def one_line(text: str) -> str:
    return " ".join(text.split())


class Ready(Temp):
    def ready(self, text: str, case: str, answer: str | None) -> tuple[int, str, list[list[str]], Path]:
        """Runs the step that reads the issue, with the answer of the code host on the secret, or with no answer."""
        folder = self.dir / case
        (folder / "runner").mkdir(parents=True)
        (folder / "charter.toml").write_text("")
        fake(folder, "gh", GH_STOPS)
        env = {"GITHUB_TOKEN": "workflow-secret-value", "ISSUE": "7", "GITHUB_REPOSITORY": "owner/name",
               "RUNNER_TEMP": str(folder / "runner"), "CHARTER_SCRIPTS": str(SCRIPTS), "CALLS": str(folder / "calls")}
        if answer is not None:
            env["RUN_TOKEN_SET"] = answer
        code, out = run_step(run_block(text, READY_STEP), folder, env, folder / "bin")
        return code, out, calls(folder / "calls"), folder / "runner" / "run"

    def test_no_value_stops_the_step(self):
        """secret-before-the-agent, check 1: with the answer `false`, with an empty answer, and with no answer, the step
        ends with the exit code 1, prints the reason, writes it to the file of the reason, and calls the code host
        zero times. With the answer `true` the step goes on to the read of the issue."""
        for where, text in FILES.items():
            for case, answer in (("false", "false"), ("empty", ""), ("absent", None)):
                with self.subTest(where=where, case=case):
                    code, out, gh, run = self.ready(text, f"{where}-{case}".replace(" ", "-"), answer)
                    self.assertEqual(code, 1, out)
                    self.assertIn(REASON, out)
                    self.assertEqual((run / "reason").read_text().strip(), REASON)
                    self.assertEqual(gh, [])
                    self.assertFalse((run / "charter.toml").exists())
            with self.subTest(where=where, case="true"):
                code, out, gh, run = self.ready(text, f"{where}-true".replace(" ", "-"), "true")
                self.assertNotIn(REASON, out)
                self.assertFalse((run / "reason").exists())
                self.assertEqual([call[:3] for call in gh], [["issue", "view", "7"]])
                self.assertEqual(code, 9, out)

    def test_the_step_gets_the_answer_and_no_agent_starts_after_it(self):
        """secret-before-the-agent, check 2: in this workflow and in the template, the step that reads the issue gets
        the answer to the question whether the secret has a value, and no variable of it holds the value. The check
        is the first command of the step after the folder of the run. The step stands before the planner and the
        agent, and each step between it and the last step starts only after a step that passed. The two steps that
        publish keep their own check of the token."""
        for where, text in FILES.items():
            with self.subTest(where=where):
                block = step_text(text, READY_STEP)
                env = env_of(block)
                self.assertEqual(env["RUN_TOKEN_SET"], QUESTION)
                self.assertEqual(block.count("secrets.CHARTER_RUN_TOKEN"), 1)
                self.assertNotIn("${{ secrets.CHARTER_RUN_TOKEN }}", block)
                script = run_block(text, READY_STEP).splitlines()
                self.assertEqual(script[:3], ['RUN="$RUNNER_TEMP/run"', 'mkdir -p "$RUN"',
                                              'if [ "${RUN_TOKEN_SET:-}" != "true" ]; then'])
                steps = steps_of(text)
                ready, last = steps.index(READY_STEP), steps.index(OUTCOME_STEP)
                self.assertLess(ready, steps.index(PLANNER_STEP))
                self.assertLess(ready, steps.index(AGENT_STEP))
                for step in steps[ready + 1:last]:
                    condition = if_of(step_text(text, step)) or ""
                    for word in ("always()", "failure()", "cancelled()"):
                        self.assertNotIn(word, condition, step)
                self.assertEqual(if_of(step_text(text, OUTCOME_STEP)), "always()")
                for step in (PUBLISH_STEP, ANSWER_PUBLISH_STEP):
                    self.assertIn('if [ -z "$GH_TOKEN" ]; then', run_block(text, step))


class Outcome(Temp):
    def test_the_reason_goes_on_the_issue_or_on_the_change_request(self):
        """secret-before-the-agent, check 3: after the step that reads the issue stopped for a secret with no value, the
        last step writes one comment with the outcome `blocked` and the reason: on the issue for a run of a work
        item, and on the change request, with the answered commit, for an answer."""
        for where, text in FILES.items():
            for case, answer, target in (("a run", "", "7"), ("an answer", "true", "8")):
                with self.subTest(where=where, case=case):
                    folder = self.dir / f"{where}-{case}".replace(" ", "-")
                    (folder / "runner").mkdir(parents=True)
                    (folder / "charter.toml").write_text("")
                    fake(folder, "gh", GH_COMMENTS)
                    env = {"GITHUB_TOKEN": "workflow-secret-value", "ISSUE": "7", "GITHUB_REPOSITORY": "owner/name",
                           "RUNNER_TEMP": str(folder / "runner"), "CHARTER_SCRIPTS": str(SCRIPTS),
                           "CALLS": str(folder / "calls"), "COMMENT": str(folder / "comment.md"), "RUN_TOKEN_SET": "false",
                           "URL": "", "ANSWER": answer, "CHANGE_REQUEST": "8" if answer else "",
                           "ANSWER_COMMIT": HEAD if answer else ""}
                    code, out = run_step(run_block(text, READY_STEP), folder, env, folder / "bin")
                    self.assertEqual(code, 1, out)
                    self.assertEqual(calls(folder / "calls"), [])
                    code, out = run_step(run_block(text, OUTCOME_STEP), folder, env, folder / "bin")
                    self.assertEqual(code, 0, out)
                    gh = calls(folder / "calls")
                    self.assertEqual(len(gh), 1, gh)
                    self.assertEqual(gh[0][:5], ["issue", "comment", target, "--repo", "owner/name"])
                    lines = (folder / "comment.md").read_text().splitlines()
                    self.assertEqual(lines[0], cr.OUTCOME_MARKER)
                    self.assertIn("Outcome: blocked", lines)
                    self.assertIn(f"Reason: {REASON}", lines)
                    self.assertEqual(f"Answered commit: {HEAD}" in lines, bool(answer))


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """secret-before-the-agent, check 4: the document of the contract says that the step `ready` reads whether the
        secret has a value and that the run ends there as blocked, the row of the decision on the token says what
        that step gets, and both manifests name the version 0.3.34 or a later one."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        self.assertIn("So step 2 also reads whether the secret has a value, and with no value the run ends there as "
                      "blocked, before an agent works.", contract)
        self.assertIn("That step gets the answer to this question, and not the value.", contract)
        self.assertIn("Before that, the step reads whether the secret `CHARTER_RUN_TOKEN` has a value, as step 10 says.", contract)
        decisions = one_line((ROOT / "docs" / "decisions.md").read_text())
        self.assertIn("The step that reads the issue gets only the answer to the question whether the secret has a value.",
                      decisions)
        for plugin in ("charter", "charter-practices"):
            self.assertGreaterEqual(version(plugin), (0, 3, 34), plugin)


if __name__ == "__main__":
    unittest.main()
