# Intent: a session reads from the program how long each issue of a list took at each step, and how long it waited between ready and merged

Work item: #303. Approval: the merge of the change request that carries this file and its code.

## Goal

A session reads from the program how long each issue of a list took at each step, and how long it waited between
"ready" and merged.

## In scope

- The reason, from the issue: the state of a list, `queue.json`, holds the step of each issue and no time. After one
  round of 56 issues of a real repo, the times came from the names of record files and from the code host, by scripts
  of the session; the merge time was in no file of the program. The next work items of this milestone change the path
  to the merge, and the leader decided to measure that change with one list in a test repo, with the merge line off and
  on, so the program gives the numbers itself, in the same form for both runs.
- The measure is a part of the flag of the lines, `lines.on` of the contract of the person. With the flag on, the
  program of a list (`charter-local --queue`, with one line and with two lines or more alike) records for each issue
  of the list:
  - each step, the run, the answers with their reviews, and the verdict: its start and its end, in UTC, with the line
    that ran it and its exit code; a step that runs again after a continue is one more entry;
  - `ready`: the moment the issue became ready, the end of its last step before the verdict that ended with the exit
    code 0;
  - `merged`: the moment of its merge, the end of the merge command of the verdict that succeeded, as the verdict step
    reports it; with no such report, the end of the verdict step with the exit code 0;
  - the counts over all its steps: the runs of the check commands (in the run, in an answer, in the test of the main
    branch, and in the verdict) and the sum of their seconds; the turns on the main branch; the starts of an agent
    (each try of the developer, of a correction of private material, of the reviewer, of an answer, and of a turn on
    the main branch); and the cost, the sum of the field `cost_usd` of the records that the steps of the issue wrote
    into `records/` during the list, where a record with no cost adds nothing.
- The way a step reports its counts to the program of the list: the program gives each step of a list, with the flag
  on, the path of a file of its own in the folder of the person (in an environment variable that the plan names), and
  `charter-local`, not the agent, writes into it one entry for each run of a check command (its start, its end, and its
  exit code), for each start of an agent, for each turn on the main branch, and for the merge. The file is outside each
  isolation: the agent of a step reaches no such file. A command alone, outside a list, gets no such path and writes
  no such file.
- For the list: its start and its end, the number of lines, the count of the issues by their end state (`merged`,
  `waits for a person`, `not started`, and at a step), and the seconds in which a line had no issue (the sum over the
  lines of the time in which a line held no issue, while the program of the list lived).
- The file of the measure: one JSON file for each list, `measures/<stamp>-<pid>.json` of the folder of the person, by
  the time of the start of the list and the process id of its program, written atomic as `queue.json` after each
  change, so a kill leaves the old measure or the new one. A new list writes a new file and writes over no file of an
  earlier list. `queue.json` names the path of the file in a field `measure`; a `queue.json` of today, with no such
  field, reads as today. The folder of the person stays closed to the agent: the settings of the sandbox runtime do
  not open `measures/` again, and no mount of a container shows it. The program never removes a file of `measures/`.
- The print at the end of a list, after the summary and its line `queue: <path>`, also at a stop and at a refused
  start: one line for each issue in the order of the list, with the time from its start to ready, from ready to merged,
  the count and the seconds of the check runs, the turns on the main branch, the starts of an agent, and the cost; a
  time that does not exist (an issue that is not ready or not merged) shows as `-`; then one line of the sums for the
  list, with its time of work, the number of lines, the counts by end state, and the seconds with no issue of a line;
  then one line with the path of the file of the measure. The form of the lines is the one that the plan names, each
  starting with `measure: `.
- The continue after a stop: the same command continues the list and the same file of the measure, named by
  `queue.json`; the measure keeps the entries of the earlier part and holds one part for each program of the list, with
  its start and its end. The time between the end of one part and the start of the next is no time of work: the time
  from a start to ready, from ready to merged, of the list, and with no issue of a line counts only the time within
  the parts. A part whose program was killed ends at its last entry. An add (`--add`) puts its issues into the measure
  when the list takes them, as into `queue.json`.
- With the flag of the lines off or absent, each command does what it does today: no file under `measures/`, no field
  `measure` in `queue.json`, no line `measure: `, no file of the entries of a step, and each test that exists passes
  with no change of its expected result.
- The documents: `docs/contract.md`, in "The list of a local run", has a part on the measure, with the new version: the
  file, its place and name, that the agent does not reach it and that a person removes it, each of its fields (of the
  list, of a part, of an issue, of a step) with its unit, the rule of ready and of merged, the time of a stop that is no
  time of work, the field `measure` of `queue.json`, the lines of the print, and that with the flag off nothing is
  measured; the help of `charter-local` (the docstring of `charter/scripts/charter_local.py`) names the file of the
  measure in short. `docs/decisions.md` holds one row in the group B with the choice (the program of the list records
  the times and the counts in one file of the folder of the person for each list, the steps report their counts to
  it, under the flag of the lines) and its reason (the times came from the names of record files and from the code
  host, and the leader measures a change of the path to the merge with two runs in the same form). `docs/product.md`
  says that with the flag on a session reads from the program the times of each issue of a list and its wait between
  ready and merged.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.14, and "The list of a local run" names that version for the measure.
- A new test file `tests/test_measure_of_a_list_of_a_local_run.py`, with the stand-in tools of
  `tests/test_lines_of_a_local_run.py` (the fake step program, fake `gh`, and fake `docker`), where the fake step
  writes entries and records as a step does, and the stand-ins of `tests/test_local_run.py` for the entries of a real
  step; and a new scenario of the product test `tests/product.py`, "the measure of a list of a local run".

## Out of scope

- The tokens and the model of a step.
- A correction of the fields `duration_seconds` and `turns` of a record.
- A measure for a command outside a list, and for the run on the code host and its workflows.
- A change of a step: this work item only records; no step runs, stops, or merges otherwise than today.
- A question to the code host for the time of a merge: the program measures the merge that its own verdict made.
- A removal of the files of `measures/` by the program, and a tool that compares two measures.
- A change of the template of the contract of a person, `charter/templates/person.toml`.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests of a list that runs wait for files that the
stand-in steps write, not for a time, so that they do not fail under load; a test of a time checks its order and its
sum, not a value of the clock.

## Automatic checks

1. With the flag on and one line, a list of two issues that are both merged: one file under `measures/`, named by
   `queue.json` in `measure`; each issue holds its three steps with start, end, line, and exit code 0 in UTC, in the
   order of the steps; `ready` is the end of its answer step, `merged` is at or after `ready` and at or before the end
   of the verdict, and the time from ready to merged of the issue is `merged` minus `ready`; the list holds its
   start, its end, one line, and two issues `merged`.
   test: `tests/test_measure_of_a_list_of_a_local_run.py::Steps.test_each_step_of_each_issue_has_its_times_and_its_code`
2. With the flag on, an issue whose answer step ends with 3: its entry has no `ready` and no `merged`, its steps hold
   the exit code 3, and the list counts it as `waits for a person`; an issue that the list did not start counts as
   `not started` and has no step.
   test: `tests/test_measure_of_a_list_of_a_local_run.py::Steps.test_an_issue_that_waits_has_no_ready_and_no_merge`
3. With the flag on, stand-in steps that write entries of check runs, of agent starts, of a turn on the main branch,
   and records with `cost_usd` (one with null): the issue holds the count and the sum of the seconds of its check runs
   over its steps, the count of its turns on the main branch and of its agent starts, and the sum of the costs; a
   record of another issue, and one written before the list, adds nothing.
   test: `tests/test_measure_of_a_list_of_a_local_run.py::Counts.test_the_counts_and_the_cost_are_the_sums_over_the_steps`
4. With the flag on, a real step `charter-local --issue N` with the path of the entries in its environment, with the
   stand-ins of the local run and two check commands: the file holds one entry for each check command with start, end,
   and exit code, and one for the start of the agent; without that path, the same command writes no such file.
   test: `tests/test_measure_of_a_list_of_a_local_run.py::Entries.test_a_step_reports_its_check_runs_and_agent_starts`
5. With the flag on and two lines, a list of three issues: each step names the line that ran it, the list holds two
   lines, and the seconds with no issue of a line are at least 0 and at most the time of the list times the lines.
   test: `tests/test_measure_of_a_list_of_a_local_run.py::Lines.test_each_step_names_its_line_and_the_idle_seconds_add_up`
6. With the flag on, a list stopped with `queue.stop` while a step runs, then continued with the same command after a
   wait that the test makes: the same file of the measure, two parts, the entries of the first part kept, the stopped
   step and its new run as two entries, and the time from start to ready of that issue and the time of the list are
   less than the time from the first start to the last end by at least the wait between the parts.
   test: `tests/test_measure_of_a_list_of_a_local_run.py::Continue.test_a_continue_keeps_the_measure_and_the_stop_is_no_work`
7. A second list after a finished one writes a new file under `measures/` and leaves the file of the first one as it
   was.
   test: `tests/test_measure_of_a_list_of_a_local_run.py::File.test_each_list_writes_its_own_file`
8. At the end of a list with the flag on, after the summary and its line `queue: `: one line `measure: ` for each issue
   in the order of the list with the times, the count and seconds of the check runs, the turns on the main branch, the
   agent starts, and the cost, `-` for a time that does not exist; one line of the sums of the list; and the path of
   the file; the same lines at a stop and at a refused start.
   test: `tests/test_measure_of_a_list_of_a_local_run.py::Print.test_the_measure_is_printed_after_the_summary`
9. With the kind `sandbox-runtime`, the settings of a step keep `measures/` and the files of the entries closed to the
   agent; with the kind `container`, no mount shows them.
   test: `tests/test_measure_of_a_list_of_a_local_run.py::Isolation.test_the_agent_reaches_no_file_of_the_measure`
10. With the flag off and with no table `[lines]`, a list of two issues: no folder `measures/`, no field `measure` in
    `queue.json`, no line `measure: `, no path of entries in the environment of a step, and the output and
    `queue.json` as today.
    test: `tests/test_measure_of_a_list_of_a_local_run.py::Off.test_with_the_flag_off_nothing_is_measured`
11. Both manifests name the same version after 0.5.14; "The list of a local run" of `docs/contract.md` names
    `measures/`, `ready`, `merged`, the field `measure`, the line `measure: `, and that version; `docs/decisions.md`
    holds one row in the group B on the measure; the help of `charter-local` names `measures/`; `docs/product.md`
    names the measure of a list.
    test: `tests/test_measure_of_a_list_of_a_local_run.py::Texts.test_the_version_and_the_documents`
12. The existing tests still pass, among them the tests of the list, the lines, the add, the needs, the copies, and
    the kept work of a local run; no expected result changes, except that a check of a version that names 0.5.14
    alone may take that version or a later one, and that a test that exists and runs a list with the flag on may drop
    the lines `measure: ` before it reads the last lines of the output.
    command: `python3 -m unittest discover -s tests`
13. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
    patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
14. The product test passes. Its new scenario "the measure of a list of a local run" shows the change: with the clone,
    the bare origin, and the folder of the scenario "a local run", a contract of the person with `[lines] on = true`,
    and the fake `gh` and fake `docker` of the scenario "a list of issues of a local run", a list of two issues on two
    lines: both are merged, the output holds a line `measure: ` for each issue and one of the list after the summary,
    one file under `measures/` holds each step of both issues with its times and its exit code and a `ready` and a
    `merged` for each issue, and the clone stays on `main` with no change. The scenarios "a list of issues of a local
    run", "the lines of a local run", "an add to a local run", "the needs of a local run", and "the kept work of a
    local run" still pass.
    command: `python3 tests/product.py`
15. With the flag on, a list is started and `--add` adds an issue: the issue added shows in the measure as
    `not started` or with its steps, and `queue.json` and the measure name the same issues.
    test: `tests/test_measure_of_a_list_of_a_local_run.py::Continue.test_an_add_puts_its_issues_into_the_measure`
16. With the flag on, the program of a list is killed while a step runs, then the list is continued with the same
    command: the file of the measure reads as JSON, it holds two parts, and the end of the first part is the time of
    its last written entry.
    test: `tests/test_measure_of_a_list_of_a_local_run.py::Continue.test_a_killed_part_ends_at_its_last_entry`
17. With the flag on, a verdict step that ends with the exit code 0 and reports no merge: `merged` of the issue is
    the end of that verdict step.
    test: `tests/test_measure_of_a_list_of_a_local_run.py::Steps.test_merged_is_the_end_of_the_verdict_with_no_report`
18. With the flag on, a `queue.json` of a stopped list with no field `measure`, continued with the same command: the
    list reads it and continues each issue from its step as today.
    test: `tests/test_measure_of_a_list_of_a_local_run.py::Continue.test_a_queue_with_no_measure_reads_as_today`

## Manual checks

19. On a test repo of a person, with `[lines] on = true`, a list of some issues run to the merge: the file of
    `measures/` and the printed lines give for each issue the times of its steps, from start to ready, and from ready
    to merged, and these times match the times of the change requests on the code host within 60 seconds. who: the
    leader, on a computer with the isolation of the contract of the person. Not automatic: the check needs a real code
    host, a network, a model, and the sandbox runtime or a container engine, which a run of an agent does not have.
