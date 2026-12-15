# Plan: the test suite does not fail when git cleans a test repo in the background (#278)

Intent: `intents/tests-start-no-background-cleanup-of-git.md`, checks 1 and 2. Check 3 is manual, after the merge.

## Steps

1. `tests/suite.py`: `GIT_SETTINGS`, the two settings, in the block of the names at the top. `git_settings(env)`
   gives the variables `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_<n>`, and `GIT_CONFIG_VALUE_<n>` for them, numbered after
   the count that the environment holds. `environment` adds them to the environment of each child.
2. The head text of the runner names the environment of git.

## Files

`tests/suite.py`, `tests/test_suite_runner.py`, `intents/tests-start-no-background-cleanup-of-git.md`,
`plans/tests-start-no-background-cleanup-of-git.md`.

## Tests

`tests/test_suite_runner.py`, a new class `Git`:

- A small test file, run by the runner, makes a repo with a real git and writes what `git config --get` gives for
  the two settings and for `user.name`. The test starts the runner with one setting of its own in the environment,
  `user.name`, and reads the three values. Skipped on a computer with no git.
- The function of the variables: with an empty environment, the five variables; with a count of 3 in the
  environment, the count 5 and the keys 3 and 4.
