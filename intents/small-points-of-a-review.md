# Intent: a small point of a review is corrected before the merge, and the rest goes to one issue

Work item: #157. Approval: a person merges the change request that adds this file.

## Goal

On the change request of a run, an agent decides each small point that the reviewers left open, one time,
before the merge: it corrects the point, drops it with a reason, or moves it. Each moved point stands in one
issue of the milestone, and the change request shows the count of the three.

## In scope

- A small point: a finding below the threshold or a note, in the newest report of a reviewer on the head
  commit.
- The answer on the small points. When no reviewer has an open finding at the threshold, a newest report has
  the severity `low`, no answer on the small points ran on this change request before, and each reviewer
  that takes part is below the limit of the rounds, an answer starts. It starts under the same conditions
  as each other answer: the factory starts it only when the contract says so, and a person can start it.
- The brief of that answer. The agent decides each small point, in the order of the reports: it corrects
  the point when the correction is small and inside the scope of the intent; it drops the point when the
  point contradicts the intent or a fact of the code, with the reason; else it moves the point. It writes
  one line for each point: `Corrected:`, `Dropped finding:`, or `Moved:`. It marks no finding as false.
- The planner does not answer on the small points. A small point on the intent of a planned work item is
  moved or dropped: the intent stays closed to the developer.
- The comment of that answer on the change request holds the line `Small points: <n> corrected, <n> dropped,
  <n> moved`. That line is the fact "an answer on the small points ran": only a comment of the account of
  the workflow counts.
- The text of the change request after that answer holds the same line: in the section `## For the leader`
  when the text has one, else under the closing line. Each line `Dropped finding:` goes into the text as
  today.
- The issue of the small points. Its title is "Each small point of this milestone is corrected or dropped
  with a reason". A step after the push of the answer adds each moved point to the text of that issue of the
  milestone of the work item, as a line `- [ ] #<change request>: <the point>`, with the point in marks of
  code. It does so before the comment of the answer, and the comment holds the line `Small points:` only
  after it: after a move that failed, a person can start the answer again. With no such open issue in
  the milestone, the step makes one, in that milestone. A work item with no milestone moves its points to
  an open issue with that title and no milestone. The text of a point is data: it reaches the code host
  through a file.
- The start of a milestone takes the issue of the small points last: it starts only when no other work item
  of the milestone is open. It needs the approval of the leader as each other work item, so an issue that a
  step made waits for a new start of the milestone by the leader.
- An answer at the threshold keeps its rule for a finding below it, with one change: a point that is more
  than one line of work is left for the answer on the small points.
- The skill `review-loop`, `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `AGENTS.md` and its
  template say how a small point is handled. Both manifests: 0.3.27.
- `README.md` names the command `small` among the parts that know the code host.

## Out of scope

- A finding at the threshold or above: the review loop of today.
- A point that a report gives after the answer on the small points. It stays in that report, and a person
  adds a line to the issue by hand.
- A change request that no run of an agent built: a session of a person decides its small points by the
  skill `review-loop`.
- A run on a schedule that looks for small points in the whole repo.
- A count of the small points before the answer on them.

## Acceptance checks

## Automatic checks

1. The decision on an answer. With no open finding at the threshold, a newest report of the severity `low`
   on the head commit, and no answer on the small points before, the answer on the small points starts,
   and the decision names it as such. It does not start a second time, not for a reviewer at the limit of
   the rounds, not with newest reports of the severity `none`, and not by the factory when the contract
   says that a person starts an answer. With an open finding at the threshold, the answer of today starts.
   After an answer on the same head commit whose comment holds no line `Small points:`, the factory starts
   none, and a person can start it.
   test: `tests/test_small_points.py::Decision.test_the_answer_on_the_small_points_starts_one_time`
2. The brief of the answer on the small points names the three forms of a line, tells the agent to mark no
   finding as false and to change no closed file, and holds the newest reports as data. No brief of the
   planner is written for it.
   test: `tests/test_small_points.py::Briefs.test_the_brief_of_the_small_points`
3. From the lines of the agent: the comment of the answer and the text of the change request hold the line
   `Small points:` with the three counts; the text has it in the section `## For the leader` when it has
   one; each line `Dropped finding:` is in the text; a comment of another account with that line is no
   fact.
   test: `tests/test_small_points.py::Answers.test_the_count_of_the_small_points`
4. The moved points go to the open issue of the milestone with the title of the small points, each as a
   line `- [ ] #<change request>: ` with the point in marks of code after it, and the other lines of the
   issue stay; with no such issue, the command makes one in the milestone; a work item with no milestone
   uses an issue with no milestone.
   test: `tests/test_small_points.py::Moved.test_the_moved_points_go_to_the_issue`
5. The start of a milestone takes the issue of the small points only when no other work item of the
   milestone is open, also when its number is the lowest, and not without its approval.
   test: `tests/test_small_points.py::Order.test_the_issue_of_the_small_points_starts_last`
6. The run workflow, as a template and in this repo: the answer on the small points gets its brief, one
   step moves the points after the push and before the comment of the answer, the comment holds the line
   `Small points:` only when that step passed, the text of a point reaches the code host through a file,
   and no step after the agent runs a file of the folder.
   test: `tests/test_small_points.py::Workflow.test_the_answer_on_the_small_points`
7. The skill `review-loop` and the documents say how a small point is handled, and both manifests name the
   version 0.3.27 or a later one.
   test: `tests/test_small_points.py::Texts.test_the_skill_the_documents_and_the_version`
8. The product test, scenario "small points": in a new repo after the setup, the decision starts the answer
   on the small points for a change request of a run with a report of the severity `low`, and it does not
   start it after a comment of that answer that holds the line `Small points:`.
   command: `python3 tests/product.py`

## Manual checks

9. On the code host, in an adopter: after the reviewers end below the threshold on the change request of a
   run, one answer runs, its comment holds the line `Small points:`, and each moved point is in the issue
   of the small points of the milestone.
   who: the leader, at the first use, after an adopter moved to this version. Not automatic: it needs the
   code host and the token of the model.
