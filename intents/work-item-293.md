# Intent: a list of a local run works on a number of lines at the same time

Work item: #293. Approval: the merge of the change request that carries this file and its code.

## Goal

A session sets the number of lines in the contract of a person or in the command, and with the flag of the lines on
the program works through one list of issues on that number of lines at the same time.

## In scope

- The reason, from the issue: a session worked through 56 issues of a real repo on up to five lines, with scripts of
  its own and one fixed list for each line. A fixed list left lines idle while another line was long, and the session
  started a list on a free line about 20 times in one night. With one common list, a free line takes the next issue,
  and a session needs no script for the lines. For work items that edit the same files, three lines was the useful
  number; more lines mostly gave more conflicts with the main branch, and with five lines, tests that depend on time
  failed under the load. The leader decided on 2026-12-16: the session of the product repo decides the number of
  lines, and the number is 3 without a value.
- The field `lines.count` of the contract of a person, in `charter/schema/contract.toml` and in the field table of
  `docs/contract.md`: a whole number of 1 or more. Without a value: 3. A value of 0, a negative number, a number that
  is not whole, a text, or a flag (`true` is no number, also where Python reads it as one) fails the contract checks,
  and the message names `lines.count`. A contract with no table `[lines]`, or with `[lines] on = true` alone, reads as
  before. `charter-person` writes the contract as today.
- A new option of `charter-local --queue`: `--lines N`, for one start; it wins over `lines.count` of the contract. The
  parser refuses `--lines` without `--queue`, with `--stop`, and with a value that is not a whole number of 1 or more;
  the message names `--lines`.
- With the flag `lines.on` off or absent: `--queue ... --lines N` is refused with a message that names `lines.on`,
  before the program writes `queue.json` or starts a step; and each other command does what it does today, with the
  same calls of `git`, of `gh`, and of the isolation. No command reads `lines.count`: a contract with a value of it
  and the flag off runs the list one issue at a time, as today, with the output of each step on the screen.
- With the flag on, the number of lines is `--lines`, else `lines.count`, else 3:
  - The program makes one copy of the repo for each line, as the work item of the copies makes the one copy of a list
    today (under `copies/` of the folder of the person, each with a line of its path and its time in seconds), and no
    more copies than the list has issues that are not finished (not `merged` and not `waits for a person`). A list
    with no such issue makes no copy. Each line works in its own copy, and between two issues of a line the program
    cleans that copy as it cleans the one copy today. The program removes each copy when the program of the list
    ends, in each case where it removes the one copy today: the list is finished, a stop, a refused start of an issue,
    a step that cannot run, a Ctrl-C, or a SIGTERM. `queue.json` holds the path and the seconds of each copy.
  - A free line takes the next issue of the list, in the order of the list, that is not finished and that no line
    holds: an issue `not started`, or an issue that an earlier program left at a step (`at run`, `at answer`,
    `at verdict`), which goes on from that step as the continue does today. An issue goes through the run, the
    answers, and the verdict on its line, with the rules of a step of today: the same command of each step, with
    `--root` of the copy of its line, the label of the list, and the variable of the copy. No issue is at work on two
    lines, and no line holds two issues.
  - A line whose issue waits for a person records the state `waits for a person` and the reason as today, and takes the
    next issue. A line whose issue is merged takes the next issue. A line with no next issue ends.
  - `queue.json` names the line (1 to N) of each issue that is at work, in the state of that issue; an issue that is
    not at work names no line. One program holds the list, as today (a second program is refused), and each write of
    the state stays atomic: the program writes `queue.json` from one place at a time, so two lines that end a step at
    the same moment lose no state.
  - The output of each step goes into a file of its own in the folder of the person, one file for each step of each
    issue, under one folder that the plan names (such as `steps/`), with a name that holds the number of the issue,
    the step, and the time of its start, so a step that runs again after a continue writes a new file. The agent of a
    run reaches no such file: with the kind `sandbox-runtime` the settings keep that folder closed, as the folder of
    the person is closed today, and with the kind `container` no mount shows it.
  - The screen shows one line for each event, with no output of a step: the start of a step, with the issue, the line,
    and the path of its file; the end of a step, with the issue, the line, the exit code, and the path of its file;
    `#<N>: merged`; and `#<N>: waits for a person: <reason>`. The reason is read from the lines of the step, as
    today.
  - The stop (`--stop`, the file `queue.stop`, a Ctrl-C of the program, a SIGTERM of the program) ends the step of
    each line as it ends the one step of today (the containers of the label of the list, the process group of each
    step, the issue stays at its step), starts no new step, and then removes each copy. The exit code of a stop is
    the one of today.
  - A refused start of an issue and a step that cannot run stop the list as today: no line takes a new issue, the
    step of each other line ends by itself, then the copies go and the program ends with the exit code of today for
    that case.
  - The continue, the summary, and the exit codes of a list keep their rules of today for each issue: the same command
    continues the list, the summary has one line for each issue in the order of the list, and the exit code is 0 when
    each issue is merged, 3 when one waits for a person or is not started, and the codes of today for a stop, a refusal,
    and a step that cannot run.
  - With the number 1, the list runs as it runs today with the flag on alone: one copy, one issue at a time, and the
    output of each step on the screen, as the work item of the copies gives it.
- The tests of the work item of the copies and its product scenario "the copies of a local run", which assume one copy
  for a list of two issues, set `lines.count = 1` in their contract of a person. That is a change of their setup, not
  of their expected results, except the check of the version of `tests/test_copies_of_a_local_run.py`, which takes
  0.5.10 or a later version, since this work item raises the version.
- The documents: `docs/contract.md` names `lines.count` in the field table, with the version of the core, and in "The
  list of a local run" describes `--lines`, the lines, the number and its order (`--lines`, then `lines.count`, then
  3), the copy of each line, the files of the output and their folder, the lines of the screen, and the stop; the help
  of `charter-local` names `--lines` and the flag; `docs/decisions.md` holds one row in the group B with the choice and
  its reason; `docs/product.md` says that with the flag on a list works on a number of lines at the same time, from
  one common list.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.10; the row of `lines.count` in the field table names that version as the version of the core.
- A new test file `tests/test_lines_of_a_local_run.py`, with stand-in tools (the fake step program of
  `tests/test_local_queue.py`, fake `gh`, and fake `docker`), and a new scenario of the product test
  `tests/product.py`, "the lines of a local run".

## Out of scope

- Fewer conflicts between lines. The turn of the agent for a conflict with the main branch stays as it is.
- A change of the number of lines while a list runs.
- An issue that joins a list while it runs, and an issue that waits for other issues: the next two work items.
- A limit of the lines from the load of the computer.
- The run on the code host, and the workflows.
- A change of the template of the contract of a person, `charter/templates/person.toml`.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests of lines at the same time wait for files that
the stand-in steps write, not for a time, so that they do not fail under load.

## Automatic checks

1. The schema holds `lines.count`; a contract of a person with `[lines] count = 2` passes the contract checks; one with
   0, -1, 1.5, a text, or `true` fails them with a message that names `lines.count`; one with no value reads the number
   as 3.
   test: `tests/test_lines_of_a_local_run.py::Field.test_the_number_of_lines_is_a_field_of_the_contract_of_a_person`
2. `--lines` without `--queue`, with `--stop`, and with 0 or a text is refused with a message that names `--lines`;
   with the flag off or absent, `--queue 10 11 --lines 2` is refused with a message that names `lines.on`, writes no
   `queue.json`, and starts no step.
   test: `tests/test_lines_of_a_local_run.py::Option.test_the_option_of_the_lines_is_refused_without_the_flag`
3. With the flag off and `lines.count = 2` in the contract, `--queue` with two issues runs them one at a time in the
   given order, with the output of each step on the screen and no folder `copies/`, as today.
   test: `tests/test_lines_of_a_local_run.py::Off.test_with_the_flag_off_no_command_reads_the_number`
4. With the flag on and `--lines 2`, `--queue` with three issues and a stand-in step that waits for a release file:
   the steps of two issues run at the same time, each with `--root` of a different copy; `queue.json` names line 1
   and line 2 of the two issues at work; the third issue starts only when one line is free, in the copy of that
   line; no issue is at work on two lines; each issue is merged, and no folder under `copies/` stays at the end.
   test: `tests/test_lines_of_a_local_run.py::Lines.test_two_lines_work_at_the_same_time_from_one_list`
5. With the flag on and no `--lines`, the number of `lines.count` is used, and without it 3; `--lines` wins over
   `lines.count`; with five issues and three lines the program makes three copies, and with two issues not finished
   and three lines it makes two.
   test: `tests/test_lines_of_a_local_run.py::Lines.test_the_number_comes_from_the_command_then_the_contract_then_three`
6. With the flag on and two lines, an issue whose run gives no change request records `waits for a person` and its
   reason, and its line takes the next issue `not started`; the summary has one line for each issue in the order of
   the list, and the exit code is 3.
   test: `tests/test_lines_of_a_local_run.py::Lines.test_a_line_whose_issue_waits_for_a_person_takes_the_next_issue`
7. With the flag on and two lines, the output of each step is in a file of its own of the folder of the person, one
   for each step of each issue; the screen shows the start and the end of each step with the issue, the line, the
   exit code, and the path of its file, the line `merged` or `waits for a person` with the reason, and no line of the
   output of a step.
   test: `tests/test_lines_of_a_local_run.py::Output.test_each_step_writes_a_file_and_the_screen_shows_one_line_for_each_event`
8. With the flag on and two lines at work, the stop by `--stop`, by `queue.stop`, by a Ctrl-C, and by a SIGTERM of the
   program ends the step of both lines, starts no new step, leaves each issue at its step in `queue.json`, removes each
   copy, and gives the exit code of a stop of today; then the same command continues the list and merges each issue.
   test: `tests/test_lines_of_a_local_run.py::Stop.test_a_stop_ends_both_lines_and_removes_each_copy`
9. With the flag on and two lines, a refused start of an issue and a step that cannot run start no new step, let the
   step of the other line end by itself, remove each copy, and give the exit code of today for that case.
   test: `tests/test_lines_of_a_local_run.py::Stop.test_a_refused_start_lets_the_other_line_end_its_step`
10. With the flag on and `--lines 1`, the list makes one copy, runs one issue at a time, and shows the output of each
    step on the screen, as with the flag of the lines alone.
    test: `tests/test_lines_of_a_local_run.py::One.test_with_one_line_the_list_runs_as_with_the_copies_alone`
11. With the kind `sandbox-runtime`, the settings of a step keep the folder of the files of the output closed; with the
    kind `container`, no mount shows it.
    test: `tests/test_lines_of_a_local_run.py::Isolation.test_the_agent_reaches_no_file_of_the_output`
12. Both manifests name the same version after 0.5.10; the field table of `docs/contract.md` names `lines.count` with
    that version; "The list of a local run" names `--lines`, the number 3, the files of the output, and the stop of
    each line; `docs/decisions.md` holds a row on the lines; the help of `charter-local` names `--lines`;
    `docs/product.md` names the lines of a list.
    test: `tests/test_lines_of_a_local_run.py::Texts.test_the_version_and_the_documents`
13. The existing tests still pass with no change of their expected results, except the check of the version of
    `tests/test_copies_of_a_local_run.py`, which takes 0.5.10 or a later version; among them the tests of the list of
    a local run and of the copies of a local run.
    command: `python3 -m unittest discover -s tests`
14. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the
    text-checked patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
15. The product test passes. Its new scenario "the lines of a local run" shows the change: with the clone, the bare
    origin, and the folder of the scenario "a local run", a contract of the person with `[lines] on = true`, and the
    fake `gh` and fake `docker` of the scenario "a list of issues of a local run", `charter-local --queue` with three
    issues and `--lines 2` makes two copies, prints the lines of the start and the end of each step with its line and
    its file, merges the three issues, leaves one file of output for each step, leaves no folder under `copies/`, and
    leaves the clone on `main` with no change. The scenarios "a list of issues of a local run" and "the copies of a
    local run" still pass.
    command: `python3 tests/product.py`

## Manual checks

16. On a real repo of a person, with `[lines] on = true` and no `lines.count`, a list of at least four issues runs on
    three lines with the isolation of the contract, once with the kind `sandbox-runtime` and once with the kind
    `container`: three agents work at the same time, a free line takes the next issue, each step has its file of
    output, and `copies/` is empty at the end. Then a list on three lines stopped with `--stop` ends the three agents
    and removes the three copies. who: the leader, on a computer with the isolation of the contract of the person. Not
    automatic: the check needs a real code host, a network, a model, and the sandbox runtime or a container engine,
    which a run of an agent does not have.
