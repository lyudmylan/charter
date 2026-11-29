# Plan: the points that the reviews of the first step left open are corrected (#175)

Intent: `intents/points-of-the-reviews.md`, checks 1 to 12.
The intent, the plan, and the code reach the leader together.

## Steps

1. The post step of the two reviewer workflows, in this repo and in the templates: the start of the posted
   text.
2. `charter/scripts/charter_milestone.py`: the planned intent in the file of the "done" lines, and the
   milestone of each linked issue in that file.
   `charter/scripts/charter_review.py`: the reason for an issue in no milestone.
3. `charter/scripts/charter_gate.py`: the line on the files not read; the rule of the linked issue for
   each branch of a run, and its long line.
4. `charter/templates/intent.md`: one sentence.
5. `docs/contract.md`, `intents/small-points-of-a-review.md`, `plans/merge-by-tier.md`: the corrections.
6. Both manifests: 0.3.33.

## Files

- `.github/workflows/review-intents.yml`, `.github/workflows/review-code.yml`,
  `charter/templates/review-intents.yml`, `charter/templates/review-code.yml`
- `charter/scripts/charter_milestone.py`, `charter/scripts/charter_review.py`,
  `charter/scripts/charter_gate.py`, and `charter/scripts/charter_facts_github.py` when the milestone of a
  linked issue is not among the facts yet
- `charter/templates/intent.md`
- `docs/contract.md`, `intents/small-points-of-a-review.md`, `plans/merge-by-tier.md`
- `tests/test_points_of_the_reviews.py`, and each older test that pins a line which this change moves
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/points-of-the-reviews.md`, `plans/points-of-the-reviews.md`

## Tests

`tests/test_points_of_the_reviews.py`, one class for each part: `Reports`, `DoneLines`, `Verdict`,
`Workflows`, `Texts`. Each test cites the intent and the number of its check. A test of a workflow runs
the shell of the step with stand-ins, as `tests/test_reviewer_reads.py` and `tests/test_workflows.py` do.
No test calls the code host, and no test runs an agent.

## Choices

- The start of a report is the marker line that the line `Commit:` follows, because the form of a report
  fixes these two lines. The last marker alone is not enough: a report can quote the marker in its text.
- The planned intent is named only when it is a file. The path is a name that code makes from the number
  of the issue, and the reviewer read it as a reference to a missing file.
- The document names the account of the default token. A variable of the job for one literal moves three
  expressions in four files and gives no new guard.
- One point is dropped and four stay in the list of #160; the intent says which, and why.
