<!-- charter-intent-review -->
Commit: f83435f29bc75e15a3fb498e915c9c9ca8c41f46

## Changed since the last report

There is no earlier report, so this one covers the whole change request.
- `intents/no-status-line.md`: new. It takes the status line out of intents and has the test use the plan to tell whether a work item is built.
- `plans/no-status-line.md`: new. It gives the steps, the files and what stays unchanged.
- `intents/planned-intents.md`: removed.

## Answers

### intents/no-status-line.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: does not hold: "The thirteen older intents are built, and no other intent of this repo lacks a plan.": The instruction file says "A change request that changes only intents needs no plan: that is the Plan phase itself." `test_the_plan_says_that_a_work_item_is_built` requires the set of intents with no plan to equal the thirteen names. A new intent added alone in the Plan phase would therefore fail the tests. Proposed text: "The thirteen older intents are built, and each name on the closed list is an intent with no plan. A new intent with no plan that is not on the list passes the tests and is not built." Change the test to match: require each listed name to be among the intents with no plan, not the two sets to be equal, and keep the list at thirteen.
- Q7: does not hold: "It fails when an intent with no plan is not on the list, so a new intent cannot hide there.": This contradicts "An intent with no plan is not built yet, and its named tests may be missing." A new intent with no plan is not on the closed list, so the test fails instead of allowing its tests to be missing. An unlisted intent is already treated as not built, so this failure is not needed to keep it off the list. Proposed text: "The list is closed: a new intent is not added to it. A new intent with no plan passes as not built."
- Q8: holds

## Notes

- `plans/no-status-line.md`: "The intent, the plan, and the code reach the leader together, and the merge of the leader approves the three." The instruction file says the intent is approved through a change request before the code. In a session with a person, it also says the plan is accepted before the code starts. The plan should say when these approvals happened.
- `intents/no-status-line.md`: check 3 says no intent holds a status line. The pattern in its test finds `Status:` only on a line that starts with `Work item:` or `Work items:`, so a separate `Status: planned` line would pass.
- Text of the change request: it says the test fails when an unlisted intent with no plan "claims to be built". The test fails for any unlisted intent with no plan, because no claim is read.

Highest open severity: high
