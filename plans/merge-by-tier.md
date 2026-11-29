# Plan: the verdict merges a change of the low tier, and a label of the leader gives the high tier (#148)

Intent: `intents/merge-by-tier.md`, checks 1 to 9.
The intent, the plan, and the code reach the leader together, and the merge approves the three.

## Steps

1. `charter/schema/contract.toml`: the field `checks.test_paths`, a list of patterns, with a default.
2. `charter/scripts/charter_milestone.py`: the line `Tier: <name>` in the comment of the approval of an
   issue with a label `tier:<name>`, and a function that reads the tier of the newest approval.
3. `charter/scripts/charter_facts_github.py`: for each linked issue its labels and the tier of its newest
   approval; for each changed file its status and the count of its deleted lines.
4. `charter/scripts/charter_gate.py`: the tier of a change request from the paths, the labels, and the
   approvals, in the verdict; the intent of a planned run in the tier and in the decision on the merge; the
   rule that the change request of a run links the open issue of its branch, in the decision on the merge;
   the test that exists in the decision on the merge. The command `tier` with `--repo-only` stays as it is.
5. `charter-practices/skills/tracker/SKILL.md`: the label and the five questions, at the draft of a
   milestone. `charter-practices/skills/change-review/SKILL.md`: one sentence on a file that an earlier
   report named as not read.
6. `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `AGENTS.md`, `charter/templates/AGENTS.md`,
   and the template of the contract when it lists the fields of `[checks]`.
7. `tests/product.py`: the scenario "merge by tier".
8. Both manifests: 0.3.29.

## Files

- `charter/schema/contract.toml`, `charter/templates/charter.toml`
- `charter/scripts/charter_milestone.py`, `charter/scripts/charter_facts_github.py`,
  `charter/scripts/charter_gate.py`, and `charter/scripts/charter_run.py`, which takes the path of a planned
  intent from the gate script, so that the gate script holds its form one time
- `charter-practices/skills/tracker/SKILL.md`, `charter-practices/skills/change-review/SKILL.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `AGENTS.md`, `charter/templates/AGENTS.md`
- `tests/test_merge_by_tier.py`, `tests/product.py`, and each older test that pins a line which this change
  moves
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/merge-by-tier.md`, `plans/merge-by-tier.md`

## Tests

`tests/test_merge_by_tier.py`, one class for each part: `Tier`, `Approval`, `Merge`, `Texts`. Each test
cites the intent and the number of its check. No test calls the code host, and no test merges a change
request.

## Choices

- A label can raise a tier and cannot lower one. A person with the right to set a label must not be able
  to take a change request away from the leader.
- The approval keeps the tier, so that the mark of the leader at the start of the milestone holds when a
  label is removed later.
- A test file with a deleted line goes to a person; one with added lines only does not. Most work items
  add tests to a file that exists, and a rule on each changed test file would send each of them to the
  leader. An agent that weakens a test deletes or changes a line of it.
- A change with no file outside `intents/` and `plans/` keeps the tier of the path of its intent. Such a
  change built nothing, so a merge of it approves an intent alone, and that is the Plan phase of a person.
- The intent of a planned run passes with the report of the intent reviewer below the threshold. Question
  9 of that reviewer is of the severity high, so an intent whose checks do not prove the approved "done"
  line does not pass.
