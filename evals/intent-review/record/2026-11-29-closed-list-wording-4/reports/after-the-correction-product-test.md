<!-- charter-intent-review -->
Commit: aff9fbd6bab7adfffa37d30a264d7ca3103aa1ca

## Changed since the last report

- `intents/product-test.md`:
  - The goal now says that the verdict and the evidence record show the reason.
  - The scope adds the rule for a blank reason, the record line, the `not reported` state, and why the `tracker` skill is not changed.
  - Out of scope says that it replaces the CI-only option of the issue.
  - Checks 2 and 5 are extended, and check 5 names two more tests.
- `plans/product-test.md`: in step 3, `product test: not reported` now makes the verdict not ready.

The earlier report holds no answers. Its findings and the changed lines were reviewed again. The other sentences are taken to hold. I read the named tests but did not run them.

## Answers

### intents/product-test.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: does not hold: "A product test that needs the network or a secret, in a run: it runs in the job `product` only." This contradicts "It runs the code of the change request and holds no secret", and "No secret" in step 4 of the plan. A job with no secret cannot run a test that needs one, so the added words "the job `product` of its change request runs it" cannot be true for that part. Proposed text: "A product test that needs a secret: neither a run nor the job `product` can run it. One that needs the network but no secret runs in the job `product` only. This replaces the option of the issue, a contract that names the part for the CI only." `docs/contract.md`, "The product test", makes the same claim and needs the same correction.
- Q8: holds

## Notes

- `intents/product-test.md`: the scope and check 5 do not list `product test: not passed`, which step 3 of the plan defines and `Verdict.test_a_failed_product_test_is_not_ready` tries. "Both forms" now sits beside a third form, `not reported`.
- `intents/product-test.md`: the new out-of-scope text says that a run has no product test for a CI-only part. The contract has no way to mark such a part, and step 6 of the plan tells the run to run the commands of `checks.product` until they pass. Say that a command a run cannot pass is outside what this work item supports in a run.

Highest open severity: medium
