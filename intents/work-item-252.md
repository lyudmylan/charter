# Intent: the contract of a person names the headings of a ready issue

Work item: #252. Approval: the merge of the change request that carries this file and its code.

## Goal

The contract of a person names the headings of a ready issue, so a local run takes an issue in the form of its repo.

## In scope

- The reason, from the issue: a local run takes an issue only with the heading lines `## Goal`, `## Acceptance checks`,
  and `## Out of scope` (`READY_HEADINGS` of `charter/scripts/charter_local.py`). A repo that Charter does not control
  has a form of its own, for example headings of level three such as `### Done when`, and the person must not change
  the form of its issues. The decision of the leader, 2026-12-10: the contract names the heading, and the run reads
  the issue as it is.
- A new table of the contract of a person, `[issue]`, with three fields, each one text: `issue.goal`, `issue.checks`,
  and `issue.out_of_scope`. Each value is a whole heading line with its level, such as `### Done when`: one to six
  `#`, one space, then the name, on one line. A field with no value keeps the heading of today: `## Goal`,
  `## Acceptance checks`, `## Out of scope`; a contract with no table `[issue]` reads as today.
- `charter/schema/contract.toml` gets the three fields, each with a note that says the form and the value with no
  line. `charter/scripts/charter_check.py` checks them as it checks the fields of `[request]`: a value that is not a
  text, that holds more than one line, that is not of the form of a heading line, or that equals another of the three
  fails the contract checks with a message that names the field.
- `charter/scripts/charter_local.py`: the step "the issue is ready" compares the whole lines of the text of the issue,
  without trailing blanks, with the three headings of the contract in place of `READY_HEADINGS`. An issue that lacks a
  named heading is "not ready", and the line of the outcome names each missing heading as the contract names it, in
  the order goal, checks, out of scope. The step of the state, open, stays as it is.
- The acceptance checks of the issue are the part of its text under the named heading of the checks, to the next
  heading line of the same level or of a higher level, or to the end of the text. The brief of the agent of a run
  (`BRIEF`), the brief of the agent of the answers (`ANSWER_BRIEF` and the brief of the small points), and the brief
  of the reviewer of the code (`REVIEW_BRIEF`) each name the three headings of the contract and say that the
  acceptance checks of the issue are the part under the heading of the checks; the brief of the reviewer still reads
  the issue from `/review/issue.md`. With no table `[issue]`, the briefs name the headings of today. The text of the
  issue stays as it is, and it stays data under the line that marks it.
- `charter/scripts/charter_person.py`, the command `charter-person` that sets the factory up, takes three options,
  `--goal-heading`, `--checks-heading`, and `--out-of-scope-heading`, each optional; it writes the table `[issue]`
  with the three values, the given ones and the headings of today for the others, and refuses, with exit code 1 and
  no file written, a value that is not of the form of a heading line. It asks no question for them.
- The template of the contract of a person, `charter/templates/person.toml`, shows the table `[issue]` with its three
  fields and a comment: the heading lines of a ready issue, whole lines with their level, and the part under the
  heading of the checks is the acceptance checks of the agent and of the reviewer of the code.
- The docstrings of `charter_local.py` and of `charter_person.py` name the headings of the contract and the new
  options.
- `docs/product.md`: the level of a person says that the contract of the person names the headings of a ready issue,
  so a local run takes an issue in the form of its repo and writes nothing to it. `docs/contract.md`: the table
  `[issue]`, its fields, their form and values with no line, the step "the issue is ready" with the headings of the
  contract, the part under the heading of the checks in the briefs, and the options of `charter-person`.
  `docs/decisions.md`: a row in its group for the choice: the contract names the whole heading line with its level,
  not a name alone, because the run compares whole lines and a repo uses other levels; the run reads the issue as it
  is.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same next version after 0.3.72.
- Tests in a new file `tests/test_local_headings.py`, with the fakes of `gh` and `docker` of the tests of the local
  run.
- The product test, `tests/product.py`, gets the scenario "the headings of a ready issue of a local run".

## Out of scope

A write to the issue: the run adds no text, no heading, no label, and no comment to it. A check that an agent writes
for its own work. The reviewer of intents for an issue that serves as the intent, and the plan of a local run. A
check of the quality of the acceptance checks of an issue: a person adds a check to the issue before the run when the
checks are weak. Headings of the issues of a repo that Charter controls, of the workflows, and of `charter_run.py`,
and the headings of an intent. A heading that is not a Markdown heading line, such as a bold line or an underlined
heading. A change of any file under the closed paths, among them `charter.toml`, `AGENTS.md`, `intents/**`, and
`.github/**` of this repo.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. With a contract of a person whose `[issue]` names `### Goal`, `### Done when`, and `### Not in this work`, an
   issue with these three lines is ready and the run publishes its change request; an issue with the lines of today,
   `## Goal`, `## Acceptance checks`, and `## Out of scope`, is "not ready", and the line of the outcome names
   `### Goal`, `### Done when`, and `### Not in this work`; an issue that lacks only `### Done when` is "not ready" and
   names only that heading; a line `#### Done when` or `Done when` does not count as `### Done when`; and no
   container starts for an issue that is not ready.
   test: `tests/test_local_headings.py::Ready.test_the_named_headings_make_an_issue_ready`
2. With a contract of a person with no table `[issue]`, and with a table `[issue]` that sets only `issue.checks`, the
   headings of today hold for each field with no value: an issue with `## Goal`, `## Acceptance checks`, and
   `## Out of scope` is ready with no table, and the missing headings are named as today.
   test: `tests/test_local_headings.py::Default.test_with_no_line_the_headings_of_today_hold`
3. With `issue.checks = "### Done when"`, the brief of the agent of the run, the brief of the answers, and the brief
   of the reviewer of the code, as the fake `docker` records them, name `### Done when` as the heading of the
   acceptance checks and the other two headings of the contract; the text of the issue in the brief and in
   `/review/issue.md` is the same as the text that `gh issue view` gave; with no table `[issue]`, the briefs name
   `## Acceptance checks`.
   test: `tests/test_local_headings.py::Brief.test_the_briefs_name_the_heading_of_the_checks`
4. The part under the heading of the checks: in an issue with `### Done when`, two lines of checks, then
   `### Notes`, the part is the two lines; with `## Other` after it, the part ends there too; with `#### Detail` after
   it, the part goes on; at the end of the text, the part ends at the end.
   test: `tests/test_local_headings.py::Part.test_the_checks_are_the_part_under_the_named_heading`
5. The contract checks refuse, with a message that names the field, a value of `issue.goal`, `issue.checks`, or
   `issue.out_of_scope` that is not a text, that holds a line break, that has no `#`, more than six `#`, no space after
   the `#`, or no name, and two fields with the same heading; they accept `### Done when` and a contract with no table
   `[issue]`; the schema names the three fields.
   test: `tests/test_local_headings.py::Contract.test_the_contract_checks_the_form_of_each_heading`
6. `charter-person` with `--checks-heading "### Done when"` writes a contract whose `[issue]` holds `### Done when`
   and the headings of today for the goal and what is out of scope, and that passes the contract checks; with no
   option, it writes the three headings of today; with `--checks-heading "Done when"`, it exits with 1 and writes no
   file; the template `charter/templates/person.toml` holds the table `[issue]` and its three fields.
   test: `tests/test_local_headings.py::Setup.test_the_setup_takes_the_headings_as_options`
7. Both manifests name the same version after 0.3.72; `docs/product.md` says that the contract of a person names the
   headings of a ready issue; `docs/contract.md` names `issue.goal`, `issue.checks`, `issue.out_of_scope`,
   `--goal-heading`, `--checks-heading`, and `--out-of-scope-heading`; `docs/decisions.md` has a row that names the
   headings of a ready issue.
   test: `tests/test_local_headings.py::Texts.test_the_version_and_the_documents`
8. The existing tests still pass, among them the tests of the local run, of its review, of its answers, of its
   verdict, of its list, and of `charter-person`.
   command: `python3 -m unittest discover -s tests`
9. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
10. The product test passes. Its new scenario "the headings of a ready issue of a local run" shows the change: with
   the clone, the bare origin, and a folder of a person written by `charter-person --checks-heading "### Done when"`
   and the other two headings of level three, a fake `gh` and a fake `docker` on the path, `charter-local --issue`
   on an issue with `### Goal`, `### Done when`, and `### Out of scope` prints `outcome: published`, and on an issue
   with the headings of today prints `outcome: not ready` and names `### Done when`; the fake `gh` records no
   `gh issue edit` and no `gh issue comment`, and the clone has no change.
   command: `python3 tests/product.py`

## Manual checks

11. On a Linux computer with `docker`, `gh` logged in as the person, and a token of Claude, with a folder written by
   `charter-person --checks-heading "### Done when"` for a repo whose issues use that heading, `charter-local --issue`
   on such an issue publishes a change request whose code answers the lines under `### Done when`, the review of
   `charter-local --review` judges the change against those lines, and the issue on the code host has no new text,
   label, or comment. who: the leader, on the computer of the leader. Not automatic: the check needs a container tool,
   a network, a real code host with a login, and a model, and a run of an agent has none of them.
