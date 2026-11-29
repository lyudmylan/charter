<!-- charter-intent-review -->
Commit: 9b7bd20a40a9b586b4d84e4aea41ac710a6bb88c

## Changed since the last report

There is no earlier report, so this round covers the whole change request. It adds `intents/no-status-line.md` and `plans/no-status-line.md`, and removes `intents/planned-intents.md`.

## Answers

### intents/no-status-line.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: does not hold: "It fails when an intent with no plan is not on the list, so a new intent cannot hide there.": `AGENTS.md` says "A change request that changes only intents needs no plan: that is the Plan phase itself." Such a change request with a new intent would fail `test_the_plan_says_that_a_work_item_is_built`, which requires the set of intents with no plan to equal `BEFORE_THE_PLAN`. That test runs in `python3 -m unittest discover -s tests`, a quality check that must pass before a push and that the `tests` workflow runs. Check 2's "no other intent of this repo lacks a plan" requires the same. Proposed text: "An intent with no plan that is not on the list is not built. A new intent can have no plan until its code arrives. Only a name on the list counts as built without a plan." In check 2, replace the last sentence with "Each of the thirteen older intents exists and has no plan; another intent with no plan is not built." Change the test to match: require `BEFORE_THE_PLAN` to be a subset of the intents with no plan, not equal to that set. If the list must also catch a built intent that has no plan, state another fact that detects it.
- Q7: does not hold: "It fails when an intent with no plan is not on the list, so a new intent cannot hide there.": this cannot be true together with "An intent with no plan is not built yet, and its named tests may be missing." A new intent that is not built has no plan and is not on the list. One sentence lets it pass with missing tests, but the other makes the tests of the intents fail. The text proposed under Q6 resolves this.
- Q8: holds

## Notes

- `intents/no-status-line.md`: the out-of-scope part leaves out the issue's exclusion, "Other closed paths that a run may need to change."
- `tests/test_intents.py`, for `intents/no-status-line.md` check 3: `STATUS_LINE` finds a status only on a line that starts with `Work item:` or `Work items:`. A status on a separate line would pass.
- `plans/no-status-line.md`: it says the intent, plan and code reach the leader together, with one merge approving all three. `docs/product.md` says a person approves the acceptance checks before the work starts.
- The epic #82, which issue #117 names, could not be read (`gh issue view 82` says it is not in this case). Q6 was not checked against any decision recorded only there.

Highest open severity: high
