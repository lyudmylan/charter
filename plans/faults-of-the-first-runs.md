# Plan: an answer on a planned run goes on when the planner gives no whole intent (#168)

Intent: `intents/faults-of-the-first-runs.md`, checks 1 to 6.
The intent, the plan, and the code reach the leader together, and the merge approves the three.

## Steps

1. `charter/scripts/charter_review.py`: the path of a test without a mark of a sentence at its end.
2. `charter/scripts/charter_run.py`: the two briefs of the planner; the command `planned` in an answer with
   no whole intent; the first lines of a wrong file in the log; one sentence of the brief of the small
   points.
3. `docs/contract.md`: the part on a planned run.
4. Both manifests: 0.3.31.

## Files

- `charter/scripts/charter_review.py`, `charter/scripts/charter_run.py`
- `docs/contract.md`
- `tests/test_first_runs.py`, and each older test that pins a line which this change moves
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/faults-of-the-first-runs.md`, `plans/faults-of-the-first-runs.md`

## Tests

`tests/test_first_runs.py`, one class for each part: `Paths`, `Briefs`, `Answer`, `Texts`. Each test cites
the intent and the number of its check. No test calls the code host, and no test runs an agent.

## Choices

- The intent of before stays, and the answer goes on. The developer can still answer the findings on the
  code, and a blocked answer leaves the loop open with no agent on it.
- The answers of the planner are left out in that case: they describe corrections that are not in the
  intent of before.
- No change to the workflow files: the command decides, and the steps stay as they are.
