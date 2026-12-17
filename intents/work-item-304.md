# Intent: with the flag of the merge line on, a build line gives a ready change request to one merge line and takes the next issue, and the merge line merges one change request at a time

Work item: #304. Approval: the merge of the change request that carries this file and its code.

## Goal

With the flag of the merge line on, a build line gives a ready change request to one merge line and takes the next
issue, and the merge line merges one change request at a time.

## In scope

- The reason, from the issue: today each line takes its issue through the verdict to the merge. With several lines,
  each merge moves the main branch under the other lines, two lines can come to the merge at the same moment, and a
  line waits at the last step while it could build. In one round of 56 issues of a real repo the last step took 14
  minutes (median), with no agent in it. The leader decided on 2026-12-17: the lines become build lines, and one merge
  line merges; one handover at `ready`; a flag of its own, off without a value.
- The field `lines.merge_line` of the contract of a person, kind `flag`, in `charter/schema/contract.toml` and in the
  field table of `docs/contract.md`, with the version of the core of this work item. Without a value: false. A value
  that is not a flag fails the checks, and the message names the field. With `lines.on` off or absent, no command reads
  it, as no command reads `lines.count`. The number of build lines stays `--lines`, else `lines.count`, else 3; the
  merge line is one more line and is not in that number.
- With `lines.merge_line` off or absent, each command of `charter-local` does what it does today, with the same calls of
  `git`, of `gh`, and of the isolation, and each test that exists passes with no change of its expected result.
- With `lines.on` and `lines.merge_line` both on, in a list (`charter-local --queue`):
  - A build line takes an issue through the run and the answers, as today. Then it makes the decision of the verdict
    with no merge: the check commands on the head commit, the facts, the gates, the decision `gate_verdict`, and the
    evidence record in `evidence/` of the folder of the person, as the verdict of today before its merge part. A
    change request that the verdict of today would merge gets the new state `ready` in `queue.json`. Each other result
    ends as today: `waits for a person`, with its reason. The build line then takes the next issue. The way the list
    asks a step for the decision with no merge (an option of `charter-local --verdict`, or another way) is named in
    the plan; a command `--verdict` given by a person merges as today.
  - One merge line, a part of the program of the list, with a copy of its own under `copies/`. It takes the issues in
    the state `ready` in the order in which they became ready, one at a time, with the state `at merge`. For each it
    does the merge part of the verdict of today: the newest main branch merged into the head commit when the main
    branch moved, each check command on that commit in the isolation of the contract, the push with no force, the wait
    until the code host can merge (row B15 of `docs/decisions.md`), and the merge with `--match-head-commit`. Then the
    state is `merged`.
  - Only the merge line merges, and it merges one change request at a time: no build line calls the merge of the code
    host.
  - The merge line starts no agent, and no process that it starts gets the token of Claude in its environment.
  - A merge that the merge line cannot do (a conflict with the main branch, a failed check command, a refusal of the
    code host) ends the issue as `waits for a person` with its reason, as the same end of the verdict today; the merge
    line then takes the next ready issue.
  - A need of an issue of the list counts as closed when that issue is `merged`, as today; an issue that is `ready` or
    `at merge` does not close a need.
  - The output of each merge goes into a file of its own in `outputs/` of the folder of the person, as the output of a
    step, and the screen shows one line for its start and one for its end, in the form that the plan names.
  - The stop (`charter-local --stop`, the file `queue.stop`), a Ctrl-C, and a SIGTERM end the work of the merge line
    with the steps of the build lines. The summary names an issue in the new states as `#N: ready` or `#N: at merge`.
    The continue of a list (the same command) gives an issue in the state `ready` or `at merge` to the merge line again,
    with no new decision when the head commit of its change request is the commit of its evidence record; else a build
    line makes the decision of the verdict again, as above.
  - The list ends when no issue is open, no build line is at work, and the merge line has no ready issue and no work.
  - The copy of the merge line goes with the other copies at the end of the list, at a stop, a Ctrl-C, and a SIGTERM,
    with the save of the work that is not on the code host into `kept/` (work-item-301), as for the copy of a build
    line.
  - The measure of the list (work-item-303) records `ready` at the end of the decision step of the build line that
    gave the state `ready`, and `merged` at the end of the merge command of the merge line that succeeded; the work of
    the merge line on an issue is one more step of that issue, with the line that the plan names for the merge line.
- A command outside a list, `charter-local --verdict` among them, works as today with both flags on: it decides and
  merges in one step.
- The documents: `docs/contract.md` names `lines.merge_line` in the field table with the version of the core, and in
  "The list of a local run" describes the build lines and the merge line, the handover at `ready`, the states `ready`
  and `at merge`, the order of the merge line, the end of a merge that cannot be done, the continue, the end of the
  list, the measure of `ready` and `merged` with the flag, and that with the flag off nothing changes, with the new
  version. The help of `charter-local` (the docstring of `charter/scripts/charter_local.py`) names the flag and the
  merge line in short. `docs/decisions.md` holds one row in the group B with the choice (build lines that end at
  `ready`, and one merge line of the program of the list that merges one change request at a time, under a flag of its
  own) and its reason (the move of the main branch under the other lines, two merges at the same moment, and the wait
  of a line at the last step, 14 minutes median in one round of 56 issues). `docs/product.md` says that with the flag
  of the merge line on, the lines build and one merge line merges, one change request at a time.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.15, and "The list of a local run" names that version for the merge line.
- A new test file `tests/test_merge_line_of_a_local_run.py`, with the stand-in tools of
  `tests/test_lines_of_a_local_run.py` and `tests/test_measure_of_a_list_of_a_local_run.py` (the fake step program,
  fake `gh`, and fake `docker`), and the stand-ins of `tests/test_local_verdict.py` for the verdict and its merge; and a
  new scenario of the product test `tests/product.py`, "the merge line of a local run".

## Out of scope

- A merge of more than one change request with one run of the check commands: a later work item.
- An agent turn after a conflict at the merge line: the next work item.
- More than one merge line.
- The merge line with the flag of the lines off.
- The run on the code host, and its workflows.
- A change of the template of the contract of a person, `charter/templates/person.toml`.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests of a list that runs wait for files that the
stand-in steps write, not for a time, so that they do not fail under load.

## Automatic checks

1. The field `lines.merge_line`: a contract of a person with `[lines] merge_line = true` passes the checks; a value
   that is not a flag fails them, and the message names `lines.merge_line`; a contract with no value reads as false.
   test: `tests/test_merge_line_of_a_local_run.py::Field.test_the_flag_of_the_merge_line_is_a_flag_and_false_without_a_value`
2. With both flags on and two build lines, a list of three issues whose decisions all pass: each build line ends its
   issue at `ready` with no merge call of the fake `gh` from a build line, and takes the next issue before the merge of
   the first one ended; each issue is `merged` at the end; the fake `gh` saw the merges one at a time, never two at
   the same moment, in the order in which the issues became ready, each with `--match-head-commit`.
   test: `tests/test_merge_line_of_a_local_run.py::Handover.test_build_lines_hand_over_at_ready_and_the_merge_line_merges_one_at_a_time`
3. With both flags on, an issue whose decision does not pass ends as `waits for a person` with its reason, as today,
   never reaches `ready`, and is not merged; the build line takes the next issue.
   test: `tests/test_merge_line_of_a_local_run.py::Handover.test_a_decision_that_does_not_pass_waits_as_today`
4. With both flags on and a main branch that moved after the decision: the merge line merges the newest main branch
   into the head commit, runs each check command on that commit, pushes with no force, waits until the fake `gh` says
   `MERGEABLE` at the pushed commit, and merges with `--match-head-commit` of that commit.
   test: `tests/test_merge_line_of_a_local_run.py::Merge.test_the_merge_line_takes_the_newest_main_branch_in_before_the_merge`
5. With both flags on, a merge that the merge line cannot do, one case each: a conflict with the main branch, a failed
   check command, a refusal of the fake `gh`: the issue ends as `waits for a person` with the reason of the same end
   of the verdict today, and the merge line merges the next ready issue.
   test: `tests/test_merge_line_of_a_local_run.py::Merge.test_a_merge_that_cannot_be_done_waits_for_a_person`
6. With both flags on, the merge line starts no agent: no call of the fake agent program from the merge line, and the
   environment of each process that the merge line starts holds no token of Claude.
   test: `tests/test_merge_line_of_a_local_run.py::Merge.test_the_merge_line_starts_no_agent_and_gets_no_token`
7. With both flags on, an issue that needs an issue of the list does not start while that issue is `ready` or
   `at merge`, and starts after it is `merged`.
   test: `tests/test_merge_line_of_a_local_run.py::Needs.test_a_need_is_closed_only_when_its_issue_is_merged`
8. With both flags on, each merge writes one file of its own in `outputs/`, and the screen holds one line for its
   start and one for its end for each merge.
   test: `tests/test_merge_line_of_a_local_run.py::Output.test_each_merge_has_its_file_and_two_lines`
9. With both flags on, a list stopped with `queue.stop` while the merge line works and an issue waits in `ready`: the
   work of the merge line ends, the summary names `#N: at merge` and `#N: ready`, and no folder under `copies/` stays;
   the same with a SIGTERM and with a SIGINT (a Ctrl-C) to the program of the list.
   test: `tests/test_merge_line_of_a_local_run.py::Stop.test_the_stop_ends_the_merge_line_with_the_build_lines`
10. The continue of that list with the same command: each issue in `ready` or `at merge` whose head commit is the
    commit of its evidence record goes to the merge line with no new decision step and ends `merged`; an issue whose
    head commit is another one gets a new decision of the verdict on a build line before the merge line.
    test: `tests/test_merge_line_of_a_local_run.py::Stop.test_a_continue_gives_ready_issues_to_the_merge_line_again`
11. With both flags on, the list ends only when no issue is open, no build line is at work, and the merge line has no
    ready issue and no work: the last issue to become ready is `merged` before the summary.
    test: `tests/test_merge_line_of_a_local_run.py::End.test_the_list_ends_after_the_last_merge`
12. With both flags on, the copy of the merge line is under `copies/` while the list runs and goes at its end, and a
    local branch of that copy that origin does not hold is saved into `kept/` before it goes, as for a build line.
    test: `tests/test_merge_line_of_a_local_run.py::Copy.test_the_copy_of_the_merge_line_goes_with_the_save_of_its_work`
13. With both flags on, the file of the measure holds for each merged issue `ready` at the end of its decision step and
    `merged` at the end of the merge command of the merge line, `merged` after `ready`, and the work of the merge line
    as one more step of the issue with its line.
    test: `tests/test_merge_line_of_a_local_run.py::Measure.test_ready_and_merged_are_recorded_at_their_true_moments`
14. With both flags on, `charter-local --verdict` alone, outside a list, decides and merges in one step as today, with
    the same calls of the fake `gh`.
    test: `tests/test_merge_line_of_a_local_run.py::Alone.test_a_verdict_outside_a_list_works_as_today`
15. With `lines.on` true and `lines.merge_line` false or absent, and with `lines.on` off and `lines.merge_line` true:
    a list of two issues gives the output, the calls of the fake `gh`, and `queue.json` of today, with no state
    `ready` or `at merge`.
    test: `tests/test_merge_line_of_a_local_run.py::Off.test_with_the_flag_off_each_line_merges_as_today`
16. Both manifests name the same version after 0.5.15; the field table of `docs/contract.md` names `lines.merge_line`,
    and "The list of a local run" names the merge line, `ready`, `at merge`, and that version; `docs/decisions.md`
    holds one row in the group B on the merge line; the help of `charter-local` names `merge_line`; `docs/product.md`
    names the merge line.
    test: `tests/test_merge_line_of_a_local_run.py::Texts.test_the_version_and_the_documents`
17. The existing tests still pass, among them the tests of the list, the lines, the add, the needs, the copies, the
    kept work, the measure, and the verdict of a local run; no expected result changes, except that a check of a
    version that names 0.5.15 alone may take that version or a later one.
    command: `python3 -m unittest discover -s tests`
18. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
    patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
19. The product test passes. Its new scenario "the merge line of a local run" shows the change: with the clone, the
    bare origin, and the folder of the scenario "a local run", a contract of the person with `[lines] on = true` and
    `merge_line = true`, and the fake `gh` and fake `docker` of the scenario "a list of issues of a local run", a list
    of three issues on two build lines: each issue is `merged`, the merges of the fake `gh` came one at a time from the
    merge line in the order of `ready`, the output holds the start and end line of each merge, no folder under
    `copies/` stays, and the clone stays on `main` with no change. The scenarios "a list of issues of a local run",
    "the lines of a local run", "an add to a local run", "the needs of a local run", "the kept work of a local run",
    and "the measure of a list of a local run" still pass.
    command: `python3 tests/product.py`

## Manual checks

20. On a test repo of a person, with `[lines] on = true` and `merge_line = true`, a list of some issues run to the
    merge on two build lines or more: the code host shows the merges one after the other, no merge of a build line,
    and the file of the measure gives for each issue its time from `ready` to `merged`; the leader compares it with the
    measure of the same list with the flag of the merge line off. who: the leader, on a computer with the isolation of
    the contract of the person. Not automatic: the check needs a real code host, a network, a model, and the sandbox
    runtime or a container engine, which a run of an agent does not have.
