# Plan: a session names for an issue of a list the issues that it needs, and the program starts it only when they are closed (#295)

Intent: `intents/work-item-295.md`, checks 1 to 15.

## The design

The form: each value of `--queue` and of `--add` is `N` as today, or `N:D1,D2`. A type function of the parser,
`need_form`, gives `(N, (D1, D2))`; `N` is read as today (`int`), each need is a whole number in digits; the parser
refuses `20:`, `20:3,`, `20:x`, and `20:3,3` with exit code 2 and a message that names the value. The rule of a number
twice reads `N`. `main` turns the forms into the numbers and a map `needs` `{N: [D...]}` of the forms with needs.

The flag: `run_list` and `add_list` refuse a map `needs` that is not empty with the flag off, right after the check that
the contract is a file, with exit 1 and the message `needs_off` that names `lines.on`; nothing is written and `gh` is not
asked.

The circles: `need_circle(needs)` gives an issue that needs itself, or the numbers of a circle (a walk in depth over
the map), else None; `check_needs` raises the refusal `needs_self` or `needs_circle` with the numbers.

- `run_list`: the needs of the command alone are checked before the lock; `Queue.open` checks the needs of the command
  together with the needs of `queue.json` of the same list, before it changes anything.
- `add_list`: under the lock, after the refusal of a held number, the needs of `queue.json`, of each add file that
  waits, and of the forms of the add together.

The state: the issue of `queue.json` holds `needs`, a list of numbers in the order of the form, only when it has needs;
`read_state` refuses `needs` that is no list of whole numbers with the message `queue_bad`. `Queue.needs` is the map;
`Queue.write` writes it. An add file holds `{"numbers": [...], "needs": {"N": [D...]}}` (the field `needs` only with
needs); `add_needs(path)` reads it; `Queue.take` and `fold_adds` carry the needs into the list.

The continue: `Queue.open` with the same numbers in the same order keeps the needs of the state; a form `N:D...` whose
needs differ from the needs of `N` in the state (also none in the state) is refused with exit 1 and the message
`needs_other`, which names the number and its needs in the state. The command of the continue that an add prints gives
each number in its form, `N:D1,D2` for a number with needs.

The rule of a free line, in `Queue`:

- `waits_for(N)`: the needs of an issue `not started` that are not closed, in the order of its form. A need of the list
  is closed when its state in the list is `merged`; each other state is not closed, and `gh` is not asked. A need
  outside the list is closed when `Queue.outside` holds it: the set of the answers `CLOSED`, kept for the life of the
  program. An issue at a step went past its needs at its start, so its needs do not hold it back.
- `ask_due(force=False)`: for each need outside the list of an issue `not started` that is not closed, `gh issue view D
  --json state` (a read only), when it was never asked or the last question is `NEED_SECONDS` old (10 seconds: more
  than the poll of the stop, 1 second, and less than one minute); `force` asks with no wait. A failed question, an exit
  code other than 0, a text that is no JSON, or a question that takes more than `NEED_TIMEOUT` (5 seconds, a
  `timeout` of `gh`), counts as not closed. One lock of its own, `asking`, so two lines do not ask at the same time;
  the question runs without the lock of the list, so a line that ends a step does not wait for the code host. A list
  with no form `N:D...` has no such need and asks nothing.
- `startable(held)`: the issues in the order of the list that are not finished, that no line holds, and that wait for
  nothing; `open_issue(held)` is its first or None. A line calls `ask_due` before it picks (`work_list`,
  `next_issue`), and the main thread of the lines before it looks for a further line (`needs_line`, only when each
  living line is at work).
- `close(busy)`: under the lock of the folder, the adds once more as today; while a line is at work: False; when an
  issue can start: False; else, with no line at work, `ask_due(force=True)` (the last question before the end), and
  when an issue can start now: False; else the list is closed: True. So the list ends when each issue is finished, or
  when no issue can start and no line is at work; `list_code` gives 3 for an issue that is not merged.
- The start: `run_list` calls `ask_due` after the open; with needs, the copies are only for the issues that can start:
  one line makes its copy only when an issue can start (or the list has no needs: today), two lines make
  `min(lines, issues that can start)` copies; a further line comes only for an issue that can start (`needs_line` uses
  `open_issue`). A list with no issue that can start makes no copy, goes to its close, and ends with exit code 3.
- The summary: an issue `not started` whose `waits_for` is not empty says `#N: waits for #D1 #D2`; each other line stays
  as today.
- `Queue.root` is the root of `--root` (the clone), where `gh issue view` runs, as `gh` runs for `pr_open` today.

## Steps

1. `charter/scripts/charter_local.py`:
   - names: `NEED_SECONDS`, `NEED_TIMEOUT`, `NEED_FIELDS`, `STATE_CLOSED`, the messages `needs_off`, `needs_self`,
     `needs_circle`, `needs_other`, `queue_line_needs`; the help of `--queue` and of `--add` and the docstring name the form;
   - `gh`: a `timeout`, passed to `subprocess.run`;
   - `need_form`, `need_circle`, `check_needs`, `needs_text`, `form_text`, `state_needs`, `add_needs`;
   - `read_state`: the check of `needs`;
   - `Queue`: `needs`, `root`, `outside`, `asked`, `asking`; `waits_for`, `ask`, `ask_due`, `startable`; `open_issue`,
     `close`, `take`, `open`, `write`, and `summary` as above;
   - `fold_adds`, `fold_stale`, `work_list`, `next_issue`, `needs_line`, `run_list`, `add_list`, `continue_command`,
     `written`, and `main` as above.
2. `docs/contract.md`, "The list of a local run": a part "The needs (version 0.5.13)" with the form, the flag, the
   refusals, the rule of a free line, the questions to the code host, the summary line, the end with exit code 3, the
   field `needs`, and the continue; the line of the commands of `gh` names `gh issue view D --json state`.
3. `docs/decisions.md`: row B28 in the group B.
4. `docs/product.md`: one sentence on the needs of an issue of a list.
5. Both manifests: 0.5.13.
6. `tests/test_needs_of_a_local_run.py` (new): checks 1 to 12, with the stand-in tools of
   `tests/test_lines_of_a_local_run.py` and a fake `gh` that gives the state of an issue from a file of the test
   (`FAKE_ISSUES`, a JSON object of number and state) and logs each call.
7. `tests/product.py`: the scenario "the needs of a local run" after "an add to a local run": `--queue 18 19:18
   --lines 2`; the log of the fake `gh` shows the merge of 18 before the first `issue view` of 19, and no `issue view`
   of 18 with `--json state`.

## Tests

- `tests/test_needs_of_a_local_run.py`: `Parser`, `Off`, `Circles`, `Order` (three tests), `End` (two tests, one
  with a refused start and a step that cannot run, which end with the codes of today with needs present), `Outside`
  (three tests, one with a fake `gh` that hangs), `State`, `Add`, `Texts`; the tests of a list that runs wait for
  files of the stand-in steps, not for a time, and patch `NEED_SECONDS` to a short time, or to a long one where the
  last question before the end is the one that finds the close.
- `tests/product.py`: the scenario "the needs of a local run".
- The suite: `python3 tests/suite.py`, `python3 -m unittest discover -s tests`, and `python3 tests/product.py`.
