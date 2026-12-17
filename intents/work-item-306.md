# Intent: the merge line checks each change request that is ready at the same time as one group, with one run of the check commands, and merges the group

Work item: #306. Approval: the merge of the change request that carries this file and its code.

## Goal

The merge line checks each change request that is ready at the same time as one group, with one run of the check
commands, and merges the group.

## In scope

- The reason, from the issue: with one merge at a time, each ready change request takes the newest main branch and
  runs the check commands on its own. In one round of 56 issues of a real repo, one run of the check commands took
  about 6.7 minutes, and the check commands took 46 percent of a cycle with no stop. While the merge line works on one
  change request, others become ready, and their runs follow each other. One run on the ready change requests together
  gives the same proof: the files that the main branch holds after their merges passed the check commands.
- Only with `lines.on` and `lines.merge_line` both on, in a list (`charter-local --queue`). No new field of a contract
  and no new flag: the group is a part of the merge line of work-item-304 and of the way back of work-item-305. With
  `lines.merge_line` off or absent, or with `lines.on` off, each command of `charter-local` does what it does today,
  with the same calls of `git`, of `gh`, and of the isolation, and each test that exists passes with no change of its
  expected result. A command outside a list, `charter-local --verdict` among them, works as today.
- The group. When the merge line is free, it takes each issue that is `ready` at that moment as one group, in the
  order in which they became ready (the field `ready_at` of `queue.json`). It does not wait for more, and a group has
  no fixed size. Each issue of the group is `at merge`, and `queue.json` names its group in a field that the plan
  names. A group of one is the merge of work-item-304 and work-item-305: the same step `merge`, the same calls of
  `git`, of `gh`, and of the isolation, and the same ends.
- The test of the group, for a group of two or more, in the copy of the merge line: the newest main branch, and the
  head commit of each change request of the group merged into it, one after the other, in the order of the group. A
  change request whose head commit is not the commit of its newest evidence record that handed it to the merge line
  leaves the group with the end of today for that case, and the test goes on with the others. Each check command of
  the contract runs one time on the result, in the isolation of the contract, as the merge part runs it today. The
  test pushes no commit: the commit of the test stays in the copy of the merge line.
- The step of the group: the way the merge line asks for the test and the merges of a group (an option of
  `charter-local --verdict --part merge` that names more than one issue, or another way), its lines, and its exit
  codes are named in the plan. As the merge part today, it starts no agent, and its environment holds no token of
  Claude.
- The merges of a group whose merges into the test are each clean and whose check commands each pass: the merge line
  merges each change request of the group on the code host, in the order of the group, with
  `gh pr merge --merge --match-head-commit` of its head commit, after the wait until the code host can merge it (row
  B15 of `docs/decisions.md`). It runs no further check command for these merges while the main branch of the code
  host is still the base of the test, or moved only by the earlier merges of the group. When the main branch moved by
  a merge that is not of the group, the change requests of the group that are not merged yet are tested again as a
  group. The way the merge line reads the main branch of the code host before each merge is named in the plan. Each
  merge that succeeds gives `merged`.
- A refusal of the code host because the branch of a change request is not up to date: the merge line merges the rest
  of the group, that change request among them, one at a time, by the merge part of work-item-304 and work-item-305,
  and the screen and the output of the group say so with one line, in the form that the plan names. Each other refusal
  of the code host ends that issue as `waits for a person` with its reason, as today.
- A conflict in the test: the change request whose merge into the test has a conflict leaves the group and goes
  `back to build`, by the way back of work-item-305, with its count `times_back` and its limit of two times; the test
  goes on with the others of the group, from the main branch and the earlier change requests of the group with no
  conflict.
- A check command that fails on the test of the group: the merge line tests each change request of the group alone,
  in the order of the group, by the merge part of work-item-304 and work-item-305 (the newest main branch into the
  head commit, the check commands, the push with no force, and the merge); it merges each one that passes, and gives
  each one whose conflict or failed check ends with the exit code of the way back to a build line, as work-item-305
  does.
- The evidence record: the evidence record of each change request that a group merges, in `evidence/` of the folder of
  the person, names the group (its issues in its order), the commit of the test, its base on the main branch, and the
  result of each check command on the test, in fields that the plan names; the outcome of its merge as today.
- The output: the output of the test of a group and of its merges goes into one file of `outputs/` of the folder of
  the person whose name names each issue of the group, for example `outputs/<stamp>-group-<N>-<M>-merge.log`; the form
  is named in the plan. The screen shows one line at the start of the test of a group and one at its end, each with
  the issues of the group and the path of the file, then the end of each issue as today (`#N: merged`,
  `#N: back to build: ...`, `#N: waits for a person: ...`).
- The measure (work-item-303): the runs of the check commands of a list count one run for the test of a group, not one
  for each issue of the group; the plan names where that run is counted. The measure names each group of the list with
  its issues and its size, in the file of the measure and in a line of the measure after the summary, in the form
  that the plan names. `merged` of each issue is the end of its own merge command that succeeded, and `ready` stays
  the moment it first became ready.
- The stop, a Ctrl-C, and a SIGTERM end the test of a group and its merges as the step of the merge line today. An
  issue of the group that the code host merged before the stop is `merged`; each other issue of the group stays
  `at merge`, and the continue (the same command) gives it to the merge line again, with the rule of today for a head
  commit that is not the commit of its evidence record, and the merge line tests the group again, with the issues
  that are `ready` at that moment.
- The documents: `docs/contract.md`, in "The merge line" of "The list of a local run", describes the group (the issues
  ready at the moment the merge line is free, the order, no wait and no fixed size, a group of one as before), the
  test, the proof that its one run of the check commands gives and its limits (the code host makes its own merge
  commits, and the proof holds for the files of the main branch only while the main branch moves only by the merges of
  the group; a refusal because a branch is not up to date falls back to one at a time), the merges, the fall back to
  one at a time, the conflict and the failed check, the evidence record, the output, the measure, the stop and the
  continue, and that with the flag off nothing changes, with the new version; the part of the two parts of the verdict
  names the step of the group. The help of `charter-local` (the docstring of `charter/scripts/charter_local.py`) names
  the group in short. `docs/decisions.md` holds one row in the group B with the choice (the merge line tests the
  change requests that are ready at the same moment as one group with one run of the check commands, and merges each
  of them as its own merge on the code host) with its reason (one run took about 6.7 minutes, and the check commands
  took 46 percent of a cycle in one round of 56 issues), its proof, and its limits. `docs/product.md` says that the
  merge line tests the change requests that are ready at the same time as one group, with one run of the check
  commands.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.17, and "The merge line" names that version for the group.
- A new test file `tests/test_group_of_the_merge_line_of_a_local_run.py`, with the stand-in tools of
  `tests/test_merge_line_of_a_local_run.py`, `tests/test_way_back_of_the_merge_line_of_a_local_run.py`, and
  `tests/test_local_verdict.py` (the fake step program, fake `gh`, and fake `docker`); and a new scenario of the
  product test `tests/product.py`, "the group of the merge line of a local run".

## Out of scope

- A wait to fill a group, and a fixed size of a group.
- A merge of a group as one commit: each change request merges as its own merge on the code host.
- Two tests at the same time, and more than one merge line.
- A review of the group as a whole: the check commands are the proof, as today for two change requests that merge one
  after the other.
- The group with the flag of the merge line off, and for a command outside a list.
- The run on the code host, and its workflows.
- A change of the template of the contract of a person, `charter/templates/person.toml`, and a new field of a contract.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests of a list that runs wait for files that the
stand-in steps write, not for a time, so that they do not fail under load.

## Automatic checks

1. With both flags on, a list where two issues or more become ready while the merge line works on another: when the
   merge line is free, it takes them as one group in the order of `ready_at`; an issue that becomes ready after that
   moment is not in that group and goes into the next one.
   test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Group.test_the_issues_ready_at_the_same_time_are_one_group_in_the_order_of_ready`
2. With both flags on, a group of one gives the calls of the fake `gh`, of `git`, and of the fake `docker` of the merge
   part of today, and its ends.
   test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Group.test_a_group_of_one_is_the_merge_of_today`
3. With both flags on, a group of three with clean merges and passing checks: the test merges the three head commits
   into the newest main branch in the order of the group, each check command runs one time on the result, no commit is
   pushed, and the fake `gh` merges the three in that order, each with `--match-head-commit` of its head commit, with
   no further check command; each issue ends `merged`.
   test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Merge.test_a_group_runs_the_checks_once_and_merges_each_in_order`
4. With both flags on, a main branch of the fake code host that a merge not of the group moved between two merges of
   the group: the change requests that are not merged yet are tested again, and then merged.
   test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Merge.test_a_main_branch_moved_from_outside_the_group_tests_again`
5. With both flags on, a fake `gh` that refuses the merge of the second change request of a group because its branch
   is not up to date: the rest of the group merges one at a time by the merge part of today, and the output and the
   screen hold the one line that says so.
   test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Refusal.test_a_branch_not_up_to_date_merges_the_rest_one_at_a_time`
6. With both flags on, a group of three whose second change request has a conflict in the test: that issue goes
   `back to build` with its reason and `times_back` 1, and the first and third are tested together and merged.
   test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Conflict.test_a_conflict_leaves_the_group_and_goes_back_to_build`
   With both flags on, a group of three whose second change request has a new head commit after its evidence record
   that handed it to the merge line: that issue leaves the group with the end of today for that case, and the first
   and third are tested together and merged.
   test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Conflict.test_a_new_head_commit_leaves_the_group_and_the_others_merge`
7. With both flags on, a group of three whose test fails a check command because of one change request: each change
   request is tested alone in the order of the group, the two that pass are merged, and the one that fails goes
   `back to build` with the reason that names the command.
   test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Failure.test_a_failed_check_tests_each_alone_and_merges_each_that_passes`
8. With both flags on, the evidence record of each change request that a group merged names the issues of the group in
   its order, the commit of the test, and the result of each check command on it.
   test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Evidence.test_the_evidence_record_names_the_group_the_test_and_the_checks`
9. With both flags on, the output of the test of a group is one file of `outputs/` whose name names each issue of the
   group, and the screen holds one line at its start and one at its end.
   test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Output.test_the_output_of_a_group_is_one_file_that_names_its_issues`
10. With both flags on, the file of the measure counts one run of the check commands for the test of a group of
    three, names the group with its issues and its size 3, and holds for each issue `merged` at the end of its own
    merge after `ready`; the line of the measure after the summary names the size of each group.
    test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Measure.test_the_measure_counts_one_run_for_a_group_and_names_its_size`
11. With both flags on, a list stopped with `queue.stop` during the test of a group, and after the first merge of a
    group: the merged issue is `merged`, the others stay `at merge`; the continue with the same command tests the rest
    of the group again and merges it; the same with a SIGTERM and with a SIGINT.
    test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Stop.test_a_group_that_a_stop_ended_is_tested_again`
12. With `lines.on` true and `lines.merge_line` false or absent, and with `lines.on` off and `lines.merge_line` true:
    a list of three issues that become ready at the same time gives the output, the calls of the fake `gh`, and
    `queue.json` of today, with no group.
    test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Off.test_with_the_flag_off_there_is_no_group`
13. Both manifests name the same version after 0.5.17; "The merge line" of `docs/contract.md` names the group, its
    proof, its limits, and that version; `docs/decisions.md` holds one row in the group B on the group of the merge
    line; the help of `charter-local` names the group; `docs/product.md` names the group of the merge line.
    test: `tests/test_group_of_the_merge_line_of_a_local_run.py::Texts.test_the_version_and_the_documents`
14. The existing tests still pass, among them the tests of the list, the lines, the merge line, the way back, the
    needs, the copies, the kept work, the measure, the main branch, and the verdict of a local run; no expected result
    changes, except that a check of a version that names 0.5.17 alone may take that version or a later one, and that a
    test of work-item-304 or work-item-305 where two issues or more are ready at the same moment while the merge line
    works may expect their group in place of their merges one at a time; the change request names each such test.
    command: `python3 tests/suite.py`
15. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
    patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
16. The product test passes. Its new scenario "the group of the merge line of a local run" shows the change: with the
    clone, the bare origin, and the folder of the scenario "a local run", a contract of the person with
    `[lines] on = true` and `merge_line = true`, and the fake `gh` and fake `docker` of the scenario "the merge line of
    a local run", a list of three issues on three build lines where two issues become ready while the merge line works
    on the first: the two are tested as one group with one run of the check commands, each issue is `merged`, the
    merges of the fake `gh` came one at a time from the merge line in the order of `ready`, one file of `outputs/` names
    both issues of the group, the measure names a group of size 2, no folder under `copies/` stays, and the clone stays
    on `main` with no change. The scenarios "the merge line of a local run", "the way back of the merge line of a local
    run", "the lines of a local run", and "the measure of a list of a local run" still pass.
    command: `python3 tests/product.py`

## Manual checks

17. On a test repo of a person, with `[lines] on = true` and `merge_line = true`, a list of some issues on three build
    lines or more: the merge line tests the change requests that became ready while it worked as one group, the code
    host shows each of them as its own merge, one after the other, and the file of the measure names each group with
    its size and counts one run of the check commands for it; the leader compares the time of the check commands with
    the measure of the same list of work-item-305. who: the leader, on a computer with the isolation of the contract of
    the person. Not automatic: the check needs a real code host, a network, a model, and the sandbox runtime or a
    container engine, which a run of an agent does not have.
