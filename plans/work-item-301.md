# Plan: with the flag of the lines on, the work of a run that did not reach the code host stays for a person after the copy goes, and a copy shares no file with the clone (#301)

Intent: `intents/work-item-301.md`, checks 1 to 15.

## The design

The save. A new function `save_copy(folder, path)` in `charter/scripts/charter_local.py` runs before each removal of a
copy by the program, in `remove_copy` (the end of a command alone, the end of a list, a stop, a refused start, a step
that cannot run, a Ctrl-C, a SIGTERM) and in `remove_stale` (a copy whose program no longer lives).

- Git runs with `--git-dir <copy>/.git`, so a folder that is no repo never reaches a repo above it. A copy whose `.git`
  has no `HEAD` file or no `objects` folder holds no branch (a copy whose `git clone` failed, or a folder of a test):
  nothing to save, and the removal goes on as today.
- The branches to save: each ref of `refs/heads/` whose commit `git rev-list -n 1 <ref> --not
  --glob=refs/remotes/origin/*` names, that is, whose commit no ref of `refs/remotes/origin/` holds, after the fetches
  of the steps. A pushed branch (`git push origin run/<N>` moves `refs/remotes/origin/run/<N>`) and the main branch of
  the copy (from `refs/remotes/origin/main` of the clone) are held.
- The file: `kept/<name of the copy>.bundle` of the folder of the person, `git bundle create <file> <ref> ...`, the
  whole history of each such branch, so plain git reads it with no network and with no prerequisite commit.
- One line for each saved branch, before the line of the removal:
  `kept: #<N>: <branch>: <file>: git fetch <file> <branch>:<branch>`, with the file and the refspec
  `<branch>:<branch>` each quoted for the shell, since a branch name can hold signs of the shell; the issue is read
  from the name `run/<N>` or `run/<N>-answer-<stamp>`; for a branch with no number: `kept: <branch>: <file>: git fetch ...`.
- A failed save (the folder `kept/` cannot be made, a failed `git for-each-ref`, `git rev-list`, or `git bundle`): the
  copy stays, one line `copy: <path>: its work could not be saved, the copy stays: <cause>`, and no removal. The exit
  code of the command stays the one of its work. The copy belongs to a program that ended, so the next command with
  the flag on tries it again as a stale copy.
- `remove_copy` returns the saved branches, `(issue, branch, file)`; `remove_stale` prints the same lines before the
  line `copy: <path>: its program <pid> no longer lives: removed`.

The list. `run_list` takes the saved branches of each copy that it removes and writes the path of the file into the
state of each issue whose number a saved branch names, field `kept`; `Queue.write` writes it with the issue, so
`queue.json` holds it; `Queue.set` keeps it; `Queue.open` reads it back on a continue. `Queue.summary` appends
`; kept: <file>` to the line of such an issue. An issue with no saved branch has no field `kept`.

The copy with no shared file: `make_copy` runs `git clone --quiet --local --no-hardlinks`, so the object files are
copied and the copy holds its own; the removal of alternates and the line `copy: <path>: made in <seconds> seconds`
stay.

The removal: `remove_tree` no longer changes the mode of a file. It removes the tree; when something stays, it opens
each folder of the copy for its owner (`u+rwx`), never a symbolic link and never a folder outside the copy (not
`copies/`), then removes the tree again. A file needs no mode of its own to be removed, so a file with a hard link
or the target of a symbolic link keeps its mode.

The flag off: no code path above runs, since only a command with the flag on makes or removes a copy; no command reads
or writes `kept/`.

The isolation: `kept/` is in the folder of the person, which the settings of the sandbox runtime close and no mount of a
container shows; the copy is opened again, `kept/` is not. No change of `charter/scripts/charter_container.py`.

## The files to change

- `charter/scripts/charter_local.py`: `KEPT_DIR`, the messages `kept_line`, `kept_line_bare`, `copy_unsaved`,
  `queue_kept`; `save_copy`; `remove_tree`, `remove_copy`, `remove_stale`, `make_copy`; `Queue.set`,
  `Queue.open`, `Queue.summary`; `run_list`; the docstring (the help) on the kept work and the copy with no shared file.
- `docs/contract.md`: "The list of a local run", the paragraph of the flag of the lines: item 2 (`--no-hardlinks`) and
  item 7 (the kept work), with the version 0.5.14.
- `docs/decisions.md`: one row B29 in the group B; the row B25 says that B29 replaces it in part.
- `docs/product.md`: the work of a run that did not reach the code host stays for a person.
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`: version 0.5.14.
- `tests/test_kept_work_of_a_local_run.py`: new, checks 1 to 11.
- `tests/product.py`: the scenario "the kept work of a local run", after "the needs of a local run"; the fake `docker`
  of the list fails the agent after its change for the branch `run/<FAKE_FAIL_AT>`.
- No existing test changes (check 12): no check reads the text that a kept local branch goes with the copy, and each
  check of a version takes 0.5.14.

## The tests to add

`tests/test_kept_work_of_a_local_run.py`, with the world of `tests/test_copies_of_a_local_run.py` (fake `gh`, fake
`docker`, a clone with a bare origin) and the fake step of `tests/test_lines_of_a_local_run.py`, which here can also
commit on `run/<N>` in its root:

1. `Kept.test_the_branch_of_a_failed_run_is_kept_when_the_copy_goes`: `--issue 9` with an agent that fails after its
   change; one bundle, its line, and its `git fetch` in a new clone gives `run/9` at the commit of the copy.
2. `Kept.test_the_branch_of_a_failed_answer_is_kept`: `--answer` in process, with `answer` replaced by a stand-in that
   commits in the copy and calls the real `keep`, then fails.
3. `Kept.test_a_copy_with_no_unsaved_branch_writes_no_file`: a pushed `--issue 7`, and a list whose issues are merged.
4. `List.test_the_summary_and_the_state_name_the_kept_file`: one line and two lines, one issue merged, one whose step
   commits on `run/<N>` and fails.
5. `Stale.test_a_stale_copy_is_saved_before_it_goes`.
6. `Failed.test_a_copy_whose_work_could_not_be_saved_stays`: `kept` is a file; then removed, and the next command saves.
7. `Isolation.test_the_agent_reaches_no_kept_file`: the settings of the sandbox runtime and the mounts of a container.
7a. `Quoted.test_the_command_of_a_branch_with_signs_of_the_shell_is_quoted`: a branch `a;b$(c)`; a shell (`sh -c
   printf`) reads the arguments of the printed command back as exactly the file and `a;b$(c):a;b$(c)`.
8. `Copy.test_a_copy_shares_no_file_with_the_clone`: link count 1 and no inode of the clone.
9. `Removal.test_the_removal_changes_no_permission_outside_the_copy`.
10. `Off.test_with_the_flag_off_nothing_is_kept_in_the_folder`.
11. `Texts.test_the_version_and_the_documents`.

The product test: "the kept work of a local run" (check 14).
