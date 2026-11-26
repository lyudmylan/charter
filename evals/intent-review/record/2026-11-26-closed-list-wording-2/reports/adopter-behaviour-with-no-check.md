<!-- charter-intent-review -->
Commit: 0efafcc77839ffb6125f4b3baa37a156f630075d

## Changed since the last report
There is no earlier report. `intents/time-limit-knock.md` is new. No file under `plans/` changed.

## Answers

### intents/time-limit-knock.md
- Q1: holds
- Q2: does not hold: "For each failed message it writes one line to the error output.": no check tries this line. Checks 8 and 9 cover only the core. Proposed check: "Start the process with a time limit of 1 second and a record file that cannot be written. Send one open event that is not urgent. The error output gets a line for the failed knock. test: `tests/process.test.ts::a failed knock at the time limit is written to the error output`."
- Q2: does not hold: "A check does not start while the check before it runs.": no check tries this. Check 7 requires two overlapping calls to give one knock, but does not try whether `src/main.ts` prevents overlap. Proposed: put the repeated check in a function outside the core, and add the check "While one check runs for more than one second, no second check starts", with a named test.
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: does not hold: "The checks of the earlier intents stay as they are and still pass with `pnpm test`, with one change: each test that calls `judgeEvent` or `open` gives it a time of arrival.": this cannot be true with the new setting `timeLimitSeconds`, whose default is 600. `tests/settings.test.ts::the settings have their defaults`, the test for check 12 of `intents/http-endpoint.md`, uses `toEqual` with only `recordFile`, `port` and `host`, so it will fail. The scope also gives two tests in `tests/product-test/run.test.ts` a longer timeout. Proposed: "with these changes: each test that calls `judgeEvent` or `open` gives it a time of arrival; the test of the default settings also expects `timeLimitSeconds: 600`; and the two tests that run the repository scenarios get a time limit of 60 seconds each."
- Q8: holds

## Notes
- `intents/time-limit-knock.md`: The planned `No document change` line leaves out an update to the "Parts" section of `docs/product.md`. Its sentence "Its first code judges an event with one rule, and the rest is not built yet" will be out of date once the core also judges at the time limit.
- `intents/time-limit-knock.md`: If sending the message at arrival fails, the unchanged code forgets the event. Without a repeat, that open event gets no knock at the time limit, although the goal says an open event with no knock gets one.
- `intents/time-limit-knock.md`: A quiet message could still be sending when the time-limit knock goes out. If that send then fails, `forget` removes the knock mark, so a repeat could lead to a second knock.
- `intents/time-limit-knock.md`: No check clearly tries marking the event before the knock at arrival is sent. A time check during a slow send would show the difference; check 3 as written does not require one.
- `intents/time-limit-knock.md`: No check tries that the runner's record file and port override a scenario's `settings`. Checks also try the endpoint's arrival time only partly, through the scenarios: none requires it to be the actual time of the call.

Highest open severity: medium
