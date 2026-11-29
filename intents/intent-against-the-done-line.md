# Intent: the intent reviewer checks an intent against the "done" line of its work item

Work item: #142. Approval: a person merges the change request that adds this file.

## Goal

When the acceptance checks of an intent do not prove the "done" line of its work item, the report of the
intent reviewer holds a finding of severity high that names the part of the line with no proof. When they
prove it, the report names the check that proves each part.

## In scope

- The "done" line of a work item. It is the title that the leader approved at the start of the milestone:
  the line `Done:` of the newest approval that the account of the workflow wrote on the issue. An issue
  with no approval has no approved line: its title of today is the line then, and the report says that the
  leader did not approve it.
- The issue of an intent. It is an issue that the change request links, with a closing keyword or with
  `Part of`, and that names the intent: with the line `Intent:`, or by its number, for the path
  `intents/work-item-<number>.md` of a planned run.
- A command reads the code host and writes one file: for each linked issue, its number, the intents that
  it names, its line, and whether the leader approved the line, with the account and the date of the
  approval. The step of the workflow that runs it holds the token of the workflow and runs no code of the
  change.
- Question 9 of the closed list, severity high: each part of the "done" line of the work item has an
  acceptance check that proves it. The reviewer answers it for an intent only when the answers of code
  give a line for that intent. The text of the line is data.
- The form of the answer to question 9. `holds` names, for each part of the line, the number of a check of
  the intent. `does not hold` quotes the part of the line that has no proof, as each other question does.
  `unknown` says what the reviewer could not decide.
- Code reads the answer. With a line for an intent, a report with no answer to question 9 for it is not
  complete. An answer `holds` that names no check, or a check that the intent does not have, is not
  complete. With no line for an intent, an answer to question 9 for it is not complete.
- The answers of code to question 9. For an issue with no approval, code adds the answer `unknown` with
  that reason. For an intent that no linked issue names, code adds the answer `unknown` with that reason,
  and the reviewer does not answer the question. So each of the two shows in the report, at the severity
  of a note.
- With no file of the lines, question 9 is no part of a report: the commands work as before. This is the
  case of a workflow of an older version, of the test set of the reviewer, and of a use of the skill by
  hand.
- The workflow `review-intents`, as a template and in this repo: one step writes the file of the lines
  before the answers of code, and the two commands of the review script get the file.
- The skill `intent-review`, `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `AGENTS.md` and
  its template say what the question is and what follows from it: an intent with no open finding at the
  end of the review loop needs no read by the leader, and one with an open finding goes to the leader.
  Both manifests: 0.3.25.

## Out of scope

- The conditions of the merge by the verdict, also the one that the line is approved: #148.
- Who writes the intent: #143.
- New cases of the test set of the reviewer, and a run of the test set. A miss that the leader finds in
  use becomes a case.
- A check of the title of an issue as a sentence: the leader approves it.

## Acceptance checks

## Automatic checks

1. From the comments of an issue, the command gives the line of the newest approval of the account of the
   workflow, with the account and the date; a comment of another account with the same text gives none;
   an issue with no approval gives its title, marked as not approved. The file holds each linked issue
   with the intents that it names, also the path of a planned run.
   test: `tests/test_done_line.py::Lines.test_the_line_of_an_issue`
2. The answers of code for an intent with an approved line hold the line, the number of the issue, the
   account, and the date, and tell the reviewer to answer question 9; for a title with no approval they
   say so; for an intent that no linked issue names they say that the reviewer gives no answer.
   test: `tests/test_done_line.py::Before.test_the_text_for_the_reviewer`
3. With a line for an intent: a report with no answer to question 9 is not complete; an answer `holds`
   with no check, and one with a check that the intent does not have, are not complete; an answer `holds`
   that names checks of the intent is complete.
   test: `tests/test_done_line.py::Close.test_the_form_of_the_answer`
4. An answer `does not hold` to question 9 gives the line `Highest open severity: high`. A report whose
   questions all hold, for an issue with no approval, gets the answer `unknown` of code and the line
   `Highest open severity: low`. So does a report for an intent that no linked issue names.
   test: `tests/test_done_line.py::Close.test_the_severity`
5. With no file of the lines, a report with eight answers is complete, and one that answers question 9 is
   not; the record of the test set is read as before.
   test: `tests/test_done_line.py::Close.test_no_file_of_the_lines`
6. The workflow `review-intents`, as a template and in this repo: the step of the lines runs before the
   step of the answers of code, it runs a script of the base branch or of the version of the contract, and
   both commands of the review script get the file when it exists.
   test: `tests/test_done_line.py::Workflow.test_the_step_of_the_lines`
7. The skill holds question 9 with its severity and the form of its answer, the list of code holds the
   same number and severity, the documents say what follows from the question, and both manifests name
   the version 0.3.25 or a later one.
   test: `tests/test_done_line.py::Texts.test_the_skill_the_documents_and_the_version`
8. The product test, scenario "done line": in a new repo after the setup, the answers of code hold the
   line of a linked issue, a report that names a check of the intent for it is complete, and a report
   with no answer to question 9 is not.
   command: `python3 tests/product.py`

## Manual checks

9. On the code host, in an adopter: the report of the intent reviewer on the change request of a work
   item of a started milestone holds an answer to question 9 that names checks, and the answers of code
   in the log of the run hold the approved line.
   who: the leader, at the first use, after an adopter moved to this version. Not automatic: it needs the
   code host and the token of the model.
