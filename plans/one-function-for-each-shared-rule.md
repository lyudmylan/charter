# Plan: one function for each rule that the local run and a run on the code host both use (#240)

Intent: `intents/one-function-for-each-shared-rule.md`, checks 1 to 15.

## Steps

1. `charter/scripts/charter_facts_github.py`: `COMMIT_LINE` goes. A new expression `REPORT_COMMIT_LINE`, the whole
   line `Commit: <7 to 64 hexadecimal characters>` with spaces or tabs after it, and the function
   `commit_of_report(report, marker=CODE_REVIEW_MARKER)`: the first line that holds the marker, the line directly
   under it, and its commit as written, or None. `report_commit` calls it on the newest report of the author with the
   marker, and gives the commit in small letters, as today.
2. `charter/scripts/charter_review.py`: it imports `charter_facts_github`. `CODE_MARKER` and `INTENT_MARKER` take
   the texts `CODE_REVIEW_MARKER` and `REVIEW_MARKER` of that script. `has_commit(report, commit)` is true when
   `commit` is given and `commit_of_report(report, CODE_MARKER)` is that commit, as written. A new function
   `has_severity(report)`, a search of `SEVERITY_LINE`. The command `code` calls it after the line of the files not
   read: with no such line it writes the empty list of `--not-read`, prints the new message `no_severity`, the text
   of the local run, and `not_complete`, and exits with 1. With the line, the command does as before. The usage
   text of `code` says it.
3. `charter/scripts/charter_run.py`:
   - `agent_failed(result)`: true for None, for `is_error` true, and for a `subtype` that is not `success`, with no
     `subtype` as `success`. `check_agent` keeps its checks of the file and of the JSON, and then calls it.
   - `names_a_tool(line)`: the loop of `text` for one line, `LIST_MARKER`, then `AROUND_AN_ATTRIBUTION`, then the
     full match of `ATTRIBUTION_LINE`. `text` calls it; its check of a line that only links the issue stays.
   - `answer_lines_in(text)`: each line without the spaces around it, kept when `ANSWER_LINE` matches it.
     `answer_lines(path)` reads the file and calls it, with the same result as today. A new `PERSON_LINE`,
     `^For a person:`, next to `CORRECTED_LINE` and `DROPPED_LINE`.
   - `dropped_by_agent(reason)`: the reason without the words `cg.AGENT_DROP` at its start, in any case, then
     `DROPPED_BY_AGENT` with it. `body` calls it in place of its own expression.
4. `charter/scripts/charter_local.py`:
   - `agent` calls `cr.agent_failed(result)`; its message and its detail stay.
   - `summary_of` calls `cr.names_a_tool(line)` and keeps its two own expressions.
   - `REPORT_COMMIT` goes. `review_folder`, `answer`, and `local_facts` call `cf.commit_of_report(text)`, and take
     the commit in small letters where they compare it or write a fact.
   - `SEVERITY_LINE` and the message `no_severity` go. `complete` calls `rv.has_severity(text)`, with the message of
     `charter_review.py`; `review_head` prints the last line of `rv.SEVERITY_LINE`, as today.
   - `ANSWER_FORM`, `DROPPED_PREFIX`, `PERSON_PREFIX`, and `CORRECTED_PREFIX` go. The answer lines of a result keep
     their own step, the list marker and the code marks off each line of the final text, and then call
     `cr.answer_lines_in`. `dropped_lines` matches `cr.DROPPED_LINE` and calls `cr.dropped_by_agent`; `local_facts`
     counts the person points with `cr.PERSON_LINE`; the record of the small points counts with
     `cr.CORRECTED_LINE` and `cr.DROPPED_LINE`; `verdict_facts` takes the reason of each dropped line from the group
     of `cr.DROPPED_LINE`.
5. Command A, `commit` of `charter/scripts/charter_review.py`: `has_commit` takes the marker of a reviewer, with the
   marker of the reviewer of the code as the default. The command reads the report from `--report FILE`, or from the
   standard input for `-`, and calls `has_commit` with `--commit` and the marker of `--reviewer`, the choices of
   `extract` and `round`. It prints the new message `names_commit` and exits with 0, else the message `no_commit` and
   exits with 1; a missing file cannot run. The usage text of the script names it.
   Command B, the command `private` of `charter/scripts/charter_run.py`: the options `--result DIR` (apart from
   `--request`), `--issue FILE` (apart from `--title`), and `--answer`. A new function `private_texts(result, answer,
   issue)` gives the title and the text: `answers.md` of DIR and no title for an answer, else `change-request.md` of
   DIR and the title of the issue; it reads the file of the issue whenever it is given, also for an answer; `regular_text` reads the file, so a missing file or a link gives no text. Two new
   messages for the options that do not go together. The usage text names the options.
6. `tests/test_charter_facts_github.py`: in `CodeReview.test_each_report_gives_its_severity_in_order`,
   `CodeReview.test_the_two_reviews_stay_apart`, and `VerdictMerges.test_the_commit_of_the_newest_intent_report_is_a_fact`,
   the commits `aaa`, `bbb`, `BBB`, `ccc`, and `fff` of the comments become the same letter 40 times; the expected
   values become the same in small letters. The values that the first test gives to `build_facts` directly are no
   report and stay. No assertion goes.
7. The new test file and the new test of the class `LocalRun`, as the section of the tests says.
8. Documents: `docs/contract.md`, in "The run" the agent that ended in an error and the line that names a tool; in
   "The answer to the findings of the reviewers" the answer lines and the dropped line of an agent; in "The reviewer
   of the code" the line `Commit:` directly under the marker for the facts, and the line of the severity in `code`;
   in "The local run", "The review of a local run", and "The answers of a local run", that each rule is the function
   of the code host, with the version 0.3.78. `docs/decisions.md`: the row E39 after E38, with the form that wins
   for each rule and its reason. The window of the rows of the group E in `tests/test_milestone.py` grows by one.
   The section "Private material before a run publishes" names the options of `private`, and the list of the commands
   of the section "The reviewer of the code" names `commit`; the row E39 names both.
   `docs/product.md` has no sentence that the change makes false, so the change request holds the line
   `No document change: <reason>`.
9. Both manifests: 0.3.78. The test of the version of the work item 263,
   `tests/test_run_checks_private_material.py::Texts.test_the_version_and_the_documents`, named exactly 0.3.77: it
   now asserts that both manifests name the same version, 0.3.77 or later, as the tests of the versions before it
   do. Each other assertion of it stays.

## Files

`charter/scripts/charter_facts_github.py`, `charter/scripts/charter_review.py`, `charter/scripts/charter_run.py`,
`charter/scripts/charter_local.py`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `docs/contract.md`, `docs/decisions.md`,
`tests/test_one_function_for_each_shared_rule.py`, `tests/test_run_calls_the_commands.py`,
`tests/test_charter_facts_github.py`, `tests/test_milestone.py`, `tests/test_run_checks_private_material.py`,
`tests/product.py`.
`intents/one-function-for-each-shared-rule.md`, `plans/one-function-for-each-shared-rule.md`.

## Tests

`tests/test_one_function_for_each_shared_rule.py`, a new file. Each class gives the same inputs to the function of the
code host and to the one of the local run, and compares the results; each case that changes is a subtest of its own:

- `FailedResult`, on the fake tools of `tests/test_local_run.py`: `check_agent` on a file of each result, and `agent`
  of the local run with its container replaced by a program that prints the same result, for check 1; a whole local
  run whose fake `docker` prints a result with `error_max_turns`, for check 2.
- `ToolAsAuthor`: the cases of `Publish.test_the_text_holds_no_line_that_names_a_tool_as_the_author` of
  `tests/test_run.py`, apart from the closing line, through `text` and through `summary_of`, for check 3.
- `CommitLine`: each report of the intent as a comment for `report_commit`, as the newest file of `reviews/` for the
  facts of the local run, and as a report for `has_commit`; and the markers of the two reviewers, one object in
  `charter_review.py` and `charter_facts_github.py`, with no literal of a marker in `charter_review.py`, for check 4.
- `AnswerLines`: one text through `answer_lines` from a file and through the answer lines of a result, a line in a
  list and a line in code marks on each side, and the counts of a record of a local answer on the small points and
  the person points of its decision, for check 5.
- `Severity`, on the helpers of `tests/test_review_code_calls_the_commands.py`: the command `code` and `complete` of
  the local run on a report with the line and with no line, and the step of `review-code` that posts, for check 6.
- `DroppedByAgent`: `body` with a file of answers and the dropped lines of the local run with a record, for check 7.
- `ReportCommitCommand`: the command `commit` for a report of each reviewer that names the commit, names another
  commit, has a malformed line, has no marker, or has the marker of the other reviewer, from a file and from the
  standard input, and a missing file, for check 9.
- `PrivateCommand`, in a git repo of one commit with the sample contract and organization: `private` with the new
  options and with the options of today for a first run and an answer, a missing file and a link, and the options
  that do not go together, for check 10.
- `Texts`: the manifests, the sections of `docs/contract.md`, and the row E39 of `docs/decisions.md`, for check 12.

`tests/test_run_calls_the_commands.py`, the class `LocalRun`: a new list `RULES` next to `SHARED`, one entry for each
rule, and two for rule 3, whose readers are the facts collector and `has_commit`: the module and its function, the
functions of `charter_local.py` that call it, one caller on the code host, and the names of the rule that the local run
must not use (`AGENT_IS_ERROR` and `AGENT_SUBTYPE_SUCCESS`; `ATTRIBUTION_LINE` and `AROUND_AN_ATTRIBUTION`;
`REPORT_COMMIT_LINE` and `COMMIT_START`; `ANSWER_LINE`; none for rule 5, since `review_head` prints the line with
`SEVERITY_LINE` of `charter_review.py`, and the check of the expressions below guards it; `AGENT_DROP` and
`DROPPED_BY_AGENT`). The new test
`test_the_local_run_and_the_scripts_of_the_code_host_call_one_function_for_each_shared_rule` reads the local run with
`ast`: each named function of the local run calls the function of its rule, the local run defines no function of that
name and takes none of the names, and no `re.compile` of the local run holds `Commit:`, `Highest open severity`,
`Corrected`, `Dropped finding`, `For a person`, `generated with`, `co-authored-by`, or `is_error`. It then runs each
caller on the code host with the function replaced by a stand-in that stops it, as `command_reaches` does for the
shared steps, for check 8. One more entry runs the command `commit` and shows that it reaches `commit_of_report`.
The existing test of the shared steps does not change.

`tests/test_charter_facts_github.py`: the three tests of step 6. `tests/test_milestone.py`: the window of the group E.
`tests/test_run_checks_private_material.py`: the version of step 9.

`tests/product.py`: the fake `docker` of the local scenarios takes `FAKE_SUBTYPE` for the result of an agent and
`FAKE_NO_SEVERITY` for a report with no severity line; the new scenario "one rule on both sides", after "the verdict
of a local run", shows the cases 1, 10, and 3 through `charter-local` and `charter-review`, for check 14.
