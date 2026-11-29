# Intent: the reviewer of the code reads the diff of each changed file of a large change

Work item: #167. Approval: a person merges the change request that adds this file.

## Goal

On a change of many files, the report of the reviewer of the code covers each changed file. The workflow
gives the reviewer the diff of each file as its own file, and when the first report names files as not
read, the reviewer reads those files in a second read of the same run.

## In scope

- The diff files. A command of the review script writes, for each changed file outside `intents/` and
  `plans/`, its diff against the base branch to a file `<number>.diff` of one folder, in the order of the
  paths, and one list `index.md` with a line for each: the name of the diff file, the path, and the count
  of the lines of the diff.
- The step of the diff files. It runs before the reviewer, in the workflow `review-code` as a template and
  in this repo, with no token, and with a script of the base branch or of the version of the contract. A
  version of Charter that has no such command gives no folder.
- The prompt and the skill `change-review`. The reviewer reads each file of the list with the read tool,
  the tests and the scenarios of the product test too. With no list, it reads file by file with
  `git diff origin/<base>...HEAD -- <path>`, and never the whole change with one command.
- The second read. A step after the first run of the reviewer reads the line `Files not read:` of its
  report with the command `code`. When the line names one changed file or more, the workflow starts the
  reviewer one more time, with the same flags and the same list of tools. Its prompt names the file of the
  first report and the list of the files not read, with the diff file of each. The reviewer reads them and
  gives the whole report again: the findings of the first report, the findings on these files, the line
  `Files not read:`, and the line of the severity.
- The report of the round. The step that posts takes the report of the second read when the second read
  ran and its final answer holds the marker; else the report of the first read, from the file that the
  step after the first read saved. The second read writes its record at the place of the record of the
  first one, so the step after the first read moves that record away before a second read starts. One second read at most:
  a report of the second read that names files again is posted as it is, and the review stays open.
- `docs/contract.md`, the section on the reviewer of the code, `docs/product.md`, and one row in
  `docs/decisions.md`. Both manifests: 0.3.30.

## Out of scope

- A check of the line `Files not read:` against the record of the tool calls of the reviewer.
- A review in parts from the start, with one run of the reviewer for each group of files.
- The model of the reviewer: #146.
- A second read for the intent reviewer.

## Acceptance checks

## Automatic checks

1. The command writes one diff file for each changed file outside `intents/` and `plans/`, in the order of
   the paths, and the list with the name of the diff file, the path, and the count of lines of each; a
   changed intent or plan gets no diff file; a removed file and a renamed file get one.
   test: `tests/test_reviewer_reads.py::Diffs.test_one_diff_file_for_each_changed_file`
2. The workflow `review-code`, as a template and in this repo: the step of the diff files stands before
   the reviewer, holds no token, and runs a script of the base branch or of the version of the contract;
   with a script that has no such command it writes nothing. The prompt names the list, the read tool, the
   tests, and the read file by file for a version with no list.
   test: `tests/test_reviewer_reads.py::Workflow.test_the_reviewer_gets_the_diff_of_each_file`
3. The step after the first read says that a second read starts, and writes the list of the files not
   read with their diff files, when the report names a changed file; it says no for the line `none`, for a
   report with no line, for no report, and for a script that has no command `code`.
   test: `tests/test_reviewer_reads.py::Workflow.test_the_second_read_starts_only_for_files_not_read`
4. The second run of the reviewer has the flags and the list of tools of the first one and runs only when
   the step said yes. The step that posts takes the report of the second read when its final answer holds
   the marker, and the report of the first read else.
   test: `tests/test_reviewer_reads.py::Workflow.test_the_report_of_the_second_read_is_posted`
5. The skill `change-review` tells the reviewer to read each file of the list, the tests too, the
   documents say what the second read does, and both manifests name the version 0.3.30 or a later one.
   test: `tests/test_reviewer_reads.py::Texts.test_the_skill_the_documents_and_the_version`
6. The product test, scenario "diff of each file": in a new repo after the setup, for a change of three
   files, the command writes three diff files and the list.
   command: `python3 tests/product.py`

## Manual checks

7. On the code host: on a change request of more than ten changed files, in this repo or in an adopter,
   the posted report of the reviewer of the code says `Files not read: none`, after one second read at
   most.
   who: the one who merges that change request, from its report and from the log of the run. Not
   automatic: the reviewer runs with the model.
