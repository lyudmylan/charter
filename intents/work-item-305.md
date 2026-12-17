# Intent: the merge line gives a change request with a conflict or a failed check back to a build line, and the issue comes back ready with no stop for a person

Work item: #305. Approval: the merge of the change request that carries this file and its code.

## Goal

The merge line gives a change request with a conflict or a failed check back to a build line, and the issue comes
back ready with no stop for a person.

## In scope

- The reason, from the issue: in one round of 56 issues of a real repo, 19 issues stopped for a person at the last
  step because the main branch moved, and a session started the step with the turn on the main branch by hand each
  time. The program has that turn: in the review step (`charter-local --review`, step 3, "the test of the main
  branch"), an agent takes the main branch into the change request, the program checks and pushes the commit, and the
  reviewer reads it. The merge line of work-item-304 does not start it, and it starts no agent. With the way back, an
  agent still works only on a build line.
- Only with `lines.on` and `lines.merge_line` both on, in a list (`charter-local --queue`). With `lines.merge_line`
  off or absent, or with `lines.on` off, each command of `charter-local` does what it does today, with the same calls
  of `git`, of `gh`, and of the isolation, and each test that exists passes with no change of its expected result.
- The end of the merge part. When the merge part of the verdict (`charter-local --verdict --part merge`) on the merge
  line ends with a conflict of the head commit with the newest main branch (in the merge into the head commit, or a
  conflict that the code host reports at the pushed commit), or with a check command that fails on the merged commit,
  it merges nothing of that change request and pushes no commit with a conflict or a failed check. The list then gives
  the issue the new state `back to build`, with the reason of that end (the line of the verdict today, with the base
  branch, the commits, and the files of the conflict or the failed command), and the merge line takes the next ready
  issue at once. The way the merge part tells the list this end from a refusal (an exit code, a line of its output, or
  a field of its evidence record) is named in the plan; `charter-local --verdict` without `--part`, and
  `--verdict --part decision`, keep their output and their exit codes of today.
- A refusal of the code host that is no conflict and no failed check (a refused push, a rule of the branch, a closed
  change request, a refused merge) ends the issue as `waits for a person` with its reason, as today, and the issue does
  not go back.
- The way back on a build line. A free build line takes an issue in the state `back to build` before an issue that is
  not started (with the needs of today: an issue `back to build` needs nothing new). For that issue the build line
  does, in its own copy, in this order, and stops at the first end that is not a pass:
  - the test of the main branch of the review step, with its one turn of the agent on the merge of the newest main
    branch into the head commit, the checks, the gate `boundary`, and the push with no force, as the review step does
    it today; a turn that does not resolve ends as `waits for a person` with the line `merge: a person merges: ...`,
    as today;
  - the review of the new head commit by the reviewer of the code, as the review step does it today;
  - the answers of `--answer` when the reviewer has findings, with the limit of rounds of the contract, as today;
  - the decision of the verdict with no merge (`--verdict --part decision`).
  A decision that the verdict would merge gives the state `ready` again, with a new time in `ready_at`, so the issue
  is at the end of the order of the merge line; each other end gives `waits for a person` with its reason, as today.
  Which steps of the list run these parts (one step of the program, or the steps `review`, `answer`, and `verdict`
  with a new state `at <step>`) is named in the plan; each step runs as a step of a list today: its output file under
  `outputs/` with two lines or more, the stop, the Ctrl-C, and the SIGTERM, and the file of the entries of the
  measure.
- The limit: an issue goes back to a build line two times at most. At the third end of the merge part with a conflict
  or a failed check, the issue ends as `waits for a person`, and its reason names the count, for example
  `back to build 3 times: <reason of the end>`; the form is named in the plan. The plan names where the limit is held:
  a constant of the program, or a field of the contract of a person in `charter/schema/contract.toml` and in the field
  table of `docs/contract.md`, with 2 without a value. No change of `charter.toml` and no change of the template of the
  contract of a person.
- The state of the list: each issue of `queue.json` holds the count of the times it went back, in a field that the
  plan names; an issue that never went back has no such field or the count 0, and a `queue.json` of today, with no
  such field, reads as today. The continue keeps the count.
- The measure (work-item-303), with both flags on: each turn of the agent on the main branch of the way back counts in
  the turns on the main branch of its issue, as the turns of the review step and of the answers count today; each step
  of the way back is one more step of the issue with its line; the issue holds the count of the times it went back,
  and the line `measure: #N: ...` names it. `ready` of the measure stays the moment the issue first became ready, and
  `merged` the end of the merge command that succeeded, so the time from ready to merged holds the way back.
- A need of an issue of the list counts as closed only when that issue is `merged`; an issue `back to build`, or at a
  step of the way back, does not close a need.
- The summary of a list names an issue in the new state as `#N: back to build`, with its reason. The stop
  (`charter-local --stop`, the file `queue.stop`), a Ctrl-C, and a SIGTERM end a step of the way back as each other
  step of a build line. The continue of a list (the same command) gives an issue `back to build`, or at a step of the
  way back, to a build line again, with its count kept. The list ends only when no issue is open, `back to build`, or
  at a step, no build line is at work, and the merge line has no ready issue and no work. The exit code of a list that
  ends with an issue `waits for a person` is the exit code of today for that end; a list that a stop ends with an
  issue `back to build` ends with the exit code of a stopped list of today.
- The documents: `docs/contract.md`, in "The merge line" of "The list of a local run", describes the state
  `back to build`, the ends of the merge part that give it and the refusals that do not, the way back on a build line
  and its order before an issue that is not started, `ready` again at the end of the order, the limit of two times and
  the reason at the third, the count in `queue.json` and in the measure, the summary, the continue, and that with the
  flag off nothing changes, with the new version; the part of the two parts of the verdict names the end that the merge
  part reports for the list. The help of `charter-local` (the docstring of `charter/scripts/charter_local.py`) names
  the way back and its limit in short. `docs/decisions.md` holds one row in the group B with the choice (the merge line
  gives a change request with a conflict or a failed check back to a build line, which runs the turn on the main
  branch of the review step, the review, the answers, and the decision, and the issue comes back `ready` at the end of
  the order; two times at most; a refusal of the code host waits for a person) and its reason (19 of 56 issues of one
  round stopped for a person at the last step because the main branch moved, the program has the turn, and an agent
  works only on a build line). `docs/product.md` says that with the merge line, a change request with a conflict or a
  failed check goes back to a build line and comes back ready, two times at most.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.16, and "The merge line" names that version for the way back.
- A new test file `tests/test_way_back_of_the_merge_line_of_a_local_run.py`, with the stand-in tools of
  `tests/test_merge_line_of_a_local_run.py`, `tests/test_lines_of_a_local_run.py`, and
  `tests/test_local_main_branch.py` (the fake step program, fake `gh`, fake `docker`, and the stand-in of the turn on
  the main branch); and a new scenario of the product test `tests/product.py`, "the way back of the merge line of a
  local run".

## Out of scope

- A resolver for the files of one repo.
- Fewer conflicts between change requests that change the same file.
- A start of an agent by the merge line: the merge line still starts no agent and gets no token of Claude.
- The same way back for a list with the merge line off, and for a command outside a list.
- More than one merge line, and a merge of more than one change request with one run of the check commands.
- The run on the code host, and its workflows.
- A change of the template of the contract of a person, `charter/templates/person.toml`.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests of a list that runs wait for files that the
stand-in steps write, not for a time, so that they do not fail under load.

## Automatic checks

1. With both flags on, a list whose first ready issue meets a conflict with the main branch at the merge line: the
   merge line merges nothing of it and pushes no commit for it, the issue gets `back to build` with the reason that
   names the conflict, a free build line takes it, the turn on the main branch, the review of the new head commit, and
   the decision run in that order, the issue is `ready` again after the issues that became ready before its second
   decision, and it ends `merged`; no person is asked.
   test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Back.test_a_conflict_goes_back_to_a_build_line_and_comes_back_ready`
2. The same with a check command that fails on the merged commit at the merge line: `back to build` with the reason
   that names the command, then `ready` again and `merged`.
   test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Back.test_a_failed_check_goes_back_to_a_build_line_and_comes_back_ready`
3. With both flags on, the merge line goes on with the next ready issue while a build line works on the issue that it
   gave back: the merge of the next issue starts before the step of the way back ends.
   test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Back.test_the_merge_line_goes_on_while_a_build_line_works_on_the_way_back`
4. With both flags on and one build line, an issue `back to build` and an issue that is not started: the build line
   takes the issue `back to build` first.
   test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Order.test_a_free_build_line_takes_an_issue_back_to_build_first`
5. With both flags on, when the reviewer of the new head commit has findings, the answers run before the decision;
   a turn on the main branch that does not resolve, and a decision that does not pass, end as `waits for a person`
   with their reason of today.
   test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Order.test_the_way_back_answers_findings_and_waits_as_today`
6. With both flags on, an issue whose merge meets a conflict three times: it goes back two times, and at the third
   time it ends as `waits for a person` with a reason that names the count; `queue.json` holds the count of the times
   back.
   test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Limit.test_the_third_time_waits_for_a_person_with_the_count`
7. With both flags on, a refusal of the fake `gh` that is no conflict and no failed check, one case each: a refused
   push, a rule of the branch, a closed change request: the issue ends as `waits for a person` with its reason, as
   today, and has no count of the times back.
   test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Limit.test_a_refusal_of_the_code_host_waits_as_today`
8. With both flags on, a list stopped with `queue.stop` while an issue is `back to build` and another is at a step of
   the way back: the summary names `#N: back to build`; the continue with the same command gives both to a build line
   with their counts kept, and they end `merged`; the same with a SIGTERM and with a SIGINT.
   test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Stop.test_the_continue_gives_an_issue_back_to_build_to_a_build_line`
9. With both flags on, a `queue.json` of work-item-304 with no field of the count, continued with the same command:
   the list reads it and continues each issue as today.
   test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Stop.test_a_queue_with_no_count_reads_as_today`
10. With both flags on, an issue that needs an issue of the list does not start while that issue is `back to build` or
    at a step of the way back, and starts after it is `merged`; the list ends only after the last issue that went back
    is `merged` or waits for a person, with the exit code of today for that end.
    test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::End.test_the_list_ends_after_the_way_back_and_a_need_waits_for_the_merge`
11. With both flags on, the file of the measure holds for an issue that went back once: the steps of the way back with
    their line, the turn on the main branch of the way back in its turns on the main branch, the count of the times
    back, `ready` at its first ready, and `merged` after it; the line `measure: #N: ...` names the count.
    test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Measure.test_the_measure_counts_the_way_back`
12. `charter-local --verdict` alone and `--verdict --part decision` give the output and the exit codes of today on a
    conflict and on a failed check; the merge part reports the end for the list in the way that the plan names.
    test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Alone.test_the_verdict_outside_a_list_works_as_today`
13. With `lines.on` true and `lines.merge_line` false or absent, and with `lines.on` off and `lines.merge_line` true:
    a list of two issues, one with a conflict at its merge, gives the output, the calls of the fake `gh`, and
    `queue.json` of today, with no state `back to build` and no count.
    test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Off.test_with_the_flag_off_nothing_goes_back`
14. Both manifests name the same version after 0.5.16; "The merge line" of `docs/contract.md` names `back to build`,
    the limit of two times, and that version; `docs/decisions.md` holds one row in the group B on the way back; the
    help of `charter-local` names `back to build`; `docs/product.md` names the way back of the merge line.
    test: `tests/test_way_back_of_the_merge_line_of_a_local_run.py::Texts.test_the_version_and_the_documents`
15. The existing tests still pass, among them the tests of the list, the lines, the merge line, the needs, the copies,
    the kept work, the measure, the main branch, and the verdict of a local run; no expected result changes, except
    that a check of a version that names 0.5.16 alone may take that version or a later one, and that the case of a
    conflict and of a failed check of
    `tests/test_merge_line_of_a_local_run.py::Merge.test_a_merge_that_cannot_be_done_waits_for_a_person` may expect
    `back to build` in place of `waits for a person`, while its case of a refusal of the fake `gh` keeps its result.
    command: `python3 -m unittest discover -s tests`
16. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
    patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
17. The product test passes. Its new scenario "the way back of the merge line of a local run" shows the change: with
    the clone, the bare origin, and the folder of the scenario "a local run", a contract of the person with
    `[lines] on = true` and `merge_line = true`, and the fake `gh` and fake `docker` of the scenario "the merge line of
    a local run", a list of three issues on two build lines where the main branch moves under one ready issue with a
    conflict: that issue goes `back to build`, comes back `ready`, and is `merged`; each issue is `merged`; the merges
    of the fake `gh` came one at a time from the merge line; no folder under `copies/` stays; and the clone stays on
    `main` with no change. The scenarios "a list of issues of a local run", "the lines of a local run", "the needs of a
    local run", "the measure of a list of a local run", and "the merge line of a local run" still pass.
    command: `python3 tests/product.py`

## Manual checks

18. On a test repo of a person, with `[lines] on = true` and `merge_line = true`, a list of some issues that change
    the same files, run to the merge on two build lines or more: an issue whose change request conflicts with the
    moved main branch goes back to a build line, an agent there takes the main branch in, and the issue comes back
    ready and is merged with no stop for a person; the file of the measure names its times back and its turns on the
    main branch. who: the leader, on a computer with the isolation of the contract of the person. Not automatic: the
    check needs a real code host, a network, a model, and the sandbox runtime or a container engine, which a run of an
    agent does not have.
