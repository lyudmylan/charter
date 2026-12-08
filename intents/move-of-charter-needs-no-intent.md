# Intent: a move of a repo to another version of Charter needs no intent and no plan

Work item: #229. Approval: the leader decided on 2026-12-08 that a move of Charter is a change of the tool, not a
work item, and that question 9 of the intent reviewer stays as strict as today. The change request that adds this
file is merged under her rule for the change requests of this milestone.

## Goal

A change request that moves a repo to another version of Charter, and changes only the workflows of Charter and the
version line of the contract, needs no intent and no plan: the plan gate of the verdict passes it with one line that
says why. Each other change request keeps the full rules.

## Why

The repo rules asked for an intent and a plan on each change. So each move of an adopter added an intent and a plan
for the upgrade. That started the intent reviewer, and its question 9 gave a high finding on each move, because the
issue of a move has no approved "done" line. The author had to drop that finding on each move. The leader rejected a
weaker question 9, so the move itself leaves the rules of a work item.

## In scope

- The facts collector writes one fact, `charter_move`, from the files of the change request that the code host
  lists. It is true when at least one file changed, each changed file is `charter.toml`, modified, or a workflow file
  that the setup step writes, modified or added, and the patch of `charter.toml` holds one removed line and one added
  line, each a version line `version = "<numbers with points>"` of the table `[charter]`. The list of the workflow
  files comes from the one list of the setup step. A renamed or removed file, another file, another line of the
  contract, and a change with no change of `charter.toml` give false. With no patch of `charter.toml`, or with no
  table header above the changed line in its part of the patch, the collector writes no fact. One function decides.
- The plan gate passes a move with the line `not needed, the change request moves the repo to another version of
  Charter: only the workflows of Charter and the version line of the contract change`. With the fact false, or with
  no fact, the gate works as before.
- `AGENTS.md` and `charter/templates/AGENTS.md` say in one sentence, in the part on the plan before the code, that a
  move of Charter needs no intent and no plan, and that its issue is in no milestone.
- The skill `change-review` says that a move has no intent and no plan, and that their absence is no finding.
- After an update to another version, `charter-update` prints one more line. When it changed only workflows, the
  line says that the change is a move of Charter, which needs no intent and no plan when the change request holds
  only these files, and that its issue stays in no milestone. When it also changed a template of an intent or of a
  plan, the line names the file and says that the change is no move.
- `docs/contract.md` says the rule and the fact, `docs/product.md` says the move in one sentence, the row E32 of
  `docs/decisions.md` says the decision, and both manifests name the version 0.3.60.
- A person made this change: the boundary closes the scripts, the tests, and the instruction file to a run with
  no person.

## Out of scope

- A change of question 9 or of the intent reviewer.
- A label for a move.
- A change of the tiers or of who merges: the workflows and the contract are in the high tier, and the leader still
  merges each move.
- A move with any other change, such as a changed template of an intent: the full rules apply.
- A change of the contract of this repo.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. Two changed workflows and the version line of the table `[charter]` are a move; so are the version line alone,
   and a workflow that the update adds.
   test: `tests/test_move_of_charter_needs_no_intent.py::Recognizer.test_a_move_of_charter`
2. The workflow files of a move are the workflow files of the list of the setup step, and the collector holds no
   second list.
   test: `tests/test_move_of_charter_needs_no_intent.py::Recognizer.test_the_workflows_are_those_of_the_setup`
3. The version line and another line of the contract, another file, a renamed workflow, a removed workflow,
   workflows with no change of the contract, an added contract, no file, a version line of another table, and a
   version that is no row of numbers are no move.
   test: `tests/test_move_of_charter_needs_no_intent.py::Recognizer.test_each_other_change_is_no_move`
4. With no patch of the contract, or with no table header above the changed line, the recognizer gives no value.
   test: `tests/test_move_of_charter_needs_no_intent.py::Recognizer.test_no_value_when_the_collector_cannot_read_the_contract`
5. From a stand-in of the answers of the code host, the collector writes `charter_move` true for a move, false for
   another change, and no fact with no patch of the contract. The gate reads such a facts file.
   test: `tests/test_move_of_charter_needs_no_intent.py::Collector.test_the_collector_writes_the_fact`
6. With the fact true and no linked issue that names an intent, the plan gate passes with the line of a move. The
   gate `link` still fails a change request with no linked issue.
   test: `tests/test_move_of_charter_needs_no_intent.py::PlanGate.test_the_plan_gate_passes_a_move`
7. With the fact false, and with no fact, the plan gate fails as before when no linked issue names an intent. A
   value that is no boolean cannot run.
   test: `tests/test_move_of_charter_needs_no_intent.py::PlanGate.test_with_no_move_the_gate_fails_as_before`
8. After an update that changes only workflows and the version line, the command prints the line of a move. An
   update that also changes a template of an intent prints that the change is no move, with the path. A run with
   `--check` and a run at the same version print neither.
   test: `tests/test_move_of_charter_needs_no_intent.py::Update.test_the_update_says_whether_the_change_is_a_move`
9. Both files of the repository instructions hold the sentence of a move in the part on the plan before the code.
   The skill `change-review` holds its sentence, and the skill `intent-review` names no move.
   test: `tests/test_move_of_charter_needs_no_intent.py::Texts.test_the_rules_and_the_skill`
10. The contract document says the rule, the fact, the line of the plan gate, what does not change, when the rule
    takes effect, and the line of the update; the product document says the move; the row E32 says the decision;
    both manifests name one version, 0.3.60 or later.
    test: `tests/test_move_of_charter_needs_no_intent.py::Texts.test_the_documents_and_the_version`
11. The product test: in the repo of the setup, the verdict on the facts of a change request that changes two
    workflow files and only the version line of the contract is ready, with the line of a move and the leader as
    the one who merges. With one more changed line of the contract, or one more changed file, the plan gate fails as
    before, in the steps "a move of Charter, the plan gate passes", "a move of Charter, one more line of the
    contract", and "a move of Charter, one more file".
    command: `python3 tests/product.py`

## Manual checks

1. The author reads the first move of an adopter on this version, a move from 0.3.60 to a later version: its change
   request holds no intent and no plan, and the verdict is ready. It is not automatic: the move is a change request
   of a person on the code host, and no test of this repo opens one.
