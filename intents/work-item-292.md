# Intent: with the flag of the lines on, a local run works in a copy of the repo that the program makes and removes

Work item: #292. Approval: the merge of the change request that carries this file and its code.

## Goal

With the flag of the lines on, the program makes the copy of the repo for a list of a local run and removes it at the
end, and each later step works with no kept copy.

## In scope

- The reason, from the issue: a session worked through 56 issues of a real repo with five clones, one for each line
  of runs. The program cleans a clone between two runs and never removes it, and five clones of about 430 MB each
  stayed on the disk until a person saw them. Only the program knows which copy it made, and only the program of a
  list knows that the list ended. The same report showed that a later step (`--review`, `--answer`, `--verdict`) ran
  many times in another clone than the run, with the branch taken from the code host, so a later step does not need
  the clone of the run. The leader decided on 2026-12-16 that the change is behind a flag, off without a value.
- The field `lines.on` of the contract of a person, kind `flag`, in `charter/schema/contract.toml` and in the field
  table of `docs/contract.md`. Without a value: false. A value that is not a flag fails the contract checks, and the
  message names the field. `charter-person` writes the contract as today: a contract with no table `[lines]` reads as
  before.
- With the flag off or absent, each command of `charter-local` does what it does today, with the same calls of `git`,
  of `gh`, and of the isolation, and each test that exists passes with no change of its expected result.
- With the flag on:
  - `--root CLONE` names the source of each copy. No command of `charter-local` changes a file of the work tree, a
    local branch, `HEAD`, or the index of that clone. A change in the work tree of the clone does not refuse a command
    and does not reach a copy: the checks of a clean work tree and of an existing branch `run/<N>` of the start read
    the copy.
  - A copy lives under one folder that the program owns in the folder of the person, `copies/`, one folder for each
    copy, whose name holds the time of its start and the process id of the program that made it. The program removes
    only a folder of `copies/` that it made; it removes no folder that the caller gave.
  - `--queue` makes one copy at the start of the list and runs each step of each issue in it: the steps of the list
    make no copy of their own. Between two issues it cleans the copy as it cleans the clone today. It removes the copy
    when the program of the list ends: the list is finished, a stop (`--stop` or `queue.stop`), a refused start of an
    issue, a step that cannot run, a Ctrl-C, or a SIGTERM.
  - A command outside a list (`--issue N` alone, `--review`, `--answer`, `--verdict`) makes a temporary copy, works in
    it, and removes it at its end, also after a refusal, a failure, a Ctrl-C, or a SIGTERM. A later step takes the
    branch of the change request, `run/<N>`, from the code host (`origin`), as `--review` fetches it today.
  - The continue of a list after a stop works in a new copy: an issue `at answer` or `at verdict` takes its branch
    from the code host.
  - A copy of a program that no longer lives (a kill, a restart of the computer) is removed by the next command of
    `charter-local` with the flag on for the same folder of the person, before its work, with one line that names the
    path of the copy. A copy of a program that lives is never removed by another program.
  - A copy is a whole repo of its own: its `.git` is a folder in the copy, with no link to the git data of the clone
    (no `objects/info/alternates`, no `.git` file that points to the clone), so git works in it when the copy is the
    one folder of the repo that the isolation shows to the agent. The URL of its remote `origin` is the URL of the
    remote `origin` of the clone, so the push and each command of `gh` reach the same repo. The plan names how the copy
    gets its git data: with the network from the remote, or from the local clone.
  - The agent of a run reaches its copy and no record. With the kind `container`, the copy is the one mount of the
    repo, with its `.git` read only, as the clone is today. With the kind `sandbox-runtime`, the settings close the
    folder of the person for reads as today and open again the copy only; writes go into the copy, never into its
    `.git`. `records/`, `reviews/`, `evidence/`, `queue.json`, and the contract stay closed to the agent.
  - The program prints one line for each copy that it makes, with its path and the time that the copy took, in
    seconds; `queue.json` holds the path and that time of the copy of the list.
- The documents: `docs/contract.md` describes the field in the field table, the flag, the copies, the folder
  `copies/`, and who removes a copy, in "The setup of a local run with the sandbox runtime" and in "The list of a local
  run"; the help of `charter-local` names the flag for `--root`; `docs/decisions.md` holds one row in the group B with
  the choice and its reason; `docs/product.md` says that with the flag on a local run works in a copy that the program
  makes and removes.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.9; the row of the field in the field table names that version as the version of the core.

## Out of scope

- More than one line, and the number of lines: the next work item.
- A removal of a copy between two issues of a list.
- A removal of a folder that the caller gave, among them the clone that `--root` names.
- Installed packages or build results that stay from one copy to the next.
- The run on the code host, and the workflows.
- `charter-container checks`, which runs the check commands in the clone as today.
- A change of the template of the contract of a person, `charter/templates/person.toml`.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The schema holds `lines.on` with the kind `flag`; a contract of a person with `[lines] on = true` passes the
   contract checks, one with a value that is not a flag fails them with a message that names `lines.on`, and one with
   no table `[lines]` reads the flag as false.
   test: `tests/test_copies_of_a_local_run.py::Field.test_the_flag_is_a_field_of_the_contract_of_a_person`
2. With the flag absent and with the flag false, `charter-local --issue N`, `--review`, and `--queue` with fake `gh`
   and fake `docker` make no folder `copies/`, work in the clone, and give the same calls of `git`, `gh`, and the
   container tool as today.
   test: `tests/test_copies_of_a_local_run.py::Off.test_with_the_flag_off_each_command_works_in_the_clone`
3. With the flag on, `--queue` with two issues makes one copy at its start, prints one line with its path and its time
   in seconds, writes that path and that time into `queue.json`, runs each step of both issues with the root of that
   copy, makes no second copy, and leaves no folder under `copies/` at its end.
   test: `tests/test_copies_of_a_local_run.py::Queue.test_the_list_makes_one_copy_and_removes_it_at_its_end`
4. With the flag on, the copy of a list is removed at a stop by `queue.stop`, at a Ctrl-C, and at a SIGTERM of the
   program of the list, and after a refused start of an issue and a step that cannot run.
   test: `tests/test_copies_of_a_local_run.py::Queue.test_the_copy_goes_at_a_stop_a_ctrl_c_and_a_sigterm`
5. With the flag on, `--issue N` alone, `--review`, `--answer`, and `--verdict` each make a temporary copy, work in it,
   and leave no folder under `copies/` at their end, also after a refusal and a failed step; the later steps take
   `run/<N>` from the bare origin of the test, with no local branch `run/<N>` in the clone.
   test: `tests/test_copies_of_a_local_run.py::Alone.test_each_command_alone_makes_and_removes_a_temporary_copy`
6. With the flag on, the clone that `--root` names keeps its `HEAD`, its local branches, its index, and its work tree
   after a run, a review, an answer, a verdict, and a list; a clone with an uncommitted file is not refused, and the
   file reaches no copy.
   test: `tests/test_copies_of_a_local_run.py::Clone.test_no_command_changes_the_clone`
7. With the flag on, the same command continues a list after a stop in a new copy: an issue `at answer` takes
   `run/<N>` from the origin, and the copy of the stopped list is no longer there.
   test: `tests/test_copies_of_a_local_run.py::Queue.test_the_continue_works_in_a_new_copy`
8. A folder under `copies/` whose process id no longer lives is removed by the next command with the flag on, with
   one line that names its path; a folder whose process id lives, a child process of the test, stays.
   test: `tests/test_copies_of_a_local_run.py::Stale.test_a_copy_of_a_program_that_no_longer_lives_is_removed`
9. A copy has `.git` as a folder, no `objects/info/alternates`, and the URL of `origin` of the clone; after the clone
   is moved to another path, `git status`, `git log`, and `git fsck --connectivity-only` pass in the copy.
   test: `tests/test_copies_of_a_local_run.py::Copy.test_a_copy_is_a_whole_repo_of_its_own`
10. With the kind `container`, the command of the container mounts the copy as the one folder of the repo, with its
    `.git` read only, and mounts no other folder of the folder of the person; with the kind `sandbox-runtime`, the
    settings close the folder of the person for reads, open the copy again for reads and writes, and keep `.git` of
    the copy, `records/`, `reviews/`, `evidence/`, and `queue.json` closed.
    test: `tests/test_copies_of_a_local_run.py::Isolation.test_the_agent_reaches_its_copy_and_no_record`
11. Both manifests name the same version after 0.5.9; the field table of `docs/contract.md` names `lines.on` with that
    version; "The setup of a local run with the sandbox runtime" and "The list of a local run" name the flag,
    `copies/`, and who removes a copy; `docs/decisions.md` holds a row on the copies; the help of `charter-local`
    names the flag; `docs/product.md` names the copy that the program makes and removes.
    test: `tests/test_copies_of_a_local_run.py::Texts.test_the_version_and_the_documents`
12. The existing tests still pass with no change of their expected results, among them the tests of the local run,
    of the list of a local run, of the review, of the answers, and of the verdict of a local run.
    command: `python3 -m unittest discover -s tests`
13. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the
    text-checked patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
14. The product test passes. Its new scenario "the copies of a local run" shows the change: with the clone, the bare
    origin, and the folder of the scenario "a local run", a contract of the person with `[lines] on = true`, and the
    fake `gh` and fake `docker` of the scenario "a list of issues of a local run", `charter-local --queue` with two
    issues prints the line of the copy with its time, merges both, leaves no folder under `copies/`, and leaves the
    clone on `main` with no change and no branch `run/<N>`; then `charter-local --review --issue <n>` on an open change
    request makes and removes its own copy. The scenarios "a local run" and "a list of issues of a local run" still
    pass with the flag off.
    command: `python3 tests/product.py`

## Manual checks

15. On a real repo of a person, with `[lines] on = true`, a list of at least two issues runs to its end with the
    isolation of the contract, once with the kind `sandbox-runtime` and once with the kind `container`; the clone shows
    no change and no new branch, and `copies/` of the folder of the person is empty at the end. Then a list stopped by
    a kill of its program with SIGKILL leaves its copy, and the next command of `charter-local` removes it with one
    line. who: the leader, on a computer with the isolation of the contract of the person. Not automatic: the check
    needs a real code host, a network, a model, the sandbox runtime or a container engine, and a kill of a real run,
    which a run of an agent does not have.
