# Intent: a change request of a run does not stop for a changed file that its plan does not name

Work item: #209. Approval: the leader approved, on 2026-12-02, that each fault that a first run of an adopter
shows comes before other work of this milestone. The change request that adds this file is merged under her
rule for the change requests of this milestone.

## Goal

The agent of a run that changes a file adds that file to the plan when the plan does not name it. A change
request of a run does not use a review round, or stop at the limit of the rounds, for such a file.

## The fault

In a series of work items of an adopter on the version 0.3.48, an answer of an agent corrected a high finding
with a new test. To make the test pass it changed one word of a comment in a source file, and it did not add
that file to the plan. The reviewer of the code gave a medium finding in round 3 of 3: a changed file that
the plan does not name. All checks passed, and the reviewer named no fault of correctness. The limit was
reached, and the series stopped for a person. The reviewer of the code compares the changed files with the
plan in each round, and no brief of a run said so to the agent.

## In scope

- The brief of a first run, the brief of an answer, and the brief of the answer on the small points say that a
  changed file that the plan does not name goes into the plan, with the path of the plan and the reason.
- `docs/contract.md` says it in the steps of a run and in the steps of an answer. Both manifests name the
  version 0.3.50.
- The product test shows the sentence in its scenario "a point left on the intent".
- A person made this change: the boundary closes the scripts to a run with no person.

## Out of scope

- A script that writes the list of the files of the plan, or that compares it with the changed files.
- A change of the rule of the reviewer of the code.
- The brief of the planner: the planner writes the intent and no plan.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The brief of a first run, the brief of an answer, and the brief of the answer on the small points hold the
   sentence, with the path of the plan, one time, before the line that marks the data. The brief of the
   planner holds no such sentence.
   test: `tests/test_plan_names_each_changed_file.py::Brief.test_each_brief_of_the_developer_names_the_rule`
   test: `tests/test_plan_names_each_changed_file.py::Brief.test_the_brief_of_the_planner_holds_no_such_sentence`
2. The contract document says the rule in the steps of a run and in the steps of an answer, and both manifests
   name one version, 0.3.50 or later.
   test: `tests/test_plan_names_each_changed_file.py::Texts.test_the_document_and_the_version`
3. The scenario "a point left on the intent" of the product test: the brief of the answer on the small points
   that the command `charter-run` of the plugin writes holds the sentence with the path of the plan.
   command: `python3 tests/product.py`

## Manual checks

1. The author reads the first three change requests of runs of an adopter on this version in which an answer
   changed a file that the plan did not name before: the plan names the file after the answer, and no
   reviewer gives a finding for it. It is not automatic: whether an agent follows the sentence is a fact of a
   model run on the code host, and no test of this repo starts one.
