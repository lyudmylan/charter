# Plan: with the mode `prototype` in the contract of a person, a local run proves the idea of an issue with the command of the issue, and one reviewer looks for cheating only (#314)

Intent: `intents/work-item-314.md`, checks 1 to 14.

## The design

The field. `run.mode` of the contract of a person, `product` or `prototype`; without a value, `product`. The schema
gives it the kind `text` with its note (as `isolation.kind`: the program, not the order of a choice, holds the values).
A new function `run_mode(contract)` of `charter/scripts/charter_local.py` reads it and refuses another value with one
line, `refused: <contract>: field run.mode: expected product or prototype: <value>`. Each command of `charter-local`
reads it at its start: `check_start` (the run, the review, the answer, the verdict and its parts, and the step of a
group), `run_list` (`--queue`), and `add_list` (`--add`). The stop, `--stop`, does not read it: a stop works for each
contract, and it starts no step. `Start` holds `mode`, `product` by default. With `product`, no output, record, or exit
code changes: each new field and line below is written only in the mode `prototype`.

The command of the issue. `issue_command(body)`: the first line of the text of the issue, outside a fence of code
(a line that starts with three backquotes opens or closes one), that starts with `Command:` at its first character,
then one space, then a command that is not empty after the blanks at its end go; one pair of backquotes around the
whole command goes too (`Command: \`make demo\`` gives `make demo`). The program never changes the issue. In the mode:

- the run (`steps`): after the check of the headings, an issue with no such line ends with the outcome `not ready` and
  the reason `the issue names no command: a line Command: <command> in its text, outside a fence of code`, before the
  fetch, the branch, and the agent; its record is the record of a not ready issue of today.
- each step that reads the issue sets `start.issue_command`: the run, the review, the answer, and the verdict.
  `commands_of(start)` is the list of the check commands of the contract and, in the mode, the command of the issue
  after them. Each run of the check commands uses it: `checks` (the run, the turn of the private material, the answer,
  the turn on the main branch), `check_results` (the verdict, and its merge on a moved main branch), and `main_test`.
  So the command of the issue runs as a check command runs: in a fresh step of the isolation, with no token of Claude.
  The merge part of the merge line (`--part merge`) and the step of a group read no issue, so they run the check
  commands of the contract only, as before. `main_turn` and `answer_once` clear `start.issue_result` at their start, so
  each record holds the result of its own step.
- a failure of the command of the issue in `checks` ends the step as a failed check command: the outcome `failed
  check`, with the reason `the command of the issue failed with the exit code <code>: <command>`.
- `checks` keeps, for the command of the issue, `start.issue_result`: `{"command", "code", "output", "commit"}`, the
  output the last 20 lines (`cg.OUTPUT_TAIL_LINES`) and at most 4000 characters, the commit that of the work tree at
  the start of the run of the commands (`KeptRun.commit`). The record of the run, of an answer, and of a turn on the
  main branch holds it in the field `issue_command`, or null when the step did not run it.
- the kept result: its `commands` is `commands_of(start)`, so a kept result of the mode `product` is no kept result of
  the mode `prototype` (and the other way), and an answer or a verdict that uses the kept result of the mode used a
  pass of the command of the issue on that commit. `kept_result` compares with `commands_of(start)`.
- the review folder of the mode holds `command.md`: the command, its exit code, and the end of its output, read from
  the newest record of the issue (run, answer, or turn on the main branch) whose `issue_command.commit` is the head
  commit; with no such record, one line that says that no output is recorded for the head commit.

The brief, in the mode. `brief` and `answer_brief` add `PROTOTYPE_PART` to the fixed text, before the line that marks
the data: a general solution; no expected result written directly into the code, and no code that works only for the
example of the issue or for a test; the command of the issue, which the program runs after the end of the agent with
the check commands; the summary names what the agent did not do; when the task is not possible, no code for it and one
line `Not possible: <the reason>`.

The end "not possible". `not_possible(result)`: the reason of the first line of the final text of the agent of the
form `Not possible: <reason>` (a list marker and the code marks come off the line first, as `answer_lines` does). In the
run, after the commit of the changes of the agent, this line ends the run with the outcome `not possible`, the reason
`the task is not possible: <reason>`, no check command, no push, no change request; the program prints `local run: #N
waits for a person: the task is not possible: <reason>`, the clone goes back to its branch as after each run that publishes
nothing, and the exit code is 3, a person decides. In a list, a run that ends with 3 and an outcome is the end of
today of a run that did not publish: the issue waits for a person, with the reason `run: reason: the task is not
possible: <reason>`, and the list goes on with the next issue; the summary names it. In an answer of the mode, the same
line pushes nothing and the answer ends with 3, `for the person: the task is not possible: <reason>`.

The reviewer, in the mode. A new skill `charter-practices/skills/prototype-review/SKILL.md`: the five questions, the
answers `yes`, `no`, and `cannot tell`, the rule that an answer that is not `yes` is a finding at the severity high,
each other fault with its severity and none held back, and the form of the report: the marker line, `Commit: <head>`,
the section `## Questions` with one line `Q<n>: <answer>[: <reason>]` for each question, the table of the findings
`| # | Where | Finding | Severity |`, the section `## Notes`, the line `Files not read:`, and the line of the highest
open severity. `check_skill` takes, in the mode, the folder `charter-practices/skills/prototype-review` beside the
plugin, or `--skill`. The review folder of the mode holds the diff files, `issue.md`, `checks.md`,
`change-request.md` (the text of the change request holds the summary of the agent), `SKILL.md`, and `command.md`; no
earlier report, no `since.diff`, no `answers.md`, no `judgments.md`, and no record. The brief `PROTOTYPE_REVIEW_BRIEF`
(and `PROTOTYPE_SECOND_BRIEF` for the second read) names these files and no depth. A report is complete when it is
complete today and holds an answer to each of the five questions (`prototype_answers`); else `Incomplete`, so the
second try of today runs.

The points of a report of the mode: `prototype_points(report)` gives the high findings (each question whose answer is
not `yes`, and each row of the table at `high` or `blocker`) and the other points (each row below `high`, and each item
of `## Notes`). The severity of the report for the program, `prototype_severity`: `high` when a high finding is open,
else `none`, so no small point is open for the verdict; None for a report that is not complete.

The known faults. After the report of a review of the mode is written, each other point goes into
`known-faults.md` of the folder of the person, one line `- #N: <severity or note>: <text> (review of <commit>)`; the file
starts with a heading line when it is new; a line that the file holds already is not written again, and the earlier
lines stay. It blocks nothing, and no step reads it to correct it. One line `review: known faults: <path>: <n> added`.

The loop, in the mode. `answer` calls `prototype_answer`: the review of the head commit as today (with the test of
the main branch), then the decision, with no `cg.answer_of`, no threshold, and no limit of rounds of the contract:

- no open high finding in the newest report: `decision: the prototype review has no open high finding: the loop
  closed`, exit code 0, and no answer on the small points;
- an open high finding, and no answer of the mode yet for the issue, or a start `--by person`: one answer, with only the
  high findings in its brief, then the review of the new head commit (or of the same one after an answer with no
  commit), and the decision again;
- an open high finding after that one answer: `for the person: a high finding is open after the one answer of the
  prototype mode: <the findings>`, exit code 3, and no further answer.
- a contract whose `run.answer_start` is not `factory`, with an open high finding and no `--by person`: the line of
  today, exit code 3.

The count of the answers of the mode is the count of the records of the answers of the issue with the outcome
`answered` and the mode `prototype` (`mode_of_record`: a record with no field `mode` reads as `product`).

The verdict, in the mode. The facts of today, with two changes: the severity of each report of the issue is its
`prototype_severity`, and the values of the contract are read with `review.threshold` `high` and with no
`limits.review_loop` (`prototype_effective`), so `review.threshold`, `limits.review_loop`, and the depth of a tier are
not used. The check commands include the command of the issue (from a run or from the kept result of the head commit).
The gate of the boundary of the run and the answer, the check commands of the contract, and the rule that a change that
removes a test file or a line of a test goes to a person stay as they are.

The mark. Each record of a step (run, review, answer, turn on the main branch) and the evidence record of the verdict
hold `mode: "prototype"` in the mode (`RECORD_MODE`); the mode `product` writes no such field, and a record with no such
field reads as `product`. In the mode, the text of the change request gets, after the text of the form of `[request]`,
an empty line and the line `Prototype mode: this change was made in the prototype mode of a local run, and its review
looked for cheating only.`

## The files to change

- `charter/scripts/charter_local.py`: the docstring (the mode in short) and the help of `--skill`, `run_mode`,
  `Start.mode`, `check_start`, `issue_command`, `take_command`, `commands_of`, `checks`, `check_results`, `main_test`,
  `main_turn`, `KeptRun.keep`, `kept_result`, `brief`,
  `texts`, `not_possible`, `steps`, `run`, `Record.write`, `MainRecord.write`, `ReviewRecord.write`, `AnswerRecord`,
  `check_skill`, `review_folder`, `review_brief`, `second_brief`, `complete`, `review_head`, the known faults, `review`,
  `answer`, `prototype_answer`, `answer_brief`, `answer_once`, `verdict_facts`, `verdict`, `run_list`, `add_list`, and
  the messages.
- `charter/schema/contract.toml`: the field `run.mode` with its note.
- `charter/templates/person.toml`: the field, as a comment, with no value set.
- `charter-practices/skills/prototype-review/SKILL.md`: new, the five questions and the form of the report.
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`: version 0.5.20.
- `docs/contract.md`: a part "The prototype mode of a local run" after "The kept result of the check commands of a
  local run", and the field in the list of fields of the contract of a person, with the version 0.5.20.
- `docs/product.md`: what the mode gives a person.
- `docs/decisions.md`: one row B35 in the group B.
- `tests/test_prototype_mode_of_a_local_run.py`: new, checks 1 to 10.
- `tests/product.py`: the scenario "the prototype mode of a local run" after "the kept result of the check commands of
  a local run"; the fake `gh` of the scenarios of a local run gives the text of the issue of `FAKE_ISSUE_BODY` when it is
  set, and the fake `docker` writes the five answers into the report of the reviewer with `FAKE_QUESTIONS` set, and
  runs the command of a check with `FAKE_RUN_CHECKS` set; without these variables they do as before.
- Each test of an existing file whose expected result changes (a check of the version that names 0.5.19 alone, or of
  the files of the skills) is named in the change request with one line.

## The tests to add

`tests/test_prototype_mode_of_a_local_run.py`, with the stand-in tools of the tests of the local run, of the review,
of the answers, and of the verdict: a fake `gh` (the issue of `FAKE_BODY`, the change request of `run/7` with the tip
of that branch in the bare origin, and the merge), and a fake `docker` (the reviewer with a `/review` mount prints the
n-th report of `FAKE_REPORTS` and copies its review folder; a check with `--check` logs its command and commit and
runs it with `sh -c` in its folder; each other container is the developer: it writes `FAKE_CHANGES` and ends with
`FAKE_RESULT`).

1. `Field.test_without_the_mode_each_step_works_as_today`.
2. `Command.test_an_issue_with_no_command_is_refused_before_the_agent`.
3. `Command.test_the_command_of_the_issue_runs_after_the_agent_with_no_token`.
4. `NotPossible.test_a_task_that_is_not_possible_ends_with_no_change_request`.
5. `Review.test_the_reviewer_answers_the_five_questions_with_the_output_of_the_command`.
6. `Loop.test_only_a_high_finding_goes_back_and_only_one_time`.
7. `Loop.test_other_findings_go_to_the_list_of_known_faults`.
8. `Verdict.test_the_guards_of_today_stay_in_the_mode`.
9. `Mark.test_the_records_and_the_change_request_name_the_mode`.
10. `Texts.test_the_version_and_the_documents`.

Check 11 is the whole suite; check 12 the two quality commands; check 13 the product test with its new scenario;
check 14 is manual, for the leader.
