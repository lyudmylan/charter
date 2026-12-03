# Intent: the verdict merges a change of the low tier, and a label of the leader gives the high tier

Work item: #148. Approval: a person merges the change request that adds this file.

## Goal

A change request of a run in a tier whose approver is `agent` is merged by the verdict with no action of a
person, also when it holds the intent that the planner wrote for an approved "done" line. A change request
of a work item that the leader marked comes to the leader for the merge, whatever its files.

## In scope

- The mark of the leader. A label `tier:<name>` on a linked open issue, with the name of a tier of the
  contract, gives the change request that tier when it stands before the tier of the changed paths in the
  order of the contract. So a label can raise a tier and cannot lower one.
- The approval keeps the mark. When an issue has such a label at the start of a milestone, the comment of
  the approval holds one more line, `Tier: <name>`. The verdict takes the tier of the label of today or of
  the newest approval, the one that stands first in the order of the contract. So a label that is removed
  after the approval lowers nothing.
- The intent of a planned run. The path `intents/work-item-<number>.md` gives no tier by its path when the
  change request links the open issue of that number, the branch of the change request is the branch of
  the run of that issue, the issue holds an approval of the leader, the head commit is the commit of the
  run, the change adds that file, and the change holds a file outside `intents/` and `plans/`. After a push
  that is no commit of a run, the gate `boundary` did not read the head commit, so the path is an intent as
  each other one. So is an intent of that path that the change removes, renames, or changes on the main
  branch: the planner adds its file. A change request with no file outside the two folders built nothing,
  and its intent keeps the tier of its path. Each other file under `intents/` gives the tier of its path as
  today.
- A change request of a run links the open issue of its branch, or a person merges: the labels and the
  approval of that issue give the tier, so a text that links another issue must not hide them.
- A renamed file counts with its earlier path too, for the tier, so a rename takes no file out of a tier.
- The condition of the merge by the verdict on intents. Today a change of a file under `intents/` goes to a
  person. Now the intent of a planned run, as above, passes this condition when the newest report of the
  intent reviewer is below the threshold and names the head commit. Each other file under `intents/` goes
  to a person as today.
- A test that exists. When a change removes or renames a file of the test paths, or deletes a line of one,
  a person merges. The test paths are a field of the contract, `checks.test_paths`, with a default list of
  the common forms. A change that only adds lines to a test file, or adds a test file, does not go to a
  person for this reason. The decision E23 (`intents/reviewer-judges-tests-and-drops.md`) gives the read of a
  renamed test and of a test that loses a line to the reviewer of the code; a removed test stays with a person.
- Each other condition of the merge by the verdict stays: the verdict is ready; the approver of the tier is
  `agent`; `review.code_blocks` is true; no agent dropped a finding; the newest report of the code review
  is closed on the head commit and names no file that it did not read. A change that stays not ready at a
  limit waits for the leader in each tier.
- A file that a report of the reviewer of the code names as not read. In its next round the reviewer reads
  the diff of the round, so such a file would stay unread while the newest report says `none`. The skill
  `change-review` now tells the reviewer to read each file that the line of its newest earlier report
  names, or to name it again.
- The facts. The collector gives, for each linked issue, its labels and the tier of its newest approval,
  and for each changed file its status and the count of its deleted lines.
- The skill `tracker`: when an agent drafts a milestone, it proposes the label for each work item with a
  yes to one of the five questions, with the question in one line on the issue; the start of the leader
  approves it.
- The documents. `docs/contract.md` holds the conditions, the five questions, and the three steps by the
  hand of the leader that turn the merge on in a repo: the approver `agent` in a tier, the flag
  `review.code_blocks`, and the secret `CHARTER_MERGE_TOKEN` with its scope: this repo only, the contents
  and the change requests with write access, and no access to the workflow files. `docs/product.md`,
  `docs/decisions.md`, `AGENTS.md` and its template. Both manifests: 0.3.29.

## Out of scope

- The depth of the review of the code by a label: it stays by the paths in this version.
- The paths of the high tier by the five questions for each repo, the five questions on each new file in
  the review of the code, and the return of a tier to a person after a defect: #158.
- The number of approvals of a tier.
- The test set of the reviewer of the code: #147.
- The reviewers with the workflow file of the main branch: #152. A change request that changes a workflow
  file is in the high tier by its path, and the gate `boundary` refuses such a change of a run.

## Acceptance checks

## Automatic checks

1. A label `tier:high` on a linked open issue gives the high tier to a change of low paths; a label of a
   lower tier, a label with no tier of the contract, and a label on a closed issue change nothing; the tier
   of the newest approval counts when the label is gone. A file that a change renames away from a path of
   the high tier keeps the high tier.
   test: `tests/test_merge_by_tier.py::Tier.test_the_label_of_the_leader_raises_the_tier`, and for the
   renamed file `tests/test_merge_by_tier.py::Tier.test_a_renamed_file_keeps_its_tier`
2. The comment of the approval of an issue with the label holds the line `Tier: <name>`, and the collector
   reads it back only from a comment of the account of the workflow.
   test: `tests/test_merge_by_tier.py::Approval.test_the_approval_keeps_the_tier`
3. The intent of a planned run gives no tier by its path when the issue is linked, open, and approved, the
   branch is the branch of its run, and the head commit is the commit of the run; without the approval, on
   another branch, for another number, after a push that is no commit of the run, when the change does not
   add that file, for a change request with no file outside `intents/` and `plans/`, and for each other
   file under `intents/`, the path gives its tier.
   test: `tests/test_merge_by_tier.py::Tier.test_the_intent_of_a_planned_run`
4. The verdict merges a ready change request of a run in a tier of the approver `agent` that holds the
   intent of its planned run, when the newest report of the intent reviewer is below the threshold on the
   head commit; with that report at the threshold, on another commit, or missing, a person merges, and the
   line says why. A person merges too when the change removes, renames, or changes that intent and does not
   add it, when the change holds no file outside `intents/` and `plans/`, and when the change request of a
   run does not link the open issue of its branch.
   test: `tests/test_merge_by_tier.py::Merge.test_the_planned_intent_and_the_report_of_the_intent_reviewer`
5. A change that removes or renames a file of the test paths, or deletes a line of one, goes to a person;
   one that only adds lines to a test file, or adds a test file, does not; the field `checks.test_paths` of
   the contract replaces the default list.
   test: `tests/test_merge_by_tier.py::Merge.test_a_test_that_exists`
6. A facts file of an older collector, with no labels, no status, and no deleted lines, gives the decision
   of today: a person merges a change of a file under `intents/`.
   test: `tests/test_merge_by_tier.py::Merge.test_the_facts_of_an_older_collector`
7. The skill `tracker` and the documents hold the label, the five questions, the conditions, and the scope
   of the token; the skill `change-review` tells the reviewer to read each file that its newest earlier
   report names as not read, or to name it again; and both manifests name the version 0.3.29 or a later one.
   test: `tests/test_merge_by_tier.py::Texts.test_the_skill_the_documents_and_the_version`
8. The product test, scenario "merge by tier": in a new repo after the setup with the approver `agent` in
   the low tier and the flag true, the verdict on the facts of a ready planned run says that the verdict
   merges; with the label `tier:high` on the issue it says that a person merges.
   command: `python3 tests/product.py`

## Manual checks

9. On the code host, in an adopter, after the three steps by the hand of the leader: the verdict merges
   the change request of one work item of the low tier with no action of a person, and the change request
   of a work item with the label waits for the leader.
   who: the leader, at the first use, after an adopter moved to this version. Not automatic: it needs the
   code host, the token of the merge, and the token of the model.
