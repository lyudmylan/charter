# Intent: a work item of a started milestone can bring its intent in the same change request as its code, and the intent reviewer does not ask a person for it

Work item: #329. Approval: the merge of the change request that carries this file and its code, by the leader, the
approver of the high tier of `AGENTS.md`, of the scripts, and of the tests. The issue named no intent when this file
was written; this change request adds the line `Intent:` to it, as a planned run does.

## Goal

A work item of a milestone that the leader started can bring its intent in the same change request as its code, also
when its issue names the intent, and the intent reviewer does not ask a person for it at each merge.

## In scope

- The reason, from the issue: at each merge of a run of this milestone, the intent reviewer answered its question 6
  with "a decision of a person". A planned run adds the line `Intent:` to its issue, so at the review the issue names
  its intent, and `AGENTS.md` let an intent come with its code only for an issue that names no intent. The leader
  decided on 2026-12-30 that a work item of a milestone that she started can bring its intent with its code. The one
  point of the issue of the small points of the milestone, #328, is the source.
- The rule text for agents. `AGENTS.md` keeps the sentence for an issue that names no intent, and gets one more
  sentence after it: a work item of a milestone that the leader started can bring its intent in the same change
  request as its code, also when its issue names the intent; the start approved its "done" line, the approval comment
  of the workflow `milestone` on the issue shows it, and the merge by the approver of the tier approves the intent and
  the code together. The template `charter/templates/AGENTS.md` gets the same sentence after the same sentence, so
  that a new adopter gets the rule that the skill reads.
- The question of the intent reviewer. Question 6 of the skill `intent-review` says that an intent that comes in the
  same change request as its code, for a work item whose "done" line the answers of code give as approved by the
  leader, contradicts no rule on the approval of an intent before the code, also when its issue names the intent;
  this is no finding and no note. With no such line, the rule of the instruction file stays.
- How the reviewer knows the start. No new mechanism: the workflow `milestone` writes an approval comment on each
  work item at the start of the milestone, the command `done` of `charter/scripts/charter_milestone.py` reads it with
  the account of the workflow, and the command `before` of `charter/scripts/charter_review.py` gives the reviewer the
  line `the "done" line of #<number>, approved by <account> on <date>` for question 9. Question 6 names that line. A
  comment of another account with the same text gives no approval, as today.
- The documents that state the rule: `docs/product.md` (the row of the Plan phase), `docs/contract.md` (the row of Q6
  of the closed list and a paragraph with the version 0.5.26), `docs/decisions.md` (a new row E41 in the group E,
  after E40), and the skill `tracker` (the part on the intent of a work item).
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  version 0.5.26. An adopter has nothing to change by hand: the skill comes with the plugin, and the template reaches
  only a new adopter.
- A new test file `tests/test_intent_with_code_in_a_started_milestone.py`. The two tests that pin the last rows of
  the group E, in `tests/test_milestone.py` and `tests/test_one_function_for_each_shared_rule.py`, take the row E41.
- The product test: no code of the product changes. The scenario "done line" of `tests/product.py` shows the line of
  an approved "done" line that question 6 now names; it gets no new step.

## Out of scope

- An issue in no milestone, or a work item of a milestone that the leader did not start: the rule of today stays.
- A change of the contract `charter.toml`, of a workflow file under `.github/`, or of a template of a workflow.
- A change of the code of the scripts.
- A new eval case of the intent reviewer: a case is a real change request with a run of a model, and no case of the
  test set covers question 6 on this point.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The automatic checks run no model and call no code host.

## Automatic checks

1. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
2. For a change request of an approved work item of a started milestone that carries the intent and the code, the
   question holds: the issue names the intent and holds the approval comment of the account of the workflow, the
   command `done` gives its line as approved, the answers of code give the line `approved by` that question 6 of the
   skill names, and question 6 says that such an intent contradicts no rule on the approval before the code and is no
   finding and no note. An issue whose approval comment comes from another account, and an issue in no milestone,
   get no approved line, so the rule of today stays for them.
   test: `tests/test_intent_with_code_in_a_started_milestone.py::Question.test_the_question_holds_for_a_work_item_of_a_started_milestone`
3. `AGENTS.md` and `charter/templates/AGENTS.md` hold the sentence for an issue that names no intent and the new
   sentence after it.
   test: `tests/test_intent_with_code_in_a_started_milestone.py::Texts.test_the_rule_text_for_agents`
4. Both manifests name the version 0.5.26 or later; `docs/contract.md` names the version 0.5.26 and the approved
   "done" line in its row of Q6; `docs/decisions.md` holds the row E41 after E40; `docs/product.md` names the work item of a
   milestone that the leader started, and the skill `tracker` names the intent with its code in a started milestone.
   test: `tests/test_intent_with_code_in_a_started_milestone.py::Texts.test_the_version_and_the_documents`
5. The product test passes, with its scenario "done line".
   command: `python3 tests/product.py`

## Manual checks

6. The leader reads the new sentence of `AGENTS.md` and merges. who: the leader. Not automatic: only a person
   approves a change of the rule text.
