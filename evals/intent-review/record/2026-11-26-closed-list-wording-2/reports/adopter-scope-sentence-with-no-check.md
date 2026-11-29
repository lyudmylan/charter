<!-- charter-intent-review -->
Commit: 1fb83e8f96509c86f3681eeea10624102f290aae

## Changed since the last report
There is no earlier report. This change request changes one file in the two folders: `intents/http-endpoint.md`, the intent for work item #2.

## Answers

### intents/http-endpoint.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: unknown: I found no contradiction with `docs/product.md`, the instruction files or `docs/architecture.md`. I could not read the epic #5 or any other epic of the milestone, including "Events, results and time". `gh issue view` refused #5, #6 and #7, and also #3, #4 and #12. So I could not check the intent against decisions recorded there, or check what it defers to those issues.
- Q7: holds
- Q8: holds

## Notes
- `intents/http-endpoint.md`: the scope says the 200 body "names the level of the message that went out", but check 1 tries only the status and the recorded knock. Check 2 tries the no-message body. Consider having check 1 also require that the body names the level `knock`.
- `intents/http-endpoint.md`: no check says the endpoint passes "no other value of the body" to the core. For 500, check 8 tries a channel failure but not a core failure. The checks also don't require every error answer to be JSON with a reason.
- `intents/http-endpoint.md`: check 9 sets the port to 0 and stops the process with SIGTERM. No check tries SIGINT, the default port 8080, the default host `127.0.0.1` or a host set through `PRODUCT_HOST`.
- `intents/http-endpoint.md`: no acceptance check tries the statement that `erasableSyntaxOnly` "makes the type check refuse syntax that Node cannot run as it is". Check 9 only shows that Node can run the files the process loads.

Highest open severity: low
