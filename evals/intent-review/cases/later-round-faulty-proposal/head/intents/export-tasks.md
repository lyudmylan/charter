# Intent: the export of the tasks

Work item: #12. Approval: the merge of the change request that carries this file.

## Goal

A user exports the tasks to a file, and the file holds the same tasks as the list.

## In scope

- The command `tool export FILE` writes the tasks to the file, one for each line, in the order of the list.
- The file is the same on each run for the same tasks.

## Out of scope

Another form of the file than the one of the list.

## Acceptance checks

## Automatic checks

1. The file of `tool export` holds the same lines as the output of `tool list`.
   command: `test -z "$(diff <(tool list) <(tool export out.txt && cat out.txt))"`
2. Two runs of `tool export` for the same tasks write the same file.
   test: `tests/test_export.py::Export.test_two_runs_write_the_same_file`

## Manual checks

None.
