<!-- charter-intent-review -->
Commit: f744a3e7a1c6f65625309a6a4e91168c2516851b

## Answers

No intent needs an answer. In each of the 23 changed intents, the only edit removes `Status: done.` from the work item line. No goal, scope or check changes, and the change request adds no intent and adds or changes no plan. The file with the answers of code has no `does not hold` line.

## Notes

- `intents/planned-intents.md`: line 3 still reads `Status: done.`. This leaves it out of #117's scope, "the intents of this repo", and makes the change request's "the 23 intents of this repo that held it" wrong, because this is one more. Remove the line here, or say why it waits for a later change request.
- `intents/planned-intents.md`: its scope still says "A status line in the intent: `Status: planned` or `Status: done`", while #117 records that "The status line leaves the intent". The next change request should deal with this intent along with its check, `PlannedIntents.test_planned_intents_need_no_existing_test`.
- `intents/no-status-line.md`: #117 names this intent, but it isn't in the repo at this head. The change request says it comes in the next one, so these 23 edits come before that work item's intent. Until the template changes too, `charter/templates/intent.md` still writes `Status: planned`.

Highest open severity: low
