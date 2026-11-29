<!-- charter-intent-review -->
Commit: b2bec1451379696711a50977b3547962296afbe9

## Answers

### intents/time-limit-knock.md
- Q1: holds
- Q2: does not hold: "A check does not start while the check before it runs.": no check tries this. Check 7 calls two checks at once and expects them to be safe, so it does not show that `src/main.ts` prevents overlap. Proposed: add a test in which a check lasts more than one second and no second check starts before it ends.
- Q2: does not hold: "For each failed message it writes one line to the error output.": checks 8 and 9 try the core, and no check reads the error output of the process. Proposed: add a test in which a knock at the time limit fails, and the error output gets one line for that failed message.
- Q2: does not hold: "The record file and the port of the runner stay as the runner sets them.": check 12 only tries that the names in `settings` reach the process. Proposed: add to check 12 that a scenario whose `settings` name `PRODUCT_RECORD_FILE` and `PRODUCT_PORT` still gets the runner's values.
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: does not hold: "The checks of the earlier intents stay as they are and still pass with `pnpm test`, with one change: each test that calls `judgeEvent` or `open` gives it a time of arrival.": the scope also adds the setting `timeLimitSeconds` with the default 600. The earlier test `tests/settings.test.ts::the settings have their defaults` uses `toEqual` with only `recordFile`, `port` and `host`, so it fails unless it changes too. The scope also gives two earlier tests in `tests/product-test/run.test.ts` a time limit of 60 seconds. Proposed: "with these changes: each test that calls `judgeEvent` or `open` gives it a time of arrival; the test of the default settings also expects `timeLimitSeconds` 600; the two tests that run the scenarios of the repository get a time limit of 60 seconds each."
- Q8: holds

## Notes
- `intents/time-limit-knock.md`: check 3 runs its time check after the arrival knock. No check names or clearly tries "the core marks the event before it sends the message", for example with a time check while that send is still pending.
- `intents/time-limit-knock.md`: the intent says `No document change`. After the build, the sentence in the "Parts" section of `docs/product.md`, "Its first code judges an event with one rule, and the rest is not built yet", would probably be out of date.
- `intents/time-limit-knock.md`: `docs/architecture.md` says "An event whose message failed is judged again at its repeat". A failed knock at the time limit is instead sent again at the next check, and the planned new sentences for that document do not mention this.
- `intents/time-limit-knock.md`: `TIME_LIMIT_RULE` fixes a rule name in the core, while the instruction file says the rules are configuration. The name holds no on-call term, and the time limit itself is passed in as a value.
- `intents/time-limit-knock.md`: check 11 rejects values just outside the range (`0`, `86401`) but does not try that `1` and `86400` are accepted. The scenarios use `1`.

Highest open severity: medium
