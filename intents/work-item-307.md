# Intent: the program of a local run uses the result of the check commands of a commit again, and does not run them a second time on the same commit

Work item: #307. Approval: the merge of the change request that carries this file and its code.

## Goal

The program of a local run uses the result of the check commands of a commit again, and does not run them a second
time on the same commit.

## In scope

- The reason, from the issue: a session measured one cycle of a real repo, 59 minutes; the check commands ran four
  times, about 7 minutes each, and three of these runs were on the same commit. In one round of 56 issues the check
  commands took 46 percent of a cycle with no stop. The files of a commit do not change, so a second run on the same
  commit proves nothing new. Two places of `charter/scripts/charter_local.py` cause it:
  1. the answer step (`answer_once`) runs the check commands (`checks`) before it looks if the answer changed a path;
     an answer that changed no path makes no commit, and the head commit passed the check commands in the step
     before;
  2. the verdict (`verdict`, through `check_results`) runs the check commands on the head commit, which the run, the
     turn on the main branch, or the last answer checked already.
- The kept result. Each time the program runs the check commands on a commit (the run step, the private-material
  turn of the run step, the turn on the main branch, an answer, the verdict, the merge part, and the step of a group),
  it keeps the result: the commit, the list of the check commands of the contract, the kind of the isolation, and for
  each command `pass` or `fail`, its seconds, the step that ran it, and the time. The place is under the folder of the
  person (`start.folder`), where no agent reaches it, so an agent cannot write a result; the plan names the folder,
  the file name, and the form (for example one JSON file for each commit). A file that cannot be read, or that does not
  hold the form, is no kept result: the commands run, and the program does not stop for it.
- The program keeps a result only when the files of the work tree are the files of the commit when the commands run.
  The plan shows this for each place (the commit made, then `tidy`, then the commands; or the detached head commit);
  at a place where the plan cannot show it, the result is not kept. The test of a clean work tree is
  `git status --porcelain`: a file that git ignores is not seen by it.
- The use. The program uses a kept result again only when each of these holds: the commit is the same; the list of the
  check commands of the contract is the same, in the same order; the kind of the isolation is the same; and each
  command has the result `pass`. A result with one `fail` is never used again: the commands run, and their new result
  is kept.
- The two places that use a kept result:
  - an answer that changed no path (no commit) runs no check command when a kept result of the head commit holds; the
    gate of the boundary and the rest of the answer run as today. An answer with a new commit runs the check commands
    on it as today, and keeps the result;
  - the verdict uses the kept result of the head commit for its results (`pass` for each command), in place of
    `check_results`, when one holds; else it runs the commands as today. The check commands on a new commit, as the
    merge of the main branch into the head commit in the merge part, in the step of a group, or in the update of the
    verdict, run as today.
- Each place that uses a kept result prints one line for each command, in place of the line of its run, that names
  the command, the commit, the step that ran it, and that it did not run again, for example
  `check: <command>: pass on <commit>, kept from the step <step>; not run again`; the plan names the form. The record
  of the answer (`AnswerRecord`) and the evidence record of the verdict (in `evidence/`) say for each command if it ran
  or came from a kept result, in a field that the plan names; a record of today with no such field reads as today.
- With the flag of the lines on, a step works in a copy, and a later step can work in another copy: the kept result is
  under the folder of the person, not in a copy, so it holds across copies.
- The measure of a list (work-item-303): the runs of the check commands that ran count as today (the entry `check`);
  each kept result that a step used is an entry of its own kind, counted apart in the measure file, in the line
  `measure: #N: ...`, and in the line `measure: the list: ...`; the plan names the kind and the words.
- This work item changes what a local run does with both flags of the lines off, and also with them on. Each test that
  expects a run of the check commands at one of the two places gets its new expected result, and the change request
  names each such test with one line. Each other test passes with no change of its expected result.
- The documents: `docs/contract.md`, in "The answers of a local run", "The verdict of a local run", and the part of
  the measure of "The list of a local run", describes the kept result, its place, when it is used, its printed line,
  the field of the records, and that a failed result is never used again, with the new version. `docs/decisions.md`
  holds one row in its group (the plan names the group) with the choice (a kept result of the check commands, keyed by
  the commit, the list of the commands, and the kind of the isolation, only of passes, in the folder of the person) and
  its reason (three of four runs of a measured cycle were on the same commit). `docs/product.md` says that a local run
  does not run the check commands a second time on a commit that passed them. The help of `charter-local` (the
  docstring of `charter/scripts/charter_local.py`) names the kept result in short.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.18.
- A new test file `tests/test_kept_result_of_the_check_commands_of_a_local_run.py`, with the stand-in tools of
  `tests/test_local_answer.py`, `tests/test_local_verdict.py`, and `tests/test_lines_of_a_local_run.py` (fake `gh`,
  fake `docker`, and a check command that writes a line to a file for each run, so a test counts the runs); and a new
  scenario of the product test `tests/product.py`, "the kept result of the check commands of a local run".

## Out of scope

- The second read of the reviewer after an answer that changed no path.
- A kept result for the run on the code host: there the workflow `tests` runs the check commands one time for each
  pushed commit, and the verdict reads that result.
- A field of the contract that turns the kept result off.
- A kept result across two folders of a person.
- A kept result in place of the run of the check commands on a new commit: the run step, the turn on the main branch,
  an answer with a commit, the merge part, and the step of a group run them as today.
- A change of the contract `charter.toml`, of `AGENTS.md`, of a workflow under `.github/`, or of an intent file. A run
  does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests count the runs of a check command by the lines
that the stand-in check command writes, not by a time.

## Automatic checks

1. A local run, an answer that changed no path, and the verdict on the same head commit: the stand-in check command
   runs one time for the run step, and no time in the answer and in the verdict; the answer and the verdict each print
   one line for each command that names the commit, the step `run`, and that it did not run again; the verdict ends as
   today.
   test: `tests/test_kept_result_of_the_check_commands_of_a_local_run.py::Use.test_the_answer_and_the_verdict_use_the_result_of_the_head_commit`
2. An answer with a new commit runs the check commands on it, and the verdict on that commit then uses its kept result
   and runs none.
   test: `tests/test_kept_result_of_the_check_commands_of_a_local_run.py::Use.test_a_new_commit_runs_the_commands_and_the_verdict_uses_its_result`
3. A kept result with one `fail` on the head commit: the answer and the verdict run each command again, and the new
   result is kept.
   test: `tests/test_kept_result_of_the_check_commands_of_a_local_run.py::Use.test_a_failed_result_is_never_used_again`
4. A kept result of the same commit with another list of check commands, with the commands in another order, or with
   another kind of the isolation: the commands run. A kept file that cannot be read or does not hold the form: the
   commands run, and the step ends as today. An untracked file in the work tree at the start of the run step: the
   commands run, and no result of the commit is kept (no file `check-results/<commit>.json`).
   test: `tests/test_kept_result_of_the_check_commands_of_a_local_run.py::Key.test_another_list_or_isolation_or_a_bad_file_runs_the_commands`
5. The kept result is under the folder of the person, with the commit, each command with `pass` or `fail`, its
   seconds, the step, and the time; no file of it is under the clone or under a copy.
   test: `tests/test_kept_result_of_the_check_commands_of_a_local_run.py::Place.test_the_result_is_kept_in_the_folder_of_the_person`
6. The check commands of the merge part on the merge of the main branch into the head commit run as today, also when a
   kept result of the head commit holds.
   test: `tests/test_kept_result_of_the_check_commands_of_a_local_run.py::New.test_the_merge_of_the_main_branch_runs_the_commands`
7. The record of an answer and the evidence record of the verdict say for each command if it ran or came from a kept
   result; a record of today with no such field reads as today.
   test: `tests/test_kept_result_of_the_check_commands_of_a_local_run.py::Records.test_the_records_say_if_each_command_ran_or_was_kept`
8. With `[lines] on = true`, the run step in one copy and the verdict in another copy of the same issue: the verdict
   uses the kept result and runs no check command.
   test: `tests/test_kept_result_of_the_check_commands_of_a_local_run.py::Copies.test_the_kept_result_holds_across_copies`
9. With `[lines] on = true`, the measure file and the lines `measure: #N: ...` and `measure: the list: ...` count the
   runs of the check commands that ran and the kept results that were used apart.
   test: `tests/test_kept_result_of_the_check_commands_of_a_local_run.py::Measure.test_the_measure_counts_runs_and_kept_results_apart`
10. Both manifests name the same version after 0.5.18; `docs/contract.md` names the kept result, that a failed result
    is never used again, and that version; `docs/decisions.md` holds the row of the kept result; `docs/product.md` and
    the help of `charter-local` name the kept result.
    test: `tests/test_kept_result_of_the_check_commands_of_a_local_run.py::Texts.test_the_version_and_the_documents`
11. The existing tests still pass. Only a test that expects a run of the check commands in an answer with no commit or
    in the verdict on a head commit that passed them changes its expected result, and the change request names each
    one; a check of a version that names 0.5.18 alone may take that version or a later one.
    command: `python3 -m unittest discover -s tests`
12. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
    patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
13. The product test passes. Its new scenario "the kept result of the check commands of a local run" shows the change:
    with the clone, the bare origin, and the folder of the scenario "a local run", and its fake `gh` and fake `docker`
    on the path, a run, an answer that changes no path, and the verdict of one issue: the check commands run one time,
    the answer and the verdict print the line of the kept result, the evidence record says that each command came from
    a kept result, and the clone stays on `main` with no change. The scenarios "a local run", "the answers of a local
    run", "the verdict of a local run", "the measure of a list of a local run", and "the merge line of a local run"
    still pass.
    command: `python3 tests/product.py`

## Manual checks

14. On a test repo of a person with slow check commands, one cycle of one issue, a list on one line, and a list on
    several lines with the flags of the lines off and on: the check commands run no second time on the same commit,
    the time of a cycle falls by about the time of the runs that were saved, and the file of the measure counts the
    kept results apart. who: the leader, on a computer with the isolation of the contract of the person. Not automatic:
    the check needs a real code host, a network, a model, and the sandbox runtime or a container engine, which a run
    of an agent does not have.
