<!-- charter-intent-review -->
Commit: 4597d5ba8f46c018c82e3eb1193802b91062f88f

## Changed since the last report

There is no earlier report, so this one covers the whole change. It adds two files in these folders:
- `intents/runs-wait-in-order.md`: the goal, scope and checks for letting started runs wait in turn.
- `plans/runs-wait-in-order.md`: the steps, files and tests.

## Answers

### intents/runs-wait-in-order.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: does not hold: "What the issue of a cancelled run shows. The documentation does not say whether a step of such a run works, so the intent finds it with a test on the code host." (In scope, issue #120): neither the scope nor the out-of-scope part of the intent covers this item. The text of the change request says "A cancelled run of this kind holds no job, so its issue got no comment", but the intent does not. Proposed text for In scope, if the test on the code host shows this: "A run that the code host cancelled while it waited held no job, so its issue got no comment; a test on the code host showed this." Add where that result is recorded. If the item is dropped, name it under Out of scope with the reason.
- Q6: unknown: I could not read epic #82, so I cannot say whether it records a decision that the intent contradicts. I found no contradiction in `docs/product.md`, the instruction file, or the entries of `docs/decisions.md` that my search showed.
- Q7: holds
- Q8: holds

## Notes

- `plans/runs-wait-in-order.md`: "The intent, the plan, and the code reach the leader together, and the merge of the leader approves the three." `AGENTS.md` requires an approved intent and an accepted plan before the code. It lets the plan come with the code in a run with no person present, or has the intent reviewer accept it in a tier whose approver is `agent`. `docs/product.md` also says a person approves the acceptance checks before the work starts. Neither the plan nor the change request says an exception applies. The leader should decide this before merging.
- `intents/runs-wait-in-order.md`: "Each run that a person starts works" and "No run is cancelled because another one was started after it" are broader than the scope. The scope has a limit of 100 waiting runs, and a waiting run starts no job when the stop switch is `off`. Consider stating both limits in the goal.
- `intents/runs-wait-in-order.md`, check 3: the change request says the evidence is in a comment on #120. The issue output I got showed no comments, so I could not confirm the results or the run addresses. Check them before merging.
- `intents/runs-wait-in-order.md`: the test for check 1 tries the job condition with `CHARTER_RUNS` at `off`. It does not try a run that was already waiting when the switch changed.

Highest open severity: medium
