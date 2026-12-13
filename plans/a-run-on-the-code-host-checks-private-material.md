# Plan: a run on the code host finds private material in its own change before it publishes it, and corrects it (#263)

Intent: `intents/a-run-on-the-code-host-checks-private-material.md`, checks 1 to 15.

## Steps

1. The step "Check the result for private material", id `private`, after the step of the gate, in
   `.github/workflows/run.yml` and `charter/templates/run.yml`. Its env: `GITHUB_TOKEN` (the read token of the
   workflow, for the title), `ISSUE`, `INTENT`, and `ANSWER`. Its order:
   - `RUN`, `BASE` from the file `base`; `SOURCE` from `charter_check.py source "$RUN/charter.toml"`, as in the step
     of the gate; on a failure the output goes to the file of the reason and the step ends with 2. Then
     `trap 'rm -rf "${S[3]}"' EXIT`, so the clone is gone at each end of the step, also after a failed `gh`.
   - The probe `charter_run.py private --help`. On `invalid choice: 'private'`: the error, the line of the intent,
     `again=false`, the clone removed, exit 0. On each other fault: the error and a line to the file of the reason,
     the clone removed, exit 2.
   - The options of the text: in an answer `--request "$RUN/out/agent/answers.md"`; else
     `--request "$RUN/out/agent/change-request.md"` and `--title "$TITLE"`, with `TITLE` from
     `gh issue view "$ISSUE" --repo "$GITHUB_REPOSITORY" --json title --jq .title`; a failed read writes the line of
     the title to the file of the reason and ends the step with 2. Each `--request` only when the file
     is a regular file and no link.
   - `charter_run.py private --contract "$RUN/charter.toml" --root . --base "$BASE" ...` to `$RUN/private.txt`, with
     its exit code kept; then `rm -rf "${S[3]}"` on each path; then the output to the log.
   - Exit code 0: `again=false`. Exit code 2: the output to the file of the reason, exit 2. Exit code 1:
     `charter_run.py brief --issue "$RUN/issue.json" --intent "$INTENT" --private "$RUN/private.txt" --out
     "$RUN/private-brief.md"`; `git -c core.hooksPath=/dev/null reset --quiet --soft "$BASE"`; `cp -a ".git" "$RUN/git"`
     (the quotes keep the test of each call of `git` after the agent from reading `.git` as a call of git); when `$RUN/out/agent` is a folder, `cp -a "$RUN/out/agent" .charter-run`; `again=true`.
   The reset and the copy are the two git lines of the new steps. They stay shell for the reason that the intent of
   the work item 240 gives for the copy of `.git`: they are the boundary of a run on the code host, and the command
   `result` makes the one commit.
2. The step "Run the agent for the correction", id `correction`, `if: steps.private.outputs.again == 'true'`,
   `continue-on-error: true`, `timeout-minutes: 30`, env `CLAUDE_CODE_OAUTH_TOKEN` and `MODEL:
   ${{ steps.settings.outputs.developer_model }}`. Its script is the script of "Run the agent" with
   `private-brief.md` and `agent-private.json` in the place of `brief.md` and `agent.json`. Its comment says that it
   is the agent step with the brief of a correction, and that the source is not on the machine.
3. The step "Take and check the result of the correction", id `corrected`, `if: steps.private.outputs.again ==
   'true'`. Its env: `ANSWER_ROUND`, `ANSWER`, `PLANNER`, `PLANNED`, `INTENT`, `ISSUE`, `CHARTER_ORG_TOKEN`, and
   `GITHUB_TOKEN`. Its order:
   - `charter_run.py result --agent "$RUN/agent-private.json"` with the options of the step "Take the result of the
     agent" and no `join`; on a failure the output to the file of the reason, exit 1.
   - The clone of the source with its token and the `remote set-url`, as in the step of the gate, with the `trap` that
     removes it when the step ends; `charter_gate.py
     boundary` with the options of the step of the gate; on a failure the output to the file of the reason, exit 1.
   - `charter_run.py private` with the options of step 1, the title read again, to `$RUN/private-after.txt`. Exit code 0: the output.
     Exit code 1: the output and the line `private material stays after the correction: the run publishes, and the
     verdict gives the merge to a person`. Exit code 2: the output to the file of the reason, exit 2.
4. The steps "Publish the change request", "Publish the answer on the change request", and "Write the outcome on the
   issue": one more `--agent "$RUN/agent-private.json"` for `record` and for `outcome`. Their conditions stay.
5. The comment at the top of both files gets one sentence: after the gate, a script checks the change for private
   material, and on a hit the agent corrects it once before the publish.
6. Documents: `docs/product.md`, the sentence of the local run and of the run on the code host;
   `docs/contract.md`, the paragraph after "The local run does the check before its push" in the section "Private
   material before a run publishes" (the three steps, the version 0.3.77, the text of a first run and of an answer,
   the cases, the known limit of the answers), and one sentence at the end of item 9 of the steps of the section
   "The run", so the numbers of the items and their references stay. No new row of `docs/decisions.md`: E36
   holds the choice; its part that says that a person adds the step later changes to the state of this version.
7. Both manifests: 0.3.77.
8. The existing tests: in `tests/test_run.py`, the names of the three steps, the list `ORDER`, the list
   `AFTER_AGENT` (the steps `private` and `corrected`; the step `correction` is an agent step), the count of
   `continue-on-error` (4), the count of `secrets.CHARTER_ORG_TOKEN` (4), and the steps that may hold
   `secrets.GITHUB_TOKEN`; in `tests/test_model_of_each_role.py`, the count of the calls of `claude -p` (4) and the
   model of the developer for the step `correction`; in `tests/test_points_of_the_workflow_files.py`, the step
   `correction` in the list of the agent steps that get no file of the runner; in
   `tests/test_run_calls_the_commands.py`, the commands of the steps `private` (`source`, `private`, `brief`) and
   `corrected` (`result`, `source`, `boundary`, `private`), the step `correction` in `NO_COMMAND`, and the check of
   private material in the list `SHARED` of the class `LocalRun`, in the place of its test that said it is not
   shared yet. The intent of the work item 240 gets the lines that this makes false corrected: the sentence of its
   scope, its bullet of the out of scope, and its check 6.
9. The product test: the scenario "private material before a run on the code host publishes", after the scenario of
   the model of the developer in the workflow of a new repo.

## Files

`.github/workflows/run.yml`, `charter/templates/run.yml`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `docs/product.md`, `docs/contract.md`, `docs/decisions.md`,
`tests/test_run_checks_private_material.py`, `tests/test_run.py`, `tests/test_model_of_each_role.py`,
`tests/test_points_of_the_workflow_files.py`, `tests/test_run_calls_the_commands.py`, `tests/product.py`.
`intents/run-calls-the-script-commands.md`.
`intents/a-run-on-the-code-host-checks-private-material.md`, `plans/a-run-on-the-code-host-checks-private-material.md`.

## Tests

`tests/test_run_checks_private_material.py`, a new file. Each case runs the real step text of the workflow with
`bash -e`, the scripts of this version, the stand-in of `readarray` of `tests/test_answer.py` for a shell before
bash 4, and stand-ins: `gh` that prints the title, `claude` that records whether the clone of the source is on the
disk and changes the files of the folder, and `git` that copies a local repo of the sample organization source for
`clone` and calls the real git for each other command, as `tests/test_model_of_each_role.py` does. The folder of the
run is a shallow clone of an origin repo with two commits, so `git reset --soft` runs in the case of the code host;
an answer fetches the branch of the first run with a depth of one. The contract of the origin closes one path, for
the case of a correction that changes it. For a failed read of the title, the stand-in `gh` fails
(`Run.test_a_title_that_cannot_be_read_stops_the_run`, check 7). The sample organization holds
a text pattern; each sample value is built from its parts when the test runs, as in
`tests/test_private_material_before_publish.py`, so no file of the repo holds a value that a pattern matches. A case
runs the steps "Open the branch of the run", "Take the result of the agent", "Check the result against the
boundary", and the three new steps in order, and reads the outputs, the file of the reason, the commits, and the
files of the run. The class `Steps` reads both files for check 1. The class `Run` holds checks 2 to 10; the older
Charter of check 9 is a copy of the scripts whose `charter_run.py` has no command `private`. The class `Texts` reads
the manifests and the documents for check 11. Check 12 is the list `SHARED` of
`tests/test_run_calls_the_commands.py`. The changes of the existing tests are step 8.
