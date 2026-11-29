<!-- charter-intent-review -->
Commit: 349730cac86dabd9894d337ef4179b886379d50d

## Changed since the last report

`intents/toolchain-in-the-tests-workflow.md`:
- **Goal:** a function now reads the marked place back, "so that a later update can keep it".
- **Check 1:** it now also covers the template's comment line, which says the steps run with no secret.
- **Check 5:** it now says that the later change that moves the verdict workflow also changes this test.

`plans/toolchain-in-the-tests-workflow.md` did not change.

## Answers

### intents/toolchain-in-the-tests-workflow.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes

- `intents/toolchain-in-the-tests-workflow.md`: "the workflow is the one of today plus the two lines" leaves out the template's comment line, which check 1 now names, and the move of the checkout action to `v7`. You could write "plus the block's comment and marker lines, with the new checkout version".
- `plans/toolchain-in-the-tests-workflow.md`: the plan records a leader decision of 2026-11-20 that one merge accepts the intent, plan and code, while `AGENTS.md` says code starts after the plan is accepted. In the issue text and the issue list, I found no epic that records this decision; the list returned no output.

Highest open severity: low
