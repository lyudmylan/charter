# Plan: the reviewer of the code reads the diff of each changed file of a large change (#167)

Intent: `intents/reviewer-reads-each-file.md`, checks 1 to 7.
The intent, the plan, and the code reach the leader together, and the merge approves the three.

## Steps

1. `charter/scripts/charter_review.py`: the command `diffs --base REF --out DIR [--root DIR]`, and in the
   output of the command `code` what the step of the second read needs: the paths of the line that are
   changed files.
2. `charter/templates/review-code.yml` and `.github/workflows/review-code.yml`: the step of the diff
   files; the new sentences of the prompt; the step after the first read; the second run of the reviewer
   with its prompt; the step that posts, with the report of the second read.
3. `charter-practices/skills/change-review/SKILL.md`: the sentences on the list and on the tests.
4. `tests/probe/reviewer_probe.py` and the tests of the boundary of a reviewer, where they read the flags
   of the template: both runs of the reviewer hold the same closed list.
5. `docs/contract.md`, `docs/product.md`, `docs/decisions.md`.
6. `tests/product.py`: the scenario "diff of each file".
7. Both manifests: 0.3.30.

## Files

- `charter/scripts/charter_review.py`
- `charter/templates/review-code.yml`, `.github/workflows/review-code.yml`
- `charter-practices/skills/change-review/SKILL.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, and `README.md` when it lists the commands
  of a script
- `tests/test_reviewer_reads.py`, `tests/product.py`, `tests/probe/reviewer_probe.py` when the flags of
  the template move, and each older test that pins a line which this change moves
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/reviewer-reads-each-file.md`, `plans/reviewer-reads-each-file.md`

## Tests

`tests/test_reviewer_reads.py`, one class for each part: `Diffs`, `Workflow`, `Texts`. The steps of the
workflow run with `bash -e` and stand-ins, as the other tests of the workflows do. Each test cites the
intent and the number of its check. No test calls the code host, and no test runs the reviewer.

## Choices

- A second read in the same run, and not an instruction alone. In the two runs of 2026-11-29 the reviewer
  left the tests out by its own choice, far below its limit of turns. A second read has one task, the files
  that the first one named, so it cannot leave them out for other work.
- One second read at most. A reviewer that names files again leaves the review open, and a person
  decides, as #139 built it.
- The diff of each file as a file. The read tool has no limit of a command output, and the list tells the
  reviewer how many files the change holds.
