# Plan: the merge line gives a change request with a conflict or a failed check back to a build line, and the issue comes back ready with no stop for a person (#305)

Intent: `intents/work-item-305.md`, checks 1 to 18.

## The design

Only with `lines.on` and `lines.merge_line` both on, in a list. With the flag of the merge line off or absent, no new
state is set, no new field is written, and no call changes.

The end of the merge part. `merge_change` marks in its `outcome` (key `back`) the three ends that go back: a conflict
of the merge of the newest main branch into the head commit, a check command that fails on the merged commit, and a
conflict that the code host reports at the pushed commit (the wait of B15). A refused push, a refused merge, a closed
change request, and a failed step are no such end. The verdict without `--part` and `--verdict --part decision` read
no such key and keep their output and their exit codes. The merge part (`--verdict --part merge`) tells the list
this end, only with both flags on in the contract of the person (`end_of_merge` reads them), by **the exit code 4**
(`BACK_TO_BUILD`) and one line `merge: back to build: <the cause>; change request:
<url>; evidence record: <path>`, in place of the line `merge: a person merges: ...`; the evidence record is the one of
today (`merge_outcome` `update failed` or `merge refused`). The cause is the cause of today: the base branch, the
commits, and the detail of the conflict, or the merge commit and the failed command. Each other end of the merge part
keeps its line and its exit code.

The list, with both flags on:

- A new state `back to build` (`BACK`) joins `STATES`. The merge line, on the exit code 4 of the step `merge`: when
  the issue went back fewer than `BACK_LIMIT` times, the issue gets `back to build` with the reason
  `verdict: merge: back to build: ...` (`reason_of` of today), its count plus one, and the screen line
  `#N: back to build: <reason>`; else it ends `waits for a person` with the reason `back to build <count + 1> times:
  <reason>`. Then the merge line takes the next ready issue at once: it does not wait for the way back.
- The limit is held in **a constant of the program**, `BACK_LIMIT = 2` in `charter/scripts/charter_local.py`; no
  field of the contract, no change of the schema, of `charter.toml`, or of the template of the contract of a person.
- The count: the field `times_back` of an issue of `queue.json` (`BACK_FIELD`), written only when it is 1 or more.
  `Queue.set` keeps it through each change of state, as it keeps `kept`; `Queue.open` reads it for the continue; a
  `queue.json` with no such field reads as today, with the count 0.
- The way back runs as the steps of a list of today, each a step of its own with its file under `outputs/`, its two
  lines on the screen, the stop, the Ctrl-C, the SIGTERM, and its file of entries of the measure: the step `review`
  (new in `STEP_FLAGS`, `--review`, with `--skill` as the step `answer`), which does the test of the main branch with
  its one turn of the agent, the push with no force, and the review of the new head commit; then the step `answer` of
  today, which answers the findings up to the limit of rounds and else ends at once; then the step `verdict`, the
  decision with no merge. So the states of the way back are `back to build`, `at review`, `at answer`, and `at
  verdict`. `work_issue` maps `back to build` to the step `review`; a review that ends with 0 gives `at answer`; each
  other end of the review (3, the turn on the main branch did not resolve, with its line `merge: a person merges:
  ...`; 1) waits for a person with its reason, as today. A decision that ends with 0 gives `ready` with a new
  `ready_at` (the state of before was not `ready`), so the issue is at the end of the order of the merge line.
- The order: `Queue.startable` puts first each issue on the way back, `back to build` or at a step with a count of 1
  or more, in the order of the list, then the others in the order of the list. So a free build line takes an issue
  `back to build` before an issue that is not started. An issue `back to build` has no need to wait for: `waits_for`
  holds back only an issue `not started`, and a need is closed only when its issue is `merged`, as today.
- The end: an issue `back to build` or at a step can start, so `Queue.close` does not end the list while one is there,
  and a list with fewer build lines than its number gets one for it (`needs_line`). The exit codes are the ones of
  today: 0 each issue merged, 3 an issue waits for a person, 1 a stop.
- The summary names `#N: back to build: <reason>`. The continue: `route` does not touch an issue `back to build` or at
  `review`; a build line takes it with its count kept.
- The measure: with the flag of the merge line, `ready` is set only at the first decision that ends with 0 (the moment
  the issue first became ready), and `merged` stays the merge of the step `merge` that ended with 0. Each step of the
  way back is one more step with its line, and its turn on the main branch counts in `main_turns` through its entries,
  as the turn of a review counts today. Each issue holds `times_back` in the measure, and the line `measure: #N: ...`
  ends with `; times back <n>`, only with the flag of the merge line.

## The files to change

- `charter/scripts/charter_local.py`: `BACK_TO_BUILD`, the message `back`, the key `back` of the outcome in
  `merge_change`, `end_of_merge` (its `part`), `merge_part`; `STEP_REVIEW` in `STEP_FLAGS`, `BACK`, `BACK_FIELD`,
  `BACK_LIMIT`, `STATES`, the messages `queue_line_back` and `back_limit`, and `measure_back`; `Measure.step`
  (`ready` once), `Measure.write` and `Measure.show` (`times_back`); `Queue.startable` (the order), `Queue.set`,
  `Queue.open`, `Queue.summary`, `Queue.back`; `run_step` (the skill of the step `review`); `work_issue`
  (`back to build` and the step `review`); `merge_issue` (the exit code 4 and the limit); `work_line` (a line that
  ends its work on an issue drops it from `Lines.held`, so an issue that comes back can be taken again);
  `Lines.ending`, `Lines.pause`, and `work_lines` (the program of the list waits on an event that a line sets at its
  end, not on a join of the thread: a SIGTERM or a Ctrl-C that stopped a join left a line with a running step as
  ended, and with one build line the list ended while the step of the way back still ran); `main` (the help of
  `--part`); the docstring (the help).
- `docs/contract.md`: "The merge line" of "The list of a local run", a part on the way back (version 0.5.17), point 5
  changed, the point 11 on the measure before that part; the part of the two parts of the verdict names the exit code 4
  of the merge part, with both flags on.
- `docs/decisions.md`: one row B32 in the group B.
- `docs/product.md`: the way back of the merge line.
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`: version 0.5.17.
- `tests/test_merge_line_of_a_local_run.py`: in `Merge.test_a_merge_that_cannot_be_done_waits_for_a_person`, the real
  merge part with a conflict and with a failed check ends with the exit code 4 and the line `merge: back to build:`
  with the cause of the verdict of today; its case of a refusal and its cases of a list keep their result. Its check
  of the version takes 0.5.16 or a later version.
- `tests/test_way_back_of_the_merge_line_of_a_local_run.py`: new, checks 1 to 14.
- `tests/product.py`: the scenario "the way back of the merge line of a local run", after "the merge line of a local
  run"; the fake `gh` of the list, with `FAKE_MOVE_MAIN` set, at its first merge waits until another issue is `ready`
  in `queue.json` and then pushes to the main branch of the origin a commit that conflicts with the change of each
  run; without that variable it does what it does today.

## The tests to add

`tests/test_way_back_of_the_merge_line_of_a_local_run.py`, with the fake step, fake `gh`, and fake `docker` of
`tests/test_merge_line_of_a_local_run.py` and `tests/test_lines_of_a_local_run.py`; the fake step knows the step
`review` (a stand-in of the turn on the main branch: it writes a turn entry of the measure, `kind` `main branch`),
and its plan gives a step a list of cases, one for each call, so the merge of an issue ends with 4 at its first call
and with 0 at its second. The real parts of the verdict run in the world of `tests/test_local_verdict.py`.

1. `Back.test_a_conflict_goes_back_to_a_build_line_and_comes_back_ready`.
2. `Back.test_a_failed_check_goes_back_to_a_build_line_and_comes_back_ready`.
3. `Back.test_the_merge_line_goes_on_while_a_build_line_works_on_the_way_back`.
4. `Order.test_a_free_build_line_takes_an_issue_back_to_build_first`.
5. `Order.test_the_way_back_answers_findings_and_waits_as_today`.
6. `Limit.test_the_third_time_waits_for_a_person_with_the_count`.
7. `Limit.test_a_refusal_of_the_code_host_waits_as_today` (the real merge part for a refused push, a closed change
   request, and a refused merge of a rule of the branch; and a list with the exit code 1 of the merge).
8. `Stop.test_the_continue_gives_an_issue_back_to_build_to_a_build_line` (the stop file, a SIGTERM, and a SIGINT).
9. `Stop.test_a_queue_with_no_count_reads_as_today`.
10. `End.test_the_list_ends_after_the_way_back_and_a_need_waits_for_the_merge`.
11. `Measure.test_the_measure_counts_the_way_back`.
12. `Alone.test_the_verdict_outside_a_list_works_as_today`.
13. `Off.test_with_the_flag_off_nothing_goes_back`.
14. `Texts.test_the_version_and_the_documents`.

Check 15 is the whole suite; check 16 the two quality commands; check 17 the product test with its new scenario;
check 18 is manual, for the leader.
