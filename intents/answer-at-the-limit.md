# Intent: at the limit of review rounds, one start by a person runs one more answer of the agent

Work item: #211. Approval: the leader approved this change on 2026-12-07, after a stop of a run of an adopter
at the limit. The change request that adds this file is merged under her rule for the change requests of this
milestone.

## Goal

At the limit of review rounds, one start by a person runs one more answer of the agent on the change request of
a run. The commit of that answer is a commit of a run, so the verdict can merge the change request.

## The fault

In a series of work items of an adopter on the version 0.3.48, the reviewer of the code was open at round 3 of
3 with one medium finding. Each round had a new finding, each smaller than the one before, and the agent
corrected each one. The verdict said that a person decides. The leader decided to answer, and the limit refused
her start of the workflow `run` for the change request. The one way left was a commit of a person on the branch.
The gate `boundary` did not read that commit, so the intent of the planned run counted as an intent that a
person approves, the tier went from low to high, and the merge came to the leader. One stop at the limit cost
the leader two decisions, the push and the merge.

## In scope

- With a reviewer open at the limit of rounds, a start by a person starts an answer of the agent. The reason of
  the decision says that it is at the limit and by the start of a person.
- The factory starts no answer at the limit and none after it. Each answer after the limit needs a start by a
  person.
- Each other condition of an answer holds at the limit as below it.
- The verdict of the change request of a run with a reviewer open at the limit prints one line: a person can
  start one more answer of the agent, and how.
- After such an answer, a report below the threshold on the commit of the run closes the review, and the
  verdict merges by the rules of the merge by the verdict.
- `docs/contract.md`, `docs/product.md`, and the row E28 of `docs/decisions.md` say the rule. Both manifests
  name the version 0.3.51.
- The product test shows the rule in its scenario "the answer at the limit".
- A person made this change: the boundary closes the scripts to a run with no person.

## Out of scope

- A change of the limit `limits.review_loop`, or of what the factory starts.
- The answer on the small points at the limit: it starts for no one there, as before.
- A change of a workflow: the workflow `run` passes the start by a person to the decision already.
- A change request that no run built: a session of a person answers it.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. With a reviewer open at the limit of rounds, a start by a person starts an answer that is no answer on the
   small points, in the round of that reviewer, with each value of `run.answer_start`, also beyond the limit and
   for each reviewer. Below the limit the reason of a start does not name the limit.
   test: `tests/test_answer_at_the_limit.py::Decision.test_a_person_starts_one_more_answer_at_the_limit`
   test: `tests/test_answer_at_the_limit.py::Decision.test_below_the_limit_the_words_of_the_start_do_not_change`
2. The factory starts no answer at the limit and none beyond it.
   test: `tests/test_answer_at_the_limit.py::Decision.test_the_factory_starts_no_answer_at_the_limit`
3. The answer on the small points starts for no one at the limit, also not for a person.
   test: `tests/test_answer_at_the_limit.py::Decision.test_the_answer_on_the_small_points_does_not_start_at_the_limit`
4. At the limit, a start by a person starts no answer when another condition of an answer does not hold.
   test: `tests/test_answer_at_the_limit.py::Decision.test_each_other_condition_of_an_answer_holds_at_the_limit`
5. The verdict of the change request of a run with a reviewer open at the limit is not ready and prints the line
   on the start by a person, one time. The line is absent in each other case.
   test: `tests/test_answer_at_the_limit.py::Verdict.test_the_verdict_says_what_a_person_can_do_at_the_limit`
   test: `tests/test_answer_at_the_limit.py::Verdict.test_the_verdict_holds_no_such_line_in_each_other_case`
6. With a newest report below the threshold on the commit of the run, in round 4 of 3, the tier of the planned
   run stays low and the verdict merges. With a head commit that is no commit of the run, a person merges.
   test: `tests/test_answer_at_the_limit.py::Verdict.test_the_verdict_merges_after_the_answer_closed_the_loop`
7. The contract document, the product document, and the decisions say the rule, and both manifests name one
   version, 0.3.51 or later.
   test: `tests/test_answer_at_the_limit.py::Texts.test_the_documents_and_the_version`
8. The scenario "the answer at the limit" of the product test: through the commands of the plugin, the verdict
   prints the line, the decision starts the answer for a person in round 3, and it starts no answer on the small
   points at the limit.
   command: `python3 tests/product.py`

## Manual checks

1. The author reads the first change request of a run of an adopter on this version where a person starts an
   answer at the limit: the workflow `run` starts the agent, the commit of the answer is the commit of the run,
   and the verdict of that commit merges or names its reason. It is not automatic: the start of the workflow and
   the run of the agent are facts of the code host, and no test of this repo starts one.
