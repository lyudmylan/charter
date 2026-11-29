<!-- charter-intent-review -->
Commit: 16ec951e22bb2cb2b65b286ec3bd9681690ae7b9

## Answers

### intents/code-reviewer.md
- Q1: holds
- Q2: does not hold: "The lines `Dropped finding: <reason>` and `False finding: <reason>` hold for the reviewer of the code too.": no check sentence names this. The test of check 4 looks for the lines, but the sentence of check 4 does not name them. Add to check 4: "and says that a finding answered by one of these lines is closed".
- Q2: does not hold: "The depth follows `tiers.<tier>.review` of the tier of the change, which the workflow reads from the contract of the main branch.": check 15 names only what the command prints. No check says that the workflow reads the base contract and gives the depth to the reviewer. Add a check, with a test that fails if the workflow reads the contract of the change request: "The workflow reads the tier and the depth from the contract of the base branch and gives both to the reviewer."
- Q2: does not hold: "A report after the first starts from the diff since the commit of the report before it, as the reviewer of intents does.": no check sentence names this. Add to check 4: "and a later report starts from the diff since the commit of the report before it".
- Q2: does not hold: "The contract of this repo and the template set the field to `false`.": no check sentence names this. The test of check 12 asserts it, but the sentence of check 12 does not. Add: "The contract of this repo and the template set `review.code_blocks` to `false`."
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: does not hold: "The checklist, a skill `change-review` of `charter-practices`.": this contradicts decision D7 in `docs/decisions.md`: "Review uses the built-in code review and security review. Charter has no review skill." The intent explains what the built-in review lacks, but does not replace D7, and the change request leaves the record unchanged. The record says: "A decision changes only through a reviewed change to this file." Add to the scope: "`docs/decisions.md`: a new decision replaces D7. Charter has its own checklist for the review of code, because the built-in review does not know the intent and the plan and writes no severity line; a repo can run the built-in review beside it." Make that change in the record.
- Q7: holds
- Q8: holds

## Notes
- `intents/code-reviewer.md`: the goal says "Each change request" outside the two folders gets a report, but the scope gives a fork no review. The goal could except forks.
- `intents/code-reviewer.md`: the scope says the last step fails a run that added no "such report", which includes the severity line. Check 2 and the plan require only a new report with the marker and the head commit, and the script does not check the severity line. With the flag set, the verdict treats a missing line as blocking.
- `intents/code-reviewer.md`: the issue asks the evidence record to hold the findings, and each dropped one with its reason. The intent names only the reports and the round, and the record keeps a severity for each code report, not the findings. The existing `dropped_findings` key comes from the text of the change request.
- `plans/code-reviewer.md`: it cites a leader's decision of 2026-11-20 that one merge accepts the intent, plan and code. `AGENTS.md` says code starts after the plan is accepted, and `docs/product.md` says a person approves acceptance checks before work starts. I found no record of this exception in `docs/decisions.md`, and I could not read the milestone's epic (#13 was unavailable).

Highest open severity: high
