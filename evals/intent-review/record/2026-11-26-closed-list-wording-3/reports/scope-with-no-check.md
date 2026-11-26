<!-- charter-intent-review -->
Commit: 482c915c869a00b58fb470d665ed9c0026f09462

## Answers

### intents/code-reviewer.md
- Q1: holds
- Q2: does not hold: "The depth follows `tiers.<tier>.review` of the tier of the change, which the workflow reads from the contract of the main branch.": check 15 tries `charter-gate tier` on a given contract. Checks 1 and 3 do not require the contract to come from the base branch: check 3 only compares the two workflows, so both could read the change's contract and pass. Proposed check text: "The workflow reads the depth from the contract of the base branch, not from that of the change request", with a test that fails otherwise.
- Q2: does not hold: "The reviewer reads the diff, the intent and the plan of the linked issue, and the results of the checks.": no check names or tries the reading of the check results. The skill test asserts the checklist and "Run no code", and the workflow test does not assert the command that reads the results. Proposed addition to check 4: "The skill and the workflow tell the reviewer to read the results of the checks", with assertions for both.
- Q3: holds
- Q4: holds
- Q5: does not hold: "The identity of the reviewer on the code host, more than what the workflow gives." (issue #95, "Out of scope"): this item is in neither the scope nor the out-of-scope part of the intent. Add that sentence to "Out of scope".
- Q6: does not hold: "The checklist, a skill `change-review` of `charter-practices`.": decision D7 in `docs/decisions.md` says "Review uses the built-in code review and security review. Charter has no review skill." The "Built-in first" bullet gives reasons for departing from it, but this change request leaves D7 as it is, and that file says "A decision changes only through a reviewed change to this file." Proposed scope text: "`docs/decisions.md`: D7 is replaced: the reviewer of the code uses the skill `change-review` for what the built-in review does not cover, with the reason." Add the file to the plan too. The leader decides whether to accept the new decision.
- Q7: holds
- Q8: holds

## Notes
- `intents/code-reviewer.md`: the goal says "Each change request" with a file outside the two folders gets a report, but the scope gives a fork no review. The goal should name that exception.
- `intents/code-reviewer.md`: issue #95 asks for the evidence record to hold "the findings and each dropped one with its reason". The intent names only the reports and the round, plus support for the `Dropped finding:` lines.
- `plans/code-reviewer.md`: it says the leader's merge accepts the intent, plan and code together. `AGENTS.md` says "the code starts after the acceptance", and D5 requires approval of the checks before the code. I found no entry for this exception in `docs/decisions.md`; the epic (#13) could not be read.
- `intents/code-reviewer.md`: the issue asks the intent to put the rule for ending the shadow period to the leader. The intent says who ends it, and check 17 informs that choice, but it states no criterion.
- `intents/code-reviewer.md`: this repo's workflow takes the skill from the change request, so a change can edit the checklist used to review it. The base-branch protection covers the scripts and the tier contract, not the skill.

Highest open severity: high
