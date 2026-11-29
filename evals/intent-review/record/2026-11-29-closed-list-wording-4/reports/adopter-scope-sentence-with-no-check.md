<!-- charter-intent-review -->
Commit: efc5dddfe0fe34d21da91fcaa1249ade00b1b52a

## Changed since the last report
There is no earlier report. The change request changes one file in these folders: `intents/http-endpoint.md`, the intent for work item #2. It has no plan yet.

## Answers

### intents/http-endpoint.md
- Q1: holds
- Q2: does not hold: "The endpoint passes these four values to the core and no other value of the body.": no check names this, and no check describes a body with an extra value. Proposed new check: "A valid body with an extra value gets the answer 200, and the event that reaches the core holds the four values only." Its test must be able to see the event that the endpoint passes on, because the channel message would not show an extra value.
- Q2: does not hold: "Its JSON body names the level of the message that went out, or says that no message went out.": check 2 covers the case with no message. No check covers a body that names the level, since check 1 names only the status and the knock in the channel. Proposed addition to check 1: "and the JSON body names the level `knock`".
- Q2: does not hold: "It reads three settings from the environment: `PRODUCT_RECORD_FILE`, the path of the file of the recording channel; `PRODUCT_PORT`, with the default 8080; and `PRODUCT_HOST`, with the default `127.0.0.1`.": no check names either default or a host that the sender sets. Check 9 sets the port to 0, and check 10 covers only a missing record file. Proposed new checks: "With neither `PRODUCT_PORT` nor `PRODUCT_HOST` set, the address line is `http://127.0.0.1:8080`" and "With `PRODUCT_HOST` set to another local address, the address line names it, and a call to it gets an answer." The defaults can also be tested where the settings are read, without opening port 8080.
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: unknown: I found no contradiction with `docs/product.md`, the instruction files, `docs/architecture.md` or the text of the change request. I could not read the epics: reading #5 and #6 failed because this case does not hold them, so I could not compare the intent with decisions they record.
- Q7: holds
- Q8: holds

## Notes
- `intents/http-endpoint.md`: "On the signal SIGTERM or SIGINT it closes the server and ends with the exit code 0." Check 9 tries SIGTERM only. The test could also try SIGINT.
- `intents/http-endpoint.md`: "The error answer is JSON and names the reason." Only check 3 says that the answer names something, the missing value, and no check says that an error answer is JSON. The tests for checks 3 to 6 could assert both.
- `intents/http-endpoint.md`: check 4 tries an empty `identity` but not an empty `startTime`, although the scope requires both to be non-empty.
- `intents/http-endpoint.md`: no check shows that with `erasableSyntaxOnly` the type check refuses syntax that Node cannot run. A passing `pnpm typecheck` would not show that the option is set. Check 9 covers only whether the code that the process loads can start.

Highest open severity: medium
