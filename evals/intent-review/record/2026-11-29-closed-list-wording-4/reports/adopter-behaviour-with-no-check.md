<!-- charter-intent-review -->
Commit: fbefbf4e63ea883d9f7d22f55508e98bc2392fc6

## Changed since the last report
There is no earlier report. `intents/time-limit-knock.md` is new (145 added lines). No other file in `intents/` or `plans/` changed.

## Answers

### intents/time-limit-knock.md
- Q1: holds
- Q2: does not hold: "When the rule asks for a knock, the core marks the event before it sends the message.": No check tries this order. Check 3 runs after the arrival knock, so it would pass if the core marked the event after the send. Check 7 covers only two time-limit checks. Proposed check: "An urgent event arrives with a channel that answers after a pause. A check at T plus 600 seconds, while that send still runs, sends nothing."
- Q2: does not hold: "A check does not start while the check before it runs.": No check tries this. Check 7 starts two core checks together and does not test the guard in `src/main.ts`. Proposed check: an automatic test of the loop that calls each second, in which one check lasts longer than a second and no second check starts.
- Q2: does not hold: "For each failed message it writes one line to the error output.": Checks 8 and 9 try the core's retry and `failed` list, but no check reads the error output. Proposed check: "With a channel that fails for one message, product writes one line to the error output for that failure."
- Q2: does not hold: "The record file and the port of the runner stay as the runner sets them.": No check tries a scenario whose `settings` name either value. Proposed addition to check 12: "A scenario whose `settings` give another record file and port still gets the runner's record file and port."
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes
- `intents/time-limit-knock.md`: In a rare order, the time-limit knock goes out while a quiet message from the arrival is still being sent, and that send then fails. `judgeEvent` forgets the event, so a repeat can lead to a second knock, contrary to "one knock".
- `intents/time-limit-knock.md`: If the arrival send fails, the core forgets the event. Without a repeat, it gets no time-limit knock, although the goal says an event with no result does not stay without a person.
- `intents/time-limit-knock.md`: The change request says "the product document states this behaviour". `docs/product.md` says product knocks when the time limit passes with no result, but states no exception for an event that closed first. The person who approves may want that exception written there.
- `intents/time-limit-knock.md`: `docs/product.md` says each knock carries what the agent found until that moment. The knock here carries only the event and the rule, and Out of scope names the result but not the steps.
- `intents/time-limit-knock.md`: Check 11 tries rejected values and `90`, but not that the limits `1` and `86400` are accepted.

Highest open severity: medium
