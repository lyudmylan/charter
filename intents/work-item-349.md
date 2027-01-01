# Intent: the test of the main branch before a review passes for a check command that fetches the main branch when the isolation closes the clone, and the documents name a variable for the login of a check that the program itself does not read

Work item: #349. Approval: the merge of the change request that carries this file and its code, by the leader, the
approver of the high tier of the scripts, the tests, and the templates.

## Goal

The test of the main branch before a review passes for a check command that fetches the main branch when the isolation
closes the clone, and the documents name a variable for the login of a check that the program itself does not read.
Two faults of the version 0.5.33 give a wrong result in a local run of a real repo with the kind `sandbox-runtime`:

- The temporary copy of the test of the main branch (`main_test` of `charter/scripts/charter_local.py`) has the remote
  `origin` with the path of the clone. A check step can read the copy and not the clone, so a check command that
  fetches the main branch fails there with "does not appear to be a git repository", with no fault of the change, and
  the program gives the agent a turn for a failed check.
- The contract document and the template of the contract of a person give `GH_TOKEN` as the example of a name for
  `isolation.check_variables`, with the advice of a token that can only read. The program's own `gh` and `git`
  commands read the same variable of the environment of the person, so the push of the branch, the creation of the
  change request, and the merge get a token that cannot write.

## In scope

- The temporary copy of the test of the main branch before a review (`main_test`):
  - The program fetches the head commit and the tip of the main branch into the copy from the clone with a git command
    of its own, outside the isolation, by the path of the clone given to that one command (for example
    `git fetch --quiet --no-tags <path of the clone> <head> <tip>`), and not through a remote of the copy.
  - The copy then gets the remote `origin` with the address that `origin` of the clone has (`git remote get-url
    origin` in the clone), with the default fetch setting `+refs/heads/*:refs/remotes/origin/*`.
  - The ref `refs/remotes/origin/<main branch>` points at the tip, and the copy holds the whole history of the two
    commits: not shallow, with no `--depth`. These stay as in 0.5.33.
  - No remote and no line of the settings of the copy (`.git/config`) holds the path of the clone. The fetch by path
    leaves no remote and no setting; `FETCH_HEAD` of the copy is no setting.
  - So a fetch of a check command in the copy goes where the same fetch goes in the clone, with the hosts and the login
    of a check of the contract of the person.
  - The clone gets no change, as today: no branch, no ref, no file. The copy stays outside the clone and the folder of
    the person, and is removed at its end.
  - When the clone has no remote `origin`, the test of the main branch goes as today, since `fetched` of the main
    branch from `origin` comes first and fails there.
- `docs/contract.md`, the section "The hosts and the login of a check":
  - The example of a name for `isolation.check_variables` is a variable that `gh` and `git` do not read, such as
    `CHECK_READ_TOKEN`, and not `GH_TOKEN` or `GITHUB_TOKEN`. The row of `isolation.check_variables` in the table of
    the fields names the same example.
  - The check line sets `GH_TOKEN` from that variable inside the step, such as
    `export GH_TOKEN="$CHECK_READ_TOKEN" && gh auth setup-git && <command>`. The words `gh auth setup-git` stay.
  - One sentence says why: the program's own commands of the code host inherit the environment of the person, and a
    token that can only read breaks the push, the creation of the change request, and the merge.
- `charter/templates/person.toml`: the comment line of `check_variables` names the same example,
  `# check_variables = ["CHECK_READ_TOKEN"]`, and its comment says that the check line sets `GH_TOKEN` from it, and why.
  It stays a comment line only.
- `docs/contract.md`, the section "The newest main branch before the checks of a local run": the sentence on the
  temporary copy says that its remote `origin` has the address of `origin` of the clone, not the path of the clone, and
  that the program fetches the two commits from the clone itself.
- The test `tests/test_hosts_of_a_check.py::Documents.test_the_schema_the_template_the_documents_and_the_version`
  checks the new example line of the template in place of `# check_variables = ["GH_TOKEN"]`. The test
  `tests/test_newest_main_before_the_checks.py::Copy.test_the_copy_of_the_test_can_fetch_and_compare_the_main_branch`
  passes as it is, or with its assertions on the address of `origin` changed to the new address.
- A new test file `tests/test_copy_of_the_main_branch_test.py`.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  version 0.5.34. Nothing is asked of an adopter, so the last digit rises (decision D20).
- The change request changes `docs/product.md` only when its text of the test of the main branch names the remote of
  the copy; otherwise it holds the line `No document change: <reason>`.

## Out of scope

- A refusal of a name in `isolation.check_variables` that `gh` or `git` reads.
- An `origin` of the clone that is a path of the computer: the person names that path in `isolation.read`, as for each
  other check.
- The text of a change request, the session files of a step, the branch of a merged change request, and the sleep of a
  Mac: each is a later decision of the leader.
- The run on the code host, the workflow files, and the templates of a workflow.
- The checks of a run and of an answer in the clone, and the field `run.newest_main`: they work as in 0.5.33.
- A change of `charter.toml`, `AGENTS.md`, `CLAUDE.md`, or a file under `intents/`, `.github/`, or `.claude/`: a run
  with no person does not change them.
- A test that reaches a host or starts the real sandbox runtime.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The automatic checks start no real sandbox runtime, run no
model, and call no code host. They use a bare origin in a temporary folder as the `origin` of the clone, and the fake
runtime of the tests of today.

## Automatic checks

1. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
2. In the temporary copy of the test of the main branch, `git remote get-url origin` gives the address of `origin` of
   the clone (the bare origin), and no remote and no line of `.git/config` of the copy holds the path of the clone. The
   fetch setting of `origin` is the default, and `refs/remotes/origin/<main branch>` is at the tip.
   test: `tests/test_copy_of_the_main_branch_test.py::Copy.test_the_origin_of_the_copy_is_the_origin_of_the_clone`
3. With a clone whose `origin` is a local bare remote, and a main branch that moved: while the folder of the clone is
   closed to each read of the check step (the plan names how the test closes it, such as a fake runtime that makes the
   folder unreadable for the time of the step), `git fetch origin <main branch>` passes in the copy, `git merge-base
   --is-ancestor origin/<main branch> HEAD` passes, and `git rev-parse --is-shallow-repository` prints `false`. The test
   of the main branch ends with "with no conflict, and each check passes", and the clone has no change.
   test: `tests/test_copy_of_the_main_branch_test.py::Closed.test_a_check_fetches_the_main_branch_while_the_clone_is_closed`
4. `docs/contract.md` and `charter/templates/person.toml` give neither `GH_TOKEN` nor `GITHUB_TOKEN` as a name for
   `isolation.check_variables` (no `check_variables = [...]` example and no table row example with either name), the
   template keeps the field as a comment line only, and `docs/contract.md` holds the sentence on the cause: the program's
   own commands inherit the environment of the person, and a token that can only read breaks the push, the creation of
   the change request, and the merge. Both manifests name the version 0.5.34.
   test: `tests/test_copy_of_the_main_branch_test.py::Documents.test_the_example_variable_is_one_that_gh_and_git_do_not_read`
5. The tests of today of the hosts of a check and of the copy of the test pass, with the new example line in the test
   of the documents.
   test: `tests/test_hosts_of_a_check.py::Documents.test_the_schema_the_template_the_documents_and_the_version`
   test: `tests/test_newest_main_before_the_checks.py::Copy.test_the_copy_of_the_test_can_fetch_and_compare_the_main_branch`
   test: `tests/test_local_main_branch.py::Test.test_a_main_branch_that_merges_changes_nothing`
6. The product test passes. Its scenario "the main branch of a local run", whose clone has the bare origin as `origin`,
   shows the change: in the test of the main branch before a review, the check command of the copy reads `git remote
   get-url origin` and finds the address of the bare origin, not the path of the clone. The other scenarios pass as they
   are.
   command: `python3 tests/product.py`

## Manual checks

7. In the session of a real repo, with the kind `sandbox-runtime` and the hosts and the login of a check in the
   contract of a person (a variable such as `CHECK_READ_TOKEN`, set to `GH_TOKEN` in the check line), the test of the
   main branch before a review passes for a check line that fetches the main branch, after the main branch moved between
   the run and the answer; the push, the change request, and the merge of the program still work with the person's own
   `GH_TOKEN`.
   who: the leader. Not automatic: only a real isolation closes the clone to a step, and a run of an agent has no
   network, no code host, and no real sandbox runtime.
