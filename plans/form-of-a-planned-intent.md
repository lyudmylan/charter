# Plan: the intent of a planned run holds each heading of the template (#179)

Intent: `intents/form-of-a-planned-intent.md`, checks 1 to 7.
The intent, the plan, and the code reach the leader together.

## Steps

1. `charter/scripts/charter_run.py`: the six headings as one value, a reader of the missing headings, the
   check of `planned` with it, the reason, and item 4 of the brief of the planner.
2. `docs/contract.md`: step 3 of the planned run, and the paragraph on an answer with no whole intent.
3. The samples of an intent of a planner in the older tests and in the product test: each heading.
4. Both manifests: 0.3.35.

## Files

- `charter/scripts/charter_run.py`
- `docs/contract.md`
- `tests/test_planned_form.py`
- `tests/test_planner.py`, `tests/test_first_runs.py`, `tests/product.py`: the samples and the reason
- `tests/test_points_of_the_reviews.py`: one line reads the form of the template with the new reader
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/form-of-a-planned-intent.md`, `plans/form-of-a-planned-intent.md`

## Tests

`tests/test_planned_form.py`: the classes `Form`, `Brief`, `AnswerForm`, `Texts`. Each test cites the intent
and the number of its check. `Form` and `AnswerForm` use the helpers of `tests/test_planner.py` and
`tests/test_first_runs.py`, without their tests. No test calls the code host, and no test runs an agent.

## Choices

- The script asks for all six headings, and not only for the two parts of the checks. One rule, "the
  headings of the template", is the rule that the brief gives to the planner, and a test holds the two
  lists together.
- A missing heading ends a first run as blocked, with no second try of the planner. The stop costs the turns
  of the planner and not those of the developer; a second try needs its own design.
- An empty part keeps its heading, with the line `None.`. So a reader of an intent finds each part at its
  heading, and the test of the intent files of this repo passes.
