# Intent: the test suite does not fail when git cleans a test repo in the background

Work item: #278. Approval: the merge of the change request that carries this file and its code.

## Goal

The test suite does not fail when git cleans a test repo in the background.

## In scope

- The reason, from the issue. A test copies the folder `.git` of a small test repo. After a commit, git starts a
  cleanup in the background, and that cleanup removes its lock file, `objects/maintenance.lock`, in the middle of the
  copy. The copy then fails. Two test jobs of 2026-12-15 failed in this way, each in another test, and passed at
  their second start. Since the runner runs the test files at the same time, the race shows more often.
- The runner of the test suite, `tests/suite.py`, gives each child process the settings `maintenance.auto = false`
  and `gc.auto = 0` of git, through the variables `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_<n>`, and
  `GIT_CONFIG_VALUE_<n>` of the environment, in its one function of the environment of a child. The variables come
  after the settings that the environment of the runner holds already, and remove none of them.
- So each git command of each test has the settings, and so has a git command that a script under test starts with
  the environment that it got.

## Out of scope

- The form `python3 -m unittest discover -s tests`. It has no environment of the runner, and the race stays possible
  there.
- A change of a test that copies a `.git` folder.
- The copy of the folder `.git` in the workflow `run`. The same race is possible there; no run showed it.
- A change of a file of a plugin. So no version changes.

## Acceptance checks

Checks 1 and 2 are automatic. Check 2 is commands. Check 3 is manual.

## Automatic checks

1. In a child process of the runner, a real git reads `maintenance.auto` as `false` and `gc.auto` as `0`, and a
   setting that the environment of the runner held is still there. The variables continue the count of the
   environment.
   test: `tests/test_suite_runner.py::Git.test_git_starts_no_cleanup_in_the_background_in_a_child_process`
   test: `tests/test_suite_runner.py::Git.test_the_settings_come_after_the_settings_of_the_environment`
2. `python3 charter/scripts/charter_gate.py quality --contract charter.toml` and
   `python3 charter/scripts/charter_check.py all charter.toml` pass, and `python3 tests/product.py` passes.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
   command: `python3 tests/product.py`

## Manual checks

3. Manual, the leader, because a race shows only over many runs: in the ten test jobs of the code host after the
   merge, no test fails with a missing file of a `.git` folder. Drafted by the agent, reviewed by an agent that is not
   the author, confirmed by the leader.
