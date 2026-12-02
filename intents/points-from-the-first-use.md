# Intent: the points that the first use at an adopter showed are corrected

Work item: #174. The points come from the list of #160. Approval: a person merges the change request that adds
this file.

## Goal

A person who updates a repo to a new version of Charter reads each new field and each changed paragraph of
the rules file in the output of `charter-update`, and the small faults that the first milestones at an
adopter showed are gone.

## In scope

- New fields in `charter-update`. The command reads the schema of the old version next to its templates,
  `charter/schema/contract.toml`, and the schema of this version. It names each field of this schema that
  the old schema does not hold and that the contract of the repo does not hold, with the note of the
  schema: `new optional field: <key>. <note>`. A field that the contract template sets as a key keeps its
  line of today, `new field: <key>.`, and gets no second line. A key of the schema with a part `*` stands
  for a row of fields. It is named when the old schema does not hold it and no key of the contract of the
  repo matches it.
- After the lines of the fields, when one of them is a field that the old schema does not hold, one line
  says that such a field goes into the contract in a change request after the update: the verdict of the
  update runs with the scripts of the old version, and they refuse a field that they do not know.
- When the schema of the old version is not next to its templates, the command says so in one line, and it
  names the fields of the contract template alone, as today.
- Changed paragraphs in `charter-update`. A paragraph of the rules file is a block of lines between two
  empty lines, and each item of a list is a paragraph of its own. A heading is no paragraph. The command
  names each paragraph of the rules template of this version that the rules template of the old version
  does not hold and that the rules file of the repo does not hold, with its text. The comparison reads a
  row of spaces and line ends as one space. These lines take the place of the line `new rule:` of today.
  One last line says that the rules file of the repo is not changed.
- The default list of `checks.test_paths` holds `**/tests.py` and `**/test.py`. So a file `tests.py` or
  `test.py`, in the root or in a folder, is a test.
- The reason of a run for an issue that names an intent which is no file of the main branch says what the
  person does: take the line `Intent:` out of the issue, and the planner of the run writes the intent.
- The brief of the answer on the small points: when the intent is the intent of a planned run, a file
  `intents/work-item-<number>.md`, a small point on that intent is not moved. No later run can change that
  intent. This work item had such a point dropped with a reason; the decision E22
  (`intents/small-point-on-a-planned-intent.md`) replaced the drop, and the point is left.
- The moved points in the issue of the small points. The lines go before the last lines of the issue that
  start with `Part of` or with `Intent:`, with the empty lines between them. They no longer go after a
  last line `Intent:`.
- The skill `change-review`: a finding names the line of the file, as the Read tool shows it, and not the
  line of the diff.
- `docs/contract.md`: the row of `run.answer_start` says that the organization source can set the value,
  and that a repo holds the line in its own contract when the organization sets none. The section on the
  update says six workflows, the new lines of the command, and why a new field needs a second change
  request. The paragraph on an answer with no whole intent says that each shown line stands after a fixed
  start. The row of `checks.test_paths` holds the two new patterns.
- Both manifests: 0.3.32.

## Out of scope

- A run of the workflow `verdict` that starts while the job `tests` is not finished, and ends as failed.
  It has its own work item, #172.
- Each other point of the list of #160: the points that begin with the number of a change request, and the points
  from the third planned run at an adopter and from the first change request under 0.3.31. They are: an
  answer that makes a check of an intent weaker, the small points at the limit of the rounds, a report
  with two markers, the case for the test set of the intent reviewer, and the line of Q9 for an issue of no
  milestone. A later change request takes them.
- A change of the contract of a repo or of its rules file by the command. It names, and a person changes.
- A scenario of the product test: the change moves no command of `charter/bin` that the product test runs
  in another way; the tests below run the commands.

## Acceptance checks

## Automatic checks

1. With the schema of an old version that lacks one field, the command names that field with its note as
   a new optional field, it names no field that the contract of the repo holds, it gives one line for a
   field that the contract template sets, and it prints the line on the change request after the update.
   test: `tests/test_first_use.py::Update.test_each_new_field_of_the_schema_is_named`
   A key with a part `*` that the old schema lacks is named when no key of the contract of the repo matches
   it, and not named when one matches.
   test: `tests/test_first_use.py::Update.test_a_field_with_a_part_for_each_name`
2. With no schema next to the old templates, the command says so, names the field of the contract
   template, and ends with the exit code 0.
   test: `tests/test_first_use.py::Update.test_no_schema_of_the_old_version`
3. With a rules template of an old version in which one paragraph has other words and one item of a list
   is absent, the command prints the text of both paragraphs of this version, no paragraph that is the
   same in both versions, and no paragraph that the rules file of the repo holds.
   test: `tests/test_first_use.py::Update.test_each_changed_paragraph_is_named`
4. A file `tests.py` and a file `test.py`, in the root and in a folder, are tests for the verdict with no
   value of `checks.test_paths`: a change that removes one goes to a person.
   test: `tests/test_first_use.py::Tests.test_the_default_list_holds_the_two_names`
5. The reason of `ready` for an issue that names an intent which is no file tells the person to take the
   line `Intent:` out of the issue.
   test: `tests/test_first_use.py::Run.test_the_reason_for_an_intent_that_is_no_file`
6. The brief of the answer on the small points says that a small point on the intent of a planned run is
   not moved. The decision E22 (`intents/small-point-on-a-planned-intent.md`) replaced the drop of such a
   point: the point is left, with a line of its own.
   test: `tests/test_first_use.py::Run.test_a_point_on_a_planned_intent_is_not_moved`
7. The moved points go before a last line `Intent:`, before a last line `Part of`, and before both when
   the issue ends with the two lines. A second call adds no line.
   test: `tests/test_first_use.py::Points.test_the_points_go_before_the_last_lines`
8. The skill `change-review` says that a finding names the line of the file. The document names six
   workflows in the section on the update, its row of `run.answer_start` says both ways to set the value,
   and its paragraph on an answer with no whole intent says that each shown line stands after a fixed
   start. Both manifests name the version 0.3.32 or a later one.
   test: `tests/test_first_use.py::Texts.test_the_skill_the_document_and_the_version`

## Manual checks

9. At an adopter: the next update to a version that adds a field of the schema prints the line of that
   field.
   who: the leader or the session of the adopter, from the output of `charter-update --check`. Not
   automatic: it needs the repo of an adopter and a later version of Charter.
