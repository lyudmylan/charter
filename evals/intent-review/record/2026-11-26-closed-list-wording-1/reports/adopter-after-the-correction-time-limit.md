<!-- charter-intent-review -->
Commit: d70e83863827085ab9c58ba17f2942a8183438f5

## Changed since the last report

`intents/time-limit-knock.md` changed. No other file in `intents/` or `plans/` changed.

- `waitingSince` now gives objects with `identity` and `startTime`.
- The endpoint gets an optional `now`.
- New scope for `src/time-limit-checks.ts` (`startTimeLimitChecks`). The `src/main.ts` bullet is rewritten.
- The "Start of the process" row of the architecture document also names the new file.
- Check 11 now covers `86400`.
- Checks 17 to 21 are new.

The last report held no answers to the questions. Unchanged sentences with no earlier finding therefore hold.

## Answers

### intents/time-limit-knock.md
- Q1: holds
- Q2: does not hold: "The stop of the process ends the checks.": No check sentence names this. Check 21 covers the returned function, not whether a stop of the process calls it. The `src/main.ts` wiring of the error output has no check that names it either. Proposed check: "At the stop of the process, `src/main.ts` calls the function that ends the checks; a failed message of its checks gives one line on the error output", with a test that can fail without each behaviour. A process exit alone must not satisfy it.
- Q2: does not hold: "It calls `check` each `intervalMs` milliseconds, with the time of that moment.": No check sentence names the time that `check` receives. Proposed check: "Each call of `check` gets the time of that call, and a later call gets a later time."
- Q2: does not hold: "Without it the endpoint reads the clock.": Check 17 covers only an endpoint with a `now`. Proposed check: "An endpoint with no `now` gives the store the time of the clock at the call."
- Q3: unknown: `tests/core/time-limit.test.ts` and `tests/time-limit-checks.test.ts` are not in the repository. A search of `tests/` also did not find the new test names for checks 10 to 13 and 17. I could not read whether these planned tests try their sentences. The answers of code say that each named test file is in the repository, which does not match what I found. They have no `does not hold` line to copy.
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes

- `intents/time-limit-knock.md`: On the earlier findings, the shape of a `waitingSince` item and the `86400` case are now stated. Check 17 covers passing the time from `now` to the store. Checks 18 to 21 cover overlap, failure lines, a thrown error and the returned stop function; the Q2 lines above give what remains.
- `intents/time-limit-knock.md`: Check 17 uses a fixed time, so it cannot show whether the endpoint reads `now` when the call arrives or later, for example after it reads the body.

Highest open severity: medium
