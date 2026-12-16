# Plan: the small points of Iteration 7: a version note names the version that brought a behaviour, and a line `=======` alone is no mark of a conflict (#289)

Intent: `intents/small-points-of-iteration-7.md`, checks 1 to 6.

## Steps

1. The tests with a version note. Each test that read the version of the two manifests and asked a document for a
   note with that version now names a fixed version, the version of its own work item, in the text itself. It still
   asks that the two manifests name one version, and that this version is the fixed version or a later one (a
   comparison of tuples of ints, `>=`). Each other assertion stays. The docstring gets one more citation,
   `small-points-of-iteration-7, check 2.` The fixed version is the version of the manifest in the commit that added
   the assertion (`git log -S` of the line, then `git show <commit>:charter/.claude-plugin/plugin.json`):
   - `tests/test_setup_of_a_sandbox_run.py::Texts.test_the_documents_and_the_version`: 0.5.1 (work item 255).
   - `tests/test_readme_names_the_factory.py::Texts.test_the_version_and_the_documents`: 0.5.2 (272).
   - `tests/test_output_and_model_of_a_local_run.py::Texts.test_the_documents_and_the_version`: 0.5.3 (273).
   - `tests/test_local_answer_by_a_person.py::Texts.test_the_documents_and_the_version`: 0.5.4 (280).
   - `tests/test_local_main_branch.py::Texts.test_the_documents_and_the_version`: 0.5.5 (281).
   - `tests/test_numbers_of_the_checks_of_a_local_run.py::Texts.test_the_version_and_the_documents`: 0.5.6 (282).
   - `tests/test_second_try_of_the_local_reviewer.py::Texts.test_the_version_and_the_documents`: 0.5.7 (283).
   - `tests/test_reviewer_of_a_local_run_reads_the_change_request.py::Texts.test_the_version_and_the_documents`: 0.5.8
     (284).
2. `docs/contract.md`: one version for one behaviour. A note with a later version on an older behaviour goes, and so
   does a sentence that only repeats an older fact to carry a newer version: in the row of `models.developer`, in "The
   reviewer of the code", at the end of the refusals of `charter-container`, in step 3 of "The local run", in steps 3
   and 6 of "The review of a local run", and at the end of "The answers of a local run". The part on the recipe of the
   image says one time that no version after 0.5.0 changes a file of the recipe, and names the test that pins its
   hash. No fact of a behaviour changes.
3. The mark of a conflict, in `charter/scripts/charter_local.py`: `CONFLICT_MARKS` holds `<<<<<<< ` and `>>>>>>> `
   only, so `has_marks` finds no mark in a line that starts with `=======`. Step 2 of `MAIN_BRIEF` tells the agent to
   remove the line `=======` between the two sides of a conflict and no other line. The comment at the constant, the
   docstring of `has_marks`, and step 2 of "The review of a local run" in `docs/contract.md` state the rule, the
   document with the note `(version 0.5.9)`.
4. The version 0.5.9 in both manifests. `docs/decisions.md`: row G7, the meaning of a version note and the fixed
   version of a test; row B24, the rule of the marks and its reason.

## Files

`tests/test_setup_of_a_sandbox_run.py`, `tests/test_readme_names_the_factory.py`,
`tests/test_output_and_model_of_a_local_run.py`, `tests/test_local_answer_by_a_person.py`,
`tests/test_local_main_branch.py`, `tests/test_numbers_of_the_checks_of_a_local_run.py`,
`tests/test_second_try_of_the_local_reviewer.py`, `tests/test_reviewer_of_a_local_run_reads_the_change_request.py`,
`tests/test_version_notes.py` (new), `tests/product.py`, `docs/contract.md`, `docs/decisions.md`,
`charter/scripts/charter_local.py`,
`charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`,
`intents/small-points-of-iteration-7.md`, `plans/small-points-of-iteration-7.md`.

## Tests

- `tests/test_version_notes.py`, a new file. `Tests.test_no_test_asks_a_document_for_the_newest_version` (check 1)
  parses each Python file under `tests/` but itself and fails on a string that puts a computed value right after the
  word `version`: an f-string such as `f"(version {core})"`, a sum such as `"(version " + core`, or a place of
  `format` or `%`. It first proves the finder on samples of the old and of the fixed forms.
  `Document.test_the_contract_document_names_one_version_for_one_behaviour` (check 3) cuts the contract document
  into clauses, at each end of a sentence and at each semicolon; a clause that names the test or the turn on the main
  branch, the numbers of the checks, the second try, or `change-request.md` names no version of 0.5 but 0.5.5, 0.5.6,
  0.5.7, or 0.5.8, and each of them has its note; the rule of the marks, a behaviour of its own, has 0.5.9. The
  part on the recipe names no version after 0.5.0 and names the
  test of the hash. `Document.test_the_decisions_hold_the_row_on_the_version_notes` (check 3) reads the row of group
  G.
- The eight tests of step 1 (check 2).
- `tests/test_local_main_branch.py`, a new class `Marks` (check 4):
  `test_a_line_of_equal_signs_alone_is_no_mark` (`has_marks` on files with and without each mark),
  `test_a_turn_resolves_a_conflict_in_a_file_with_a_heading_line` (a real turn of `--review` on a conflict in
  `notes.md`, whose heading has a line `=======` under it outside the conflict, ends with a pushed merge commit), and
  `test_the_brief_and_the_documents_name_the_rule` (the brief, the contract document with its one note 0.5.9, the row
  B24, and the manifests at 0.5.9 or later).
- `tests/product.py`, the scenario "the main branch of a local run" (check 5): in its first step the agent of the
  fake `docker` writes the file of the conflict with a line `=======` alone, in the head text of the file, and the
  step asks for that line in the merged file of the pushed merge commit and for no line that a mark stays. With the
  rule of before the step fails; this was tried one time by hand.
- Check 6: the gate and the contract checks.
