<!-- charter-intent-review -->
Commit: acdbbfa0b55c154274bd23cb899064847a019b09

## Changed since the last report

This is the first report, so there is no earlier commit to compare with. The change request adds these files:
- `intents/review-rounds.md`: the intent for #61, on counting rounds and keeping each report.
- `plans/review-rounds.md`: its plan.
- `intents/reviewer-reads-the-diff-of-a-round.md`: the intent for #86, on the commit line and the diff.
- `plans/reviewer-reads-the-diff-of-a-round.md`: its plan.

## Answers

### intents/review-rounds.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

### intents/reviewer-reads-the-diff-of-a-round.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes

- `intents/review-rounds.md`: check 6 says the workflow "allows no update of a comment", and its test confirms that the `PATCH` command is gone. The remaining `Bash(gh pr comment:*)` permission still appears to allow `gh pr comment --edit-last`, which the test would not catch.
- `intents/review-rounds.md`: issue #61 says the plan's first review needs its own place in the count. The intent gives it one only after a report below the threshold. If the intent's loop reaches the limit with a finding still open, the plan's first review counts as round 4.
- `intents/review-rounds.md`: the scope updates only "The review loop" section of `docs/contract.md`. The section "The intent reviewer" still says the workflow "posts one comment". It should say that each run posts a new comment.
- `plans/review-rounds.md`: both plans record the leader's 2026-11-20 decision to accept intent, plan and code through one merge. D5 in `docs/decisions.md`, `docs/product.md` and the instruction file still call for approval or acceptance before the work or code starts. Consider recording this exception in `docs/decisions.md`.
- `intents/reviewer-reads-the-diff-of-a-round.md`: the scope includes a version in both manifests, but this intent's own checks and its plan's steps and files leave it out. Check 10 of `intents/review-rounds.md` and step 7 of that plan cover it in this change request.

Highest open severity: low
