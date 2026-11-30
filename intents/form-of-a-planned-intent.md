# Intent: the intent of a planned run holds each heading of the template

Work item: #179. Approval: a person merges the change request that adds this file.

## Goal

The intent that the planner of a run writes holds each heading of the intent template. A run with an intent
that lacks one stops before the developer works.

## In scope

- The brief of the planner names the six headings of the template, each a line that starts with `##`:
  "Goal", "In scope", "Out of scope", "Acceptance checks", "Automatic checks", and "Manual checks". It says
  that a heading stands also when its part is empty, with the line `None.` under it, and that a script
  refuses an intent that lacks a heading.
- The command `planned` of `charter-run` refuses a file of the planner that lacks one of the six headings.
  A heading counts on a line of its own. The reason names each heading that the file lacks:
  `the intent of the planner has no line <the headings>`. Before, the command asked for two headings.
- In a first run, such a file ends the run as blocked, before the developer works. In an answer, the intent
  of before stays, as for each other file that is no whole intent.
- The headings that the script asks for are the headings of `charter/templates/intent.md`.
- The planned run of the product test, in `tests/product.py`, and the samples of the older tests hold an
  intent with each heading.
- `docs/contract.md` names the headings and the stop. Both manifests: 0.3.35.

## Out of scope

- A second try of the planner in the same run.
- A script that adds a missing heading to an intent.
- A check of the text under a heading. The reviewer of intents reads it.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The command `planned`, on a file of the planner with the checks under "Acceptance checks" alone, ends as
   blocked; the reason names the headings "Automatic checks" and "Manual checks", and no intent reaches its
   path.
   For each of the six headings, a file without it ends as blocked with the name of that heading. A file
   with each heading is taken.
   test: `tests/test_planned_form.py::Form.test_an_intent_that_lacks_a_heading_stops_the_run`
2. The headings of the script are the headings of the intent template, in its order. A heading in the
   middle of a line does not count. The test of the intent files of this repo finds no fault of form in an
   intent that the script takes.
   test: `tests/test_planned_form.py::Form.test_the_headings_are_the_ones_of_the_template`
3. The brief of the planner names each of the six headings, the line `None.` for an empty part, and the
   refusal of the script.
   test: `tests/test_planned_form.py::Brief.test_the_brief_names_each_heading`
4. In an answer, a file of the planner that lacks a heading leaves the intent of before as it is, and the
   line for a person names the heading.
   test: `tests/test_planned_form.py::AnswerForm.test_in_an_answer_the_intent_of_before_stays`
5. `docs/contract.md` names the six headings and the stop before the developer, and both manifests name the
   version 0.3.35 or a later one.
   test: `tests/test_planned_form.py::Texts.test_the_document_and_the_version`
6. The scenario "planned run" of the product test passes with an intent of the planner that holds each
   heading.
   command: `python3 tests/product.py`

## Manual checks

7. In this repo, the next planned run publishes its change request, and the intent of the planner in it
   holds the six headings.
   who: the leader, from the comment of the run on the issue and the intent in the change request. Not
   automatic: it needs an agent and the code host.
