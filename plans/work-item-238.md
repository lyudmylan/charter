# Plan: work item 238

## Steps

1. The local run (`charter/scripts/charter_local.py`): the option `--verdict`. The parser refuses `--verdict` with
   `--review` or with `--answer`, and `--skill` with `--verdict` (as today: `--skill` needs `--review` or `--answer`).
   - The start: `check_start` gets a flag `token`; the verdict starts no agent, so it asks no token of Claude. The
     start keeps the effective contract of the person, for the decision and the source of the record. Then the change
     request of `run/<N>` open (`change_request`), the base branch and `run/<N>` fetched from `origin`, the fetched tip
     the head commit of the change request, and the merge base.
   - The checks on the head commit: the clone detached at the head commit; each command of `checks.quality` in a fresh
     container with no token, as `checks` does; each gives `pass` or `fail` by its exit code, named by its command,
     and a failure does not stop the verdict. The work tree goes back to the commit after each command.
   - The facts, `verdict_facts`: the facts of `local_facts` (the change request, the linked open issue, the changed
     paths, no unresolved thread, the branch, the head commit, the reports of `reviews/`, the commit and the files not
     read of the newest report, the answered commits, the lines `For a person:`, the small points), with the results of
     the checks, the details of the changed paths against the merge base (`git diff --numstat` and
     `--name-status`, with no renames: the status, the count of deleted lines), the lines `Test change:` and the line
     of the dropped findings of the agent of the newest report (`test_judgments`, `drop_judgment`), the dropped
     findings of the records of the answers (`dropped_lines`, in the form of the collector: the text after
     `Dropped finding:`), and the run from the newest record of the local run of the issue in `records/` (no `kind`, a
     commit), or no run. No label and no approval of an issue.
   - The decision: `charter_gate.gate_verdict` and `charter_gate.build_record`, unchanged; the verdict `ready`,
     `waits`, or `not ready` as `cmd_verdict` names it; the program prints the first line and each reason as
     `charter-gate verdict` does.
   - The merge, `merge_change`: only when the record has `merge_by_verdict` true. The base branch fetched again; when
     its tip is not an ancestor of the head commit, `git merge --no-edit` of that tip into the detached head commit,
     with no hook (a conflict: `git merge --abort`, the outcome `update failed`), each quality command again in a fresh
     container on the merge commit (a failure: `update failed`), and `git push --no-verify` of the merge commit to
     `run/<N>` of `origin`, with no force (refused: `update failed`). Then `gh pr merge <number> --merge
     --match-head-commit <commit>`; a refusal gives `merge refused`. Else the outcome `a person merges`, and one line
     `merge: a person merges: <the reason>` with the address of the change request and the path of the record.
   - The evidence record: the record of `build_record`, with the fields of the local run `change_request_url`,
     `merge_outcome`, `update_commit`, `update_checks`, written as one JSON file
     `evidence/<stamp>-issue-<N>.json` of the folder of the person, also when the verdict is not ready.
   - The exit code: 0 merged, 3 ready and a person merges, 1 not ready, refused, or a failed step, 2 cannot run. The
     clone goes back to its branch at the end, also after a failure, with no change. No `gh` command writes but
     `pr merge`; no comment, no check, no edit.
   - The usage text names `--verdict`.
2. The template of the contract of a person (`charter/templates/person.toml`): `[tiers.all]` with `paths = ["**"]`,
   `review = "deep"`, `approver = "leader"`, `approvals = 1`, and `[review] code_blocks = false`, each with a comment
   line that a person merges until the person sets the approver `agent` and the flag to true.
3. Documents: `docs/product.md` (the level of a person and the packaging), `docs/contract.md` (`--verdict`, its steps,
   its exit codes, `evidence/`, the fields of the local run in the record, the tier of the contract of a person),
   `docs/decisions.md` (a row B13).
4. Both manifests: 0.3.67.

## Files

`charter/scripts/charter_local.py`, `charter/templates/person.toml`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `docs/product.md`, `docs/contract.md`, `docs/decisions.md`,
`tests/test_local_verdict.py`, `tests/product.py`, `plans/work-item-238.md`.

## Tests

`tests/test_local_verdict.py`, with the classes `Merge`, `Tier`, `Decision`, `Update`, `Host`, `Record`, and `Texts`:
the seven named tests of the intent. A fake `gh` and a fake `docker` stand on the path; the origin is a bare git repo in
a temporary folder; the reports of `reviews/` and the records of `records/` are fixtures of the folder of the person.
The fake `docker` runs a check command by its text and fails a command that names the word of the test; it records
each call. The fake `gh` records each call and answers `api user`, `issue view`, `pr view`, and `pr merge` (with a code
that the test sets). The `Decision` test compares `gate_verdict` on the facts of the program with the output and the
record of `charter_gate.py verdict` on the same facts as a file, and checks that the dropped findings of the facts
come from the records of the answers. The clone back on its branch with no change is checked after a success (`Merge`)
and after each failure (`Tier`: not ready; `Update`: a conflict and a failed check on the merge commit). The product test gets the scenario "the verdict of a
local run". The existing tests run as they are.
