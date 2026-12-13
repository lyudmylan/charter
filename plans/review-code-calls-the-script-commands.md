# Plan: the workflow `review-code` calls the script commands of the report, the second read, and the report of the round (#240)

Intent: `intents/review-code-calls-the-script-commands.md`, checks 1 to 9.

## Steps

1. The step after the first read, in `.github/workflows/review-code.yml` and `charter/templates/review-code.yml`, with
   the full path of the review script in each call, as each step of the workflow has it: a probe `second --help`;
   `extract` of the record of the first read into `first-report.md`; `second` of that report into `not-read.md`, with
   the folder of the diff files and `origin/$BASE_REF`. A list that is not empty gives `second=true`, the move of the
   record, and the print of its denied commands, as today; an empty list is removed. The copy of the report,
   `not-read.txt`, the loop, and the `awk` go.
2. The step that posts, in both files: a probe `round --help`; `extract` of the record of the second read into
   `second-report.md`; `extract` of the record of the first read when no first report is saved; `round` of the two
   reports into `report.md`; then `code` and the post as today. The line of a run with no record stays. The probe of
   `code --help` and its line go. The three copies of `jq` and `awk` go.
3. The comments of both steps say which command does what, and that a Charter before 0.3.65 posts nothing.
4. The existing tests that ran the two steps with no script, or with a script with no command, run them with the
   scripts of this version, and their cases of an older Charter expect the new lines (check 4 of the intent). A
   helper `with_scripts` in `tests/test_workflows.py` puts the scripts into the folder of the runner.
5. Documents: `docs/contract.md`, the sections "The reviewer of the code" and "The review of a local run";
   `docs/decisions.md`, the row E34. `docs/product.md` has no sentence that the change makes stale.
6. Both manifests: 0.3.70.

## Files

`.github/workflows/review-code.yml`, `charter/templates/review-code.yml`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `docs/contract.md`, `docs/decisions.md`,
`tests/test_review_code_calls_the_commands.py`, and the existing tests: `tests/test_workflows.py`,
`tests/test_unread_files.py`, `tests/test_reviewer_reads.py`, `tests/test_points_of_the_reviews.py`,
`tests/test_points_of_the_workflow_files.py`, `tests/test_milestone.py`.
`intents/review-code-calls-the-script-commands.md`, `plans/review-code-calls-the-script-commands.md`.

## Tests

`tests/test_review_code_calls_the_commands.py`, a new file: the class `Steps` runs the two steps with `bash -e`, the
scripts of this version in the folder of the runner, a stand-in for `gh`, and the fixtures of
`tests/samples/code-review/`, and compares what the steps save, list, and post with the output of the commands
themselves; the class `Texts` reads the manifests and the documents. The changes of the existing tests are in the
scope of the intent.
