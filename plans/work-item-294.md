# Plan: a session adds issues to a list of a local run while it runs, and a free line takes them (#294)

Intent: `intents/work-item-294.md`, checks 1 to 17.

## The design

The new form: `charter-local --contract FILE --add N [N ...]`. It needs the flag `lines.on`; the folder of the person
is the folder of the contract, as for `--stop`.

The way of an add:

- One lock of the file system: `flock` on the folder of the person itself (an open of the folder, read only). It makes
  no file, so a refusal changes nothing in the folder. The add and the program of the list take it; the program takes
  it only with the flag on, so with the flag off each command does what it does today.
- One file for each add: `adds/<stamp>-<pid>.json` of the folder of the person, `{"numbers": [...]}`, written atomic
  as `queue.json` is. The folder of the person is closed to the agent (denied with the sandbox runtime, no mount of a
  container), and `adds/` is not opened again.
- The add, under the lock: reads `queue.json` (a file that is no state: the refusal of today); when no file, or each
  issue `merged` or `waits for a person`: refused, "no list is open", names `--queue`; a number that the list holds, or
  that a waiting add file holds: refused, names the number. Then:
  - a living program of the list (the `pid` of `queue.json` lives): the add file, then, without the lock, a wait (a
    poll of 0.1 seconds) until the file is gone or the program no longer holds the list; a `queue.json` that cannot
    be read then counts as held while the program lives. Then, under the lock: a file that is still there is folded
    into `queue.json` by the add itself, only when the program of `queue.json` no longer lives; when another program of
    the list lives and the file is still there, the add waits for that program in the same way; when the program lives or the list is
    finished, one line that names the numbers and the program, else the command of the continue;
  - no living program: the add writes the numbers into `queue.json` itself, `not started`, atomic, and prints the
    command of the continue, `charter-local --contract <FILE> --root <CLONE> --queue <each number in order>`.
  Exit 0: each number is in `queue.json`; exit 1: none is.
- The program of the list, with the flag on:
  - opens the list under the lock; an add file that a program that no longer lives left is folded into `queue.json`
    first, so no add is lost;
  - a thread takes the adds each `POLL_SECONDS` (1 second, the poll of the stop): under the lock, each add file in
    the order of its name, each number that the list does not hold at the end of the list as `not started`, then
    `queue.json` written and the file removed. The program stays the one writer of `queue.json` while it lives;
  - the end: when no issue is open and no line is at work, the line takes the adds once more under the lock; with no
    new issue it closes the list (`closed`), and no add is taken after that; an add then finds each issue finished and
    is refused. At the end of the program (also a stop, a Ctrl-C, a refused start), under the lock: a last take of
    the adds when the list was not closed, then `pid` null. So an add at the end is either taken and run, or refused.
- A program of a list that started with the flag off takes no add while it lives (`Queue.adds` is false, so it
  takes no lock and no add file). An add to its list, with the flag on now, finds its `pid` alive, writes the add file,
  and waits until that program ends; then, under the lock, it folds the file into `queue.json` itself and prints the
  command of the continue.
- The lines: one line goes through the issues in the order of the list and, at the end, takes the adds as above.
  With two lines or more, a line with no next issue waits while another line is at work (`Lines.working`), and the
  program waits for the threads and makes the copy of a further line when an issue that no line holds finds no free
  line, up to the number of lines of the start, while no stop and no halt is there; it goes into `copies` of
  `queue.json` and goes at the end as each copy. A list that starts with no open issue makes no copy and no line, and
  ends at its first take of the adds with nothing new.
- A stop, a halt, and a step that cannot run: `work_issue` checks the stop file and the events first, so no step of an
  added issue starts; the issue stays `not started`, and the continue runs it.

## Steps

1. `charter/scripts/charter_local.py`:
   - names: `ADDS_DIR = "adds"`, `ADD_NAME`, `ADD_WAIT_SECONDS`, the messages `add_off`, `add_no_list`, `add_held`,
     `add_taken`, `add_written`, `add_continue`, `queue_added`; `import fcntl`;
   - `folder_lock(folder)`: the `flock` of the folder; `add_files`, `held_by_adds`, `fold_adds` (the numbers of
     add files into a state with no living program), `continue_command`;
   - `Queue`: `adds` (the flag), `closed`, `locked()`, `take()`, `close(busy)`; `next_open` for one line;
   - `work_list`: the next open issue in order, and `close` at the end;
   - `Lines.working` and `Lines.closed`; `next_issue` counts the line at work; `work_line` waits while another line
     works and closes the list; `work_lines` makes a further line with its copy;
   - `run_list`: the open under the lock, the thread of the adds, the last take and the end under the lock;
   - `add_list(contract, numbers)`; `main`: the option `--add`, its refusals, its help, and the docstring.
2. `docs/contract.md`, "The list of a local run": the form of `--add`, the flag, the refusals, the way of an add to a
   living program and to a list with no living program, the command of the continue, the end of a list with adds
   (version 0.5.12); the line with no next issue waits while another line works.
3. `docs/decisions.md`: row B27 in the group B.
4. `docs/product.md`: one sentence on the add.
5. Both manifests: 0.5.12.
6. `tests/test_add_to_a_local_run.py` (new): checks 1 to 13, with the stand-in tools of
   `tests/test_lines_of_a_local_run.py`; the add runs as a process of its own (`charter/bin/charter-local`), so the
   program of the list in the test process is a living program for it.
7. `tests/product.py`: the scenario "an add to a local run" after "the lines of a local run"; the fake `gh` of a list
   holds `gh issue view` of the number of `FAKE_HOLD_AT` until a release file is there, so the add comes while the
   first step runs.

## Tests

- `tests/test_add_to_a_local_run.py`: `Parser`, `Off`, `Refusals`, `Living` (four tests, among them an add file with
  a held number), `Stopped` (two tests, among them a refused start and a step that cannot run), `Race` (two tests),
  `Isolation`, `Texts`; the tests of a list that runs wait for files of the stand-in steps, not for a time.
- `tests/product.py`: the scenario "an add to a local run".
- The suite: `python3 tests/suite.py`, `python3 -m unittest discover -s tests`, and `python3 tests/product.py`.
