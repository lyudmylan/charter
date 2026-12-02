# Plan: the faults that the first runs with the merge by the verdict showed are corrected (#199)

Intent: `intents/faults-with-the-merge-by-the-verdict.md`, checks 1 to 7 and the manual check 1.
The boundary closes the scripts to a run with no person, so a person builds this here.

## Steps

1. `charter_gate.py`: the record holds the commit of the facts.
2. `charter_facts_github.py`: the row "Commit" of the comment; a function that gives the head commit of the
   change request when the record is of another commit; the command `record` writes nothing then, and says so.
3. `charter_milestone.py`: the command `small` leaves the issue of the run out when it looks for the issue of
   the small points.
4. `charter_run.py`: two sentences in the part of the brief that says that the planner corrected the intent.
5. `docs/contract.md`: the section "The evidence record" and its table, the step of the moved points, and the
   answer of the planner. `docs/product.md`: one sentence on the record.
6. Both manifests: 0.3.44.

## Files

- `charter/scripts/charter_gate.py`, `charter/scripts/charter_facts_github.py`,
  `charter/scripts/charter_milestone.py`, `charter/scripts/charter_run.py`
- `docs/contract.md`, `docs/product.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_faults_with_the_merge_by_the_verdict.py`
- `tests/product.py`: the scenario "the record names its commit"
- `intents/faults-with-the-merge-by-the-verdict.md`, `plans/faults-with-the-merge-by-the-verdict.md`

## Tests

`tests/test_faults_with_the_merge_by_the_verdict.py`: the classes `Record`, `Moved`, `Brief`, and `Texts`. Each
test cites the intent and the number of its check. `Record` and `Moved` run the commands against a stand-in
for the code host that holds the head commit, the comments, and the open issues, and writes down each write.
`Brief` writes the brief with the command `brief`.

`tests/product.py`: the scenario "the record names its commit", two steps through the command of the plugin.

## Choices

- The check is in the command `record`, and not in the workflow. An adopter gets it with the scripts, and
  the workflow file stays as it is.
- The command ends with success when it writes no record. A late run for an earlier commit is no failure, and
  a failed step would put a red mark on a commit that has its own check.
- The record names its commit, and the command reads the head of the change request one time. The other way,
  a compare of the times of two records, does not say which commit is the head.
- A record with no commit is written. A repo with the new collector and a gate of an earlier version acts as
  before.
- The issue of the run is left out by its number, and no other rule. When the run builds the issue of the
  small points, a second issue with the title exists for the time until the merge closes the first one. The
  new issue waits for the approval of the leader, as each work item.
- The third fault is corrected in the brief. No script can tell which finding the planner corrected: the
  findings and the answers are free text.
