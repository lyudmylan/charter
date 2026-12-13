# Plan: each small point of this milestone is corrected or dropped with a reason (#246)

Intent: `intents/work-item-246.md`, checks 1 to 13. Checks 11, 12, and 13 are manual checks of the leader.

## Steps

1. Point 1, the closed list of the reviewer. No change of `REVIEW_TOOLS`, `REVIEW_DENIED`, or the mounts. A new test
   reads the command of `reviewer_command` and ties each `Tool(//<path>)` to a mount target of that command, and each
   of `/workspace` and `/review` to `Read`, `Glob`, and `Grep`. `REVIEW_DENIED` holds `Read(//proc/**)`, and `/proc` is
   no mount of the command: the test accepts `/proc`, the mount that the container tool gives each container, for a
   refused tool only; an allowed tool on `/proc` fails. The part that needs a real Claude Code stays manual check 13.
2. Point 2, the summary. `charter/scripts/charter_local.py`: step 6 of `BRIEF` and of `PRIVATE_BRIEF` ask for only
   what the change does and why, and no sentence on the work of the agent. A new pattern `WORK_OF_THE_AGENT`
   (`nothing`, `not`, or `never` at most three words before `committed` or `pushed`, any case); `summary_of` drops
   such a line, as it drops a line of `NOT_IN_A_SUMMARY`.
3. Point 3, the commit of an answer. `charter_local.py`: `ANSWER_MESSAGE`, `SMALL_MESSAGE`, and `answer_message`; the
   commit of `answer_once` takes that message, not the form `commit` of `[request]`. An answer that changes no path
   makes no commit and pushes nothing: `answer_once` returns None, its record has `outcome: answered` and
   `commit: null`, and no branch `run/<N>-answer-<stamp>` is made. The loop of `answer` reviews the same head commit
   once more after such an answer (a flag `again`). The reason `answer_done` of `charter_gate.py` joins
   `PERSON_REASONS`, so that end is exit code 3; `charter_gate.py` does not change.
4. Point 4, the record of a review. `charter_local.py`: `ReviewRecord`, a subclass of `Record`, and
   `review_head` writes it in `records/<stamp>-issue-<N>-review.json` for each review after the check of its
   folders, also with no complete report, from the results `first.json` and `second.json` of the work folder
   (`FIRST_RESULT`, `SECOND_RESULT`). Its outcome is `reviewed`, or the outcome of the end: `failed agent` for no
   complete report, `failed step` when a git step of the review folder fails. `run_of` and `records_of` already skip
   its kind. `--review` prints the line `record: <path>`.
5. Point 5, the paths of the tests. The `setUp` of the tests that compare a printed path takes the resolved temporary
   folder: `tests/test_local_review.py`, `tests/test_local_answer.py`, `tests/test_local_verdict.py`,
   `tests/test_local_queue.py`, `tests/test_container.py`. A run of the ten modules with `TMPDIR` behind a link found
   13 failures, all in these five; the program does not change for this point.
6. Point 6 and the documents: `docs/contract.md` ("The container of a local run": Linux with a rootful Docker Engine
   and macOS with Docker Desktop; "The local run": the brief and the removed line; "The review of a local run": step
   8, the record; "The answers of a local run": the message, the answer with no changed path, `commit: null`, exit
   code 3), `docs/product.md` (one sentence each), `docs/decisions.md` (row E37 in the group E). The docstring of
   `charter_local.py` names the record of a review and the answer with no commit.
7. Both manifests: 0.3.75.
8. Existing tests whose behaviour changes: `tests/test_local_answer.py`, `Dropped` (no empty commit: the reviewer
   reads the same head commit) and `Container` (the message of the commit of an answer).
9. The product test, `tests/product.py`: the fake reviewer reports turns, duration, and cost; the fake developer of an
   answer changes a path each time (an answer with no change now makes no commit); a step "the review of a local run,
   the record" and a step "the answers of a local run, the message of each answer".

## Files

`charter/scripts/charter_local.py`, `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`,
`docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `tests/test_small_points_of_the_local_run.py`,
`tests/test_local_answer.py`, `tests/test_local_review.py`, `tests/test_local_verdict.py`, `tests/test_local_queue.py`,
`tests/test_container.py`, `tests/test_milestone.py` (the count of the rows of the group E for the new row E37),
`tests/product.py`, `plans/work-item-246.md`.

## Tests

`tests/test_small_points_of_the_local_run.py`, a new file, with the fakes of `gh` and `docker` of
`tests/test_local_run.py`, `tests/test_local_review.py`, and `tests/test_local_answer.py` (their `Temp` classes):
`Tools` (check 1), `Summary` (check 2), `Answer` (checks 3 and 4), `Record` (check 5), `Paths` (check 6: the ten
modules in a child process whose `TMPDIR` is a link), and `Texts` (check 7). The existing tests (check 8), the two
quality commands (check 9), and the product test (check 10) must pass.
