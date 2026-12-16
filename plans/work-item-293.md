# Plan: with the flag of the lines on, a list of a local run works on a number of lines at the same time (#293)

Intent: `intents/work-item-293.md`, checks 1 to 15.

## The design

The number of lines: `--lines N` of the command, else `lines.count` of the contract of the person, else 3. Only a list
with the flag `lines.on` reads it. With the number 1, the list runs on the path of today with the flag on: one copy,
one issue at a time, the output of each step on the screen. With 2 or more, the program of the list:

- makes `min(number, issues not finished)` copies, one after the other, with `make_copy` of the work item of the
  copies; `queue.json` holds them in `copies`, a list of `{line, path, seconds}`; no copy when no issue is open;
- starts one thread for each line. The main thread holds the list and only waits for the threads; the signal of a
  Ctrl-C or a SIGTERM reaches it, and it sets an event that each line reads at each poll of its step;
- a free line takes, under the lock of the list, the first issue in the order of the list that is not finished and
  that no line holds, and takes it through its steps with the code of a step of today (`work_issue`, shared with the
  list of one line): the same command with `--root` of the copy of its line, the label of the list, and the path of
  the copy in `CHARTER_LOCAL_COPY`;
- each step writes its output to `outputs/<stamp>-issue-<N>-<step>.log` of the folder of the person (the folder
  `steps/` is taken by the folders of the steps of the sandbox runtime); the screen gets one line at the start and one
  at the end of a step, with the issue, the line, the exit code at the end, and the path, then `#<N>: merged` or
  `#<N>: waits for a person: <reason>`; the reason and the outcome are read from the file;
- each write of `queue.json` holds the lock of the list (`Queue.lock`), so two lines write one after the other; an
  issue at work names its line, `line`, and an issue that is not at work names none; the end of the program clears
  each line;
- the stop: the file `queue.stop` (also from `--stop`) is seen by the poll of each line, which ends its step with
  `end_step` of today; a Ctrl-C or a SIGTERM sets the event of the end, and each line ends its step the same way. No
  line takes a new step after a stop. A refused start and a step that cannot run set the event of the halt: no line
  takes a new step, the step of each other line ends by itself. The exit code is the one of the first such end; then
  the copies go in the `finally` of today.

With the flag off, `--lines` is refused with a line that names `lines.on`, after the checks of the contract and
before `queue.json` is written; and no code reads `lines.count`.

## Steps

1. `charter/schema/contract.toml`: the field `lines.count`, kind `count`, with its note.
2. `charter/scripts/charter_check.py`: `POSITIVE_FIELDS = ("lines.count",)`: a value under 1 fails with a message that
   names the field and "a whole number of 1 or more"; a flag fails already by the kind.
3. `charter/scripts/charter_local.py`:
   - names: `FIELD_LINES_COUNT`, `DEFAULT_LINES = 3`, `OUTPUTS_DIR = "outputs"`, `OUTPUT_NAME`, and the messages
     `bad_count`, `lines_off`, `line_start`, `line_end`;
   - `lines_count(contract)`: the value of the raw contract, None without one, a refusal that names `lines.count`
     for a value that is not a whole number of 1 or more; `lines_number(contract, given)`: `--lines`, else
     `lines.count`, else 3;
   - `Queue`: a lock for each write and each pick, the field `copies`, and `line` in the state of an issue at work;
   - `Place`: the root, the copy, and the line of the steps, with the events of the end and the halt;
   - `run_step`: with a line, the output into its file and the two lines of the screen; without, as today; the poll
     also ends the step when the event of the end is set;
   - `work_issue`: the loop of one issue of `work_list` of today; `work_list` calls it for each issue in order;
     `work_line` and `work_lines` for two lines or more;
   - `run_list(…, lines)`: the refusal with the flag off, the number, the copies, and the lines;
   - `main`: the option `--lines` with its checks (`--queue`, not with `--stop`, a whole number of 1 or more), its
     help, and the docstring.
4. `docs/contract.md`: the row of `lines.count` in the field table (version 0.5.11), and "The lines" in "The list of a
   local run".
5. `docs/decisions.md`: row B26 in the group B.
6. `docs/product.md`: one sentence on the lines of a list.
7. Both manifests: 0.5.11.
8. `tests/test_copies_of_a_local_run.py`: its contract with the flag gets `count = 1` (a change of its setup), and its
   check of the version takes the version 0.5.10 or a later one, as the tests of the earlier versions do (row G of the
   version notes), since this work item raises the version.
9. `tests/product.py`: the contract of "the copies of a local run" gets `count = 1`; the new scenario "the lines of a
   local run" after it.

## Files

`charter/schema/contract.toml`, `charter/scripts/charter_check.py`, `charter/scripts/charter_local.py`,
`docs/contract.md`, `docs/decisions.md`, `docs/product.md`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `tests/test_lines_of_a_local_run.py`,
`tests/test_copies_of_a_local_run.py`, `tests/product.py`, `plans/work-item-293.md`.

## Tests

`tests/test_lines_of_a_local_run.py`, a new file: a clone with a bare origin, the folder of a person, the fake step of
`tests/test_local_queue.py` with a wait for a release file and the path of its `--root`, a fake `gh`, and a fake
`docker`; the list runs in the process of the test. Classes: `Field` (check 1), `Option` (check 2), `Off` (check 3),
`Lines` (checks 4, 5, 6), `Output` (check 7), `Stop` (checks 8, 9), `One` (check 10), `Isolation` (check 11), `Texts`
(check 12). The tests of lines at the same time wait for files that the fake steps write. The existing tests (check
13), the quality commands and the contract checks (check 14), and the product test with its new scenario (check 15).
