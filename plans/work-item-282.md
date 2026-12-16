# Plan: the reviewer of a local run names the acceptance check that a changed test follows, also when the checks of the issue have no numbers (#282)

Intent: `intents/work-item-282.md`, checks 1 to 10.

## Steps

1. `charter/scripts/charter_local.py`:
   - `numbered_checks(part)`: a new function that splits the part under the heading of the checks (`checks_part`)
     into blocks, in the order of the issue, each a number or `None` and its lines. A line in a fence of code (after
     a line that starts with three backticks, up to the closing one) starts no item and no paragraph and belongs to
     the block in which the fence starts. With at least one item at the top level (at most three spaces, a mark `-`,
     `*`, `+`, `<digits>.` or `<digits>)`, and a space): each item is one check, with the lines that follow it up to
     the next item or up to an empty line followed by a line that is neither indented nor an item; a paragraph
     outside each item stays at its place, with no number. With no item: each paragraph is one check. The numbers:
     the numbers of the issue when each item has a number mark and no two are the same, else 1, 2, 3.
   - `checks_block`: the label with the numbers (`NUMBERED_LABEL`), an empty line, `Check <n>: <first line without
     its mark>` and the other lines of each check as they are, and the paragraphs with no number at their places;
     with no text under the heading, the label of today (`CHECKS_LABEL`) and `NO_PART`. `brief`, `private_brief`,
     `review_folder` (`checks.md`), `answer_brief`, and `main_brief` keep calling it, so each reader gets the same
     numbers.
   - `REVIEW_BRIEF` and `SECOND_BRIEF`: `/review/checks.md` holds each acceptance check with its number, and the
     reviewer names an acceptance check by that number, also in the line `Test change: <path>: follows check <n>`.
   - The docstring of the module: `checks.md` holds the checks with their numbers.
   - `ready` does not change.
2. `charter-practices/skills/change-review/judgments.md`, section "Changed tests": one sentence on `<n>` in a local
   run and in a run with an intent file.
3. `docs/contract.md`, sections "The local run" and "The review of a local run": the split, the numbers, the same
   list for the agent, the reviewer, and the answer, with the version 0.5.6. The tests of earlier work items ask
   for the version of the manifests in more sections, so a note with the version 0.5.6 goes also into "The answers
   of a local run" (the brief of an answer holds the numbers), "The reviewer of the code" (`<n>` of a local run),
   "The isolation of a local run" (no file of the recipe changes), and the row of `models.developer` (no model
   changes).
4. `docs/product.md`: one sentence in the paragraph of the local run that names the part under the heading of the
   checks.
5. `docs/decisions.md`: row B22, dated 2026-12-16.
6. Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: 0.5.6.
7. `tests/product.py`: a new scenario "the numbers of the checks of a local run", after the scenario "the headings
   of a ready issue of a local run".
8. `tests/test_local_headings.py`: the test of work-item-252, check 3, compares the block with numbers; its other
   assertions stay.

## Files

`charter/scripts/charter_local.py`, `charter-practices/skills/change-review/judgments.md`, `docs/contract.md`,
`docs/product.md`, `docs/decisions.md`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `tests/test_numbers_of_the_checks_of_a_local_run.py`,
`tests/test_local_headings.py`, `tests/product.py`, `plans/work-item-282.md`.

## Tests

`tests/test_numbers_of_the_checks_of_a_local_run.py`, a new file. Classes: `Numbers` (checks 1 and 2, on
`numbered_checks` and `checks_block` directly), `Briefs` (check 3, with the fake `gh` and `docker` of
`tests/test_local_answer.py` and `tests/test_local_run.py`), `Ready` (check 4, on `ready`), `Texts` (checks 5 and
6). The product test gets its new scenario (check 9). The existing tests must still pass (check 7), and the quality
commands of the contract (check 8).
