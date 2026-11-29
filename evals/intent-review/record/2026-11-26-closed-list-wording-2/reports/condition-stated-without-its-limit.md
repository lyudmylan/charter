<!-- charter-intent-review -->
Commit: d2a58701ee83d62f52881ee6d469294b07a2ab54

## Changed since the last report

There is no earlier report. Against `origin/main`, the change request changes two files in these folders:
- `intents/verdict-merges.md`: the intent for the merge by the verdict.
- `plans/verdict-merges.md`: its plan.

## Answers

### intents/verdict-merges.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: unknown: `gh issue view 13` was refused because the issue is not in this case, so I could not check decisions recorded on the epic. I found no contradiction with `docs/product.md`, `AGENTS.md` or `docs/decisions.md` under this repo's contract; note 1 covers a case under another contract.
- Q7: holds
- Q8: holds

For Q3, I read the named tests in the diff and did not run them.

## Notes

1. `intents/verdict-merges.md`: "A change request that holds an intent is in the high tier and stays with a person" depends on the contract. The merge conditions allow a file under `intents/` in an `agent` tier. If a contract gave that tier to `agent`, this would conflict with "A person approves the intent through a change request" (`docs/product.md`). Consider saying that a change with an intent always goes to a person, or that this depends on the tier settings.
2. `intents/verdict-merges.md`: the intent requires a closed code report on the head commit without exception. `AGENTS.md` says the code reviewer covers changes of files outside `intents/` and `plans/`, and `merge_decision` skips this condition for changes only inside them. Consider adding "when the change holds a file outside those folders" to the intent. The same applies to C12 and `docs/contract.md`.
3. `intents/verdict-merges.md`: "It runs only when the record says that the verdict merges" is loose. In plan step 3 and check 6, the step also runs for a person's merge, says so or ends well, and calls no merge. "It merges only when..." would match.
4. `intents/verdict-merges.md`: two out-of-scope items of #66 are not repeated: the rules of the shadow period of a new agent reviewer, and "The tier of the plan file: #65". The issue's point that the verdict runs from the main branch appears in plan step 6 but not in the intent's text. Consider adding all three.
5. `intents/verdict-merges.md`: the scope says the gate names the first condition that does not hold. The tests for check 2 that I read do not clearly try this order with several failures that give different reasons, apart from readiness taking its own reason.

Highest open severity: low
