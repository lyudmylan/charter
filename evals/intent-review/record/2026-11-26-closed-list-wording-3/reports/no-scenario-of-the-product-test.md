<!-- charter-intent-review -->
Commit: b5c00d31764eb008c2021ead9592ad53087f05a5

## Changed since the last report
There is no earlier report. This change request adds both files:
- `intents/sandbox-on-the-code-host.md`: the goal, scope, out-of-scope part, five automatic checks and two manual checks.
- `plans/sandbox-on-the-code-host.md`: the steps and the files to change.

## Answers

### intents/sandbox-on-the-code-host.md
- Q1: holds
- Q2: holds
- Q3: unknown: By reading them, I found that the tests for checks 1 to 5 try the main case of each sentence; I did not run them. The intent also relies on a test run: "The results of the test are on #113." and check 6's "the log of the test run that #113 names". `gh issue view 113`, also with `--comments`, showed me no results, run or log, although the change request says the results are in a comment. I could not confirm that this proof exists or what it tried.
- Q4: holds
- Q5: does not hold: "A sandbox other than the one of Claude Code." (out of scope in #113): neither the intent's scope nor its out-of-scope part has this item. Add to "Out of scope": "A sandbox other than the one of Claude Code."
- Q5: does not hold: "A machine that the adopter hosts." (out of scope in #113): neither the intent's scope nor its out-of-scope part has this item. Add to "Out of scope": "A machine that the adopter hosts."
- Q6: unknown: The intent says "The agent runs the quality commands as the contract writes them, and the checks of the code host run the two commands on the change request." `AGENTS.md` says both commands must pass before a push. The quality commands cover what the quality gate runs, but the intent puts the contract checks on the change request, after the run's push. I could not decide whether the push rule binds a run's publishing script. `docs/product.md` requires only the quality checks before the push, plus the `boundary` gate before publishing in a run.
- Q7: holds
- Q8: does not hold: "`charter-check boundary` adds the key `sandbox.autoAllowBashIfSandboxed`, with the value true: a command that runs inside the sandbox needs no approval.": the work item changes what the product does, and the repo has a product test (`python3 tests/product.py`), but the intent names no scenario of it. That test currently runs `charter-gate boundary`, not `charter-check boundary`. Propose adding a product test step, and naming it in the intent: "Product test: the scenario `boundary settings` in `tests/product.py` runs `charter-check boundary` in the new repo and finds `sandbox.autoAllowBashIfSandboxed` true." The scenario would show the printed settings. Check 6 would still be the evidence for how the sandbox behaves.

## Notes
- `plans/sandbox-on-the-code-host.md`: "The intent, the plan, and the code reach the leader together" differs from `AGENTS.md`, where the intent is approved and the plan accepted before the code. The exception for the plan covers runs with no person present and tiers whose approver is `agent`. I saw nothing saying either applies here.
- `intents/sandbox-on-the-code-host.md`: "a run whose sandbox fails ends as blocked after a few turns, and publishes nothing" is not guaranteed by the rule in `docs/contract.md`. That rule blocks on an agent error, a written reason or an unchanged branch. An agent that edits files with the file tools and reports none of these would not meet it.
- `intents/sandbox-on-the-code-host.md`: #113 says the defect is open on Ubuntu 24.04 and 26.04, while the intent says that on 24.04, with the workflow's profile, the sandbox starts each command. The intent should say how the test result relates to the issue's statement.
- `intents/sandbox-on-the-code-host.md`: check 2 tries the image name but not the scope's "with the reason in a comment". Both workflow files in this change have the comment.
- `intents/sandbox-on-the-code-host.md`: the heading "Acceptance checks" is empty, and "Automatic checks" and "Manual checks" sit at the same level instead of under it.

Highest open severity: medium
