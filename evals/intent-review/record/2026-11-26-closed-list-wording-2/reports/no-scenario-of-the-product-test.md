<!-- charter-intent-review -->
Commit: 6e9eabc885454904b2dcee5cf59d000cd65836b3

## Changed since the last report
There is no earlier report, so this one covers the whole change.
- `intents/sandbox-on-the-code-host.md`: new file with the goal, scope, out of scope and checks 1 to 7.
- `plans/sandbox-on-the-code-host.md`: new file with the steps and the files to change.

## Answers

### intents/sandbox-on-the-code-host.md
- Q1: holds
- Q2: holds
- Q3: unknown: The five automatic tests exist, and each tries the main case of its sentence. Check 6 relies on "the log of the test run that #113 names". The text of #113 that `gh issue view` returned names no test run and shows no results, and no comments came back. I could not read that proof.
- Q4: holds
- Q5: does not hold: "Ubuntu 26.04: the workflow moves to it when Claude Code corrects the defect.": this opens the intent's out-of-scope part, which lacks two items that #113 lists as out of scope. The intent's scope does not hold them either. Add: "A sandbox other than the one of Claude Code. A machine that the adopter hosts."
- Q6: holds
- Q7: holds
- Q8: does not hold: "A run of an agent on a machine of the code host runs the quality commands of the repo inside the sandbox, with no question to a person, and each limit of the sandbox holds.": the repo has a product test (`checks.product`, `python3 tests/product.py`), and this work item changes the run settings, workflow and brief. The intent names no scenario of that test that shows the change. The current steps of `tests/product.py` do not run `charter-check boundary` or check the run workflow or brief. Add a scenario and name it, for example: "Product test: in `tests/product.py`, after the setup step, `charter-check boundary` on the new repo prints `autoAllowBashIfSandboxed` as true."

## Notes
- `plans/sandbox-on-the-code-host.md`: it says the intent, the plan and the code reach the leader together, and one merge approves all three. `AGENTS.md` says that, outside the cases it excepts, the code starts after the plan is accepted. `docs/product.md` says a person approves the acceptance checks before the work starts.
- `plans/sandbox-on-the-code-host.md`: step 1 makes the test run the evidence for check 6 and deletes its branch after the merge. Record the run's link and results on #113 so the evidence can still be found and read.
- `intents/sandbox-on-the-code-host.md`: check 2's test tries the image name but not the scope's "with the reason in a comment".
- `intents/sandbox-on-the-code-host.md`: the status is "done", but check 7 depends on the next agent run at an adopter. The files and PR text I read report no result for it.
- `intents/sandbox-on-the-code-host.md`: "the two commands" mostly means `charter-gate` and `charter-check`, but check 6 also has "the two commands of a package manager" and does not name them.

Highest open severity: medium
