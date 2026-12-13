# Intent: the workflows call the last two commands, so no rule of a script stands again as shell in a workflow

Work item: #240, the last change request. Approval: the merge of the change request that carries this file and its code.

## Goal

The last step of the workflows `review-code` and `review-intents`, the step of `review-code` that posts a report, and
the two steps of the workflow `run` that check private material call the commands of the scripts of Charter for the
rules that their shell held, in the workflow of this repo and in its template, and the collector of the facts takes
a comment as a report of a reviewer by the same two conditions as the workflows, so the factory has one copy of each
rule.

## In scope

- The reason, from the issue: the leader decided on 2026-12-13 that three pieces of logic that stand as shell in
  workflow files, while a script holds the same rule, move to a command. The change request before this one added the
  two commands, `commit` of `charter_review.py` and the options `--result`, `--issue`, and `--answer` of `private` of
  `charter_run.py` (E39, version 0.3.78). The workflows of this repo take the scripts of their base branch, and the
  workflow `run` takes the scripts of the main branch, so the commands are on the main branch before this change
  request runs.
- Piece 1, the last step of `review-code`, "The run fails when the reviewer posted no report", in
  `.github/workflows/review-code.yml` and `charter/templates/review-code.yml`. The `grep` that looked for a line
  `Commit: <head commit>` anywhere in the newest report goes. The step pipes the newest report to
  `charter_review.py commit --report - --commit "$HEAD_SHA" --reviewer code`, after a probe of the command with
  `--help`. The rest of the step stays: the denied commands of the run, the count of the reports, and the lines of a
  run with no report and of a report of another commit.
- Piece 2, the same step of `review-intents`, in both files, with `--reviewer intent`. The two last steps are the same
  text apart from the marker and the word of the reviewer.
- Piece 3, the two steps of `run` that check private material, "Check the result for private material" and "Take and
  check the result of the correction", in both files. The shell that chose the text goes: the file `answers.md` for
  an answer, else the file `change-request.md` and the title, read with `gh issue view`, and the test that the file is
  a regular file and no link. Each step calls `charter_run.py private` with `--result "$RUN/out/agent"`,
  `--issue "$RUN/issue.json"`, and `--answer` for an answer. The title is the one of the issue that the step "Read the
  issue and decide whether it is ready" saved at the start of the run. The two steps no longer call the code host, so
  the secret `GITHUB_TOKEN` goes from their `env:`.
- Decision A, a fetched Charter without the command or the options, with no fallback in shell, as in the earlier
  parts: a fallback would keep the second copy, and the template and the version line of the contract move together,
  so only a workflow file and a version line that a person changed apart reach these cases.
  - The last step of both workflows of the reviewers, with a Charter before 0.3.78: the probe `commit --help` fails,
    the error of the script stays in the log, the step prints `the command commit of Charter gave no answer, its error
    is above: no check of the line Commit: of the newest report, so the run fails and is no round`, and the run fails.
    It fails because a run with no report that names the head commit is no round, and the step cannot say that the
    report names it.
  - The step of the check of `run`, with a Charter whose command `private` has no option `--result`, the version
    0.3.77: the step writes `the command private of Charter has no option --result, a version before 0.3.78: the run
    stops` to the file of the reason, the clone of the source goes, and the run stops before the publish. The other
    option, a call with the options of the older form, is a fallback in shell that keeps the copy. No test of today
    forbids the stop: the test of the older Charter (`Run.test_an_older_charter_publishes_with_one_line`) covers a
    Charter with no command `private`, which keeps its line and publishes, as before. The step after the correction
    needs no probe: it runs only after the step of the check found a hit with the new options.
- Decision B, `code --commit` in the step of `review-code` that posts. The step passes `--commit "$HEAD_SHA"`, and the
  head commit comes to the step through its `env:`. The reason: the rule "a complete report names the head commit
  directly under its marker line" then stands in one place, `has_commit` of `charter_review.py` behind `code --commit`,
  which the review of a local run already calls before it keeps a report. Without the option, a report of another
  commit is posted, the facts collector lists it in `code_review_reports` as a report of the loop, and the last step
  fails the run, so the run is no round while its report counts. The step of `review-intents` keeps its rule: `close`
  has no option of the commit, and a change of `close` is a change of a script.
- Piece 4, the rule of a report, from the last search (decision C below). The `--jq` filters of the workflows of the
  reviewers take a comment as a report when the account of the workflow, `github-actions[bot]`, wrote it and its body
  starts with the marker; `review_reports`, `report_commit`, and `newest_report` of `charter_facts_github.py`, which
  give the facts of the reviews to the verdict and to the decision on an answer, took a comment of that account that
  held the marker anywhere in its body. One new function `is_report(comment, author, marker)` of
  `charter_facts_github.py` holds the two conditions of the workflows, and the three readers call it; so does
  `highest_severity`, a reader of the same file that no script calls. A posted report starts with its marker, because
  the step that posts cuts the final answer of the reviewer at its marker line, so each real report counts as before.
  The workflow `verdict` and the job `decide` of `run` run from the main branch with the scripts of the main branch,
  so this script change needs no change request before this one.
- The cases whose behavior changes, each with its test:
  - Case 1, the last step of both reviewers. A newest report whose line `Commit: <head commit>` stands after a blank
    line or after a line of text under the marker line: the `grep` passed the run, while the verdict and the decision
    on an answer read no commit there; now the step fails the run with its line. A report that names another commit,
    a short form of the head commit, or no line `Commit:` fails as before; `Commit:` with no space failed before too.
    The test: `Reviewers.test_the_last_step_takes_the_answer_of_the_command`
  - Case 2, the last step of both reviewers. A fetched Charter with no command `commit`: the `grep` ran before; now the
    run fails with one line. The test: `Reviewers.test_an_older_charter_fails_the_last_step_with_one_line`
  - Case 3, the step of `review-code` that posts. A report that names another commit directly under its marker line:
    it was posted, and the last step failed the run; now it is not posted, the step prints the line of `code`, and the
    last step fails the run with the line of a run with no report. The test:
    `Reviewers.test_the_step_that_posts_passes_the_head_commit_to_code`
  - Case 4, the step of `review-code` that posts. A report whose line `Commit:` of the head commit is not directly
    under its marker line, or that has no line `Commit:`: it was posted; now it is not posted, and the run fails. The
    step of the first read still saves such a report. The tests:
    `Reviewers.test_the_step_that_posts_passes_the_head_commit_to_code`, and the case "no line Commit:" of
    `tests/test_points_of_the_reviews.py::Reports.test_a_report_with_two_markers`
  - Case 5, the steps of `run`. The title comes from the issue that the run saved at its start, not from a read of the
    code host at the check: a title that a person changes during the run is checked as it was at the start. The step
    "Publish the change request" reads the title again for the change request, and the gate `private` of the verdict
    checks the published title. The test: `Run.test_a_first_run_takes_the_title_from_the_issue_of_the_run`
  - Case 6, the steps of `run`. A title that the code host cannot give: the step stopped the run with the line `the
    title of the issue could not be read for the check of private material`; that path no longer exists, because no
    step reads the title from the code host. The test of that path,
    `tests/test_run_checks_private_material.py::Run.test_a_title_that_cannot_be_read_stops_the_run` (check 7 of the
    intent of the work item #263), goes, and its constant of the line goes with it. Check 7 of that intent loses the
    test line and the sentence of the case, and gets one sentence that says that the case no longer exists, because
    the test of the intents asks that each named test exists. The same intent corrects each other sentence that this
    change makes false: the probe of step 1, the title in step 3, the text that the check reads, the case of a failed
    read of the title, the out of scope line on the choice of the text, the secrets in check 1, the read of the title
    in check 3, and a Charter with no option `--result` in check 9, which names the test of this file. Its other half, a check that
    cannot run, stays in `Run.test_a_check_that_cannot_run_stops_the_run`. The new tests run the two steps with a
    `gh` that fails on each call and show that the steps pass and call it never.
  - Case 7, the steps of `run`. A fetched Charter of the version 0.3.77: it checked with the options of that version;
    now the run stops with one line. The test: `Run.test_an_older_charter_stops_or_publishes_with_one_line`
  - Case 8, the facts of the reviews. A comment of the account of the workflow that holds the marker of a reviewer in
    its text and does not start with it, such as a comment that quotes a marker: it counted as a report for the
    verdict, with its severity line and its line `Commit:`, and not for the workflows; now it is no report on either
    side. The test: `Reports.test_a_comment_that_quotes_a_marker_is_no_report`
  - Each other case gives the same result: the same hits for the same text, the same exit codes, and the same files
    and outputs of the steps. A missing file and a link add no text, as the step passed no such file.
    The test: `Run.test_a_missing_file_and_a_link_add_no_text`
- Decision C, the last search: a search of the three workflow files and their templates, after this change, for a
  rule that also stands in a script (a marker text, a form of a line, a check of a result) found one more: the choice
  of the comments that are reports of a reviewer, the author `github-actions[bot]` with the marker at the start of
  the body, in the `--jq` of the steps "Give the earlier reports to the reviewer", "Note the report before the review",
  and the last step of both workflows of the reviewers, and in `review_reports`, `report_commit`, and `newest_report`
  of `charter_facts_github.py`; the filter of the comments stays in shell as a read of the code host (E38), with the
  same form on both sides since piece 4, and a test compares the filters with the function.
- The existing tests that pinned the old shell, each with its check kept:
  - `tests/test_workflows.py`: `run_shell` gives the last step a folder of the runner with the scripts of this
    version, and the test of the same last step in both workflows of the reviewers replaces the word of the reviewer
    as it replaces the marker. The step that posts of `review-code` gets the head commit in the test of the final
    answer of the reviewer.
  - `tests/test_points_of_the_reviews.py`: the step that posts gets the head commit, and the case "no line Commit:"
    of the reviewer of the code expects no post (case 4); the test of a comment of another account runs the last
    step with the scripts of this version.
  - `tests/test_review_code_calls_the_commands.py`, `tests/test_unread_files.py`, and `tests/test_reviewer_reads.py`:
    the step that posts gets the head commit that their reports name.
  - `tests/test_run_checks_private_material.py`: the step of the check and the step after the correction hold no
    secret of the code host, apart from the token of the organization source in the second one; the first run calls
    no `gh`; the test of a title that cannot be read goes (case 6).
  - `tests/test_run_calls_the_commands.py`: the list of the shared steps calls the command `private` with
    `--result` and `--issue`, as the workflow calls it.
  - `tests/test_one_function_for_each_shared_rule.py`: the row E39 is followed by the row E40 only. In the test of
    the three readers of the line `Commit:`, the case "text before the marker" as a comment of the code host gives no
    commit now (case 8); the same report from its marker on, the form that the step that posts gives, still gives
    the commit, and the local run, which reads its report files, still gives it.
  - `tests/test_milestone.py`: the window of the rows of the group E grows by one.
  - `tests/test_charter_facts_github.py` changes in no test: each of its fixtures of a report starts with the marker,
    and its comments with no marker stay no report.
- `docs/contract.md`: the sections "Private material before a run publishes", "The review loop" (the last step), and
  "The reviewer of the code" (the step that posts and the list of the commands), and the section "The intent
  reviewer", where a report is a comment of the account of the workflow that begins with the marker: the collector
  takes it with `is_report`. `docs/decisions.md`: the row E40.
  `docs/product.md` has no sentence that the change makes false.
- Both manifests name the version 0.3.79.

## Out of scope

- A change of a script beyond `is_report` and its readers. The commands came with the change request before this
  one.
- `close --commit` for the intent reviewer: its step that posts still posts a report of another commit, and its last
  step fails the run.
- A command for the filter of the comments in the `--jq` of the workflows of the reviewers: it stays in shell
  (decision C).
- The readers of the comments of an answer of a run, with the marker of a run, in `charter_facts_github.py`.
- The probe of the command `model`, the `jq` of the denied commands, and each other step of the three workflows.
- The workflows `verdict` and `milestone`.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The last step of `review-code` and of `review-intents` probes the command `commit` and pipes the newest report to
   `commit --report - --commit "$HEAD_SHA"` with the word of its reviewer, holds no `grep`, and is the same in the
   workflow of this repo and in its template; the step of `review-code` that posts calls `code` with
   `--commit "$HEAD_SHA"` and gets the head commit in its `env:`.
   test: `tests/test_the_workflows_call_the_last_commands.py::Reviewers.test_the_last_step_calls_the_command_commit`
2. For a report that names the head commit, another commit, a short form of it, a blank line or a line of text under
   the marker (case 1), no space after the colon, the marker of the other reviewer, and no line `Commit:`, the last step
   of both files of both workflows passes exactly when the command `commit` passes on the same report, and prints the
   line of the command and its own line; with no new report it fails with the line of a run with no report.
   test: `tests/test_the_workflows_call_the_last_commands.py::Reviewers.test_the_last_step_takes_the_answer_of_the_command`
3. With a fetched Charter with no command `commit` (case 2), the last step of both files of both workflows fails with
   the error of the script and its one line; with the scripts of this version the same report passes.
   test: `tests/test_the_workflows_call_the_last_commands.py::Reviewers.test_an_older_charter_fails_the_last_step_with_one_line`
4. The step of `review-code` that posts posts a complete report of the head commit, and posts no report of another
   commit and no report with a blank line under the marker (cases 3 and 4); the last step then fails with the line
   of a run with no report. The step of `review-intents` posts a report of another commit, and its last step fails.
   test: `tests/test_the_workflows_call_the_last_commands.py::Reviewers.test_the_step_that_posts_passes_the_head_commit_to_code`
5. The two steps of `run` that check private material call `private` with `--result "$RUN/out/agent"`,
   `--issue "$RUN/issue.json"`, and `--answer` for an answer, hold no `gh issue view`, no choice of a file, and no
   secret of the code host, are the same in both files, and the step of the check probes `--result` after the probe of
   the command.
   test: `tests/test_the_workflows_call_the_last_commands.py::Run.test_each_step_calls_the_command_with_the_folder_of_the_result`
6. A first run with a sample value in the saved title, and a `gh` that fails on each call, gets the hit of the title
   in the step of the check and after the correction, with no call of `gh`, and the output of the step holds the
   output of the options of the version 0.3.77 for the same title and text (case 5 and case 6). An answer checks its
   answers and no title, with the same output as the older options.
   test: `tests/test_the_workflows_call_the_last_commands.py::Run.test_a_first_run_takes_the_title_from_the_issue_of_the_run`
   test: `tests/test_the_workflows_call_the_last_commands.py::Run.test_an_answer_reads_its_answers_and_no_title`
7. A first run with no file of the text of the change request, and one whose file is a link to a file with a sample
   value, finds no hit, as the older options with the title alone.
   test: `tests/test_the_workflows_call_the_last_commands.py::Run.test_a_missing_file_and_a_link_add_no_text`
8. A fetched Charter of the version 0.3.77 stops the run with its line in the file of the reason, calls the command
   no more, and leaves no clone and no brief (case 7); a Charter with no command `private` publishes with its line,
   as before.
   test: `tests/test_the_workflows_call_the_last_commands.py::Run.test_an_older_charter_stops_or_publishes_with_one_line`
9. Both manifests name 0.3.79; `docs/contract.md` names the calls, the lines of an older Charter, the path that no
   longer exists, and `is_report`; `docs/decisions.md` has the row E40.
   test: `tests/test_the_workflows_call_the_last_commands.py::Texts.test_the_version_and_the_documents`
10. For both reviewers, a comment of the account of the workflow that quotes the marker in its text, on its first line
    or on a later line, or after a space, is no report for `review_reports`, `report_commit`, and `newest_report`, alone
    and after a real report; the real reports count as before (case 8).
    test: `tests/test_the_workflows_call_the_last_commands.py::Reports.test_a_comment_that_quotes_a_marker_is_no_report`
11. The `--jq` filter of the steps "Give the earlier reports to the reviewer", "Note the report before the review", and
    the last step, in both files of both workflows of the reviewers, selects with the account of the workflow and
    `startswith` of the marker, and, run with `jq` on the same sample comments, takes the comments that `is_report`
    takes.
    test: `tests/test_the_workflows_call_the_last_commands.py::Reports.test_the_filters_and_the_function_choose_the_same_comments`
12. The "done" line of the issue #240 as a whole: the three workflows `review-code`, `review-intents`, and `run`, each
    in the workflow of this repo and in its template, call the script commands of Charter for their steps of the
    factory and for the rules that their shell held; each step that a workflow and the local run both do, and each
    rule that both sides use, has one function that both call.
    test: `tests/test_review_code_calls_the_commands.py::Steps.test_the_steps_call_the_commands`
    test: `tests/test_review_intents_calls_the_commands.py::Steps.test_the_steps_call_the_commands`
    test: `tests/test_run_calls_the_commands.py::Steps.test_each_step_calls_its_command`
    test: `tests/test_run_calls_the_commands.py::LocalRun.test_the_local_run_and_the_workflows_call_one_function_for_each_shared_step`
    test: `tests/test_run_calls_the_commands.py::LocalRun.test_the_local_run_and_the_scripts_of_the_code_host_call_one_function_for_each_shared_rule`
    test: `tests/test_the_workflows_call_the_last_commands.py::Reviewers.test_the_last_step_calls_the_command_commit`
    test: `tests/test_the_workflows_call_the_last_commands.py::Run.test_each_step_calls_the_command_with_the_folder_of_the_result`
13. The existing tests pass, with the changes of in scope; no test loses a check apart from the test of case 6.
    command: `python3 -m unittest discover -s tests`
14. The quality checks and the contract checks of this repo pass. The product test passes as before: it runs the
    commands of `charter/bin` and no workflow, so no scenario of it shows this change; checks 1 to 8 and 10 do.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
    command: `python3 tests/product.py`

## Manual checks

15. The runs of the workflows `review-code` and `review-intents` on this change request post their reports, and the
    last step of each passes, with the line of the command `commit` in its log.
    who: the leader, who reads the page of the change request; the author reports the lines of the log. Not
    automatic: the workflows run the action of the model on the code host with its token, and no test starts them.
    The workflow files of this change request run on it with the scripts of the main branch, which hold the command
    `commit` after the merge of the change request before this one.
16. The first run of the workflow `run` in this repo after the merge checks its change for private material with the
    new options: the log of the step of the check shows the line of the command and no call of `gh`, and the run
    publishes its change request.
    who: the leader, who starts the run. Not automatic: the start of an agent run is the leader's, and the run needs
    the token of the model, the organization source, and a real code host. The workflow runs from the main branch with
    the scripts of the main branch, so this run is the first one of the changed steps.
