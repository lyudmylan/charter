<!-- charter-intent-review -->
Commit: fc90c387a3fd40bd52a2f0501c0edb76d4680da3

## Changed since the last report

There is no earlier report. This change request adds both files:
- `intents/run-from-an-issue.md`: the goal, the scope, the out-of-scope part, and checks 1 to 16.
- `plans/run-from-an-issue.md`: the steps, the files, and the tests.

## Answers

### intents/run-from-an-issue.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: does not hold: "The stop rules of the contract hold in the run: the limits of the acceptance loop, the review loop, and the refusals.": this item of issue #92 is in neither the scope nor the out-of-scope part. A limit of turns and a time limit are not these three limits. Add to the scope how each limit holds in a run, with a check for each, or add to "Out of scope": "The count of the acceptance loop, the review loop, and the refusals in a run: <the later issue>."
- Q5: does not hold: "The workflow checks that the run used the settings that `charter-check boundary` printed from the contract.": this item of issue #92 is in neither part. Passing the settings as text does not check that the run used them. Decision E8 and `intents/boundary-of-a-run.md` also expect this check. Add to the scope the step that makes it, with an automatic check that fails when the run did not use the settings. To defer it instead, name it in "Out of scope" and change E8 through review.
- Q6: does not hold: "The run writes it with the code. In a tier whose approver is `agent`, the review of the intent reviewer is its acceptance (#66); in a tier of a person, the merge of that person is.": for a tier of a person, `AGENTS.md` says "The agent stops and asks the person who holds the work item to accept it; the code starts after the acceptance." A merge comes after the code. The Build row of `docs/product.md` also says "`plan.md`, accepted before the code." The brief tells the agent to read `AGENTS.md`, so it gets both rules. Either make a run in such a tier stop after the plan until a person accepts it, or have a person change the rule in the contract, `AGENTS.md` and the product document to state the exception for runs.
- Q7: holds
- Q8: holds

## Notes

- `intents/run-from-an-issue.md`: the bullet on the skill `tracker` leaves out "the order of the first work items of a new product", which issue #92 includes in that item.
- `intents/run-from-an-issue.md`: check 15 ends at a change request. The manual check in the issue ends at a merged change of an adopter.
- `plans/run-from-an-issue.md`: it omits `--git-dir` and the copy of `.git` that replaces the agent's `.git`, which the workflow and `docs/contract.md` include. The intent's scope does not state this protection either.
- `intents/run-from-an-issue.md`: "a second one waits" and an outcome "in each case" may fail in some event orders. As I understand GitHub concurrency, which I did not check here, a newer pending run replaces an older one. The group is set for the whole workflow, so an event for another label could drop a waiting run with no comment on its issue.
- `intents/run-from-an-issue.md`: `CHARTER_RUNS` only stops new runs from starting. `docs/product.md` and decision C6 describe one switch that stops all agents, and the new row E12 does not amend C6. I could not read #12, which the intent cites for this decision.

Highest open severity: high
