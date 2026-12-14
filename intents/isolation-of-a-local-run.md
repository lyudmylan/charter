# Intent: a person chooses the isolation of a local run, the sandbox runtime or a container tool

Work item: #256. Approval: the merge of the change request that carries this file and its code.

## Goal

A person chooses the isolation of a local run in the contract of a person: the sandbox runtime of Anthropic, or a
container tool that the person names. Each limit that a local run has today holds with both kinds.

## In scope

- The reason, from the issue. The images of a container tool take much disk space, 1.6 GB to 4.6 GB for each repo.
  On a Mac, a file lock does not work on the folder that the container tool shares from the computer, so one real repo
  has no check that passes there. The sandbox runtime, the package `@anthropic-ai/sandbox-runtime` with the command
  `srt`, limits the files and the network of a program on the computer itself, with no image and no shared folder. The
  tests of 2026-12-13 and 2026-12-14 are in the comments of the issue. The leader decided on 2026-12-14: the isolation
  is a setting, the sandbox runtime is its default, and a person can change it.
- The sources. The documentation of Claude Code, the page "Sandbox environments", says that a session that skips the
  permission prompts always runs inside a container, a virtual machine, or the sandbox runtime, as a user that is not
  root, and that the sandboxed Bash tool alone is not enough for such a run. The page of the Agent SDK "Securely
  deploying AI agents" gives the sandbox runtime the isolation strength "Good (secure defaults)" and a container
  "Setup dependent", and names the limit: the sandboxed process shares the kernel of the computer. The page "Permission
  modes" names the sandbox runtime in its table of the common setups, and only containers and virtual machines in two
  other places. Both pages call the runtime a beta research preview.
- The settings, new fields of the schema in the contract of a person, in the table `[isolation]`:
  - `isolation.kind`, text: `sandbox-runtime` or `container`. No other value. Without a value: `sandbox-runtime`.
  - `isolation.tool`, text: the command of the container tool, for the kind `container`. Without a value: `docker`.
    The value is one word, a name on the search path or a path, with no space, and does not start with `-`. A tool
    that takes the options that `run_command` and `build_command` of `charter/scripts/charter_container.py` give needs
    no change of Charter. The tests prove this with one other name of a tool, and with no real tool.
  - `isolation.hosts`, a set: the hosts that the network of an agent of a local run reaches, for both kinds, with the
    rule of a bare host name of today. It replaces `container.hosts`, which goes from the schema.
  - `isolation.read`, a set: more folders that a run can read, for the kind `sandbox-runtime`, each an absolute path or
    a path that starts with `~/`. It is for the tools of a repo that are in the home folder of the person.
- What a command of the local run refuses, with one line that names the field, and starts nothing: a contract whose
  `isolation.kind` is another value; a contract that still has `container.hosts`, with the name of the new
  field; a value of `isolation.tool` that is not one word; `isolation.tool` with the kind `sandbox-runtime`, also when
  that kind comes from the default, and `isolation.read` with the kind `container`, since a setting with no effect
  misleads; a path of `isolation.read` that is not absolute. The refusals of today stay: no hosts, a host that is not
  a bare name, no `[person]`, the folder of the person inside the clone.
- The default. A contract with no `isolation.kind` runs with the kind `sandbox-runtime`, and the record of the run
  names that kind. Each contract of today has `container.hosts`, and a command refuses it until the person moves the
  hosts. So no contract of today changes its isolation without a change by the person.
- `charter-person` writes the table `[isolation]` in a new contract, with `kind = "sandbox-runtime"` and the host of
  the model. A new option `--isolation KIND` gives the other kind. `charter/templates/person.toml` has the table, with
  a comment for each field.
- The kind `container`: nothing changes but the command of the tool, which comes from `isolation.tool` in each place
  that holds the word `docker` today: the build, the run, the check, the review, and the stop of a list.
- The kind `sandbox-runtime`. A run starts `srt` with a settings file that the program writes for that step, and each
  limit of the container of today holds:
  1. The environment. The program starts `srt` with a new environment: the search path of the person, a new home
     folder, the folder of the settings of Claude and the temporary folder of Claude Code inside that home folder, and
     the language. The token of Claude, `ANTHROPIC_API_KEY` or `CLAUDE_CODE_OAUTH_TOKEN`, goes to an agent and never
     to a check. No other variable of the person goes in, so no token of the code host goes in.
  2. The folder of the step. Each step, an agent, a check, or a reviewer, gets a new folder under the folder of the
     person, with its home folder, its temporary folder, and its settings file. The settings close that file for
     writes. The program removes the folder at the end of the step, also when the step fails, as a container goes
     with its end. At that end the program also ends each process of the step that still runs, as the end of a
     container ends each process in it. One limit stays, and the documents name it: a process that makes a session of
     its own leaves the group of the step, and the end of the step does not end it.
  3. The temporary folder. The runtime sets `TMPDIR` to one folder that each sandbox of the computer shares. The
     settings close that folder for writes, and the command inside the sandbox sets `TMPDIR` to the temporary folder of
     the step before it starts the program. So no file of the repo stays in a shared folder.
  4. Reads. Closed: the home folders of the computer, the other volumes, the temporary folders of the computer, and
     the folder of the person. Open again: the clone, the folder of the step, the folders of the program `claude`,
     found from the search path with its links resolved, and each folder of `isolation.read`.
  5. Writes. Open: the clone and the folder of the step. Closed in the clone: `.git`, for an agent and for a check, as
     the read-only `.git` of today; the program makes each commit outside the sandbox.
  6. The network. An agent reaches only the hosts of `isolation.hosts`. A check has an empty list and reaches no host.
  7. The reviewer of the code. The clone is not open for writes. The folder of the review is open for reads only. The
     brief and the lists of the allowed and the refused tools name the real places of the clone and of the review
     folder, in the place of `/workspace` and `/review`. The agent of a run cannot read a report, since the folder of
     the person is closed.
  8. The start. The program refuses to start as the user root. A missing `srt` is "cannot run", exit code 2, with the
     name of the package.
- `charter-container build` with the kind `sandbox-runtime` prints one line, that this kind has no image, and ends
  with 0. `charter-container run` starts the agent in the kind of the contract. With `--print`, each of them prints the
  command, one argument per line, and for the sandbox runtime the settings too, and runs nothing.
- Each command of `charter-local` works with both kinds: `--issue`, `--review`, `--answer`, `--verdict`, and
  `--queue`. The stop of a list ends the running step of the list with both kinds.
- The record of a run and of a review names the kind, and for the sandbox runtime the version that `srt --version`
  gives.
- `docs/product.md` and `docs/contract.md`: the two kinds, the fields, the refusals, and what each kind gives and does
  not give. With the sandbox runtime: the tools of the repo are on the computer of the person; the checks run on the
  system of that computer, so a check can pass there and fail on the code host; the agent runs on the kernel of that
  computer; a tool that ignores `TMPDIR` and writes into the temporary folder of the user fails; the package is a beta
  research preview, tested at version 0.0.83 on macOS. `docs/decisions.md`: the row B9 changes. The boundary of a
  local run is the kind that the person chose, with the sources above and the date.
- Both manifests name the version 0.4.0. The leader decided the rule of the versions on 2026-12-14, the row D20 of
  `docs/decisions.md`: the middle digit rises when an adopter must change a contract or a file by hand. Here each
  contract of a person from before needs the table `[isolation]`.
- The product test, `tests/product.py`: the scenarios of the local run use a contract with the table `[isolation]`,
  and a new scenario, "the isolation of a run", shows the command of each kind for one contract.

## Out of scope

- A third kind of isolation. A new kind needs code that turns the limits above into its own options, and a test that
  each limit holds.
- A test of the container tool of Apple. It needs a newer system than the computer of the tests has.
- The sandbox runtime on Linux, where it uses bubblewrap, and Docker on Linux.
- The block `credentials` of the settings of the runtime, which hides the value of a token from the program.
- A change of the image, of its firewall, or of its entry script, apart from the comment of the firewall script that
  names the field of the hosts.
- A change of a workflow, and a second code host.
- The gaps of the setup with a container tool, the draft #255.

## Acceptance checks

Checks 1 to 12 are automatic. Checks 10 to 12 are commands. Checks 1 to 9 are tests in
`tests/test_isolation_of_a_local_run.py`. They use `--print` or a stand-in for the
command `srt` and for the container tool: a small program on the search path that writes its arguments, its
environment, and its settings file to a file. No test starts the real runtime or a real container tool.

## Automatic checks

1. The fields. The checker accepts a contract of a person with each field of `[isolation]`. Each refusal of the list
   "What a command of the local run refuses" gives exit code 1 and one line that names its field, and starts nothing.
   A contract with no `isolation.kind` passes the checker, and the printed command of `charter-container run` for it
   is the command of the kind `sandbox-runtime`.
   test: `tests/test_isolation_of_a_local_run.py::Fields.test_the_checker_takes_each_field_and_each_command_refuses_with_the_line_of_its_field`
   test: `tests/test_isolation_of_a_local_run.py::Fields.test_a_contract_with_no_kind_runs_in_the_sandbox_runtime`
2. `charter-person` writes `kind = "sandbox-runtime"` and the host of the model; with `--isolation container` it
   writes that kind. The contract that it writes passes the checker.
   test: `tests/test_isolation_of_a_local_run.py::Person.test_charter_person_writes_the_kind_and_the_host_of_the_model`
3. The kind `container` with `isolation.tool = "podman"`: the printed command of the build, of the run of an agent, of
   a check, and of a review starts with `podman`, and is the command of today in each other argument. With no
   `isolation.tool` it starts with `docker`. The stop of a list calls the tool of the contract.
   test: `tests/test_isolation_of_a_local_run.py::ContainerTool.test_each_command_starts_with_the_tool_of_the_contract`
   test: `tests/test_isolation_of_a_local_run.py::ContainerTool.test_the_stop_of_a_list_calls_the_tool_of_the_contract`
   test: `tests/test_isolation_of_a_local_run.py::ReviewTool.test_the_review_starts_the_tool_of_the_contract`
4. The kind `sandbox-runtime`, an agent: the stand-in gets a settings file whose allowed hosts are the hosts of the
   contract; whose closed reads hold the home folders, the other volumes, the temporary folders, and the folder of the
   person; whose open reads hold the clone, the folder of the step, and each folder of `isolation.read`; whose open
   writes are the clone and the folder of the step; and whose closed writes hold `.git` of the clone, the shared
   temporary folder of the runtime, and the settings file of the step.
   test: `tests/test_isolation_of_a_local_run.py::Sandbox.test_the_settings_of_an_agent_hold_each_limit_of_the_contract`
   test: `tests/test_isolation_of_a_local_run.py::Sandbox.test_charter_container_run_starts_the_agent_in_the_sandbox_and_prints_its_settings`
5. The environment of that agent holds the token of Claude and the names of the list of the point 1 above, and no
   other name. A variable `GH_TOKEN` of the person is not in it. The command inside the sandbox sets `TMPDIR` to the
   temporary folder of the step.
   test: `tests/test_isolation_of_a_local_run.py::Sandbox.test_the_environment_of_an_agent_holds_the_names_of_the_intent_and_no_other`
6. A check of that kind: the settings have no allowed host, the environment has no token of Claude, and `.git` is
   closed for writes.
   test: `tests/test_isolation_of_a_local_run.py::Sandbox.test_a_check_has_no_host_no_token_and_no_write_of_git`
7. The reviewer of that kind: the clone is in no open write; the folder of the review is an open read and no open
   write; the brief and each rule of the two lists of tools name the real path of the clone or of the review folder,
   and none names `/workspace` or `/review`. The brief does not say that the reviewer is in a container.
   test: `tests/test_isolation_of_a_local_run.py::SandboxReview.test_the_reviewer_reads_the_real_places_and_writes_nothing`
   test: `tests/test_isolation_of_a_local_run.py::SandboxReview.test_the_second_read_names_the_real_place_of_the_diff_files`
8. The folder of a step does not exist after the step, with the exit code 0 of the stand-in and with another exit
   code. A process that the stand-in started and left running is not alive after the step. A missing `srt` gives exit code 2 and names the package. `charter-container build` of that kind prints its
   one line and calls no tool.
   test: `tests/test_isolation_of_a_local_run.py::Sandbox.test_the_folder_of_a_step_goes_at_its_end_and_a_missing_runtime_cannot_run`
   test: `tests/test_isolation_of_a_local_run.py::Sandbox.test_the_user_root_is_refused`
   test: `tests/test_isolation_of_a_local_run.py::Sandbox.test_a_process_that_a_step_leaves_running_ends_with_the_step`
9. The record of a run names the kind and, for the sandbox runtime, the version that the stand-in gives. The stop of
   a list ends the process of the running step.
   test: `tests/test_isolation_of_a_local_run.py::Sandbox.test_the_record_of_a_run_names_the_kind_and_the_version`
   test: `tests/test_isolation_of_a_local_run.py::SandboxReview.test_the_record_of_a_review_names_the_kind_and_the_version`
   test: `tests/test_isolation_of_a_local_run.py::SandboxList.test_the_stop_of_a_list_ends_the_runtime_of_the_running_step`
   test: `tests/test_isolation_of_a_local_run.py::Sandbox.test_a_signal_to_charter_local_ends_each_process_of_its_step`
10. The tests of the local run of today pass with a contract that has the table `[isolation]` and the kind
    `container`: `python3 -m unittest discover -s tests` passes as a whole.
    command: `python3 -m unittest discover -s tests`
11. `python3 charter/scripts/charter_gate.py quality --contract charter.toml` and
    `python3 charter/scripts/charter_check.py all charter.toml` pass.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
12. `python3 tests/product.py` passes, with the scenario "the isolation of a run".
    command: `python3 tests/product.py`

## Manual checks

13. Manual, the leader, on a Mac with the real runtime, because the tests have no network and no token: with the kind
    `sandbox-runtime`, `charter-local --issue` takes a ready issue of the test repo to a change request, and
    `charter-local --review` writes a complete report. After both, the shared temporary folder of the runtime holds no
    new file, and the folder of the person holds no folder of a step.
14. Manual, the leader, on the same Mac, because only the real runtime refuses a read, a write, or a connection, and
    the tests have a stand-in in its place: inside the sandbox of an agent, a read of the home folder of the person, of
    the folder of the person, and of another repo is refused; a write of `.git` and a write outside the clone are
    refused; a connection to a host outside `isolation.hosts` is refused.
15. Manual, the leader, because the tools of a real repo are on the computer of the leader, and no test has them: the
    check command of one real repo passes with the kind `sandbox-runtime`, with its tools named in `isolation.read`.
