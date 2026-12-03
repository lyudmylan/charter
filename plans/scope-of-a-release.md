# Plan: a release has a scope: the factory reads the milestone plan and says which work items are merged (#149)

Intent: `intents/scope-of-a-release.md`, checks 1 to 7 and the manual check 1.
The boundary closes the scripts and the workflows to a run with no person, so a person builds this here.

## Steps

1. `charter_milestone.py`: the decision on the open work items becomes a function of its own, `decide`, which
   the command `next` and the new command read. New: the reader `read_scope`, the function `scope` with the
   lines, the block, and the line `complete=`, the functions of the block in a description, and the command
   `scope` with `--write`, `--start`, and `--time`.
2. `charter_facts_github.py`: one method of the class `GitHub` for a query of the GraphQL API.
3. `.github/workflows/milestone.yml` and `charter/templates/milestone.yml`: one last step that writes the scope,
   and the permission `pull-requests: read`.
4. `docs/contract.md`: the command in the list, and the section "The scope of a release". `docs/product.md`:
   one sentence in the row "Deploy". `docs/decisions.md`: the row E24.
5. Both manifests: 0.3.46.

## Files

- `charter/scripts/charter_milestone.py`, `charter/scripts/charter_facts_github.py`
- `.github/workflows/milestone.yml`, `charter/templates/milestone.yml`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_scope_of_a_release.py`
- `tests/test_milestone.py`: the count of the rows of the group E
- `intents/scope-of-a-release.md`, `plans/scope-of-a-release.md`

## Tests

`tests/test_scope_of_a_release.py`: the classes `Scope`, `Block`, `Reader`, `Command`, `Workflow`, and `Texts`.
Each test cites the intent and the number of its check. `Scope` and `Block` call the functions on data.
`Reader` and `Command` run against a stand-in for the code host that holds a milestone, its issues in the two
forms of the API, and writes down each write. `Workflow` reads the two workflow files.

## Choices

- The place is the description of the milestone. It is on the page of the milestone, where the leader reads
  the plan, and the workflow can write it with the permission that it holds. A comment on each work item says
  nothing of the whole, and a file in the repo would be a second place for the plan.
- The block has two marker lines. The script changes the text between them and no other character, so the
  goal and the acceptance check that the leader wrote stay.
- The plan at the start stands in the block. The tracker keeps no record of the issues that a milestone held
  on a past day, and an approval comment does not name its milestone.
- A start by a person writes the first block; the close of an issue does not. An issue that closes in a
  milestone that the leader never started must not change the description of that milestone.
- The closed issues come from the GraphQL API. It names the change requests that closed an issue and whether
  each is merged; the event of a close in the REST API holds no commit for a close by a merge.
- A block with the lines of today is not written again. The description then changes only with the state,
  and the time of the block is the time of its last change.
- The states of the open work items come from the function of the decision. One code, so the scope and the
  log of the workflow never say two things.
- The workflow reads the change requests with a permission of its own. The reviewer of the code found that the
  token of a workflow without it can get no change request from the code host in a private repo. A read
  permission is the smallest one that makes the state right; the workflow gets no new permission to write.
- No scenario of the product test. The command reads the code host, and the product test calls no code host.
