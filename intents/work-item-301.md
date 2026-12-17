# Intent: with the flag of the lines on, the work of a run that did not reach the code host stays for a person after the copy goes, and a copy shares no file with the clone

Work item: #301. Approval: the merge of the change request that carries this file and its code.

## Goal

With the flag of the lines on, the work of a run that did not reach the code host stays for a person after the program
removes the copy, and a copy shares no file with the clone.

## In scope

- The reason, from the issue: two points from the read of the change request of the copies (work-item-292), recorded
  on the issue of the small points of this milestone; the leader decided on 2026-12-17 that one work item holds both.
  1. Lost work. A run that fails after the agent (a failed check command, the gate of the boundary, a failed push)
     keeps the changes of the agent as a commit on the local branch `run/<N>`, and a failed answer keeps its commit on
     a branch `run/<N>-answer-<stamp>`. With the flag on these branches are in the copy, and the program removes the
     copy, so the paid work of the agent is lost.
  2. Shared files. `git clone --local` gives a copy the object files of git as hard links to the files of the clone,
     and the removal of a copy changes the permissions of a file when its first try fails; for a hard link that
     change shows in the clone, against the rule of the flag that no command changes the clone.
- The save before a removal. Before the program removes a copy that it made (at the end of a command alone, at the end
  of a list, a stop, a refused start, a step that cannot run, a Ctrl-C, or a SIGTERM), it saves each local branch of
  that copy whose commit no ref of `refs/remotes/origin/` of the copy holds, after the fetches that the steps made:
  - One file for each copy, in a folder `kept/` of the folder of the person, named by the name of the copy
    (`kept/<stamp>-<pid>.bundle`), a bundle of git (`git bundle create`) that holds each such branch; plain git reads
    it with no network.
  - The folder of the person stays closed to the agent: with the kind `sandbox-runtime` and with the kind `container`,
    the agent reaches no file of `kept/`, as for each other file of that folder today.
  - For each saved branch one line on the screen, in the form that the plan names, that holds the issue (`#N`, read
    from the name of the branch `run/<N>` or `run/<N>-answer-<stamp>`), the branch, the path of the file, and the one
    git command that brings the branch into a clone, `git fetch <file> <branch>:<branch>`. A branch whose name holds
    no number of an issue is saved too, and its line names no issue.
  - A copy with no such branch writes no file; a list whose issues are each merged writes no file under `kept/`, so
    the branch of an issue that the code host merged is not saved.
- The list: the summary at the end names the file of `kept/` on the line of each issue whose branch is in it (the
  line of today, then `; kept: <file>`), and `queue.json` holds the path of that file on the issue, in a field `kept`;
  an issue with no saved branch has no such field, so a `queue.json` of today reads as today. With two lines or more,
  each line has its own copy and so its own file.
- The stale copies: the same save runs before the removal of a copy of `copies/` whose program no longer lives, by the
  next command with the flag on, with the same lines, before the line of today that names the removed copy.
- A failed save: when the save of a copy fails (a failed `git bundle`, a failed write into `kept/`), the copy stays,
  one line says that its work could not be saved and names the copy, and the program removes no copy whose work it
  could not save. The exit code of the command stays the one of its work. The next command with the flag on tries the
  save of that copy again as for a stale copy.
- A copy with no shared file: the program makes a copy with no hard link to a file of the clone (for example `git clone
  --local --no-hardlinks`, or another way that the plan names), so the copy holds its own object files, with no network
  and no alternates, as today. The line `copy: <path>: made in <seconds> seconds` stays, so the cost of the copy shows.
- The removal: the program never changes the permissions of a file or folder outside a copy that it made: the second
  try of the removal changes only paths in the copy, not the folder `copies/` and not the target of a symbolic link.
- With the flag off or absent, each command of `charter-local` does what it does today, with the same calls of `git`,
  and each test that exists passes with no change of its expected result; no command reads or writes `kept/`.
- The documents: `docs/contract.md`, in "The list of a local run" (the paragraph of the flag of the lines), says where
  the kept work is, the form of the file, the line on the screen, how a person reads it (the git command), that a
  person removes the files of `kept/` and the program never does, the failed save, the copy with no shared file and its
  cost, with the new version; it no longer says that a kept local branch goes with the copy. The help text of
  `charter-local` (the docstring of `charter/scripts/charter_local.py`) says the same in short. `docs/decisions.md`
  holds one row in the group B with the choice (a bundle of git in `kept/` of the folder of the person, a copy with
  its own object files) and its reason (no lost work of a paid run, no change of the clone through a hard link).
  `docs/product.md` says that with the flag on the work of a run that did not reach the code host stays for a person.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.13, and "The list of a local run" names that version for the kept work.
- A new test file `tests/test_kept_work_of_a_local_run.py`, with the stand-in tools of
  `tests/test_copies_of_a_local_run.py` and `tests/test_lines_of_a_local_run.py` (the fake step program, fake `gh`, and
  fake `docker`), and a new scenario of the product test `tests/product.py`, "the kept work of a local run".

## Out of scope

- A step of the program that continues from a kept branch.
- The changes of an agent that a stop ended before the commit of the program: they go, as with the flag off.
- A removal of the files of `kept/` by the program.
- The local main branch of a copy that a line uses for a second issue: a small point of this milestone.
- A removal between two issues of a list, and a folder that the caller gave.
- The run on the code host, and the workflows.
- A change of the template of the contract of a person, `charter/templates/person.toml`.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests of a list that runs wait for files that the
stand-in steps write, not for a time, so that they do not fail under load.

## Automatic checks

1. With the flag on, `--issue N` whose stand-in step leaves a commit on the local branch `run/<N>` of the copy and
   fails before the push: the copy goes, one file is under `kept/`, the screen holds one line with `#N`, `run/<N>`,
   the path of the file, and `git fetch`; that command, run in a new clone with no network, gives the branch `run/<N>`
   at the commit of the step.
   test: `tests/test_kept_work_of_a_local_run.py::Kept.test_the_branch_of_a_failed_run_is_kept_when_the_copy_goes`
2. With the flag on, a failed `--answer` whose commit stays on `run/<N>-answer-<stamp>`: the file under `kept/` holds
   that branch, and its line names `#N` and the branch.
   test: `tests/test_kept_work_of_a_local_run.py::Kept.test_the_branch_of_a_failed_answer_is_kept`
3. With the flag on, a list whose issues are each merged, and a command alone that pushed its branch: no file under
   `kept/`, and no line of a kept branch.
   test: `tests/test_kept_work_of_a_local_run.py::Kept.test_a_copy_with_no_unsaved_branch_writes_no_file`
4. With the flag on, a list of two issues, one merged and one whose step fails after a commit of the agent, with one
   line and with two lines alike: the summary names the file on the line of the failed issue only, `queue.json` holds
   `kept` on that issue only, and no folder under `copies/` stays.
   test: `tests/test_kept_work_of_a_local_run.py::List.test_the_summary_and_the_state_name_the_kept_file`
5. With the flag on, a copy of `copies/` with a branch that origin does not hold and a process id that no longer
   lives: the next command saves its branch into `kept/`, prints its line, and then removes the copy.
   test: `tests/test_kept_work_of_a_local_run.py::Stale.test_a_stale_copy_is_saved_before_it_goes`
6. With the flag on and a save that fails (the test makes `kept/` a file, or a fake `git bundle` that fails): the copy
   stays, one line names the copy and says that its work could not be saved, the exit code is the one of the work, and
   a later command with a working save saves it and removes it.
   test: `tests/test_kept_work_of_a_local_run.py::Failed.test_a_copy_whose_work_could_not_be_saved_stays`
7. With the kind `sandbox-runtime`, the settings of a step keep `kept/` closed to the agent; with the kind
   `container`, no mount shows it.
   test: `tests/test_kept_work_of_a_local_run.py::Isolation.test_the_agent_reaches_no_kept_file`
8. With the flag on, each file under `.git/objects` of a copy has a link count of 1 and an inode that no file of the
   clone has, and the line `made in <seconds> seconds` is printed.
   test: `tests/test_kept_work_of_a_local_run.py::Copy.test_a_copy_shares_no_file_with_the_clone`
9. The removal of a copy with read-only files and folders, and with a symbolic link to a read-only file of the clone:
   the copy goes, and the mode of each file and folder of the clone, of the target of the link, and of `copies/` is the
   one before.
   test: `tests/test_kept_work_of_a_local_run.py::Removal.test_the_removal_changes_no_permission_outside_the_copy`
10. With the flag off and with no table `[lines]`, a failed run keeps its branch in the clone as today, and no folder
    `kept/` is made.
    test: `tests/test_kept_work_of_a_local_run.py::Off.test_with_the_flag_off_nothing_is_kept_in_the_folder`
11. Both manifests name the same version after 0.5.13; "The list of a local run" of `docs/contract.md` names `kept/`,
    `git fetch`, that a person removes the files, and that version; `docs/decisions.md` holds one row in the group B on
    the kept work; the help of `charter-local` names `kept/`; `docs/product.md` names the kept work.
    test: `tests/test_kept_work_of_a_local_run.py::Texts.test_the_version_and_the_documents`
12. The existing tests still pass, among them the tests of the copies, the list, the lines, the add, and the needs of a
    local run; no expected result changes, except that a check of a version that names 0.5.13 alone may take that
    version or a later one, and a check of the text that a kept local branch goes with the copy.
    command: `python3 -m unittest discover -s tests`
13. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
    patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
14. The product test passes. Its new scenario "the kept work of a local run" shows the change: with the clone, the bare
    origin, and the folder of the scenario "a local run", a contract of the person with `[lines] on = true`, and the
    fake `gh` and fake `docker` of the scenario "a list of issues of a local run", a list of two issues where the step
    of one fails after a commit of the agent: the other is merged, the summary names the file of `kept/` on the line of
    the failed issue, no folder under `copies/` stays, the clone stays on `main` with no change, and the printed `git
    fetch` command brings the branch of the failed issue into a new clone. The scenarios "the copies of a local run",
    "the lines of a local run", "an add to a local run", and "the needs of a local run" still pass.
    command: `python3 tests/product.py`

## Manual checks

15. On a real repo of a person, with `[lines] on = true`, a run whose check command fails after the agent: the copy
    goes, the line names a file of `kept/`, and its `git fetch` command brings the branch with the work of the agent
    into the clone of the person; the person removes the file. who: the leader, on a computer with the isolation of the
    contract of the person. Not automatic: the check needs a real code host, a network, a model, and the sandbox
    runtime or a container engine, which a run of an agent does not have.
