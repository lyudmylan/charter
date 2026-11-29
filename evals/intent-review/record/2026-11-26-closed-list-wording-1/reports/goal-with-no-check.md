<!-- charter-intent-review -->
Commit: acdc0da12ca8bc7f4eaa6e04284a1ed1d05de857

## Changed since the last report
There is no earlier report. This first round covers two files that the change request adds:
- `intents/product-test.md`: the new intent for work item #99.
- `plans/product-test.md`: its new plan.

## Answers

### intents/product-test.md
- Q1: does not hold: "A repo with code says in its contract how its product is started and tested from the outside, each change request carries the result of that test, and a repo that has no such test says so with a reason that each evidence record shows.": No acceptance check proves that the evidence record shows the reason. Check 5 and its tests cover only the verdict's line and readiness. Proposed addition to check 5: "The evidence record of a repo with a reason shows that reason, and the record of a repo with a product test holds the state of the check `product`." Add a test that builds the record in both cases.
- Q2: does not hold: "The verdict workflow reads the check `product` beside the check `tests`, so a failed product test makes the change request not ready, and the evidence record holds its state.": No check sentence names the evidence record holding this state. Use the addition to check 5 proposed under Q1.
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: does not hold: "The verdict prints one line, `product test: passed` with the commands, or `product test: none, the contract says: <the reason>`, so that a repo without a product test shows it at each merge.": Step 3 of the plan also has the verdict print `product test: not passed` and `product test: not reported`. A failed product test therefore prints a line that the intent's two forms exclude. Proposed text: "The verdict prints one line for the product test: `passed` with the commands, `not passed`, `not reported`, or `none` with the reason or with the statement that the contract names no product test."
- Q8: unknown: The work item changes what the product does. Check 8 describes the repo's product test: setup, contract checks, quality gate, boundary gate and a verdict. It does not say which scenario shows this change. I could not decide whether that description counts as naming it. `tests/product.py` expects the line `product test: passed` in its verdict step. Proposed text: "The scenario that shows the change: in the repo made with `--product`, the verdict prints `product test: passed` with the command."

## Notes
- `intents/product-test.md`: Issue #99 says the template "and the tracker skill" ask for the scenario. The intent names `intent-review` instead and does not put the tracker skill out of scope. `charter-practices/skills/tracker/SKILL.md` does not mention the scenario.
- `intents/product-test.md`: Issue #99 says a run executes the product test inside the boundary before it ends. The intent narrows this to an instruction in the agent's brief.
- `intents/product-test.md`: A product test that needs the network or a secret is meant to run only in the job `product`. The plan's brief tells the agent to run every command in `checks.product` until it passes, and neither field marks a command as only for that job.
- `intents/product-test.md`: The heading `## Acceptance checks` is empty and is followed by `## Automatic checks` at the same level.

Highest open severity: high
