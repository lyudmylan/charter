<!-- charter-intent-review -->
Commit: 0cb2c32e5bd10a7c1dfe3ac38135dcdf2c662c99

## Changed since the last report

There is no earlier report. This change request adds both files:
- `intents/record-of-a-run.md`: the goal, scope and checks for the record of an agent run (#93).
- `plans/record-of-a-run.md`: the steps, files and tests.

## Answers

### intents/record-of-a-run.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes

- `intents/record-of-a-run.md`: Issue #93 lists "the tokens" and "the cost figure when the host gives one" among the things the runner reports. The intent keeps turns, duration and cost, but names tokens neither in scope nor out of scope. One out-of-scope line with the reason would close this.
- `intents/record-of-a-run.md`: The issue says "The intent names the fields after a look at a real run." The intent names them, but check 8 says the first run (#92) is still needed, and the intent records no look at a real run.
- `plans/record-of-a-run.md`: Step 4 gives `flawed` when a newest review report "has no severity line". Under the intent, a ready change at the run's commit with no open finding is `success`. The two differ in this rare case, for example for a code review in its shadow period. `docs/contract.md` and the test follow the plan, so the intent's `flawed` rule could say the same.
- `plans/record-of-a-run.md`: Step 4 also gives `manual` when `head_commit` is missing. The intent defines `manual` only as a head commit that differs from the run's commit, explained by a later push. The intent could name the missing case too.

Highest open severity: low
