<!-- charter-intent-review -->
Commit: 5160573b4bf7eba6fdc65d7b41fa85764c666160

## Answers

### intents/code-reviewer.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: does not hold: "The checklist, a skill `change-review` of `charter-practices`.": `docs/decisions.md` D7 says "Review uses the built-in code review and security review. Charter has no review skill." The "Built-in first" item gives a reason for a new skill, but this change request does not replace D7. Proposed: add a decision to `docs/decisions.md`, approved by the leader, that replaces D7 with this reason, mark D7 as replaced, and name the new decision in the intent.
- Q6: does not hold: "The allowed tools read files and post one comment, and no step runs the code of the change request.": the reviewer runs with no person present and posts the comment itself, with a token of the code host. `docs/product.md` says such an agent "holds no credential of the code host. A script publishes its result after a check of what it changed." Decision E7 also says that a run without a person holds no such credential. Proposed: "The allowed tools only read. The agent returns the report, and a script step checks it and posts it." The other choice is for the leader to approve a stated exception for reviewers in `docs/product.md` and beside E7.
- Q7: holds
- Q8: holds

## Notes
- `intents/code-reviewer.md`: the scope says that the depth comes from the contract of the main branch. Check 15 tries the `tier` command, and the check 1 test checks that the depth reaches the prompt. No named test fails if the workflow reads the change request's own contract instead.
- `intents/code-reviewer.md`: the issue asks the evidence record to hold the findings. The intent narrows this to the reports, which the facts and the record carry as severity lines, plus the round and the severity of the newest report. The issue's exclusion of the reviewer's identity on the code host is also missing from "Out of scope".
- `intents/code-reviewer.md`: the goal says that each change request with code gets a report, but the scope gives a change request from a fork no review. "Each change request from a branch of this repo" would fit both.
- `plans/code-reviewer.md`: it says the leader's merge of one change request accepts the intent, the plan and the code. `AGENTS.md` says that code starts after the plan is accepted, and D5 says that a person approves the acceptance checks before the code starts. The plan records a decision of the leader, but this order differs from both.
- `intents/code-reviewer.md`: check 3 allows differences only in the place of the skill and the address of Charter. Its test also accepts that this repo takes the scripts from the base branch. This repo reads the skill from the change request, so a change request can edit the checklist that reviews it.

Highest open severity: high
