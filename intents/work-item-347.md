# Intent: with one field of the contract of a person, each check of a local run runs on a commit that holds the newest main branch

Work item: #347. Approval: the merge of the change request that carries this file and its code, by the leader, the
approver of the high tier of the schema, the scripts, and the tests. The issue named no intent when this file was
written; this change request adds the line `Intent:` to it, as a planned run does.

## Goal

With one field of the contract of a person, each check of a local run runs on a commit that holds the newest main
branch. Some real repos have a check command that fetches the main branch at its start and refuses a commit that does
not hold its tip. Today a local run merges the newest main branch into the head commit only in the verdict, and before
a review only on a conflict or a failed check. So the checks of a run and of an answer fail each time the main branch
moved while the agent worked, even when the change has no fault. With the field, the program brings the newest main
branch in before those checks. With no value, each command works as today.

## In scope

- A new field of the contract of a person, `run.newest_main`, of kind `flag`:
  - Without a value it is `false`, and each command of `charter-local` works as today. A contract with no value reads
    as before, and `charter-person` writes none.
  - A value that is not a flag fails the contract checks (`charter_check.py all`), and the message names the field.
  - The reading of the contract by a command of the local run refuses such a value at its start with one line that
    names the field, as it does for `lines.on`.
  - It acts in a local run only. The code host does not read it.
- With `run.newest_main = true`, before the checks of a run (`checks` called from `steps` of
  `charter/scripts/charter_local.py`) and before the checks after an answer (`checks` called from `answer_once`):
  - The program fetches the main branch of the contract from `origin` in the clone, with a git command of its own
    outside the isolation, as `fetched` does today.
  - When the fetched tip is an ancestor of the head commit, it makes no merge commit, and the checks run on the head
    commit as today.
  - When the fetched tip is not an ancestor of the head commit, the program merges the tip into the head commit, as
    `merge_change` of the verdict does today: a merge commit made with `--no-ff`, `--no-verify`, and the message
    `MERGE_MESSAGE`, under the git identity of the clone, which is the person's. The checks run on that merge commit.
    The push of the step sends the merge commit to `run/<N>` with no force: `publish` for a run, the push of
    `answer_once` for an answer. The local branch `run/<N>` moves to the merge commit.
  - An answer that changed no path also gets the merge when the main branch moved. A kept result of the head commit
    then does not hold, and the checks run on the merge commit and push it. When the main branch did not move, the kept
    result of today holds.
- The gate of the boundary and the check of private material read the changes of the agent, not those of the moved main
  branch:
  - In a run, they read the change against the fetched tip.
  - In an answer, they read the commit of the answer against the head commit before the answer.
  - So a path or a text that came in with the main branch is no path of the agent and no hit of the change.
- The turn of the correction of private material (`corrected`) amends the commit of the agent, never the merge commit.
  When the main branch is not in the amended commit, the merge is made again on it before the checks of that turn. No
  commit that the run pushes holds the text that the turn removed, as today. The merge commit holds no change of an
  agent, except the resolution of a conflict by a turn on the main branch. The plan names the order of the commits.
- A conflict in that merge goes the way of today. The program aborts its merge and starts one turn of the agent on the
  main branch, `main_turn`, with the cause of a conflict and its files. A turn that does not resolve the conflict ends
  with the line for a person, `merge: a person merges: ...`, with the texts of today (`conflict` and
  `main_check_person`), and pushes nothing. In a run, the commit of the agent stays on the local branch `run/<N>`, and
  the run creates no change request. A merge that fails with no conflict ends with a failed step that names `git merge`,
  as in `main_test` today. The plan names how `main_turn` serves a run before its push and an answer.
- The temporary copy of the test of the main branch before a review (`main_test`) gets a git folder that a check
  command can fetch in and compare against. This holds with and without the field:
  - It has the remote `origin` with the address of the clone, `str(root.resolve())`.
  - It has the default fetch setting, `+refs/heads/*:refs/remotes/origin/*`.
  - The ref `refs/remotes/origin/<main branch>` points at the tip.
  - It holds the whole history of the head commit and of the tip: not shallow, with no `--depth`.
  - So `git fetch origin <main branch>` and `git merge-base --is-ancestor origin/<main branch> HEAD` pass there after
    the merge of the test. The copy stays outside the clone and the folder of the person, and is removed at its end.
- Each check starts and ends with a clean work tree. The program leaves no untracked file of its own in the clone or in
  the copy, and changes no file and no ref while a check runs: its fetch and its merge come before the first command of
  the checks. `tidy` runs after the checks as today.
- The record of the step names the merge. The record of a run and the record of an answer get one new field,
  `main_merge`:
  - With a merge commit, it holds the main branch, its fetched tip, and the merge commit.
  - With the field and a main branch that did not move, it holds the main branch and its tip, with the commit `null`.
  - Without the field, it is `null`.
  - One line of the output names the same: the main branch, its tip, and the merge commit, or that the main branch did
    not move.
- The schema `charter/schema/contract.toml` holds the field `run.newest_main`, of kind `flag`, with its note. The
  template `charter/templates/person.toml` holds it as a comment line in the table `[run]`, `# newest_main = true`, with
  a comment that says what it does. So a new contract gets no value.
- The documents:
  - `docs/contract.md` has the row of `run.newest_main` in the table of the fields, after `run.mode`. It also has one
    part, in "The local run" or in "The answers of a local run", that says when the program merges the newest main
    branch, that the merge commit is pushed with the step, and how a conflict goes. That part names the small race that
    stays: the main branch can move between the merge of the program and the fetch of the check command; the check then
    fails, and a person starts the step again.
  - `docs/product.md`, in its paragraph of the test of the main branch before each review: with the field of the
    contract of a person, the checks of a run and of an answer run on a commit that holds the newest main branch.
  - `docs/decisions.md` gets a new row B41 in the group B, after B40, dated 2026-12-31. Its decision: a field of the
    contract of a person merges the newest main branch into the head commit before the checks of a run and of an answer,
    a merge and not a rebase, with no second try. Its reason names the check command of a real repo that refuses a
    commit that does not hold the newest main branch.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  version 0.5.32. A new field with no value asks nothing of an adopter, so the last digit rises (decision D20).
- A new test file `tests/test_newest_main_before_the_checks.py`. The tests of today of the main branch of a local run,
  `tests/test_local_main_branch.py`, pass as they are.
- The product test gets a new scenario, "the newest main branch before the checks of a local run", in
  `tests/product.py`. It uses the clone, the bare origin, and the folder of the scenario "a local run", with a copy of
  its contract that holds `run.newest_main = true`. A commit on the main branch of the origin does not conflict with
  the work of the fake agent, and the check command of the copy refuses a head commit that does not hold
  `origin/main`. Then `charter-local --issue N` ends with the code of a published run, and the pushed tip of `run/<N>`
  is a merge commit whose parents are the commit of the agent and the moved tip. The record of the run names that
  merge in `main_merge`, and the clone is back on `main` with no change. The other scenarios pass as they are, among
  them "the main branch of a local run".

## Out of scope

- A second try of a check when the main branch moved in the seconds between the merge and the fetch.
- A rebase in place of the merge.
- The verdict and the merge line: they merge the newest main branch already.
- The test of the main branch before a review, except for the git folder of its copy: with the field, it runs as today.
- The run on the code host, the workflow files, and the templates of a workflow.
- A value of the field in the contract `charter.toml` of this repo, and a change of `AGENTS.md`, of `CLAUDE.md`, or of
  a file under `intents/`, `.github/`, or `.claude/`: a run with no person does not change them.
- A test that reaches a host or starts the real sandbox runtime: the tests use a local bare origin and the fake runtime
  of today.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The automatic checks start no real sandbox runtime, run no
model, and call no code host. They use a bare origin in a temporary folder.

## Automatic checks

1. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
2. With no value of `run.newest_main`, the git commands of the program before the checks of a run and before the checks
   after an answer are the commands of today: no fetch of the main branch after the agent and no merge. The record
   holds `main_merge` as `null`.
   test: `tests/test_newest_main_before_the_checks.py::Off.test_with_no_value_the_git_commands_are_the_commands_of_today`
3. With the field, and a main branch that moved while the agent worked, the checks of a run run on a merge commit
   whose parents are the commit of the agent and the moved tip. That merge commit is the tip of `run/<N>` of the origin
   after the push, and the record names the main branch, the tip, and the merge commit. With a main branch that did not
   move, no merge commit is made, and the checks run on the commit of the agent.
   test: `tests/test_newest_main_before_the_checks.py::Run.test_the_checks_of_a_run_run_on_the_newest_main_branch`
   test: `tests/test_newest_main_before_the_checks.py::Run.test_a_main_branch_that_did_not_move_gives_no_merge_commit`
4. The same for the checks after an answer: a merge commit whose parents are the commit of the answer and the moved
   tip, pushed to `run/<N>`. An answer that changed no path gets the merge commit when the main branch moved, and keeps
   the result of today when it did not.
   test: `tests/test_newest_main_before_the_checks.py::Answer.test_the_checks_after_an_answer_run_on_the_newest_main_branch`
5. With the field and a moved main branch, the gate of the boundary and the check of private material name no path and
   no text that came in with the main branch. The correction of private material amends the commit of the agent and
   not the merge commit.
   test: `tests/test_newest_main_before_the_checks.py::Gate.test_the_gate_reads_only_the_changes_of_the_agent`
6. With the field, a conflict of the merge gives the turn of the agent on the main branch. A turn that does not resolve
   it gives the line `merge: a person merges: ...` with the texts of today, and pushes nothing, in a run and in an
   answer.
   test: `tests/test_newest_main_before_the_checks.py::Conflict.test_a_conflict_gives_the_turn_and_the_line_for_a_person`
7. In the temporary copy of the test of the main branch, after the merge of the test, these hold: `git fetch origin
   <main branch>` from the local clone as the remote passes, `git merge-base --is-ancestor origin/<main branch> HEAD`
   passes, `git rev-parse --is-shallow-repository` prints `false`, and the fetch setting of `origin` is the default.
   test: `tests/test_newest_main_before_the_checks.py::Copy.test_the_copy_of_the_test_can_fetch_and_compare_the_main_branch`
8. Each check starts and ends with a clean work tree: after a run and after an answer with the field, `git status
   --porcelain --ignored` of the clone names no file of the program, and no ref changes while a check command runs.
   test: `tests/test_newest_main_before_the_checks.py::Run.test_each_check_starts_and_ends_with_a_clean_work_tree`
9. The contract checks refuse a value of `run.newest_main` that is not a flag, and so does a command of the local run
   at its start, each with a line that names the field. The schema holds the field of kind `flag`, and the template of
   the contract of a person holds it as a comment line only. `docs/contract.md` names the field in the table of the
   fields and names the race between the merge and the fetch of the check command. `docs/product.md` names the field.
   `docs/decisions.md` holds the row B41 after B40, dated 2026-12-31. Both manifests name one version, 0.5.32 or later.
   test: `tests/test_newest_main_before_the_checks.py::Contract.test_a_value_that_is_not_a_flag_is_refused`
   test: `tests/test_newest_main_before_the_checks.py::Documents.test_the_schema_the_template_the_documents_and_the_version`
10. The tests of today of the main branch of a local run pass as they are.
    test: `tests/test_local_main_branch.py::Test.test_a_main_branch_that_merges_changes_nothing`
    test: `tests/test_local_main_branch.py::Turn.test_a_turn_that_does_not_resolve_goes_to_a_person`
11. The product test passes, with the new scenario "the newest main branch before the checks of a local run". In it, a
    check command that refuses a head commit that does not hold `origin/main` passes after the main branch moved, the
    pushed tip of `run/<N>` is a merge commit with the commit of the agent and the moved tip as its parents, and the
    clone is on `main` with no change. The scenario "the main branch of a local run" passes as it is.
    command: `python3 tests/product.py`

## Manual checks

12. In the session of a real repo, with `run.newest_main = true` in the contract of a person and the hosts for checks
    that the repo needs, a check line fetches the main branch and refuses a head commit that does not hold it. It passes
    in a run and in an answer after the main branch moved during the work of the agent.
    who: the leader. Not automatic: only a real main branch that moves during the work of a real agent shows it, and a
    run of an agent has no network and no code host.
