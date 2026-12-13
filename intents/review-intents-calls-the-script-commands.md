# Intent: the workflow `review-intents` calls the script commands of the report and of the report of the round

Work item: #240, the third of four change requests. Approval: the merge of the change request that carries this file and its code.

## Goal

The workflow `review-intents` and its template take the report out of the final answer of the reviewer, and choose
the report of the round, with the commands of `charter_review.py` that the workflow `review-code` and the review of a
local run use. A correction of that logic in the script then reaches each of them.

## In scope

- The reason, from the issue: the workflow holds the same logic as the commands `extract` and `round` of
  `charter_review.py`, as shell with `jq` and `awk`, in three copies. A correction of one copy does not reach the
  others. Since the version 0.3.71, the change request before this one, the two commands take the marker of the intent
  reviewer with the option `--reviewer intent`, and their messages then name a try.
- The step of the first try, in `.github/workflows/review-intents.yml` and `charter/templates/review-intents.yml`:
  `extract --reviewer intent --result <record of the first try> --out <first report>` in place of `jq` and `awk`. The
  rest of the step stays: an empty first report starts a second try with the fault of no marker; else `close` on a copy
  decides; the record moves and its denied commands are printed when a second try starts.
- The step that posts, in both files:
  - `extract --reviewer intent` of the record of the second try, and of the record of the first try when the step
    before saved no first report, in place of `jq` and `awk`.
  - `round --reviewer intent --first <first report> --second <report of the second try> --out <report>` in place of the
    shell that chooses the report of the round. The line `the report of the round is the report of the second try`
    stays; the command also prints the line of the first try when it chooses the first report.
  - The two lines of a run with no record stay, and `close` and the post stay as today.
- Each of the two steps asks the fetched Charter for the option with `--help` before it uses it: `extract --help` in
  the step of the first try, when the run left a record, and `round --help` in the step that posts.
- The one change of behavior: a fetched Charter without the option, a version before 0.3.71, or with no review script.
  Today the workflow then takes the report out with its own shell; with no review script it posts the report with no
  check of its answers. After this change the step of the first try prints `the command extract of Charter gave no
  answer, or it has no option --reviewer: no first report and no second try`, the step that posts prints `the command
  round of Charter gave no answer, or it has no option --reviewer: no report to post`, and the last step fails the run,
  as for each run with no report. The reason is the one of the first change request: a fallback in shell would keep
  the second copy, and the template and the version line of the contract move together.
- The tests of the step that posts that ran it with no script now run it with the scripts of this version, and the
  case of an older Charter expects the new line: in `tests/test_workflows.py`, `tests/test_points_of_the_reviews.py`,
  and `tests/test_review.py`. The tests of the rule of the marker give a report with no answers, so the helper
  `with_scripts` gets an option that makes the command `close` pass there. The window of the rows of the group E in
  `tests/test_milestone.py` grows by one for the new row.
- `docs/contract.md`, the section "The intent reviewer": the workflow calls the commands, and a Charter without the
  option posts nothing. `docs/decisions.md`: a row in the group E.
- Both manifests name the next version after 0.3.71.

## Out of scope

- A new step, and each other change of behavior of the workflow.
- A change of `charter_review.py`: the option `--reviewer` came with the change request before this one.
- The check of the first report with `close`, and the choice of a second try from its exit code: no command of the
  script holds this rule apart from `close`, which the step calls already. The command `second` of the reviewer of the
  code reads the line `Files not read:`, a different rule.
- The `jq` that prints the denied commands of a record, in the step of the first try and in the last step: no command
  of the script prints them, and the workflow `review-code` keeps the same `jq`.
- The `jq` of the comments of the code host, in the steps of the earlier reports, of the count before the review, and
  of the last step: they read the code host, and no command does that.
- The workflows `review-code`, `run`, `verdict`, and `milestone`: the fourth change request of the issue takes `run`.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The step of the first try and the step that posts call `extract --reviewer intent` and `round --reviewer intent` of
   the fetched Charter after a probe of the option, hold no `awk`, no `jq` that takes a report out, and no marker, and
   are the same in the workflow of this repo and in its template.
   test: `tests/test_review_intents_calls_the_commands.py::Steps.test_the_steps_call_the_commands`
2. For each final answer of a set (a sentence before the marker, two markers, one object, two results, a report that
   is not complete, no marker, the marker of the other reviewer, no result, no JSON), the step of the first try saves
   the same first report as `extract --reviewer intent`, and starts a second try when `close` does not pass; the step
   that posts posts the report that `close` passes, also alone with the record of the first try.
   test: `tests/test_review_intents_calls_the_commands.py::Steps.test_the_report_is_the_one_of_extract`
3. After a first report that is not complete, the step that posts takes the report of the second try when it holds
   the marker, else the first report, as `round --reviewer intent` does, and prints which try it took; with no marker
   in either it posts nothing; with no record it prints the line of a run with no record.
   test: `tests/test_review_intents_calls_the_commands.py::Steps.test_the_report_of_the_round_is_the_one_of_round`
4. With a fetched Charter without the option, or with no review script, the step of the first try gives
   `second=false` and prints its line; the step that posts posts nothing and prints its line.
   test: `tests/test_review_intents_calls_the_commands.py::Steps.test_a_charter_without_the_option_posts_nothing`
5. Both manifests name the same version after 0.3.71; `docs/contract.md` says that the workflow calls the two commands
   with the option, and that a Charter without it posts nothing; `docs/decisions.md` has the row.
   test: `tests/test_review_intents_calls_the_commands.py::Texts.test_the_version_and_the_documents`
6. The existing tests of the workflow `review-intents` still pass, with the changes of in scope: the report from the
   marker line on, the second try, the line of the done lines, and the severity of code.
   command: `python3 -m unittest discover -s tests`
7. The quality checks and the contract checks of this repo pass. The product test passes as before: it runs the
   commands of `charter/bin` and no workflow, so no scenario of it shows this change; checks 1 to 4 do.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
   command: `python3 tests/product.py`

## Manual checks

8. The run of the workflow `review-intents` on this change request posts a report that names the head commit, and its
   log shows the lines of `extract` and `round`.
   who: the leader, on the page of the change request. Not automatic: the workflow runs the action of the model on
   the code host with its token, and no test starts it. The workflow file of this change request runs on its own
   change request, and its scripts come from the base branch, which has the option `--reviewer` since the change
   request before: this run is the first one of the new steps.
9. The first review of the intents of a change request in an adopter after its move to this version posts a report.
   who: the leader, in the adopter. Not automatic: the issue asks for one run in an adopter, and that run needs the
   token of the model and a real code host.
