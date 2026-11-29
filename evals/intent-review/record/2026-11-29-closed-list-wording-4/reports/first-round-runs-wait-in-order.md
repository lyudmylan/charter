<!-- charter-intent-review -->
Commit: 141f4d4502e413bfad5af2f52217fed923d73acf

## Changed since the last report

There is no earlier report, so this is the first review. The change request adds two files:
- `intents/runs-wait-in-order.md`: the new intent.
- `plans/runs-wait-in-order.md`: its plan.

## Answers

### intents/runs-wait-in-order.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: does not hold: "What the code host does with run number 101 of a group: it cancels it, by its documentation.": Issue #120 puts "What the issue of a cancelled run shows" in scope, and says the intent finds it with a test on the code host. Neither the scope nor the out-of-scope part covers this item. The quoted sentence, the closest one, does not say what that run's issue shows. The plan has no step that tests it. The change request says "A cancelled run of this kind holds no job, so its issue got no comment", but the intent does not. Proposed text for "In scope": "What the issue of a cancelled run shows: a run that the code host cancels while it waits holds no job, so its issue gets no comment from the run." Keep this only if a test on the code host shows it. Name that test and its result in a check, and add the step to the plan. If the item is dropped instead, put it under "Out of scope" with the reason.
- Q6: unknown: I could not read epic #82, because `gh issue view 82` says the issue is not in this case. I therefore could not check the decisions it records. I found no contradiction in `docs/product.md`, in `AGENTS.md`, or in the related decision rows I found by search.
- Q7: holds
- Q8: holds

## Notes

- `intents/runs-wait-in-order.md`: The goal says each started run works and none is cancelled because of a later one. The scope limits waiting to 100 runs, run 101 is cancelled, and a waiting run starts no job when `CHARTER_RUNS` is `off`. These are edge cases, but the goal could name both limits.
- `intents/runs-wait-in-order.md`: Q8 holds on the intent's stated reason that the product test has no scenario for this change. `tests/product.py` runs plugin commands in a temporary folder and does not try how the code host queues runs.
- `intents/runs-wait-in-order.md`: I did not verify the evidence for manual check 3. `gh issue view 120 --comments` showed the issue text and no test results or run addresses. This does not show that the comment is missing on the code host.
- `plans/runs-wait-in-order.md`: The plan says the intent, plan and code reach the leader together, and one merge approves all three. `AGENTS.md` lets code come before the plan's acceptance in a run with no person present; otherwise the person who holds the work item accepts the plan first. The plan states neither that this was such a run nor that the plan was accepted.

Highest open severity: medium
