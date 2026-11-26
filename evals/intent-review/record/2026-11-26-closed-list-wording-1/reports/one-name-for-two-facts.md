<!-- charter-intent-review -->
Commit: 14f215b1d1e988a18a5a0eca9b5c0cde6b3a3e9c

## Answers

### intents/review-rounds.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: unknown: the change alters how the product behaves, but a search found no "product test" or "scenario" in the repo. I can't tell which scenario the intent should name, or whether manual check 11 counts as one.

### intents/reviewer-reads-the-diff-of-a-round.md
- Q1: holds
- Q2: does not hold: "The findings of the round start from that diff.": no check sentence names this behaviour, although the test listed under check 3 asserts it for the workflow and the skill. Proposed text for check 3: "…to write the section "Changed since the last report", which lists each changed file with its changed lines or says that no file of the two folders changed, and to start the findings of the round from that diff."
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: unknown: the change alters how the product behaves, but a search found no "product test" or "scenario" in the repo. I can't tell which scenario the intent should name, or whether manual check 4 counts as one.

## Notes
- `plans/review-rounds.md`, `plans/reviewer-reads-the-diff-of-a-round.md`: both record a 2026-11-20 decision that intent, plan and code share one change request, and that "her merge is the acceptance of the three". This conflicts with D5 in `docs/decisions.md`, `docs/product.md` and the instruction file, which require approval or acceptance before the code. D5 is unchanged, and I found no entry for this exception in `docs/decisions.md`.
- `intents/review-rounds.md`: in `docs/contract.md`, which this work item edits, the section "The intent reviewer" still says the reviewer "posts one comment". The subsection "The review loop" now says it posts a new comment at each run.
- `intents/review-rounds.md`, `intents/reviewer-reads-the-diff-of-a-round.md`: the fake `gh` in `tests/test_workflows.py` returns a prepared answer and ignores `--jq`. The last-step tests therefore don't exercise how reports are filtered and counted, or how the newest one is selected.
- `intents/review-rounds.md`: issue #61 says "A round should be a review that the author answered with a push". The intent counts every report in the current loop, so a rerun on the same commit that posts another report also counts. The intent doesn't mention this difference.
- `plans/review-rounds.md`: `review_rounds` means the total number of reports in the collected facts, but the round in the current loop in the evidence record. `docs/contract.md` shows it in the facts example and describes the record's meaning, so the two are easy to confuse.

Highest open severity: medium
