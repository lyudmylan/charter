# Intent: the leader approves and starts a milestone with one action

Work item: #144. Approval: a person merges the change request that adds this file.

## Goal

The leader approves and starts a milestone of the tracker with one action, and the factory then starts
its work items one at a time, in their order, and says why a work item waits.

## In scope

- The plan of a milestone is the milestone of the tracker. The title of each issue is its "done" line: one
  sentence that says what a user can do when the work item is finished. An issue with the label `epic` is
  no work item. No file holds the plan.
- The workflow `milestone`, as a template and in this repo. A person starts it by hand with the name of
  the milestone. On the code host only a person with write access can do that. The start is the approval.
- The approval. The start writes one comment on each open work item of the milestone: the marker
  `<!-- charter-milestone -->`, the line `Approved by: <the account>`, the line `Date: <the day>`, and the
  line `Done: <the title>`. A work item whose newest approval holds its title of today gets no new comment.
  A later start of the same milestone approves the titles of that day. A started work item gets no new
  approval: its run works on the line of its approval.
- The reader takes a comment as an approval, or as a start, only when the account of the workflow wrote it
  and it begins with the marker.
- The order. Code decides it, no model. A work item can start when it is open, its title is the "done"
  line of its newest approval, and each issue that blocks it is closed. The code host holds what blocks an
  issue, in its "blocked by" links. Of the work items that can start, the one with the lowest number
  starts.
- One at a time. The workflow starts a work item with a start of the workflow `run` for its issue, and it
  writes a comment on the issue: the marker and the line `Started: the run of this work item`. While an
  open work item of the milestone is started, no other one starts. So a work item that stops at a limit
  holds the milestone until a person merges it, closes it, or starts its run again. When the start of the
  run fails, the workflow writes a comment that says so, the work item is not started, and the job fails.
  A start of the milestone by hand then starts it again.
- The next one. When an issue closes, the workflow runs again for the milestone of that issue, when the
  issue holds an approval. The merge of a change request closes its issue.
- What waits, and why. The log of the workflow names each open work item with its state: started, starts
  now, waits for an issue by its number, or has a title that changed after the approval. For a changed
  title the workflow writes one comment on the issue, with the two titles, and it does not start the work
  item.
- The stop switch: with the variable `CHARTER_RUNS` at `off` the workflow starts no job.
- The command `charter-milestone` of the plugin, with three parts: `collect` reads the milestone from the
  code host, `approve` writes the text of each approval, `next` decides.
- The setup writes the workflow, and the update of a repo carries it.
- The skill `tracker` writes a milestone in this form. `docs/contract.md`, `docs/product.md`,
  `docs/decisions.md`, `AGENTS.md` and its template say where the approval of the leader stands.
  `README.md` and the first lines of `charter/scripts/charter_facts_github.py` name the new command and
  the parts that know the code host.
- Both manifests: 0.3.23.

## Out of scope

- The intent of a work item. Until #143 a run needs a merged intent that its issue names; a work item with
  none ends its run as blocked, with that reason on the issue.
- The check of an intent against the "done" line: #142. The merge by the verdict: #148.
- An agent that decides the order or divides a work item. More than one run at one time.
- A milestone that goes on while one of its work items is stopped.
- A dependency on another repo: the leader starts the milestone when it holds.

## Acceptance checks

## Automatic checks

1. The text of an approval holds the marker, the account, the day, and the title; a work item whose newest
   approval holds its title gets none; a work item with a changed title gets a new one at a start.
   test: `tests/test_milestone.py::Approval.test_a_start_approves_each_title_that_has_no_approval`
2. A comment of another account, or one that does not begin with the marker, is no approval and no start.
   test: `tests/test_milestone.py::Approval.test_only_a_comment_of_the_workflow_counts`
3. The work item with the lowest number that is open, approved with its title of today, and blocked by no
   open issue starts; an issue with the label `epic` never starts.
   test: `tests/test_milestone.py::Order.test_the_lowest_work_item_that_can_start_starts`
4. While an open work item is started, no other one starts; after it closes, the next one starts; a
   start of the run that failed leaves the work item not started.
   test: `tests/test_milestone.py::Order.test_one_work_item_at_a_time`
5. A work item that an open issue blocks waits, and the output names that issue; a title that changed
   after the approval does not start, and the output holds the text of the one comment.
   test: `tests/test_milestone.py::Order.test_a_work_item_that_waits_says_why`
6. The reader of the code host gives, for each open issue of the milestone, its title, its labels, its
   comments with their accounts, and the issues that block it with their state.
   test: `tests/test_milestone.py::Collect.test_the_reader_gives_the_issues_of_a_milestone`
7. The workflow, as a template and in this repo: a start by hand with the name of a milestone, and the
   close of an issue; the stop switch; one group, so two decisions do not run at one time; the start of
   the workflow `run` with the number of the issue, and the comment when that start fails; no step runs a
   file of a branch.
   test: `tests/test_milestone.py::Workflow.test_the_triggers_the_stop_switch_and_the_start_of_a_run`
8. The setup writes the workflow, and the update of a repo carries it.
   test: `tests/test_milestone.py::Setup.test_the_setup_writes_the_workflow_of_a_milestone`
9. The skill `tracker` holds the form of a milestone, and the documents hold the approval and the start.
   test: `tests/test_milestone.py::Texts.test_the_skill_and_the_documents_hold_the_start_of_a_milestone`
10. The command `charter-milestone` is a command of the plugin, `README.md` names it, and both manifests
    name the version 0.3.23 or a later one.
    test: `tests/test_milestone.py::Texts.test_the_command_and_the_version`
11. The product test, scenario "start of a milestone": in a new repo after the setup, the workflow is
    there, and the command decides the first work item of a milestone of three and the reason of the two
    that wait.
    command: `python3 tests/product.py`

## Manual checks

12. On the code host, in an adopter, a milestone of two work items: one start by hand writes the approval
    on both issues and starts the run of the first; after the merge of its change request the run of the
    second starts with no action of a person.
    who: the leader, at the first use, after an adopter moved to this version. Not automatic: it needs
    the code host, the token of the model, and a merge. The documentation of the code host says that a
    start of a workflow by the token of a workflow starts that workflow; this check shows it.
