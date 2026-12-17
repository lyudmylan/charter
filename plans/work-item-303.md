# Plan: a session reads from the program how long each issue of a list took at each step, and how long it waited between ready and merged (#303)

Intent: `intents/work-item-303.md`, checks 1 to 19.

## The design

The entries of a step. With the flag of the lines on, the program of a list gives each step the path of a file of its
own, `measures/<stamp>-<pid>/<stamp>-issue-<N>-<step>.jsonl` of the folder of the person, in the environment variable
`CHARTER_LOCAL_MEASURE`. `charter-local`, not the agent, appends one JSON line to it (`measure_entry`), only when the
variable is there:

- `{"kind": "check", "command", "start", "end", "code"}` for each check command, in `step_run`: the checks of the run
  and of an answer (`checks`), of the test of the main branch (`main_test`), and of the verdict (`check_results`);
- `{"kind": "agent", "role", "start"}` for each start of an agent: in `agent` (the developer, a correction of private
  material, an answer, a turn on the main branch) and in `reviewer` (each try of the reviewer);
- `{"kind": "main branch", "start"}` for each turn on the main branch, in `main_turn`;
- `{"kind": "merge", "end", "commit"}` after the merge of the verdict, in `merge_change`.

The agent gets no such variable: the environment of a step of the sandbox runtime holds only the variables of the
person that `charter-container` names, a container gets only the tokens, and the folder of the person is closed.
`run_step` removes the variable from the environment of a step when the list has no measure.

The measure. A class `Measure` in `charter/scripts/charter_local.py`: one JSON file `measures/<stamp>-<pid>.json` of the
folder of the person for each list, written atomic (`write_atomic`) each time `queue.json` is written, from
`Queue.write`. It holds:

- for the list: `start`, `end`, `lines`, `work_seconds` (the sum of the parts), `counts` (`merged`, `waits for a
  person`, `not started`, `at a step`), `idle_seconds` (for each part, its lines times its seconds less the seconds in
  which a line held an issue, at least 0), and `parts`, one for each program of the list: `start`, `end`, `pid`,
  `lines`, `busy_seconds`, and `held`, the line that holds an issue now with the time it took it;
- for each issue in the order of the list: `number`, `state`, `start` (the start of its first step), `ready`,
  `merged`, `start_to_ready_seconds`, `ready_to_merged_seconds` (both within the parts), `checks`, `check_seconds`,
  `main_turns`, `agent_starts`, `cost_usd`, and `steps`;
- for each step: `step`, `line`, `part`, `start`, `end`, `code` (the exit code of the process), `stopped` (the stop,
  a Ctrl-C, or a SIGTERM ended it), `entries` (the path of its file), `checks`, `check_seconds`, `main_turns`,
  `agent_starts`, `merged` (the time of its merge entry), `records` (the names of the records of the issue under
  `records/` that are new after the step), and `cost_usd`, the sum of their `cost_usd`; a record with null adds
  nothing, and a record of another issue or of before the step is not counted.

`ready` is the end of an answer step that ended with 0, the step before the verdict; `merged` is the time of the merge
entry of a verdict that ended with 0, else the end of that verdict. Times are UTC, ISO 8601 with microseconds.

`run_step` takes the time before the start of the step and after its end, and calls `Queue.measured`. `work_list` and
`work_line` call `Queue.hold` and `Queue.release` around `work_issue`, so the measure knows the time in which a line
held an issue.

The continue: `Queue.open` reads the field `measure` of `queue.json` for the same numbers; `Measure.open` reads that
file when it is a file of `measures/` that holds a measure (`measure_data`: each part and each step with a `start` and
an `end` of the form of a time), and adds a part; else it makes a new file and writes over none. A killed part ends
at its last write, its `end`, and a line that it held counts as held until then. The time between two parts is no time of work: `Measure.work` counts only the seconds within the parts.

`queue.json` holds `measure`, the path of the file, only with the flag on. `run_list` opens the measure after
`Queue.open` with the flag on, and prints it after the summary with `Measure.show`: one line for each issue,
`measure: #N: start to ready <s> s; ready to merged <s> s; checks <n> in <s> s; turns on the main branch <n>; agent
starts <n>; cost <usd> USD`, `-` for a time that does not exist; one line `measure: the list: work <s> s; lines <n>;
merged <n>; waits for a person <n>; not started <n>; at a step <n>; no issue on a line <s> s; checks ...; cost ...
USD`; and `measure: <path>`. The summary is printed at the end, at a stop, and at a refused start, so the measure is
too.

With the flag off, `queue.measure` is None: no file under `measures/`, no field `measure`, no line `measure: `, and no
path in the environment of a step.

## The files to change

- `charter/scripts/charter_local.py`: `MEASURE_VARIABLE`, the kinds and roles of the entries, `utc_now`,
  `measure_entry`; `step_run`, `agent` (its role), `reviewer`, `main_turn`, `merge_change`, and the callers of `agent`
  with their role; `MEASURES_DIR`, `MEASURE_NAME`, `ENTRIES_NAME`, `MEASURE_FIELD`, the messages `measure_issue`,
  `measure_list`, `measure_path`; `entries_of`, `record_names`, `cost_of`, `measure_data`, the class `Measure`; `Queue` (`measure`,
  `measure_named`, `open`, `write`, `measured`, `hold`, `release`); `run_step`, `work_list`, `work_line`, `run_list`;
  the docstring (the help) on the measure.
- `docs/contract.md`: "The list of a local run", a part "The measure (version 0.5.15)".
- `docs/decisions.md`: one row B30 in the group B.
- `docs/product.md`: with the flag on, a session reads the times of each issue of a list from the program.
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`: version 0.5.15.
- `tests/test_measure_of_a_list_of_a_local_run.py`: new, checks 1 to 11 and 15 to 18.
- `tests/product.py`: the scenario "the measure of a list of a local run", after "the kept work of a local run".
- `tests/test_lines_of_a_local_run.py`, `tests/test_kept_work_of_a_local_run.py`, `tests/test_add_to_a_local_run.py`,
  `tests/test_needs_of_a_local_run.py`: the checks that read the last lines of the output of a list with the flag on
  read them without the lines `measure: `, which now come after the summary (check 8); each expected value stays as
  it is (check 12). In `tests/test_lines_of_a_local_run.py`, the refused start of work-item-293, check 9, releases
  the step of #10 only when the measure holds the ended step of #11: the measure is written before the list halts,
  so an earlier release let #10 start its answer; its expected values stay as they are.

## The tests to add

`tests/test_measure_of_a_list_of_a_local_run.py`, with the fake step, fake `gh`, and fake `docker` of
`tests/test_lines_of_a_local_run.py`, where the fake step also writes entries into the path of its environment and
records into `records/`, as a step does; and the world of `tests/test_copies_of_a_local_run.py` for a real step:

1. `Steps.test_each_step_of_each_issue_has_its_times_and_its_code`.
2. `Steps.test_an_issue_that_waits_has_no_ready_and_no_merge`.
3. `Counts.test_the_counts_and_the_cost_are_the_sums_over_the_steps`.
4. `Entries.test_a_step_reports_its_check_runs_and_agent_starts`.
5. `Lines.test_each_step_names_its_line_and_the_idle_seconds_add_up`.
6. `Continue.test_a_continue_keeps_the_measure_and_the_stop_is_no_work`.
7. `File.test_each_list_writes_its_own_file`.
8. `Print.test_the_measure_is_printed_after_the_summary`.
9. `Isolation.test_the_agent_reaches_no_file_of_the_measure`.
10. `Off.test_with_the_flag_off_nothing_is_measured`.
11. `Texts.test_the_version_and_the_documents`.
15. `Continue.test_an_add_puts_its_issues_into_the_measure`.
16. `Continue.test_a_killed_part_ends_at_its_last_entry`: the program of the list runs in a child process of the test,
    which the test kills while a step holds.
17. `Steps.test_merged_is_the_end_of_the_verdict_with_no_report`.
18. `Continue.test_a_queue_with_no_measure_reads_as_today`.

Check 1 also compares `ready_to_merged_seconds` with `merged` minus `ready`; check 8 also runs a refused start.

The product test: "the measure of a list of a local run" (check 14). Check 19 is manual, for the leader.
