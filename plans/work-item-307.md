# Plan: the program of a local run uses the result of the check commands of a commit again, and does not run them a second time on the same commit (#307)

Intent: `intents/work-item-307.md`, checks 1 to 14.

## The design

The kept result. Each time the program runs the check commands of `checks.quality` on a commit, it keeps the result in
one JSON file of the folder of the person (`start.folder`, the folder of the contract of the person), which the agent
does not reach (a container mounts only the clone; the sandbox runtime closes the folder of the person):

    check-results/<commit>.json

one file for each commit, the newest run of that commit written over the older one (`write_atomic`, a temporary file
renamed). Its form:

    {"commit": "<the commit, 40 or 64 hex digits>",
     "commands": ["<each command of checks.quality, in its order>"],
     "isolation": "<the kind of the isolation: container or sandbox-runtime>",
     "results": [{"command": "<command>", "result": "pass" | "fail", "seconds": 1.234,
                  "step": "<the step that ran it>", "time": "<the end of the command, UTC, ISO 8601>"}]}

The steps that keep: `run` (the run step and its turn of the private material), `answer`, `main branch` (the turn on the
main branch), `verdict` (the verdict and its decision part), `merge` (the merge part, and the verdict without a part
on the merge commit of a moved main branch), and `group` (the test of a group of the merge line). The constants live in
the configuration part of `charter/scripts/charter_local.py`: `CHECK_RESULTS_DIR`, `CHECK_RESULT_NAME`, `KEPT_STEP_*`,
`CHECK_RAN`, `CHECK_KEPT`, `RECORD_CHECK_SOURCES`, `ENTRY_KEPT`, and the message `kept_check`.

The files of the work tree are the files of the commit. A new function `tree_commit(root)` gives the commit of `HEAD`
only when `git status --porcelain` is empty (no changed, no staged, and no untracked file that git sees), else None; the
program reads it before the first command of each run of the check commands, and keeps the result only for that
commit, else not at all. So each place is shown by a check at the time of the run, and by the order of its steps:

- the run step (`steps`): the commit of the agent made, `tidy`, then the commands;
- the turn of the private material (`corrected`): the commit made again with `--amend`, `tidy`, then the commands;
- an answer (`answer_once`): the clone detached at the head commit, the commit of the answer made or none, `tidy`, then
  the commands;
- the turn on the main branch (`main_turn`): the merge commit made, `tidy`, then the commands;
- the verdict (`verdict`): the start refuses a work tree with changes, the clone detached at the head commit, then the
  commands;
- the merge part (`merge_change`): the merge commit of the moved main branch made by `git merge`, then the commands;
- the step of a group (`verdict_group`): the copy detached at the tip, each head commit merged with a commit (a
  conflict is aborted and tidied), then the commands.

The test of the main branch before a review (`main_test`) runs the commands on a merge commit of a temporary repo that
is removed at its end, and that no later step can read: it keeps no result. Between two commands of one run, a command
can leave a file in the work tree (a fact of today, which the verdict tidies); the result is still of the files of the
commit at the start of the run, as today.

The use. A new function `kept_result(start, commit)` reads `check-results/<commit>.json` and gives it only when each of
these holds: the file is a JSON object of the form above, its `commit` is the commit, its `commands` is the list of
`checks.quality` of the contract, in the same order, its `isolation` is the kind of the isolation of the contract, its
`results` holds one entry for each command, in the same order, and each has the result `pass`. A file that cannot be
read or does not hold the form gives None, with no line and no stop; a result with one `fail` gives None, so the
commands run, and their new result is written over it. The commit must be of 40 or 64 hex digits, so no name of a file
comes from elsewhere.

The two places that use it:

1. `answer_once`: after `tidy`, when the answer made no commit and `kept_result` of the head commit holds, the program
   runs no check command; for each command, one line `answer: check: <command>: pass on <commit>, kept from the step
   <step>; not run again`. The gate of the boundary and the rest of the answer run as today. Else `checks` runs as
   today, and keeps its result.
2. `verdict` (the verdict without a part and `--part decision`): when `kept_result` of the head commit holds, its
   results are `pass` for each command in place of `check_results`, and the lines of its checks, at their place after
   the reasons, are `verdict: check: <command>: pass on <commit>, kept from the step <step>; not run again`. Else
   `check_results` runs as today, and keeps its result. The merge part (`merge_change`) on the merge of a moved main
   branch, the step of a group, and the merge part of `--part merge` run the commands on their new commit as today.

The records. The record of an answer (`AnswerRecord`) and the evidence record of the verdict hold the new field
`check_sources`: an object with one key for each command that the step checked, and the value `ran` or `kept`; an
answer that ended before its checks has null. A record of today with no such field reads as today: no reader of a
record reads the field (`records_of`, `run_of`, `handed_record`, the measure).

The copies. The kept result is in the folder of the person, never in a copy and never in the clone: a step in one copy
and a later step in another copy of the same folder read the same file.

The measure of a list. Each command that a step takes from a kept result writes one entry of the new kind `kept
check` (`ENTRY_KEPT`) through `CHARTER_LOCAL_MEASURE`, with the command, the commit, and the step that ran it. The
runs of the check commands that ran stay the entries `check`. The measure file holds `kept_checks` for each step, each
issue, and the list; the lines say `kept results <n>` after `checks <n> in <s> s`:

    measure: #N: start to ready ...; ready to merged ...; checks 1 in 0.4 s; kept results 2; turns on the main branch 0; ...
    measure: the list: work ...; checks 2 in 0.8 s; kept results 4; turns on the main branch 0; ...

The documents. `docs/contract.md`: "The answers of a local run" (step 5), "The verdict of a local run" (step 2 and
step 6), and the measure of "The list of a local run" (version 0.5.19), and a part "The kept result of the check
commands of a local run" after "The verdict of a local run" with the place, the form, the key, the use, the printed
line, the field `check_sources`, and that a failed result is never used again. `docs/decisions.md`: one row B34 in the
group B. `docs/product.md`: one sentence. The docstring of `charter_local.py`: the kept result in short.

## The files to change

- `charter/scripts/charter_local.py`: the kept result (`tree_commit`, `KeptRun`, `kept_result`, `kept_lines`),
  `checks` and `check_results` with the step and the keep, `answer_once` and `AnswerRecord` (the use and
  `check_sources`), `verdict` (the use and `check_sources`), `corrected`, `steps`, `main_turn`, `merge_change`, and
  `verdict_group` (the name of their step), the measure (`Measure.step`, `Measure.group`, `Measure.write`,
  `Measure.show`, the messages `measure_issue` and `measure_list`), and the docstring.
- `docs/contract.md`, `docs/decisions.md`, `docs/product.md`.
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`: version 0.5.19.
- `tests/test_measure_of_a_list_of_a_local_run.py`: the regular expressions of the lines `measure: #N: ...` and
  `measure: the list: ...` take the new words `kept results <n>` in a group that captures nothing, so each expected
  value of its tests stays.
- `tests/test_local_verdict.py`: `Decision.test_the_local_verdict_takes_the_decision_of_today` compares the evidence
  record with the record of the code host apart from the fields of the local run; the new field `check_sources` joins
  that set. No expected value changes.
- `tests/test_kept_result_of_the_check_commands_of_a_local_run.py`: new, checks 1 to 10.
- `tests/product.py`: the scenario "the kept result of the check commands of a local run" (issue 47, after the scenario
  "the verdict of a local run"); and in the scenario "the measure of a list of a local run", the check of the file
  that wanted two runs of the check commands for each issue (the run, and the answer or the verdict on the same head
  commit) now wants one run at least, and two with the kept results: the one test that expected a run of the check
  commands at one of the two places.

## The tests to add

`tests/test_kept_result_of_the_check_commands_of_a_local_run.py`, with the stand-in tools of
`tests/test_local_answer.py`, `tests/test_local_verdict.py`, and `tests/test_lines_of_a_local_run.py`: a fake `gh`, a
fake `docker`, and a fake check that writes one line into a file for each run, so a test counts the runs.

1. `Use.test_the_answer_and_the_verdict_use_the_result_of_the_head_commit`.
2. `Use.test_a_new_commit_runs_the_commands_and_the_verdict_uses_its_result`.
3. `Use.test_a_failed_result_is_never_used_again`.
4. `Key.test_another_list_or_isolation_or_a_bad_file_runs_the_commands`; also an untracked file in the work tree
   when the check commands of the run step start (`checks`, after the start, which refuses a work tree with changes):
   the commands run, and no file `check-results/<commit>.json` is written.
5. `Place.test_the_result_is_kept_in_the_folder_of_the_person`.
6. `New.test_the_merge_of_the_main_branch_runs_the_commands`.
7. `Records.test_the_records_say_if_each_command_ran_or_was_kept`.
8. `Copies.test_the_kept_result_holds_across_copies`.
9. `Measure.test_the_measure_counts_runs_and_kept_results_apart`.
10. `Texts.test_the_version_and_the_documents`.

Check 11 is the whole suite; check 12 the two quality commands; check 13 the product test with its new scenario;
check 14 is manual, for the leader.
