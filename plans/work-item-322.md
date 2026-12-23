# Plan: the cost in the record of a run of several parts is the last total that the agent reports (#322)

Intent: `intents/work-item-322.md`, checks 1 to 8.

## The cause

`agent_result` of `charter/scripts/charter_run.py` (work item #315) sums `num_turns`, `duration_ms`, and
`total_cost_usd` over each result of one output. The page on cost tracking of the Agent SDK says that
`total_cost_usd` is the running total of the whole call, so the sum counts the earlier parts again.

The models: `agent_result` already builds `modelUsage` as a dict comprehension over the results in order, so a later
result overwrites the value of a name that an earlier result named: the union of the names, with the values of the
last result that names each. The code keeps it; the new test checks it.

The local run: `Record.number` and `ReviewRecord.number` of `charter/scripts/charter_local.py` sum over the starts
of an agent (the run and its turn of correction, the tries of the reviewer, the second read): each start is its own
call, so these sums stay. `numbers` of `charter_run.py` sums over the `--agent` files and stays.

## Steps

1. `charter/scripts/charter_run.py`, `agent_result`: for more than one result, the turns and the duration stay the
   sums over the results that hold a number; the cost is the last value above zero, in the order of the output; when
   no value is above zero, the last value that a result holds (zero stays zero); when no result holds one, no key.
   The docstring says the rule and names the page. `numbers` gets a docstring that names the sum over the files.
2. `docs/contract.md`: "The record of a run" and the part of the records of a local run say the new rule (version
   0.5.25), with the name of the page and what it says; over more `--agent` files and more starts, the sum.
3. `docs/product.md`: the sentence of the records of a local step: the turns and the duration summed over each part,
   the cost the last total that the agent reports.
4. `docs/decisions.md`: a new row H5 after H4, with the choice, the reason, and an outcome that the turns and the
   duration wait for a real output of two parts.
5. Both manifests: version 0.5.25.

## Tests

- New `tests/test_cost_of_a_run_is_the_last_total.py`:
  - `Cost.test_the_cost_of_one_output_is_its_last_total` (check 1),
  - `Cost.test_the_cost_of_more_outputs_is_the_sum_of_their_totals` (check 2),
  - `Local.test_the_record_of_a_run_of_two_parts_holds_the_last_total` (check 3, with the wrapper of the fake docker
    of `tests/test_real_numbers_of_a_run.py` over the stand-in tools of `tests/test_local_run.py`),
  - `Texts.test_the_version_and_the_documents` (check 4).
- Existing tests whose expected cost changes to the last total (check 5):
  - `tests/test_real_numbers_of_a_run.py::Sum.test_the_numbers_are_the_sums_over_each_part_of_the_work`: 0.35
    becomes 0.25; the line `Run:` and the comment of the outcome 0.60 become 0.50.
  - `tests/test_real_numbers_of_a_run.py::Local.test_a_run_of_two_parts_holds_the_sum`: 0.1 + 0.42 becomes 0.42.
- An existing test that reads the changed documents and does not change (check 5):
  - `tests/test_real_numbers_of_a_run.py::Texts.test_the_version_and_the_documents`: `docs/product.md` no longer says
    that the cost is summed; the test asks for the measured time only, as before, so it must still pass on the new
    text, and the wrapped lines keep the phrase "measured time of the step" on one line.
- `tests/product.py`, the scenario "the real numbers of a run of an agent": the second result holds the running total
  0.30 after 0.05; the record and the line `Run:` name 0.30; turns 5 and the duration stay (check 7).

## Files to change

- `charter/scripts/charter_run.py`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `tests/test_cost_of_a_run_is_the_last_total.py` (new), `tests/test_real_numbers_of_a_run.py`, `tests/product.py`
- `plans/work-item-322.md` (this plan)
