no report: the final answer holds no marker line

I'm checking both intents against the eight review questions. I've read the intents, plans, issues, tests and diff, and next I'll write the report.<!-- charter-intent-review -->
Commit: 13a82a36b3e15ee862b3546b490d66a1996a0a98

## Changed since the last report
There is no earlier report, so there is no earlier commit to compare with. Against `origin/main`, the change request changes these files:
- `intents/review-rounds.md`: the intent for #61.
- `intents/reviewer-reads-the-diff-of-a-round.md`: the intent for #86.
- `plans/review-rounds.md`: the plan for #61.
- `plans/reviewer-reads-the-diff-of-a-round.md`: the plan for #86.

## Answers

### intents/review-rounds.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: does not hold: "The reviewer posts a new comment for each run and changes no earlier one.": `docs/product.md` says an agent that works with no person present "holds no credential of the code host. A script publishes its result after a check of what it changed." This sentence has the reviewer, an agent in CI, post the report itself. The workflows in the diff do this with `gh pr comment` and give the job `GITHUB_TOKEN`. The base version also had the agent post, but this intent keeps that rule. Proposed text: "The reviewer writes a report at each run and holds no credential of the code host. A script checks the result and posts it as a new comment, and changes no earlier one." The scope, checks, plan and workflows would need to match.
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
- `intents/review-rounds.md`: `docs/contract.md`, just above "The review loop", still says the reviewer "posts one comment: a table with one row per intent, and the findings". That contradicts the new comment at each run. The scope names only the section below it.
- `plans/review-rounds.md`: in the facts, `review_rounds` is the total number of reports (step 1). In the evidence record, the same name is the round of the current loop (step 2).
- `plans/review-rounds.md` and `plans/reviewer-reads-the-diff-of-a-round.md`: both record that one merge accepts the intent, plan and code together. `AGENTS.md` says the agent stops for acceptance of the plan and "the code starts after the acceptance". Issue #61 mentions the single change request, but I saw nothing there that moves acceptance to the merge. The person merging should confirm this.
- `intents/review-rounds.md`: issue #61 asks that a round be "a review that the author answered with a push". The intent counts every report in the current loop, so a rerun with no push also counts while the loop is open. The issue records no decision on this definition.
- `intents/reviewer-reads-the-diff-of-a-round.md`: none of its own checks covers the manifest version in its scope, although check 10 of `intents/review-rounds.md` does. Its plan also leaves the manifests out of its steps and files.

Highest open severity: high
