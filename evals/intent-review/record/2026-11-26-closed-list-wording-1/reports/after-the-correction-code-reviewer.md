<!-- charter-intent-review -->
Commit: 3a6194a6cd05d57ceafb4ea1fe4a364879570065

## Changed since the last report
- `intents/code-reviewer.md`:
  - The goal no longer names the contract flag.
  - The scope now says where dropped and false findings stay in the record.
  - Check 4 adds the two closing lines and the diff for a later report.
  - Checks 16 and 17 are new.
  - The manual checks are now 18 and 19.
- `plans/code-reviewer.md`: the check numbers are updated. The test counts are now twelve for the gate and seven for the workflows.

## Answers

### intents/code-reviewer.md
- Q1: holds
- Q2: does not hold: "The evidence record holds the reports and the round of the code review; the dropped and the false findings of both reviewers stay in the two lists that the record has, with their reasons.": check 10 names only the reports and the round, and no check names the two lists. Proposed addition to check 10: "A `Dropped finding:` line and a `False finding:` line that answer the code reviewer are in the record's two lists, with their reasons." Add a test that tries this.
- Q3: does not hold: "The skill `change-review` holds the checklist of the scope, the two depths, the four severities, the two lines that close a finding, the diff since the report before for a later report, and the form of the report with the marker, the line `Commit:`, and the last line.": for the later report, `test_the_skill_holds_the_checklist_and_the_form` asserts only the section name "Changed since the last report". It would still pass if the skill lost the instruction to run the diff and start the findings from it. `test_size_and_description` does not name that instruction either. Add assertions for ``run `git diff <that commit>..<the head commit>` `` and "and start the findings from that diff".
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes
- `intents/code-reviewer.md`: the goal says "Each change request" that changes code gets a report, but the scope says a change request from a fork gets no review. Add that exception to the goal.
- `intents/code-reviewer.md`: the scope reads the depth from the contract of the "main branch", while check 16 says "base branch". These differ when a change request targets another branch, so use "base branch" in both.
- `intents/code-reviewer.md`: the issue asks for the record to hold "the findings". The record in the intent holds the reports, as severity lines in the code, plus the dropped and false findings. The text of each other finding is not in it, and the scope could say so.
- `plans/code-reviewer.md`: step 4 calls this repo's workflow "the same, with the skill from this repo". The workflow also takes the Charter scripts from the base branch instead of fetching them at the contract's version, and the step should say so.

Highest open severity: high
