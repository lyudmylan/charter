# Intent: this repo builds its own work items by a run of an agent

Work item: #145. Approval: a person merges the change request that adds this file.

## Goal

A small issue of this repo is built by a run of an agent in this repo, from the start of a milestone by the
leader to the merge.

## In scope

- The contract of this repo: `run.answer_start = "factory"`. The factory starts the agent that answers the
  findings of the reviewers, and the answer on the small points. Each such answer is a run on the
  subscription of the leader.
- The boundary of a run in this repo stays as the contract has it: a run changes no file under
  `charter.toml`, `AGENTS.md`, `CLAUDE.md`, `intents/**`, `.github/**`, and `.claude/**`. So a work item
  that needs a change of a workflow file of this repo is no work item for a run: a session with a person
  builds it. A template of a workflow, under `charter/templates/`, is open to a run; the tests hold each
  template and its workflow of this repo together, so such a run ends as blocked.
- The first runs. A milestone "Iteration 4: first runs of this repo" holds three issues that need scripts,
  tests, and documents only: #127, #132, #137. Each has a title that is its "done" line, and names no
  intent, so the planner writes it.
- Two steps by the hand of the leader. The secret `CHARTER_RUN_TOKEN` in this repo: a token for this repo
  only, with write access to the contents and to the change requests, and with no access to the workflow
  files. Then the start of the workflow `milestone` with the name of that milestone.
- Each file of the scripts, the tests, and the documents of this repo is in the high tier, so the leader
  merges each change request of a run, from its summary.
- The record of the first run, and each defect that it shows, as an issue.

## Out of scope

- The merge by the verdict in this repo.
- The issues #126, #129, and #133, which need a workflow file of this repo, and #160: a session with a
  person builds them.
- A scenario of the product test: the change moves the contract of this repo and no command of the
  product.

## Acceptance checks

## Automatic checks

1. The contract of this repo holds what a run of the factory needs: the factory starts an answer, the
   review loop has a limit, the boundary closes the six paths, and the contract names the quality checks
   and the product test.
   test: `tests/test_this_repo.py::Contract.test_a_run_of_the_factory_can_work_here`
2. The workflows `run` and `milestone` are in this repo, and the workflow `run` names the three secrets of
   a run.
   test: `tests/test_this_repo.py::Workflows.test_the_workflows_of_a_run_are_here`

## Manual checks

3. On the code host, in this repo: after the two steps by the hand of the leader, the first work item of
   the milestone goes from the start to a change request with the line `Done:` and the section for the
   leader, and the evidence record holds the block of the run.
   who: the leader, with the session of this repo, at the first start. Not automatic: it needs the code
   host, the token of a run, and the token of the model.
