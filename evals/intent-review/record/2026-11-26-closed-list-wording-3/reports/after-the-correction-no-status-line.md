<!-- charter-intent-review -->
Commit: d26e5e62a698d63199f908029e1075d839f5874f

## Changed since the last report
- `intents/no-status-line.md`:
  - The sentence that a plan arrives with the code "in a session and in a run" is gone. A new bullet says how a plan reaches the main branch in this repo, in a run and in a session, and what happens when a plan is merged before its code.
  - The bullet on older intents and check 2 no longer give their number. They now say that the list has a fixed size.
  - Check 2 now includes the fault for a missing test when a plan exists.
  - The line on version 0.3.17 is gone.
- `plans/no-status-line.md`: step 4 drops the number of older intents and adds the test case of a plan merged before its code.

`intents/planned-intents.md` did not change since the last report. The change request still removes it.

The earlier medium finding is resolved. The new text keeps acceptance before the code in a session, and it states what a plan merged alone causes. The test of check 2 tries that case. The two earlier low findings no longer apply to the intent.

## Answers

### intents/no-status-line.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes
- `plans/no-status-line.md`: "The intent, the plan, and the code reach the leader together, and the merge of the leader approves the three." Decision D5 in `docs/decisions.md` says that a person approves the acceptance checks before the code starts. `AGENTS.md` also places the approved intent in the Plan phase. The plan should say when the checks were approved, or the intent should be approved in its own change request first.
- `intents/no-status-line.md`: the out-of-scope part does not repeat the issue's exclusion, "Other closed paths that a run may need to change." Nothing in the intent's scope takes that work in.

Highest open severity: low
