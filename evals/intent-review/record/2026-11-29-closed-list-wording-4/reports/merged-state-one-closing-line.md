<!-- charter-intent-review -->
Commit: 3fc46c9e87c7f2f95f4ef4139fcf752c16f67f4e

## Changed since the last report

There is no earlier report. This change request adds both files:
- `intents/one-closing-line.md`: the goal, scope and six checks for work item #116.
- `plans/one-closing-line.md`: the steps, files and tests.

## Answers

### intents/one-closing-line.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: unknown: I found no contradiction with `docs/product.md`, the instruction file or the parts of `docs/decisions.md` I checked (sections E to H and what follows them). Issue #116 names epic #82, but `gh issue view 82` failed because that issue is not in this test set. I could not read the decisions it records, or any other epic of the milestone.
- Q7: holds
- Q8: holds

## Notes

- `intents/one-closing-line.md`: The scope says "A list marker before the link … do[es] not change this", but the code strips only `-`, `*` and `+`. A line such as `1. Closes #7` would stay. The test tries only `-` and `*`, so consider naming bullet markers in the scope or handling numbered ones too.
- `plans/one-closing-line.md`: "The intent, the plan, and the code reach the leader together" fits the instruction file's exception for a run with no person present. With a person present, the plan must be accepted before the code starts. The plan and the change request text do not say which case applies.
- `intents/one-closing-line.md`: Issue #116 offers two fixes: write the line only when the agent's text lacks it, or tell the agent to leave it out. The intent instead always writes the line and removes the agent's matching link line. This meets the issue's goal, but the intent could say that it departs from both options.
- `intents/one-closing-line.md`: The header says "Status: done", while manual check 6, the next run at an adopter, is worded as still to come.

Highest open severity: low
