# Plan: a small point of a review is corrected before the merge, and the rest goes to one issue (#157)

Intent: `intents/small-points-of-a-review.md`, checks 1 to 9.
The intent, the plan, and the code reach the leader together, and the merge approves the three.

## Steps

1. `charter/scripts/charter_facts_github.py`: the fact that an answer on the small points ran, from the
   comments of the account of the workflow on the change request.
2. `charter/scripts/charter_gate.py`: the command `answer` starts the answer on the small points and prints
   one more line that names it.
3. `charter/scripts/charter_run.py`: the brief of the small points; the line `Moved:` among the answer
   lines; the count line in the comment of the answer and in the text of the change request; a command
   that prints the moved points of the answers as lines for the issue.
4. `charter/scripts/charter_milestone.py`: a command that puts the moved points into the issue of the small
   points of the milestone of a work item, or makes that issue; `next` takes that issue last.
5. `charter/templates/run.yml` and `.github/workflows/run.yml`: the brief by the kind of the answer; no
   planner in an answer on the small points; the step that moves the points, after the push and before
   the comment of the answer; the comment holds the line `Small points:` only when that step passed.
6. `charter-practices/skills/review-loop/SKILL.md`, `docs/contract.md`, `docs/product.md`,
   `docs/decisions.md`, `AGENTS.md`, `charter/templates/AGENTS.md`.
7. `tests/product.py`: the scenario "small points".
8. Both manifests: 0.3.27.

## Files

- `charter/scripts/charter_facts_github.py`, `charter/scripts/charter_gate.py`,
  `charter/scripts/charter_run.py`, `charter/scripts/charter_milestone.py`
- `charter/templates/run.yml`, `.github/workflows/run.yml`
- `charter-practices/skills/review-loop/SKILL.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `AGENTS.md`, `charter/templates/AGENTS.md`,
  `README.md` for the list of the commands
- `tests/test_small_points.py`, `tests/product.py`, and each older test that pins a line which this change
  moves
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/small-points-of-a-review.md`, `plans/small-points-of-a-review.md`

## Tests

`tests/test_small_points.py`, one class for each part: `Decision`, `Briefs`, `Answers`, `Moved`, `Order`,
`Workflow`, `Texts`. Each test cites the intent and the number of its check. No test calls the code host,
and no test runs an agent.

## Choices

- One answer for each change request, after the loops close. A second one would start a loop on notes,
  which has no end: each round of a reviewer can give new notes.
- The agent decides what moves. A script that copies each note to the issue fills it with points of form.
- The issue of the small points waits for the approval of the leader as each work item. A step can make
  the issue, and only the leader starts the work on it.
