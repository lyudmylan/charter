<!-- charter-intent-review -->
Commit: f4144cb611012c2fc3c3224abe04f22740d6ad92

## Changed since the last report
- `intents/no-status-line.md`:
  - It now says how a plan reaches the main branch in a run and in a session, and what happens when a plan is merged before its code.
  - It drops the count of older intents and the version sentence.
  - It says the list of older intents cannot grow.
  - Check 2 now covers the fault for a missing test, the case with no plan, and the fixed size of the list.
- `plans/no-status-line.md`: step 4 drops the count and adds the test case of a plan merged before its code.

The earlier medium finding, on when a plan arrives, is resolved. The new text matches the session and run order in `AGENTS.md`, and no tier in `charter.toml` has the approver `agent`. The two earlier low findings, on the version sentence and the count in the intent and plan, are also resolved.

## Answers

### intents/no-status-line.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes
- `intents/no-status-line.md`: "the test then fails and names each test that does not exist" is not exact. When the test file is missing, `problems_of` in `tests/test_intents.py` names only the file, not the test in it. "names each missing test file or test" would match.
- `intents/no-status-line.md`: the out-of-scope part leaves out the issue's out-of-scope item, "Other closed paths that a run may need to change." Adding it would keep the limit of the work item in the intent.
- The epic #82, which issue #117 names, could not be read: `gh issue view 82` said the issue is not in this case. Q6 was checked against the product document, `AGENTS.md`, `charter.toml` and the decision recorded in #117.

Highest open severity: low
