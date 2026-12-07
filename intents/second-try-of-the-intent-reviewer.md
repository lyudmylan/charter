# Intent: the reviewer of intents writes its report one more time in the same run when the first is not complete

Work item: #219. Approval: the leader approved this change on 2026-12-07, after a run of an adopter stopped
with no report of the reviewer. The change request that adds this file is merged under her rule for the
change requests of this milestone.

## Goal

When the first report of the reviewer of intents is not complete, the reviewer writes it one more time in the
same run, with each fault named. A run of the factory does not stop for a fault of form that a second try
corrects.

## The fault

In a series of work items of an adopter on the version 0.3.52, the workflow `review-intents` failed two times
on one head commit, because the report held a question with no answer. No report was posted, no answer of an
agent started, and the series of the milestone stood still with no line for the leader. A rerun gave the
reviewer the same input and the same fault. The version 0.3.54 took away the cause of that one fault. Each
other fault of form still ends the run with no report: a question with no answer, an answer under no heading,
a final answer with no marker.

## In scope

- A step of the workflow `review-intents`, after the first run of the reviewer, runs the command `close` on a
  copy of the first report. With a report that is not complete, or with a final answer that holds no report,
  it writes the reasons to the file `review/faults.md`, keeps the first report as the reviewer wrote it, moves
  the record of the first run away, and says that a second try starts.
- No second try starts for a complete report, for a run that left no record, for a Charter with no review
  script, and when the command `close` cannot run.
- The second run of the reviewer has the flags, the closed list of tools, and the two secrets of the first
  one. Its prompt names the file of the faults and the file of the first report as data and asks for the whole
  report. It starts also when the first run ended as failed, and not after a cancel of the workflow. The
  second read of the reviewer of the code gets the same condition: the reviewer of the code found in round 1
  that a condition with no status word skips the second run after a failed first run.
- The step that posts takes the report of the second try when its final answer holds the marker, else the
  report of the first try. Code closes the report as before. One second try at most: a second report that is
  not complete is not posted, and the run fails as before.
- The template of the workflow changes in the same way, so the setup step and the update of a repo write the
  new text.
- `docs/contract.md`, `docs/product.md`, and the row E29 of `docs/decisions.md` say the rule. Both manifests
  name the version 0.3.55.
- The product test shows that the workflow of a new repo holds the second try.
- A person made this change: the boundary closes the workflows and the scripts to a run with no person.

## Out of scope

- A third try, or a rerun of the whole workflow by the factory.
- A second try of the reviewer of the code for a report that is not complete: it has its second read for the
  files that it did not read.
- A line for the leader when the second try also fails: the red check and the log say it, as before.
- A change of the command `close`.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. For a first report that is not complete, the step says that a second try starts, writes the reasons of code
   to the file of the faults, keeps the first report, moves the record of the first run away, and prints its
   denied commands. For a final answer with no marker, the fault says that the answer holds no report.
   test: `tests/test_second_try_of_the_intent_reviewer.py::Steps.test_a_report_that_is_not_complete_starts_a_second_try`
2. No second try starts for a complete report, for a run that left no record, for a Charter with no review
   script, and when the command `close` cannot run.
   test: `tests/test_second_try_of_the_intent_reviewer.py::Steps.test_no_second_try_starts_in_each_other_case`
3. The workflow and its template hold two runs of the reviewer with the same flags, the same closed list of
   tools, and the same two secrets. The second one runs only when the step said yes; its condition holds
   `!cancelled()`, so it runs after a first run that failed. Its prompt names the two files as data and holds
   the rules of the first prompt. The two scripts are the same in both files. The second read of the workflow
   `review-code` and of its template holds the same condition.
   test: `tests/test_second_try_of_the_intent_reviewer.py::Steps.test_the_second_run_of_the_reviewer`
   test: `tests/test_reviewer_reads.py::Workflow.test_the_report_of_the_second_read_is_posted`
4. The step that posts takes the report of the second try when its final answer holds the marker, and code
   writes its severity line. A second report that is not complete is not posted. With no second try, the first
   report is posted.
   test: `tests/test_second_try_of_the_intent_reviewer.py::Steps.test_the_report_of_the_second_try_is_posted`
5. The contract document, the product document, and the decisions say the rule, and both manifests name one
   version, 0.3.55 or later.
   test: `tests/test_second_try_of_the_intent_reviewer.py::Texts.test_the_documents_and_the_version`
6. The product test: the workflow `review-intents` that the command `charter-setup` of the plugin writes into a
   new repo holds the step of the first try and the second run of the reviewer, in the step "second try of the
   reviewer of intents, the workflow of a new repo".
   command: `python3 tests/product.py`

## Manual checks

1. The author reads the first run of the workflow `review-intents` on the code host, in this repo or in an
   adopter, where the step says that a second try starts: the second run of the reviewer starts, its report is
   posted with the head commit, and the run ends with success. It is not automatic: the run of the action and
   the place of its record are facts of the code host, and no test of this repo starts one.
