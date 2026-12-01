# Intent: six small points of the verdict, of a run, and of the documents

Work item: #191. Approval: the merge of the change request that carries this file and its code.

## Goal

A reader of a run sees why the small points got no answer, how many reports a reviewer gave, and who runs the
contract checks. Six small points from the issue of the small points, #160, are corrected.

## In scope

- The verdict says, in a line of the text of the change request, that the answer on the small points did not
  start because a reviewer is at the limit of rounds. Today only the log of the job `decide` says it.
- The line of the verdict on each review loop names the count of all reports of the reviewer, next to the round
  of the current loop. `docs/contract.md` says which reports count.
- The brief of the developer says that the code host runs the contract checks on the change request, so the text
  of a run does not ask the leader to confirm them.
- The text of the change request says that the line `Small points: N corrected, N dropped, N moved` counts the
  small points of the reviews of this change request, and not the points of the issue of the small points. The
  start of the line stays, because the scripts read it.
- The skill `tracker` says that a person adds a point to the issue of the small points as a line of its text,
  because a run reads the text of its issue and not the comments.
- In `docs/contract.md`, step 2 of the run, the sentence "Else the run ends as blocked" stands before the
  sentence on the secret.
- The two manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`,
  name the next version after 0.3.39. `docs/product.md` changes if a text of a declared code path needs it.

## Out of scope

A change of a workflow file, or of any file under the closed paths. An answer on the small points that runs at
the limit of rounds. A change of how the gate counts the rounds.

## Acceptance checks

## Automatic checks

1. The text of the verdict holds the line that says the answer on the small points did not start because a
   reviewer is at the limit of rounds.
   test: `tests/test_points_of_the_reviews.py::Verdict.test_the_line_on_the_small_points_not_started_at_the_limit`
2. The line of a review loop holds the count of all reports of the reviewer next to the round of the loop, for a
   loop that started again after a report below the threshold.
   test: `tests/test_points_of_the_reviews.py::Verdict.test_the_line_of_a_loop_names_all_reports`
3. The brief of the developer says that the code host runs the contract checks.
   test: `tests/test_points_of_the_reviews.py::Texts.test_the_brief_names_who_runs_the_contract_checks`
4. The text of the change request says what the line `Small points:` counts, and the line keeps its start.
   test: `tests/test_small_points.py::Decision.test_the_line_of_the_small_points_says_what_it_counts`
5. The skill `tracker` says that a person adds a point as a line of the text of the issue; the step 2 of the
   run in `docs/contract.md` has the sentence on the blocked run before the sentence on the secret; both
   manifests name the same next version.
   test: `tests/test_points_of_the_reviews.py::Texts.test_the_documents_and_the_version_of_the_small_points`
6. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
7. The product test passes. Its scenario "small points" shows the change: the decision for a change request of
   a run starts the answer, and the text that it writes holds the new line on what the count means.
   command: `python3 tests/product.py`

## Manual checks

None.
