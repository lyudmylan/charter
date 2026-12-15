# Intent: a person sees the lines of a check of a local run while it runs, in the order of the events, and chooses the model of the agent of a local run in the contract

Work item: #273. Approval: the merge of the change request that carries this file and its code.

## Goal

A person sees the lines of a check of a local run while it runs, in the order of the events, and chooses the model of
the agent of a local run in the contract.

## In scope

- The reason, from the issue: the first real setups of the local factory found two gaps. A check of a real repo took
  16 minutes and printed nothing until its end, so a person cannot tell a slow check from one that hangs; at its end
  the output held all of the standard output first and then all of the error output, so the order of the log is not
  the order of the events. The agent of a local run starts with no option for the model, so it runs on the default
  model of the person, and the cost of a run follows a setting that Charter does not see; the reviewer of a local run
  already reads its model from the contract (`models.code_reviewer`, through `model_of` of `charter_gate.py`).
- The output of a check of a local run, step 5 of "The local run" (`checks` of `charter/scripts/charter_local.py`):
  the step of each check command runs with its standard output and its error output joined into one stream (the
  error output goes into the standard output of the step, as `stderr=subprocess.STDOUT` does), and the program reads
  that stream line by line and writes each line to its own standard output, flushed, when the command writes it, so
  the lines stand in the order of the events and a person sees each line before the command ends. The line
  `local run: check: <command>` before each command stays. The program still keeps the whole output of the command
  in memory for its decision: the exit code decides "failed check" as today, and the reason of the record names the
  command and its exit code as today. A line that the command ends without a line break is still written. The end of
  a step is the end of today: the folder of the step goes, and each process of its group ends, also when a signal
  ends the program; a process that the check left in the background cannot hold the stream open after the end of its
  step.
- The same for `charter-container --contract FILE --root CLONE checks` (`checks` of
  `charter/scripts/charter_container.py`): between the line `check: <command>` and the line of its result, each line
  of the joined stream of the command is written when the command writes it, in the order of the events. Its lines
  `check: <command>: pass` and `check: <command>: fail (exit code <N>)`, its exit codes, its refusals, and `--print`
  are as today.
- One function of `charter_container.py` runs a step with its output joined and written line by line while the step
  runs, and returns the exit code and the whole output; the check of `charter-local` and `charter-container checks`
  both call it, beside `run_launch`, so the two cannot drift apart. `run_launch` with `capture_output` stays for the
  steps that read their output at the end (the verdict of a local run, `check_results`, and the reviewer).
- The model of the agent of a local run: each start of the agent by `charter-local`, the agent of the run (step 4),
  the turn of a correction of private material (step 6), and the agent of each answer of a local run
  (`charter-local --answer`), passes `--model <name>` to `claude`, with the value of `models.developer` of the contract
  of the person, as the run on the code host passes the model of the developer to the agent that builds and to each
  answer. The value is read from the effective contract of the start; the contract check already refuses a value
  that is not of the form of a model name, so the value cannot be a second flag. With no value of `models.developer`
  in the contract, `claude` gets no option `--model`, as today, and runs on the default model of Claude Code of the
  person; the default of Charter, `claude-opus-5-5`, does not hold for a local run, since the person did not choose it.
  The arguments of `claude` are the same for both kinds of the isolation, `container` and `sandbox-runtime`.
- The record of a run of `charter-local` (`records/<stamp>-issue-<N>.json`), and so the record of each answer, which
  extends it, holds one more field `model`: the value of `models.developer` that the contract gave, or `null` when it
  gave none. The record of a review is as today.
- `docs/contract.md`: in "The local run", step 4 names `--model` with the value of `models.developer` and says that
  with no value `claude` gets no `--model` and runs on the default model of the person; step 5 says that the output of
  each check is one stream, the error output joined into the standard output, printed line by line while the check
  runs, in the order of the events; the paragraph of the record names the field `model`, or `null`. In "The answers of
  a local run", one sentence says that each answer runs on the same model. In "The isolation of a local run", the
  paragraph of `checks` says that the output of each command is one stream, printed while it runs. The row of
  `models.planner`, `models.developer` of the table of the fields says that a local run reads `models.developer`, and
  that with no value the agent of a local run runs on the default model of the person, not on `claude-opus-5-5`.
  Each new sentence names the next version.
- `docs/product.md`: one sentence of the local run says that the output of a check is shown while it runs, in the
  order of the events, and that the agent of a local run runs on `models.developer` of the contract of the person,
  else on the default model of the person.
- `docs/decisions.md`: one row in the group of the rows of the local run, with the date of the work: the output of a
  check is one joined stream printed line by line, so a person can tell a slow check from one that hangs and reads
  the events in their order, and no time limit for a check; the agent of a local run reads `models.developer` and,
  with no value, keeps the default of the person and not the default of Charter, since the cost of a run follows the
  choice of the person.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same next version after 0.5.2.
- A new test file `tests/test_output_and_model_of_a_local_run.py`, with the stand-in `srt`, the stand-in `claude`,
  the fake `docker`, and the fake `gh` of the existing tests of the local run and of its isolation; no test starts a
  real runtime, a real container tool, `claude`, or the code host.
- The product test, `tests/product.py`: new steps in the scenario "a local run".

## Out of scope

- A time limit for a check.
- The model of the agent of a run on the code host: the workflow reads it already.
- The model of the reviewer of a local run: it reads `models.code_reviewer` already.
- The output of the verdict of a local run (`charter-local --verdict`): it keeps its lines of today, one result line
  for each command and the tail of a failed one.
- The output of the agent and of the reviewer of a local run: they write a result, not lines of a check.
- A default model of Charter for a local run, and a new field of the contract.
- A change of a workflow file, of the contract `charter.toml`, of `AGENTS.md`, or of any file under the closed paths:
  `CLAUDE.md`, `intents/**`, `.github/**`, and `.claude/**`. A run does not change one.
- A change of the recipe of the image of the kind `container`: its hash stays, so no person builds an image again.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. Each is automatic; this work item has no manual check.

## Automatic checks

1. With the kind `sandbox-runtime` and a check command that writes `one` to its standard output, `two` to its error
   output, and `three` to its standard output, each flushed in that order, the standard output of `charter-local`
   holds the lines `one`, `two`, `three` in that order after the line `local run: check: <command>`, and its error
   output holds none of them; the same with the kind `container` and the fake `docker`, which writes the same three
   lines for `--check`.
   test: `tests/test_output_and_model_of_a_local_run.py::Checks.test_the_output_of_a_check_is_one_stream_in_the_order_of_the_events`
2. A check command that writes the line `started`, then waits until a file exists, and then ends: the test reads the
   standard output of `charter-local` while it runs, sees the line `started` before it makes the file, then makes the
   file, and the run goes on to its end; with no file made within a limit of the test, the test fails. A check that
   ends with exit code 3 still gives the outcome "failed check" and the reason of today, with the command and the
   exit code 3, and a last line with no line break is still printed.
   test: `tests/test_output_and_model_of_a_local_run.py::Checks.test_each_line_of_a_check_shows_while_the_check_runs`
3. `charter-container --contract FILE --root CLONE checks` with the kind `sandbox-runtime`: the lines of the command of
   check 1 stand in the order `one`, `two`, `three` between the line `check: <command>` and the line
   `check: <command>: pass`; the command of check 2 shows its line `started` before the test makes the file; a
   command that fails with exit code 3 gives the line `check: <command>: fail (exit code 3)` and the exit code 3.
   test: `tests/test_output_and_model_of_a_local_run.py::Checks.test_the_command_of_the_checks_prints_each_line_while_it_runs`
4. A check command that leaves a process running in the background, with its output on the stream: the step ends,
   its folder goes, the process is ended, and the run goes on; the output of the check holds its lines.
   test: `tests/test_output_and_model_of_a_local_run.py::Checks.test_a_process_left_by_a_check_holds_no_stream_open`
5. With `models.developer = "claude-sonnet-5-5"` in the contract of the person, the stand-in `claude` of the agent of
   the run gets `--model claude-sonnet-5-5`, for the kind `sandbox-runtime` and for the kind `container`; the turn of a
   correction of private material and the agent of an answer (`charter-local --answer`) get the same; the steps of the
   checks get no `--model`; the record of the run and the record of the answer hold `"model": "claude-sonnet-5-5"`.
   test: `tests/test_output_and_model_of_a_local_run.py::Model.test_the_agent_runs_on_the_model_of_the_contract`
6. With no table `[models]` in the contract of the person, the arguments of `claude` for the agent of the run hold no
   `--model` and are the arguments of today, and the record holds `"model": null`; with `models.code_reviewer` only,
   the agent still gets no `--model`, and the reviewer keeps the model of today.
   test: `tests/test_output_and_model_of_a_local_run.py::Model.test_no_model_in_the_contract_starts_the_agent_as_today`
7. `docs/contract.md` names in "The local run" `--model` with `models.developer`, the default model of the person
   with no value, the output of a check as one stream printed while it runs, and the field `model` of the record, each
   with the version of both manifests; "The answers of a local run" names the model of the answer; "The isolation of
   a local run" names the one stream of `checks`; the row of `models.developer` names the local run; `docs/product.md`
   and `docs/decisions.md` hold their sentences; both manifests name the same version after 0.5.2; the hash of the
   templates of the recipe of the image is the hash of the version 0.5.2.
   test: `tests/test_output_and_model_of_a_local_run.py::Texts.test_the_documents_and_the_version`
8. The existing tests still pass, among them the tests of the local run, of its isolation, of the setup of a sandbox
   run, of the verdict of a local run, and of the model of each role.
   command: `python3 -m unittest discover -s tests`
9. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
10. The product test passes, and its scenario "a local run" shows the change: the step "a local run, the model" runs
   `charter-local --issue` with a contract of the person that holds `models.developer = "claude-sonnet-5-5"`, finds that
   the fake `docker` got `--model claude-sonnet-5-5` for the agent and that the record holds
   `"model": "claude-sonnet-5-5"`; the step "a local run, the order of a check" finds the lines of a check command that
   writes to both streams in the order of the events in the output of `charter-local`; the steps of today still pass,
   with the record of the run of today holding `"model": null`.
   command: `python3 tests/product.py`

## Manual checks

None.
