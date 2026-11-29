<!-- charter-intent-review -->
Commit: 842292d4491da50258cf65fdc3f29908a9c740df

## Changed since the last report
There is no earlier report. This change request adds `intents/product-test.md` and changes no file in `plans/`.

## Answers

### intents/product-test.md
- Q1: holds
- Q2: does not hold: "A scenario passes when each event got the answer 200, the messages equal the known answer in content and in order, and product ended with the exit code 0.": no check names failure on a non-200 answer or a non-zero exit of product. Add: "A scenario fails when an event gets an answer other than 200, or when product ends with another exit code than 0, even if the messages match."
- Q2: does not hold: "It ends with the exit code 0 when each scenario passed. It ends with the exit code 1 when one scenario failed, and when the folder holds no scenario.": checks 3 and 4 say "fail" but name no exit code for the command. Add: "The command ends with the exit code 1 when one scenario fails, even if others pass, and when the folder is empty."
- Q2: does not hold: "For each scenario it starts product, reads the address from the first line, sends the events in their order, reads the messages from the record file, stops product with SIGTERM, and removes the temporary folder.": no check names the SIGTERM stop in a normal run or the removal of the folder. Add: "After a passed and a failed scenario, the process of product has ended after SIGTERM and the temporary folder is gone."
- Q2: does not hold: "The test stops the process of product in each case, also after a failure.": check 5 covers only a command that writes no address, not a failure after start. The check proposed above would cover this if its failed scenario fails after start.
- Q2: does not hold: "It runs each scenario of the folder `product-test/scenarios/`, in the order of the file names.": no check names the order of the scenarios; check 6 names the order of events. Add: "The scenarios run and report in the order of their file names."
- Q2: does not hold: "It is apart from the unit tests, and `pnpm test` does not run it.": no check names this. Add a check that the test files of `pnpm test` do not include or start `product-test/run.ts` against the product's scenario folder, or state how else this is proved.
- Q2: does not hold: "It needs no other host, no secret and no model call.": no check names this. Add: "The command passes with no secret and no model setting in its environment, and every address it calls is `127.0.0.1`."
- Q3: unknown: Glob finds neither `tests/product-test/run.test.ts` nor `product-test/run.ts` at this commit, although the answers of code say each named test file is in the repo. The work is planned, so I could not read whether the tests of checks 2 to 6 or the command of check 1 try their sentences.
- Q4: holds
- Q5: holds
- Q6: unknown: I could not read epic #5, which the change request names, because `gh issue view 5` was refused. I found no contradiction with the product document, the instruction file or the architecture map.
- Q7: holds
- Q8: holds

## Notes
- `intents/product-test.md`: issue #3 leaves "A command of its own for this test" to the next issue, but the intent puts `node product-test/run.ts` in scope. Its out-of-scope part leaves only the contract line and the package script to #4, which narrows that item.
- `intents/product-test.md`: the separate function "runs one scenario", yet a unit test calls it with a folder of scenarios. Say whether it takes one scenario or a folder, since checks 4 and 6 test folder behaviour.
- `intents/product-test.md`: check 5 uses a time limit of one second, but the scope names only the folder and the start command as inputs a unit test can change. Name the time limit as an input too.
- `intents/product-test.md`: the scope does not say what happens when product does not end after SIGTERM. State a time limit, a forced stop and a failed result.
- `intents/product-test.md`: the first scenario is "an urgent event gets one knock", while `intents/http-endpoint.md` calls it "an urgent event gets a knock".

Highest open severity: medium
