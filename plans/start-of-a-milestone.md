# Plan: the leader approves and starts a milestone with one action (#144)

Intent: `intents/start-of-a-milestone.md`, checks 1 to 12.
The intent, the plan, and the code reach the leader together, and the merge of the leader approves the three.

## Steps

1. `charter/scripts/charter_milestone.py`: the reader of the comments of the workflow (approval, start),
   `approvals`, `next_work_item`, and `collect` with the class `GitHub` of `charter_facts_github.py`. Three
   commands: `collect`, `approve`, `next`. `charter/bin/charter-milestone`.
2. `charter/templates/milestone.yml` and `.github/workflows/milestone.yml`: the two triggers, the stop
   switch, one concurrency group, the scripts of Charter at the version of the contract, the comments,
   and the start of the workflow `run`.
3. `charter/scripts/charter_setup.py`: the workflow in the list of the written files. The update of a repo
   follows that list.
4. `charter-practices/skills/tracker/SKILL.md`: the form of a milestone and its start, under the limit of
   lines.
5. `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `AGENTS.md`, `charter/templates/AGENTS.md`.
6. `tests/product.py`: the scenario "start of a milestone".
7. Both manifests: 0.3.23.

## Files

- `charter/scripts/charter_milestone.py`, `charter/bin/charter-milestone`, `charter/scripts/charter_setup.py`
- `charter/templates/milestone.yml`, `.github/workflows/milestone.yml`
- `charter-practices/skills/tracker/SKILL.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `AGENTS.md`, `charter/templates/AGENTS.md`
- `README.md` and the first lines of `charter/scripts/charter_facts_github.py`: the list of the commands, and which parts know the code host
- `tests/test_milestone.py`, `tests/product.py`, and each test that holds the list of the written files
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/start-of-a-milestone.md`, `plans/start-of-a-milestone.md`

## Tests

- `tests/test_milestone.py`: the classes `Approval`, `Order`, `Collect`, `Workflow`, `Setup`, `Texts`, with
  the ten tests that the intent names.
- `tests/product.py`: the steps of the scenario "start of a milestone".

## Choices of the author that the leader confirms with the merge

- The start is the approval: one action, not two. The leader said so on 2026-11-29.
- A stopped work item holds the milestone. The other choice, to go on with the work items that do not
  wait for it, needs a rule for two open change requests on the same files.
- The order inside a milestone is the number of the issue, after the "blocked by" links.

## What this change does not show

No test starts a workflow on the code host. Check 12 is the first real start.
