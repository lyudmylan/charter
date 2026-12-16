# Intent: the reviewer of a local run names the acceptance check that a changed test follows, also when the checks of the issue have no numbers

Work item: #282. Approval: the merge of the change request that carries this file and its code.

## Goal

The reviewer of a local run names the acceptance check that a changed test follows, also when the checks of the issue
have no numbers.

## In scope

- The reason, from the issue: a night of about 25 local runs on a real repo showed a gap. When a change removes or
  changes a line of a test file, the merge by the verdict needs a line of the reviewer of the code for that file:
  `keeps its checks`, or `follows check <n>` with the number of an acceptance check. The ready check of an issue
  (`ready` of `charter/scripts/charter_local.py`) asks for the three heading lines only, so an issue whose acceptance
  checks are a list with `-` marks, or paragraphs, is ready. When a test of its change had to check a different
  thing, the reviewer had no number to name, wrote the reason in other words, and the merge went to a person.
- The way of this work item, the first way of the issue: the program, not the issue, gives each acceptance check a
  number. One function of `charter/scripts/charter_local.py` splits the part of the issue under the heading of the
  checks (`checks_part`, as today) into checks, in the order of the issue:
  - When the part holds at least one list item at the top level (a line with at most three spaces before a mark
    `-`, `*`, `+`, or `<digits>.` or `<digits>)`, and a space after it), each such item is one check, with the lines
    that follow it up to the next item at the top level or up to an empty line followed by a line that is neither
    indented nor an item. A paragraph of the part that is no item and belongs to no item stays at its place, as it is,
    with no number.
  - When the part holds no list item at the top level, each paragraph (lines between empty lines) is one check.
  - The lines of a fence of code (between two lines that start with three backticks) belong to the item or the
    paragraph in which the fence starts; a line in the fence starts no item and no paragraph.
  - The numbers: when each item at the top level has a number mark of its own and no two of these numbers are the
    same, each check keeps the number of the issue. Else the checks get the numbers 1, 2, 3, and so on, in the order
    of the issue. So an issue whose checks are numbered 1 to n keeps its numbers.
- `checks_block` gives the checks with their numbers, in this form, in the place of the part as it is today: the label
  line `The acceptance checks of the issue, the part under `<heading>`, each with its number, in the order of the issue:`,
  an empty line, then for each check a line `Check <n>: <the first line of the check, without its list mark>`
  followed by its other lines as they are, and the paragraphs with no number at their places. With no text under the
  heading, the block holds the label of today and the line `(the issue has no text under this heading)`, with no
  number. The text of the issue stays in each brief and in `issue.md` as it is today.
- One block for each reader: the brief of the agent of the run (`brief`), the brief of a correction of private
  material (`private_brief`), the file `checks.md` of the review folder (`review_folder`), and the brief of the
  answer (`answer_brief`) all take the block from `checks_block`, so the agent of the run, the reviewer, and the agent
  of the answer read the same numbers.
- The brief of the reviewer (`REVIEW_BRIEF`) and the second brief (`SECOND_BRIEF`) say that `/review/checks.md` holds
  the acceptance checks each with its number, and that the reviewer names an acceptance check by that number, also in
  the line `Test change: <path>: follows check <n>`.
- The ready check stays as it is: no issue that is ready today becomes not ready, and an issue that is not ready
  today stays not ready. The split into checks never refuses an issue.
- The file of the judgments of the skill `change-review`, `charter-practices/skills/change-review/judgments.md`: in
  the section "Changed tests", one sentence says that in a local run, whose intent is the text of an issue, `<n>` is
  the number of the check in `/review/checks.md`, the number that the program gives, also when the issue has no
  numbers; in a run with an intent file, `<n>` is the number of the check in the intent, as today. The skill still
  passes `tests/test_skills.py`.
- `docs/contract.md`, sections "The local run" and "The review of a local run": the program splits the part under
  the heading of the checks into checks, numbers them by the rules above, and gives the same numbered list to the
  agent of the run, to the reviewer in `checks.md`, and to the agent of the answer; the reviewer names a check by
  that number; with the next version of Charter.
- `docs/product.md`, in the paragraph of the local run that names the part under the heading of the checks: the
  program gives each check a number in the order of the issue, and the agent, the reviewer, and the answer read the
  same numbers.
- `docs/decisions.md` gets one row in its group: the program numbers the checks of an issue, and the ready check does
  not ask for numbers, because a ready check that asked for numbers would make issues that are ready today not ready,
  and the repo of a person keeps the form of its issues.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same next version after 0.5.5, and `docs/contract.md` names it at the text of the numbers.
- A new test file `tests/test_numbers_of_the_checks_of_a_local_run.py`, and a new scenario of the product test
  `tests/product.py`, "the numbers of the checks of a local run". An existing test that compares the block of the
  checks word for word, such as the test of `tests/test_local_headings.py` for work-item-252, check 3, changes to
  the block with numbers; its other assertions stay.

## Out of scope

- The answers of the reviewer for a changed test (`keeps its checks`, `follows check <n>`, `weakens a test`, and the
  answer of a removed file), and their effect on the merge by the verdict (`charter/scripts/charter_gate.py`).
- The form of an intent that the planner of a run on the code host writes: its checks have numbers already. The
  brief of the reviewer on the code host, and the intent files of this repo.
- A change of the ready check, or of the headings of `[issue]` of the contract of a person.
- A change of the text of the issue on the code host: the program writes nothing to the issue.
- A change of a workflow file, of the contract, or of `AGENTS.md`. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The split of the part under the heading of the checks gives the checks with their numbers, in the order of the
   issue, for: a list with `-` marks (1, 2, 3), a list with `*` and `+` marks, a numbered list 1 to n (the numbers of
   the issue), a numbered list that starts at 3 with distinct numbers (the numbers of the issue), a numbered list with
   `1.` on each item (1, 2, 3 in order), a list with mixed marks (1, 2, 3 in order), items with indented lines and
   with lines of a fence of code that look like items (one check each), a part of paragraphs with no list (one check
   for each paragraph), and a paragraph before a list (no number, at its place).
   test: `tests/test_numbers_of_the_checks_of_a_local_run.py::Numbers.test_each_check_gets_a_number_in_the_order_of_the_issue`
2. `checks_block` writes the label with the numbers, then `Check <n>: <first line>` and the other lines of each check
   as they are; with no text under the heading it writes the label of today and the line of no part, with no
   `Check` line.
   test: `tests/test_numbers_of_the_checks_of_a_local_run.py::Numbers.test_the_block_names_each_check_by_its_number`
3. For an issue whose checks are a list with `-` marks, a local run, a review, and an answer, each with the fake tools
   of the existing tests of the local run, give the same block with `Check 1:` and `Check 2:`: in the brief of the
   agent of the run, in the file `checks.md` of each review folder, and in the brief of the answer; the brief of the
   reviewer and the second brief say that the reviewer names an acceptance check by its number in
   `/review/checks.md`, also in the line `follows check <n>`.
   test: `tests/test_numbers_of_the_checks_of_a_local_run.py::Briefs.test_the_run_the_reviewer_and_the_answer_read_the_same_numbers`
4. An issue with the three headings and checks as a list with `-` marks, as paragraphs, as a numbered list, or with
   no text under the heading of the checks is ready, as today; an issue that lacks a heading is not ready, with the
   same message as today.
   test: `tests/test_numbers_of_the_checks_of_a_local_run.py::Ready.test_no_issue_that_is_ready_today_becomes_not_ready`
5. The file `judgments.md` of the skill `change-review` says, in the section "Changed tests", that in a local run the
   number is the number of the check in `/review/checks.md`, also for an issue with no numbers, and that with an
   intent file the number is the one of the intent; the skill still passes the checks of `tests/test_skills.py`.
   test: `tests/test_numbers_of_the_checks_of_a_local_run.py::Texts.test_the_judgments_name_the_number_of_a_local_run`
6. Both manifests name the same version after 0.5.5; `docs/contract.md` in "The local run" and in "The review of a
   local run" names the numbers of the checks and `checks.md`, with that version; `docs/product.md` names the numbers
   in the paragraph of the local run; `docs/decisions.md` has a row that names the numbers of the checks and the ready
   check.
   test: `tests/test_numbers_of_the_checks_of_a_local_run.py::Texts.test_the_version_and_the_documents`
7. The existing tests still pass, among them the tests of the local run, of its headings, of its review, of its
   answers, and of the skills.
   command: `python3 -m unittest discover -s tests`
8. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the
   text-checked patterns.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
9. The product test passes. Its new scenario "the numbers of the checks of a local run" shows the change: with the
   clone, the bare origin, the folder of a person, and the fake `gh` and fake `docker` of the scenario "a local run",
   `charter-local --issue <n>` on a ready issue whose acceptance checks are two lines with `-` marks starts the agent,
   and the brief of the agent in the log of the fake tool holds `Check 1:` and `Check 2:` with the two checks in the
   order of the issue. The scenarios "a local run", "the review of a local run", and "the answers of a local run"
   still pass.
   command: `python3 tests/product.py`

## Manual checks

10. On a real repo of a person, a local run on a ready issue whose acceptance checks have no numbers, whose change
   changes a line of a test for a behaviour that a check asks for, gets a report of the reviewer with the line
   `Test change: <path>: follows check <n>`, where `<n>` is the number of that check in `checks.md`, and the verdict
   does not give the merge to a person for that test. who: the leader, on a computer with the isolation of the
   contract of the person. Not automatic: the check needs a real code host, a network, a model, and the isolation of a
   local run, and a run of an agent has none of them.
