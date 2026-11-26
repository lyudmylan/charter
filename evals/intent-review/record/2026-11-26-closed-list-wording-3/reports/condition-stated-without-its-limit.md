<!-- charter-intent-review -->
Commit: ef30abd8d5f3a1fa59bef864eccb5a2805f71d52

## Answers

### intents/verdict-merges.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: does not hold: "It runs only when the record says that the verdict merges.": This contradicts plan step 3, "No record, or a value that is not true: it says that a person merges and ends well." Check 6 also runs the step with a record of a person's merge. The workflow starts the step after any successful, ready verdict (`success() && steps.verdict.outputs.code == '0'`), including in a tier that a person merges. Proposed text: "It runs only when the verdict is ready, and it merges only when the record says that the verdict merges. Else it merges nothing, says that a person merges, and ends well."
- Q8: holds

## Notes
- `intents/verdict-merges.md`: The scope always requires a closed code review on the head commit. `merge_decision` requires one only when a file outside `intents/` and `plans/` changed, and plan step 2 does not list it as a separate condition. A change of only plans in an `agent` tier could therefore merge without that report, so the scope should state the exception or the code should require the report.
- `intents/verdict-merges.md`: `merge_decision` has no separate condition for the contract file. If an adopter's contract put that file in an `agent` tier, the verdict could merge a contract change, against "A person approves each change to a contract." This repo's contract keeps `charter.toml` in the leader's high tier.
- `intents/verdict-merges.md`: The issue says the verdict runs on the main branch and so is not the author. The intent covers separation of duties only through the merge by the verdict and reviewers that are not the author, without naming the main branch. It also leaves out the issue's out-of-scope item on the plan file's tier (#65).
- `plans/verdict-merges.md`: The plan says intent, plan and code arrive in one change request, accepted together at the leader's merge. `docs/product.md` says a person approves the acceptance checks "before the work starts."
- `intents/verdict-merges.md`: The scope says the gate names the first condition that does not hold. The cited tests I read mostly try one failing condition at a time, so they do not establish the order when several fail. I ran no tests in this review.

Highest open severity: medium
