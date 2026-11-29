# Intent: the points that the reviews of the first step left open are corrected

Work item: #175. The points come from the list of #160. Approval: a person merges the change request that
adds this file.

## Goal

Each point that a review of the first step of this milestone left open is corrected, or it is dropped with
a reason.

## In scope

- A report with two markers. A reviewer can write the marker, then a sentence, then the marker again and
  the report. The posted text starts at the last marker line that the line `Commit:` follows directly. With
  no such line it starts at the first line with a marker, as today. This holds for both reviewers.
- The file of the "done" lines. It names the planned intent of a linked issue,
  `intents/work-item-<number>.md`, only when that intent is a file of the change. So the intent reviewer
  reads no path of a file that is not there.
- The answer of code to the question on the "done" line. For a linked issue that is in no milestone, the
  reason says so: `the issue #<number> is in no milestone, so no leader approved its "done" line`.
- The line of the verdict on the files that the code reviewer did not read. It says `1 changed file` for
  one file and `<n> changed files` for more. A path with `./` at its start is the same file as the path
  without it. A file that the reviewer names two times counts one time.
- The change request of a run. The rule that it links the open issue of its branch holds for each change
  request of a branch `run/<number>`, also when its text holds no block of a run.
- The intent template. One sentence stands under the heading "Acceptance checks", before the heading
  "Automatic checks": each check proves one sentence of the goal or of the scope.
- Tests that the reviews asked for:
  - the workflow `milestone`, when the start of a run is refused: it prints that the run did not start, it
    writes the comment, and it ends with the exit code 1, also when the comment cannot be written;
  - the brief of the planner names the scenario of the product test;
  - a change with a file `intents/work-item-<number>.md` that is no planned intent of a run is in the high
    tier;
  - the last step of a reviewer workflow fails when the only comment with the marker is the comment of
    another account.
- `docs/contract.md`: the row of Q3 says that a named test may be absent while the work item has no plan;
  the paragraph on what a report is has lines of one length; its sentence names the account of the default
  token of a workflow, `github-actions[bot]`.
- `intents/small-points-of-a-review.md` names `README.md` in its scope. `plans/merge-by-tier.md`, step 4,
  names the rule of the linked issue, and its choices say why a change with no file outside `intents/` and
  `plans/` keeps the tier of its path.
- Both manifests: 0.3.33.

## Out of scope

- The point "no check tries that the reviewer of the code reads a file that its earlier report named as
  not read" is dropped. Since 0.3.30 the workflow starts a second read of each such file in the same run,
  and a test holds it.
- The point on the time between a change request of a planned run and the line `Intent:` of its issue is
  dropped. In the first planned run at an adopter the reviewers started 7 seconds after the change request
  opened. They know the planned intent by the number of the issue, so they need no line. The first verdict
  started 90 seconds after, and it found the plan. No step moves.
- The login `github-actions[bot]` stays a literal in the expressions of the reviewer workflows. The
  document names it.
- The points of the list of #160 that the use at an adopter showed, and no review: an answer that makes a
  check of an intent weaker, the small points at the limit of the rounds, and the case for the test set of
  the intent reviewer. They stay in that list.
- A scenario of the product test: the change moves no command of `charter/bin` that the product test runs
  in another way; the tests below run the commands.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The post step of each reviewer workflow, run with a result that holds the marker, a sentence, the marker
   again, and a report, posts the report from the second marker on. With one marker it posts from that
   marker on.
   test: `tests/test_points_of_the_reviews.py::Reports.test_a_report_with_two_markers`
2. The file of the "done" lines names the planned intent of an issue when that file is in the folder, and
   it does not name it when the file is not there.
   test: `tests/test_points_of_the_reviews.py::DoneLines.test_the_planned_intent_is_named_when_it_is_a_file`
3. For an issue in no milestone, the answer of code to question 9 holds the reason with the words
   `is in no milestone`. For an issue in a milestone with no approval, the reason is the one of today.
   test: `tests/test_points_of_the_reviews.py::DoneLines.test_the_reason_for_an_issue_in_no_milestone`
4. The verdict says `1 changed file not read` for one file, also when the reviewer wrote it as `./<path>`
   and when it wrote it two times, and `2 changed files not read` for two files.
   test: `tests/test_points_of_the_reviews.py::Verdict.test_the_line_on_the_files_not_read`
5. A change request of a branch `run/7` with no block of a run in its text, which does not link the open
   issue 7, goes to a person with the reason of the linked issue.
   test: `tests/test_points_of_the_reviews.py::Verdict.test_a_branch_of_a_run_links_its_issue`
6. The intent template holds the sentence under the heading "Acceptance checks", and the setup step writes
   it.
   test: `tests/test_points_of_the_reviews.py::Texts.test_the_template_of_an_intent`
7. In the workflow `milestone`, with a stand-in for `gh` that fails on the start of the run and on the
   comment, the step prints that the run did not start and ends with the exit code 1.
   test: `tests/test_points_of_the_reviews.py::Workflows.test_a_refused_start_is_printed_first`
8. The brief of the planner names the scenario of the product test.
   test: `tests/test_points_of_the_reviews.py::Texts.test_the_brief_names_the_scenario`
9. A change of a file `intents/work-item-9.md` on a branch that is no branch of a run is in the high tier.
   test: `tests/test_points_of_the_reviews.py::Verdict.test_an_intent_with_the_name_of_a_planned_one`
10. The last step of each reviewer workflow, run with a stand-in for `gh` whose only comment with the
    marker is the comment of another account, ends with a failure.
    test: `tests/test_points_of_the_reviews.py::Workflows.test_a_comment_of_another_account_is_no_report`
11. The document holds the sentence of Q3 and the account of the default token, the two older files hold
    their corrections, and both manifests name the version 0.3.33 or a later one.
    test: `tests/test_points_of_the_reviews.py::Texts.test_the_documents_and_the_version`

## Manual checks

12. At an adopter: the next report of a reviewer that holds two markers is posted from the start of the
    report itself.
    who: the leader or the session of the adopter, from the comment of the reviewer. Not automatic: it
    needs the code host and the token of the model.
13. In the list of #160, each of the two dropped points holds its reason, and each corrected point holds
    the number of this change request.
    who: the session that opens the change request writes the lines at the merge, and the leader reads the
    two reasons there. Not automatic: it is a state of the tracker.
