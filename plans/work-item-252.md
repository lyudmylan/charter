# Plan: the contract of a person names the headings of a ready issue (#252)

Intent: `intents/work-item-252.md`, checks 1 to 11.

## Steps

1. `charter/scripts/charter_check.py`: the three fields `issue.goal`, `issue.checks`, `issue.out_of_scope` in
   `ISSUE_FIELDS`, their headings of today in `ISSUE_HEADINGS`, and the form of a heading line, `HEADING_LINE`: one
   to six `#`, one space, a name that starts and ends with a sign that is not blank, on one line. The validation of a
   contract checks each of them as it checks the fields of `[request]`: a value that is not a text or not of the form
   fails with a message that names the field; after the loop, two of the three that are equal, a value or the
   heading of today of a field with no value, fail with a message that names both fields. A function
   `issue_headings(values)` gives the three headings of a contract, with the headings of today for the fields with
   no value.
2. `charter/schema/contract.toml`: the three fields, kind `text`, each with a note on the form and the value with no
   line.
3. `charter/scripts/charter_local.py`: `READY_HEADINGS` goes; the headings of today come from
   `charter_check.ISSUE_HEADINGS`; the start reads the three headings of the contract into `start.headings`. `ready(issue, headings)` compares the whole lines,
   without trailing blanks, with them and names each missing heading in the order goal, checks, out of scope. A
   function `checks_part(body, heading)` gives the part under the heading of the checks, to the next heading line of
   the same or a higher level, or to the end; the run puts that part, with a label, after the text of the issue in
   the brief of the run and of the answers, and into `checks.md` of the review folder, which the briefs of the
   reviewer name. The texts `BRIEF`, `ANSWER_BRIEF`, `SMALL_BRIEF` (the brief of the small
   points), `REVIEW_BRIEF`, and `SECOND_BRIEF` (the brief of the second read of the reviewer of the code) get a sentence with the three headings and the rule of the part of the checks; the text of the issue
   stays as it is, under the line that marks it as data, and in `/review/issue.md`. The docstring names the headings
   of the contract.
4. `charter/scripts/charter_person.py`: the options `--goal-heading`, `--checks-heading`, `--out-of-scope-heading`,
   each optional, default the heading of today; a value that is not of the form refuses with exit code 1 before any
   write. In a folder that holds the contract of the same repo, the message "set up already" says that the options
   change nothing in that contract. The template gets the places `%{goal_heading}`, `%{checks_heading}`, `%{out_of_scope_heading}`. The
   docstring names the options.
5. `charter/templates/person.toml`: the table `[issue]` with its comment and three fields.
6. Documents: `docs/product.md` (the level of a person), `docs/contract.md` (the table of fields, the folder of a
   person, the step "the issue is ready", the briefs of the run and of the review), `docs/decisions.md` (a row B16).
7. Both manifests: 0.3.73.
8. The product test: the scenario "the headings of a ready issue of a local run", after the scenario of the list of
   a local run, with a clone, a bare origin, and a folder of its own.

## Files

`charter/scripts/charter_check.py`, `charter/schema/contract.toml`, `charter/scripts/charter_local.py`,
`charter/scripts/charter_person.py`, `charter/templates/person.toml`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `docs/product.md`, `docs/contract.md`, `docs/decisions.md`,
`tests/test_local_headings.py`, `tests/product.py`, `plans/work-item-252.md`.

## Tests

`tests/test_local_headings.py`, a new file, with the fakes of `gh` and `docker` of `tests/test_local_run.py` and
`tests/test_local_answer.py`: the classes `Ready` (check 1), `Default` (check 2), `Brief` (check 3), `Part` (check 4),
`Contract` (check 5), `Setup` (check 6), and `Texts` (check 7). The product test gets the scenario of check 10. The
existing tests must still pass (check 8).
