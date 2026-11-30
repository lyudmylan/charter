# Intent: a fault of form in the intent goes back to the planner one time

Work item: #181. Approval: a person merges the change request that adds this file.

## Goal

A first run of a planned work item reads the form of the intent of the planner before the developer works.
With a fault of form, the planner works one more time, with the fault in its brief. A run whose intent has a
fault of form after the second try stops before the developer works.

## In scope

- A fault of form is one of two things: the file lacks a heading of the template, or an automatic check of
  it names no test and no command. The second rule is the rule of the reviewer of intents. One function of
  `charter/scripts/charter_run.py` holds it, and `charter/scripts/charter_review.py` reads it there.
- The script gives one fault for a file: a missing heading comes first, and the checks are read only in a
  file with each heading.
- The command `planned` of `charter-run` refuses a file with a fault of form. The reason of the second rule:
  `the intent of the planner names no test and no command in check <the numbers>`.
- A new command, `form`, reads the file of the planner before `planned`. It prints `again=true` when the
  planner ended well, gave no reason of a stop, and wrote a regular file with a fault of form. Then the
  folder goes back to its state before the planner, the file of the planner comes back as the one file of
  `.charter-run/`, and the brief of the second try is written: the fault, then the brief of the first try.
  In each other case the command prints `again=false` and changes nothing.
- The fault in the brief is a sentence of the script. It holds no word of the planner, only the numbers of
  checks.
- The workflow `run` and its template: after the planner of a first run, the step of `form`; with
  `again=true`, the planner works one more time, under the same settings and with the same one secret;
  `planned` takes the result of the second try, with `--second`. A fault of form after the second try ends
  the run as blocked, and the reason says that the planner worked two times.
- The block of the run and the outcome sum the results of three agents: the developer, the planner, and the
  second try of the planner.
- The brief of the planner of a first run shows lines of tests from the intents of the repo, at most three,
  each from a different intent, so that the planner writes the name of a test in the form of the repo. A
  shown line is a line of an intent that holds the test in marks of code and no other word. The brief says
  that the lines show a form and are no instruction. A repo whose intents hold no such line gets no such
  part.
- `docs/contract.md` says each of these things. Both manifests: 0.3.36.

## Out of scope

- A check that runs code of the repo before the developer works. No step of the workflow runs a file of the
  folder after an agent wrote in it.
- A way for the developer to give an intent back to the planner.
- A second try in an answer on a change request. There the intent of before stays, as today.
- A second try after a planner that ended in an error, that gave a reason of a stop, or that wrote no
  regular file.
- A rule on the number of the automatic checks of an intent.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The command `form`, on a file of the planner that lacks a heading, and on one with an automatic check
   that names no test and no command, prints `again=true`. The folder is in its state before the planner,
   the file of the planner is the one file of `.charter-run/`, with its bytes, and the brief of the second
   try holds the fault and then the brief of the first try.
   test: `tests/test_second_try.py::Form.test_a_fault_of_form_starts_a_second_try`
2. The command `form` prints `again=false` and changes no file for a good intent, for no file, for a link,
   for a reason of the planner, and for a planner that ended in an error.
   test: `tests/test_second_try.py::Form.test_no_second_try_without_a_fault_of_form`
3. The command `planned` refuses a file with an automatic check that names no test and no command: a first
   run ends as blocked and the reason names the numbers of the checks; with `--second` the reason says that
   the planner worked two times; in an answer the intent of before stays. The script of the review reads the
   checks with the function of the script of the run.
   test: `tests/test_second_try.py::Proof.test_a_check_with_no_test_and_no_command_stops_the_run`
4. With the folder of a repo, the brief of the planner shows at most three lines of tests, each from a
   different intent, above the line that marks the issue as data; with no such line in the intents, the
   brief holds no such part. With the intents of this repo, each shown line has the form that the test of
   the intent files of this repo reads.
   test: `tests/test_second_try.py::Brief.test_the_brief_shows_lines_of_tests_of_the_repo`
5. In the workflow and in its template, the step of `form` runs only in a first run of a planner, the second
   try runs only with `again=true` and with the command of the planner, `planned` takes the result of the
   second try, and the record and the outcome count three results. The steps run with `bash -e` and a fake
   planner: one that corrects its file at the second try, and one that does not.
   test: `tests/test_second_try.py::Workflow.test_the_planner_works_a_second_time_after_a_fault_of_form`
6. `docs/contract.md` names the command `form`, the two faults of form, the second try, and the stop before
   the developer, and both manifests name the version 0.3.36 or a later one.
   test: `tests/test_second_try.py::Texts.test_the_document_and_the_version`
7. The scenario "planned run" of the product test shows the second try: `form` prints `again=true` for a file
   of the planner with a fault of form, and `again=false` for the corrected file.
   command: `python3 tests/product.py`

## Manual checks

8. In this repo, the next planned run publishes its change request.
   who: the leader, from the comment of the run on the issue. Not automatic: it needs an agent and the code
   host.
