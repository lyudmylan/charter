# Plan: a local run finds a conflict with the main branch before the verdict, and the agent gets one turn to resolve it (#281)

Intent: `intents/work-item-281.md`, checks 1 to 11.

## Steps

1. `charter/scripts/charter_local.py`:
   - `main_test(start, base_ref, head)`: fetches the base branch from `origin`. When its tip is an ancestor of the
     head commit, one line says that the main branch did not move. Else a temporary copy outside the clone and the
     folder of the person: `git init`, a fetch of the head commit and of the tip from the clone, the head commit
     detached, and `git merge --no-ff` of the tip with no hook, by the git identity of the clone. A conflict gives its
     files (`git diff --name-only --diff-filter=U`); with no conflict, each command of `checks.quality` runs on the
     copy in a fresh step of the isolation with no token (`step_run` on a copy of the `Start` whose root is the copy),
     and a failed one gives its command and the end of its output. The copy goes at the end. One line of the three
     forms of the intent.
   - `main_turn(...)`: in the clone, detached at the head commit, `git merge --no-commit --no-ff` of the tip; the
     files staged and the tree written, the state before the turn; one step of the developer with the brief
     `MAIN_BRIEF` (`main_brief`) and the command line of an agent of a local run; then no mark of a conflict in the
     files of the conflict, the files staged, the paths that the agent changed against that tree, the merge commit
     with the message `Merge <base> into run/<N>: <title>`, each check (`checks`), the gate `boundary` and the
     instruction files on the paths of the agent, the push to `run/<N>` with no force and no hook, and `move_local`.
     A failure aborts the merge, puts the clone back at the head commit, and raises `PersonMerges` with the line
     `merge: a person merges: ...` of the verdict (the conflict and its files, or the failed check and its command).
   - `MainRecord`: the record `records/<stamp>-issue-<N>-main.json`, kind `main branch`, for each turn, also a
     failed one; one printed line with the outcome, the turns, and the cost.
   - `main_branch(...)`: the test, and the turn when the test fails; returns the head commit and the tip.
   - `review()`: the test before the review; `PersonMerges` prints the line and gives the exit code 3.
   - `answer()`: the test before each review that the loop starts; the base of the changed paths is the tip after a
     turn; `PersonMerges` prints the line and gives the exit code 3, with no line `reason:` after it, so `--queue`
     reads the line `merge: `.
   - `checks()`: the failed command goes with the exception, `Ended.command`.
   - The docstring of the module and the help of `--review` and `--answer`.
2. `docs/contract.md`, sections "The review of a local run" and "The answers of a local run": the test, its lines,
   the turn, its record, the line for a person, the exit code 3 of `--review`, and the exception to "writes nothing
   into the clone", each with the version 0.5.5.
3. `docs/product.md`: one sentence in the paragraph of the review and the answers of a local run.
4. `docs/decisions.md`: one row in group B, dated 2026-12-16.
5. Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: 0.5.5.
6. `tests/product.py`: a new scenario "the main branch of a local run", after the scenario "a list of issues of a
   local run", with its three steps.

## Files

`charter/scripts/charter_local.py`, `docs/contract.md`, `docs/product.md`, `docs/decisions.md`,
`charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`,
`tests/test_local_main_branch.py`, `tests/product.py`, `plans/work-item-281.md`.

## Tests

`tests/test_local_main_branch.py`, a new file, with the fake `gh` of `tests/test_local_answer.py` and a fake `docker`
built from its fake: a check fails when a file of the mounted folder holds the word `BROKEN`, and the developer writes
the files of `FAKE_CHANGES`. Classes: `Test` (check 1), `Turn` (checks 2, 3, 4, 5), `Record` (check 6), `Queue`
(check 7), `Texts` (check 8). The product test gets its new scenario (check 11). The existing tests must still pass
(check 9), and the quality commands of the contract (check 10).
