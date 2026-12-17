# Plan: the merge line checks each change request that is ready at the same time as one group, with one run of the check commands, and merges the group (#306)

Intent: `intents/work-item-306.md`, checks 1 to 17.

## The design

Only with `lines.on` and `lines.merge_line` both on, in a list. With the flag of the merge line off or absent, the
merge line does not exist, no group is formed, no new field is written, and no call changes.

The group. When the merge line is free, `Queue.next_group` takes each issue that is `ready` at that moment, in the
order of `ready_at` (then the order of the list), and sets each `at merge` with the line `merge`. For a group of two or
more, each issue of the group names the group in the new field **`group`** of `queue.json` (the numbers in the order of
the group), only while it is `at merge` in that group. A group of one has no such field and runs the step `merge` of
today, `merge_issue`, with no change. The merge line no longer polls alone: `Queue.set` sets an event when an issue
becomes `ready`, and the merge line waits on it, at most the poll of the stop, so a merge line that is free takes a
ready issue at once.

The step of the group: **`charter-local --contract FILE --root COPY --verdict --part merge --group N N [N ...]`**, the
numbers in the order of the group, two or more, no number twice; `--group` needs `--verdict --part merge` and is
refused with `--issue`, `--queue`, `--add`, and `--stop`. As the merge part, it starts no agent and its environment
holds no token of Claude. In the copy of the merge line (`verdict_group`):

1. The start of the merge part for the first issue (no token), and for each issue: its open change request, its head
   commit, the fetched `run/<N>` that is that head commit, and its newest evidence record that handed that head commit
   to the merge line. An issue that fails one of these leaves the group with the end of today for that case, its line
   `#N: reason: ...` (the list gives `waits for a person` with `verdict: reason: ...`). An issue whose base branch is
   not the base of the first issue of the group leaves it with `#N: alone: ...`.
2. The test: the base branch fetched (its tip is the base of the test); the copy detached at the tip; the head commit
   of each change request merged into it, `git merge --no-ff` with the identity of the clone, one after the other, in
   the order of the group. A merge with a conflict is aborted: that change request leaves the group with the end of the
   merge part for a conflict (`update failed`, an evidence record, the line `#N: merge: back to build: <the cause>; ...`,
   the line `#N: merge: a person merges: ...` with the flags off), and the test goes on with the others. Each check
   command of `checks.quality` runs one time on the result, in the isolation of the contract (`check_results`); each
   line of its output goes to the output of the step with the prefix `check | ` (`GROUP_CHECK_PREFIX`), so the output
   of the code of a change request gives no line `#N: <end>` and no line of the screen. No
   commit is pushed: the commit of the test stays in the copy, and the copy goes back to where it was at the end.
3. A failed check: one line `group: the test <commit> of #N ... fails the check <command>: each change request is
   tested alone`, and one line `#N: alone: ...` for each change request of the test; the list runs the merge part of
   today for each one, in the order of the group (`merge_issue`): it merges each one that passes and gives each one
   that ends with the exit code 4 back to a build line.
4. The merges, after the checks pass: for each change request in the order of the group, the main branch of the code
   host read again with `git fetch origin <base>` (`fetched`), then the wait of B15 (`wait_mergeable` at the head
   commit), then `gh pr merge <N> --merge --match-head-commit <head>`. The main branch is still the base of the test
   when its tip is the base, or when each commit on its first parent line since the base is a merge commit whose second
   parent is the head commit of an earlier merged change request of the group (`moved_by_group`). Else one line
   `group: the main branch <base> moved to <tip> by a merge that is not of the group: the test runs again for #N ...`,
   and the change requests that are not merged yet are tested again as a group (back to 2). A merge that succeeds
   writes the merge entry of the measure with its issue, a new evidence record with `merged`, and the line `#N: merge:
   merged at <head>; ...`.
5. A refusal of the code host whose text says that the branch is not up to date (`not up to date`, `out of date`, or
   `out-of-date`, in any case, the constant `NOT_UP_TO_DATE`): one line `merge line: the code host refused the merge of
   #N: its branch is not up to date: the rest of the group merges one at a time: #N #M`, and one line `#N: alone: ...`
   for each of the rest; the list merges each one by the merge part of today and shows that one line on the screen. Each
   other refusal: `merge refused`, an evidence record, the line `#N: merge: a person merges: ...`, and the change
   requests after it are tested again as a group, since the test held that change request. A conflict that the code
   host reports at the wait goes back as the merge part does today.
6. The exit code: 0 when the step gave each issue of the group its line; 1 a failed step (the issues with no line go
   to the merge part alone); 2 cannot run.

The evidence record of each change request that the group step ends (merged, back, or waits) holds, besides the fields
of today, `group` (the issues in the order of the group), `group_commit` (the commit of the test), `group_base` (the
tip of the main branch that the test started from), and `group_checks` (each check command with `pass` or `fail`). A
change request that goes to the merge part alone gets no evidence record from the group step, so its newest one still
hands it to the merge line.

The list (`merge_group`): the step of the group in the copy of the merge line, its output in one file
`outputs/<stamp>-group-<N>-<M>...-merge.log`, the screen lines `merge line: the group #N #M: the test starts: <path>`
and `merge line: the group #N #M: the test ends with the exit code <code>: <path>`; then for each issue of the group,
in its order, its end from its line: `#N: merged`, `#N: back to build: ...` (the count and the limit of `Queue.back`),
`#N: waits for a person: verdict: ...`; then each issue `alone` or with no line, by `merge_issue` in the order of the
group. The stop, a Ctrl-C, and a SIGTERM end the step of the group: an issue whose merge line is in its output is
`merged`; each other issue stays `at merge`, and the continue gives it to the merge line again by `Queue.route` of
today, which forms a new group.

The measure: the step of the group is no step of an issue; it is one entry of the new list `groups` of the file of the
measure: `issues`, `size`, `line` (`merge`), `part`, `start`, `end`, `code`, `stopped`, `entries`, `checks`, and
`check_seconds`, from its own file of entries `measures/<name>/<stamp>-group-<N>-<M>-merge.jsonl`. So the runs of the
check commands of the test count one time, in the group. `merged` of an issue of the group is the end of its own merge
command, the merge entry with its `issue`. The file holds `checks` and `check_seconds` of the list, the sum over the
issues and the groups; the line `measure: the list: ...` counts the groups too; with a group of two or more, one line
`measure: groups: #10 #11 #12 (size 3); #14 #15 (size 2)` after the line `measure: the list: ...`.

The constants and messages live in the configuration part of `charter/scripts/charter_local.py`: `GROUP_FIELD`,
`GROUP_NAME`, `GROUP_ENTRIES_NAME`, `ALONE_PREFIX`, `GROUP_END`, `GROUP_CHECK_PREFIX`, `NOT_UP_TO_DATE`, `GROUP_RECORD_*`, and the messages
of the lines above.

## The files to change

- `charter/scripts/charter_local.py`: the group step (`verdict_group`, `group_member`, `group_test`, `moved_by_group`),
  `end_of_merge` (a prefix of its lines), `main` (`--group`), the list (`Queue.next_group`, `Queue.set` with the field
  `group` and the event of a ready issue, `merge_line`, `merge_group`, `group_ends`, `run_step` and `output_of` and
  `end_step` for a group), the measure (`Measure.entries`, `Measure.group`, `Measure.write`, `Measure.show`,
  `Queue.measured_group`), and the docstring (the help).
- `docs/contract.md`: "The merge line" of "The list of a local run", a part on the group (version 0.5.18); the part of
  the two parts of the verdict names the step of the group.
- `docs/decisions.md`: one row B33 in the group B.
- `docs/product.md`: the group of the merge line.
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`: version 0.5.18.
- `tests/test_merge_line_of_a_local_run.py`: its fake step knows the step of the group (`--group`, the new text
  `FAKE_GROUP_STEP`): it merges each issue with the fake `gh` in the order of the group and prints the line of each,
  and gives the rest of the group to the merge part alone from the first issue with a case of its own, so a test where
  two issues become ready at the same moment still merges each one with its head commit. The tests where two issues
  are ready at the same moment while the merge line works: `Handover.test_build_lines_hand_over_at_ready_and_the_merge_line_merges_one_at_a_time`
  and `Merge.test_the_merge_line_starts_no_agent_and_gets_no_token` take the step of the group as a step of the merge
  line; `Output.test_each_merge_has_its_file_and_two_lines` and
  `Measure.test_ready_and_merged_are_recorded_at_their_true_moments` hold the second issue until the merge of the
  first started, so each merge is alone, as the test expects.
- `tests/test_way_back_of_the_merge_line_of_a_local_run.py`: its helper `of` (the steps of one issue) counts the step
  of a group that holds the issue as its step `merge`, unless the merge part of the issue alone follows it; no expected
  result changes.
- `tests/test_group_of_the_merge_line_of_a_local_run.py`: new, checks 1 to 13.
- `tests/product.py`: the scenario "the group of the merge line of a local run"; the fake `gh` of a list answers
  `gh pr view N --json headRefOid,mergeable` (the wait of B15 before each merge of a group) and, with
  `FAKE_WAIT_READY`, holds its first merge until that many other issues are ready; the check "the start and the end of
  each merge" of the scenario "the merge line of a local run" takes the two lines of a group for the issues of a group.

## The tests to add

`tests/test_group_of_the_merge_line_of_a_local_run.py`, with the fake step, fake `gh`, and fake `docker` of
`tests/test_merge_line_of_a_local_run.py` and `tests/test_way_back_of_the_merge_line_of_a_local_run.py` for the
list, and, for the real step of the group, a world of its own after `tests/test_local_verdict.py`: a bare origin with
`run/<N>` of several issues, the folder of a person with both flags on and the tier of the agent, evidence records that
hand each head commit to the merge line, a fake `gh` that answers `pr view` for each branch and merges on the bare
origin as the code host does (a merge commit of the head commit into `main`), and can push a commit of another change
to `main` at a merge or refuse a merge as not up to date, and the fake `docker` of the verdict.

1. `Group.test_the_issues_ready_at_the_same_time_are_one_group_in_the_order_of_ready`.
2. `Group.test_a_group_of_one_is_the_merge_of_today`.
3. `Merge.test_a_group_runs_the_checks_once_and_merges_each_in_order`; and
   `Channel.test_the_output_of_a_check_gives_no_end_and_no_screen_line`: a failed check prints `#11: merge: merged at
   ...` and a line `merge line: ...`; the line in the output of the step has the prefix `check | `, gives #11 no end,
   and shows nothing on the screen.
4. `Merge.test_a_main_branch_moved_from_outside_the_group_tests_again`.
5. `Refusal.test_a_branch_not_up_to_date_merges_the_rest_one_at_a_time`.
6. `Conflict.test_a_conflict_leaves_the_group_and_goes_back_to_build`; and
   `Conflict.test_a_new_head_commit_leaves_the_group_and_the_others_merge`: in a group of three, `run/11` gets a new
   head commit after its evidence record; #11 waits for a person with the reason of the merge part of today, and #10
   and #12 are tested together and merged.
7. `Failure.test_a_failed_check_tests_each_alone_and_merges_each_that_passes`.
8. `Evidence.test_the_evidence_record_names_the_group_the_test_and_the_checks`.
9. `Output.test_the_output_of_a_group_is_one_file_that_names_its_issues`.
10. `Measure.test_the_measure_counts_one_run_for_a_group_and_names_its_size`.
11. `Stop.test_a_group_that_a_stop_ended_is_tested_again`.
12. `Off.test_with_the_flag_off_there_is_no_group`.
13. `Texts.test_the_version_and_the_documents`.

Check 14 is the whole suite; check 15 the two quality commands; check 16 the product test with its new scenario;
check 17 is manual, for the leader.
