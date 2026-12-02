# Plan: the workflows name each outside action by its full commit (#151)

Intent: `intents/outside-actions-by-commit.md`, checks 1 to 6 and the manual check 1.
The boundary closes the workflow files to a run with no person, so a person builds this part here.

## Steps

1. Read the commit of each tag that the workflows name, with `git ls-remote` on the repo of the action.
2. The seven workflows of this repo and the six workflow templates: each line `uses:` gets the commit and the
   version in a comment. 25 lines, and no other line changes.
3. `docs/contract.md`, the section of the setup step: one paragraph.
4. Both manifests: 0.3.41.
5. The older tests that hold the text of a line `uses:`.

## Files

- `.github/workflows/milestone.yml`, `review-code.yml`, `review-intents.yml`, `reviewer-boundary.yml`,
  `run.yml`, `tests.yml`, `verdict.yml`
- `charter/templates/milestone.yml`, `review-code.yml`, `review-intents.yml`, `run.yml`, `tests.yml`,
  `verdict.yml`
- `docs/contract.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_outside_actions.py`
- `tests/test_run.py`, `tests/test_workflows.py`, `tests/test_product.py`: the text of a line `uses:`
- `intents/outside-actions-by-commit.md`, `plans/outside-actions-by-commit.md`

## Tests

`tests/test_outside_actions.py`: the classes `Lines`, `Repo`, and `Texts`. Each test cites the intent and the
number of its check. `Lines` reads the files of the two folders. `Repo` runs the setup step and the update in
a folder, with a toolchain file that names an action by a tag; for the update, the older templates are the
ones of today with a tag in each line.

## Choices

- The full version in the comment, and not the major version. The tag `v7` moves with each release, so
  `# v7` would not say which code the commit is.
- The commit of the tag of today, and not a newer version. The change is the way to name the code, and the
  code stays. A newer version is a renewal, with its own look at what changed.
- One version for one major version of an action in all files. A renewal then replaces one text with one
  text, and the test shows a file that was left out.
- The older tests read the form of a line and its major version, and hold no commit. A renewal changes no
  test.
- The test of the form holds no list of commits. A list in a test would be a second place to renew, and the
  test cannot ask the code host whether a commit is right.
- No check of the steps of the toolchain block. The repo owns them; the document says so.
- The reviewers keep one version of the action of Anthropic until a person renews the commit. Before, each
  run took the newest version 1 with no change request.
