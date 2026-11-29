<!-- charter-intent-review -->
Commit: c827bb6b14cffb3620342e8dde1379bca7fecd7a

## Changed since the last report

There is no earlier report, so this review covers the whole change.
- `intents/sandbox-on-the-code-host.md`: new file with the goal, the scope, the out-of-scope part, and checks 1 to 7.
- `plans/sandbox-on-the-code-host.md`: new file with seven steps and the list of files.

## Answers

### intents/sandbox-on-the-code-host.md
- Q1: holds
- Q2: holds
- Q3: unknown: Each automatic check names a test that exists, tries the main case of its sentence, and can fail. I could not confirm the proof behind "The results of the test are on #113" or "the log of the test run that #113 names" (check 6). The `gh issue view` output showed the issue body but no comment with results or a named run.
- Q4: holds
- Q5: does not hold: "A sandbox other than the one of Claude Code." (out of scope in #113): neither the scope nor the out-of-scope part of the intent has this item. Add to "Out of scope": "A sandbox other than the one of Claude Code."
- Q5: does not hold: "A machine that the adopter hosts." (out of scope in #113): neither the scope nor the out-of-scope part of the intent has this item. Add to "Out of scope": "A machine that the adopter hosts."
- Q6: holds
- Q7: holds
- Q8: does not hold: "`charter-check boundary` adds the key `sandbox.autoAllowBashIfSandboxed`, with the value true: a command that runs inside the sandbox needs no approval.": the work item changes the product's behaviour, and the repo has a product test (`python3 tests/product.py`), but the intent names no scenario of it that shows the change. The current scenarios run the boundary gate, but not `charter-check boundary` or the run brief. Add an automatic check such as: "The product test has the step `boundary settings`: in the new repo, `charter-check boundary` prints settings with `sandbox.autoAllowBashIfSandboxed` true. command: `python3 tests/product.py`". Add that step, and `tests/product.py`, to the plan.

## Notes

- `plans/sandbox-on-the-code-host.md`: it says the intent, the plan, and the code reach the leader together, with one merge approving all three. `docs/product.md` says a person approves acceptance checks before the work starts. `AGENTS.md` allows a plan to arrive with the code in a run with no person present, and the plan does not say this was such a run.
- `intents/sandbox-on-the-code-host.md`: it says the sandbox starts each command on Ubuntu 24.04 with the installed profile. #113 says the open defect affects both 24.04 and 26.04. The intent could say why the issue's statement about 24.04 differs from the test result.
- `intents/sandbox-on-the-code-host.md`: the scope asks for the reason for the image in a workflow comment. The test for check 2 tries only the image name. Both changed workflows have the comment.

Highest open severity: medium
