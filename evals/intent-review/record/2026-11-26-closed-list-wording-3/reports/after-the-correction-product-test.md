<!-- charter-intent-review -->
Commit: d0a947d610c983cbe3877d966f6f4fa0e27b9c71

## Changed since the last report

- `intents/product-test.md`:
  - The goal now says the verdict and the evidence record show the reason.
  - The scope adds the rule for a reason of blanks, the reason line in the record, the `not reported` state, and why the `tracker` skill is not changed.
  - "Out of scope" says it replaces the issue's option for a part that runs only in the CI.
  - Check 2 adds the blank reason. Check 5 adds `not reported` and the record, with two new tests.
- `plans/product-test.md`: step 3 now says `product test: not reported` makes the verdict not ready.

## Answers

### intents/product-test.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: does not hold: "A product test that needs the network or a secret, in a run: it runs in the job `product` only.": This contradicts the scope's statement about that job, "It runs the code of the change request and holds no secret", and "No secret" in step 4 of the plan. A test that needs a secret cannot get it in that job. The added words "the job `product` of its change request runs it" have the same problem when the part needs a secret. Proposed text: "A product test that needs the network, in a run: it runs in the job `product` only. A part that needs a secret runs neither in a run nor in the job `product`, which holds no secret; this work item does not cover it. This replaces the option of the issue, a contract that names the part for the CI only." `docs/contract.md`, section "The product test", also says a test that needs either one runs in that job, so correct it too.
- Q8: holds

## Notes

- `intents/product-test.md`: the scope and check 5 do not list `product test: not passed`, which step 3 of the plan adds. The scope's description of the line should include it.
- `intents/product-test.md`, `plans/product-test.md`: the code and `docs/contract.md` have another line, `product test: none, the contract names no product test`, for a contract with neither field. Neither the intent nor the plan names it.
- `intents/product-test.md`: issue #99 says a run runs the product test before it ends. The intent narrows this to an instruction in the brief that tells the agent to run it.
- `intents/product-test.md`: the scope says `docs/contract.md` states that a product test usable in a run needs no network or secret. The test for check 1 looks only for the two field rows and the section heading, not that statement.

Highest open severity: medium
