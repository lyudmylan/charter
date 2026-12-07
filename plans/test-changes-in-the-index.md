# Plan: the reviewer of the code finds the test files to judge in the list of the diff files (#213)

Intent: `intents/test-changes-in-the-index.md`, checks 1 to 6 and the manual check 1.
The boundary closes the scripts to a run with no person, so a person builds this here.

## Steps

1. `charter_review.py`, `write_diffs`: the list `index.md` gets one empty line, then the first line and each line
   of the list `test-changes.md`. The help of the command `diffs` says so.
2. The skill `change-review`: `SKILL.md` and `judgments.md` name the place.
3. `docs/contract.md`: one sentence in the part on the reviewer of the code.
4. Both manifests: 0.3.52.
5. `tests/product.py`: the scenario "diff of each file" reads the end of the list, for no test file and for one.
6. Two older tests follow the change: they counted the lines of the list `index.md`.

## Files

- `charter/scripts/charter_review.py`
- `charter-practices/skills/change-review/SKILL.md`, `charter-practices/skills/change-review/judgments.md`
- `docs/contract.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_test_changes_in_the_index.py`, `tests/product.py`, `tests/test_reviewer_reads.py`,
  `tests/test_reviewer_judges_tests_and_drops.py`
- `intents/test-changes-in-the-index.md`, `plans/test-changes-in-the-index.md`

## Tests

`tests/test_test_changes_in_the_index.py`: the classes `Index`, `SecondRead`, and `Texts`. Each test cites the
intent and the number of its check. `Index` runs the command `diffs` in a repo whose head commit changes test
files in each way. `SecondRead` runs the step of the workflow after the first read with a list that holds a test
file in both parts.

`tests/product.py`: the scenario "diff of each file" expects the line of no test file for the three new files.
Then it changes the test file, and expects its line at the end of the list of that change.

`tests/test_reviewer_reads.py`: one test counted the lines of the list as the title and one line for each diff
file. It now counts two more lines, checks the empty line, and compares the lines of the diff files as before;
check 1 asks for that. For a change with no file it counts three lines; check 2 asks for that.

`tests/test_reviewer_judges_tests_and_drops.py`: one test expected no line with the words `deleted lines` in the
list `index.md`. It now expects none among the lines of the diff files, and the lines of the list
`test-changes.md` at the end; check 1 asks for that.

## Choices

- The lines go into the list that the reviewer reads in each round, and no path into the prompt of the workflow.
  A change of a workflow needs a person in each repo; a change of the script moves with the version line.
- The file `test-changes.md` stays. The skill and the documents name it, and a reviewer that reads it finds the
  same lines.
- The line of the test files comes after one empty line, so the two parts of the list are apart. No line of a
  test file ends with the words `lines)`, so the step of the workflow that looks for the diff file of a path
  takes no such line.
- No row in the decisions: the rule that the reviewer judges each changed test exists. This work item makes the
  list easier to find.
- `docs/product.md` does not change: it does not describe the files of the review folder.
