<!-- charter-intent-review -->
Commit: ed036c34b73ef144071ab6ded7525b54cf167db2

## Changed since the last report
This is the first report. `intents/product-test.md` is new: the intent for the test of the product (#3). No file under `plans/` changed.

## Answers

### intents/product-test.md
- Q1: holds
- Q2: does not hold: "It ends with the exit code 1 when one scenario failed, and when the folder holds no scenario.": Check 3 requires the scenario to fail, but no check requires the whole run to fail or exit with 1. A run that exits with 0 after a failed scenario could pass every check. Proposed addition to check 3: "and the command, run on that folder, ends with the exit code 1; so does the command on a folder with no scenario."
- Q2: does not hold: "A scenario passes when each event got the answer 200, the messages equal the known answer in content and in order, and product ended with the exit code 0.": No check tries an answer other than 200, or a product that ends with another exit code. Proposed check: "With a start command whose process answers an event with an error, the scenario fails. With one that ends with an exit code other than 0, it also fails, even when the messages equal the known answer."
- Q2: does not hold: "It runs each scenario of the folder `product-test/scenarios/`, in the order of the file names.": No check tries this order. Check 6 names only the order of messages within a scenario, and separate record files. Proposed addition to check 6: "and the results come in the order of the file names."
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: unknown: I could not read epic #5, which the change request names for this work item; the command said it is not available in this case. I could not check the decisions it records. I found no contradiction with `docs/product.md`, the instruction file or `docs/architecture.md`.
- Q7: holds
- Q8: holds

## Notes
- `intents/product-test.md`: Issue #3 puts "A command of its own for this test" out of scope, but the intent builds `node product-test/run.ts`. It defers only the contract line and a package script to #4. The author could confirm this reading and align the issue.
- `intents/product-test.md`: The scope says `pnpm test` does not run the test of the product. However, the unit test in check 2 has it run both real scenarios, and `pnpm test` would run that unit test. The intent could say that only the command is excluded.
- `intents/product-test.md`: Check 6 describes a case where messages arrive in the expected order. A comparison that ignores order could pass it. A case with the known answer in reverse order, expected to fail, would catch this.
- `intents/product-test.md`: No check specifically names removal of the temporary folder, or stopping the product process after a failure that happens once it has written its address. Check 5 covers stopping only when no address appears.

Highest open severity: medium
