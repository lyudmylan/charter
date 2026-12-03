# Intent: a release has a scope: the factory reads the milestone plan and says which work items are merged

Work item: #149. Approval: the leader approved the order of the last step of the milestone on 2026-12-02, with
this work item as its part 4. The change request that adds this file is merged under her rule for the change
requests of this milestone.

## Goal

For a started milestone, one command says which work items are merged, which are open, and which wait and why.
The same state is on the code host in one place, the description of the milestone. A work item that left the
milestone, or that was added to it after the start, shows as a change of the plan.

## In scope

- The command `scope` of the milestone script. It reads the tracker, and code decides: no model.
- One line for each work item of the milestone, open or closed: merged and by which change request, closed as
  not planned, closed with no merged change request, started, can start, why it waits, not approved, or a
  title that changed after the approval. An issue with the label `epic` has no line.
- The states of the open work items come from the same code as the decision of the workflow `milestone`.
- A count line, and one line that says whether the release is complete: the milestone holds a work item and
  none is open.
- The place on the code host: one block at the end of the description of the milestone, between two marker
  lines. The text of the leader outside the block stays as it is.
- The plan at the start: the last line of the block holds the numbers of the work items of the milestone when
  the block was first written. A later write keeps the line. A work item that is not of the plan shows as
  added after the start. A work item of the plan that is no longer in the milestone shows as left, with the
  milestone that holds it now.
- The workflow `milestone` and its template write the block in their last step, after each decision. A start
  by a person writes the first block. A run after the close of an issue writes only a block that exists.
- The workflow gets the permission `pull-requests: read`, so that the code host names the change request that
  closed an issue also in a private repo.
- `docs/contract.md`, `docs/product.md`, and the decision E24 in `docs/decisions.md` say the rules. Both
  manifests name the version 0.3.46.
- A person made this change: the boundary closes the scripts and the workflows to a run with no person.

## Out of scope

- The test of a release and its record: #150. That work item reads the line `complete=`.
- A release page, a tag, and release notes.
- A view across milestones, totals, costs, and estimates. Another tool reads the records of Charter.
- A change of the plan inside a work item: a changed title shows as the state of today, as before.
- The first block of a milestone that was started before this version, without a new start by hand.
- A new permission of the workflow to write. The workflow holds `issues: write` already.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. Each work item of the milestone has one line with its state: merged and by which change request, closed
   as not planned, closed with no merged change request, started, why it waits, not approved, and a title
   that changed. An issue with the label `epic` has no line. The count line names the merged ones, and the
   release is complete only when no work item is open.
   test: `tests/test_scope_of_a_release.py::Scope.test_each_work_item_has_its_state`
2. With the plan at the start in the block, a work item that is not of the plan shows as added after the
   start, and one of the plan that is no longer in the milestone shows as left. With no block, none shows.
   test: `tests/test_scope_of_a_release.py::Scope.test_a_change_of_the_plan_shows`
3. The first block goes after the text of the description, and a later block takes the place of the block
   that the description holds. No character outside the block changes.
   test: `tests/test_scope_of_a_release.py::Block.test_the_text_of_the_leader_stays`
4. The reader gives the open issues, each closed issue with the reason of its close and the merged change
   requests that closed it, the description of the milestone, and each issue of the plan that left.
   test: `tests/test_scope_of_a_release.py::Reader.test_the_reader_gives_the_closed_work_items`
5. The command prints the lines and writes nothing without `--write`. With `--write` and no block it writes
   nothing and says so. With `--start` too it writes the first block. A block whose lines are the lines of
   today is not written again, and a new state is written into the place of the block.
   test: `tests/test_scope_of_a_release.py::Command.test_the_command_prints_and_writes`
   test: `tests/test_scope_of_a_release.py::Command.test_the_command_needs_a_repo_a_token_and_a_milestone`
6. The workflow `milestone` and its template hold one last step that writes the scope: after the start of the
   run, also when that start failed, only for an issue in a milestone, and with `--start` only for a start
   by hand. The job that decides holds the permission to read the change requests, and no permission to write
   the contents.
   test: `tests/test_scope_of_a_release.py::Workflow.test_the_step_writes_the_scope`
7. The documents say the rules, the decisions hold the row E24, and both manifests name one version, 0.3.46
   or later.
   test: `tests/test_scope_of_a_release.py::Texts.test_the_documents_and_the_version`

## Manual checks

1. The author reads the description of the first milestone that the leader starts on this version, after its
   start and after the merge of one work item: the block holds each work item with its state, and the text
   of the leader above it is as it was, and a merged work item names its change request. It is not
   automatic: no test of this repo asks the code host, and the answer of the GraphQL API and the write of a
   description are facts of the code host.
