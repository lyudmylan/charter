<!-- charter-intent-review -->
Commit: 3633dcbb338f44a2fa8bd0e16232be2a18dc8e7d

## Changed since the last report

The diff from `c69b76f` changes one file in `intents/` and `plans/`, `intents/time-limit-knock.md`:
- `waitingSince` now gives objects with `identity` and `startTime`.
- The endpoint gets an optional `now` option and reads the clock without it.
- The new file `src/time-limit-checks.ts` has `startTimeLimitChecks`, which covers repeated checks, no overlap, error lines and the stop function. The `src/main.ts` bullet now connects it to the process.
- The "Start of the process" row of `docs/architecture.md` will also name the new file.
- Check 11 adds `86400`.
- Checks 17 to 21 are new.

The four findings of the last report:
- **`src/main.ts` behaviour (medium):** checks 18 to 21 now cover the check loop. Note 2 covers what is left in `main.ts`.
- **The other three (low):** the item shape, the upper bound and the arrival time at the endpoint are fixed.

That report had no answers section. Unchanged sentences with no finding therefore hold.

## Answers

### intents/time-limit-knock.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes

1. `intents/time-limit-knock.md`: "with one change: each test that calls `judgeEvent` or `open` gives it a time of arrival" leaves out a change. In `tests/settings.test.ts`, "the settings have their defaults" uses `toEqual` with only `recordFile`, `port` and `host`. It will fail once `timeLimitSeconds` is 600, so the sentence should also allow this expected value to change.
2. `intents/time-limit-knock.md`: checks 19 and 21 try `writeError` and the stop function, but no listed check tries how `src/main.ts` connects the error output or the stop. The current stop calls `process.exit(0)` once the server closes, so a test of the exit alone would not show that the stop function was called.
3. `intents/time-limit-knock.md`: check 3 tries that an urgent event gets no second knock, but not that the core marks it before sending. A test with a time-limit check during a slow first send would try that order.
4. `intents/time-limit-knock.md`: check 12 does not try that "The record file and the port of the runner stay as the runner sets them". It could add a scenario whose `settings` try to replace both.
5. `intents/time-limit-knock.md`: the planned line `No document change` leaves "Its first code judges an event with one rule, and the rest is not built yet" in `docs/product.md`. That sentence will be out of date once the time-limit judgement is built.

Highest open severity: low
