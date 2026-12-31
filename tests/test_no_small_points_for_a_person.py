"""Tests of the part for a person of the epic of no small points: the workflow files, the rule text for agents, and
the contract of this repo hold no small points, and the workflow `review-code` of this repo is the template (work
item 334, intents/work-item-334.md). Run: python3 -m unittest discover -s tests

Each test names the check of the intent that it implements, in its docstring. No test calls the code host and no test
runs a model: the step of the workflow runs with `bash -e` and the scripts of this version.
"""

import json
import shutil
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from test_workflows import run_block, run_shell, with_scripts  # noqa: E402

WORKFLOWS = ROOT / ".github" / "workflows"
TEMPLATES = ROOT / "charter" / "templates"
RULE = ("A finding below the threshold blocks nothing: the author corrects it in the same answer when the correction is "
        "small, or drops it with a reason, `Dropped finding: <reason>`; no later answer and no issue takes it. "
        "[review.threshold]")
STEP = "Name the architecture documents to the reviewer"
LINE_OUTPUT = "            ${{ steps.architecture.outputs.line }}\n"


def one_line(text: str) -> str:
    return " ".join(text.split())


class Texts(unittest.TestCase):
    def test_the_rule_text_for_agents(self):
        """work-item-334, check 3: both files of the rule text for agents say that a finding below the threshold
        blocks nothing, with the identifier of a field of the schema at its end; they name no note of a reviewer, no
        small point, and no issue of the small points."""
        schema = tomllib.loads((ROOT / "charter" / "schema" / "contract.toml").read_text())
        self.assertIn("review.threshold", schema["fields"])
        for path in (ROOT / "AGENTS.md", TEMPLATES / "AGENTS.md"):
            with self.subTest(file=str(path.relative_to(ROOT))):
                text = one_line(path.read_text())
                self.assertEqual(text.count(RULE), 1)
                self.assertIn("A reviewer writes no note.", text)
                for part in ("each other thing is a note", "small point", "issue of the small points", "Left on the intent"):
                    self.assertNotIn(part, text)


class Contract(unittest.TestCase):
    def test_the_contract_of_this_repo_names_no_small_points(self):
        """work-item-334, check 4: the contract of this repo names no small point, in a field or in a comment, and
        names no architecture documents, so the step of the architecture documents of its workflow prints nothing."""
        text = (ROOT / "charter.toml").read_text()
        self.assertNotIn("small", text.lower())
        self.assertNotIn("architecture", tomllib.loads(text).get("documents", {}))


class Workflow(unittest.TestCase):
    def test_the_review_of_the_code_of_this_repo_holds_the_step_of_the_architecture_documents(self):
        """work-item-334, check 5: the workflow `review-code` of this repo holds the step of the architecture documents
        and its line in the two prompts, as its template does; with the contract of this repo the step writes an empty
        line, so the prompts of the reviewer do not change."""
        for name, path in (("this workflow", WORKFLOWS), ("the template", TEMPLATES)):
            with self.subTest(file=name):
                text = (path / "review-code.yml").read_text()
                self.assertEqual(text.count(f"      - name: {STEP}\n"), 1)
                self.assertEqual(text.count(LINE_OUTPUT), 2)
        script = run_block((WORKFLOWS / "review-code.yml").read_text(), STEP)
        self.assertEqual(script, run_block((TEMPLATES / "review-code.yml").read_text(), STEP))
        runner = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, runner, ignore_errors=True)
        with_scripts(runner)
        shutil.copy(ROOT / "charter.toml", runner / "base-charter.toml")
        output = runner / "output"
        code, printed = run_shell(script, runner, {"RUNNER_TEMP": str(runner), "GITHUB_OUTPUT": str(output)})
        self.assertEqual(code, 0, printed)
        self.assertEqual(output.read_text(), "line=\n")


class Documents(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """work-item-334, check 6: the contract document says that since the version 0.5.32 the workflow `run` holds no
        step, no output, and no flag of the small points, and that no workflow file calls the commands of the small
        points; both manifests name one version, 0.5.32 or later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ("since the version 0.5.32 the workflow `run` and its template hold no step, no output, and no flag of "
                     "the small points",
                     "since the version 0.5.32 no workflow file calls them"):
            with self.subTest(part=part):
                self.assertIn(part, contract)
        self.assertNotIn("answers.md [--changed <file>] [--small]", contract)
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 5, 32))


if __name__ == "__main__":
    unittest.main()
