# Plan: a move of a repo to another version of Charter needs no intent and no plan (#229)

Intent: `intents/move-of-charter-needs-no-intent.md`, checks 1 to 11 and the manual check 1.
The boundary closes the scripts, the tests, and the instruction file to a run with no person, so a person builds
this here.

## Steps

1. `charter/scripts/charter_facts_github.py`: it imports `charter_setup`. `MOVE_WORKFLOWS` is the set of the paths of
   `WRITTEN` of the setup step under `.github/workflows`. The function `charter_move` decides from the list of the
   changed files of the code host and the patch of `charter.toml`, and gives true, false, or None. `build_facts`
   writes the fact `charter_move` when the function gives a value. `collect` does not change: it passes the files of
   the change request, or of the comparison for an older commit, and both answers of the code host hold a patch.
2. `charter/scripts/charter_gate.py`: the fact `FACT_CHARTER_MOVE`, its check in `load_facts` (a boolean), the
   message `plan_move`, and in `gate_plan`, after the check of the flag, a pass for a move.
3. `charter/scripts/charter_update.py`: `generated` returns the paths of the files that it changed. After a write to
   another version, `update` prints the line `move` when each changed file is a workflow, else the line `no_move`
   with the other paths.
4. `AGENTS.md` and `charter/templates/AGENTS.md`: one sentence in the part on the plan before the code.
5. `charter-practices/skills/change-review/SKILL.md`: one sentence after the list of what the reviewer reads, on the
   same line, so the skill stays under its limit of 40 lines.
6. `docs/contract.md`: the case of a move in the row `verdict` of the gates, one paragraph with the line of the
   plan gate after the paragraph on the place of the plan, and one item in "The update of a repo".
   `docs/product.md`: one sentence after the sentence on `charter-update`. `docs/decisions.md`: the row E32.
7. Both manifests: 0.3.60.
8. `tests/product.py`: the scenario "a move of Charter", after "a finding for a person stops the factory".

## Files

- `charter/scripts/charter_facts_github.py`, `charter/scripts/charter_gate.py`, `charter/scripts/charter_update.py`
- `AGENTS.md`, `charter/templates/AGENTS.md`, `charter-practices/skills/change-review/SKILL.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_move_of_charter_needs_no_intent.py`, `tests/product.py`, `tests/test_milestone.py`
- `intents/move-of-charter-needs-no-intent.md`, `plans/move-of-charter-needs-no-intent.md`

## Tests

`tests/test_move_of_charter_needs_no_intent.py`: the classes `Recognizer`, `Collector`, `PlanGate`, `Update`, and
`Texts`. Each test cites the intent and the number of its check. The collector reads a stand-in of the code host,
the class `FakeHost` of `tests/test_charter_facts_github.py`, with the files of a move and the patch of the contract.
The verdict runs on the sample contracts with the flag `build.plan_before_code`, as in
`tests/test_charter_gate.py`. The update uses the set-up repo of `tests/test_update.py`, with its older templates.

`tests/product.py`: three steps, "a move of Charter, the plan gate passes", "a move of Charter, one more line of the
contract", and "a move of Charter, one more file", on the contract of the repo of the setup.

Older tests that pin a changed text. No assertion becomes weaker:

- `tests/test_milestone.py`: the window of the last rows of group E goes from 17 to 18, for the row E32. Check 10
  asks for it.

## Choices

- The recognizer reads the table of the changed line from the patch: the last table header above the line in its
  part of the patch. The template of the contract has the header `[charter]` one line above the version line, so a
  patch with three lines of context shows it. When the part shows no header, the collector writes no fact, and the
  change request is no move: the safe side. A second read of the contract from the code host is not needed.
- A change with no change of `charter.toml` is no move, also when it changes only workflows: a move changes the
  version, and a change of a workflow by hand is a change of the repo.
- An added workflow is part of a move, because a later version can add a workflow. A renamed or removed file is no
  move.
- The update also writes the templates of an intent and of a plan. A move whose update changes one of them is no
  move under this rule, and the line of the update says so, with the path.
- The gate trusts the fact and does not read the changed files a second time: one function decides.
- The verdict of a repo runs with the scripts of the version that the contract of its main branch names. So a repo
  gets this rule for the move after its move to 0.3.60.
