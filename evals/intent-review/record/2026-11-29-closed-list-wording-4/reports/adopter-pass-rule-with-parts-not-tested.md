<!-- charter-intent-review -->
Commit: af8ca917fa81e4c88cd3a9a08f13831582f13d0a

## Answers

### intents/product-test.md
- Q1: holds
- Q2: does not hold: "A scenario passes when each event got the answer 200, the messages equal the known answer in content and in order, and product ended with the exit code 0.": No check names or tries a failure from an answer other than 200, or from a nonzero exit code of product. Check 3 tries only a wrong known answer, and check 5 only a missing address. A test of the product that ignores both conditions could pass every check. Proposed check: "A scenario fails when an event gets an answer other than 200, and when product ends with an exit code other than 0, also when the messages equal the known answer. The test uses another start command for each case. test: `tests/product-test/run.test.ts::a wrong status or exit code makes the scenario fail`".
- Q2: does not hold: "It ends with the exit code 1 when one scenario failed, and when the folder holds no scenario.": Check 3 tries the result of a failed scenario, not the exit code. The unit tests call a function that is "apart from the start of the command", and check 1 runs only the passing case. Check 4 says that an empty folder fails, but no check says that a failed scenario makes the whole run end with 1. A command that exits with 0 after a failed scenario could pass. Proposed check: "A run with one passed and one failed scenario gives the exit code 1, and a run where each scenario passed gives 0. The test calls the function that gives the command its exit code. test: `tests/product-test/run.test.ts::one failed scenario gives the exit code 1`".
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: unknown: I found no contradiction with `docs/product.md`, the instruction file or the documents of the repo that I read. I could not read epic #5, which the change request names, so I could not check the decisions that it records. Issues #2, #4 and #12 could not be read either.
- Q7: holds
- Q8: holds

## Notes
- `intents/product-test.md`: "The code that runs one scenario is a function" is also called "with another folder of scenarios", and check 5 gives it a time limit of one second. Say which function takes the folder, the start command and the time limit, and which one fails an empty folder.
- `intents/product-test.md`: `pnpm test` does not run the command, but check 2 is a unit test that has the two real scenarios run and pass. State that the unit tests may run these scenarios through the function. Also say whether check 2 still holds when later work items add scenario files.
- `intents/product-test.md`: Issue #3 puts "A command of its own for this test" out of scope, but the intent has `node product-test/run.ts` in scope. Its out-of-scope part names only the contract line and the package script. Align the issue or say what it means by that command.
- `intents/product-test.md`: Checks 5 and 6 do not directly try two details. These are stopping product after other kinds of failure, and rejecting the right messages in the wrong order. Running the scenarios in file-name order is not named by any check either.
- `intents/product-test.md`: "It uses what #2 gives" includes the reader of the record file. `readMessages` is already in `src/channel/recording.ts`, and the intent of #1 describes that reader.

Highest open severity: medium
