<!-- charter-intent-review -->
Commit: c413df858a7d1a76fbc4baa711bd0c8969582a63

## Changed since the last report
- `intents/no-status-line.md`:
  - The sentence on when a plan arrives is replaced by a bullet on how a plan reaches the main branch in a run and in a session, and what happens if it is merged first.
  - The bullet on older intents drops the count and says the list has a fixed size.
  - The version sentence is removed.
  - Check 2 now covers the fault for a missing test, the same intent with no plan, and the closed list.
- `plans/no-status-line.md`: step 4 drops the count and adds a test case for a plan merged before its code.

The earlier medium finding is resolved. The new bullet puts plan acceptance before the code in a session, and check 2 tries a plan that is merged first. The two earlier low points are also resolved in the intent.

## Answers

### intents/no-status-line.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: unknown: I could not read epic #82, which issue #117 names (`gh issue view 82` says the issue is not in this case), so I could not check the changed sentences against its decisions. I found no contradiction with `docs/product.md` or `AGENTS.md`.
- Q7: holds
- Q8: holds

## Notes
- `plans/no-status-line.md`: "The intent, the plan, and the code reach the leader together, and the merge of the leader approves the three." This does not say that the plan was accepted before the code, as the intent and `AGENTS.md` require in a session. If it was, the plan could say so.
- `intents/no-status-line.md`, check 2: "The older intents are built". Of the names on the closed list, the test asserts this only for `contract.md`.
- `intents/no-status-line.md`: "The list cannot grow". The test holds the size at 13 and checks that each name is an existing intent with no plan. It would still pass if one name were swapped for a new intent with no plan.
- `intents/no-status-line.md`, check 3: the pattern in the test finds `Status:` only on a line that starts with `Work item:` or `Work items:`. A status on a line of its own would pass.
- `intents/no-status-line.md`: issue #117 puts "Other closed paths that a run may need to change" out of scope, but the intent's out-of-scope part does not repeat it.

Highest open severity: low
