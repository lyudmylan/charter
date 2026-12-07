# Intent: the reviewer of the code finds the test files to judge in the list of the diff files

Work item: #213. Approval: the leader approved, on 2026-12-02, that each fault that a first run of an adopter
shows comes before other work of this milestone. The change request that adds this file is merged under her
rule for the change requests of this milestone.

## Goal

The list of the diff files, which the reviewer of the code reads in each round, holds the test files to judge.
A change request of a run that changes a test file does not go to a person because the reviewer did not find
the list of the test changes.

## The fault

In a series of work items of an adopter on the version 0.3.50, a change request of a run deleted three lines
of a test file. In two of three rounds the reviewer of the code wrote that the list `test-changes.md` does not
exist in the review folder, and gave no line `Test change:`. The list was there, in the folder of the diff
files. The prompt of the workflow names the list of the diff files with its full path, and the skill named the
list of the test changes with no path. The verdict found no judgment for the test file, and the merge went to
the leader. On an earlier change request of the same repo the reviewer found the list.

## In scope

- The command `diffs` writes the first line and each line of the list `test-changes.md` at the end of the list
  `index.md` too, after one empty line. The lines of the diff files stay as they were.
- With no test file to judge, the list `index.md` ends with the line that says so.
- The step of the workflow `review-code` that reads the list `index.md` after the first read works as before.
- The skill `change-review` says, in the form of the report and in the judgments, that the list of the diff
  files holds the test files to judge at its end.
- The file `test-changes.md` stays, with the same lines.
- `docs/contract.md` says it. Both manifests name the version 0.3.52.
- The product test shows it in its scenario "diff of each file".
- A person made this change: the boundary closes the scripts to a run with no person.

## Out of scope

- A change of a workflow: the prompt names the list `index.md` with its full path already, so a repo moves
  with the version line.
- A change of the rules of the judgment of a changed test, or of what the verdict reads.
- A script that checks that a report holds a line `Test change:` for each test file of the list.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. After the lines of the diff files and one empty line, the list `index.md` holds the first line and each line
   of the list `test-changes.md`, the same text in the same order, also with `checks.test_paths` in the contract.
   test: `tests/test_test_changes_in_the_index.py::Index.test_the_list_of_the_diff_files_holds_the_test_files_to_judge`
   test: `tests/test_test_changes_in_the_index.py::Index.test_the_test_paths_of_the_contract`
2. With no test file to judge, the list `index.md` ends with the line that says so, also for a change with no
   changed file.
   test: `tests/test_test_changes_in_the_index.py::Index.test_no_test_file_to_judge`
3. With the test files to judge at the end of the list, the step of the workflow `review-code` after the first
   read names the diff file of each file that the reviewer did not read.
   test: `tests/test_test_changes_in_the_index.py::SecondRead.test_the_step_after_the_first_read_finds_the_diff_file`
4. The skill `change-review` names the place of the test files to judge, and the prompt of the workflow and of
   its template names the list `index.md` with its full path.
   test: `tests/test_test_changes_in_the_index.py::Texts.test_the_skill_names_the_place_of_the_test_files_to_judge`
5. The contract document says it, and both manifests name one version, 0.3.52 or later.
   test: `tests/test_test_changes_in_the_index.py::Texts.test_the_document_and_the_version`
6. The scenario "diff of each file" of the product test: through the command `charter-review` of the plugin, the
   list `index.md` ends with the line of no test file for three new files, and with the line of the test file
   after a change that takes a line from it.
   command: `python3 tests/product.py`

## Manual checks

1. The author reads the first three change requests of runs of an adopter on this version that take a line from
   a test file, give it a new name, or remove it: each report of the reviewer of the code holds a line `Test
   change:` for that file. It is not automatic: whether the reviewer writes the line is a fact of a model run on
   the code host, and no test of this repo starts one.
