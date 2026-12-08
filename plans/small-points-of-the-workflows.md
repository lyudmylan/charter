# Plan: two log lines of the review of intents, one more test, and the paths closed to a read (#223)

Intent: `intents/small-points-of-the-workflows.md`, checks 1 to 8.
The boundary closes the workflows to a run with no person, so a person builds this here.

## Steps

1. `.github/workflows/review-intents.yml` and `charter/templates/review-intents.yml`, the same text in both:
   the step that posts prints the line of the second try when `first-record.json` exists, and the step of the
   first try prints the code of `close` when it is not 0 or 1.
2. `charter/scripts/charter_run.py`: the reader of the rules of an edit also reads the rules of a read. A new
   part of the brief of the planner names the paths closed to a read, after the paths closed to a write. The
   command `brief` gives both with `--settings` and `--root`. The help text of the command says it.
3. `docs/contract.md`: the part on the planner of a planned run, and the item on the second try of the
   reviewer of intents.
4. Both manifests: 0.3.57.
5. `tests/product.py`: two more expected texts in the step "planned run, the brief names the closed paths".

## Files

- `.github/workflows/review-intents.yml`, `charter/templates/review-intents.yml`
- `charter/scripts/charter_run.py`
- `docs/contract.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_small_points_of_the_workflows.py`, `tests/test_second_try_of_the_intent_reviewer.py`,
  `tests/product.py`
- `intents/small-points-of-the-workflows.md`, `plans/small-points-of-the-workflows.md`

## Tests

`tests/test_second_try_of_the_intent_reviewer.py`: two new tests in the class `Steps`, for checks 1 and 3. They
run the two steps with `bash -e`, as the older tests of that file do. The older test
`test_no_second_try_starts_in_each_other_case` gets one more assertion for check 2: the case "the command cannot
run" shows the line with the code 2, and each other case shows no such line. Its docstring names check 2 of this
intent. No assertion of it changes.

`tests/test_small_points_of_the_workflows.py`: the classes `Planner` and `Texts`, for checks 4 to 6. Each test
cites the intent and the number of its check.

Check 7 is the older test `test_the_second_run_of_the_reviewer`, which compares the two steps in the workflow
and in its template. It does not change.

`tests/product.py`: the expected texts of one step, for check 8.

## Choices

- The step that posts reads `first-record.json` to know that a second try started. The step of the first try
  writes that file only when a second try starts, so no new output of a step is needed.
- The line of the code names the code only when it is not 0. The code 0 is a complete report, and the step
  already says that no second try starts.
- The paths closed to a read come from the rules `Read(...)` of the settings, as the paths closed to a write
  come from the rules `Edit(...)`. The reader is the same function with the form of the rule as a parameter.
- The brief names no reason when the settings close paths to a read and none is under the folder of the repo.
  The contract checker writes each rule of a read under that folder, so the case does not come in use.
- No row in the decisions: no rule of the contract changes.
- `docs/product.md` does not change: it does not describe the text of a log line or of a brief.
