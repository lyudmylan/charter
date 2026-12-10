# Plan: work item 237

## Steps

1. The local run (`charter/scripts/charter_local.py`): the option `--answer`, with `--skill DIR` as for `--review`;
   `--answer` with `--review` is refused by the parser.
   - The review of one head commit becomes one function, `review_head`, that `--review` and `--answer` both call: the
     review folder, the reviewer in its container, the report in `reviews/`. `--review` does as before.
   - The review folder gets `answers.md` when the records of the answers of the issue that ended in a push, in `records/`, hold a line
     `Dropped finding:`: each such line, oldest first, as `Dropped finding: by the agent of a run: <finding>: <reason>`.
     The brief of the reviewer then names `/review/answers.md` as the dropped findings of the agent, in the place of
     the text of the change request; with no such line, no file and the brief of before.
   - The facts of the decision, `local_facts`, from the local state: the change request open, from no fork, its
     branch, the open issue linked, a run, the head commit, the changed files against the merge base, the severities
     of the reports of the issue in `reviews/`, oldest first, the commit of the newest report, its files not read, the
     commits that the answered records of the issue answered, the count of the lines `For a person:` of the newest
     answered record, and whether an answer on the small points ran. They hold each required fact of
     `charter_gate.load_facts`, so `charter_gate.py answer` reads the same facts from a file.
   - The loop, `answer`: the start of `--review`; then, for each head commit, the review when the newest report does
     not name it, the decision `charter_gate.answer_of` as a start by the factory, its reason printed; a start runs one
     answer; a decision with no start prints one line for the person (the reason, the address of the change request,
     the path of the newest report) and ends with exit code 0 (closed), 3 (a person decides: the limit, a line
     `For a person:`, files not read, no limit, `run.answer_start` not `factory`), or 1 (each other reason).
   - One answer: the clone detached at the head commit; the brief (a fixed text with the instruction files, the
     threshold, the check commands, the forms of the answer lines; the one of the small points with `Corrected:` and
     `Dropped finding:` only; then the line of data, the newest report, and the issue); the developer in a fresh
     container with the command of the local run; the changes as one commit of the program with the form `commit` of
     the contract; the checks in containers with no token; the gate `boundary` and the instruction files on the
     changed paths of the answer; an empty commit when the answer changed no path; `git push --no-verify` of the commit
     to `run/<N>` with no force; the local branch `run/<N>` moved when it is a fast forward, else a line that says
     so. A failure pushes nothing and keeps the commit of the changes on a local branch `run/<N>-answer-<stamp>`.
   - The record of each answer in `records/`: the issue, the branch, the kind (`answer` or `small points`), the
     round, the commit that it answered, the new commit, the outcome, the reason, the answer lines, for the small
     points the counts `corrected` and `dropped`, the turns, the duration, and the cost.
   - The clone back on its branch at the end, also after a failure. The usage text names `--answer`.
2. The template of the contract of a person (`charter/templates/person.toml`): `[run] answer_start = "factory"`,
   `[limits] review_loop = 3`, `[review] threshold = "medium"`, each with a comment line.
3. Documents: `docs/product.md` (the level of a person and the packaging), `docs/contract.md` (`--answer`, its steps,
   its exit codes, `answers.md`, and the record of an answer), `docs/decisions.md` (a row B12).
4. Both manifests: 0.3.66.

## Files

`charter/scripts/charter_local.py`, `charter/templates/person.toml`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `docs/product.md`, `docs/contract.md`, `docs/decisions.md`,
`tests/test_local_answer.py`, `tests/product.py`, `plans/work-item-237.md`.

## Tests

`tests/test_local_answer.py`, with the classes `Loop`, `Limit`, `Decision`, `Dropped`, `Small`, `Container`, `Gate`,
`Record`, and `Texts`: the nine named tests of the intent. A fake `gh` and a fake `docker` stand on the path; the
origin is a bare git repo in a temporary folder. The fake `docker` tells a container of the reviewer by its `/review`
mount and prints a report with the head commit of the clone and the severity of its round; a container of the
developer changes a file of the clone and prints a result with the answer lines of the test; a check container ends
with the code of the test. The `Decision` test compares `answer_of` on the facts of the program with the output of
`charter_gate.py answer` on the same facts as a file. The product test gets the scenario "the answers of a local run".
The existing tests run as they are.
