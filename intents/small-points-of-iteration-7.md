# Intent: the small points of Iteration 7: a version note names the version that brought a behaviour, and a line `=======` alone is no mark of a conflict

Work item: #289. Approval: the merge of the change request that carries this file and its code.

## Goal

Each small point of this milestone is corrected or dropped with a reason.

## In scope

- The first point, the text of #288, is corrected in that text already. This intent takes the two other points.
- The version notes. A note `(version X)` in a document says: this behaviour came with version X. Several tests
  read the version of the two manifests and ask a document for a note with that version, the newest one. So each
  work item added a note with its own version to parts of `docs/contract.md` that it does not change, and the
  document now names two or three versions for one behaviour. An example: the numbers of the checks came with
  0.5.6, and the document also names 0.5.7 and 0.5.8 for them. In #288 a run named a fixed version in such a test,
  and the reviewer of the code gave a finding of severity high, a test made weaker, because no acceptance check
  asked for the change.
- Each test that asks a document for a version note names a fixed version, the version of its own work item. It
  still asks that the two manifests name one version, and that this version is the fixed version or a later one.
- `docs/contract.md` names one version for one behaviour, the version that brought it. Each note that a later work
  item added only for such a test goes away, with the sentence that carries nothing else. The part on the recipe of
  the image says one time that no version after 0.5.0 changed a file of the recipe, and names the test that pins
  its hash.
- `docs/decisions.md` gets a row on the meaning of a version note and on the fixed version of a test, and a row on
  the rule of the marks of a conflict.
- The mark of a conflict. In the turn on the main branch of a local run, a file of the conflict holds a mark when a
  line starts with `<<<<<<< ` or with `>>>>>>> `. A line that starts with `=======` alone is no mark: a document
  can hold one, for example under a heading. The brief of the turn says the same, so the agent removes no such
  line of a document.
- The version of the two manifests becomes 0.5.9, the last digit: an adopter changes nothing by hand. The contract
  document names 0.5.9 at the rule of the marks, and nowhere else.

## Out of scope

- A check that finds a line `=======` that an agent left alone after it removed the two other marks. The check
  commands of the repo and the review after the turn read the merged files.
- The version notes of the versions before 0.5.0 in `docs/contract.md`, when no test asks for the newest version
  there.
- A change of a workflow file or of a template.
- The count of the rounds of the review loop.

## Acceptance checks

Checks 1 to 6 are automatic. Checks 5 and 6 are commands. This intent has no manual check.

## Automatic checks

1. No test file under `tests/`, but the file of this test, asks a document for a version note with a version that
   the code computes, such as the version that it read from a manifest: in an f-string, in a sum, or in a place of
   `format` or of `%`.
   test: `tests/test_version_notes.py::Tests.test_no_test_asks_a_document_for_the_newest_version`
2. Each test that asked a document for the newest version now names the fixed version of its work item: 0.5.1 for
   work item 255, 0.5.2 for 272, 0.5.3 for 273, 0.5.4 for 280, 0.5.5 for 281, 0.5.6 for 282, 0.5.7 for 283, and
   0.5.8 for 284; for an older test, the version of the commit that added the test. Each still fails when the two
   manifests name different versions or a version before its fixed version, and when the document lacks its note.
   test: `tests/test_setup_of_a_sandbox_run.py::Texts.test_the_documents_and_the_version`
   test: `tests/test_readme_names_the_factory.py::Texts.test_the_version_and_the_documents`
   test: `tests/test_output_and_model_of_a_local_run.py::Texts.test_the_documents_and_the_version`
   test: `tests/test_local_answer_by_a_person.py::Texts.test_the_documents_and_the_version`
   test: `tests/test_local_main_branch.py::Texts.test_the_documents_and_the_version`
   test: `tests/test_numbers_of_the_checks_of_a_local_run.py::Texts.test_the_version_and_the_documents`
   test: `tests/test_second_try_of_the_local_reviewer.py::Texts.test_the_version_and_the_documents`
   test: `tests/test_reviewer_of_a_local_run_reads_the_change_request.py::Texts.test_the_version_and_the_documents`
3. `docs/contract.md` names one version for one behaviour: the numbers of the checks only with 0.5.6, the test of
   the main branch only with 0.5.5, the second try of the reviewer only with 0.5.7, the file `change-request.md`
   only with 0.5.8, and the part on the recipe names no version after 0.5.0. `docs/decisions.md` holds the row on
   the version notes.
   test: `tests/test_version_notes.py::Document.test_the_contract_document_names_one_version_for_one_behaviour`
   test: `tests/test_version_notes.py::Document.test_the_decisions_hold_the_row_on_the_version_notes`
4. A file of the conflict with a line that starts with `=======` and with no line that starts with `<<<<<<< ` or
   `>>>>>>> ` holds no mark, and a turn on the main branch that resolves a conflict in such a file ends with a
   pushed merge commit. A file with a line that starts with `<<<<<<< ` or with `>>>>>>> ` holds a mark, as before.
   The brief of the turn and the contract document name the rule, the document with the note `(version 0.5.9)` and
   with 0.5.9 at no other place, `docs/decisions.md` holds the row on the marks, and the two manifests name 0.5.9 or
   a later version.
   test: `tests/test_local_main_branch.py::Marks.test_a_line_of_equal_signs_alone_is_no_mark`
   test: `tests/test_local_main_branch.py::Marks.test_a_turn_resolves_a_conflict_in_a_file_with_a_heading_line`
   test: `tests/test_local_main_branch.py::Marks.test_the_brief_and_the_documents_name_the_rule`
5. The product test passes, and its scenario "the main branch of a local run" shows the change: in the step "the
   main branch of a local run, the conflict", the agent of the fake `docker` writes the file of the conflict with a
   line `=======` alone, as under a heading, and the step finds one merge commit pushed to `run/7` of the origin, the
   outcome `resolved`, that line in the merged file, and no line that a mark of a conflict stays. With the rule of
   before, the step fails.
   command: `python3 tests/product.py`
6. `python3 charter/scripts/charter_gate.py quality --contract charter.toml` and
   `python3 charter/scripts/charter_check.py all charter.toml` pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`

## Manual checks

None.
