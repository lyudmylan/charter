# Plan: a fault of form in the intent goes back to the planner one time (#181)

Intent: `intents/second-try-of-the-planner.md`, checks 1 to 8.
The intent, the plan, and the code reach the leader together.

## Steps

1. `charter/scripts/charter_run.py`: the reader of the automatic checks and the rule of a proof move here
   from the script of the review; `form_fault` gives the one sentence of a fault; `planned` refuses with it;
   `put_back` holds the lines that put the folder back; the command `form`; the brief of the second try; the
   lines of tests in the brief of the planner, with `--root`.
2. `charter/scripts/charter_review.py`: reads the rule from the script of the run.
3. `.github/workflows/run.yml` and `charter/templates/run.yml`: `--root .` for the brief of the planner, the
   step of `form`, the step of the second try, the result of the second try for `planned`, and the third
   result for the record and the outcome.
4. `docs/contract.md`: the section "A planned run".
5. `tests/product.py`: the scenario "planned run" shows the second try.
6. Both manifests: 0.3.36.

## Files

- `charter/scripts/charter_run.py`, `charter/scripts/charter_review.py`
- `.github/workflows/run.yml`, `charter/templates/run.yml`
- `docs/contract.md`
- `tests/test_second_try.py`
- `tests/test_run.py`: the list of the steps, and the count of the steps that may fail
- `tests/product.py`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/second-try-of-the-planner.md`, `plans/second-try-of-the-planner.md`

## Tests

`tests/test_second_try.py`: the classes `Form`, `Proof`, `Brief`, `Workflow`, `Texts`. Each test cites the
intent and the number of its check. `Form` and `Proof` use the helpers of `tests/test_planner.py` and
`tests/test_first_runs.py`, without their tests. `Workflow` runs the steps of the workflow with `bash -e`
and a fake planner. `Brief` reads the pattern of a test line from `tests/test_intents.py`; that file does not
change. No test calls the code host, and no test runs an agent.

## Choices

- The check before the developer is a script of Charter, and not the quality checks of the repo. Those
  checks run code of the repo, and no step of the workflow runs a file of the folder after an agent wrote in
  it. A rule that only a test of the repo holds reaches the planner another way: the brief shows lines of
  tests from the intents of the repo. The run of this repo that stopped named each test with no class; the
  shown lines hold the class.
- The second try starts from a folder that the script put back, with the file of the planner as its one
  file. So the second try starts as the developer does: no change of the first try stays, except in a file
  that git ignores.
- The fault in the brief is a sentence of the script with the numbers of checks. No word of the planner
  moves into a brief as an instruction.
- One fault for a file, and not a list. A file that lacks a heading has no part of the checks that a script
  can read, so the heading comes first; the second try can still end with the other fault, and then the run
  stops.
- One second try, and none in an answer. An answer keeps the intent of before, so a fault there stops no
  run.
- The script does not ask for one automatic check or more. An intent with manual checks alone is a
  question for the reviewer of intents.
