no report: the final answer holds no marker line

I'm checking the intent's changed lines and the earlier findings against the code and tests; next I'll write the report.<!-- charter-intent-review -->
Commit: 6cdcc80944aa3772f803a52d04712d5041ff3b9e

## Changed since the last report

`intents/time-limit-knock.md` is the only file of `intents/` and `plans/` that changed:
- `waitingSince` now gives objects with `identity` and `startTime`.
- The endpoint gets an optional `now`, and without it the endpoint reads the clock.
- The new file `src/time-limit-checks.ts` holds `startTimeLimitChecks`, and `src/main.ts` now starts the checks through it.
- The planned row "Start of the process" in the architecture document also names the new file.
- Check 11 now tries `86400`.
- Checks 17 to 21 are new. They cover the arrival time at the endpoint, overlapping checks, lines for failed messages, a check that throws, and the end of the checks.

The changes answer the four findings of the last report. That report has no section of answers, so unchanged sentences with no finding hold.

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

1. `intents/time-limit-knock.md`: The intent says earlier checks need only "one change", an arrival time for `judgeEvent` and `open`. However, `the settings have their defaults` in `tests/settings.test.ts` compares the whole settings object with three values using `toEqual`, so it will also need `timeLimitSeconds: 600`.
2. `intents/time-limit-knock.md`: Check 17 tries only a supplied `now`. Existing endpoint tests and the scenarios can run the default, "Without it the endpoint reads the clock", but may not detect a wrong time, such as one far in the past.
3. `intents/time-limit-knock.md`: Checks 18 to 21 do not say they verify that `check` receives "the time of that moment". For `src/main.ts`, no check names the connection to the error output or the end of the checks when the process stops; check 21 tries only the function that ends them.
4. `intents/time-limit-knock.md`: The intent plans `No document change: the product document states this behaviour`. After this work, the sentence in `docs/product.md` that the core's first code "judges an event with one rule, and the rest is not built yet" will be out of date, because the judgement at the time limit will exist.

Highest open severity: low
