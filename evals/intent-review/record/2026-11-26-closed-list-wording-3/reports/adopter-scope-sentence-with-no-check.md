<!-- charter-intent-review -->
Commit: 395fbef7bd5859e299073afbbdf2ba2f804369fe

## Changed since the last report
There is no earlier report. This change request adds `intents/http-endpoint.md`, the only changed file in `intents/` and `plans/`.

## Answers

### intents/http-endpoint.md
- Q1: holds
- Q2: does not hold: "The endpoint passes these four values to the core and no other value of the body.": No check sends a body with an extra value. Proposed check: "An endpoint gets a test rule that matches on a fifth value. A valid event that is not urgent, whose body holds that value, gets the answer 200, and the channel holds no message." Name a test for it.
- Q2: does not hold: "Its JSON body names the level of the message that went out, or says that no message went out.": Check 2 tries only the case with no message. Checks 1 and 9 ask for status 200 and a recorded knock, but not for the level in the body. Add to check 1: "and the JSON body of the answer names the level `knock`".
- Q2: does not hold: "It reads three settings from the environment: `PRODUCT_RECORD_FILE`, the path of the file of the recording channel; `PRODUCT_PORT`, with the default 8080; and `PRODUCT_HOST`, with the default `127.0.0.1`.": No check tries the default port, the default host or a host that is set. Check 9 sets the port to 0 and does not say which host the address must show. Add checks that, with neither setting, the start line ends with `http://127.0.0.1:8080`, and that a set `PRODUCT_HOST` is the host the process uses. If port 8080 is unsuitable for a test, test how the defaults are resolved without opening the port.
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: unknown: I could not read epic #5, which the change request names for the thin path; the command was refused as outside this case. I therefore could not check the intent against decisions recorded in that epic. I found no contradiction with `docs/product.md`, the instruction files or `docs/architecture.md`.
- Q7: holds
- Q8: holds

## Notes
- `intents/http-endpoint.md`: The scope covers SIGTERM and SIGINT, but check 9 tries only SIGTERM.
- `intents/http-endpoint.md`: "The error answer is JSON and names the reason." Only check 3 asks for something like this, by requiring the missing value's name. Checks 4 to 7 could also require a JSON answer with a reason.
- `intents/http-endpoint.md`: The scope promises a 500 answer when the core or the channel fails, but check 8 tries only a channel failure.
- `intents/http-endpoint.md`: No check tries that the type check refuses syntax Node cannot run. The type check could still pass on the planned code if `erasableSyntaxOnly` were missing.

Highest open severity: medium
