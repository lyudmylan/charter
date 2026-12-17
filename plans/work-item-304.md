# Plan: with the flag of the merge line on, a build line gives a ready change request to one merge line and takes the next issue, and the merge line merges one change request at a time (#304)

Intent: `intents/work-item-304.md`, checks 1 to 20.

## The design

The flag. `lines.merge_line`, kind `flag`, in `charter/schema/contract.toml`; `merge_line_on(contract)` in
`charter/scripts/charter_local.py` reads it as `lines_on` reads `lines.on`: true only for `true`, a value that is not
a flag is refused with a line that names the field. `run_list` reads it only when `lines.on` is true, so with the flag
of the lines off no command reads it. The number of build lines stays `--lines`, else `lines.count`, else 3; the
merge line is one more line.

The two parts of the verdict. A new option of `charter-local --verdict`, `--part {decision,merge}`; without it the
verdict is the verdict of today, one step that decides and merges.

- `--verdict --part decision`: the verdict of today up to its merge part: the check commands on the head commit, the
  facts, the gates, `gate_verdict`, and the evidence record. When the record says that the verdict merges, it does not
  merge: the evidence record holds `merge_outcome` `handed to the merge line`, the line `verdict: ready: the merge
  line merges <url> at <head>; evidence record: <path>`, and the exit code 0. Each other result is the one of today,
  with its lines and its exit code (3 or 1).
- `--verdict --part merge`: the start of the verdict (no token, no agent), the change request and its head commit,
  then the newest evidence record of the issue in `evidence/`: it must be `handed to the merge line` with the head
  commit of the change request, else one line `reason: ...` and the exit code 1. Then `merge_change` of today (the
  newest main branch merged into the head commit when it moved, each check command on that commit, the push with no
  force, the wait of row B15, `gh pr merge --merge --match-head-commit`), a new evidence record with the outcome of
  the merge, and the lines and exit codes of the end of the verdict of today: 0 merged, else 1 with `merge: a person
  merges: <cause>`.

The list, with both flags on (`Queue.merge_line`):

- The states `ready` and `at merge` join `STATES`; `HANDED_STATES` holds both. An issue in one of them names the
  time it became ready in its field `ready_at` of `queue.json`; the merge line keeps it.
- The steps: the step `verdict` of a build line runs `--verdict --part decision`; the step `merge` of the merge line
  runs `--verdict --part merge`. A decision that ends with 0 gives the state `ready`; each other end is the end of
  today. `work_issue` ends for a build line at `ready`, and the line takes the next issue. `startable` leaves out the
  issues in `HANDED_STATES`, so no build line takes one.
- The merge line: a thread of the program of the list, `merge_line`, with a copy of its own (`queue.json` field
  `merge_copy`, `{path, seconds}`), made with the copies of the build lines and removed with them, with the save into
  `kept/`. It takes the `ready` issue with the oldest `ready_at`, under the lock of the list, sets it `at merge`, and
  runs the step `merge` with `run_step`: its output in a file of `outputs/`, `<stamp>-issue-<N>-merge.log`, and two
  lines on the screen, `#N: merge line: the merge starts: <path>` and `#N: merge line: the merge ends with the exit
  code <code>: <path>`. Exit 0 gives `merged`; 2 stops the list as a step that cannot run; each other code gives
  `waits for a person` with the reason of the verdict of today, `verdict: <the last line merge: ...>`; then the next
  ready issue. Only that thread runs a step `merge`, one at a time. The environment of the step `merge` holds no token
  of Claude (`ccont.CLAUDE_TOKENS` removed), so no process that it starts gets one, and the step starts no agent.
- The end: `Queue.close` and `work_lines` count the merge line as busy while an issue is `ready` or `at merge`
  (`Lines.busy`), so the list ends only when no issue is open, no build line is at work, and the merge line has no
  ready issue and no work; then `lines.closed` ends the merge line. The stop, a Ctrl-C, and a SIGTERM end the step of
  the merge line as `run_step` ends the step of a build line; the issue stays `at merge`, and the summary names `#N:
  ready` and `#N: at merge`.
- With the flag of the merge line, the list always takes the path of the lines (`work_lines`), also with one build
  line, so the merge line runs beside it.
- The continue: `Queue.route` at the start of the list, for each issue in `ready` or `at merge`: with the merge line,
  `gh pr view run/<N> --json headRefOid` and the newest evidence record of the issue (`handed_record`); the same
  commit gives `ready` with its `ready_at`, no new decision; another commit gives `at verdict`, and a build line
  decides again. With the flag of the merge line off, such an issue goes `at verdict`, and the verdict of today runs.
  A list with no such issue asks nothing.
- The needs: a need is closed only when its issue is `merged`, as today (`waits_for` is not changed).
- The measure: `Measure.open` takes the flag. With it, `ready` is the end of the decision step that ended with 0, and
  `merged` is the merge entry of the step `merge` that ended with 0, else its end; the step `merge` is one more step
  of the issue, with the line `merge`. The merge line holds no line of `held`, so `idle_seconds` counts the build
  lines.
- With the flag of the merge line off or absent, no field, no state, no option, and no call changes.

## The files to change

- `charter/schema/contract.toml`: the field `lines.merge_line`.
- `charter/scripts/charter_local.py`: `FIELD_MERGE_LINE`, `merge_line_on`; `PART_DECISION`, `PART_MERGE`,
  `HANDED`, `EVIDENCE_GLOB`, the messages `handed`, `not_handed`, `merge_start`, `merge_end`; `handed_record`,
  `end_of_merge` (the end of today, shared by the verdict and its merge part), `merge_part`, `verdict` (its `part`);
  `STEP_MERGE`, `READY`, `AT_MERGE`, `HANDED_STATES`, `READY_FIELD`, `MERGE_LINE`, `PART_FLAGS`, `STATES`;
  `step_flags`; `Queue` (`merge_line`, `merge_copy`, `startable`, `set`, `open`, `write`, `handed`, `next_ready`,
  `route`, `pr_head`); `Measure` (`open`, `step`, `merge_line`); `run_step` (the flags, the environment of the step
  `merge`, its lines); `work_issue`; `Lines.busy`; `work_line`; `merge_issue`, `merge_line`; `work_lines` (the merge
  line); `run_list`; `main` (`--part`); the docstring (the help).
- `docs/contract.md`: the field table, `lines.merge_line`; "The list of a local run", a part "The merge line
  (version 0.5.16)", and the states `ready` and `at merge` in the state of the list and in the summary; "The verdict
  of a local run", the option `--part`.
- `docs/decisions.md`: one row B31 in the group B.
- `docs/product.md`: with the flag of the merge line on, the lines build and one merge line merges.
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`: version 0.5.16.
- `tests/test_merge_line_of_a_local_run.py`: new, checks 1 to 16.
- `tests/product.py`: the scenario "the merge line of a local run", after "the measure of a list of a local run"; the
  fake `gh` of the list writes each merge with its copy and its times into the file of `FAKE_MERGES` when that
  variable is set, and writes nothing more without it.

## The tests to add

`tests/test_merge_line_of_a_local_run.py`, with the fake step, fake `gh`, and fake `docker` of
`tests/test_lines_of_a_local_run.py` and `tests/test_measure_of_a_list_of_a_local_run.py`: the fake step knows
`--part decision` (it writes an evidence record `handed to the merge line` with the head commit of the fake `gh`) and
`--part merge` (it calls the fake `gh pr merge N --merge --match-head-commit <head>`, which records its start, its end,
its copy, and whether a token of Claude is in its environment, and holds when the plan says so); and the world of
`tests/test_local_verdict.py` for the real `--verdict --part decision` and `--part merge`:

1. `Field.test_the_flag_of_the_merge_line_is_a_flag_and_false_without_a_value`.
2. `Handover.test_build_lines_hand_over_at_ready_and_the_merge_line_merges_one_at_a_time`.
3. `Handover.test_a_decision_that_does_not_pass_waits_as_today`.
4. `Merge.test_the_merge_line_takes_the_newest_main_branch_in_before_the_merge` (the real parts).
5. `Merge.test_a_merge_that_cannot_be_done_waits_for_a_person` (the real merge part for a conflict, a failed check,
   and a refusal; and a list in which the merge of the first issue fails and the next one merges).
6. `Merge.test_the_merge_line_starts_no_agent_and_gets_no_token`.
7. `Needs.test_a_need_is_closed_only_when_its_issue_is_merged`.
8. `Output.test_each_merge_has_its_file_and_two_lines`.
9. `Stop.test_the_stop_ends_the_merge_line_with_the_build_lines` (the stop file, a SIGTERM, and a SIGINT, a Ctrl-C,
   to the program of the list).
10. `Stop.test_a_continue_gives_ready_issues_to_the_merge_line_again`.
11. `End.test_the_list_ends_after_the_last_merge`.
12. `Copy.test_the_copy_of_the_merge_line_goes_with_the_save_of_its_work`.
13. `Measure.test_ready_and_merged_are_recorded_at_their_true_moments`.
14. `Alone.test_a_verdict_outside_a_list_works_as_today`.
15. `Off.test_with_the_flag_off_each_line_merges_as_today`.
16. `Texts.test_the_version_and_the_documents`.

Check 17 is the whole suite; check 18 the two quality commands; check 19 the product test with its new scenario;
check 20 is manual, for the leader.
