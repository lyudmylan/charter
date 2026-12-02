# Intent: a small point on the intent of a planned run does not give the merge to a person

Work item: #197. Approval: a person merges the change request that adds this file.

## Goal

In a tier whose approver is `agent`, the verdict merges the change request of a planned run when the answer on
the small points left a point on the intent of that run. A finding that the agent drops by its own judgment
still gives the merge to a person.

## The fault

The first planned run of an adopter with the merge by the verdict turned on went to the leader. The intent
reviewer gave one note on the intent of the run. The brief of the answer on the small points told the agent to
drop a small point on that intent, because no later run can change it. The condition of the merge "the text of
the change request holds no finding that an agent of a run dropped" then named a person. The two rules together
sent nearly each planned run to a person.

## In scope

- A fourth form of a line in the answer on the small points: `Left on the intent: <the point>`. It is for a
  small point that only a change of the intent of the planned run corrects. Such a point is not dropped and
  not moved.
- The brief of the answer on the small points names the form and its rule only when the intent is the one of
  the planned run of the issue, `intents/work-item-<number>.md` with the number of the issue. The command
  `brief` decides this from the path of the intent and the number of the issue. For each other intent the
  brief names three forms, and a point on the intent is moved, as before.
- The line of the counts ends with `, <n> left on the intent of the run` when the answer holds such a line.
  With no such line the counts are the three of before, so each reader of the line of today reads it as before.
- The text of the change request gets no line `Dropped finding:` for such a point, so the facts hold no
  dropped finding of an agent for it, and the condition of the merge holds. The comment of the answer names
  the point, and the point stays in the report of the reviewer.
- A finding that the agent drops because it contradicts the intent or a fact of the code is a dropped finding
  as before: the text of the change request holds its line, and a person merges.
- This replaces check 6 of the intent `points-from-the-first-use`, which said that such a point is dropped.
  That intent gets two sentences that name the decision E22, and its test gets a new name,
  `tests/test_first_use.py::Run.test_a_point_on_a_planned_intent_is_not_moved`.
- `docs/contract.md`, `docs/product.md`, and the row E22 of `docs/decisions.md` say the rule. Both manifests
  name the version 0.3.43.
- A person made this change: the boundary closes the scripts to a run with no person.

## Out of scope

- The condition of the merge on a test that exists: a removed or renamed test, or a deleted line of one,
  still gives the merge to a person.
- The conditions of the merge themselves. No line of `merge_decision` changes: the newest report of the intent
  reviewer must still be below the threshold on the head commit.
- A check by a script that a point with the new form is a point on the intent, or that the run is a planned
  one. The agent writes the line, and the scripts read the form in each answer; only the brief of a planned
  run names it. A point of this answer is below the threshold, and the comment of the answer shows each line.
  `docs/contract.md` says this limit.
- The answer to a finding at the threshold or above. The planner answers such a finding on the intent.
- The workflow files and the file of the repository instructions. An adopter gets the change with the scripts
  of the version, and changes no file of its repo.
- The skill `review-loop`. In the session of a person, a person can change an intent.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. For the intent of the planned run of the issue, the brief of the answer on the small points says that a
   point on that intent is left, names the fourth form, and no longer tells the agent to drop such a point.
   test: `tests/test_small_point_on_a_planned_intent.py::Brief.test_the_brief_of_a_planned_run_names_the_form`
   test: `tests/test_first_use.py::Run.test_a_point_on_a_planned_intent_is_not_moved`
2. For an intent of a person, for the planned intent of another issue, and for an issue with no number, the
   brief names three forms and no such rule.
   test: `tests/test_small_point_on_a_planned_intent.py::Brief.test_the_brief_of_another_intent_names_no_such_form`
3. The line of the counts ends with the count of the points left on the intent when the answer holds such a
   line, in the text of the change request and in the comment of the answer; with no such line it holds the
   three counts of before. The comment names the point and is the fact that the answer ran.
   test: `tests/test_small_point_on_a_planned_intent.py::Answer.test_the_counts_name_the_points_left_on_the_intent`
4. The text of the change request gets no line of a dropped finding for a point left on the intent, the facts
   read no dropped finding from it, and no such point goes to the issue of the small points. An answer that
   only left points is an answer.
   test: `tests/test_small_point_on_a_planned_intent.py::Answer.test_a_point_left_on_the_intent_is_no_dropped_finding_and_no_moved_point`
5. With the text of the change request after an answer that left a point on the intent, the decision of the
   merge names the verdict. After an answer that dropped a finding it names a person. With an intent review at
   the threshold it names a person.
   test: `tests/test_small_point_on_a_planned_intent.py::Merge.test_the_verdict_merges_after_a_point_left_on_the_intent`
6. The documents say the rule, and both manifests name one version, 0.3.43 or later.
   test: `tests/test_small_point_on_a_planned_intent.py::Texts.test_the_documents_and_the_version`
7. The older tests of the answer on the small points and of the answer of a run pass.
   command: `python3 -m unittest tests.test_small_points tests.test_answer tests.test_first_use tests.test_first_runs tests.test_run`
8. The product test shows the rule, in its scenario "a point left on the intent": through the commands
   `charter-run` and `charter-gate` of the plugin, the brief of a planned run names the form, the text of the
   change request holds the count and no dropped finding, the verdict merges, and a dropped finding of the
   agent still gives the merge to a person.
   command: `python3 tests/product.py`

## Manual checks

1. The author reads the next planned run of an adopter on this version whose intent gets a small point: the
   comment of the answer on the small points holds a line `Left on the intent:`, the text of the change request
   holds no line `Dropped finding:` for it, and the verdict names no dropped finding as the reason of a merge
   by a person. It is not automatic: no test of this repo runs an agent, and the form is a choice of the agent
   under the brief.
