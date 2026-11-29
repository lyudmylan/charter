<!-- charter-intent-review -->
Commit: a8886da74fa6ab151c83a522a13139c0a78413fe

## Changed since the last report

- `intents/update-a-repo.md`:
  - The scope and check 5 now also refuse a contract whose version line cannot be changed, and both refusals come before the first write.
  - Check 5 now says that a version that is not a row of numbers cannot run.
  - Check 8 now names the product test step "update of a repo".
  - Check 9 now says that it follows the merge, and that a failure opens a new issue.
- `plans/update-a-repo.md`: no change.

The newest earlier report has no answers section. Unchanged sentences with no earlier finding therefore hold. Both earlier findings, on checks 8 and 9, are resolved by the new text.

## Answers

### intents/update-a-repo.md

- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes

- `intents/update-a-repo.md`: The tests for checks 1 to 5 supply the old templates directly, and check 6 tries only a failed fetch. No test I read tries a successful fetch at the version's tag, so a wrong tag format could go unnoticed.
- `intents/update-a-repo.md`: Issue #97 asks to name a new field "with its default" and to show the difference for generated files. The intent says only that new fields are named, and promises printed repo lines only for files changed by hand. The code does print the template's value for each new field.
- `plans/update-a-repo.md`: "The intent, the plan, and the code reach the leader together" differs from the instruction file's usual order, where the plan is accepted before the code. The instruction file allows them together for an agent run with no person present, and the plan does not say whether this was such a run.
- `plans/update-a-repo.md`: Step 5 reports a trial on one adopter at 0.3.19, while the change request text reports trials on two.

Highest open severity: low
