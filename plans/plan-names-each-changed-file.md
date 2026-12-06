# Plan: a change request of a run does not stop for a changed file that its plan does not name (#209)

Intent: `intents/plan-names-each-changed-file.md`, checks 1 to 3 and the manual check 1.
The boundary closes the scripts to a run with no person, so a person builds this here.

## Steps

1. `charter_run.py`: one sentence in the brief of a first run, in the brief of an answer, and in the brief of the
   answer on the small points.
2. `docs/contract.md`: the rule in the steps of a run and in the steps of an answer.
3. Both manifests: 0.3.50.
4. `tests/product.py`: one more expected text in the scenario "a point left on the intent".

## Files

- `charter/scripts/charter_run.py`
- `docs/contract.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_plan_names_each_changed_file.py`, `tests/product.py`
- `intents/plan-names-each-changed-file.md`, `plans/plan-names-each-changed-file.md`

## Tests

`tests/test_plan_names_each_changed_file.py`: the classes `Brief` and `Texts`. Each test cites the intent and the
number of its check. `Brief` runs the command `brief` for each kind of brief.

`tests/product.py`: the step that reads the brief of the scenario "a point left on the intent" expects the
sentence too.

## Choices

- A sentence in the briefs, and no script. The plan is a text of the agent, and a script that edits its list of
  files would need a fixed form of each plan.
- The sentence gives the reason, the finding of the reviewer of the code. An agent that knows why a rule
  exists follows it in a case that the rule does not name.
- The brief of a first run gets the sentence too. The same finding can come in round 1, and each round that it
  uses is one round less for a real fault.
- No row in the decisions: the rule that the plan names each changed file exists since the reviewer of the
  code compares them. This work item only tells it to the agent.
- `docs/product.md` does not change: it does not describe the text of a brief.
