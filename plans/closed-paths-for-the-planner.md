# Plan: the planner of a run knows the paths that are closed to the run (#186)

Intent: `intents/closed-paths-for-the-planner.md`, checks 1 to 6.
The intent, the plan, and the code reach the leader together.

## Steps

1. `charter/scripts/charter_run.py`: a reader of the closed paths from the settings of the run, the part of
   the brief of the planner, and the option `--settings` of `brief`. The option cannot run with no `--root`.
   Settings that close paths, none of them under the folder of the repo, give one line in the log.
2. `.github/workflows/run.yml` and `charter/templates/run.yml`: the step that writes the brief of the planner
   gives the settings in a first run.
3. `docs/contract.md`: the commands and step 2 of the planned run.
4. `tests/product.py`: the scenario "planned run" shows the closed paths in the brief.

## Files

- `charter/scripts/charter_run.py`
- `.github/workflows/run.yml`, `charter/templates/run.yml`
- `docs/contract.md`
- `tests/test_closed_paths.py`
- `tests/test_second_try.py`: one line that holds the command of the step
- `tests/product.py`
- `intents/closed-paths-for-the-planner.md`, `plans/closed-paths-for-the-planner.md`

## Tests

`tests/test_closed_paths.py`: the classes `Reader`, `Brief`, `Workflow`, `Texts`. Each test cites the intent
and the number of its check. `Reader` builds the settings with `boundary_settings` of the contract checker,
as `tests/test_boundary.py` does. `Workflow` runs the steps of the workflow with `bash -e` and a fake
planner. No test calls the code host, and no test runs an agent.

## Choices

- The paths come from the settings of the run, and not from a second read of the contract. The settings are
  what the run enforces, and the step that writes the brief holds no organization source.
- The reader takes the edit rules, which hold the patterns of the contract, and not the list of the sandbox,
  which holds each file that a pattern matches today.
- The planner stops the run, and no script reads the intent for closed paths. A check of an intent names a
  test, not the files that the work changes, so a script cannot know them. The gate `boundary` still fails a
  changed closed path after the developer.
- The run ends as blocked and holds the milestone, as each run that stops. A person builds the work item, or
  changes the issue.
- No new version here: the change request of #137 is open with 0.3.38 and merges after this one.
