# Plan: a person chooses the isolation of a local run, the sandbox runtime or a container tool (#256)

Intent: `intents/isolation-of-a-local-run.md`, checks 1 to 12. Checks 13 to 15 are manual and run on the Mac of the
leader with the real runtime.

## Steps

1. `charter/schema/contract.toml`: the fields `isolation.kind` (text), `isolation.tool` (text), `isolation.hosts`
   (set), and `isolation.read` (set), each with its note; the field `container.hosts` goes.
   `charter/scripts/charter_check.py`: `HOST_FIELDS` names `isolation.hosts`, so the rule of a bare host name of today
   holds for the new field.
2. `charter/scripts/charter_container.py`, the one place of the rules of the isolation:
   - `isolation_of(contract)`, in the place of `hosts_of`: it reads `[isolation]` and gives the kind, the tool, the
     hosts, the folders of `isolation.read` with `~/` expanded, and the name of the repo, or it refuses with one line
     that names the field: no `[person]`, `container.hosts` still there, another value of `isolation.kind`, a tool
     that is not one word, a tool with the kind `sandbox-runtime`, `isolation.read` with the kind `container`, a path
     of `isolation.read` that is not absolute, no hosts, and a host that is not a bare name.
   - `tool_of(isolation)`: the tool on the search path, or "cannot run" with the name of the tool; for the sandbox
     runtime, `srt` and the name of its package. `runtime_version()` gives the line of `srt --version`.
   - The kind `container`: `build_command` and `run_command` as today, with the tool of the contract in the place of
     the word `docker`. `CHECK_ARG`, the form `--check` of the entry script, moves here from `charter_local.py`.
   - The kind `sandbox-runtime`: `sandbox(...)`, a context manager. It refuses the user root, makes a new folder of the
     step under `steps/` of the folder of the person, with `home/` and `tmp/`, writes the settings file of the step
     there, and gives one `Launch`: the command `srt --settings FILE -c "<command>"`, the new environment, and the
     clone as the current folder. At its end, also after a failure, it removes the folder of the step. The command
     string goes into the clone, sets `TMPDIR` to `tmp/` of the step, and starts `claude ARGS`, or `sh -c COMMAND`
     for a check. `settings_of(...)` writes the limits 4 to 7 of the intent: the closed reads, the open reads (the
     clone, the step, the folders of `claude` from the search path with each link, `isolation.read`, and the review
     folder of a reviewer), the open writes (the clone and the step; the step only for a reviewer), the closed writes
     (`.git` of the clone and the shared temporary folder of the runtime, both spellings), and the hosts (none for a
     check). `environment_of(...)` gives the search path of the person, the home folder of the step,
     `CLAUDE_CONFIG_DIR` and `CLAUDE_CODE_TMPDIR` in it, `LANG`, and the token of Claude for an agent and a reviewer.
   - `charter-container build` with the kind `sandbox-runtime` prints one line and ends with 0. `run` starts the
     agent in the kind of the contract. `--print` prints the command, one argument per line, and for the sandbox
     runtime the settings and the names of the environment, and writes nothing.
3. `charter/scripts/charter_local.py`:
   - The start reads the isolation before the checks of the contract, so a contract with `container.hosts` gets the
     line of the new field; it checks `gh` and the tool of the kind, and keeps the version of the runtime.
   - `isolated(start, args, tokens, review)`: the launch of one step in the kind of the contract. The kind
     `container` gives the command of today, with its label of a list. The agent, each check, the check of the
     verdict, and the reviewer run through it, with its environment and its folder.
   - The reviewer: `places(...)` and `placed(...)` give the real places of the clone and of the review folder in the
     place of `/workspace` and `/review`, for the brief, the second brief, the texts of the earlier reports, the
     answers, and the diff since, the two lists of tools, and the list of the files that the second read gets.
   - The records of a run, of a review, and of an answer hold `isolation` and `isolation_version`.
   - The list and its stop: `kill_containers` takes the tool of the contract; with the sandbox runtime there is no
     container, and the end of the process group of the step ends the runtime and its agent. `--queue` refuses a
     contract whose isolation is refused.
4. `charter/scripts/charter_person.py` and `charter/templates/person.toml`: the option `--isolation KIND`, default
   `sandbox-runtime`; the table `[isolation]` with `kind`, `hosts`, and a comment for each field, `tool` and `read`
   among them.
5. Tests of today that write a contract of a person: `--isolation container`, or the table `[isolation]` with the
   kind `container`; the expected keys of a record; the reviewer test of the mounts; the texts of the documents that
   change.
6. `tests/product.py`: the scenarios of the local run with `[isolation]`; a new scenario "the isolation of a run".
7. Documents: `docs/product.md`, `docs/contract.md` (the fields, the folder of a person, the isolation of a local run,
   the local run, the review, the answers, the verdict, the list), `docs/decisions.md` (the row B9), the head
   comments of the three scripts.
8. Both manifests: 0.4.0. The middle digit rises, by the rule of the row D20 of `docs/decisions.md`.

## Files

`charter/schema/contract.toml`, `charter/scripts/charter_check.py`, `charter/scripts/charter_container.py`,
`charter/scripts/charter_local.py`, `charter/scripts/charter_person.py`, `charter/templates/person.toml`,
`charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`, `docs/product.md`,
`docs/contract.md`, `docs/decisions.md`, `tests/product.py`, `tests/test_isolation_of_a_local_run.py`, and the tests
of today: `tests/test_container.py`, `tests/test_person.py`, `tests/test_local_run.py`, `tests/test_local_review.py`,
`tests/test_local_answer.py`, `tests/test_local_verdict.py`, `tests/test_local_headings.py`,
`tests/test_local_queue.py`, `tests/test_small_points_of_the_local_run.py`,
`tests/test_one_function_for_each_shared_rule.py`, and others that a run of the suite names.
`plans/isolation-of-a-local-run.md`.

## Tests

`tests/test_isolation_of_a_local_run.py`, a new file. No test starts the real runtime or a container tool. A stand-in
`srt` on the search path writes its arguments, its environment, and its settings file to a log, lists the folder of
the step, and then runs the command string with `sh -c`, so a stand-in `claude` on the same path changes the clone and
prints a result, and a check runs as it is. A stand-in `podman` and the fake `docker` of the tests of the local run
log their arguments.

- `Fields`, check 1: the checker on a contract with each field, a contract with no kind (it gets `sandbox-runtime`,
  test `test_a_contract_with_no_kind_runs_in_the_sandbox_runtime`), and each refusal of `charter-container run` and
  `build` and of `charter-local`: exit code 1, one line that names the field, and no call of a tool.
- `Person`, check 2: `charter-person` with no option and with `--isolation container`, and the checker on both.
- `ContainerTool`, check 3: the printed build and run with `podman` and with no tool; the commands of an agent, a
  check, and a review of `charter-local` with `podman`; the stop of a list calls `podman`.
- `Sandbox`, checks 4 to 6, 8, and 9: `charter-local --issue` with the kind `sandbox-runtime`: the settings and the
  environment of the agent and of a check; the folder of each step is gone after a step that ends with 0 and with
  another code, and a process that the step left running is not alive; no `srt` gives exit code 2; `build` calls no
  tool; the user root is refused; the record of a run names the kind and the version; a signal to `charter-local`
  ends each process of its step.
- `SandboxReview`, checks 7 and 9: `--review`: the settings and the brief of the reviewer, and the record of a
  review.
- `SandboxList`, check 9: the stop of a list with the kind `sandbox-runtime` ends the process of the running step.
- `Texts`: the version and the documents.
- Checks 10 to 12 are the whole suite, the two commands of the checks, and the product test.
