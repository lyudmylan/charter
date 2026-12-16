# Plan: with the flag of the lines on, a local run works in a copy of the repo that the program makes and removes (#292)

Intent: `intents/work-item-292.md`, checks 1 to 14.

## How the copy gets its git data

From the local clone, with no network: `git clone --quiet --local` of the clone into the new folder of the copy.
Git copies `HEAD`, the refs, and `objects/`; on the same file system it makes hard links of the object files, else it
copies them. A hard link is no link to the git data of the clone: an object file never changes, and a move or a
cleanup of the clone leaves the copy whole. The copy has its own `.git` folder, no `.git` file, and no
`objects/info/alternates`: when the clone itself borrows objects through alternates, the copy repacks them into its
own pack (`git repack -a -d`) and removes the file. Then `git remote set-url origin <the URL of origin of the clone>`,
and the git identity of the clone (`user.name`, `user.email`, as git gives them in the clone) goes into the config of
the copy, so each commit of the program is by the same person as today. A change of the work tree of the clone and a
local branch other than the one of `HEAD` do not reach the copy as a branch: the copy checks out the commit of the
`HEAD` of the clone.

## Steps

1. `charter/schema/contract.toml`: the field `lines.on`, kind `flag`, with its note. The contract checks then accept
   `true` and `false`, fail another value with a message that names `lines.on`, and a contract with no `[lines]` has no
   value: false.
2. `charter/scripts/charter_local.py`:
   - The names: `FIELD_LINES_ON = "lines.on"`, `COPIES_DIR = "copies"`, `COPY_VARIABLE = "CHARTER_LOCAL_COPY"` (the
     program of a list gives each step the path of its copy), the messages `copy_made` (`copy: <path>: made in <s>
     seconds`), `copy_stale` (`copy: <path>: its program <pid> no longer lives: removed`), `copy_removed`,
     `copy_failed`, `bad_lines`.
   - `lines_on(contract)`: the flag of the raw contract, `True` only for `true`; a value that is not a flag is a
     refusal that names the field.
   - `COPY_NAME`, the pattern of the name of a copy (`<stamp>-<pid>`), whose group gives the process id;
     `remove_stale(folder)`: each folder of `copies/` whose process id no longer lives is removed, with one line, or
     with the line `copy_left` when it stays; the own process id and a living one stay.
   - `make_copy(folder, clone)`: refuses a clone with no `.git` folder; `git clone --local`, the alternates, the URL
     of `origin`, the identity; prints one line with the path and the seconds; returns the path and the seconds.
     `remove_copy(path)`: removes only a folder of `copies/` of the folder of the person, with read-only files too.
   - `MADE`: the copies that this program made; `main` removes each in its `finally`, so a refusal, a failure, a
     Ctrl-C, and a SIGTERM (turned into a Ctrl-C as today) remove the copy.
   - `check_start`: with the flag on, after the checks of the contract, the folders, the tools, and the token, and
     before the checks of git: in a step of a list (`COPY_VARIABLE` names the given root, a folder of `copies/`), the
     root as it is; else the stale copies go and a new copy is made, and `start.root` is the copy. The checks of
     `.git`, of a clean work tree, and of `run/<N>` read `start.root`. With the flag off nothing changes.
   - `run`, `review`, `answer`, `verdict`: they use `start.root` in the place of the given root, which is the same
     path with the flag off.
   - `Queue`: the fields `copy` and `copy_seconds` in `queue.json`, written only with the flag on.
   - `run_list`: with the flag on, after `Queue.open`, the stale copies go, one copy is made, its path and time go into
     `queue.json`, each step gets `--root <copy>` and `COPY_VARIABLE`, and the copy goes in the `finally` of the list:
     its end, a stop, a refused start, a step that cannot run, a Ctrl-C, or a SIGTERM.
   - The docstring and the help of `--root` name the flag and the copies.
3. `docs/contract.md`: the row of `lines.on` in the field table (version 0.5.10); a paragraph on the flag, `copies/`,
   and who removes a copy in "The setup of a local run with the sandbox runtime" and in "The list of a local run".
4. `docs/decisions.md`: row B25 in the group B: the copy, from the local clone, removed by the program that made it.
5. `docs/product.md`: one sentence: with the flag on, a local run works in a copy that the program makes and removes.
6. Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: 0.5.10.
7. `tests/product.py`: the scenario "the copies of a local run", after "a list of issues of a local run".

## Files

`charter/schema/contract.toml`, `charter/scripts/charter_local.py`, `docs/contract.md`, `docs/decisions.md`,
`docs/product.md`, `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`,
`tests/test_copies_of_a_local_run.py`, `tests/product.py`, `plans/work-item-292.md`.

## Tests

`tests/test_copies_of_a_local_run.py`, a new file, with a clone, a bare origin, the folder of a person written by
`charter-person`, a fake `gh` that serves the issues, the change request of `run/<N>` from the origin, and the merge,
and a fake `docker` that changes the mount of /workspace and prints a complete report for a reviewer. Classes:
`Field` (check 1), `Off` (check 2), `Queue` (checks 3, 4, 7), `Alone` (check 5), `Clone` (check 6), `Stale` (check 8),
`Copy` (check 9), `Isolation` (check 10), `Texts` (check 11). The existing tests must pass with no change (check 12),
the quality commands and the contract checks (check 13), and the product test with its new scenario (check 14).
