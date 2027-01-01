# Plan: the test of the main branch before a review passes for a check command that fetches the main branch when the isolation closes the clone, and the documents name a variable for the login of a check that the program itself does not read (#349)

Intent: `intents/work-item-349.md`, checks 1 to 6; check 7 is manual, by the leader.

## Steps

1. `charter/scripts/charter_local.py`, `main_test`: the copy fetches the head commit and the tip from the clone by its
   path, with a git command of the program outside the isolation, `git fetch --quiet --no-tags <clone> <head> <tip>`,
   and no remote of the copy names the clone. Then `git remote add origin <address>`, where the address is
   `git remote get-url origin` of the clone (the default fetch setting), and `refs/remotes/origin/<main>` at the tip,
   as in 0.5.33. No `--depth`: the whole history stays.
2. `docs/contract.md`:
   - "The hosts and the login of a check": the example of `isolation.check_variables` is `CHECK_READ_TOKEN`, the check
     line is `export GH_TOKEN="$CHECK_READ_TOKEN" && gh auth setup-git && <command>`, and one sentence says why: the
     program's own commands of the code host inherit the environment of the person, so a token that can only read, in
     `GH_TOKEN` or `GITHUB_TOKEN`, breaks the push, the creation of the change request, and the merge.
   - The row of `isolation.check_variables` in the table of the fields names `CHECK_READ_TOKEN`.
   - "The newest main branch before the checks of a local run": the sentence on the temporary copy names the address
     of `origin` of the clone and the fetch of the two commits from the clone by the program.
3. `charter/templates/person.toml`: `# check_variables = ["CHECK_READ_TOKEN"]`, with a comment that the check line sets
   `GH_TOKEN` from it, and why. A comment line only.
4. Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: 0.5.34.
5. `tests/product.py`, the scenario "the main branch of a local run": before the conflict, the main branch moves with a
   new file and no conflict, and `charter-local --review` runs, with a copy of the contract whose check command writes
   `git remote get-url origin` of its work tree to a file; the file holds the address of the bare origin, not the path
   of the clone.
6. `docs/product.md` does not name the remote of the copy, so it stays; the change request holds the line
   `No document change: <reason>`.

## Tests

New `tests/test_copy_of_the_main_branch_test.py`, on the clone, the bare origin, and the fakes of
`tests/test_newest_main_before_the_checks.py`:

- `Copy.test_the_origin_of_the_copy_is_the_origin_of_the_clone` (check 2): the fake check logs `git remote get-url
  origin`, the remotes, and `.git/config` of the copy; the address is the bare origin, no remote and no line holds the
  path of the clone, the fetch setting is the default, and `refs/remotes/origin/main` is at the tip.
- `Closed.test_a_check_fetches_the_main_branch_while_the_clone_is_closed` (check 3): the fake `docker` of the check step
  makes the folder of the clone unreadable (`chmod 000`) for the time of the step and gives its mode back at its end;
  in that time the check runs `git fetch origin main`, `git merge-base --is-ancestor origin/main HEAD`, and
  `git rev-parse --is-shallow-repository`, and first proves that the clone cannot be read. The test ends with "with
  no conflict, and each check passes", and the clone has no change. Skipped when the user of the test is root, who
  reads a folder of mode 000.
- `Documents.test_the_example_variable_is_one_that_gh_and_git_do_not_read` (check 4).

Changed: `tests/test_hosts_of_a_check.py::Documents.test_the_schema_the_template_the_documents_and_the_version`
checks `# check_variables = ["CHECK_READ_TOKEN"]` (check 5). The test of the copy of work-item-347 passes as it is.

## Files to change

- `charter/scripts/charter_local.py`
- `charter/templates/person.toml`
- `docs/contract.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_copy_of_the_main_branch_test.py` (new), `tests/test_hosts_of_a_check.py`, `tests/product.py`
- `plans/work-item-349.md` (this plan)
