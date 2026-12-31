# Plan: with one field of the contract of a person, each check of a local run runs on a commit that holds the newest main branch (#347)

Intent: `intents/work-item-347.md`, checks 1 to 11; check 12 is manual, by the leader.

## Steps

1. `charter/scripts/charter_local.py`:
   - `FIELD_NEWEST_MAIN = "run.newest_main"` and `newest_main_on(contract)`: True only for `true`, False with no value;
     another value is refused with the line `refused: <contract>: field run.newest_main: expected true or false`, as
     `lines_on`. `check_start` reads it right after `run.mode`, before the contract checks, into
     `start.newest_main`.
   - `merge_main(start, issue, head, on_branch)`: the main branch of the contract fetched from `origin` with
     `fetched`, outside the isolation. A tip that is an ancestor of `head` gives the line `main_still` and no merge.
     Else `git merge --quiet --no-edit --no-verify --no-ff -m MERGE_MESSAGE <tip>` in the clone (the git identity of
     the clone), and the line `main_merged` with the main branch, the tip, and the merge commit. A failed merge with no
     file of a conflict aborts and ends as a failed step that names `git merge`. A conflict aborts the merge, prints
     `main_conflict`, and starts `main_turn` with `in_step=True`. Returns the value of the field `main_merge` of the
     record: `{"branch", "tip", "commit"}`, the commit `null` when the main branch did not move.
   - `main_turn(..., in_step=False)`: with `in_step`, the turn makes the merge commit and runs the gate of its own
     changed paths as today, but runs no check and pushes nothing: the checks and the push of the step that called it
     serve (the run: `checks` and `publish`; the answer: `checks` and its push). A turn that does not resolve raises
     `PersonMerges` with the texts of today (`conflict`), and puts the clone back at the commit of the agent.
   - The run (`steps`): after the commit of the agent and before `checks`, with the field and a commit of the agent,
     `merge_main(..., on_branch=True)`. After a turn, the local branch `run/<N>` moves to the merge commit
     (`move_local`) and is checked out again. `record.commit` is the pushed commit: the merge commit, or the commit of
     the agent. The gate and the check of private material read the change against the fetched tip when a merge
     commit was made, else against the base of the run.
   - The correction of private material (`corrected`): with a merge commit, the branch goes back to the commit of the
     agent (`git reset --hard <agent commit>`) before the turn, so the amend changes the commit of the agent and
     never the merge commit; with the field, `merge_main` runs again on the amended commit before the checks of the
     turn. The order of the commits: the commit of the agent (amended by a correction), then the merge commit with
     the commit of the agent and the tip as its parents, the one tip that `publish` pushes.
   - `run`: `PersonMerges` from `steps` gives the record the outcome `a person merges`, the line
     `merge: a person merges: ...` with no line `reason:`, no change request, and the exit code 3. The commit of the
     agent stays on the local branch `run/<N>`.
   - The answer (`answer_once`): after the commit of the answer and before the checks, with the field,
     `merge_main(..., on_branch=False)` on the commit of the answer or the head commit. A kept result of the head
     commit holds only with no merge commit. The gate reads the commit of the answer against the head commit before
     the answer (`changed_paths(root, head, target)`). The push sends the merge commit, or the commit of the answer;
     an answer with no changed path and a merge commit pushes the merge commit. `PersonMerges` gives the record the
     outcome `a person merges`, keeps the commit of the answer on a local branch as a failed answer, pushes nothing,
     and `answer` prints the line and ends with the exit code 3.
   - The records: `Record` writes `main_merge` (null without the field) for a run and an answer; `ListRecord` writes
     none.
   - `main_test`: the copy gets `git remote add origin <clone>` (the default fetch setting), the fetch of the head
     commit and of the tip from `origin` with no `--depth`, and `refs/remotes/origin/<main branch>` at the tip.
2. `charter/schema/contract.toml`: the field `run.newest_main`, kind `flag`, with its note.
3. `charter/templates/person.toml`: `# newest_main = true` in `[run]`, with a comment that says what it does.
4. Documents: `docs/contract.md` (the row after `run.mode`; one part in "The local run" with the race; the record
   field and the exit code in "The answers of a local run"), `docs/product.md` (the paragraph of the test of the main
   branch), `docs/decisions.md` (row B41 after B40, dated 2026-12-31).
5. Both manifests: version 0.5.33 (0.5.32 is on the main branch since #334).
6. `tests/product.py`: the scenario "the newest main branch before the checks of a local run".

## Tests

New `tests/test_newest_main_before_the_checks.py`, with the fake `gh` and `docker` of the tests of the local run and of
the answers; the fake developer can move the main branch of the bare origin while it works, and a fake check logs the
work tree, its refs, and the parents of `HEAD`:

- `Off.test_with_no_value_the_git_commands_are_the_commands_of_today` (check 2): a logging `git` on the path; no fetch
  of the main branch after the agent and no merge, in a run and in an answer; `main_merge` is null.
- `Run.test_the_checks_of_a_run_run_on_the_newest_main_branch` (check 3).
- `Run.test_a_main_branch_that_did_not_move_gives_no_merge_commit` (check 3).
- `Run.test_each_check_starts_and_ends_with_a_clean_work_tree` (check 8).
- `Answer.test_the_checks_after_an_answer_run_on_the_newest_main_branch` (check 4), with an answer that changed no
  path.
- `Gate.test_the_gate_reads_only_the_changes_of_the_agent` (check 5): a closed path and a private text on the main
  branch; the correction amends the commit of the agent.
- `Conflict.test_a_conflict_gives_the_turn_and_the_line_for_a_person` (check 6), in a run and in an answer.
- `Copy.test_the_copy_of_the_test_can_fetch_and_compare_the_main_branch` (check 7).
- `Contract.test_a_value_that_is_not_a_flag_is_refused` (check 9).
- `Documents.test_the_schema_the_template_the_documents_and_the_version` (check 9).

The tests of today of the main branch of a local run run as they are (check 10); the product test (check 11).

## Files to change

- `charter/scripts/charter_local.py`
- `charter/schema/contract.toml`, `charter/templates/person.toml`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_newest_main_before_the_checks.py` (new), `tests/product.py`
- `tests/test_local_run.py`: the set of the fields of the record of a run holds `main_merge`, null with no value of
  the field.
- `plans/work-item-347.md` (this plan)
