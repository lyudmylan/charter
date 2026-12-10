# Intent: a list of issues for the local factory, run one at a time, with one command that stops it

Work item: #239. Approval: the merge of the change request that carries this file and its code.

## Goal

A person gives the local factory a list of issues, the factory runs them one at a time in that order, and one command
stops it.

## In scope

- The reason, from the issue: today a person starts each step of a local run by hand, one issue at a time:
  `charter-local --issue N`, then `--answer`, then `--verdict`. With a list, the person names the issues once, and
  the program takes each through the same steps, in the given order, one at a time; the person can stop it at any
  moment and continue it later.
- A new option of `charter-local`, `--queue N [N ...]`, with `--contract`, `--root`, and the optional `--skill` of
  `--answer`. `--issue` stays required for each other form and is refused with `--queue` and with `--stop`.
  `--queue` with `--review`, `--answer`, or `--verdict` is refused by the parser, and so is a number that the list
  holds twice. The program, not an agent, takes each issue of the list in order through the steps of today, each as
  a child process of `charter-local` in a process group of its own, with the output of the child shown to the person:
  1. the run, `charter-local --issue N`; its outcome `published` goes on, each other outcome stops the issue for a
     person;
  2. the answers, `charter-local --issue N --answer`, which review each head commit; exit code 0 goes on, exit code 3
     or 1 stops the issue for a person;
  3. the verdict, `charter-local --issue N --verdict`; exit code 0 is `merged`, exit code 3 or 1 stops the issue for a
     person.
  An exit code 2 of a step (cannot run) stops the list, and the issue stays at its step. The next issue starts only
  when the one before is `merged` or `waits for a person`. The reason of an issue that waits for a person is the step
  and the last line that the step printed that starts with `reason: ` or `merge: `, or else its exit code.
- The state of the list: one JSON file in the folder of the person, `queue.json`, written after each change, with the
  numbers in their order, and for each issue its state, `not started`, `at <step>` (`run`, `answer`, `verdict`),
  `merged`, or `waits for a person` with its reason, the process id of the program that holds the list, and the label
  of its containers. The file is written to a temporary file in the same folder and then renamed, so a stop or a
  restart of the computer leaves either the old state or the new one.
- The continue: the same command with the same numbers in the same order reads `queue.json` and continues the list:
  an issue `merged` or `waits for a person` is not run again; an issue `at answer` or `at verdict` starts again at that
  step; an issue `at run` goes on with the answers when the change request of `run/<N>` is open, and otherwise waits
  for a person with the reason that the run was stopped before its change request. A list that is not finished and a
  command with other numbers is refused with exit code 1, and the message names the path of `queue.json` and its
  numbers; a finished list is replaced by the new one. A second program on the same folder while the process of
  `queue.json` lives is refused with exit code 1: two runs at one time do not happen.
- The stop: `charter-local --contract FILE --stop`, or a file `queue.stop` that the person writes in the folder of the
  person. `--stop` writes that file and ends the containers of the list. The program looks for the file at the start
  of each step and each second while a step runs; when it finds it, it ends the agent that works: `docker kill` of the
  containers that carry the label of the list, then the end of the process group of the child, and it starts no new
  step. The issue stays at its step in `queue.json`, and the program prints the summary and exits with code 1. A
  `queue.stop` that a later start of `--queue` finds is the stop of an earlier list: the program removes it and says
  so.
- The label: each container that `charter-local` starts carries a label `charter-local-queue=<the label of the list>`
  when the child runs under a list, given to it by the program in the environment. A container outside a list gets no
  label, and the commands of the containers of today stay as they are otherwise.
- The start of an issue that the start of today refuses, for example a clone with a change after a stop, stops the
  list with exit code 1; the issue stays `not started`, and the person continues the list with the same command after
  the cause is gone.
- The summary: at the end of the list, at a stop, and at a refused start, the program prints one line for each issue,
  in the order of the list: `#N: merged`, `#N: waits for a person: <reason>`, `#N: at <step>`, or `#N: not started`,
  then the path of `queue.json`. The exit code: 0 each issue merged, 3 the list ended and at least one issue waits for
  a person, 1 a stop or a refused start, 2 cannot run (no `gh`, no `docker`).
- The program writes nothing to the code host but what the steps of today write: no label, no milestone, no comment,
  and no change of an issue.
- `docs/product.md`: the level of a person says that a person gives the local factory a list of issues, that the
  program runs them one at a time to the merge or to a person, keeps the state in the folder of the person, continues
  it after a stop or a restart, and that one command or one file stops it; the packaging names `--queue` and `--stop`.
  `docs/contract.md`: the options `--queue` and `--stop`, the steps, `queue.json`, `queue.stop`, the label of the
  containers, the summary, and the exit codes. `docs/decisions.md`: a row for the choice, the list runs each step as a
  child process of `charter-local` and stops it by a file in the folder of the person and the label of its
  containers, because a stop must also reach a list that runs in another terminal, and the steps of today stay as
  they are.
- The docstring of `charter/scripts/charter_local.py` names `--queue` and `--stop`.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  next version after 0.3.67.
- Tests in a new file `tests/test_local_queue.py`, with a fake `charter-local` step: the tests run the list with the
  steps replaced by a fake child that prints and exits as each case needs, and with a fake `docker` on the path that
  records each call, as the tests of the local verdict do.
- The product test, `tests/product.py`, gets the scenario "a list of issues of a local run".

## Out of scope

A write to the tracker of the repo: no label, no milestone, no comment. Two runs at one time. A start at a set time.
A change of the steps of today, `--issue`, `--review`, `--answer`, and `--verdict`, but the label of their containers
under a list. An order of the issues other than the given one, and a list that the program reads from the tracker. A
container tool other than `docker`, a code host other than GitHub, and Windows. A change of any file under the closed
paths, among them `charter.toml`, `AGENTS.md`, `intents/**`, and `.github/**` of this repo.

## Acceptance checks

## Automatic checks

1. With a list `7 8 9` and steps that each pass, the program runs, for each issue in that order, the run, the
   answers, and the verdict, starts the run of 8 only after the verdict of 7 merged, prints `#7: merged`,
   `#8: merged`, `#9: merged` and the path of `queue.json`, and exits with code 0; `queue.json` holds the three
   issues `merged`.
   test: `tests/test_local_queue.py::Order.test_the_issues_run_one_at_a_time_in_the_given_order`
2. With a run of 7 that fails, answers of 8 that end with exit code 3, and a verdict of 9 that says that a person
   merges, each of the three waits for a person with its step and the reason line of the step, the next issue starts
   after each, the summary prints `#N: waits for a person: <reason>` for each, and the exit code is 3.
   test: `tests/test_local_queue.py::Person.test_an_issue_stopped_for_a_person_lets_the_next_one_start`
3. With a list stopped during the answers of 8, the same command continues: 7 does not run again, 8 starts again at
   the answers, then 9 runs; an issue `at run` with an open change request goes on with the answers, and one with no
   change request waits for a person; the same command with other numbers on a list that is not finished is refused
   with exit code 1 and names `queue.json`; a finished list is replaced; a second program while the process of
   `queue.json` lives is refused; a `queue.json` written by a stopped write is either the old state or the new one.
   test: `tests/test_local_queue.py::Continue.test_the_same_command_continues_the_list_after_a_stop_or_a_restart`
4. With a step that waits, `charter-local --stop` and, in another case, a file `queue.stop` written by the test, end
   the step: the fake `docker` records `docker kill` of the containers with the label of the list, the child process
   group ends, no further step starts, the issue stays at its step, the summary prints `#N: at <step>` and
   `#N: not started` for the issues after it, and the exit code is 1; a `queue.stop` left from before is removed at
   the next start.
   test: `tests/test_local_queue.py::Stop.test_one_command_or_one_file_ends_the_agent_and_starts_no_new_one`
5. Under a list, the commands of the containers of a run, as the fake `docker` records them, carry the label
   `charter-local-queue=<the label of the list>`; outside a list they carry no label and are the same as before.
   test: `tests/test_local_queue.py::Label.test_the_containers_of_a_list_carry_its_label`
6. The parser refuses `--queue` with `--issue`, `--review`, `--answer`, or `--verdict`, and a number given twice; a
   refused start of an issue stops the list with exit code 1 and leaves it `not started`; an exit code 2 of a step
   stops the list with exit code 2; and the program calls no `gh issue edit`, no `gh issue comment`, and no `gh api`
   that writes.
   test: `tests/test_local_queue.py::Refusal.test_the_list_refuses_wrong_forms_and_writes_nothing_to_the_tracker`
7. Both manifests name the same version after 0.3.67; `docs/product.md` names `--queue` and `--stop`;
   `docs/contract.md` names `--queue`, `--stop`, `queue.json`, and `queue.stop`; and `docs/decisions.md` has a row
   that names the list of a local run and its stop.
   test: `tests/test_local_queue.py::Texts.test_the_version_and_the_documents`
8. The existing tests still pass, among them the tests of the local run, of its review, of its answers, and of its
   verdict.
   command: `python3 -m unittest discover -s tests`
9. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
10. The product test passes. Its new scenario "a list of issues of a local run" shows the change: with the clone,
   the bare origin, and the folder of the scenario "a local run", a fake `gh` and a fake `docker` on the path, and a
   contract of the person whose tier has the approver `agent` and `review.code_blocks` true,
   `charter-local --queue` with two issues runs them in order, prints one line for each, writes `queue.json` in the
   folder of the person, and leaves the clone with no change; with a `queue.stop` in the folder before the second
   issue, it prints `not started` for the second, and the same command then continues it.
   command: `python3 tests/product.py`

## Manual checks

11. On a Linux computer with `docker`, `gh` logged in as the person, and a token of Claude, with a list of two ready
   issues, `charter-local --queue` runs the first to the merge or to a person, then the second; `charter-local --stop`
   from another terminal during the work of an agent ends its container and starts no new step; after a restart of the
   computer the same command continues the list; the tracker shows no new label, milestone, or comment. who: the
   leader, on the computer of the leader. Not automatic: the check needs a container tool, a network, a real code
   host with a login, and a model, and a run of an agent has none of them.
