<!-- charter-intent-review -->
Commit: 2d69c1940c62d239968900aaf82b83006c6e96f1

## Changed since the last report

There is no earlier report, so this one covers `origin/main...HEAD`. Each file below changes only line 3, the work item line. It loses `Status: done.`, and no other text changes. No file under `plans/` changes.

- `intents/boundary-gate-reads-any-path.md`
- `intents/boundary-of-a-run.md`
- `intents/charter-version-in-ci.md`
- `intents/code-reviewer.md`
- `intents/default-lifecycle-map.md`
- `intents/drafted-reading-review.md`
- `intents/install-from-the-marketplace.md`
- `intents/intent-reviewer.md`
- `intents/one-closing-line.md`
- `intents/plan-before-the-code.md`
- `intents/plan-tier.md`
- `intents/product-test.md`
- `intents/reason-next-to-the-part.md`
- `intents/record-of-a-run.md`
- `intents/review-loop.md`
- `intents/review-rounds.md`
- `intents/reviewer-reads-the-diff-of-a-round.md`
- `intents/run-from-an-issue.md`
- `intents/runs-wait-in-order.md`
- `intents/sandbox-on-the-code-host.md`
- `intents/setup-step.md`
- `intents/toolchain-in-the-tests-workflow.md`
- `intents/verdict-merges.md`

## Answers

No intent needs an answer. The change request adds no intent, changes no plan, and changes no intent's goal, scope or checks. The file of answers from code has no `does not hold` line. I read issue #117. I couldn't read its epic, #82.

## Notes

- `intents/planned-intents.md`: line 3 still has `Status: done`, so 24 intents held the status line, not the 23 that the change request describes. Issue #117 puts the intents of this repo in scope. Remove this line too, or say why it stays.
- `intents/planned-intents.md`: its scope still requires "A status line in the intent: `Status: planned` or `Status: done`". It also says the status and the tracker's state "are not the same fact". Issue #117 records the decision to remove the line. Update or retire this text along with the template and the test in the next change request.
- `intents/boundary-gate-reads-any-path.md` and the other changed files: from the code of `tests/test_intents.py`, an intent with no status line counts as `done`, so its named tests and scripts must still exist. I didn't run the test.

Highest open severity: low
