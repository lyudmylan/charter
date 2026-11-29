# Plan: the intent reviewer checks an intent against the "done" line of its work item (#142)

Intent: `intents/intent-against-the-done-line.md`, checks 1 to 9.
The intent, the plan, and the code reach the leader together, and the merge approves the three.

## Steps

1. `charter/scripts/charter_milestone.py`: the command `done --repo R --change-request N --out FILE`. It
   reads the text of the change request, each linked issue, and the comments of each one, and it writes
   the file of the lines as JSON. The pure part, from the issues and their comments to the content of the
   file, has no network. It uses `newest_approval` for the line, and it reads the account and the date
   from the same comment.
2. `charter/scripts/charter_review.py`: question 9 with its severity, apart from the eight questions that
   each report answers. The commands `before` and `close` take `--done FILE`. `before` prints the line of
   each intent, or the reason why there is none. `close` demands the answer and its form for an intent
   with a line, refuses it for an intent with none, and adds the answer `unknown` of code. With no
   `--done`, both work as today. The script itself still calls no code host.
3. `charter/templates/review-intents.yml` and `.github/workflows/review-intents.yml`: the step "Give the
   done lines to the reviewer" before the step of the answers of code. It runs only when the script of
   the base branch, or of the version of the contract, has the command; a failure of the command fails
   the step. The steps of `before` and of `close` pass the file when it exists. The prompt tells the
   reviewer that the answers of code may hold a line for question 9.
4. `charter-practices/skills/intent-review/SKILL.md`: question 9, when to answer it, and the form of its
   answer. The file stays within the limits that the tests of the skill hold.
5. `docs/contract.md` (the part on the closed list), `docs/product.md`, `docs/decisions.md` (one row),
   `AGENTS.md`, `charter/templates/AGENTS.md`.
6. `tests/product.py`: the scenario "done line".
7. Both manifests: 0.3.25.

## Files

- `charter/scripts/charter_milestone.py`, `charter/scripts/charter_review.py`
- `charter/templates/review-intents.yml`, `.github/workflows/review-intents.yml`
- `charter-practices/skills/intent-review/SKILL.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `AGENTS.md`, `charter/templates/AGENTS.md`,
  `README.md` when it lists the commands of a script
- `tests/test_done_line.py`, `tests/product.py`, and each older test that pins a line which this change
  moves
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/intent-against-the-done-line.md`, `plans/intent-against-the-done-line.md`

## Tests

`tests/test_done_line.py`, one class for each part: `Lines` (check 1), `Before` (check 2), `Close` (checks
3 to 5), `Workflow` (check 6), `Texts` (check 7). Each test cites the intent and the number of its check.
No test calls the code host, and no test runs the reviewer. No run of the test set of the reviewer is a
part of this work item.

## Choices

- The review script stays free of the code host: the script that knows the approval comment collects the
  lines, and the review script reads a file. So the test set and a use by hand need no token.
- Question 9 is asked only with a line from code. A report of the reviewer on this change request itself
  runs with the scripts of the base branch, which know eight questions, so it must not answer a ninth.
- An issue with no approval gives a note and no finding. The condition "the leader approved the line" is
  a condition of the merge by the verdict, and #148 decides it.
