<!-- charter-intent-review -->
Commit: 4bf59b9e75329d3f183120c2fa4072d4225d631c

## Changed since the last report

- `intents/code-reviewer.md`:
  - The goal no longer mentions the contract flag.
  - The scope now says where the dropped and false findings stay in the evidence record.
  - Check 4 adds the two lines that close a finding, and the diff for a later report.
  - Checks 16 (depth from the base contract) and 17 (section in `docs/contract.md`) are new.
  - The manual checks are now 18 and 19.
- `plans/code-reviewer.md`: the check numbers are updated. The test counts are now twelve for the gate class and seven for the workflow class.

## Answers

### intents/code-reviewer.md
- Q1: holds
- Q2: does not hold: "The evidence record holds the reports and the round of the code review; the dropped and the false findings of both reviewers stay in the two lists that the record has, with their reasons.": No check names or tries the second half. Check 10 and its test cover only the reports and the round. `test_record_has_the_documented_form` checks only that the dropped list is empty and that the record's keys are present. `test_finding_lines` reads the lines from text, but no check of this intent names it, and it does not reach the record. Proposed text for check 10: "The evidence record holds the reports and the round of the code review, and its two lists hold each dropped and each false finding with its reason." Extend `test_the_record_holds_the_code_review` to put a reason in each list of the facts and read both from the record.
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

The other points of the earlier first finding now have checks: the base contract in check 16, the later diff and the closing lines in check 4, and the contract document in check 17. The earlier point about the goal is resolved too.

## Notes

- `intents/code-reviewer.md`: Check 4 now names "the diff since the report before for a later report". `test_the_skill_holds_the_checklist_and_the_form` asserts only the heading "Changed since the last report", so it would still pass without the `git diff` instruction. Also assert that instruction.
- `intents/code-reviewer.md`: The goal says "Each change request that changes a file outside `intents/` and `plans/` gets a report", but the scope and check 1 give a fork no review. The goal could name this exception.
- `intents/code-reviewer.md`: The issue says the evidence record "holds the findings". The intent narrows this to the reports (collected as severity lines), the round, and the lists of dropped and false findings.

Highest open severity: medium
