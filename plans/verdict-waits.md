# Plan: a run of the verdict that waits for the tests shows no red mark (#172)

Intent: `intents/verdict-waits.md`, checks 1 to 12 and the manual check 1.
The boundary closes the workflow files and the scripts to a run with no person, so a person builds this here.

## Steps

1. `charter_gate.py`: the verdict sorts each reason that blocks into two kinds, one that no later result
   takes away, and a name with no result yet. The state, the first line, the exit code 3, the value
   `waits_for` of the record, the line of the merge, and the outcome `waits` of a run.
2. `charter_facts_github.py`: the name of the state `pending` comes from the gate, so the two scripts hold one
   word for it.
3. The step that publishes the check, in `verdict.yml` and its template: the state of the check from the exit
   code, the read of a check in progress of the step, and the change of that check or a new one.
4. The two small points: the print of a denied command in `review-code.yml` and `review-intents.yml`, and the
   number of the issue in `run.yml`, each with its template.
5. `docs/contract.md`: the section "The verdict that waits", and one sentence in each place that names the
   states of the verdict. `docs/product.md`: the state of the check.
6. Both manifests: 0.3.42.
7. The older tests that hold the old state of a missing report and of a check with no result.

## Files

- `charter/scripts/charter_gate.py`, `charter/scripts/charter_facts_github.py`
- `.github/workflows/verdict.yml`, `review-code.yml`, `review-intents.yml`, `run.yml`
- `charter/templates/verdict.yml`, `review-code.yml`, `review-intents.yml`, `run.yml`
- `docs/contract.md`, `docs/product.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_verdict_waits.py`
- `tests/test_charter_gate.py`, `tests/test_product.py`: the cases that now wait
- `tests/product.py`: the scenario "the verdict waits"
- `intents/verdict-waits.md`, `plans/verdict-waits.md`

## Tests

`tests/test_verdict_waits.py`: the classes `Gate`, `Step`, `Repo`, `Points`, and `Texts`. Each test cites the
intent and the number of its check. `Gate` runs the command `verdict` on facts that are ready with one thing
changed, and reads the exit code, the lines, and the record. `Step` and `Points` run a step of a workflow
with `bash -e` and a stand-in for `gh` that writes down each call; for the read of the list, the stand-in
runs the filter of the call with `jq` on a list of check runs, so the test tries the filter itself.

`tests/product.py`: the scenario "the verdict waits", three steps through the command `charter-gate` of the
plugin, in the repo of the setup with the contract of the scenario "merge by tier".

## Choices

- The state of a missing report of the reviewer of the code is in the change, and not only a check of the
  facts. The first adopter turns on `review.code_blocks`. The workflow `tests` ends before the reviewer, so
  each push would show a failed verdict for some minutes, which is the fault of the issue.
- The gate does not ask whether the workflow of a missing result runs. It would need one more read of the
  code host for each verdict, and the name of each workflow. A result that never comes leaves the check in
  progress with its name, the merge stays blocked, and the workflow of that result shows its own failure.
- A report with no line `Commit:` is not ready, and no wait: it is a fault of the report, and no later
  report is sure to come.
- The exit code 3 for the state, and no read of the record in the workflow. A workflow file of an earlier
  version reads each code other than 0 as a failure, so a repo with the new scripts and the old file acts as
  before.
- The first line `waits for: <names>` and not the word `waits` alone. The first line is the title of the
  check, and the list of the checks of a change request shows the title.
- The step changes the check in progress, and does not only make a new one. Two checks of one name on one
  commit, the older one in progress, could keep the merge blocked or show a state that is not true; the
  change of the one check does not depend on how the code host sorts them. The mark `charter-verdict`
  keeps the step from the check of a job with the name `verdict`, which stands on the commit when a person
  starts the workflow on the branch of the change request.
- The step stays a shell script with `gh`. The older tests of the step run it with a stand-in for `gh`, and
  the step must also write a check when the scripts of Charter could not be fetched.
- A new value `waits_for` in the record, and no new version of the form of the record. A reader of the
  record that does not know the value loses nothing.
- The outcome `waits` of a run. Without it the record would say `flawed` for some minutes on each push,
  for a run with no fault.
- The number of the issue is checked in the first step of the job, and not in the condition of the job. An
  expression of a workflow cannot remove spaces.
