# Intent: a person runs a local run in a container of the container tool of Apple

Work item: #269. Approval: the merge of the change request that carries this file and its code.

## Goal

A person runs a local run in a container of the container tool of Apple, with each limit that a container of Docker
gives.

## In scope

- The reason, from the issue. The contract of a person names the command of the container tool as free text,
  `isolation.tool`. Charter 0.4.0 gives each tool the option `--security-opt no-new-privileges`, and the container
  tool of Apple refuses that option, so the value `container` starts no run. The test of 2026-12-15, in the comments
  of the draft #255, shows that nothing else stops it: the image builds, the firewall script works, the mounts of a
  run and of a review work, and a file lock holds on a folder that the tool shares from the computer.
- The limit "no new privileges" comes from the image, not from an option of the tool. The entry script of the image
  sets it when it drops root, with `--no-new-privs` of `setpriv`, for the agent and for a check command. Charter
  gives no tool the option `--security-opt`. So each tool that has the other options of today works, with no list of
  tool names in Charter.
- The proof of the limit. The command of the agent, and a check command, start through one line of the entry script,
  the proof line. It reads `NoNewPrivs` from the status of its own process. When the value is not 1, it prints one
  line on the error stream and ends with exit code 1, and no agent and no check starts.
- The record of the build. An image that was built before this change has an entry script without the limit, and no
  option gives the limit any more. So no step starts an image that Charter cannot name as built from the recipe of
  today:
  - After a build that ends with exit code 0, `charter-container build` writes the file `image.json` into the folder
    of the person, beside the folder of the recipe. It names the tool, the image, and a hash of the three templates
    of the recipe (the Dockerfile before the steps of the toolchain go in, and the two scripts).
  - Before each step of the kind `container`, the program compares the file with the tool of the contract, the image
    of the repo, and the hash of the templates of this version of Charter. With no file, or with one difference, it
    refuses with exit code 1 and one line that names `charter-container build`, and it calls no tool. This holds for
    `charter-container run` and for each command of `charter-local` that starts a step.
  - `--print` starts nothing and needs no file.
  - The steps of the toolchain are a file of the person and are not in the hash: the person who changes them builds
    the image again.
- The kind `sandbox-runtime` has no image and no such file. Nothing changes for it.
- The record of a run. Each record of a local run names the command of the tool of its isolation, in
  `isolation_tool`: the container tool of the contract, or `srt`. So a record says which of two container tools ran.
- The documents. `docs/contract.md` and `docs/product.md` say where the limit comes from, name the file of the build
  and the refusal, and name the container tool of Apple as a tested value of `isolation.tool`, with what it needs
  (Apple silicon, macOS 26 or later, its service started) and what the tests did not cover. The comment of
  `isolation.tool` in the template of the contract of a person names the two tested values, `docker` and `container`.
  `docs/decisions.md` gets one row for the choice and its reason.
- Both manifests name the version 0.5.0. By the rule of the versions, row D20 of `docs/decisions.md`, the middle
  digit changes: a person with the kind `container` must build the image again by hand.

## Out of scope

- A change of the default. A contract with no kind keeps the sandbox runtime.
- The check command of a real repo in the container tool of Apple. It follows when a person chooses this tool for
  that repo.
- The removal of Docker from a computer, and a change of the value `docker` for a contract with no `isolation.tool`.
- The removal of an older image from the store of a tool. A build with the same tool replaces the image of the repo;
  an image in the store of another tool stays until the person removes it.
- A third kind of isolation, and the container tool of Apple on a system other than macOS.
- A change of the firewall script or of the Dockerfile.
- The other gaps of the setup with a container tool, the draft #255.

## Acceptance checks

Checks 1 to 7 are automatic. Checks 6 and 7 are commands. Checks 1 to 5 are tests in
`tests/test_local_run_with_the_container_tool_of_apple.py`. They use `--print` or a stand-in for the container tool:
a small program on the search path that writes its arguments to a file. No test starts a real container tool.

## Automatic checks

1. With `isolation.tool = "container"`, the printed command of the build and of the run of an agent, and the command
   that `charter-local` gives the stand-in for an agent, a check, and a review, start with `container`. No command
   holds `--security-opt`. Each other argument of the run of an agent is the argument of today. The record of the
   run and the record of the review name the tool, `container`.
   test: `tests/test_local_run_with_the_container_tool_of_apple.py::Commands.test_no_command_holds_an_option_for_the_limit`
   test: `tests/test_local_run_with_the_container_tool_of_apple.py::Commands.test_each_step_of_a_local_run_starts_the_tool`
   test: `tests/test_local_run_with_the_container_tool_of_apple.py::ReviewCommand.test_the_review_starts_the_tool`
   test: `tests/test_local_run_with_the_container_tool_of_apple.py::Commands.test_the_record_of_a_run_names_the_tool`
2. The entry script: each call of `setpriv` holds `--no-new-privs` and starts its command through the proof line, for
   the agent and for a check command.
   test: `tests/test_local_run_with_the_container_tool_of_apple.py::Entry.test_each_drop_of_root_sets_the_limit_and_proves_it`
3. The proof line, taken from the entry script and run as it is: under `setpriv --no-new-privs` it ends with exit
   code 0 and the command after it runs; without the limit it ends with exit code 1 and one line on the error
   stream, and the command after it does not run. The test needs the `setpriv` of Linux and the file of the status
   of a process; on a computer without them it is skipped, and the runner of the code host has both.
   test: `tests/test_local_run_with_the_container_tool_of_apple.py::Entry.test_the_proof_line_ends_a_process_without_the_limit`
4. The record of the build: after a build whose stand-in ends with exit code 0, `image.json` in the folder of the
   person names the tool, the image, and the hash of the three templates, and the folder of the recipe holds the
   three files of the recipe only. After a build whose stand-in ends with another exit code, and after
   `build --print`, no file is written.
   test: `tests/test_local_run_with_the_container_tool_of_apple.py::Built.test_a_build_that_passes_writes_the_record`
   test: `tests/test_local_run_with_the_container_tool_of_apple.py::Built.test_a_build_that_fails_or_prints_writes_no_record`
5. The refusal: with no `image.json`, with the tool of another contract in it, with another image, and with another
   hash, `charter-container run` and `charter-local --issue` end with exit code 1 and one line that names
   `charter-container build`, and the stand-in gets no call. `charter-container run --print` prints the command with
   no file. With the kind `sandbox-runtime`, a run needs no file.
   test: `tests/test_local_run_with_the_container_tool_of_apple.py::Built.test_no_step_starts_an_image_without_the_record`
   test: `tests/test_local_run_with_the_container_tool_of_apple.py::Built.test_the_print_and_the_sandbox_runtime_need_no_record`
6. `python3 charter/scripts/charter_gate.py quality --contract charter.toml` and
   `python3 charter/scripts/charter_check.py all charter.toml` pass. The tests of the local run of today pass, each
   with the record of a build in the folder of its person.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
7. `python3 tests/product.py` passes, with the scenario "the isolation of a run". Its steps for the tool `container`
   show the printed command with no option for the limit, the refusal of a run with no record of a build, the record
   that a build writes, and a run that starts the tool with the record.
   command: `python3 tests/product.py`

## Manual checks

8. Manual, the leader, on a Mac with the real container tool of Apple, because the tests have no container tool, no
   network, and no token: with the kind `container` and `isolation.tool = "container"`, `charter-container build`
   builds the image of the test repo, `charter-local --issue` takes a ready issue of the test repo to a change
   request, and `charter-local --review` writes a complete report.
9. Manual, the leader, on the same Mac, because only a real container refuses a write or a connection, and the tests
   have a stand-in in its place: in a container of that image, a check command has `NoNewPrivs: 1` in the status of
   its process and runs as a user that is not root; a write of `.git` is refused; a connection to a host outside
   `isolation.hosts` is refused, and a host of the list answers; with the clone mounted for a review, a write of the
   clone is refused. With `image.json` removed, `charter-container run` refuses and starts no container.
