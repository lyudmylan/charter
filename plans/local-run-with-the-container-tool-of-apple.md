# Plan: a person runs a local run in a container of the container tool of Apple (#269)

Intent: `intents/local-run-with-the-container-tool-of-apple.md`, checks 1 to 7. Checks 8 and 9 are manual and run on
the Mac of the leader with the real container tool of Apple.

## Steps

1. `charter/templates/container/entry.sh`:
   - One variable holds the proof line, a small shell text: it reads `NoNewPrivs` from `/proc/self/status`; when the
     value is not 1, it prints one line on the error stream and ends with exit code 1.
   - Each of the two `setpriv` calls gets `--no-new-privs`, and starts `sh -c` with the proof line and then `exec` of
     the command: `claude` with the arguments of the container, or `sh -c COMMAND` for the form `--check`.
   - The comment at the head says that the script sets the limit, and that no option of the tool gives it.
2. `charter/scripts/charter_container.py`:
   - `run_command` gives no `--security-opt`. Each other argument stays.
   - `BUILT_FILE = "image.json"`, in the folder of the person. `recipe_hash()` gives the SHA-256 of the three
     templates: the Dockerfile as the template has it, before the toolchain goes in, and the two scripts, each with
     its name.
   - `record_build(folder, isolation)` writes the file with the tool, the image, and the hash. `build` calls it after
     the tool ended with exit code 0, and not with `--print`.
   - `check_built(folder, isolation)`: for the kind `container`, it reads the file and compares the three values. No
     file, a file that is not JSON, or one difference raises a refusal with one line: the image, the tool, and
     `charter-container build`. For the kind `sandbox-runtime` it does nothing.
   - `run` calls `check_built` before it starts the tool, and not with `--print`.
   - The message `built` for the refusal stands in `MSG` with the other messages.
3. `charter/scripts/charter_local.py`: the start of each command that starts a step calls `ccont.check_built` beside
   `ccont.check_folders` and `ccont.check_user`, and gives its refusal as the refusal of the local run. The program
   of a list refuses at its start in the same way, before the first issue.
   `isolation_fields` gives each record the key `isolation_tool`, the tool of the isolation of the contract.
4. `charter/templates/person.toml`: the comment of `isolation.tool` names the two tested values, `docker` and
   `container`, the container tool of Apple. `charter/schema/contract.toml`: the note of `isolation.tool` says the
   same.
5. The documents:
   - `docs/contract.md`, the part of `charter-container`: the limit comes from the entry script, with its proof line;
     the file `image.json`, when the build writes it, and the refusal of a step; the container tool of Apple as a
     tested value, with what it needs and what the tests did not cover.
   - `docs/product.md`: the same in the short form of that document.
   - `docs/decisions.md`: one row at the end of the group of the row of the isolation. The choice: the limit comes
     from the image and a record of the build guards it. The reason: a tool with no option for the limit works with
     no list of tool names, and no image of an older recipe starts without the limit. The other way, an option for
     each tool that has it, keeps a list of tools in Charter.
6. Both manifests: the version 0.5.0.

## Files

`charter/templates/container/entry.sh`, `charter/scripts/charter_container.py`, `charter/scripts/charter_local.py`,
`charter/templates/person.toml`, `charter/schema/contract.toml`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `docs/contract.md`, `docs/product.md`, `docs/decisions.md`,
`tests/test_local_run_with_the_container_tool_of_apple.py`, `tests/built_record.py`, and the tests of today that
start a step of the kind `container` or read the entry script or the run command: `tests/test_container.py`,
`tests/test_isolation_of_a_local_run.py`, `tests/test_local_run.py`, `tests/test_local_review.py`,
`tests/test_local_answer.py`, `tests/test_local_verdict.py`, `tests/test_local_headings.py`,
`tests/test_local_queue.py`, `tests/test_small_points_of_the_local_run.py`, and others that a run of the suite names.
`tests/product.py`, for the record of a build in its scenarios of a local run, and for the steps of the tool
`container` in its scenario "the isolation of a run" (check 7).
`plans/local-run-with-the-container-tool-of-apple.md`.

## Tests

`tests/test_local_run_with_the_container_tool_of_apple.py`, a new file. No test starts a real container tool. A
stand-in `container` on the search path, the fake `docker` of the tests of the local run under that name, writes its
arguments to a log.

- `Commands`, check 1: the printed build and run with `isolation.tool = "container"`; the commands of an agent and
  of a check that `charter-local` gives the stand-in. None holds `--security-opt`; the run of an agent has each other
  argument of today, in the order of today. `ReviewCommand`, check 1, on the fixture of the tests of the review: the
  command of a review. Both classes read the record: it names the tool.
- `Entry`, check 2: the text of the entry script. Each `setpriv` call holds `--no-new-privs` and gives its command
  to `sh -c` with the proof line first.
- `Entry`, check 3: the proof line, read from the script by its variable. With `setpriv --no-new-privs`, the line and
  then `echo` print the word and end with 0. Without `setpriv`, the line ends with 1, prints its line on the error
  stream, and the word is not printed. Skipped when the computer has no `setpriv` or no `/proc/self/status`.
- `Built`, check 4: the build with a stand-in that ends with 0 writes `image.json` with the three values; the recipe
  folder holds its three files only; a stand-in that ends with 1, and `build --print`, write no file.
- `Built`, check 5: for each of the four cases (no file, another tool, another image, another hash),
  `charter-container run` and `charter-local --issue` end with 1 and one line that names `charter-container build`,
  and the log of the stand-in is empty. `run --print` passes with no file. A contract of the kind `sandbox-runtime`
  runs its stand-in with no file.

The tests of today: each fixture of the kind `container` writes the record of a build into the folder of its person
with `record_build`, through one helper, `tests/built_record.py`, so each test of today keeps its subject. A test
of today that reads the `setpriv` call of the entry script reads its new form.
