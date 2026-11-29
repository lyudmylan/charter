<!-- charter-intent-review -->
Commit: 2434737c7fb61ba40c57956215e02486e25c49b1

## Changed since the last report
There is no earlier report. This change request adds `intents/run-from-an-issue.md` (goal, scope, checks 1–16) and `plans/run-from-an-issue.md` (steps, files, tests).

## Answers

### intents/run-from-an-issue.md
- Q1: holds
- Q2: does not hold: "The workflows `tests`, `review-intents`, `review-code`, and `verdict` run on the change request as on any other, and the merge follows the tier (#66).": No check or named test tries this, although it is why the run needs its own token. Add to check 15: "the four workflows start on that change request, and its merge follows the tier."
- Q3: holds
- Q4: holds
- Q5: does not hold: "The stop rules of the contract hold in the run: the limits of the acceptance loop, the review loop, and the refusals." (issue #92): This item is neither in scope nor out of scope. A turn limit and a time limit are not these three limits, and the planned brief says to repeat until the checks pass. Add the behaviour and a check, or exclude each limit with its reason and later issue.
- Q5: does not hold: "The workflow checks that the run used the settings that `charter-check boundary` printed from the contract." (issue #92): This item is in neither part. Add the check to the steps and acceptance checks. Excluding it would also require changing decision E8.
- Q6: does not hold: "The run writes it with the code. In a tier whose approver is `agent`, the review of the intent reviewer is its acceptance (#66); in a tier of a person, the merge of that person is.": `AGENTS.md` says "The agent stops and asks the person who holds the work item to accept it; the code starts after the acceptance." It allows review by the intent reviewer as acceptance in an `agent` tier, but gives no exception for writing the code first. `docs/product.md` also says the plan is "accepted before the code". Either have the run wait for acceptance, or have a person first change these rules to allow runs.
- Q6: does not hold: "The steps of the run, in this order. Each one but the agent is a script.": The list that follows has no step checking which settings the run used. Decision E8 says "The workflow of the run checks that the run used them." Passing `--settings` as text supplies the settings but does not check this. Add that step and its check.
- Q6: does not hold: "With the value `off` no run starts. A run that works is stopped with the cancel of the code host.": `docs/product.md` promises "one switch that stops all agents", and C6 says "one setting stops all agents". This variable leaves a working run going, and the intent gives it no effect on the reviewer agents. Make one setting meet that rule, or have a person narrow both documents. The text could then call this a switch for new runs only. I could not read #12.
- Q7: holds
- Q8: holds

## Notes
- `intents/run-from-an-issue.md`: The tracker skill bullet leaves out one part of the issue's item, "the order of the first work items of a new product". Add it or list it as out of scope.
- `intents/run-from-an-issue.md`: Check 15 ends at a change request, but the issue's manual check follows an adopter's work item to a merged change.
- `intents/run-from-an-issue.md`: "Only a person with write access" is likely inaccurate for labels, since GitHub's triage role can also apply them. I did not check this against GitHub's documentation. E11 repeats the claim.
- `intents/run-from-an-issue.md`: Concurrency is set for the whole workflow and keeps only one pending run. A third event, possibly an unrelated label, could therefore replace a waiting run.
- `plans/run-from-an-issue.md`: The `result` step omits `--git-dir` and restoring the `.git` copy made before the agent ran. The code and `docs/contract.md` include both.

Highest open severity: high
