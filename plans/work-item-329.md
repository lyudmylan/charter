# Plan: a work item of a started milestone can bring its intent in the same change request as its code (#329)

Intent: `intents/work-item-329.md`, checks 1 to 6.

## The cause

`AGENTS.md` let the intent come with the code only "for an issue that names no intent". A planned run adds the line
`Intent:` to its issue (`link` of `charter/scripts/charter_run.py`), so at the review the issue names its intent, and
question 6 of the intent reviewer found a contradiction with the instruction file that only a person could decide.

The mechanism exists: the workflow `milestone` writes an approval comment on each work item at the start
(`APPROVAL` of `charter/scripts/charter_milestone.py`); the command `done` reads only the comments of the account of
the workflow; the command `before` of `charter/scripts/charter_review.py` gives the reviewer the line
`the "done" line of #<number>, approved by <account> on <date>`. No code changes: the new rule names that line.

## Steps

1. `AGENTS.md` and `charter/templates/AGENTS.md`: after the sentence for an issue that names no intent, one new
   sentence for a work item of a milestone that the leader started.
2. `charter-practices/skills/intent-review/SKILL.md`, question 6: an intent that comes with its code, for a work item
   whose "done" line the answers of code give as approved by the leader, contradicts no rule on the approval of an
   intent before the code, also when its issue names the intent; no finding and no note. With no such line, the rule
   of the instruction file stays.
3. `charter-practices/skills/tracker/SKILL.md`: one sentence in the part on the intent of a work item.
4. `docs/product.md`: one sentence in the row of the Plan phase.
5. `docs/contract.md`: the row of Q6 of the closed list, and a paragraph after the part on question 9, with the
   version 0.5.26.
6. `docs/decisions.md`: a new row E41 after E40, with the choice and its reason.
7. Both manifests: version 0.5.26.
8. The issue #329 gets the line `Intent: intents/work-item-329.md` at the end of its text, in the form of `link` of
   `charter/scripts/charter_run.py`, so that the gate of the plan finds the intent.

## Tests

- New `tests/test_intent_with_code_in_a_started_milestone.py`:
  - `Question.test_the_question_holds_for_a_work_item_of_a_started_milestone` (check 2),
  - `Texts.test_the_rule_text_for_agents` (check 3),
  - `Texts.test_the_version_and_the_documents` (check 4).
- Existing tests that read the changed texts and do not change: `tests/test_planner.py` (the sentence for an issue
  that names no intent stays in both files), `tests/test_merge_by_tier.py::Texts` (that sentence keeps its mark
  `[build.plan_before_code]`, and the new sentence has its own), `tests/test_review.py::TheList` (the parts of the
  skill stay), and
  `tests/test_cost_of_a_run_is_the_last_total.py::Texts` (the version 0.5.25 or later, and its text in
  `docs/contract.md` stays).
- `tests/product.py`: no change; its scenario "done line" passes (check 5).
- Existing tests that pin the last rows of the group E of `docs/decisions.md` and change for the row E41:
  `tests/test_milestone.py::Texts.test_the_skill_and_the_documents_hold_the_start_of_a_milestone` (the last 27
  rows, before E16 to E41) and `tests/test_one_function_for_each_shared_rule.py::Texts.test_the_version_and_the_documents`
  (the rows after E39 are E40 and E41).

## Files to change

- `AGENTS.md`, `charter/templates/AGENTS.md`
- `charter-practices/skills/intent-review/SKILL.md`, `charter-practices/skills/tracker/SKILL.md`
- `docs/product.md`, `docs/contract.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_intent_with_code_in_a_started_milestone.py` (new), `tests/test_milestone.py`,
  `tests/test_one_function_for_each_shared_rule.py`
- `intents/work-item-329.md` (the intent), `plans/work-item-329.md` (this plan)
