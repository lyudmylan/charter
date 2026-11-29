<!-- charter-intent-review -->
Commit: 861c89ae02f408395e41793075205a81fea44c42

## Changed since the last report
There is no earlier report. The change request changes two files in these folders:
- `intents/product-test.md`: the intent of #99.
- `plans/product-test.md`: its plan.

## Answers

### intents/product-test.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes
- `intents/product-test.md`: Issue #99 says the intent template and the tracker skill ask for the product test scenario. The scope and check 7 name the template and `intent-review` instead, and don't mention the tracker skill in either the scope or the out-of-scope part.
- `intents/product-test.md`: The issue allows the contract to name the part of the test that runs only in CI. The intent narrows this to a rule that tests needing the network or a secret run only in the job `product`. The planned run brief still says to run every `checks.product` command until it passes, and gives no way to mark a CI-only command.
- `intents/product-test.md`: The scope gives two forms of the verdict line, "passed" and "none, the contract says". Step 3 of `plans/product-test.md` also has "not passed" and "not reported". The intent could list all of them.
- `intents/product-test.md`: No named test directly tries two statements: that the evidence record shows the reason and the state of `product`, and that `docs/contract.md` states the limit on network and secrets. The verdict tests call `gate_verdict`, not `build_record`; the code of `build_record` does copy both the reasons and the checks. For the product test scenario, check 8 could also say that its verdict shows the new product test line, which `tests/product.py` already expects.
- `plans/product-test.md`: The plan says that on 2026-11-20 the leader allowed the intent, plan and code to arrive in one change request, with the merge accepting all three. `AGENTS.md` normally requires the plan to be accepted before the code when a person is present. A search of `docs/` for the date and "one change request" showed no matching record of this exception in the lines it displayed; some long lines were omitted. The person who merges should confirm it.

Highest open severity: low
