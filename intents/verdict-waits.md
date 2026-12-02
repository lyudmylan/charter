# Intent: a run of the verdict that waits for the tests shows no red mark

Work item: #172. Approval: a person merges the change request that adds this file.

## Goal

A run of the workflow `verdict` that starts while a check of the change request has no result yet ends with
no red mark. The check `verdict` on the change request says what it waits for, and it still blocks the merge.

## In scope

- A third state of the verdict, next to ready and not ready: it waits. It holds when each reason that blocks
  is a result that is not there yet. The command ends with the exit code 3, its first line is
  `waits for: <names>`, and the record holds `waits` and the names.
- A check of the facts with the state `pending` is such a result: no run of the check on the commit has a
  result.
- With `review.code_blocks`, the report of the reviewer of the code on the head commit is such a result: no
  report exists, or the newest report names another commit. The verdict starts after the workflow `tests`
  also, and the reviewer ends later, so without this each push to a repo with the flag shows a red mark.
- One other reason that blocks makes the verdict not ready, as before, also next to a result that is not
  there yet.
- A verdict that waits decides no merge, and the outcome of a run under it is `waits` when no reviewer has an
  open finding.
- The check `verdict` of a verdict that waits is in progress, with the names in its title. The run of the
  workflow ends with success. A later verdict on the same commit gives that check its state, so no check
  stays in progress after a verdict that is ready or not ready.
- The setup step writes the step into a repo, and the update brings it to a repo of an earlier version.
- Two small points of #160 on workflow files, from the move of the adopters to 0.3.40: the print of a denied
  command of a reviewer holds at most 200 signs of the input, and a start of the workflow `run` by hand with
  a text that is no number ends with the reason before the code host is asked.
- `docs/contract.md` says the three states, what counts as a result that is not there yet, and what a
  result that never comes leaves. `docs/product.md` names the state of the check. Both manifests name the
  version 0.3.42.
- A person made this change: the boundary closes the workflow files and the scripts to a run with no person.

## Out of scope

- A verdict that is not ready for another reason. It stays red.
- The order of the workflows on a change request.
- A new run of a check that failed before. The facts hold the newest result of a check, so the verdict is
  not ready until the new run ends. This is as before.
- A limit of time for a verdict that waits. A result that never comes leaves the check in progress, and the
  workflow of that result shows its own failure.
- The report of the intent reviewer. It blocks no verdict today; it is a condition of the merge by the
  verdict only.
- The start of an answer in the workflow `run`. It reads the reports of the reviewers and not the result of
  a run of the verdict, so it needs no change. The issue names it as an example.
- A start of the workflow `run` by hand with a change request that is no number. The command of the first
  step of the job `decide` refuses it and names the value.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. A verdict whose only reasons that block are checks with no result yet waits: the exit code 3, the first
   line with the names, the line of the checks, and the record with `waits` and the names.
   test: `tests/test_verdict_waits.py::Gate.test_a_check_with_no_result_makes_the_verdict_wait`
   test: `tests/test_verdict_waits.py::Gate.test_the_facts_of_these_tests_are_ready`
2. With `review.code_blocks`, no report yet and a report of another commit make the verdict wait, under the
   name `code review`. A report on the head commit that blocks, a report with no commit, and facts with no
   code review make it not ready.
   test: `tests/test_verdict_waits.py::Gate.test_the_report_of_the_head_commit_that_is_not_there_makes_the_verdict_wait`
   test: `tests/test_verdict_waits.py::Gate.test_a_report_that_blocks_is_no_wait`
3. One other reason that blocks, next to a result that is not there yet, makes the verdict not ready: the
   exit code 1, the first line `not ready`, and an empty list of names in the record.
   test: `tests/test_verdict_waits.py::Gate.test_one_other_reason_makes_the_verdict_not_ready`
4. A verdict that waits decides no merge, and the outcome of a run under it is `waits`, or `flawed` with an
   open report of a reviewer.
   test: `tests/test_verdict_waits.py::Gate.test_a_verdict_that_waits_decides_no_merge`
   test: `tests/test_verdict_waits.py::Gate.test_the_outcome_of_a_run_that_waits`
5. The step that publishes the check, for the exit code 3: the check is in progress, with no conclusion, with
   the first line as its title, and the step ends with success. For each other code the check is finished as
   before. The template and the workflow of this repo hold one script, and the step of the merge runs for
   the exit code 0 alone.
   test: `tests/test_verdict_waits.py::Step.test_the_check_of_a_verdict_that_waits_is_in_progress`
   test: `tests/test_verdict_waits.py::Step.test_the_step_is_one_in_the_two_files`
6. A later verdict on the same commit gives the check in progress of the step its state and makes no new
   check. The check of a job with the same name, and a finished check, are left. A list that cannot be read
   gives a new check.
   test: `tests/test_verdict_waits.py::Step.test_a_later_verdict_gives_the_check_in_progress_its_state`
   test: `tests/test_verdict_waits.py::Step.test_a_check_of_another_writer_is_no_check_of_the_step`
   test: `tests/test_verdict_waits.py::Step.test_a_list_that_cannot_be_read_gives_a_new_check`
7. The setup step writes the step of the template, and the update brings it to a repo whose workflow holds
   the step of an earlier version.
   test: `tests/test_verdict_waits.py::Repo.test_the_setup_writes_the_step_and_the_update_brings_it`
8. Each print of a denied command, in the two reviewer workflows and their templates, holds at most 200 signs
   of the input.
   test: `tests/test_verdict_waits.py::Points.test_the_print_of_a_denied_command_names_a_limit`
   test: `tests/test_verdict_waits.py::Points.test_the_print_of_a_denied_command_has_at_most_200_signs_of_the_input`
9. A start of the workflow `run` with a text that is no number as the issue ends the first step with the
   reason, before the code host is asked, and the last step writes no comment.
   test: `tests/test_verdict_waits.py::Points.test_a_start_with_a_text_that_is_no_number_ends_with_the_reason`
   test: `tests/test_verdict_waits.py::Points.test_the_outcome_of_a_start_with_no_number_writes_no_comment`
10. `docs/contract.md` and `docs/product.md` say the state, and both manifests name one version, 0.3.42 or
    later.
    test: `tests/test_verdict_waits.py::Texts.test_the_documents_and_the_version`
11. The older tests of the verdict, of the workflows, and of the product test pass with the new state.
    command: `python3 -m unittest tests.test_charter_gate tests.test_product tests.test_setup tests.test_verdict_asks_again tests.test_workflows tests.test_run tests.test_start_with_no_number`
12. The product test shows the state, in its scenario "the verdict waits": through the command `charter-gate`
    of the plugin, the verdict on facts with a check that has no result yet ends with the exit code 3 and
    names the check; so does one whose report of the reviewer of the code is of another commit; with a failed
    check next to it the verdict is not ready.
    command: `python3 tests/product.py`

## Manual checks

1. The author looks at the check `verdict` of the first change request of this repo after the merge: while
   the reviewer of the code or the tests run, the check is in progress with the names, the list of the runs
   shows no failed run of the workflow `verdict` for it, and after the last result the change request holds
   one check `verdict`, finished. It is not automatic: no test of this repo asks the code host, and the
   workflow `verdict` of a change request runs from the main branch, so the change request of this intent
   does not run its own step.
