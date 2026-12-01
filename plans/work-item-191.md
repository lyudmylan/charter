# Plan: work item 191

## Steps

1. The verdict (`charter/scripts/charter_gate.py`): a new line, `answer on the small points: not started, <reviewer> is at round <n> of <limit>: a person decides`, when each newest report is below the threshold, one holds a small point, no such answer ran, and a reviewer is at the limit.
2. The lines of the review loops name the count of all reports next to the round when the count is higher than the round (`round 1 of 3, 3 reports in all`).
3. The brief of the developer (`charter/scripts/charter_run.py`) says that the code host runs the contract checks, so the leader is not asked to confirm them.
4. The text of the change request gets a line under the counts that says what they count: the small points of the reviews of this change request. The line `Small points:` keeps its start; a second answer replaces both lines. The comment of the answer holds the note too.
5. The skill `tracker` says that a person adds a point to the issue of the small points as a line of its text.
6. `docs/contract.md`: the sentence on the blocked run stands before the sentence on the secret in step 2; the new lines and the note are described.
7. Both manifests: 0.3.40.

## Files

`charter/scripts/charter_gate.py`, `charter/scripts/charter_run.py`, `charter-practices/skills/tracker/SKILL.md`, `docs/contract.md`, both `plugin.json`, `tests/test_points_of_the_reviews.py`, `tests/test_small_points.py`, `tests/test_charter_gate.py`, `tests/product.py`.

## Tests

The five named tests of the intent. The older tests that held the exact line of a loop or of the counts are updated. The scenario "small points" of the product test checks the new line.
