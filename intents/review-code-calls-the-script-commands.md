# Intent: the workflow `review-code` calls the script commands of the report, the second read, and the report of the round

Work item: #240, the first of three change requests. Approval: the merge of the change request that carries this file and its code.

## Goal

The workflow `review-code` and its template take the report out of the final answer of the reviewer, name the files of
the second read, and choose the report of the round with the commands of `charter_review.py` that the review of a local
run uses. A correction of that logic in the script then reaches both.

## In scope

- The reason, from the issue: the workflow holds the same logic as the commands `extract`, `second`, and `round` of
  `charter_review.py` (version 0.3.65), as shell with `jq` and `awk`. A correction of one copy does not reach the other.
- The step after the first read, in `.github/workflows/review-code.yml` and `charter/templates/review-code.yml`:
  - `extract --result <record of the first read> --out <first report>` in place of `jq` and `awk`.
  - `second --report <first report> --changed <file> --diffs <folder> --base origin/<base> --out <list>` in place of
    `code --not-read`, the copy of the report, the loop, and the `awk` that finds the diff file of each path. The lines
    of the list stay as they are: `- <path>: the diff file <folder>/<name>`, or `- <path>: no diff file; read it with
    git diff origin/<base>...HEAD -- <path>`.
  - A list that is not empty starts the second read, as today; the record of the first read moves, and its denied
    commands are printed, as today. With no second read, no list stays.
- The step that posts, in both files:
  - `extract` of the record of the second read, and of the record of the first read when the step before saved no
    first report, in place of `jq` and `awk`.
  - `round --first <first report> --second <report of the second read> --out <report>` in place of the shell that
    chooses the report of the round.
  - `code --report <report> --changed <file>`, as today, and then the post, as today.
- Each of the two steps asks the fetched Charter for the command with `--help` before it uses it, as each step of the
  workflow does: `second` in the step after the first read, `round` in the step that posts.
- The one change of behavior: a fetched Charter without these commands, a version before 0.3.65. Today the workflow
  then takes the report out with its own shell and posts it. After this change the step after the first read prints
  `the command second of Charter gave no answer, its error is above: no first report and no second read`, the step
  that posts prints `the command round of Charter gave no answer, its error is above: no report to post`, and the
  last step fails the run, as for each run with no report. A fallback in shell would keep the second copy. The
  workflow of this repo takes the scripts from the base branch, which holds the commands; the template takes the
  version of the contract, and `charter-update` moves the template and the version line together. So only a
  workflow file and a version line that a person changed apart reach this case.
- The probe of `code --help` in the step that posts goes: each Charter with `round` has `code`.
- The tests of the workflow steps that ran them with no script or with a script with no command now run them with the
  scripts of this version, and the cases of an older Charter expect the new lines: in `tests/test_workflows.py`,
  `tests/test_points_of_the_reviews.py`, `tests/test_unread_files.py`, `tests/test_reviewer_reads.py`, and
  `tests/test_points_of_the_workflow_files.py`. Check 4 asks for this change of behavior. The window of the rows of
  the group E in `tests/test_milestone.py` grows by one for the new row, as for each earlier row.
- `docs/contract.md`, the section "The reviewer of the code": the workflow calls the commands, and a Charter without
  them posts nothing. The section "The review of a local run": the sentence that the workflow does not call the
  commands yet goes. `docs/decisions.md`: a row in the group E.
- Both manifests name the next version after 0.3.69.

## Out of scope

- A new step, and each other change of behavior of the workflow.
- `code --commit` in the step that posts: today a report with another commit is posted, and the last step fails the
  run; with the option it would not be posted.
- The workflows `review-intents`, `run`, `verdict`, and `milestone`: the next two change requests of the issue take
  `review-intents` and `run`.
- The steps of the tier, of the diff files, and of the earlier reports: they call the commands of the script already,
  or read the code host.
- A change of `charter_review.py`.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The step after the first read and the step that posts call `extract`, `second`, and `round` of the fetched Charter,
   hold no `awk` and no `jq` that takes a report out, and are the same in the workflow of this repo and in its
   template.
   test: `tests/test_review_code_calls_the_commands.py::Steps.test_the_steps_call_the_commands`
2. For each fixture of the outputs of an agent in `tests/samples/code-review/`, the step after the first read saves the
   same first report as `extract`, and the step that posts posts the same report.
   test: `tests/test_review_code_calls_the_commands.py::Steps.test_the_report_is_the_one_of_extract`
3. A first report that names changed files as not read gives `second=true` and a list whose lines are the lines of
   `second` with the folder of the runner; a report with `none`, with no line, or no report gives `second=false` and
   no list.
   test: `tests/test_review_code_calls_the_commands.py::Steps.test_the_list_of_the_second_read_is_the_one_of_second`
4. With a fetched Charter without the commands, the step after the first read gives `second=false` and prints its
   line; the step that posts posts nothing and prints its line.
   test: `tests/test_review_code_calls_the_commands.py::Steps.test_a_charter_without_the_commands_posts_nothing`
5. Both manifests name the same version after 0.3.69; `docs/contract.md` says that the workflow calls `extract`,
   `second`, and `round`, and that a Charter without them posts nothing; `docs/decisions.md` has the row.
   test: `tests/test_review_code_calls_the_commands.py::Texts.test_the_version_and_the_documents`
6. The existing tests of the workflow `review-code` still pass, with the changes of in scope: the report from the
   marker line on, the second read, the report of the round, the line of the files not read, and the probes.
   command: `python3 -m unittest discover -s tests`
7. The quality checks and the contract checks of this repo pass. The product test passes as before: it runs the
   commands of `charter/bin` and no workflow, so no scenario of it shows this change; checks 1 to 4 do.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
   command: `python3 tests/product.py`

## Manual checks

8. The run of the workflow `review-code` on this change request posts a report that names the head commit, and its
   log shows the lines of `extract` and `round`.
   who: the leader, on the page of the change request. Not automatic: the workflow runs the action of the model on
   the code host with its token, and no test starts it. The trigger is `pull_request`, so the workflow file of this
   change request runs on its own change request, and its scripts come from the base branch, which holds the three
   commands since 0.3.65: this run is the first one of the new steps.
9. The first review of a change request in an adopter after its move to this version posts a report.
   who: the leader, in the adopter. Not automatic: the issue asks for one run in an adopter, and that run needs the
   token of the model and a real code host.
