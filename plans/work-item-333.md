# Plan: the reviewer of the code checks each change against the architecture documents that the contract names, and a change that does not fit stops for a person (#333)

Intent: `intents/work-item-333.md`, checks 1 to 7; check 8 is manual, by the leader.

## Steps

1. The schema `charter/schema/contract.toml`: a new field `documents.architecture`, kind `set`, with its note.
2. The checker `charter/scripts/charter_check.py`: `FIELD_ARCHITECTURE`, and one function for the paths of a field
   that names files under the root of the code, used by `instructions.read` as today and by the new field. For the
   new field it also names a path that holds a space or a line break. New messages that name an architecture document.
3. The review script `charter/scripts/charter_review.py`: the function `architecture_line(documents, prefix)`, the one
   copy of the line of the brief, empty with no document; the function `architecture_documents(data)` for a contract
   read as TOML; and the command `architecture --contract <path>` that prints the line, or nothing, and fails with
   exit 2 on a path with a space or a line break, so the output stays one line, and on a path that is absolute, leaves
   the root of the code, or holds a backtick, so a base contract that `charter-check all` did not check names no
   such path to the reviewer.
4. The local run `charter/scripts/charter_local.py`: `Start.architecture`, read at the start from the contract of the
   person; `review_brief` and `second_brief` put the line, with the prefix `/workspace/`, after the line of the depth.
   With no document the briefs are the briefs of today. The prototype mode does not change.
5. The template `charter/templates/review-code.yml`: a step "Name the architecture documents to the reviewer",
   `id: architecture`, after the step of the tier, that calls the command on `$RUNNER_TEMP/base-charter.toml` with the
   guard of `--help`; the prompt of the first run and of the second read holds `${{ steps.architecture.outputs.line }}`
   on a line of its own, after the line of the depth.
6. The templates `charter/templates/charter.toml` and `charter/templates/person.toml`: the comment line
   `# architecture = ["docs/architecture.md"]` with a comment that says what it does.
7. The skill `charter-practices/skills/change-review/SKILL.md`: one checklist item of the architecture, and the
   severity `high` for it, in existing lines; the skill stays at 39 lines.
8. The documents: `docs/contract.md` (the row of the field, one paragraph in "The reviewer of the code"),
   `docs/product.md` (one sentence in the row of the Test phase), `docs/decisions.md` (the row D23 after D22).
9. Both manifests: version 0.5.28.

## Tests

- New `tests/test_architecture_review.py`:
  - `Contract.test_the_field_and_its_check` (check 2).
  - `Brief.test_the_brief_of_a_local_review_names_each_document` (check 3).
  - `Brief.test_the_workflow_takes_the_documents_from_the_base_contract` (check 4): the command, and the real step text
    of the template run with `bash`.
  - `Skill.test_the_rule_and_its_severity` (check 5).
  - `Documents.test_the_version_and_the_documents` (check 6).
- `tests/product.py`: the new scenario "the architecture documents of a local review" (check 7), after "the review of
  a local run", in a copy of the clone and of the folder of the person.
- `tests/test_skills.py` runs as it is.

## Files to change

- `charter/schema/contract.toml`
- `charter/scripts/charter_check.py`, `charter/scripts/charter_review.py`, `charter/scripts/charter_local.py`
- `charter/templates/review-code.yml`, `charter/templates/charter.toml`, `charter/templates/person.toml`
- `charter-practices/skills/change-review/SKILL.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `README.md`: the row of the two reviewers says that the reviewer of the code also checks the change against the
  architecture documents that the contract names
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_architecture_review.py` (new), `tests/product.py`
- `tests/test_workflows.py`: `CodeReviewer.test_the_workflow_of_this_repo_follows_the_template` compares the copy
  `.github/workflows/review-code.yml` of this repo with the template. That copy is closed to this run, so until a
  person moves it the test takes the template without the new step and without its line in the two prompts; once the
  copy holds `steps.architecture`, the test compares the whole template again. The test loses no line.
- `intents/work-item-333.md` (the intent, written by the planner), `plans/work-item-333.md` (this plan)
