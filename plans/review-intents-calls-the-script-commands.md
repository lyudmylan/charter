# Plan: the workflow `review-intents` calls the script commands of the report and of the report of the round (#240)

Intent: `intents/review-intents-calls-the-script-commands.md`, checks 1 to 9.

## Steps

1. The step of the first try, in `.github/workflows/review-intents.yml` and `charter/templates/review-intents.yml`:
   when the run left a record, a probe `extract --help` that looks for `--reviewer`; with no such option, the line of
   check 4 and no second try. Else `extract --reviewer intent` of the record into `first-report.md`, in place of `jq`
   and `awk`. The rest of the step stays.
2. The step that posts, in both files: `report.md` starts empty, as the old shell left it; a probe `round --help` that
   looks for `--reviewer`, else the line of check 4; `extract --reviewer intent` of the record of the second try into
   `second-report.md`; `extract --reviewer intent` of the record of the first try when no first report is saved;
   `round --reviewer intent` of the two reports into `report.md`. The two lines of a run with no record stay. Then
   `close` and the post as today; the check that the script exists before `close` goes, because a report exists only
   when the script ran. The two copies of `jq` and `awk`, and the `jq` with `grep` of the marker, go.
3. The comments of both steps say which command does what, and that a Charter before 0.3.71 posts nothing.
4. The existing tests that ran the step that posts with no script run it with the scripts of this version. The helper
   `with_scripts` of `tests/test_workflows.py` gets the option `close_passes`: the review script is then a stand-in
   that passes the command `close` and hands each other command to the script of this version, for the tests of the
   rule of the marker, whose reports hold no answers. The case of `tests/test_review.py` with no script expects no post
   and the line of the probe (check 4 of the intent).
5. Documents: `docs/contract.md`, a new item in the section "The intent reviewer"; `docs/decisions.md`, the row E35;
   the window of `tests/test_milestone.py`. `docs/product.md` has no sentence that the change makes stale.
6. Both manifests: 0.3.72.

## Files

`.github/workflows/review-intents.yml`, `charter/templates/review-intents.yml`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `docs/contract.md`, `docs/decisions.md`,
`tests/test_review_intents_calls_the_commands.py`, and the existing tests: `tests/test_workflows.py`,
`tests/test_points_of_the_reviews.py`, `tests/test_review.py`, `tests/test_milestone.py`.
`intents/review-intents-calls-the-script-commands.md`, `plans/review-intents-calls-the-script-commands.md`.

## Tests

`tests/test_review_intents_calls_the_commands.py`, a new file: the class `Steps` runs the two steps with `bash -e`, the
scripts of this version in the folder of the runner, a stand-in for `gh`, and a repo with one changed intent, and
compares what the steps save and post with the output of `extract`, `round`, and `close` themselves; the class `Texts`
reads the manifests and the documents. The tests of the option of the script are in the change request before. The
changes of the existing tests are in the scope of the intent.
