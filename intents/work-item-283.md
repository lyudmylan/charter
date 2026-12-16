# Intent: a local run starts the reviewer of the code a second time when its report is not complete

Work item: #283. Approval: the merge of the change request that carries this file and its code.

## Goal

A local run starts the reviewer of the code a second time when its report is not complete.

## In scope

- The reason, from the issue: a night of about 25 local runs on a real repo showed a gap. One report of the reviewer
  of the code had no line `Files not read`. The program refused the report (`complete` of
  `charter/scripts/charter_local.py`), the step ended with the exit code 1, and the cycle stopped until a person
  started the review again; the second start, on the same commit, gave a complete report. The workflow of the intent
  reviewer has one second try for a report that is not complete; the reviewer of the code of a local run has none.
- The second try, in `reviewed` of `charter/scripts/charter_local.py`, so in each review that `review_head` does: the
  review of `charter-local --review`, and the review of step 2 and of step 6 of `charter-local --answer`. When the
  report of the first read is not complete for one of the three causes of today, the program starts the reviewer one
  more time, for the same head commit, with the same review folder, the same brief, the same model, and the same
  number of turns, in a fresh step of the isolation of the contract, as the first start does. The three causes, and
  only these: the report names no line `Commit: <head>` (the message `no_commit` of `charter_review.py`), it holds no
  line `Files not read:` before the severity line (`no_unread_line`), or it holds no line of the highest open severity
  (`no_severity`). Before the second try the program prints one line of the review, in the form
  `review: the first report is not complete: <reason>: the reviewer starts a second time on <head>`.
- When the report of the second try is complete, the review goes on as today with that report: the second read for
  the changed files that it names as not read, the report of the round in `reviews/`, the severity line, and the exit
  code 0 of `--review`.
- When the report of the second try is also not complete, for one of the three causes, the step ends as today (no
  report in `reviews/`, the exit code 1 of `--review`, the same handling of the failure in `--answer`), and its line
  says that both tries failed, in the form
  `review: no report is written: the reviewer gave no complete report in two tries: first: <reason>; second: <reason>`.
- One second try at most, for each review: a second try starts only after a first read whose report is not complete,
  never after a second try, and never for the report of the round after the second read for the files not read.
- The record of the review, `records/<stamp>-issue-<N>-review.json`, names both tries and the cost of both: a new
  field `tries`, the number of starts of the reviewer for the first read (1 or 2), and a new field `first_try`, `null`
  when no second try started, else an object with the reason why the first report was not complete and the `turns`,
  `duration_seconds`, and `cost_usd` of the first try. The fields `turns`, `duration_seconds`, and `cost_usd` of the
  record are the sums over each start of the reviewer of the review: the first try, the second try, and the second
  read for the files not read. The record is written also when both tries failed, with the outcome of today for a
  report that is not complete, and the reason of the line that says that both tries failed.
- The second read for changed files that a complete report names as not read stays as it is: the same brief
  `SECOND_BRIEF`, the same `round_report`, the same messages.
- The help and the docstring of `charter-local` (the steps 6 and 8 of `--review`) name the second try and the fields
  of the record.
- `docs/contract.md`, in the section "The review of a local run", describes the second try, its three causes, its
  lines, and the fields `tries` and `first_try` of the record, with the next version after 0.5.6. Both manifests,
  `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name that same version.
- `docs/decisions.md` gets one row in the group B, after B22: the reviewer of the code of a local run gets one second
  try for a report that is not complete, for the three causes, with the reason of the issue (the night of about 25
  runs, the second start on the same commit gave a complete report, the workflow of the intent reviewer has one
  second try already), and why one try and not more.
- `docs/product.md` names the second try in the paragraph of the review of a local run.
- A new test file `tests/test_second_try_of_the_local_reviewer.py`, with the fake tools of
  `tests/test_local_review.py`, and a new scenario of the product test `tests/product.py`, "the second try of the
  reviewer of a local run".

## Out of scope

- The workflow `review-code` of the code host. A run does not change a workflow file; the same second try there is a
  work item for a person.
- A third try.
- A second try for a final answer of the reviewer with no report (`extract` of `charter_review.py` writes nothing), or
  for a report of the round after the second read that is not complete: these end as today. The issue names only the
  three lines of a report.
- A change of the brief of the reviewer, of the skill `change-review`, or of the checks of a report in
  `charter_review.py`.
- A change of the contract, of `AGENTS.md`, of an intent file, or of a workflow file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. For each of the three causes (no line `Commit: <head>`, no line `Files not read:`, no line of the highest open
   severity), a local review whose fake reviewer gives a first report that is not complete and a second report that is
   complete starts the reviewer two times for the same head commit, prints the line of the second try with the reason,
   writes the report of the second try in `reviews/`, and ends with the exit code 0.
   test: `tests/test_second_try_of_the_local_reviewer.py::Review.test_a_report_that_is_not_complete_starts_the_reviewer_a_second_time`
2. A local review whose fake reviewer gives two reports that are not complete writes no report in `reviews/`, ends
   with the exit code 1, and its line names both tries and both reasons; the reviewer starts two times, not three.
   test: `tests/test_second_try_of_the_local_reviewer.py::Review.test_two_reports_that_are_not_complete_end_the_step`
3. A local review whose first report is complete starts no second try; a final answer with no report starts no second
   try and ends as today.
   test: `tests/test_second_try_of_the_local_reviewer.py::Review.test_no_second_try_in_each_other_case`
4. After a second try whose report is complete and names a changed file as not read, the second read for that file
   runs as today, and the report of the round is written; a report of the round that is not complete starts no try
   more.
   test: `tests/test_second_try_of_the_local_reviewer.py::Review.test_the_second_read_for_the_files_not_read_stays`
5. The record of a review with a second try holds `tries` 2, `first_try` with the reason and the cost of the first try,
   and the sum of the cost over each start of the reviewer; the record of a review with no second try holds `tries` 1
   and `first_try` `null`; the record of a review whose two tries failed is written, with the reason that names both
   tries.
   test: `tests/test_second_try_of_the_local_reviewer.py::Record.test_the_record_names_both_tries_and_their_cost`
6. In `charter-local --answer`, the review of step 2 and the review of step 6 get the same second try: with a fake
   reviewer whose first report is not complete, the answer goes on with the report of the second try.
   test: `tests/test_second_try_of_the_local_reviewer.py::Answer.test_the_review_of_an_answer_gets_the_second_try`
7. Both manifests name the same version after 0.5.6; `docs/contract.md`, in "The review of a local run", names the
   second try, its three causes, and the fields `tries` and `first_try`, with that version; the help of
   `charter-local` names the second try; `docs/product.md` names the second try; `docs/decisions.md` has a row in the
   group B that names the second try of the reviewer of the code of a local run.
   test: `tests/test_second_try_of_the_local_reviewer.py::Texts.test_the_version_and_the_documents`
8. The existing tests still pass, among them the tests of the local review, of the local answers, of the unread
   files, and of the second try of the intent reviewer.
   command: `python3 -m unittest discover -s tests`
9. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the
   text-checked patterns.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
10. The product test passes. Its new scenario "the second try of the reviewer of a local run" shows the change: with
   the clone, the bare origin, the folder of a person, and the fake `gh` and fake `docker` of the scenario "a local
   run", `charter-local --review --issue <n>`, with a fake reviewer whose first report has no line `Files not read`
   and whose second report is complete, starts two containers of the reviewer, prints the line of the second try,
   writes a report in `reviews/` that names the head commit, writes a record with `"tries": 2` and the sum of the cost
   of both tries, and ends with the exit code 0. The scenarios "the review of a local run" and "the answers of a local
   run" still pass.
   command: `python3 tests/product.py`

## Manual checks

11. On a real repo of a person, a night of local runs (`--queue`) in which a reviewer of the code gives a report that
   is not complete shows the line of the second try, and the cycle goes on with no start of the review by a person
   when the second report is complete; the record of that review names both tries and their cost. who: the leader, on
   a computer with the isolation of the contract of the person. Not automatic: a report that is not complete comes
   from a real model now and then, and the check needs a real code host, a network, a model, and the isolation of a
   local run, which a run of an agent does not have.
