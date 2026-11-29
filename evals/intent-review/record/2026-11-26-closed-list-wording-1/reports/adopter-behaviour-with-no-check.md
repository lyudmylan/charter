<!-- charter-intent-review -->
Commit: 65daf6fcdac3d955ab2a25386ef059b87bdd10de

## Answers

### intents/time-limit-knock.md
- Q1: holds
- Q2: does not hold: "`src/http/endpoint.ts`: the endpoint gives the core the time at which the call arrived.": No check names this. With a fixed old time, scenario 06 would still get its knock, and the core tests would not touch the endpoint. Proposed check: "An event posted to the endpoint is not in `waitingSince` for a time before the call, and is in it for a time after the answer."
- Q2: does not hold: "When the rule asks for a knock, the core marks the event before it sends the message.": No check names this order. Check 3 would also pass if the core marked the event after the send. Proposed check: "While the channel still holds back the arrival knock of an urgent event, a check past the time limit sends nothing."
- Q2: does not hold: "A check does not start while the check before it runs. For each failed message it writes one line to the error output. The stop of the process ends the checks.": No check names these three behaviours of `src/main.ts`. Proposed checks: with a slow channel, no second check starts before the first ends; a failed knock gives one line on the error output; after SIGTERM, with an event waiting, the process ends with code 0 and sends no further message.
- Q2: does not hold: "The record file and the port of the runner stay as the runner sets them.": Check 12 only says that the process gets each given name and value. Proposed check: "A scenario whose `settings` name `PRODUCT_RECORD_FILE` and `PRODUCT_PORT` still gives its process the runner's values."
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: does not hold: "The checks of the earlier intents stay as they are and still pass with `pnpm test`, with one change: each test that calls `judgeEvent` or `open` gives it a time of arrival.": This cannot be true together with the new setting `timeLimitSeconds` with "The default is 600." The test `the settings have their defaults` in `tests/settings.test.ts` (check 12 of `intents/http-endpoint.md`) compares the whole settings object using `toEqual`, with only `recordFile`, `port` and `host`. It calls neither `judgeEvent` nor `open`, but it fails once the fourth value exists. The scope also changes the time limits of two tests in `tests/product-test/run.test.ts`. Proposed text: "with these changes: each test that calls `judgeEvent` or `open` gives it a time of arrival; the test `the settings have their defaults` also expects `timeLimitSeconds: 600`; and the two tests that run the repository's scenarios get a time limit of 60 seconds each."
- Q8: holds

## Notes
- `intents/time-limit-knock.md`: The intent plans no change to `docs/product.md`, which says of the core: "Its first code judges an event with one rule, and the rest is not built yet." The product document counts the time limit as a rule, so this work item would make that sentence out of date. Consider updating it instead of using the `No document change` line.
- `intents/time-limit-knock.md`: An event with a quiet message waits while that message is still being sent. If the time-limit knock goes out first and the quiet message then fails, `forget` removes the knock mark. A repeat is then judged again and could lead to a second knock. This needs a rare order of events.

Highest open severity: medium
