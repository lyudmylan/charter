# Intent: a check command of a local run reaches the hosts that the contract of a person names for checks and gets the login that it names, and a fetch works in a check while the settings and the hooks of the git folder stay closed

Work item: #343. Approval: the merge of the change request that carries this file and its code, by the leader, the
approver of the high tier of the schema, the scripts, and the tests. The issue named no intent when this file was
written; this change request adds the line `Intent:` to it, as a planned run does.

## Goal

A check command of a local run reaches the hosts that the contract of a person names for checks and gets the login
that it names, and a fetch works in a check while the settings and the hooks of the git folder stay closed. The check
command of a real repo, which fetches the main branch and asks the tracker for the state of issues, then runs as it
is, and the repo does not change. The isolation keeps its first purpose: an agent, and the code that it writes, do not
reach the files, the logins, and the other repos of the person.

## In scope

- Two new fields of the table `[isolation]` of the contract of a person, both of kind `set`, for the kind
  `sandbox-runtime` only:
  - `isolation.check_hosts`: the hosts that a check step reaches. Each value is a bare host name by the rule of
    `isolation.hosts` today (`BARE_HOST` of `charter/scripts/charter_check.py`): a scheme, a port, a path, a wildcard,
    or a space fails the checks and the message names the host. No value opens each host. With no field, or an empty
    list, a check reaches no host, as today.
  - `isolation.check_variables`: the names of variables of the environment of the person that go into the environment
    of a check step, by name only. Each value is a name of upper case letters, digits, and `_`, that does not start
    with a digit; another value, such as a token or a `NAME=value` pair, fails the checks as "a value in place of a
    name". A name of a token of Claude fails: each name of `CLAUDE_TOKENS` of `charter/scripts/charter_container.py`,
    and each name that starts with `ANTHROPIC_` or `CLAUDE_`. A name that the program sets in a step itself (`HOME`,
    `TMPDIR`, `CLAUDE_CONFIG_DIR`, `CLAUDE_CODE_TMPDIR`) fails too, because it would undo the home folder and the
    temporary folder of the step.
  - The checker refuses both fields: the contract checks, `charter_check.py all`, fail and name the field for a bad
    value, as they do for `isolation.hosts`; and the reading of the isolation of a command of the local run,
    `isolation_of` of `charter/scripts/charter_container.py`, refuses the same values with one line that names the
    field, and refuses either field with the kind `container` with one line that says that the field has no effect
    with that kind and that the kind `container` takes it later, when a repo needs it, as it does for `isolation.read`.
- The settings of a check step, `settings_of` and `check_step` of `charter/scripts/charter_container.py`:
  - The network of a check step: `allowedDomains` holds the hosts of `isolation.check_hosts` and no other host, not
    the hosts of `isolation.hosts`; with no value, the list is empty, as today.
  - The environment of a check step, `environment_of`: the variables of today, and each variable of
    `isolation.check_variables` that is set in the environment of the person at the start, with its value. A named
    variable that is not set is left out of the environment of the step, and the program says once, at the start of
    the run or of the command `checks`, which named variables are not set; the run goes on. The value of a named variable is in no
    record, no report, no output of `--print`, and no file of a step: `--print` prints the names of the environment,
    never a value, as today. An agent step and a reviewer step get no named variable.
  - The git folder of the clone, with hosts for checks set: the check step can write the parts of the git folder that
    a fetch writes (the objects, the remote branches under `refs/remotes/`, `FETCH_HEAD`, `packed-refs`, the logs, and
    the shallow file). The settings file `config`, the folder `hooks`, the folder `info`, `HEAD`, and the local branches
    under `refs/heads/` are in `denyWrite`. With no hosts for checks, the whole `.git` folder stays in `denyWrite`, as
    today.
  - The proof after each check step, with hosts for checks set: before the step, the program takes the state of the
    settings file, of each file under `hooks` and `info`, of `HEAD`, of the local branches (the files under
    `refs/heads/` and the lines of `refs/heads/` of `packed-refs`, read as files), and of the files by which git takes
    its settings or its objects from another place (`config.worktree`, `commondir`, `objects/info/alternates`). After
    the step, and before any git command of the program, it compares them by reading files only. On a difference, the
    run stops with the outcome of a failed check and a reason that names the changed part, and no git command of the
    program runs on the clone after it; the record of the run holds that reason. This proof also covers a write that
    the settings of the runtime let through, such as a local branch in `packed-refs`, a file that did not exist before
    the step, or a version of the runtime that ignores a denial.
- The command `checks` of `charter-container` builds the same step through `check_step`, with the same hosts, the same
  named variables, the same settings of the git folder, and the same proof after each command: on a difference it
  prints one line that names the changed part, runs no other command, and ends with exit code 1. With `--print` it
  prints the hosts and the names of the variables, never a value.
- The settings of an agent step and of a reviewer step stay the settings of today, word for word, with and without the
  two fields.
- The schema `charter/schema/contract.toml` holds both fields with their notes. The template
  `charter/templates/person.toml` holds both as comment lines with an example, `# check_hosts = ["github.com",
  "api.github.com"]` and `# check_variables = ["GH_TOKEN"]`, so a new contract gets no value, with a comment that names
  the risk of a host for checks in one line and points to the contract document.
- The documents:
  - `docs/contract.md`: the rows of `isolation.check_hosts` and `isolation.check_variables` in the table of the fields,
    and one part in "The isolation of a local run" or in "The setup of a local run with the sandbox runtime" that says:
    - what a person accepts with a host for checks: a check command can send what it reads to that host; the
      documentation of the Bash sandbox of Claude Code names this risk for the code host itself;
    - that the login for a check should be one that can only read the one repo;
    - which parts of the git folder a check can write, which stay closed, and the proof after each step that stops the
      run;
    - how a check line gives git that login when the remote of the clone needs one: git in a check does not read the
      settings of the home folder of the person, and the Keychain of a Mac is not reached from a check (tested with the
      version 0.5.25 on 2026-12-31: a stored login of the code host and a stored token both came back empty), so the
      check line sets a helper itself, such as `gh auth setup-git && <command>`, with a token variable that
      `isolation.check_variables` names.
  - `docs/product.md`: the paragraph of the isolation of a local run says that a check reaches no host unless the
    contract of the person names hosts for checks, and then gets only the variables that it names, with the settings
    and the hooks of the git folder closed.
  - `docs/decisions.md`: a new row B40 in the group B, after B39, dated 2026-12-31: a check gets the code host through
    a list of hosts in the contract of a person, with a login from a named variable, so that the check command of a
    repo runs as it is and the check of the tracker runs before the merge; the reason names the two sources of the
    issue (the documentation of the Bash sandbox of Claude Code of Anthropic, and the Codex documentation of OpenAI on
    internet access, read as a summary) and the decision of the leader of 2026-12-31.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  version 0.5.31: two new fields with no value ask nothing of an adopter, so the last digit rises (decision D20).
- A new test file `tests/test_hosts_of_a_check.py`. The tests of today of the isolation, among them
  `tests/test_isolation_of_a_local_run.py::Sandbox.test_a_check_has_no_host_no_token_and_no_write_of_git`, pass as they
  are.
- The product test: the scenario "the isolation of a run" of `tests/product.py` also runs `charter-container checks
  --print` on a copy of its contract with `isolation.check_hosts = ["github.com"]` and `isolation.check_variables =
  ["GH_TOKEN"]`, with a fake value of `GH_TOKEN` in the environment: the printed settings of the check step hold
  `github.com` and no other host, the printed names hold `GH_TOKEN`, the output holds no fake value, and the settings
  file and the hooks of `.git` are in the printed `denyWrite`. Its steps of today pass as they are.

## Out of scope

- The hosts and the login of an agent step and of a reviewer step.
- A value that opens each host. Both sources of the issue say to allow only what is needed, and no repo needs more
  today.
- The kind `container`: only the refusal of the two fields with it.
- A login that the program creates or keeps: the person gives the variable when the program starts.
- A restore of a part of the git folder that a check changed: the run stops, and a person looks.
- A value of either field in the contract `charter.toml` of this repo, and a change of `AGENTS.md`, of `CLAUDE.md`, of
  a file under `intents/`, `.github/`, or `.claude/`: a run with no person does not change them.
- A test that starts the real sandbox runtime or reaches a host: a run of an agent has no network, and the tests use
  the fake runtime of today.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The automatic checks start no real sandbox runtime, run no
model, and call no code host.

## Automatic checks

1. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
2. With `isolation.check_hosts` set, the settings of a check step of `charter-local` and of `charter-container checks`
   hold those hosts and no other host in `allowedDomains`; with no value, the list is empty; the settings of an agent
   step and of a reviewer step equal the settings of today, with and without the field.
   test: `tests/test_hosts_of_a_check.py::Settings.test_a_check_reaches_only_the_hosts_for_checks`
   test: `tests/test_hosts_of_a_check.py::Settings.test_an_agent_and_a_reviewer_keep_the_settings_of_today`
3. A variable that `isolation.check_variables` names is in the environment of a check step with its value, and in no
   agent step, no reviewer step, no record, and no output of `--print`, which names it only; a named variable that is
   not set is left out of the environment of the step, is named in one line at the start, and the run goes on.
   test: `tests/test_hosts_of_a_check.py::Environment.test_a_named_variable_goes_into_a_check_and_into_no_record`
4. The checker refuses a contract that names a token of Claude, a name that starts with `ANTHROPIC_` or `CLAUDE_`, a
   name that the program sets in a step, and a value in place of a name, in `isolation.check_variables`; and a
   scheme, a port, a path, a wildcard, or a space in `isolation.check_hosts`; in the contract checks and in the
   reading of the isolation, each with a line that names the field.
   test: `tests/test_hosts_of_a_check.py::Contract.test_the_checker_refuses_a_token_of_claude_and_a_value`
   test: `tests/test_hosts_of_a_check.py::Contract.test_the_checker_refuses_a_host_that_is_not_bare`
5. With hosts for checks, the settings of a check step let it write the objects, `refs/remotes/`, `FETCH_HEAD`, and
   `packed-refs` of the git folder, and hold the settings file, `hooks`, `info`, `HEAD`, and `refs/heads/` in
   `denyWrite`; with no hosts for checks, `.git` is in `denyWrite` as today. A check command that writes the settings
   file, a hook, a file of `info`, `HEAD`, a local branch (a file under `refs/heads/` and a line of `packed-refs`),
   `commondir`, or `objects/info/alternates` stops the run of `charter-local` with a reason that names the part, before
   a git command of the program runs, and makes `charter-container checks` end with exit code 1 and the same reason; a
   check command that writes only `FETCH_HEAD`, an object, and a remote branch passes.
   test: `tests/test_hosts_of_a_check.py::Git.test_a_check_can_write_what_a_fetch_writes`
   test: `tests/test_hosts_of_a_check.py::Git.test_a_change_of_a_closed_part_stops_the_run_with_its_reason`
6. The checker refuses `isolation.check_hosts` and `isolation.check_variables` with the kind `container`, with a line
   that names the field and says why.
   test: `tests/test_hosts_of_a_check.py::Contract.test_the_two_fields_are_refused_with_the_kind_container`
7. The schema holds both fields of kind `set`; the template of the contract of a person holds both as comment lines
   only; `docs/contract.md` names both fields in the table of the fields and holds the risk of a host for checks, the
   login that can only read the one repo, and the line `gh auth setup-git`; `docs/product.md` names the hosts for
   checks; `docs/decisions.md` holds the row B40 after B39, dated 2026-12-31; both manifests name one version, 0.5.31
   or later.
   test: `tests/test_hosts_of_a_check.py::Documents.test_the_schema_the_template_the_documents_and_the_version`
8. The tests of today of the isolation pass as they are.
   test: `tests/test_isolation_of_a_local_run.py::Sandbox.test_a_check_has_no_host_no_token_and_no_write_of_git`
   test: `tests/test_isolation_of_a_local_run.py::Sandbox.test_the_settings_of_an_agent_hold_each_limit_of_the_contract`
9. The product test passes, with the scenario "the isolation of a run", which also prints the step of a check with
   `isolation.check_hosts` and `isolation.check_variables` set: the host for checks, the name of the variable, no
   fake value, and the settings file and the hooks of `.git` in `denyWrite`.
   command: `python3 tests/product.py`

## Manual checks

10. With `isolation.check_hosts` and `isolation.check_variables` set in the contract of a person of a real repo, a check
    line that fetches the main branch and asks the tracker for the state of an issue, such as
    `gh auth setup-git && git fetch origin main && gh issue view 1 --json state`, passes in `charter-container checks`;
    a check line that writes the settings file of the git folder, such as `git config user.name x`, fails or stops with
    the reason that names the settings file.
    who: the leader, in the session of a real repo. Not automatic: only the real sandbox runtime and a real code host
    show it, and a run of an agent has no network and no code host.
