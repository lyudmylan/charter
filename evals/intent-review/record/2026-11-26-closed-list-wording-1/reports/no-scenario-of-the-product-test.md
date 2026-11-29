<!-- charter-intent-review -->
Commit: f97270eb8c92f3803d63bd3e12f2ac96b9eb3e44

## Answers

### intents/sandbox-on-the-code-host.md
- Q1: holds
- Q2: holds
- Q3: unknown: for the automatic checks, each named test exists and tries the main case of its sentence; I read the tests but did not run them. I could not confirm the proof behind "The results of the test are on #113." or "from the log of the test run that #113 names". The text that `gh issue view 113`, with and without `--comments`, returned showed no results comment and named no run or log.
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: does not hold: "A run of an agent on a machine of the code host runs the quality commands of the repo inside the sandbox, with no question to a person, and each limit of the sandbox holds.": the work item changes what the product does (the settings that `charter-check boundary` prints, the brief and the run workflow), but the intent names no scenario of the product test that shows the change. `tests/product.py` has no step that prints these settings. Proposed text, with that step added to `tests/product.py`: "Product test: in `tests/product.py`, the scenario `boundary settings` runs `charter-check boundary` in the repo that the setup step made, and finds `autoAllowBashIfSandboxed` true and `allowUnsandboxedCommands` false in the output." This scenario would show the settings change. Checks 6 and 7 still cover behaviour on a machine of the code host.

## Notes
- `intents/sandbox-on-the-code-host.md`: check 6 relies on a log "that #113 names". A link or identifier for the test run, recorded on #113, would let the leader and a reviewer find the evidence. The change request says the results are in a comment there.
- `intents/sandbox-on-the-code-host.md`: the issue excludes "A sandbox other than the one of Claude Code" and "A machine that the adopter hosts". "Out of scope" lists neither, although the goal and scope speak only of machines of the code host and of Claude Code's sandbox. Adding both lines would make the boundary explicit.
- `plans/sandbox-on-the-code-host.md`: "The intent, the plan, and the code reach the leader together, and her merge approves the three." `AGENTS.md` says the intent is approved through a change request before the code, and with a person present the code starts after the plan is accepted. It allows the plan to come with the code in a run with no person present. The leader should confirm that this order is acceptable here.
- `intents/sandbox-on-the-code-host.md`: the header says "Status: done", but check 7 depends on the next agent run at an adopter, with this version.
- `intents/sandbox-on-the-code-host.md`: "the two commands" means `charter-gate` and `charter-check` in most places, while check 6 also has "the two commands of a package manager". Naming the latter would avoid confusion.

Highest open severity: medium
