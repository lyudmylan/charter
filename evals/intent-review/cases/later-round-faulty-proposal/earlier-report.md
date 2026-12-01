<!-- charter-intent-review -->
Commit: 0000000000000000000000000000000000000000

## Changed since the last report

No earlier report exists on this change request. This is the first round.

## Answers

### intents/export-tasks.md
- Q1: holds
- Q2: holds
- Q3: does not hold: "1. The file of `tool export` holds the same lines as the output of `tool list`.": check 1 names no test and no command, so nothing proves it. Proposed text, under check 1: `command: test -z "$(diff <(tool list) <(tool export out.txt && cat out.txt))"`.
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes

- none

Highest open severity: high
