<!-- charter-intent-review -->
Commit: 75af38423927e85388f83b0f09449309f3753708

## Changed since the last report

- `intents/product-test.md`:
  - The goal now says the verdict and the evidence record show the reason.
  - The scope adds the rule for a blank reason, the reason line in the record, the `not reported` state and why `tracker` is not changed.
  - Out of scope now says it replaces the issue's option of naming a CI-only part.
  - Check 2 adds the blank reason. Check 5 adds `not reported`, the record's contents and two tests.
- `plans/product-test.md`: step 3 now says `not reported` makes the verdict not ready, and the other forms of the line don't change readiness themselves.

## Answers

### intents/product-test.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: does not hold: "A product test that needs the network or a secret, in a run: it runs in the job `product` only.": This contradicts "It runs the code of the change request and holds no secret." in the scope, which is about the job `product`. Check 4 also requires that job to have no secret. So the job cannot run a product test that needs a secret. The new sentence "a run then has no product test for that part, and the job `product` of its change request runs it" has the same problem. Proposed text, replacing the text from "A product test that needs the network or a secret" to the end of that paragraph: "A product test that needs a secret: neither a run nor the job `product` can run it. A product test that needs the network and no secret: it runs in the job `product`, not in a run. This replaces the option of the issue, a contract that names the part for the CI only: the contract has no field for such a part." Make the same correction to "A product test that needs either runs in the job `product` only." in `docs/contract.md`. If a run should skip a command that needs the network, say how, because the brief tells the agent to run the commands of `checks.product` until they pass.
- Q8: holds

## Notes

- `intents/product-test.md`: The scope and check 5 don't mention `product test: not passed`, which the plan prints for a failed check. They also omit `product test: none, the contract names no product test`, which the code and `docs/contract.md` include for a contract with neither field.
- `plans/product-test.md`: Step 2 returns no problem for a contract without code paths. This includes one with both a command and a reason, while the scope's "With both it fails too" can be read as covering that rare case.

Highest open severity: medium
