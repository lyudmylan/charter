# Intent: a session adds issues to a list of a local run while it runs, and a free line takes them

Work item: #294. Approval: the merge of the change request that carries this file and its code.

## Goal

A session adds issues to a list of a local run while it runs, and a free line takes them.

## In scope

- The reason, from the issue: a session worked through 56 issues of a real repo and wrote new issues while the factory
  worked. A list of a local run takes its numbers at the start only, and a second `--queue` with other numbers is
  refused while the list is not finished, so the session gave new issues to free lines with scripts of its own, about
  20 times in one night. Of each thing that those scripts did, this is the one that the session used most.
- A new form of `charter-local`: `charter-local --contract FILE --add N [N ...]`. The folder of the person is the
  folder of the contract, as for `--stop`. The parser refuses `--add` with `--issue`, `--queue`, `--stop`, `--lines`,
  `--root`, `--skill`, `--review`, `--answer`, and `--verdict`, and a number that the command holds twice; each such
  message names `--add` and exits with the code of a refusal of the parser, as the refusals of `--queue` do today.
- With the flag `lines.on` off or absent, `--add` is refused with exit code 1 and a message that names `lines.on`; it
  writes nothing into the folder of the person. With the flag off, each other command does what it does today.
- With the flag on, `--add` refuses with exit code 1 and one message, and changes no state:
  - a number that the list holds already, in any state, or that an earlier add gave and the program did not take yet;
    the message names the number;
  - a folder of the person with no `queue.json`, or a list whose issues are each `merged` or `waits for a person`;
    the message says that no list is open and names `--queue`, the command that starts a list;
  - a `queue.json` that holds no state of a list, with the message of today for it.
- With the flag on and an open list, the command puts each number at the end of the list, in the order of the command,
  with the state `not started`. From then on the number is a part of the list as a number of the start is: it is in
  `queue.json` in the order of the list, in the summary at the end, in the exit code of the list, and in the
  continue.
- The way of an add to a living program of the list: the plan names it, such as one file for each add in the folder of
  the person and one lock of the file system that both the add and the program of the list take. It holds these rules:
  - The program of the list stays the one writer of `queue.json` while it lives; an add does not write `queue.json`
    while that program lives, and it checks under the lock that the program still lives before it writes.
  - The program of the list takes each add within some seconds (the plan names the number; at most the time of a few
    polls of the stop), also while each line is at work on a step, and writes the new numbers into `queue.json`.
  - The add command waits until the program took its numbers, then prints one line that names the numbers and the
    program, and exits with 0. When the program ends before it took them, the add command writes them into
    `queue.json` itself, as `not started`, and prints the command that continues the list (see below), and exits
    with 0. An exit code 0 means that each number is in `queue.json`; an exit code 1 means that none is.
  - The agent of a run reaches no file of an add: the folder of the person stays closed to it, with the kind
    `sandbox-runtime` and with the kind `container`, as today.
- When no program of the list lives and the list is open (after a stop, a Ctrl-C, a refused start, a kill), the add
  command writes the numbers into `queue.json` itself, atomic as each write of the state today, and prints the command
  that continues the list: `charter-local --contract <FILE> --root <CLONE> --queue <each number of the list in its
  order>`, with the word `<CLONE>` where the person gives the clone, since the list does not record it. That command
  continues the list, with the added numbers, by the rules of today.
- A free line takes an added issue in the order of the list, as it takes a number of the start:
  - With one line (the flag alone, or the number 1), the list runs each added issue after the issues before it.
  - With two lines or more, a line with no next issue waits while another line is at work, so it takes an issue that
    an add gives later. A list that started with fewer copies than its number of lines, since it had fewer open issues,
    makes the copy of a further line when an added issue finds no free line, up to the number of lines of its start,
    and removes it as it removes each copy. The number of lines does not change while the list runs.
  - The list ends only when no issue is `not started` or at a step, no line is at work, and no add waits for the
    program; the program takes the adds once more under the same lock as the add, before it ends, so an add at the
    moment of the end is either taken and run, or refused because the list is finished (exit 1, nothing changed).
  - A stop, a refused start of an issue, and a step that cannot run start no step of an added issue; the added issue
    stays `not started` in `queue.json`, and the continue runs it.
- No added issue is lost, and none runs twice: no number is twice in `queue.json`, no issue is at work on two lines,
  and the program ignores a number of an add that the list already holds.
- The documents: `docs/contract.md`, in "The list of a local run", gives the form of `--add` in the block of the
  commands, the flag that it needs, the refusals, the way of an add to a living program and to a list with no living
  program, the printed command of the continue, and the end of a list with adds; the help of `charter-local` names
  `--add`; `docs/decisions.md` holds one row in the group B with the choice and its reason; `docs/product.md` says that
  with the flag on a session adds issues to a list while it runs.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.11, and "The list of a local run" names that version for `--add`.
- A new test file `tests/test_add_to_a_local_run.py`, with the stand-in tools of `tests/test_lines_of_a_local_run.py`
  (the fake step program, fake `gh`, and fake `docker`), and a new scenario of the product test `tests/product.py`,
  "an add to a local run".

## Out of scope

- The removal of an issue from a list, and a change of the order.
- One more line, or one line less, than the number of lines of the start of a list, while it runs.
- An add with the flag off.
- A take of an add by a program of a list that started with the flag off: such a program takes no add while it lives;
  an add to its list waits until it ends, then writes the numbers as with no living program and prints the continue.
- A check of an added number on the code host by the add command; the start of the issue checks it as today.
- The run on the code host, and the workflows.
- A change of the template of the contract of a person, `charter/templates/person.toml`.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests of an add to a list that runs wait for files
that the stand-in steps write, not for a time, so that they do not fail under load.

## Automatic checks

1. The parser refuses `--add` with each of `--issue`, `--queue`, `--stop`, `--lines`, `--root`, `--skill`, `--review`,
   `--answer`, and `--verdict`, and `--add 20 20`; each message names `--add`.
   test: `tests/test_add_to_a_local_run.py::Parser.test_the_add_is_refused_with_another_form_and_a_number_twice`
2. With the flag off and with no table `[lines]`, `--add 20` on an open list exits with 1, prints a message that names
   `lines.on`, and leaves `queue.json` and the folder of the person as they were.
   test: `tests/test_add_to_a_local_run.py::Off.test_the_add_is_refused_without_the_flag`
3. With the flag on, `--add` exits with 1 and changes no state for a number that the list holds (each state), for a
   folder with no `queue.json`, and for a list whose issues are each `merged` or `waits for a person`; the last two
   messages name `--queue`.
   test: `tests/test_add_to_a_local_run.py::Refusals.test_the_add_refuses_a_held_number_and_a_folder_with_no_open_list`
4. With the flag on and one line, a list of two issues whose first step waits for a release file: `--add 20 21` exits
   with 0 within some seconds, the program writes 20 and 21 at the end of `queue.json` as `not started`, runs them
   after the issues of the start in their order, merges each, prints a summary of four lines in the order of the list,
   and exits with 0.
   test: `tests/test_add_to_a_local_run.py::Living.test_one_line_takes_the_added_issues_in_their_order`
5. With the flag on and `--lines 2`, a list of one issue makes one copy; an add of two issues while the step waits gives
   a second copy for line 2, so two issues are at work at the same time on two lines; each issue is merged once, and
   no folder under `copies/` stays at the end.
   test: `tests/test_add_to_a_local_run.py::Living.test_a_free_line_takes_an_added_issue`
6. With the flag on and two lines, a line with no next issue waits while the other line is at work, and takes an issue
   that is added then; the list does not end while an added issue is `not started`.
   test: `tests/test_add_to_a_local_run.py::Living.test_the_list_does_not_end_while_an_added_issue_is_not_started`
7. With the flag on and no living program (a list left by a stop), `--add 20` writes 20 into `queue.json` as `not
   started`, prints the command of the continue with each number of the list in its order, and exits with 0; that
   command, with the clone, runs the list to its end and merges 20.
   test: `tests/test_add_to_a_local_run.py::Stopped.test_an_add_with_no_program_prints_the_continue`
8. An add at the moment at which the list ends, repeated a few times with a step that ends as the add starts: each time
   either the add exits with 0 and the issue runs once and is merged, or the add exits with 1 and the issue is not in
   `queue.json`; no issue is lost, and the log of the stand-in step shows no step of an issue twice.
   test: `tests/test_add_to_a_local_run.py::Race.test_an_add_at_the_end_of_the_list_is_run_once_or_refused`
9. An add while a stop is at work (`--stop` while two lines are at work, and the add right after it): the add exits
   with 0, the issue is `not started` in `queue.json` after the program ended and starts no step before the continue,
   and the continue runs it once.
   test: `tests/test_add_to_a_local_run.py::Race.test_an_add_while_a_stop_is_at_work_is_kept_for_the_continue`
10. A refused start of an issue while an added issue is `not started`: the program ends, the step log holds no step
    of the added issue, and it stays `not started` in `queue.json`.
    test: `tests/test_add_to_a_local_run.py::Stopped.test_a_refused_start_starts_no_step_of_an_added_issue`
11. An add file under `adds/` with a number that the list holds already (the add command refuses such a number, so the
    test writes the file): the number is once in `queue.json`, and the step log shows no step of it twice.
    test: `tests/test_add_to_a_local_run.py::Living.test_an_add_file_with_a_held_number_is_ignored`
12. With the kind `sandbox-runtime`, the settings of a step keep the file of an add closed to the agent; with the kind
    `container`, no mount shows it.
    test: `tests/test_add_to_a_local_run.py::Isolation.test_the_agent_reaches_no_file_of_an_add`
13. Both manifests name the same version after 0.5.11; "The list of a local run" of `docs/contract.md` names `--add`,
    `lines.on`, and that version; `docs/decisions.md` holds a row on the add; the help of `charter-local` names
    `--add`; `docs/product.md` names the add to a list.
    test: `tests/test_add_to_a_local_run.py::Texts.test_the_version_and_the_documents`
14. The existing tests still pass, among them the tests of the list, the copies, and the lines of a local run; no
    expected result changes, except that a check of a version that names 0.5.11 alone may take that version or a
    later one.
    command: `python3 -m unittest discover -s tests`
15. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the
    text-checked patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
16. The product test passes. Its new scenario "an add to a local run" shows the change: with the clone, the bare
    origin, and the folder of the scenario "a local run", a contract of the person with `[lines] on = true`, and the
    fake `gh` and fake `docker` of the scenario "a list of issues of a local run", `charter-local --queue` with one
    issue and `--lines 2` runs; while its first step runs, `charter-local --add` with two issues exits with 0; the list
    merges the three issues, its summary names them in the order of the list, no folder under `copies/` stays, and
    the clone stays on `main` with no change. The scenarios "a list of issues of a local run", "the copies of a local
    run", and "the lines of a local run" still pass.
    command: `python3 tests/product.py`

## Manual checks

17. On a real repo of a person, with `[lines] on = true` and no `lines.count`, a list of two issues runs on three lines
    with the isolation of the contract; while it runs, the person writes two new issues on the code host and adds them
    with `charter-local --add`; a free line takes each within some seconds, each is merged or waits for a person, and
    `copies/` is empty at the end. Then, after `--stop` of a second list, an add prints the command of the continue,
    and that command runs the added issue. who: the leader, on a computer with the isolation of the contract of the
    person. Not automatic: the check needs a real code host, a network, a model, and the sandbox runtime or a
    container engine, which a run of an agent does not have.
