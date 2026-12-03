# Plan: a release has its test and its evidence (#150)

Intent: `intents/record-of-a-release.md`, checks 1 to 6 and the manual check 1.
The boundary closes the scripts and the workflows to a run with no person, so a person builds this here.

## Steps

1. `charter_milestone.py`: the command `release`, with the text of the record, the reader of the results of
   the jobs of a run, the form of a tag from a title, and the write of the draft release page.
2. `.github/workflows/tests.yml` and `charter/templates/tests.yml`: the trigger `workflow_call`.
3. `.github/workflows/milestone.yml` and `charter/templates/milestone.yml`: the output `complete` of the job
   that decides, the job `test`, and the job `record`.
4. `docs/contract.md`: the command in the list, and the section "The record of a release". `docs/product.md`:
   one sentence in the row "Deploy". `docs/decisions.md`: the row E25.
5. Both manifests: 0.3.47.

## Files

- `charter/scripts/charter_milestone.py`
- `.github/workflows/milestone.yml`, `charter/templates/milestone.yml`, `.github/workflows/tests.yml`,
  `charter/templates/tests.yml`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_record_of_a_release.py`
- `tests/test_milestone.py`, `tests/test_scope_of_a_release.py`, `tests/test_outside_actions.py`: each reads the
  workflow `milestone` with its two new jobs
- `intents/record-of-a-release.md`, `plans/record-of-a-release.md`, `intents/scope-of-a-release.md`: one
  sentence of its check 6 names the job that decides

## Tests

`tests/test_record_of_a_release.py`: the classes `Record`, `Page`, `Command`, `Workflow`, and `Texts`. Each test
cites the intent and the number of its check. `Record`, `Page`, and `Command` run against a stand-in for the
code host that holds the milestone, its issues, the releases of the repo, and the jobs of a run, and writes
down each write. `Workflow` reads the two workflow files and their templates.

## Choices

- The test of a release is the workflow `tests`, called for the main branch. The repo holds the steps of its
  toolchain in that workflow, so a second copy of them would be a second place to keep.
- The record reads the result of each job from the jobs of the run. A call of a workflow gives its caller one
  result for all jobs, and the record must name the job that did not pass.
- The write access to the contents stands in one job with nothing else in it. The job that runs the code of
  the main branch holds a read only, and the job that decides holds no write of the contents.
- The draft is found by a mark with the number of the milestone, in the first line of its text. A person can
  change the name and the tag of the draft, and the number of a milestone does not change.
- The tag of a new draft is the title of the milestone in the form of a tag. The factory knows no version
  scheme of a repo, and a draft needs a tag name; the person changes it before she publishes.
- A failed test still gives a record, which says that the release is not ready. The leader sees the state of
  the release in one place.
- No scenario of the product test: each form of the command reads the code host.
