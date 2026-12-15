# Intent: a person builds the setup of a local run with the sandbox runtime from the contract document alone, and runs the checks of that setup with one command

Work item: #255. Approval: the merge of the change request that carries this file and its code.

## Goal

A person builds the setup of a local run with the sandbox runtime from the contract document alone, and runs the
checks of that setup with one command.

## In scope

- The reason, from the issue: the contract document describes each field and each limit of a local run, but not how
  to build a setup. The first setup of a real repo with the sandbox runtime showed seven gaps (G1 to G7 in the
  comments of the issue of 2026-12-14 and 2026-12-15). Five of them are missing sentences of the document. One is a
  missing command: no command runs only the check commands of a contract of a person, so the person who built that
  setup wrote a helper script. The leader decided on 2026-12-15 that the session that works on a repo owns the setup
  of the local factory for that repo, and that Charter answers its questions.
- One new subcommand of `charter-container` (`charter/scripts/charter_container.py`):

  ```
  charter-container --contract FILE --root CLONE checks [--print]
  ```

  It runs each command of `checks.quality` of the contract of the person, read as `charter-local` reads it at its
  start (the effective contract, with its organization source), in the order of the contract, each in a fresh step
  of the isolation of the contract, exactly as step 5 of "The local run" runs a check: with the kind
  `sandbox-runtime`, `srt` with a folder of its own, no host, `.git` closed for writes, and `sh -c COMMAND` in the
  clone; with the kind `container`, a fresh container of the image with `--check COMMAND`. The same function builds
  the step of a check for `charter-local` and for this subcommand, so the two cannot drift apart.
  - No agent and no token of Claude: no token goes into a step, also when one is set in the environment, and the
    subcommand does not refuse when none is set (the refusal `no_token` of `run` does not hold for it).
  - No code host: it calls no `gh`, needs no login, and reads no issue.
  - No change of a branch: it makes no commit, switches no branch, and does not reset or clean the work tree; it runs
    on the work tree of the clone as it is, so a file of the person that is not committed stays. The branch, the head
    commit, and the output of `git status --porcelain` are the same before and after, except for the files that a
    check command itself writes into the clone.
  - The output: before each command one line `check: <command>`, then the standard output and the error stream of
    that command, then one line `check: <command>: pass` or `check: <command>: fail (exit code <N>)`. A failed command
    does not stop the others: each command runs, so the person sees each result of one setup in one call.
  - The exit code: 0 when each command passes; else the exit code of the first command that fails, in the order of
    the contract. A contract with no command in `checks.quality` is refused, exit code 1, with one line that names
    the field `checks.quality`, and no step starts.
  - The other refusals are those of `run`, with the same lines and exit codes: a contract with no `[person]`, the
    fields of `[isolation]`, the folders, a missing tool of the kind (exit code 2), the user root with the sandbox
    runtime, and, for the kind `container`, a missing or different `image.json` (exit code 1, the line that names
    `charter-container build`).
  - With `--print`, it prints the launch of each check as `run --print` prints the launch of an agent (for the
    sandbox runtime the command, the settings, and the names of the environment, never a value), runs nothing, makes
    no folder of a step, and ends with 0.
  - The end of a step is the end of today: the folder of the step goes, and each process of its group ends, also
    when SIGTERM or SIGINT ends the subcommand (exit code 130).
  - A person uses it to prove a tool folder and each new check line, with the contract or with a copy of it in a
    folder outside the clone, `--contract COPY`.
- The docstring of `charter_container.py` and its help text name the subcommand `checks`.
- `docs/contract.md`, in "The isolation of a local run": the synopsis holds the line of `checks`, and one paragraph
  says what it runs, what it does not do (no agent, no token, no code host, no change of a branch), its output, its
  exit codes, and its refusals, as above.
- `docs/contract.md`, one new part right after "The isolation of a local run", with the heading
  `### The setup of a local run with the sandbox runtime`, and one short passage for each point below:
  1. The environment of a step is new (step 2 of the sandbox runtime): no variable of the person but the ones named
     there goes in. Each variable that the tools of the repo need, such as a variable of the home of a tool, comes
     from a wrapper in the check line, `export NAME=VALUE && <command>`, or from a small script that the check line
     calls (gap G6).
  2. A tool folder: a folder outside the clone and outside the folder of the person, such as `~/charter-tools/<repo>`,
     that holds the tools of the repo that are not in the system folders (a toolchain, a package manager, and their
     installed packages), and the wrappers of the check lines. Its path goes into `isolation.read`, so a step can read
     it; a step cannot write it.
  3. A cache that a tool must write: a folder of `isolation.read` is open for reads only, so a tool that writes into
     its cache there fails. The wrapper copies the cache into the temporary folder of the step, `$TMPDIR`, and points
     the tool there with its variable, before the command starts (gap G1).
  4. `~` in a check line names the home folder of the step, since `HOME` is that folder, and not the home folder of
     the person; so the path of a tool in a check line is absolute. In `isolation.read`, `~/` names the home folder of
     the person, since the program reads that field outside the step (gap G3).
  5. A tool that ignores `TMPDIR` and writes into the temporary folder of the user is refused the write: it prints an
     error line, and the check can still pass when the tool goes on without that file. A person reads the output of
     `checks` for such a line, and points the tool to `$TMPDIR` with its own option or variable in the wrapper
     (gap G2).
  6. Build output that git ignores stays in the clone between runs: a local run removes only the files that git does
     not ignore. A check must start from clean build output, so the wrapper removes the ignored build folders of the
     repo before the build, such as with `git clean -fdX -- <folder>` or `rm -rf <folder>` (gap G7).
  7. The order of the work: build the tool folder; copy the contract of the person to a folder outside the clone and
     add the tool folder to `isolation.read` and the check lines of the repo to `checks.quality` of the copy; run
     `charter-container --contract COPY --root CLONE checks` until each check line passes, one new line at a time;
     then ask the person who holds the contract for the change of the contract, with the lines that passed. The
     session that sets the repo up does not change the contract of the person itself.
  The part ends with one sentence that the field for a folder that a step can write and the field for ignored paths
  that a run removes do not exist: the wrapper does both today.
- `charter/templates/container/entry.sh`: the comment above the lines that take the uid and the gid of the owner of
  the clone says what holds on Linux and what holds on a Mac (gap 2 of the draft), in agreement with
  "The isolation of a local run": on Linux with a rootful engine the clone shows the uid of the person, the agent
  takes it, and the files that the agent writes belong to the person; with rootless Docker or Podman the clone shows
  uid 0, the agent runs as `agent`, and cannot write the clone; on a Mac (Docker Desktop, or the container tool of
  Apple) the tool shares the folder of the computer and gives each file that the agent writes to the person on the
  Mac, whatever uid the container shows. Only comment lines change: each line of the script that is not a comment
  stays as it is. The hash of the templates of the recipe changes with it, so a person with the kind `container`
  builds the image again; "The isolation of a local run" says so in one sentence, at the version of this change.
- `docs/product.md`: one sentence of the local run says that `charter-container checks` runs only the check commands
  of the contract of the person in its isolation, and that the contract document has the setup of a local run with
  the sandbox runtime.
- `docs/decisions.md`: one row in the group of the row B17, with the date 2026-12-15: the check commands of a contract
  of a person run alone through a subcommand of `charter-container`, with the same step as a check of a local run and
  no change of a branch, and a setup that needs a variable, a writable cache, or clean build output gets it from a
  wrapper in the check line, with no field of the contract. The reason: the isolation is the place of a step, one
  function for the step of a check keeps the two the same, and a field comes when a second repo needs the same.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same next version after 0.5.0, and the contract document names it at the subcommand.
- New tests in `tests/test_setup_of_a_sandbox_run.py`, with the stand-in `srt` and the stand-in container tool of
  the tests of the isolation of a local run; no test starts a real runtime, a real container tool, or `claude`.
- The product test, `tests/product.py`: new steps in the scenario "the isolation of a run".

## Out of scope

- A field for a folder that a step can write, and a field for ignored paths that a run removes. The wrapper does both
  today; a field comes when a second repo needs the same.
- The order of the lines in the output of a check (gap G4), and a check that prints its lines while it runs (gap 6 of
  the draft).
- The gaps of the draft that hold only for the kind `container`: the input of the image (1), test data in the image
  (5), the base image (7), and the file lock on a shared folder (9).
- A place for the result of the checks in the text of a change request (gap 3 of the draft), and the model of the
  agent of a local run (gap 8 of the draft).
- A guard against a copy from a read folder into a change.
- The setup of a real repo: its session owns it. The proof on a real repo is the check of the milestone, after the
  merge.
- A change of the steps of `charter-local`, of the gates, or of the rules of the isolation, beyond the one shared
  function for the step of a check.
- A change of any file under the closed paths: `charter.toml`, `AGENTS.md`, `CLAUDE.md`, `intents/**`, `.github/**`,
  and `.claude/**`. A change of a workflow file.

## Acceptance checks

Each check proves one sentence of the scope. Each is automatic; this work item has no manual check.

## Automatic checks

1. With the kind `sandbox-runtime` and a contract with two check commands, one that passes and one that fails with
   exit code 3, `checks` starts one stand-in `srt` for each command, in the order of the contract, each with a folder
   of its own, an empty list of hosts, `.git` closed for writes, and `sh -c COMMAND` in the clone; it prints the line
   `check: <command>` before each, the output of each, the line `pass` of the first and the line
   `fail (exit code 3)` of the second, and ends with the exit code 3; with the order of the two commands swapped it
   still runs both and ends with 3; with two commands that pass it ends with 0.
   test: `tests/test_setup_of_a_sandbox_run.py::Checks.test_each_check_runs_in_its_step_and_the_first_failure_gives_the_exit_code`
2. With `CLAUDE_CODE_OAUTH_TOKEN`, `ANTHROPIC_API_KEY`, and `GH_TOKEN` set, no step of `checks` has any of them in its
   environment; with no token of Claude set, `checks` does not refuse and runs each command; no `gh` and no `claude`
   is called (a stand-in of each on the path logs no call).
   test: `tests/test_setup_of_a_sandbox_run.py::Checks.test_the_checks_need_no_token_no_agent_and_no_code_host`
3. In a clone on a branch with a file of the person that is not committed and a changed tracked file, after
   `checks` with a passing and a failing command, the branch, the head commit, and the output of
   `git status --porcelain` are the same as before, and both files hold their text.
   test: `tests/test_setup_of_a_sandbox_run.py::Checks.test_the_checks_change_no_branch_and_no_file_of_the_person`
4. A contract with no command in `checks.quality` is refused with exit code 1 and one line that names
   `checks.quality`, and no step starts; a contract with no `[person]`, an `isolation.tool` with the kind
   `sandbox-runtime`, and a missing `srt` give the line and the exit code of `run`; with the kind `container` and no
   `image.json`, `checks` refuses with exit code 1 and the line that names `charter-container build`, and calls no
   tool.
   test: `tests/test_setup_of_a_sandbox_run.py::Checks.test_the_checks_refuse_as_a_run_refuses`
5. With `--print`, `checks` prints the launch, the settings, and the names of the environment of each command, never
   the value of a token, makes no folder under `steps/`, calls no tool, and ends with 0; with the kind `container` it
   prints the command of the tool with `--check COMMAND` for each command.
   test: `tests/test_setup_of_a_sandbox_run.py::Checks.test_print_shows_each_step_and_runs_nothing`
6. The step of a check of `checks` and the step of a check of `charter-local` are the same: for one contract and one
   command, the launch that each builds (the command of the tool, the settings, and the names of the environment)
   is equal but for the folder of the step, for both kinds.
   test: `tests/test_setup_of_a_sandbox_run.py::Checks.test_the_step_of_a_check_is_the_step_of_a_local_run`
7. After `checks`, no folder of a step stays under `steps/` of the folder of the person, also when a command fails;
   a command that leaves a process running in the background has that process ended at the end of its step.
   test: `tests/test_setup_of_a_sandbox_run.py::Checks.test_each_step_of_the_checks_ends_with_its_folder_and_its_processes`
8. `docs/contract.md` has the line of `checks` in the synopsis of "The isolation of a local run" and the part
   `### The setup of a local run with the sandbox runtime` right after that part, with one passage for each of the
   seven points: the new environment and the wrapper, the tool folder and `isolation.read`, the cache copied into
   `$TMPDIR`, `~` of a check line against `~/` of `isolation.read`, a tool that ignores `TMPDIR`, the ignored build
   output that the wrapper removes, and the order of the work with `charter-container ... checks` and a copy of the
   contract; the docstring of `charter_container.py` names `checks`; `docs/product.md` names `charter-container
   checks`; `docs/decisions.md` has the row of the checks and the wrapper; both manifests name the same version after
   0.5.0.
   test: `tests/test_setup_of_a_sandbox_run.py::Texts.test_the_documents_and_the_version`
9. The comment of `charter/templates/container/entry.sh` on the owner of the clone names Linux, rootless Docker or
   Podman, and the Mac; each line of the script that is not a comment is the same as on the base commit of this
   change; the contract document says that a person with the kind `container` builds the image again.
   test: `tests/test_setup_of_a_sandbox_run.py::Texts.test_the_entry_script_says_what_holds_on_linux_and_on_a_mac`
10. The existing tests still pass, among them the tests of the isolation of a local run, of the container, and of
   the local run.
   command: `python3 -m unittest discover -s tests`
11. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
12. The product test passes, and its scenario "the isolation of a run" shows the change: the step "the isolation of
   a run, the checks of the contract" finds that `charter-container checks --print` with the contract of the kind
   `sandbox-runtime` prints `srt`, the check command of the contract with `sh -c`, and an empty list of hosts, and no
   name of a token; the step "the isolation of a run, the checks with the record" finds that `checks` with the kind
   `container`, the record of the build, and the fake tool `container` ends with 0 and prints the line
   `check: <command>: pass`.
   command: `python3 tests/product.py`

## Manual checks

None.
