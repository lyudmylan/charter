# Intent: one function for each rule that the local run and a run on the code host both use

Work item: #240; it closes #264. Approval: the merge of the change request that carries this file and its code.

## Goal

Each rule that the local run and a run on the code host both use has one function in the scripts of Charter, and both
sides call it, so a correction of a rule reaches both sides, and a test fails when a second copy of a rule comes back.

## In scope

- The reason, from the issue: the change request of the workflow `run` proved one function for each step that a
  workflow and the local run share. Its inventory found four rules that each side still holds as code of its own.
  The leader decided on 2026-12-13 that they are a part of the work item #240, so that its "done" line holds for each
  rule that both sides use.
- A search of this change request for one more rule of the same kind, a regular expression, a list of words, or a
  check of a result in `charter_local.py` and also in a script of the code host, found two more: the line of the
  highest open severity in the check of a complete report, and the line of a dropped finding of an agent. They are
  rules 5 and 6 below.
- Rule 1, a failed result of an agent. One function `agent_failed` of `charter_run.py`: a result is failed when there
  is no result, when its field `is_error` is true, or when it has a field `subtype` that is not `success`; a result
  with no field `subtype` is no failure, as today on the code host. `check_agent` of `charter_run.py`, which the
  commands `result`, `form`, and `planned` call, and the function `agent` of `charter_local.py`, which the run, the
  turn of the check of private material, and the answer call, both call it. The stricter form of the code host wins.
  The message of each side stays its own.
- Rule 2, a line that names a tool as the author. One function `names_a_tool` of `charter_run.py`: the line,
  without the spaces around it, a list marker, and the marks of emphasis and the robot sign around it, is the line
  of Claude Code for a change request or a trailer whose co-author is Claude. The command `text` of `charter_run.py`
  and `summary_of` of `charter_local.py` both call it. The two loops were the same, so nothing changes on either
  side. The own lists of words of the local run stay in `summary_of`: a line with text of Charter, a closing
  keyword, or a sentence on the work of the agent. Only the local run fills the form `[request]` of the contract of
  a person with a summary of the agent; on the code host the agent writes the text of the change request itself.
- Rule 3, the line `Commit:` of a report. One function `commit_of_report` of `charter_facts_github.py`: the commit
  of the line directly under the first line that holds the marker of the reviewer, when that line is `Commit:`,
  one space, 7 to 64 hexadecimal characters, and only spaces or tabs after them; else none. Three readers call it:
  `report_commit` of `charter_facts_github.py`, which gives the facts `review_commit` and `code_review_commit` on
  the code host; `has_commit` of `charter_review.py`, behind `code --commit`, which the local run calls for each
  report before it keeps it; and the local run, for the file `since.diff`, for the decision whether the newest report
  names the head commit, and for the fact `code_review_commit` of its decision and its verdict. `COMMIT_LINE` of
  `charter_facts_github.py` and `REPORT_COMMIT` of `charter_local.py` go. The markers of the two reviewers in
  `charter_review.py` take their text from `charter_facts_github.py`, so each marker has one text in the scripts.
- The form of rule 3 is the one of `has_commit`, because it is the form of a real report: the skills
  `intent-review` and `change-review` write the marker on line 1 and `Commit: <the full identifier>` on line 2, the
  brief of the local reviewer asks for the line directly under the marker, and the last step of the workflows
  `review-code` and `review-intents` checks `Commit: <head commit>` with one space. For such a report each reader
  gives the same commit as today. When the fact is none, the decision on an answer waits for the reviewer of the
  head commit, and the verdict gives the merge to a person. In the local run, a report in `reviews/` passed
  `has_commit` before the program wrote it, so a report of the program gives the same commit as today.
- Rule 4, the forms of the answer lines of an agent. One function `answer_lines_in` of `charter_run.py`: each line
  of a text that, without the spaces around it, has one of the six forms `Corrected:`, `Dropped finding:`,
  `For a person:`, `Moved:`, `Left on the intent:`, and `No document change:`. `answer_lines` of `charter_run.py`,
  for the file of the answers of the agent of the code host, and the answer lines of `charter_local.py`, for the
  final text of the agent of a local answer, both call it. `ANSWER_FORM` and the three prefixes of
  `charter_local.py` go: the local run counts and reads its lines with `CORRECTED_LINE`, `DROPPED_LINE`, and a new
  `PERSON_LINE` of `charter_run.py`. The six forms of the code host win. The local run keeps one step of its own
  before the call: it takes a list marker and the code marks off each line of the final text, because only the local
  run reads its answers out of the final text of the agent, a text with the marks of Markdown; the agent of the code
  host writes them into a file of answers, one line each, and the test of the answers of the code host
  (`tests/test_answer.py::Text.test_the_text_gets_each_new_dropped_finding_and_no_other_line`) pins that a line in a
  list there is no answer. No count and no fact of the local run reads the three forms that it gains, so no decision
  changes.
- Rule 5, the line of the highest open severity in the check of a complete report. One function `has_severity` of
  `charter_review.py`: the report has a line that starts with `Highest open severity:`, in any case. The command
  `code` and the check of a report of the local run both call it, after the line of the files not read. The local
  run refused such a report already with its own `SEVERITY_LINE`, a second copy of the expression in
  `charter_review.py`; it goes. The message is the one of the local run, now in `charter_review.py`.
- Rule 6, the line of a dropped finding of an agent. One function `dropped_by_agent` of `charter_run.py`: the line
  `Dropped finding: by the agent of a run: <reason>`, with the words of the agent one time; a reason that starts with
  them, in any case, loses them first. The command `body` of `charter_run.py`, for the text of the change request,
  and the dropped lines of `charter_local.py`, for the file of the answers of the reviewer and for the fact
  `dropped_findings` of the local verdict, both call it.
- The cases whose behavior changes, each with its side. Each is a case of its own in the test that its check names,
  with the input and the result after this change:
  - Case 1: the local run. A result with the subtype `error_max_turns`, `is_error` false, and the exit code 0: the
    local run took the change and published it; now it ends as "failed agent" and publishes nothing.
  - Case 2: the local run. A result with a subtype of null and `is_error` false: taken before; a failure now.
  - Case 3: the code host and the local run. A report with a blank line between the marker line and `Commit:`: both
    took the commit; now neither does.
  - Case 4: the code host and the local run. A report with a line of text between the marker line and `Commit:`:
    both took the commit; now neither does.
  - Case 5: the code host. A line `Commit:` with the commit on the next line: the code host took it; now it does
    not.
  - Case 6: the code host and the local run. A commit after no space, two spaces, or a tab: both took it; now neither
    does.
  - Case 7: the code host. A commit of 6 characters or of 65 characters: the code host took it as the fact; now the
    fact is none. No decision changes: such a commit is never the head commit.
  - Case 8: `has_commit`, both sides. A value of `--commit` that is no commit of 7 to 64 characters, such as `abc`,
    with a line `Commit: abc` under the marker: true before; false now.
  - Case 9: the local run. A line `Moved:`, `Left on the intent:`, or `No document change:` of the final text of a
    local answer: left out before; a line of the record of the answer now.
  - Case 10: the code host. A report with no line `Highest open severity:`: the command `code` passed it and the
    step of `review-code` that posts posted it; now `code` exits with 1, the step posts nothing, and the last step
    fails the run, which is no round.
  - Case 11: the local run. A dropped finding whose reason starts with `By the agent of a run:` in capital letters:
    the words stood two times in the line of the local run; now one time.
- Two commands for the logic that the workflow shell still holds. The leader decided on 2026-12-13 that this logic
  moves to commands inside the work item #240: the scripts in this change request, and the change of the workflow
  files in the next change request of the work item. The workflows of this repo take the scripts of their base branch,
  so the commands must be on the main branch before a workflow calls them.
  - Command A, `commit` of `charter_review.py`: `commit --report FILE --commit SHA [--reviewer code|intent]`, with
    `-` as FILE for the standard input. It exits with 0 when the report names the commit SHA in the line
    `Commit: SHA` directly under its first line with the marker of the reviewer, else with 1, and one line names the
    commit; a missing file cannot run. It calls `has_commit`, so it reads the line with `commit_of_report` of rule 3,
    and `--reviewer` is the option of `extract` and `round`, with the reviewer of the code as the default. The last
    step of `review-code` and of `review-intents` holds the body of the newest comment in a shell variable, so the
    step can pipe it to one call in place of its `grep`. A new command, because `code --commit` also checks the line
    of the files not read and the severity line, which a report of the intent reviewer does not hold.
  - Command B, options of the command `private` of `charter_run.py`: `--result DIR`, the folder of the result of the
    agent, `--issue FILE`, the issue as JSON that the run keeps, for the title, and `--answer`. With `--answer` the
    command reads the file `answers.md` of the folder and no title; else the file `change-request.md` of the folder
    and the title of the issue, with no call of the code host. A file that is missing or a link adds no text, as the
    two steps "Check the result for private material" and "Take and check the result of the correction" of the
    workflow `run` choose today. `--answer` with no `--result`, and a first run with no `--issue`, cannot run. The
    file of `--issue` is read whenever it is given, so a missing or malformed file cannot run also for an answer,
    whose check takes no title.
    `--request` and `--title` keep their meaning, since the local run and the tests of the work item 253 may use
    them; a run gives the same hits with the new options as with the options of today for the same text.
- The test class of the shared steps, `LocalRun` of `tests/test_run_calls_the_commands.py`, gets a list `RULES` with
  one entry for each rule: the module and its function, the functions of the local run that call it, a caller on the
  code host that reaches it, and the names of the rule that the local run must not use. One more entry shows that
  the command `commit` reaches `commit_of_report`. A new test file compares the
  two sides on the same inputs for each rule.
- Three tests of `tests/test_charter_facts_github.py` name commits of three characters, `aaa`, `bbb`, `BBB`, `ccc`,
  and `fff`. Under the form of rule 3 such a commit is none, so they name commits of 40 characters; each assertion
  stays.
- `docs/contract.md`: the sections "The run", "The answer to the findings of the reviewers", "The reviewer of the
  code", "The local run", "The review of a local run", and "The answers of a local run" name the function of each
  rule, and the sections "Private material before a run publishes" and "The reviewer of the code" name the two
  commands. `docs/decisions.md`: the row E39 of the group E, with the form that wins for each rule and the two
  commands. The window of the rows
  of the group E in `tests/test_milestone.py` grows by one. `docs/product.md` has no sentence that the change makes
  false.
- Both manifests name the version 0.3.78. The test of the version of the work item 263 named exactly 0.3.77; it
  now asserts the same version in both manifests, 0.3.77 or later, as the tests of earlier versions do.

## Out of scope

- The steps that only one side does: on the code host the planner, the intent and its form, the sandbox, and the
  comments and texts of the code host; in the local run the container, the form `[request]` of the contract of a
  person and its own lists of words for the summary, the headings of the issue from the contract of a person, the
  marks of Markdown on its answer lines, and the records and the reports as files of the folder of the person.
- The reader of the lines `For a person:` in the comment of an answer on the code host, `PERSON_LINE` of
  `charter_facts_github.py`: it reads a comment of the code host, with a list marker before each line; the local run
  reads its own record.
- The change of the workflow files is the next change request of the work item #240: the last step of `review-code`
  and of `review-intents` calls the command `commit` in place of its `grep`, and the two steps of the workflow `run`
  call `private` with `--result`, `--issue`, and `--answer`. A person makes a change of a workflow, and the workflows
  of this repo take the scripts of their base branch, so this change request adds the commands first. Whether
  `review-code` passes `--commit` to `code` is a decision of that change request.
- The earlier reports and `since.diff` for the reviewer: the workflow reads them from the code host in shell, and the
  local run from its own files; the reads of the code host stay in shell (E38).
- The messages of each side, and each other change of behavior.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. Rule 1: for no result, `is_error` true, the subtype `error_max_turns` with `is_error` false (case 1), a subtype
   of null (case 2), no subtype, and `success`, `check_agent` blocks exactly when the agent of the local run gives a
   failure, and the local run names the subtype in its message.
   test: `tests/test_one_function_for_each_shared_rule.py::FailedResult.test_both_sides_refuse_the_same_results`
2. Case 1 as a whole local run: an agent that ends with `error_max_turns`, `is_error` false, and the exit code 0
   gives "failed agent", one record, no push, and no change request, and the clone is back on its branch.
   test: `tests/test_one_function_for_each_shared_rule.py::FailedResult.test_a_local_run_with_a_failed_subtype_publishes_nothing`
3. Rule 2: for each case of the test of the code host, the line of Claude Code with its link or without, a trailer,
   a trailer with a model name, the name alone, a co-author that is a person, a person with the same first name, and
   a line with more than the words, `summary_of` keeps the same lines as the command `text`.
   test: `tests/test_one_function_for_each_shared_rule.py::ToolAsAuthor.test_both_sides_keep_the_same_lines`
4. Rule 3: for a real report of each reviewer, for text before the marker, spaces after the commit, capital letters,
   no line `Commit:`, and each of the cases 3 to 8, the facts collector, the facts of the local run, and
   `has_commit` give the same commit, or none, as the case says. The marker of each reviewer in `charter_review.py`
   is the object of `charter_facts_github.py`, and `charter_review.py` holds no literal of a marker.
   test: `tests/test_one_function_for_each_shared_rule.py::CommitLine.test_the_three_readers_give_the_same_commit`
5. Rule 4: for a text with each of the six forms (case 9) and lines of no form, the answer lines of the code host
   and of the local run are the same lines; a line in a list or in code marks is an answer line of the local run
   only, as before; the counts of a local answer on the small points and the person points of its decision stay.
   test: `tests/test_one_function_for_each_shared_rule.py::AnswerLines.test_both_sides_take_the_same_lines`
6. Rule 5 and case 10: the command `code` and the check of a report of the local run both refuse a report with no
   line of the highest open severity, with the same message, and both take the same report with the line; the step
   of `review-code` that posts posts nothing for the fixture with no severity line, and posts the report of a
   complete fixture.
   test: `tests/test_one_function_for_each_shared_rule.py::Severity.test_both_sides_refuse_a_report_with_no_severity_line`
7. Rule 6 and case 11: for a reason without the words of the agent, with them, and with them in capital letters,
   `body` and the dropped lines of the local run write the same line, with the words one time.
   test: `tests/test_one_function_for_each_shared_rule.py::DroppedByAgent.test_both_sides_write_the_same_line`
8. "One copy" for the rules: for each of the six rules, `charter_local.py` calls the function in each of its
   functions that does the rule, defines no function of that name, takes none of the names of the rule from the
   scripts, and compiles no regular expression with a text of the rule; each caller of the rule on the code host
   reaches the function, with the function replaced by a stand-in.
   test: `tests/test_run_calls_the_commands.py::LocalRun.test_the_local_run_and_the_scripts_of_the_code_host_call_one_function_for_each_shared_rule`
9. Command A: for a report of each reviewer, from a file and from the standard input, the command `commit` exits
   with 0 for a report that names the commit, and with 1 for a report that names another commit, a malformed line
   `Commit:` (a blank line under the marker, no space), no marker, and the marker of the other reviewer; its answer
   is the one of `commit_of_report`; the reviewer of the code is the default; a missing file cannot run. Check 8 shows
   that the command reaches `commit_of_report`.
   test: `tests/test_one_function_for_each_shared_rule.py::ReportCommitCommand.test_the_command_says_whether_the_report_names_the_commit`
10. Command B: for a first run and for an answer, `private` with `--result`, `--issue`, and `--answer` gives the same
    output and exit code as the options of today for the text that the step chooses; a missing file and a link add no
    text, as the step passes no such file; `--answer` with no `--result`, a first run with no `--issue`, `--issue`
    alone, a missing file of the issue, and a missing or malformed file of the issue with `--answer` cannot run.
    test: `tests/test_one_function_for_each_shared_rule.py::PrivateCommand.test_the_command_chooses_the_text_as_the_step_did`
11. The "done" line of the issue #240 as a whole: the three workflows `review-code`, `review-intents`, and `run`,
   each in the workflow of this repo and in its template, call the script commands of Charter for their steps of
   the factory; each step that a workflow and the local run both do has one function that both call; and each rule
   that the two sides both use has one function that both call.
   test: `tests/test_review_code_calls_the_commands.py::Steps.test_the_steps_call_the_commands`
   test: `tests/test_review_intents_calls_the_commands.py::Steps.test_the_steps_call_the_commands`
   test: `tests/test_run_calls_the_commands.py::Steps.test_each_step_calls_its_command`
   test: `tests/test_run_calls_the_commands.py::LocalRun.test_the_local_run_and_the_workflows_call_one_function_for_each_shared_step`
   test: `tests/test_run_calls_the_commands.py::LocalRun.test_the_local_run_and_the_scripts_of_the_code_host_call_one_function_for_each_shared_rule`
12. Both manifests name 0.3.78; `docs/contract.md` names the function of each rule in its sections and the two
    commands where it lists the commands;
    `docs/decisions.md` has the row E39 as the last row of the group E.
    test: `tests/test_one_function_for_each_shared_rule.py::Texts.test_the_version_and_the_documents`
13. The existing tests pass, each with the checks it has today; the three tests of
    `tests/test_charter_facts_github.py` assert the same facts with commits of 40 characters.
    command: `python3 -m unittest discover -s tests`
14. The quality checks and the contract checks of this repo pass. The product test passes, and its new scenario "one
    rule on both sides", after the scenario "the verdict of a local run" on the same clone and folder, shows three of
    the changes through the commands of `charter/bin`: case 1, a local run whose agent ends with `error_max_turns` and
    `is_error` false prints `outcome: failed agent`, pushes no branch, and opens no change request; case 10, the review
    of a local run and `charter-review code` both refuse a report with no line of the highest open severity, and no
    report is written; case 3, a report whose line `Commit:` stands after a blank line under the marker names no
    commit, so the verdict of a local run in an agent tier is not ready, says that the newest report names no commit
    of the head commit, and merges nothing. The other
    cases change a value that no command of `charter/bin` prints apart from these three (the facts of the code host, a
    record of an answer, the text of an answer), and checks 1 to 10 show them.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
    command: `python3 tests/product.py`

## Manual checks

15. The first run of the workflow `run` in this repo after the merge publishes a change request; its two reviewers
    post their reports, and the verdict reads the commit of each report as the head commit.
    who: the leader, who starts the run. Not automatic: the start of an agent run is the leader's, and the run needs
    the token of the model and a real code host. The verdict runs with the scripts of the main branch, so this run
    is the first one of the new reader of the line `Commit:`.
