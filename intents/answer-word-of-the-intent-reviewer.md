# Intent: a run does not stop because the reviewer of intents copied a line of the script as its answer

Work item: #217. Approval: the leader approved, on 2026-12-02, that each fault that a first run of an adopter
shows comes before other work of this milestone. The change request that adds this file is merged under her
rule for the change requests of this milestone.

## Goal

A run of the factory does not stop because the reviewer of intents copied a line of the script as its answer.
The file that the script gives to the reviewer holds no line on question 3 that starts as an answer and is
none. The reviewer knows that an answer line with no answer word is no answer, and the log of a review whose
report is not posted names that line.

## The fault

In a series of work items of an adopter on the version 0.3.52, the workflow `review-intents` failed two times
on one head commit with the lines `no answer to Q3` and `the report is not complete`. The run of the reviewer
itself ended with success. No report was posted, the newest report named an older commit, no answer of an
agent started, and the series of the milestone stood still. The log holds no text of the report, so the cause
was a guess.

The cause is in a text of Charter. Before the review, the command `before` writes a file for the reviewer
with the reading of code for question 3. For an intent with no fault, that file held the line `- Q3: each
automatic check names a test or a command, and each named test file is in the repo. ...`. It starts as an
answer and holds no answer word. An earlier report of the same change request begins its question 3 with that
line, word for word. When no check fails, the copied line is the only line of the question, and the command
`close` reads no answer.

## In scope

- In the answers of code, each line on question 3 that is no answer starts with `- Code found no fault for
  Q3:` or `- Code gives no answer for Q3:`. It says that it is no answer and that the reviewer writes its own
  line with `holds` or `does not hold`. The first lines of the file say that the reviewer copies no other line
  than a line `does not hold`.
- The command `close` gives its own reason for a question whose only line holds no answer word: the reason
  names the four words. The reason holds no word of the report. A question with no line keeps its reason.
- The skill `intent-review` says that each answer line holds one of the four words, that a finding that the
  change corrected is `holds`, and that a report with a question that has no such line is not posted.
- `docs/contract.md` says both rules. Both manifests name the version 0.3.54.
- The product test shows both in its scenario "done line".
- A person made this change: the boundary closes the scripts to a run with no person.

## Out of scope

- A second try of the reviewer in the same run. It changes the workflow `review-intents`, and the leader
  decides it apart.
- A script that reads a line with no answer word as an answer: a report in another form is never read as one
  with no finding.
- The lines of the answers of code on question 9. No report shows a copied line of that question.
- A change of a workflow.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. In the answers of code, each line on question 3 that starts as an answer holds an answer word. The line
   for an intent with no fault, for an intent with no plan, and for an intent with no part of the checks says
   that it is no answer and that the reviewer writes its own line. The first lines say that the reviewer
   copies no other line.
   test: `tests/test_answer_word_of_the_intent_reviewer.py::Before.test_a_line_of_code_that_is_no_answer_does_not_start_as_an_answer`
2. A report whose only line of a question holds no answer word is not complete and stays as it is. The reason
   names the four words and holds no word of the line. The function that finds such lines reads them for each
   intent apart.
   test: `tests/test_answer_word_of_the_intent_reviewer.py::Close.test_the_reason_names_a_line_with_no_answer_word`
   test: `tests/test_answer_word_of_the_intent_reviewer.py::Close.test_the_lines_with_no_word_of_a_report`
3. A question with no line keeps the reason `no answer to Q<n>`. A line with no answer word beside a line
   with one is text, and the report is complete.
   test: `tests/test_answer_word_of_the_intent_reviewer.py::Close.test_a_question_with_no_line_keeps_its_reason`
4. The skill and the contract document say the rules, and both manifests name one version, 0.3.54 or later.
   test: `tests/test_answer_word_of_the_intent_reviewer.py::Texts.test_the_skill_the_document_and_the_version`
5. The scenario "done line" of the product test: the answers of code that the command `charter-review` of the
   plugin writes hold the line `- Code found no fault for Q3:` and no line `- Q3:`, and a report whose line of
   question 3 holds no answer word ends the command `close` with 1 and the reason that names the four words.
   command: `python3 tests/product.py`

## Manual checks

1. The author reads the reports of the reviewer of intents on the first ten change requests of runs of an
   adopter on this version: no report begins question 3 with the line of code, and no run of the workflow
   `review-intents` fails with `no answer to Q3`. It is not automatic: what a reviewer writes is a fact of a
   model run on the code host, and no test of this repo starts one.
