# Plan: the workflows call the last two commands, so no rule of a script stands again as shell in a workflow (#240)

Intent: `intents/the-workflows-call-the-last-commands.md`, checks 1 to 16.

## Steps

1. The last step of `.github/workflows/review-code.yml` and `charter/templates/review-code.yml`: after the count of
   the reports, a probe `commit --help` of the fetched Charter, with the line of decision A when it fails; then
   `echo "$ANSWER" | tail -n +2 | python3 <script> commit --report - --commit "$HEAD_SHA" --reviewer code` in place of
   the `grep`. A comment above the call says what the command checks and why an older Charter fails the run.
2. The same step of `.github/workflows/review-intents.yml` and `charter/templates/review-intents.yml`, with
   `--reviewer intent`. Both last steps name the script by its full path, as the other steps of `review-code` do.
3. The step of `review-code` that posts, in both files: the head commit in its `env:`, and `--commit "$HEAD_SHA"` on
   the call of `code`. The comment above the step says that such a report is not posted.
4. The step "Check the result for private material" of `.github/workflows/run.yml` and `charter/templates/run.yml`:
   the secret `GITHUB_TOKEN` and the number of the issue go from its `env:`; after the probe of the command, a probe
   of the option `--result` in the help that the step holds, with the line of decision A; then one call of `private`
   with `--result "$RUN/out/agent"`, `--issue "$RUN/issue.json"`, and `--answer` for an answer. The comment above the
   step says where the text and the title come from.
5. The step "Take and check the result of the correction", in both files: the same call, and the secret
   `GITHUB_TOKEN` and the number of the issue go from its `env:`.
6. `charter/scripts/charter_facts_github.py`: a function `is_report(comment, author, marker)`, the account of the
   workflow and a body that starts with the marker, the two conditions of the `--jq` filters of the workflows;
   `review_reports`, `report_commit`, `newest_report`, and `highest_severity` call it in place of their own test of
   the marker anywhere in the body.
7. The existing tests of the in scope of the intent, each with its check kept; the test of a title that cannot be read
   goes, with its constant.
8. The new test file of checks 1 to 11.
9. Documents: `docs/contract.md`, the sections "Private material before a run publishes", "The review loop", and "The
   reviewer of the code", and one sentence on `is_report` in the section "The intent reviewer"; `docs/decisions.md`,
   the row E40; the window of `tests/test_milestone.py`.
   `docs/product.md` has no sentence that the change makes false, so the change request holds the line
   `No document change: <reason>`.
10. Both manifests: 0.3.79.

## Files

`.github/workflows/review-code.yml`, `charter/templates/review-code.yml`, `.github/workflows/review-intents.yml`,
`charter/templates/review-intents.yml`, `.github/workflows/run.yml`, `charter/templates/run.yml`,
`charter/scripts/charter_facts_github.py`,
`charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`, `docs/contract.md`,
`docs/decisions.md`, `tests/test_the_workflows_call_the_last_commands.py`, and the existing tests:
`tests/test_workflows.py`, `tests/test_points_of_the_reviews.py`, `tests/test_review_code_calls_the_commands.py`,
`tests/test_unread_files.py`, `tests/test_reviewer_reads.py`, `tests/test_run_checks_private_material.py`,
`tests/test_run_calls_the_commands.py`, `tests/test_one_function_for_each_shared_rule.py`, `tests/test_milestone.py`.
`intents/the-workflows-call-the-last-commands.md`, `plans/the-workflows-call-the-last-commands.md`,
`intents/a-run-on-the-code-host-checks-private-material.md`.

## Tests

`tests/test_the_workflows_call_the_last_commands.py`, a new file. The class `Reviewers` reads the last step and the
step that posts of both files of both workflows of the reviewers for check 1, and runs them with `bash -e`, the scripts
of this version or a review script with no command `commit`, and a stand-in for `gh` that answers with the number of
the reports and the newest report, for checks 2 to 4; it compares each answer of the last step with the answer of the
command `commit` itself on the same report. The class `Run` reuses the class `Flow` of
`tests/test_run_checks_private_material.py`, a shallow clone, the sample organization, and stand-ins for `gh`, `git`,
and `claude`: it reads the two steps for check 5 and runs them for checks 6 to 8, with a `gh` that fails on each call,
and compares the output with the command `private` called with the options of the version 0.3.77 on the same title
and text. The class `Reports` runs the three readers of the facts on sample comments that quote a marker, for check
10, and reads the `--jq` filter of the three steps of both files of both workflows of the reviewers and runs it with
`jq` on the same samples, for check 11. The class `Texts` reads the manifests and the documents for check 9. Check 10 names the tests of the steps
of the earlier parts and two tests of this file.
