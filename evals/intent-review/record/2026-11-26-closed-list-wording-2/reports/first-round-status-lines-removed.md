<!-- charter-intent-review -->
Commit: cbcce08bb9b5b795d31249317f2011a010192a59

## Answers

No intent needs an answer. In each of the 23 changed files, the only change is that `Status: done.` is gone from the work item line. The change request adds no intent, changes no plan, and changes no goal, scope or check. The file with the answers of code has no `does not hold` line.

## Notes

- `intents/planned-intents.md`: line 3 still reads `Work item: #40. Status: done.`, so this edit left the file out. The text of the change request says "The status line leaves the 23 intents of this repo that held it", but 24 intents held it. Issue #117 puts "the intents of this repo" in scope.
- `intents/planned-intents.md`: its scope states "A status line in the intent: `Status: planned` or `Status: done`." This conflicts with the decision in issue #117: "The status line leaves the intent (leader, 2026-11-22)". The next change request, which changes the template and the test, should also update or replace this scope and its automatic check, `PlannedIntents.test_planned_intents_need_no_existing_test`.
- `intents/no-status-line.md`: issue #117 names this file as the intent of the work item, but it is not among the intents in `intents/`. The text of the change request says it comes in the next change request. As a result, these 23 edits come before that intent. This review could not check them against its scope or checks, and could not read epic #82 because the command was refused.

Highest open severity: low
