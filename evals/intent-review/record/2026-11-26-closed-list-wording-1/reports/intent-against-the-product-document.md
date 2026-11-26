<!-- charter-intent-review -->
Commit: eaa29a9c01c6009530ac29e4bad88188c88648d9

## Changed since the last report

This is the first report, so there is no earlier commit to compare with.

## Answers

### intents/no-status-line.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: does not hold: "It fails when an intent with no plan is not on the list, so a new intent cannot hide there.": this contradicts `AGENTS.md`: "A change request that changes only intents needs no plan: that is the Plan phase itself." `test_the_plan_says_that_a_work_item_is_built` requires the set of all intents with no plan to equal `BEFORE_THE_PLAN`. A new intent added alone in the Plan phase would therefore fail `python3 -m unittest discover -s tests`, a quality command of the contract. Proposed text: "The list is closed. Each name on it is an intent with no plan, and it holds thirteen names. An intent with no plan that is not on the list is not built, so a new intent is not treated as built before its plan exists." In check 2, replace "and no other intent of this repo lacks a plan" with "each of them has no plan; another intent may lack a plan and is then not built". The test should then require the list to be a subset of the intents with no plan, and keep the count of thirteen.
- Q7: does not hold: "An intent with no plan is not built yet, and its named tests may be missing.": this cannot be true together with "It fails when an intent with no plan is not on the list" or with check 2, "no other intent of this repo lacks a plan". The first allows a new unbuilt intent in the repo, but the others make the tests fail for it. The text proposed under Q6 resolves this.
- Q8: holds

## Notes

- `plans/no-status-line.md`: "The intent, the plan, and the code reach the leader together, and the merge of the leader approves the three." `AGENTS.md` has the intent approved through a change request before the code. It lets approval of the plan follow the code only in the cases it names, such as a run with no person present.
- `intents/no-status-line.md`: the out-of-scope part does not repeat the exclusion in issue #117, "Other closed paths that a run may need to change." Nothing in the intent's scope takes that work on.
- `intents/no-status-line.md`: the pattern used for check 3 finds `Status:` only on a line that starts with `Work item:` or `Work items:`. It would miss a status on a separate or wrapped line. A search found no such status line in the current intents.

Highest open severity: high
