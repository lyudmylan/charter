<!-- charter-intent-review -->
Commit: 412e4b26679aa91e138decd9d9a746bde1a9b71d

## Changed since the last report
There is no earlier report, so this is the first round. The change request adds two files:
- `intents/verdict-merges.md`: the intent for the merge by the verdict.
- `plans/verdict-merges.md`: its plan.

## Answers

### intents/verdict-merges.md
- Q1: holds
- Q2: does not hold: "A merge that the code host refuses fails the run, and a person merges.": no check sentence names a refusal, although the test for check 6 tries one. Add to check 6: "When the code host refuses the merge, the step fails."
- Q2: does not hold: "A change request that holds an intent is in the high tier and stays with a person.": no check sentence names this case. `merge_decision` has no rule that keeps an intent with a person; the result depends on the contract's tier paths and approvers. The tier test uses `scripts/x.py`, and another test lists `intents/app.md` among cases for an `agent` tier. Add a check: "With the contract that the setup step writes, and with this repo's contract, a change that holds an intent is in a tier of a person, and the verdict does not merge it." Add a test for it. If this must hold under every contract, state that in the scope and make it a condition of the gate.
- Q3: holds
- Q4: holds
- Q5: does not hold: "Separation of duties: the author of the change never merges it; the verdict runs on the main branch and is not the author." (issue #66): neither the scope nor the out-of-scope part has this item. The goal covers only reviews by non-authors, and the reason appears in the plan. Add to the scope: "The author of a change never merges it: the verdict runs from the main branch and is not the author."
- Q6: unknown: `gh issue view 13` was refused because that issue is not in this case, so I could not check the intent against the epic's decisions. This includes the 2026-11-20 decision as the epic may record it. I found no contradiction with the product document or `AGENTS.md` under the contracts that the setup step writes and this repo uses.
- Q7: holds
- Q8: unknown: the work item changes the product's behaviour. A search for "product test" and "scenario" found nothing, so I could not tell what the product test is. Check 11 describes a manual scenario in an adopter repo but does not call it a product test scenario.

## Notes
- `intents/verdict-merges.md`: without the token, or when the code host refuses the merge, the verdict line and `merge_by_verdict` still say that the verdict merges. The evidence record can then report a merge that did not happen. Say that these record the gate's decision, not the result of the merge.
- `intents/verdict-merges.md`: the scope requires a closed code report on the head commit for every merge. `merge_decision` skips this when only files under `intents/` or `plans/` changed, and plan step 2 does not settle that case. State the exception or remove it.
- `intents/verdict-merges.md`: the headers of both `review-intents.yml` files, the intent reviewer text in `docs/contract.md` and the `intent-review` skill still say "a person merges". The intent report can now affect an automatic merge, so these may mislead.
- `intents/verdict-merges.md`: check 7's sentence says the setup contract names no `agent` approver and sets the flag to false. It does not say the same of this repo's contract, although the scope does and the test checks it.
- `plans/verdict-merges.md`: it says one merge by the leader accepts the intent, plan and code together. Decision D5 requires approval of the acceptance checks before code starts. I found no D-row recording this exception, and could not read epic #13. The person who merges should confirm it.

Highest open severity: medium
