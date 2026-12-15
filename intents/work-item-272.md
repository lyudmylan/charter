# Intent: the README names the factory, and the reviewer of the code reads the README with each change of a code path

Work item: #272. Approval: the merge of the change request that carries this file and its code.

## Goal

A reader of the README finds the factory of Charter there, and a change that makes the README stale gets a finding
of the reviewer of the code.

## In scope

- The reason, from the issue: the README names the commands of the local factory in one table row and says nothing
  more of the factory. The documents in `docs/` stay current because the gate of the documents asks for a change of
  the product document with each change of a code path; nothing asks for a change of the README. The leader decided
  on 2026-12-15 that the README, the About text, and the topics of the repo change as the work goes, and not on a
  request.
- `README.md` gets one section `## The factory`, after the first paragraphs and before `## Documents`. It says in
  one or two sentences what the factory is, then names its five parts, each with one or two sentences and at least
  one link to its part of `docs/product.md` or `docs/contract.md`, as a relative link with the anchor of the
  heading in the form of the code host (lower case, spaces as `-`):
  - a run of an agent on the code host: `docs/contract.md#the-run`;
  - the local run of a person: `docs/contract.md#the-local-run`;
  - the isolation of a run: `docs/contract.md#the-isolation-of-a-local-run`;
  - the two reviewers, the intent reviewer and the reviewer of the code: `docs/contract.md#the-intent-reviewer` and
    `docs/contract.md#the-reviewer-of-the-code`;
  - the verdict that merges by tier: `docs/contract.md#the-merge-by-the-verdict`.
  The README stays short: the detail stays in `docs/`, no text moves from `docs/` into the README, and the whole
  README has at most 100 lines. The row of `charter/bin/` with the commands of the plugin stays.
- The first sentence of `README.md` (the first line of text after the title and the badges) and of
  `docs/product.md` (the first line of text after the title) is the About text of the leader of 2026-12-15,
  exactly: "Engineering discipline framework for human-agent teams: the AI-native software development lifecycle,
  including the software factory, through the eyes of the engineering leader." A line break inside the sentence is
  allowed; the sentence read with each line break as one space is that text.
- The README names the version of Charter in no place: no text of the form `<n>.<n>.<n>`, and not the version of
  either manifest. A version of another tool with two parts, such as Python 3.11, may stay.
- The list of the diff files, `index.md`, that `charter_review.py diffs` writes (`charter-review diffs`, used by the
  workflow `review-code` and by the review of a local run) gets one more line when the change touches a file under
  a code path and the repo has a README. The code paths are `documents.code_paths` of the repo contract at the base
  REF, read as `test_patterns` reads the test paths today (with `git show REF:charter.toml`, no organization source).
  The README is `README.md` in the root of the repo at HEAD. The line comes after the lines of the diff files and
  before the empty line and the lines of the test changes, in this form:
  `A file under a code path changed: read README.md, and report a finding of a stale document when the change adds, removes, or renames a thing that it names, or adds a part of the factory that it lacks.`
  With no changed file under a code path, with no field `documents.code_paths` at the base, or with no `README.md`,
  the line is absent and the list is as today. One function decides whether the line stands; the review of a local
  run and the workflow get it through the same command, so the workflow file needs no change.
- The skill `charter-practices/skills/change-review/SKILL.md`: the item "A document that the change made stale." of
  the checklist says that, when the list of the diff files holds that line, the reviewer reads `README.md`, and that a
  change that adds, removes, or renames a thing that the README names (a command, a file, a path, a part), or adds a
  part of the factory that the README lacks, is a finding of a stale document, with its severity `medium`. The
  severity of a stale document is the one of today.
- `docs/contract.md`, section "The reviewer of the code", and the help text of `diffs` in `charter_review.py` say
  the same: the line of the README in `index.md`, when it stands, and the finding of the reviewer.
- The steps of a release: section "The record of a release" of `docs/contract.md` and the row "Deploy" of the
  lifecycle map of `docs/product.md` say that the person who publishes the draft reads the About text and the topics
  of the repo against the release notes, and changes them when they are stale; they are settings of the code host, so
  a person changes them, with the word of the leader on the About text.
- `docs/decisions.md` gets one row in its group: the README names the factory and no version, and the reviewer of
  the code reads it through the line of the list of the diff files, and not through a gate that asks for a change of
  the README with each change (a gate would ask for a change of the README also when nothing that it names changed).
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same next version after 0.5.1, and `docs/contract.md` names it at the line of the README in the section of the
  reviewer of the code.
- A new test file `tests/test_readme_names_the_factory.py`, and a new scenario of the product test
  `tests/product.py`, "the README of a change of a code path".

## Out of scope

- The change of the About text and of the topics of the repo. They are settings of the code host, not files; a
  person changes them, with the word of the leader on the text.
- A change of a workflow file, of the contract, or of `AGENTS.md`. A run does not change one; the workflow
  `review-code` already calls `charter-review diffs` and gives the skill the list `index.md`.
- A new document, and a move of text from `docs/` into the README.
- A new gate that asks for a change of the README, and a change of the gate of the documents.
- A change of the severity of a stale document, or of the threshold of the loop.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. `README.md` has a section `## The factory` before `## Documents` that names the run of an agent on the code host,
   the local run of a person, the isolation of a run, the intent reviewer and the reviewer of the code, and the
   verdict that merges by tier, each with a relative link to `docs/contract.md` or `docs/product.md` whose anchor is
   the anchor of a heading that the target file holds; the five links of the scope stand; the README has at most 100
   lines and still names each command of `charter/bin/`.
   test: `tests/test_readme_names_the_factory.py::Readme.test_the_readme_names_each_part_of_the_factory_with_a_link`
2. The first sentence of `README.md` after the title and the badges, and the first sentence of `docs/product.md`
   after the title, each read with its line breaks as spaces, equal the About text of the scope exactly.
   test: `tests/test_readme_names_the_factory.py::Readme.test_the_first_sentence_is_the_about_text`
3. `README.md` holds no text of the form `<n>.<n>.<n>` and neither version of the two manifests.
   test: `tests/test_readme_names_the_factory.py::Readme.test_the_readme_names_no_version`
4. In a temporary git repo whose contract at the base holds `documents.code_paths = ["src/**"]` and that has a
   `README.md`, a change of `src/list.py` makes `charter_review.py diffs` write `index.md` with the line of the README
   of the scope, after the lines of the diff files and before the empty line and the lines of the test changes.
   test: `tests/test_readme_names_the_factory.py::Review.test_a_change_of_a_code_path_names_the_readme_in_the_list`
5. In the same kind of repo, the line is absent and `index.md` is as today for: a change of no file under a code path
   (such as `docs/notes.md`), a base whose contract has no field `documents.code_paths`, a base with no contract, and a
   repo with no `README.md`; the count of the diff files and `test-changes.md` are as today in each case.
   test: `tests/test_readme_names_the_factory.py::Review.test_no_line_of_the_readme_without_a_code_path_or_a_readme`
6. The skill `change-review` names `README.md` in the item of a stale document of its checklist, with the line of the
   list of the diff files, a thing that the README names that is added, removed, or renamed, a part of the factory
   that it lacks, and the severity `medium`; the skill still passes the checks of `tests/test_skills.py`.
   test: `tests/test_readme_names_the_factory.py::Skill.test_the_reviewer_reads_the_readme_on_a_change_of_a_code_path`
7. Both manifests name the same version after 0.5.1; `docs/contract.md` in "The reviewer of the code" names the line
   of the README and that version, and in "The record of a release" names the About text and the topics of the repo;
   the row "Deploy" of `docs/product.md` names the About text and the topics; `docs/decisions.md` has a row that names
   the README and the reviewer of the code.
   test: `tests/test_readme_names_the_factory.py::Texts.test_the_version_and_the_documents`
8. The existing tests still pass, among them the tests of the review script, of the skills, of the local review, and
   the test of `tests/test_milestone.py` that reads the commands of the README.
   command: `python3 -m unittest discover -s tests`
9. The quality checks and the contract checks of this repo pass; `README.md` and `docs/product.md` hold no text of
   the text-checked patterns.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
10. The product test passes. Its new scenario "the README of a change of a code path" shows the change: in the repo of
   the setup, with a `README.md` and a contract at the base whose `documents.code_paths` names the changed file,
   `charter-review diffs` writes `index.md` with the line of the README; after a change of a file under no code path,
   the list holds no such line. The scenario "diff of each file" still passes.
   command: `python3 tests/product.py`

## Manual checks

11. On the code host, a change request of a run that renames or removes a command of `charter/bin/` that the README
   names, and leaves the README as it is, gets from the workflow `review-code` a finding of a stale document of
   severity `medium` that names `README.md`. who: the leader, on the code host. Not automatic: the check needs a real
   code host, its workflow, a network, and a model, and a run of an agent has none of them.
12. After the merge, the person who publishes the next draft release reads the About text and the topics of the repo
   against the release notes and changes them when they are stale, and the About text is the sentence of the scope.
   who: the leader, on the code host. Not automatic: the About text and the topics are settings of the code host, not
   files, and only a person changes them.
