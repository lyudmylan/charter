<!-- charter-intent-review -->
Commit: 8b5e8078829020ae95237dbf6db78ff75e535d76

## Changed since the last report
There is no earlier report, so this one covers the whole change. `intents/verdict-merges.md` and `plans/verdict-merges.md` are the changed files in the two folders.

## Answers

### intents/verdict-merges.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes
- `intents/verdict-merges.md`: The scope requires a code-review report closed on the head commit for every merge. `merge_decision` and `code_review_state` require it only when a file outside `intents/` and `plans/` changed, so a plans-only change could merge without one. No test tries that case without a code-review report; the sentence should state the exception.
- `intents/verdict-merges.md`: "A change request that holds an intent is in the high tier and stays with a person" depends on the contract's tier paths and approver. I found no separate gate condition for it. A contract giving that tier to `agent`, or leaving intents in an agent tier, could conflict with C1, the instruction file's contract-approval rule or the product document's intent-approval rule. This repo's contract gives `intents/**` and `charter.toml` to the leader.
- `plans/verdict-merges.md`: The header makes the leader's one merge the acceptance of intent, plan and code. `AGENTS.md` says code starts after the plan is accepted, and D5 requires approval of the acceptance checks before code. I found no record of this exception in `docs/decisions.md`; epic #13 could not be read.
- `intents/verdict-merges.md`: The scope has the verdict merge, but does not directly say, as issue #66 does, that the author never merges a change the verdict handles and that the verdict runs from the main branch. The plan's decision row gives both as part of the reason. The issue's out-of-scope reference to the plan file's tier (#65) is also omitted.
- `intents/verdict-merges.md`: The gate should name the first failed condition. The tests I read try the failure reasons but do not directly assert which one wins when a case is set up to test that order.

Highest open severity: low
