# Intent: the cost in the record of a run of several parts is the last total that the agent reports, and no part is counted two times

Work item: #322. Approval: the merge of the change request that carries this file and its code.

## Goal

The cost in the record of a run of several parts is the last total that the agent reports, and no part is counted
two times.

## In scope

- The reason, from the issue: work item #315 made the reader of the result of an agent (`agent_result` of
  `charter/scripts/charter_run.py`) sum the turns, the duration, and the cost over each result of one output. The
  page on cost tracking of the Agent SDK in the documentation of Claude Code says that `total_cost_usd` and
  `modelUsage` carry the running total of the whole call so far, that a call can yield more than one result, each
  with the running total of the call, and that a reader reads the last nonzero value. So a sum of the cost over two
  results of one output counts the first part two times, and the measure of a list and the cost report of a
  milestone name a cost that is too high. The issue was found in the review of the change request of #315, on
  2026-12-22.
- The cost of one output. In `agent_result`, for one output with more than one result, the cost
  (`total_cost_usd`) of the whole is the last value above zero of the results, in the order of the output, and not
  the sum. When no result holds a value above zero, the cost is the last value that a result holds (so a cost of
  zero stays zero); when no result holds a cost, the whole holds none, as today. A value that is no number counts
  for nothing, as today (`number_of`).
- The models of one output. The models (`modelUsage`) stay the union of the names of the models of each result; the
  value of each name is the one of the last result that names it, since these values are running totals too. The
  plan says whether the code of today already does this and, when it does, keeps it and tests it.
- More than one output. Over more than one output file (more than one `--agent` of `charter_run.py record` and
  `charter_run.py outcome`, and the starts of an agent of one local step, such as the two tries of the reviewer or a
  turn of a correction), the cost stays the sum over the files (`numbers` of `charter_run.py` and the records of
  `charter/scripts/charter_local.py`), as before #315: each start of an agent is its own call with its own total.
- One output with one result gives the same numbers as today.
- The turns and the duration of one output stay the sums over each result, as #315 made them, until a real output of
  two parts shows a different thing. A failure and the final text stay those of the last result.
- The code host: the run on the code host calls the same reader through `charter_run.py record` and
  `charter_run.py outcome`, so its line `Run:` and the comment of the outcome get the new cost with no change of a
  workflow file. The form of the line `Run:` does not change.
- The documents. `docs/contract.md`, in "The record of a run" and in the part of the records of a local run, says the
  new rule: the turns and the duration are the sums over each result of one output, the cost is the last total
  above zero of one output (with the name of the page, the page on cost tracking of the Agent SDK of the
  documentation of Claude Code, and what it says), and over more than one output each number is the sum over the
  files; with the new version. The phrase "the sums over each result" may stay for the turns and the duration.
  `docs/product.md` says in the sentence of the records of a local step that names the sum of the cost the new
  rule: the turns and the duration summed over each part, the cost the last total that the agent reports.
  `docs/decisions.md` holds one new row in the group H (the plan names it, for example H5), after the row H4, with
  the choice (the cost of one output is its last total above zero; over more outputs the sum) and its reason (the
  page on cost tracking says the cost is a running total; a sum counts a part two times). Its outcome cell names that
  the turns and the duration wait for a real output of two parts. Row H4 stays.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.24.
- A new test file `tests/test_cost_of_a_run_is_the_last_total.py`, with outputs of two results whose cost is a
  running total, and the stand-in tools of `tests/test_local_run.py` (fake `gh`, fake `docker`, a stand-in agent
  whose output holds two results) for the local run.
- The existing tests whose expected cost was the sum over the results of one output change to the last total: the
  cost checks of `tests/test_real_numbers_of_a_run.py::Sum.test_the_numbers_are_the_sums_over_each_part_of_the_work`
  (for example 0.35 of two results with 0.1 and 0.25 becomes 0.25, and the line `Run:` and the comment of the
  outcome change with it), of `tests/test_real_numbers_of_a_run.py::Local.test_a_run_of_two_parts_holds_the_sum`, and
  any other test that the plan finds. The turns and the duration of these tests stay. The change request names each
  such test with one line.
- The product test: the scenario "the real numbers of a run of an agent" of `tests/product.py` changes so that the
  second result of its output holds the running total of the cost (for example `total_cost_usd` 0.30 after 0.05),
  and its record and its line `Run:` name that last total (0.30) and not the sum (0.35); its turns (5) and its
  duration stay the sums.

## Out of scope

- A change of the turns or of the duration.
- The tokens and the model of each step in the record.
- A change of the cost estimate.
- A change of a workflow file under `.github/` or of the template `charter/templates/run.yml`.
- A new field in a record or in the line `Run:`.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The automatic checks use stand-in tools: no model, no
network, and no code host. The manual check needs a real model and a network.

## Automatic checks

1. For one output with two results whose cost is a running total (a JSON list of messages and the lines of
   `stream-json`, with a cut last line too), `agent_result` gives the last total above zero as the cost, and the turns
   and the duration as the sums; a last result with a cost of zero or with no cost gives the last total above zero of
   an earlier result; an output whose results all hold zero gives zero; an output whose results hold no cost gives
   none; the models are the union of the names with the values of the last result that names each; an output with
   one result gives the numbers of today.
   test: `tests/test_cost_of_a_run_is_the_last_total.py::Cost.test_the_cost_of_one_output_is_its_last_total`
2. Over two `--agent` files, each with two results of running totals, `charter_run.py record` prints a line `Run:`
   whose cost is the sum of the last totals of both files and whose turns and duration are the sums over each
   result; `charter_run.py outcome` prints the same cost.
   test: `tests/test_cost_of_a_run_is_the_last_total.py::Cost.test_the_cost_of_more_outputs_is_the_sum_of_their_totals`
3. A local run whose stand-in agent prints an output with two results of running totals writes a record whose
   `cost_usd` is the last total and whose `turns` and `duration_seconds` are the sums over both results.
   test: `tests/test_cost_of_a_run_is_the_last_total.py::Local.test_the_record_of_a_run_of_two_parts_holds_the_last_total`
4. Both manifests name the same version after 0.5.24; `docs/contract.md` names the last total of the cost, the page
   on cost tracking of the Agent SDK, and that version; `docs/decisions.md` holds the new row of the group H;
   `docs/product.md` names the last total of the cost and no longer says that the cost is summed over each part.
   test: `tests/test_cost_of_a_run_is_the_last_total.py::Texts.test_the_version_and_the_documents`
5. The existing tests still pass, with the expected cost of the tests that the scope names changed to the last total.
   command: `python3 -m unittest discover -s tests`
6. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
   patterns.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
7. The product test passes. Its scenario "the real numbers of a run of an agent" shows the change: the stand-in agent
   prints two results whose second one holds the running total of the cost, and the record of `charter-local --issue`
   and the line `Run:` of `charter-run record` name that last total and the sums of the turns. The scenario
   "a local run" still passes.
   command: `python3 tests/product.py`

## Manual checks

8. On a test repo of a person, one real local run of an issue whose work has more than one part (more than one
   result in the output of the agent): the cost of the record is the last total above zero of the results in the
   output of the run, and the turns and the duration of the record agree with the results in that output (the sums,
   or, when the output shows that they are running totals too, the leader records that). The outcome goes into the
   new row of the group H of `docs/decisions.md`, in its own change request. who: the leader, or the session of the
   leader with the word of the leader. Not automatic: the check needs a real model, a network, and the isolation of
   the contract of the person (the sandbox runtime or a container engine), which a run of an agent does not have.
