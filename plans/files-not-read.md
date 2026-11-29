# Plan: a report of the reviewer of the code that did not read each changed file does not close the review (#139)

Intent: `intents/files-not-read.md`, checks 1 to 8.
The intent, the plan, and the code reach the leader together, and the merge approves the three.

## Steps

1. `charter/scripts/charter_review.py`: a command for the report of the reviewer of the code. It reads the
   report and the file of the changed paths, and it holds the form of the line.
2. `charter/scripts/charter_facts_github.py`: the fact of the files not read, from the newest report of the
   reviewer of the code.
3. `charter/scripts/charter_gate.py`: the line of the code review, the decision on the merge, the decision
   on an answer, and the record, with the fact.
4. `charter/templates/review-code.yml` and `.github/workflows/review-code.yml`: the count of the files and
   the limit of the turns in the step of the tier; the command in the step that posts the report; one
   sentence in the prompt on the line.
5. `charter-practices/skills/change-review/SKILL.md`: the line and when to write each form.
6. `docs/contract.md`, `docs/product.md`, `docs/decisions.md`.
7. `tests/product.py`: the scenario "files not read".
8. Both manifests: 0.3.28.

## Files

- `charter/scripts/charter_review.py`, `charter/scripts/charter_facts_github.py`,
  `charter/scripts/charter_gate.py`
- `charter/templates/review-code.yml`, `.github/workflows/review-code.yml`
- `charter-practices/skills/change-review/SKILL.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `README.md` when it lists the commands of a
  script
- `tests/test_unread_files.py`, `tests/product.py`, and each older test that pins a line which this change
  moves
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/files-not-read.md`, `plans/files-not-read.md`

## Tests

`tests/test_unread_files.py`, one class for each part: `Report`, `Facts`, `Verdict`, `Workflow`, `Texts`.
Each test cites the intent and the number of its check. No test calls the code host, and no test runs the
reviewer.

## Choices

- The line is what the reviewer says. Code checks its form and that each path is a changed file. A check
  against the tool calls of the reviewer is a later work item, when use shows a report that says `none`
  and is wrong.
- No test of the cause with the model before use. The limit of the turns now follows the size of the
  change, and the line shows the next case.
- A report of an older version, with no line, gives no fact and blocks nothing: a repo that did not move to
  this version keeps its verdict.
