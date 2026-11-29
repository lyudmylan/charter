# Intent: a report of the reviewer of the code that did not read each changed file does not close the review

Work item: #139. Approval: a person merges the change request that adds this file.

## Goal

A report of the reviewer of the code closes the review loop only when it says that the reviewer read each
changed file. The verdict and the evidence record show the files that the reviewer did not read, and the
verdict does not merge such a change request.

## In scope

- The line of the files. A report of the reviewer of the code holds one line, before the line of the
  severity: `Files not read: none`, or `Files not read: <path>, <path>`, with each changed file outside
  `intents/` and `plans/` whose diff or content the reviewer did not read. The skill `change-review` says
  so, and it tells the reviewer to read the diff of each such file before it writes the report.
- Code reads the report before it is posted. A report with no such line is not complete, and it is not
  posted: the run of the reviewer fails and is no round, as for the intent reviewer. A changed file under
  `intents/` or `plans/` is left out of the line, with a line in the log: this reviewer does not review
  it. A path that is no changed file of the change request stays in the line, with a line in the log: code
  cannot say which file the reviewer meant, so the review stays open and a person decides. The
  script `charter_review.py` holds the command; a version of Charter that has no such command posts the
  report as before.
- The fact. The collector reads the line of the newest report of the reviewer of the code: the list of the
  files, an empty list for `none`, and no fact for a report of an older version that has no line.
- The verdict. With one file or more in the list, the line of the code review says how many files the
  reviewer did not read, the loop is not closed, and a person decides: no answer of an agent corrects it.
  The verdict does not merge such a change request. In the shadow period of the reviewer of the code the
  line shows and blocks nothing, as each other state of that review.
- The evidence record holds the list.
- The limit of the turns follows the size of the change: 40 turns, and 2 more for each changed file outside
  `intents/` and `plans/`, at most 120. A step of the workflow counts the files; the count comes from git,
  not from the reviewer.
- The workflow `review-code`, as a template and in this repo. `docs/contract.md`, `docs/product.md`,
  `docs/decisions.md`. Both manifests: 0.3.28.

## Out of scope

- The cause of the report of 2026-11-26. A test of the cause needs runs of the reviewer with the model on
  a large change. The limit of the turns is the likely cause and gets the correction above; the line of
  the files shows whether it was the cause, at the next large change.
- A check of the line against the record of the tool calls of the reviewer. The line is what the reviewer
  says; a reviewer that reads the whole diff with one command read each file.
- A review in parts for a change that is larger than one run can read.
- The order of the reviewer and the checks `tests` and `product`.
- The test set of the reviewer of the code.

## Acceptance checks

## Automatic checks

1. The command reads a report: with the line `Files not read: none`, or with paths that are changed files,
   the report is complete and stays as it is; with no line it is not complete; a changed file under
   `intents/` or `plans/` leaves the line, and the log names it; a line that then holds no path becomes
   `none`; a path that is no changed file stays in the line, and the log names it.
   test: `tests/test_unread_files.py::Report.test_the_line_of_the_files`
2. The collector gives the list of the newest report of the reviewer of the code: the paths, an empty list
   for `none`, and no fact for a report with no line; a comment of another account gives none.
   test: `tests/test_unread_files.py::Facts.test_the_fact_of_the_files`
3. With a file in the list: the line of the code review of the verdict names the count, the loop is not
   closed, the verdict does not merge, and no answer of an agent starts for it; in the shadow period the
   line shows and the verdict stays ready. With an empty list, and with no fact, the verdict is as before.
   test: `tests/test_unread_files.py::Verdict.test_a_report_with_files_not_read_keeps_the_review_open`
4. The evidence record holds the list.
   test: `tests/test_unread_files.py::Verdict.test_the_record_holds_the_list`
5. The workflow `review-code`, as a template and in this repo: a step counts the changed files with git and
   gives the limit of the turns, 40 for no file, 2 more for each file, at most 120; the step that posts the
   report runs the command of the base branch or of the version of the contract when it has it, and posts
   no report that is not complete.
   test: `tests/test_unread_files.py::Workflow.test_the_limit_of_the_turns_and_the_post_step`
6. The skill `change-review` holds the line and its two forms, the documents say what a report with files
   not read does, and both manifests name the version 0.3.28 or a later one.
   test: `tests/test_unread_files.py::Texts.test_the_skill_the_documents_and_the_version`
7. The product test, scenario "files not read": in a new repo after the setup, the verdict on a change
   request whose newest report of the reviewer of the code names a file not read says that the review is
   open, and with `none` it says that the loop is closed.
   command: `python3 tests/product.py`

## Manual checks

8. On the code host: the report of the reviewer of the code on the change request of this work item holds
   the line `Files not read:`, after the merge of this change, on the next change request.
   who: the one who merges the next change request, from its report. Not automatic: the reviewer runs with
   the model.
