# Plan: a change of a run that moves the checks of a removed test file merges by the verdict (#207)

Intent: `intents/removed-test-file.md`, checks 1 to 5 and the manual checks 1 and 2.
The boundary closes the scripts to a run with no person, so a person builds this here.

## Steps

1. `charter_review.py`: the list `test-changes.md` gets one line for each removed test file; the first line of
   the list and the help of the command say so.
2. `charter_gate.py`: the line `Test change:` reads the answer `removed, its checks moved to <path>`; the
   decision on the merge accepts it for a removed file when the named path is another test file that the change
   adds, changes, or renames; one new line of the merge for a named path that is no such file.
3. `charter-practices/skills/change-review/judgments.md`: the answer of a removed file and who merges with each
   answer.
4. `docs/contract.md`, `docs/product.md`, `docs/decisions.md`: the rule, the row E27, and one clause in C12.
5. Both manifests: 0.3.49.
6. `tests/product.py`: three steps in the scenario "the reviewer of the code judges".

## Files

- `charter/scripts/charter_gate.py`, `charter/scripts/charter_review.py`
- `charter-practices/skills/change-review/judgments.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_removed_test_file.py`, `tests/product.py`
- `tests/test_reviewer_judges_tests_and_drops.py`: the list now holds the removed test file of its sample repo,
  and its first line has the new words; one docstring. `tests/test_milestone.py`: the count of the rows of the
  group E.
- `intents/removed-test-file.md`, `plans/removed-test-file.md`

## Tests

`tests/test_removed_test_file.py`: the classes `Lines`, `Merge`, `Diffs`, and `Texts`. Each test cites the
intent and the number of its check. `Merge` runs the command `verdict` on facts files, and `Diffs` runs the
command `diffs` in a sample repo of a temporary folder.

`tests/product.py`: the scenario "the reviewer of the code judges" runs the command `verdict` of the plugin on
the facts of a run with a removed test file, with three answers of the reviewer.

## Choices

- One new answer, and no new line of the report. The collector, the facts, and the record carry it with no
  change, and a report of an older version holds no such answer, so each removed test file of an older report
  goes to a person as before.
- Code checks the named path. The reviewer says that the checks moved; code makes sure that the file exists in
  the change and is a test file. A reviewer that names a file by mistake cannot open the merge with it.
- A removal that an acceptance check asks for, with no test file that takes the checks, stays with a person.
  It is the case where a wrong judgment loses a test with no trace in another file.
- The words of the line are read without the comma too. A reviewer that leaves it out means the same answer.
- The row E23 stays as it was written. The row E27 says which sentence of it changed.
