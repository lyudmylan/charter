<!-- charter-intent-review -->
Commit: 1cee29ee0c53e4e93c153cd55617e455092bda57

## Changed since the last report

- `intents/update-a-repo.md`:
  - Scope: the command also refuses a contract whose version line it cannot change, and a refusal comes before the first write.
  - Check 5: adds that refusal, and says a version that is not a row of numbers cannot run.
  - Check 8: names the step "update of a repo".
  - Check 9: says it follows the merge, and a failure opens a new issue.
- `plans/update-a-repo.md`: no change.

The earlier report has no answers in the question form. Unchanged sentences without an earlier finding are therefore taken to hold. Its findings on checks 8 and 9 were answered again, and the new text resolves both.

## Answers

### intents/update-a-repo.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes

- `intents/update-a-repo.md`: no automatic check tries a successful fetch of the old templates at their tag. Checks 1 and 2 supply a local folder, and check 6 tries only a failed fetch, so a wrong tag form could pass them. This sentence is unchanged, so it holds under the rule for later rounds. A test that fetches from a local tagged repo would cover it without a network.
- `plans/update-a-repo.md`: "The intent, the plan, and the code reach the leader together, and the merge of the leader approves the three." The instruction file allows acceptance after the code for a run with no person present, or by the intent reviewer in a tier whose approver is `agent`. Otherwise it requires acceptance before the code. The plan does not say that either exception applies.
- `intents/update-a-repo.md`: issue #97 says that for a file with no content of the repo, the command "writes the file of the new version and shows the difference". The scope prints the repo's lines only for a file changed by hand, which narrows that item.

Highest open severity: low
