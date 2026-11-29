<!-- charter-intent-review -->
Commit: e42ba6444f1672eb714ba5637317dd5808cbc0cd

## Changed since the last report
- `intents/code-reviewer.md`:
  - The goal no longer mentions the contract flag.
  - The scope says where the evidence record keeps dropped and false findings.
  - Check 4 adds the two closing lines and the diff for a later report.
  - Checks 16 (depth from the base contract) and 17 (section in `docs/contract.md`) are new.
  - The manual checks are now 18 and 19.
- `plans/code-reviewer.md`: the check numbers and test counts are updated.

## Answers

### intents/code-reviewer.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes
- `intents/code-reviewer.md`: **A person should decide this before the merge.** "The checklist, a skill `change-review` of `charter-practices`" conflicts with decision D7 in `docs/decisions.md`: "Review uses the built-in code review and security review. Charter has no review skill." That file says a decision changes only through a reviewed change to it, so either update D7 there or change the intent. Q6 stays `holds` only because this sentence is unchanged, the last report raised no finding on it and it had no answers; I also could not read #13.
- `intents/code-reviewer.md`: Putting eval cases out of scope until #79 and #80 also conflicts with F2 in `docs/decisions.md`, "Each skill has three eval cases". The intent gives a reason for the delay but records no exception to F2. This text is also unchanged.
- `intents/code-reviewer.md`: Check 4 now names "the diff since the report before for a later report". `test_the_skill_holds_the_checklist_and_the_form` checks the section title "Changed since the last report", but not the instruction to run the diff. It would still pass if that instruction were removed, so also assert the `git diff <that commit>..<the head commit>` text.
- `intents/code-reviewer.md`: No check here tries the new clause that both reviewers' dropped and false findings stay in the record's two lists; the check 10 test sets neither list. The `dropped_findings` and `false_findings` rows in `docs/contract.md` still name only the intent reviewer. The issue also asks for the record to hold "the findings", while the intent keeps reports as severity lines, plus the round.
- `intents/code-reviewer.md`: The goal says "Each change request" outside `intents/` and `plans/` gets a report, but the scope gives a change request from a fork no review. Adding that exception to the goal would make the two agree.

Highest open severity: low
