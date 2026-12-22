# Intent: the record of a run of an agent names the real number of turns and the real duration of the step

Work item: #315. Approval: the merge of the change request that carries this file and its code.

## Goal

The record of a run of an agent names the real number of turns and the real duration of the step.

## In scope

- The reason, from the issue: a comparison of the records of 56 issues of a real repo with the times of a log
  showed turns and durations in the records that were lower than the real ones when the work of the agent had more
  than one part. The measure of a list and the cost report of a milestone rest on these numbers. The decision of the
  leader on 2026-12-17: yes.
- The cause. The plan finds the cause in the code and names it, with the function and the line. A first read: the
  reader of the result of the agent, `agent_result` of `charter/scripts/charter_run.py`, takes one result object of
  the output of `claude -p`, and of a list of messages only the last result message; each other result of the same
  output (each other part of the work of the agent) counts for nothing in `numbers`, in the records of
  `charter/scripts/charter_local.py`, and in the line `Run:`. The plan confirms or corrects this read.
- The output form. The plan checks in the documentation of Claude Code (the documentation of the headless mode and
  of the CLI, `--output-format` `json` and `stream-json`, with and without `--verbose`) which output form gives the
  numbers of each part of the work of an agent (`num_turns`, `duration_ms`, `total_cost_usd` of each result), and
  names the page and what it says. When the run has no way to read the documentation, the plan says so and names the
  forms that the reader accepts from the tool that is installed (`claude --help`) and from the tests.
- The sum. The reader of the result of an agent gives each result that the output holds: one JSON object, a JSON
  list of messages, and the lines of JSON of `stream-json` (one message on each line). The turns, the duration, and
  the cost are the sums over each result of each output, as they are today the sums over the files of more than one
  `--agent`. The models (`modelUsage`) are the union over each result. A result that fails (`agent_failed`) is judged
  on its last result, as today. A file that is missing, is no JSON, or holds no result counts for nothing, as today.
  One output with one result gives the same numbers as today.
- The local run. When the plan finds that the output form of today of a local run gives only the last part, the
  arguments of claude of each start of an agent of a local run (`CLAUDE_ARGS` of the developer and the answers, and
  `REVIEW_ARGS` of the reviewer) change to the form that gives each part, and each place that reads that output reads
  it through the same reader. Each record of a local step that names turns and a duration (the run, the review with
  its tries, the answer, the turn of the main branch) gets the sums.
- The measured duration. The program of a local run measures the time of each start of an agent itself, from the
  start of the step of the agent (before the isolation starts) to its end (after the process ends), with a clock of
  the computer that does not go back. The record of each local step that names `duration_seconds` holds, beside it,
  one new field (the plan names it, for example `measured_seconds`): the sum of the measured times of the starts of
  the agent of the step, in seconds, with the same rounding as `duration_seconds`. The field `duration_seconds` stays,
  with the sum that the agent reports. A record of today with no such field reads as before; the measure of a list
  reads the new field when it is present and else works as today.
- The code host. The run on the code host calls the same reader through `charter_run.py record` and
  `charter_run.py outcome`, so the line `Run:` of a change request and the comment of the outcome get the same sums
  with no change of a workflow file. The form of the line `Run:` does not change, and the facts collector reads it as
  today.
- The documents: `docs/contract.md` says that the turns, the duration, and the cost of a record and of the line
  `Run:` are the sums over each part of the work of the agent, names the output forms that the reader accepts, and
  names the new field of the measured time in the records of a local run, with the new version; `docs/product.md`
  says in one sentence that a record names the turns over each part and the measured time of the step;
  `docs/decisions.md` holds one row in its group (the plan names the group) with the choice (the sum over each result
  of the output; the measured time beside the reported duration) and its reason (the records of 56 issues).
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.20.
- A new test file `tests/test_real_numbers_of_a_run.py`, with the stand-in tools of `tests/test_local_run.py` (fake
  `gh`, fake `docker`, a stand-in agent whose output holds two results), and a new scenario of the product test
  `tests/product.py`, "the real numbers of a run of an agent".

## Out of scope

- The tokens and the model of each step in the record.
- A change of the cost estimate.
- A change of a workflow file under `.github/` or of the template `charter/templates/run.yml`: the template and the
  workflow of this repo must stay the same (a test checks it), and a run cannot change the workflow. When the plan
  finds that the output form of the workflow gives only the last part, or the measured time of the step on the code
  host needs a change of the workflow, the change request names this in one line, and a person makes that change in
  its own change request.
- A new field in the line `Run:`.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests use stand-in tools: no model, no network, and no
code host.

## Automatic checks

1. The reader of the result of an agent gives each result of an output: a JSON object, a JSON list of messages with
   two results, and lines of `stream-json` with two results; the turns, the duration, and the cost of
   `charter_run.py record` and `charter_run.py outcome` are the sums over both results and over each `--agent`; the
   models are the union; an output with one result gives the numbers of today; a missing file, a file that is no JSON,
   and an output with no result count for nothing.
   test: `tests/test_real_numbers_of_a_run.py::Sum.test_the_numbers_are_the_sums_over_each_part_of_the_work`
2. A local run whose stand-in agent prints an output with two results writes a record whose `turns`,
   `duration_seconds`, and `cost_usd` are the sums over both results, and the arguments of claude of the start are
   the output form that the plan names.
   test: `tests/test_real_numbers_of_a_run.py::Local.test_a_run_of_two_parts_holds_the_sum`
3. The record of a local run, of a review, of an answer, and of the turn of the main branch holds the measured time
   of the step beside `duration_seconds`: with a stand-in agent that waits a known time and reports a lower
   `duration_ms`, the measured field is at least the time of the wait, and `duration_seconds` is the reported sum; the
   record of the turn of the main branch holds `measured_seconds` of at least the wait and the sum of the reported
   turns; a record of today with no such field reads as before in the measure of a list.
   test: `tests/test_real_numbers_of_a_run.py::Measured.test_the_record_holds_the_measured_time_of_the_step`
4. Both manifests name the same version after 0.5.20; `docs/contract.md` names the sums over each part, the output
   forms, the field of the measured time, and that version; `docs/decisions.md` holds the row; `docs/product.md`
   names the measured time.
   test: `tests/test_real_numbers_of_a_run.py::Texts.test_the_version_and_the_documents`
5. The existing tests still pass. A test whose expected result changes (for example the case "a list of messages" of
   `tests/test_run.py::RunRecord.test_the_block_holds_the_numbers_of_the_agent_result`, which expects the last result
   only, and a check of a version that names 0.5.20 alone) is named in the change request with one line.
   command: `python3 -m unittest discover -s tests`
6. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
   patterns.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
7. The product test passes. Its new scenario "the real numbers of a run of an agent" shows the change: with a clone,
   a bare origin, a folder of a person, and the fake `gh` and fake `docker` of the scenario "a local run" on the path,
   `charter-local --issue` on a ready issue whose stand-in agent prints an output with two results writes a record
   whose turns are the sum of both results and that holds the measured time of the step; and
   `charter_run.py record` on the same output prints the line `Run:` with the same sum of the turns. The scenario
   "a local run" still passes.
   command: `python3 tests/product.py`

## Manual checks

8. On a test repo of a person, one local run of an issue whose work has more than one part: the turns and the
   duration of the record match the log of Claude Code of the run, and the measured time matches the time of the
   step in the output of `charter-local`. who: the leader, on a computer with the isolation of the contract of the
   person. Not automatic: the check needs a real model, a network, and the sandbox runtime or a container engine,
   which a run of an agent does not have.
