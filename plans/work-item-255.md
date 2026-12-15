# Plan: a person builds the setup of a local run with the sandbox runtime from the contract document alone, and runs the checks of that setup with one command (#255)

Intent: `intents/work-item-255.md`, checks 1 to 12.

## Steps

1. `charter/scripts/charter_container.py`:
   - A new context manager `check_step(isolation, root, folder, command, create=True)`: the one function that builds
     the step of one check command, for both kinds. The kind `container`: the command of `run_command` with the tool,
     the image of the repo, the hosts, no token, `--check COMMAND`, no tty, and `.git` read only. The kind
     `sandbox-runtime`: `sandbox(...)` with `--check COMMAND` and no token (its folder of a step, no host, `.git`
     closed for writes, `sh -c COMMAND` in the clone).
   - A new subcommand `checks [--print]`: the isolation of the contract (`isolation_of`), the effective contract as
     `charter-local` reads it (`cc.effective_contract`, a failure is a refusal), the commands of `checks.quality`
     (none: a refusal, exit 1, one line that names `checks.quality`), the folders, the user, the tool of the kind
     (exit 2), and the record of the build for the kind `container`; with `--print` no tool and no record are needed.
     Each command: a line `check: <command>`, the step run to its end with its output captured, the output, and the
     line `check: <command>: pass` or `check: <command>: fail (exit code N)`. Each command runs; the exit code is the
     first failing one, else 0. No token is read, no `gh`, no git command. With `--print`: the line `check:` and the
     launch of each step, with no folder of a step.
   - The docstring and the help text name `checks`.
2. `charter/scripts/charter_local.py`: `isolated` builds the step of a check (`--check COMMAND` with no review)
   through `ccont.check_step`, and adds the label of a list to the command of a container as today.
3. `charter/templates/container/entry.sh`: only the comment above the uid and the gid of the owner of the clone: Linux
   with a rootful engine, rootless Docker or Podman, and the Mac (Docker Desktop, the container tool of Apple).
4. `docs/contract.md`: the synopsis line of `checks` and its paragraph in "The isolation of a local run", the sentence
   that a person with the kind `container` builds the image again at this version, and the new part
   `### The setup of a local run with the sandbox runtime` with its seven passages and the sentence on the two fields
   that do not exist.
5. `docs/product.md`: one sentence of the local run on `charter-container checks` and the setup part.
6. `docs/decisions.md`: a row in the group of the row B17, dated 2026-12-15.
7. Both manifests: 0.5.1.
8. `tests/product.py`: the steps "the isolation of a run, the checks of the contract" and "the isolation of a run, the
   checks with the record" in the scenario "the isolation of a run".

## Files

`charter/scripts/charter_container.py`, `charter/scripts/charter_local.py`, `charter/templates/container/entry.sh`,
`charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`, `docs/contract.md`,
`docs/product.md`, `docs/decisions.md`, `tests/test_setup_of_a_sandbox_run.py`, `tests/product.py`,
`plans/work-item-255.md`.

## Tests

`tests/test_setup_of_a_sandbox_run.py`, a new file, with the stand-in `srt` of
`tests/test_isolation_of_a_local_run.py` and the fake `gh` and `docker` of `tests/test_local_run.py`, and stand-ins of
`gh` and `claude` that log each call. Classes: `Checks` (checks 1 to 7) and `Texts` (checks 8 and 9; check 9 compares
the lines of `entry.sh` that are not comments with the base commit, read with `git show`, or with a copy of those
lines in the test when the history is absent). The product test gets the two steps of check 12. The existing tests
must still pass (check 10), and the quality commands of the contract (check 11).
