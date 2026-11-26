<!-- charter-intent-review -->
Commit: ec1a444e4cf063bfbb4830e73048c9948a8e8f70

## Changed since the last report

There is no earlier report, so this review covers the whole change.
- `intents/runs-wait-in-order.md`: new; each started run waits, with `queue: max`.
- `plans/runs-wait-in-order.md`: new; the steps and files for #120.

## Answers

### intents/runs-wait-in-order.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: does not hold: "What the issue of a cancelled run shows. The documentation does not say whether a step of such a run works, so the intent finds it with a test on the code host." (issue #120, In scope): neither the scope nor the out-of-scope part of the intent covers this item. The text of the change request says such a run holds no job and its issue got no comment, but the intent does not. Proposed text for In scope, to confirm against the test results: "What the issue of a cancelled run shows: a waiting run that the code host cancels holds no job, so no step runs and its issue gets no comment." Also name in check 3 the result that shows this.
- Q6: holds
- Q7: holds
- Q8: does not hold: "The product test has no scenario for this change: it runs the commands of the plugin in a temporary folder, and the option is read by the code host alone.": the work item changes how the product behaves but names no scenario that shows the change. Only the code host can show the waiting itself. However, `tests/product.py` already runs the setup step, which writes the run workflow from the changed template, so it can show what an adopter receives. Proposed text: "In the product test, after the setup step, the written `.github/workflows/run.yml` holds `queue: max` in its concurrency group." This also means adding that assertion to `tests/product.py` and listing the file in the plan.

## Notes

- `intents/runs-wait-in-order.md`: "Each run that a person starts works" is broader than the rest of the intent. Run number 101 of a group is cancelled, and a waiting run starts no job when `CHARTER_RUNS` is `off`. The goal could name both limits.
- `plans/runs-wait-in-order.md`: "The intent, the plan, and the code reach the leader together" differs from `AGENTS.md`, where the intent is approved and the plan accepted before the code when a person is present. `docs/product.md` also says a person approves acceptance checks before the work starts. The files I read do not show that this was a run with no person present.
- `intents/runs-wait-in-order.md`: check 3 relies on a comment on #120 with the address of each run. My `gh issue view 120` output, including with comments requested, showed no such comment, so I have not confirmed the results of either test. The leader should open it before confirming check 3.
- `intents/runs-wait-in-order.md`: epic #82 could not be read (`gh issue view 82` said it is not available in this case), so Q6 does not cover any decision recorded only there.

Highest open severity: medium
