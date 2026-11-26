<!-- charter-intent-review -->
Commit: dcb8510a347d28178b139a18a12b7597d4e83c4b

## Answers

### intents/no-status-line.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: does not hold: "Out of scope: Other closed paths that a run may need to change." (issue #117): this item is in neither the scope nor the out-of-scope part of the intent. Add to "Out of scope": "Other closed paths that a run may need to change."
- Q6: does not hold: "It fails when an intent with no plan is not on the list, so a new intent cannot hide there.": the instruction file says "A change request that changes only intents needs no plan: that is the Plan phase itself", and the workflow `tests` runs on each change request. `test_the_plan_says_that_a_work_item_is_built` requires the set of intents with no plan to equal the closed list. So a Plan-phase change request that adds a new intent would fail the tests. Proposed text: "A new intent with no plan is not built and passes. The list only says which intents with no plan count as built; the test fails when a name on it has a plan or no intent." Change check 2 and its test to match: remove "no other intent of this repo lacks a plan", and assert that each listed name is an intent with no plan, not that the two sets are equal.
- Q7: does not hold: "An intent with no plan is not built yet, and its named tests may be missing.": this cannot be true together with "It fails when an intent with no plan is not on the list" and, in check 2, "no other intent of this repo lacks a plan". A new intent with no plan is allowed by the first sentence, but the test rejects it. The fix proposed under Q6 resolves this.
- Q8: holds

## Notes
- `intents/no-status-line.md`: "a fact that no person writes by hand" is inaccurate. The instruction file says the plan is written "in the words of the author". "A fact that exists for another reason, and that no person has to keep current" would be closer.
- `intents/no-status-line.md`: check 3 says no intent holds a status line, but `STATUS_LINE` in `tests/test_intents.py` only finds `Status:` on a line that starts with `Work item:` or `Work items:`. A status on a separate line would pass. A search found no such line in the current intents.
- `intents/no-status-line.md`: the epic #82 could not be read, so Q6 was not checked against any decision recorded there.

Highest open severity: high
