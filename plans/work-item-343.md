# Plan: a check command of a local run reaches the hosts that the contract of a person names for checks and gets the login that it names, and a fetch works in a check while the settings and the hooks of the git folder stay closed (#343)

Intent: `intents/work-item-343.md`, checks 1 to 9; check 10 is manual, by the leader.

## Steps

1. `charter/scripts/charter_check.py`:
   - `CLAUDE_TOKENS` moves here from `charter_container.py` (which keeps the name as `cc.CLAUDE_TOKENS`), with
     `STEP_VARIABLES` (`HOME`, `TMPDIR`, `CLAUDE_CONFIG_DIR`, `CLAUDE_CODE_TMPDIR`), `CLAUDE_PREFIXES`
     (`ANTHROPIC_`, `CLAUDE_`), and `VARIABLE_NAME` (upper case letters, digits, `_`, not a digit first).
   - One function `variable_problem(name)`: None for a good name, else the reason (a value in place of a name, a
     token of Claude, a name that the program sets). The checker and `isolation_of` both call it.
   - `HOST_FIELDS` holds `isolation.check_hosts` too; `VARIABLE_FIELDS = ("isolation.check_variables",)` gets the
     check of each name in `load_contract`.
   - `CHECK_FIELDS = ("isolation.check_hosts", "isolation.check_variables")`: with `isolation.kind = "container"`,
     the contract checks fail with a line that names the field and says that the kind `container` takes it later.
2. `charter/scripts/charter_container.py`:
   - `Isolation` gets `check_hosts` and `check_variables`, empty by default, so the constructors of today hold.
   - `isolation_of` reads both fields: with the kind `container`, one refusal line (`check_unused`); a host that is not
     bare (`bad_hosts` with the field); a bad name (`bad_variable` with the field and the reason).
   - `settings_of`: a check gets `allowedDomains` = `check_hosts`; with hosts for checks, `denyWrite` holds `config`,
     `hooks`, `info`, `HEAD`, and `refs/heads` of `.git` in the place of the whole `.git` (when `.git` is a folder);
     else as today. The settings of an agent and of a reviewer do not change.
   - `environment_of(step, tokens, variables=())`: each named variable that is set goes in with its value; a named
     variable that is not set is left out of the environment of the step.
   - `unset_variables(isolation)` and the line `check_unset`, printed once at the start of `checks` and of each
     command of `charter-local` that reads the isolation (`check_start`).
   - The proof: `git_state(git_dir)` reads, as files only, `config`, `config.worktree`, `commondir`, `HEAD`,
     `objects/info/alternates`, each entry under `hooks`, `info`, `refs/heads` (content, mode, link target), and the
     lines of `refs/heads/` of `packed-refs`; `git_changed(before, after)` names the first changed part. `check_step`
     takes the state before the step and compares it after the step, with hosts for checks and the kind
     `sandbox-runtime`, and raises `GitChanged` with the reason line `git_changed`; when the step already raised an
     error, the reason names that first error and `GitChanged` is chained to it.
   - `checks`: on `GitChanged` it prints the reason line, runs no other command, and returns 1.
   - The docstring names the two fields.
3. `charter/scripts/charter_local.py`:
   - `check_start` prints the line of the named variables that are not set.
   - `step_run` turns `GitChanged` into `Ended(FAILED_CHECK, reason)` and marks the clone or copy of the step as
     stopped: `GIT_STOPPED` holds the reason by the resolved path of `start.root`, so the other lines of a queue, each
     in its own copy, go on.
   - `git`, `gh`, `copy_git`, `git_out`, and the clone of `make_copy` run no command in a clone or copy once a check
     changed a closed part of its `.git` (`stop_of(root)`): `git` and `git_out` end with that reason, `gh` and
     `copy_git` return a failure with it; the `finally` of `steps` skips the tidy and the checkout back when the run
     stopped so.
4. `charter/schema/contract.toml`: the fields `isolation.check_hosts` and `isolation.check_variables`, kind `set`.
5. `charter/templates/person.toml`: both fields as comment lines with the example, and one line on the risk.
6. Documents: `docs/contract.md` (two rows of the table of the fields, a part "The hosts and the login of a check" in
   "The setup of a local run with the sandbox runtime", point 6 of the isolation, the refusals), `docs/product.md`
   (the paragraph of the isolation), `docs/decisions.md` (row B40 after B39).
7. Both manifests: version 0.5.31.
8. `tests/product.py`: the scenario "the isolation of a run" prints `charter-container checks --print` with the two
   fields on a copy of its contract and a fake `GH_TOKEN`.

## Tests

New `tests/test_hosts_of_a_check.py`, with the stand-in `srt` of `tests/test_isolation_of_a_local_run.py`:

- `Settings.test_a_check_reaches_only_the_hosts_for_checks` (check 2): `charter-local` and `charter-container checks
  --print`, with and without `check_hosts`.
- `Settings.test_an_agent_and_a_reviewer_keep_the_settings_of_today` (check 2): `settings_of` for an agent and a
  reviewer, equal with and without the fields.
- `Environment.test_a_named_variable_goes_into_a_check_and_into_no_record` (check 3).
- `Contract.test_the_checker_refuses_a_token_of_claude_and_a_value` (check 4).
- `Contract.test_the_checker_refuses_a_host_that_is_not_bare` (check 4).
- `Contract.test_the_two_fields_are_refused_with_the_kind_container` (check 6).
- `Git.test_a_check_can_write_what_a_fetch_writes` (check 5).
- `Git.test_a_change_of_a_closed_part_stops_the_run_with_its_reason` (check 5): each closed part, in `charter-local`
  (no git command after the check: the stand-in `git` on the search path logs each call) and in `charter-container
  checks` (exit code 1).
- `Git.test_a_stop_holds_only_the_copy_whose_check_changed_it` (check 5): a stop of one copy leaves git in another copy
  running.
- `Git.test_a_change_after_a_first_error_keeps_the_first_error` (check 5): the reason names the first error, and
  `GitChanged` is chained to it.
- `Documents.test_the_schema_the_template_the_documents_and_the_version` (check 7).

The tests of today of the isolation run as they are (check 8); the product test (check 9).

## Files to change

- `charter/scripts/charter_check.py`, `charter/scripts/charter_container.py`, `charter/scripts/charter_local.py`
- `charter/schema/contract.toml`, `charter/templates/person.toml`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_hosts_of_a_check.py` (new), `tests/product.py`
- `plans/work-item-343.md` (this plan)
