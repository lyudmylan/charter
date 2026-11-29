# Plan: each step of a reviewer workflow reads the author of a report (#135)

Intent: `intents/author-of-a-report.md`, checks 1 to 4.
The intent, the plan, and the code reach the leader together, and the merge approves the three.

## Steps

1. The four workflow files: the two older steps get the same filter on the account that the step of the
   earlier reports has.
2. `tests/test_workflows.py`: one test over each line that reads a marker, and one for the document and
   the version.
3. `tests/probe/reviewer_probe.py`: the two cases, under the cases of a quoted flag.
4. `docs/contract.md`: one sentence. Both manifests: 0.3.26.

## Files

- `.github/workflows/review-intents.yml`, `.github/workflows/review-code.yml`,
  `charter/templates/review-intents.yml`, `charter/templates/review-code.yml`
- `tests/test_workflows.py`, `tests/probe/reviewer_probe.py`
- `docs/contract.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/author-of-a-report.md`, `plans/author-of-a-report.md`

## Tests

The two tests of step 2. The test of the boundary runs in the workflow `reviewer-boundary`, on a machine of
the code host, with a local server in the place of the model: it makes no model call.
