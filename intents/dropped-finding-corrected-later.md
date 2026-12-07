# Intent: a dropped finding that the same change request corrected later gives no merge to a person

Work item: #215. Approval: the leader approved, on 2026-12-02, that each fault that a first run of an adopter
shows comes before other work of this milestone. The change request that adds this file is merged under her
rule for the change requests of this milestone.

## Goal

A change request of a run does not go to a person for a dropped finding that the same change request corrected
later. The reviewer of the code judges each line of a dropped finding against the head commit, and the planner
of an answer writes no such line for a finding that the developer corrects.

## The fault

In a series of work items of an adopter on the version 0.3.52, the reviewer of intents found that a check of
the intent names a test that does not exist. In the answer, the planner wrote a line `Dropped finding:` with the
reason that the code side adds the test, and the developer of the same answer added the test and wrote
`Corrected:`. The line of the planner stays in the text of the change request. The newest report of the
reviewer of the code said that the finding is closed by the new test, and it still counted the reason as not
accepted, "for a reason given at the time". Both loops were closed, and the line `Dropped findings of the
agent: 0 accepted, 1 not accepted` gave the merge to the leader. The skill said that the reviewer accepts a
reason "when the change corrected the finding since", and the reviewer read that sentence in another way.

## In scope

- The file `judgments.md` of the skill `change-review` says that the reviewer judges each line of a dropped
  finding against the head commit, that a line whose finding a later answer corrected counts as accepted, and
  that the count `not accepted` holds only lines whose finding is open.
- The brief of the answer of the planner says that a finding that only a change of the plan, the code, or the
  tests corrects gets no line of the planner and no line `Dropped finding:`. The developer answers after the
  planner and reads the same report.
- The same file of the skill says "adds, changes, or renames" for the named file of a removed test file: a
  small point of the review of #208, moved to #160 for the next change of that file.
- `docs/contract.md` says both rules. Both manifests name the version 0.3.53.
- The product test shows the brief of the answer of the planner in its scenario "planned run".
- A person made this change: the boundary closes the scripts to a run with no person.

## Out of scope

- A script that removes a line of a dropped finding from the text of a change request.
- A change of what the verdict does with the count of the reviewer.
- The briefs of the developer: the fault came from a line of the planner.
- A change of a workflow.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The brief of the answer of the planner holds the rule, one time, before the line that marks the data and
   before the step that writes the intent.
   test: `tests/test_dropped_finding_corrected_later.py::Brief.test_the_brief_of_the_answer_of_the_planner_names_the_rule`
2. The brief of the developer after the planner holds the newest report of the reviewer of intents as data, and
   no brief of the developer and no brief of a first planner holds the rule of the planner.
   test: `tests/test_dropped_finding_corrected_later.py::Brief.test_the_developer_reads_the_report_of_the_reviewer_of_intents`
3. The skill says that the reviewer judges each line against the head commit, that a line whose finding a later
   answer corrected counts as accepted, and what the count `not accepted` holds.
   test: `tests/test_dropped_finding_corrected_later.py::Texts.test_the_skill_judges_a_line_against_the_head_commit`
4. For a removed test file, the skill says that the named file is one that the change adds, changes, or renames.
   test: `tests/test_dropped_finding_corrected_later.py::Texts.test_the_skill_names_a_renamed_file`
5. The contract document says both rules, and both manifests name one version, 0.3.53 or later.
   test: `tests/test_dropped_finding_corrected_later.py::Texts.test_the_document_and_the_version`
6. The scenario "planned run" of the product test: for a report of the reviewer of intents that says that a
   check names a test that does not exist, the command `charter-run` of the plugin writes the brief of the answer
   of the planner, and that brief holds the rule and the report.
   command: `python3 tests/product.py`

## Manual checks

1. The author reads the first three change requests of runs of an adopter on this version whose text holds a
   line `Dropped finding: by the agent of a run:` and whose finding a later commit corrected: the line of the
   counts of the reviewer of the code holds that line as accepted. And the first three answers of a planner to
   a finding that the developer corrects: the planner wrote no line `Dropped finding:` for it. It is not
   automatic: what a reviewer counts and what a planner writes are facts of a model run on the code host, and
   no test of this repo starts one.
