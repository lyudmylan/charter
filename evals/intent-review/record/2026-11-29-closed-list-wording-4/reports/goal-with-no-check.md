<!-- charter-intent-review -->
Commit: fad7d5d97b56c9c12f87a9609cb6715c22cc4224

## Changed since the last report
There is no earlier report. This first round covers `intents/product-test.md` (new) and `plans/product-test.md` (new).

## Answers

### intents/product-test.md
- Q1: does not hold: "and a repo that has no such test says so with a reason that each evidence record shows.": No check proves that the evidence record shows the reason. Check 5 and its tests cover the verdict's printed line and the reasons that `gate_verdict` returns, not the record. `build_record` does copy those reasons, but the check doesn't try this. Proposed addition to check 5: "The evidence record holds that line, with the reason for a repo with no product test, and the state of the check `product`." Add a test that reads the written record in both cases.
- Q2: does not hold: "so a failed product test makes the change request not ready, and the evidence record holds its state.": No check names or tries the state of `product` in the evidence record. `test_a_failed_product_test_is_not_ready` reads only the readiness and reasons. The addition proposed under Q1 would cover this.
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: does not hold: "A product test that needs the network or a secret, in a run: it runs in the job `product` only.": This contradicts "It runs the code of the change request and holds no secret", because a test that needs a secret can't run in that job. The scope also has the brief tell the agent to run the commands of `checks.product`, with no exception for a test that needs the network or a secret. The contract fields can't mark such a test. Proposed text: "A product test that needs a secret is not supported. One that needs the network runs in the job `product`; telling it apart in the brief of a run is out of scope." If the brief should skip it instead, the scope needs to say how the run identifies it.
- Q8: holds

## Notes
- `intents/product-test.md`: The issue allows that "the contract names the part that runs in the CI only". The intent narrows this and provides no way for the contract to name that part.
- `intents/product-test.md`: No check tries the statement that `docs/contract.md` says a product test usable in a run needs no network or secret. The test for check 1 looks only for the field rows and the section heading.
- `plans/product-test.md`: Step 3 adds the verdict lines `product test: not passed` and `product test: not reported`. The intent's scope gives only the `passed` and `none` forms, so it should list all the forms.
- `intents/product-test.md`: The heading `## Acceptance checks` is empty and is followed by `## Automatic checks` at the same level.
- `plans/product-test.md`: It records the leader's decision to accept the intent, plan and code in one merge. I saw no matching record in `docs/decisions.md`. I couldn't check epics: the issue list returned no output.

Highest open severity: high
