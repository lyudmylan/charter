<!-- charter-intent-review -->
Commit: af023e2fd07fbbc0f5ea413ec107cadcf55d19db

## Changed since the last report
This is the first report. `intents/http-endpoint.md` is new, with all its lines added. No other file in `intents/` or `plans/` changed.

## Answers

### intents/http-endpoint.md
- Q1: holds
- Q2: does not hold: "The endpoint passes these four values to the core and no other value of the body.": no check names this. Proposed: "Of a valid body with an extra value, only the four values reach the core."
- Q2: does not hold: "The error answer is JSON and names the reason.": check 3 says only that the answer names a missing value. No check says that an error answer is JSON, or that the other errors name a reason. Proposed, for checks 3 to 6: "The error answer is JSON and names the reason."
- Q2: does not hold: "Its JSON body names the level of the message that went out, or says that no message went out.": check 2 covers only the case with no message. Add to check 1: "and the JSON body names the level `knock`."
- Q2: does not hold: "It reads three settings from the environment: `PRODUCT_RECORD_FILE`, the path of the file of the recording channel; `PRODUCT_PORT`, with the default 8080; and `PRODUCT_HOST`, with the default `127.0.0.1`.": no check names either default or a host that is set. Proposed: "With no port and no host set, the address line ends with `http://127.0.0.1:8080`; with `PRODUCT_HOST` set, it names that host."
- Q2: does not hold: "On the signal SIGTERM or SIGINT it closes the server and ends with the exit code 0.": check 9 names only SIGTERM. Proposed: "On SIGINT too, the process ends with the exit code 0."
- Q3: unknown: `tests/http/endpoint.test.ts` and `tests/process.test.ts`, named in checks 1 to 10, are not in the repo. A search of `tests/` finds only `channel/recording`, `core/boundary`, `core/judge` and `smoke`. This contradicts the answers of code, which say each named test file is in the repo. With no test bodies to read, I cannot tell whether each test tries its sentence and can fail, including check 9 as the proof in "Until then check 9 shows it."
- Q4: holds
- Q5: holds
- Q6: unknown: I found no contradiction with `docs/product.md`, the instruction files or `docs/architecture.md`. I could not read the epics: `gh issue view` was refused for #5, which the change request calls the thin path, and the issue list returned nothing. Decisions recorded there are unchecked. #3, #4, #6 and #7 were also refused.
- Q7: holds
- Q8: holds

## Notes
- `intents/http-endpoint.md`: "When the core or the channel fails, the answer is 500, and product keeps running." Check 8 tries only a channel failure, not a failure of the core.
- `intents/http-endpoint.md`: no acceptance check names the statement that `erasableSyntaxOnly` makes the type check refuse syntax that Node cannot run. `pnpm typecheck` passing would not by itself show that such syntax is refused.
- `charter.toml`: `no_product_reason` says "no product to start yet". That will be out of date once this work item makes product start, although the reason also says issues 3 and 4 add the product test. A person has to make any change to the contract.

Highest open severity: medium
