# Plan: a reader of the README finds the factory of Charter there, and a change that makes the README stale gets a finding of the reviewer of the code (#272)

Intent: `intents/work-item-272.md`, checks 1 to 12.

## Steps

1. `charter/scripts/charter_review.py`:
   - A new function `base_contract(base, root)`: the repo contract at the base, read with `git show REF:charter.toml`,
     or an empty table when the base holds none or none that can be read. `test_patterns` reads through it.
   - A new function `readme_line(base, root, paths)`: the one function that decides the line of the README. It gives
     the line when a changed path matches `documents.code_paths` of the contract at the base and `README.md` exists
     at HEAD in the root of the repo; else `None`.
   - `write_diffs` puts that line after the lines of the diff files and before the empty line and the lines of the
     test changes of `index.md`. `test-changes.md` and the count of the files do not change.
   - The help text of `diffs` names the line.
2. `charter-practices/skills/change-review/SKILL.md`: the item "A document that the change made stale." of the
   checklist names the line of the list of the diff files, `README.md`, a thing that it names that is added, removed,
   or renamed, a part of the factory that it lacks, and the severity `medium`.
3. `README.md`: the first sentence is the About text; a section `## The factory` before `## Documents` with the five
   parts and their links into `docs/contract.md`; no version; at most 100 lines; the row of `charter/bin/` stays.
4. `docs/product.md`: the first sentence is the About text; the row "Deploy" of the lifecycle map names the About
   text and the topics of the repo, read against the release notes by the person who publishes the draft.
5. `docs/contract.md`: in "The reviewer of the code", the line of the README in `index.md`, its version, and the
   finding of the reviewer; in "The record of a release", the About text and the topics of the repo; in "The
   isolation of a local run", one sentence that the version 0.5.2 changes no file of the recipe, so a built image stays
   (the existing test of work-item-255, check 8, asks that this section names the version of the manifests).
6. `docs/decisions.md`: one row in group D: the README names the factory and no version, and the reviewer of the code
   reads it through the line of the list of the diff files, not through a gate.
7. Both manifests: 0.5.2.
8. `tests/product.py`: the scenario "the README of a change of a code path", after "diff of each file".

## Files

`charter/scripts/charter_review.py`, `charter-practices/skills/change-review/SKILL.md`, `README.md`,
`docs/product.md`, `docs/contract.md`, `docs/decisions.md`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `tests/test_readme_names_the_factory.py`, `tests/product.py`,
`plans/work-item-272.md`.

## Tests

`tests/test_readme_names_the_factory.py`, a new file. Classes: `Readme` (checks 1 to 3: the section, its links whose
anchors are headings of the target file, the commands of `charter/bin/`, the line count, the About text, no version),
`Review` (checks 4 and 5: temporary git repos with a contract at the base and a `README.md`, and the cases without a
code path, without the field, without a contract, and without a README), `Skill` (check 6), and `Texts` (check 7).
The product test gets its new scenario (check 10). The existing tests must still pass (check 8), and the quality
commands of the contract (check 9).
