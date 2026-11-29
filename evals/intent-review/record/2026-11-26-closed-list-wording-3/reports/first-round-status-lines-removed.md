<!-- charter-intent-review -->
Commit: 1c52e618d3dcfc5fdfbef3fc05803f76fcb06531

## Changed since the last report

There is no earlier report, so this list compares the head with `origin/main`. In each file below, only `Status: done.` leaves the work item line. No file in `plans/` changed.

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

No intent needs an answer. The change request adds no intent, adds or changes no plan, and changes no intent's goal, scope or checks.

## Notes

- `intents/planned-intents.md`: line 3 still holds `Status: done`. The change request says the line leaves "the 23 intents of this repo that held it", but with this file 24 held it. Issue #117 puts "the intents of this repo" in scope, so remove the line here or say why it stays.
- `intents/planned-intents.md`: its scope still says "A status line in the intent: `Status: planned` or `Status: done`", and that "The status in the intent is the state of its acceptance checks". Issue #117 records that the status line leaves the intent, so the intent for #117 should say that it replaces these sentences and what happens to check 1 of this file.
- `intents/no-status-line.md`: issue #117 names this file, but it is not in the repo, and the change request puts it in the next one, together with the template and the test. The instruction file requires a work item's intent to be approved through a change request before the code, so the intent should be approved before that code is written.
- `tests/test_intents.py`: `status_of` treats an intent with no status line as done, so the tests and scripts that these 23 intents name are still checked. I read this in the code and did not run the test.

Highest open severity: low
