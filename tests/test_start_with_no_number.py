"""Tests of a start of the workflow `run` by hand with no number. Intent: start-by-hand-with-no-number.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. The conditions of the jobs are
read as text and tried with the contexts of a start; the step of the reason runs with `bash -e`.
"""

import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from test_run import NO_NUMBER_STEP, evaluate, run_step  # noqa: E402
from test_workflows import run_block  # noqa: E402

FILES = {"this workflow": (ROOT / ".github" / "workflows" / "run.yml").read_text(),
         "the template": (ROOT / "charter" / "templates" / "run.yml").read_text()}
BY_HAND = {"github.event_name": "workflow_dispatch"}
REASON = ("the start by hand names no issue and no change request, so no run starts: start the workflow again with the "
          "number of an issue, or with the number of the change request of a run")


def conditions(text: str) -> dict[str, str]:
    """The condition of each job of a workflow, by the key of the job."""
    return dict(re.findall(r"^  (\w+):\n(?:    (?!if: ).*\n)*?    if: (.*)$", text, re.M))


def one_line(text: str) -> str:
    return " ".join(text.split())


class Start(unittest.TestCase):
    def test_a_start_with_no_number_starts_the_job_of_the_reason_only(self):
        """start-by-hand-with-no-number, check 1: with both inputs empty, the jobs `run` and `decide` do not
        start, and the job `no_number` starts. With the stop switch it does not start either."""
        for name, text in FILES.items():
            with self.subTest(file=name):
                jobs = conditions(text)
                self.assertEqual(sorted(jobs), ["decide", "no_number", "run"])
                for job, part in (("run", "needs.decide.outputs.start == 'true'"), ("decide", "github.event_name == 'workflow_run'"),
                                  ("no_number", "inputs.issue == ''")):
                    self.assertIn(part, jobs[job], job)
                self.assertFalse(evaluate(jobs["run"], BY_HAND), jobs["run"])
                self.assertFalse(evaluate(jobs["decide"], BY_HAND), jobs["decide"])
                self.assertTrue(evaluate(jobs["no_number"], BY_HAND), jobs["no_number"])
                self.assertFalse(evaluate(jobs["no_number"], {**BY_HAND, "vars.CHARTER_RUNS": "off"}), jobs["no_number"])

    def test_each_other_start_starts_as_before(self):
        """start-by-hand-with-no-number, check 2: a start by hand with the number of an issue starts the job
        `run`; one with the number of a change request starts the job `decide`, and the job `run` after a
        decision that an answer starts, also with both numbers. The label and a report of a reviewer start
        their jobs as before. The job `no_number` starts for none of these."""
        same = {"github.event.workflow_run.head_repository.full_name": "owner/name", "github.repository": "owner/name"}
        start = {"needs.decide.outputs.start": "true"}
        cases = (
            ({**BY_HAND, "inputs.issue": "7"}, {"run"}),
            ({**BY_HAND, "inputs.change_request": "8"}, {"decide"}),
            ({**BY_HAND, "inputs.change_request": "8", **start}, {"decide", "run"}),
            ({**BY_HAND, "inputs.issue": "7", "inputs.change_request": "8"}, {"decide"}),
            ({**BY_HAND, "inputs.issue": "7", "inputs.change_request": "8", **start}, {"decide", "run"}),
            ({"github.event_name": "issues", "github.event.label.name": "charter-run"}, {"run"}),
            ({"github.event_name": "issues", "github.event.label.name": "bug"}, set()),
            ({"github.event_name": "workflow_run", **same}, {"decide"}),
            ({"github.event_name": "workflow_run", **same, **start}, {"decide", "run"}),
        )
        for name, text in FILES.items():
            jobs = conditions(text)
            for context, started in cases:
                with self.subTest(file=name, context=context):
                    self.assertEqual({job for job, condition in jobs.items() if evaluate(condition, context)}, started)

    def test_the_job_ends_as_failed_with_the_reason(self):
        """start-by-hand-with-no-number, check 3: the step prints the reason, writes it to the summary of the
        run, and ends with a code that is not 0. The job asks for no permission and reads no secret."""
        for name, text in FILES.items():
            with self.subTest(file=name):
                folder = Path(tempfile.mkdtemp())
                try:
                    (folder / "bin").mkdir()
                    summary = folder / "summary.md"
                    code, out = run_step(run_block(text, NO_NUMBER_STEP), folder, {"GITHUB_STEP_SUMMARY": str(summary)}, folder / "bin")
                    self.assertNotEqual(code, 0, out)
                    self.assertEqual(out.strip(), REASON)
                    self.assertEqual(summary.read_text().strip(), REASON)
                finally:
                    shutil.rmtree(folder, ignore_errors=True)
                job = text.split("\n  no_number:\n", 1)[1]
                self.assertIn("    name: no number\n", job)
                self.assertIn("    permissions: {}\n", job)
                self.assertNotIn("secrets.", job)
                self.assertEqual(re.findall(r"^      - name: (.*)$", job, re.M), [NO_NUMBER_STEP])


class Texts(unittest.TestCase):
    def test_the_document_names_the_start_with_no_number(self):
        """start-by-hand-with-no-number, check 4: the document of the contract says what a start by hand with
        no number does, and the comment of the job in the two workflow files says the same."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        self.assertIn("A start by hand with no number of an issue and no number of a change request starts no run and no "
                      "decision: the job `no number` ends as failed, and its log and the summary of the run say that the "
                      "start needs a number.", contract)
        for name, text in FILES.items():
            with self.subTest(file=name):
                self.assertIn("A start by hand with no number builds nothing and answers nothing", one_line(text.replace("#", "")))


if __name__ == "__main__":
    unittest.main()
