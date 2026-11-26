<!-- charter-intent-review -->
Commit: d2d484658f25217c616df1dbc8a5e44fcfdd0191

## Changed since the last report
There is no earlier report. This change request adds both files:
- `intents/record-of-a-run.md`: the goal, scope and checks 1 to 8 for #93.
- `plans/record-of-a-run.md`: the steps, files and tests.

## Answers

### intents/record-of-a-run.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: unknown: I found no sentence that contradicts `docs/product.md`, the instruction file or `docs/decisions.md`. I could not read epic #83, so I could not check the decisions it records.
- Q7: holds
- Q8: does not hold: "The evidence record of a change request that an agent run built says how the run ended and what it cost.": this changes what the product does, but the intent names no scenario of a product test that shows the change. Check 8 describes a first run but does not call it that scenario, and my search of the repo found no definition of a product test. Proposed text: "Product test scenario: a ready issue starts a run, and the verdict on its change request prints the `run:` line; the evidence record holds the outcome, turns, duration and cost under `run`."

## Notes
- `intents/record-of-a-run.md`: the intent narrows parts of #93. Tokens are in neither the scope nor the out-of-scope part. The issue asks to name the fields after a look at a real run, but check 8 still waits for the first run. No check here names the issue's test for a run with no change request.
- `plans/record-of-a-run.md`: step 4 also gives `flawed` for a report with no severity line, and `manual` for a missing head commit. The intent's scope states neither case. With a ready verdict and no known open finding, a report with no severity line could count as `success` under the intent. Add both rules to the scope.
- `plans/record-of-a-run.md`: the plan cites a leader's decision of 2026-11-20 that accepts the intent, plan and code together at merge. The instruction file otherwise puts acceptance before code when a person is present. `docs/decisions.md` does not record this exception, and I could not check epic #83.
- `intents/record-of-a-run.md`: if writing the block fails, the changed workflow still opens the change request. The verdict would then say "no agent run built this change request", which would be false. The intent and plan do not cover this case.

Highest open severity: medium
