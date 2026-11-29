<!-- charter-intent-review -->
Commit: b54f6f8430ba1cfe17ad14f35d62eb56bca8e234

## Changed since the last report
This is the first report. The change request adds `intents/run-from-an-issue.md` and `plans/run-from-an-issue.md`.

## Answers

### intents/run-from-an-issue.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: does not hold: "The stop rules of the contract hold in the run: the limits of the acceptance loop, the review loop, and the refusals.": this item of #92 is in neither scope part. The turn limit, time limit and stop switch are not these three limits. The brief in the plan names none of them. Proposed text for the scope, with a check: "In a run, the agent stops at `limits.acceptance_loop` and `limits.refusals` and writes the reason to `.charter-run/blocked.md`; after a run, a person handles review findings, so the run has no review loop." Or put the limits out of scope and name the later work item.
- Q5: does not hold: "The workflow checks that the run used the settings that `charter-check boundary` printed from the contract.": this item of #92 is in neither scope part. Passing the settings on the command line does not check that the run used them. Proposed: add that check as a script step before publishing, with an acceptance check, or put it out of scope and change E8.
- Q6: does not hold: "The settings of the run, from `charter-check boundary` on the contract of the main branch with the organization source (#91, decision E8).": E8 in `docs/decisions.md` also says "The workflow of the run checks that the run used them." The intent's ordered list of steps has no such check. Proposed: add it, with its failure blocking publication, or change E8 through a reviewed change.
- Q6: does not hold: "The run writes it with the code.": `AGENTS.md` says of the plan that "the code starts after the acceptance", and the Build row of `docs/product.md` says "`plan.md`, accepted before the code". Here, acceptance by the intent reviewer or by a person's merge comes after the code is written. Proposed: accept the plan before the agent writes code, or state the exception for a run and change those rules to match, with a person's approval.
- Q7: holds
- Q8: holds

## Notes
- `intents/run-from-an-issue.md`: #92 also asks the tracker skill to give "the order of the first work items of a new product". The intent drops this part without putting it out of scope.
- `plans/run-from-an-issue.md`: the `result` command lacks `--git-dir`, and the plan omits copying `.git` before the agent and restoring it afterwards. The code, the tests and `docs/contract.md` include this protection.
- `intents/run-from-an-issue.md`: no check specifically tries the clause that the setup step "creates nothing on the code host".
- `intents/run-from-an-issue.md`: decision C6 says "one setting stops all agents", but `CHARTER_RUNS` only stops new runs from starting. The intent cites #12, which I could not read, so I could not tell whether it narrows C6.
- `intents/run-from-an-issue.md`: it says `Status: done`, but the change request says no run has happened on a runner, so manual checks 15 and 16 are still open.

Highest open severity: high
