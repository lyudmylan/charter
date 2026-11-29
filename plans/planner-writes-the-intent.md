# Plan: a planner writes the intent of a work item, and a developer builds it (#143)

Intent: `intents/planner-writes-the-intent.md`, checks 1 to 11.
The intent, the plan, and the code reach the leader together, and the merge of the leader approves the three.

## Steps

1. `charter/scripts/charter_run.py`: `ready` gives a planned run and a planned work item; the brief of the
   planner and the brief of its answer; the command `planned`, which takes the file of the planner, puts
   the folder back, and puts the intent at its path; `text` with the line `Done:` and the section for the
   leader first; `record` and `outcome` with the results of two agents; a command that gives the text of
   an issue with the line `Intent:` added.
2. `charter/scripts/charter_gate.py`: the gate `boundary` with the planned intent and the copy of its
   content.
3. `charter/templates/run.yml` and `.github/workflows/run.yml`: the steps of the planner and of the script,
   in a run and in an answer; the gate with the planned intent; the line `Intent:` on the issue.
4. `charter-practices/skills/tracker/SKILL.md`, `docs/contract.md`, `docs/product.md`, `docs/decisions.md`,
   `AGENTS.md`, `charter/templates/AGENTS.md`.
5. `tests/product.py`: the scenario "planned run".
6. Both manifests: 0.3.24.

## Files

- `charter/scripts/charter_run.py`, `charter/scripts/charter_gate.py`
- `charter/templates/run.yml`, `.github/workflows/run.yml`
- `charter-practices/skills/tracker/SKILL.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `AGENTS.md`, `charter/templates/AGENTS.md`
- `tests/test_planner.py`, `tests/product.py`, and each older test that pins a line which this change moves
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/planner-writes-the-intent.md`, `plans/planner-writes-the-intent.md`

## Tests

- `tests/test_planner.py`: the classes `Ready`, `Briefs`, `Planned`, `Boundary`, `Summary`, `Record`,
  `Workflow`, `Texts`, with the nine tests that the intent names.
- `tests/product.py`: the steps of the scenario "planned run".

## Choices of the author that the leader confirms with the merge

- The planner and the developer work in one run, and the reviewers read the intent in the change request.
  The issue #143 named the order planner, review, developer; that order costs one more change request.
- The path of a planned intent comes from the number of the issue, so that code knows it before the
  planner starts. A person can rename the file later, with the line of the issue.
- The planner never writes into `intents/`. It writes one file in the folder of the run, and a script puts
  it at its path. So the settings of the boundary stay as they are.
- The workflow adds one line to the text of the issue of a planned run. It is the first time that the
  factory changes the text of an issue.

## What this change does not show

No test runs an agent. Check 11 is the first real planned run.
