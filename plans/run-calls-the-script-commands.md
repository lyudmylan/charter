# Plan: the workflow `run` calls a script command for each step of the factory, and its one shell copy gives the lines of the command (#240)

Intent: `intents/run-calls-the-script-commands.md`, checks 1 to 10.

## Steps

1. The step that writes the outcome, in `.github/workflows/run.yml` and `charter/templates/run.yml`: the reason from
   the file of the reason goes on one line with single spaces, with no space at its start or end, before the default
   text and before the call of `outcome`: `tr -s '[:space:]' ' '`, then a match of the shell that drops the space at
   each end. The step uses no `%`, because `%` starts a place of the template. The rest of the step stays: the call
   of `outcome`, the copy in shell when the command gives no comment, the comment, and the line `Intent:` of a
   planned run.
2. The comment above the step says that the copy in shell is the first lines of the comment of `outcome`, for a run
   with no scripts, and that a test compares the two.
3. The new test file, with the list of the steps and their commands of check 1, the forms of check 2, and the cases
   of check 3. It reuses `run_block`, `run_step`, `fake`, and `calls` of the existing tests of the workflow `run`.
4. The function `model_of` of `charter/scripts/charter_gate.py`: the value of `models.<role>` of the contract, else
   the default of Charter. The command `model` prints it, and the review of a local run in
   `charter/scripts/charter_local.py` calls it in place of its own expression.
5. The class `LocalRun` of the test file, with the list of the shared steps of the intent: for each, the module, its
   functions, the workflows that call its command, the arguments of the command, and the names of the rule inside the
   function (check 6).
6. Documents: `docs/contract.md`, one paragraph at the end of the steps of the section "The run";
   `docs/decisions.md`, the row E38; the window of the rows of the group E in `tests/test_milestone.py` grows by one.
   `docs/product.md` has no sentence that the change makes stale, so the change request holds the line
   `No document change: <reason>`.
7. Both manifests: 0.3.76.

## Files

`.github/workflows/run.yml`, `charter/templates/run.yml`, `charter/scripts/charter_gate.py`,
`charter/scripts/charter_local.py`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `docs/contract.md`, `docs/decisions.md`,
`tests/test_run_calls_the_commands.py`, `tests/test_milestone.py`.
`intents/run-calls-the-script-commands.md`, `plans/run-calls-the-script-commands.md`.

## Tests

`tests/test_run_calls_the_commands.py`, a new file: the class `Steps` reads the steps of both files for checks 1 and
2, and runs the step of the outcome with `bash -e`, a stand-in for `gh`, and the scripts of this version or no
scripts, for check 3; the class `Texts` reads the manifests and the documents for check 4. Check 5 names the tests of
the steps of the two earlier parts and the test of check 1; it adds no test. The class `LocalRun` reads
`charter_local.py` with `ast` for its calls, its names, its functions, and its texts, runs the command of each shared
step with its function replaced by a stand-in, and reads the four workflows of the steps and their templates, for check 6. The
existing tests of the step of the outcome in `tests/test_run.py` and `tests/test_answer.py` stay as they are.
