# Plan: at the limit of review rounds, one start by a person runs one more answer of the agent (#211)

Intent: `intents/answer-at-the-limit.md`, checks 1 to 8 and the manual check 1.
The boundary closes the scripts to a run with no person, so a person builds this here.

## Steps

1. `charter_gate.py`, `answer_state`: the limit refuses an answer of an open loop only for the factory. A start
   by a person at the limit gives the reason `answer_start_limit`. The answer on the small points keeps the limit
   for each start.
2. `charter_gate.py`, the verdict: the function `answer_at_limit` and the line `answer_person_limit` in the
   reasons, after the line on the small points that did not start.
3. `docs/contract.md`: the conditions of an answer, the conditions of the answer on the small points, the review
   loop, and the reviewer of the code. `docs/product.md`: one sentence. `docs/decisions.md`: the row E28.
4. Both manifests: 0.3.51.
5. `tests/product.py`: the scenario "the answer at the limit".
6. Two older tests follow the change: `tests/test_answer.py` expected that the limit holds for a person, and
   `tests/test_milestone.py` counts the last rows of the group E of the decisions.

## Files

- `charter/scripts/charter_gate.py`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_answer_at_the_limit.py`, `tests/product.py`, `tests/test_answer.py`, `tests/test_milestone.py`
- `intents/answer-at-the-limit.md`, `plans/answer-at-the-limit.md`

## Tests

`tests/test_answer_at_the_limit.py`: the classes `Decision`, `Verdict`, and `Texts`. Each test cites the intent
and the number of its check. `Decision` runs the command `answer` on the facts of a change request of a run
whose reviewer of the code is open at round 3 of 3. `Verdict` runs the command `verdict` on the facts of a
planned run, in a contract with the approver `agent` in the low tier and the flag `review.code_blocks` true.

`tests/product.py`: the scenario "the answer at the limit", three steps through the commands of the plugin.

`tests/test_answer.py`: one test expected `start=false` for a person at the limit. It now expects `start=true`
and the words of the start at the limit; check 1 asks for that. Each other assertion of the test stays.

`tests/test_milestone.py`: the window of the last rows of the group E goes from 13 to 14 for the row E28; check 7
asks for that row.

## Choices

- A start by a person, and no higher limit. A higher limit also lets a loop that does not get better run
  longer, and one case gives no number for it. The start keeps the stop and the read of the person.
- The limit stays for the answer on the small points. At the limit with closed loops the verdict decides the
  merge at once, so a start by a person has no time to come first, and no stop needs it.
- The line of the verdict comes from the decision `answer_of` for a start by a person. So the line is there only
  when that start would run an answer: an open change request of a run, from this repo, with its issue open and
  each newest report on the head commit.
- No workflow changes. The job `decide` of the workflow `run` passes `--by person` for a start by hand with the
  number of a change request since the version of the answer.
- The words `a person decides` of the existing lines stay as they are. Tests and the logs of adopters hold them.
