# Plan: a dropped finding that the same change request corrected later gives no merge to a person (#215)

Intent: `intents/dropped-finding-corrected-later.md`, checks 1 to 6 and the manual check 1.
The boundary closes the scripts to a run with no person, so a person builds this here.

## Steps

1. The skill `change-review`, `judgments.md`: three sentences in the part "Dropped findings", and the words
   "adds, changes, or renames" in the part on a removed test file.
2. `charter_run.py`, the brief of the answer of the planner: the rule at the end of step 2.
3. `docs/contract.md`: one sentence in the part on the reviewer of the code, and one in the part on an answer
   on a planned work item.
4. Both manifests: 0.3.53.
5. `tests/product.py`: two more steps in the scenario "planned run".

## Files

- `charter-practices/skills/change-review/judgments.md`
- `charter/scripts/charter_run.py`
- `docs/contract.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_dropped_finding_corrected_later.py`, `tests/product.py`
- `intents/dropped-finding-corrected-later.md`, `plans/dropped-finding-corrected-later.md`

## Tests

`tests/test_dropped_finding_corrected_later.py`: the classes `Brief` and `Texts`. Each test cites the intent and
the number of its check. `Brief` runs the command `brief` for the planner and for each brief of the developer,
with one report of each reviewer.

`tests/product.py`: the scenario "planned run" gets two steps at its end. The step that was last keeps its
assertion; it now returns to the scenario and no longer ends it.

## Choices

- Two places, because the fault had two causes. The planner wrote a line that says "wrong" for a finding that
  the developer corrected, and the reviewer counted a line whose finding was closed.
- The rule of the planner says "no line", and not `Corrected:`. The planner changes only the intent. The
  developer writes the line `Corrected:` when it adds the test.
- The briefs of the developer do not change. The developer of that answer wrote the right line.
- No script removes the line of a dropped finding. A script cannot tell which later line corrects which earlier
  finding; the reviewer reads both and the code.
- The rule of the verdict stays: one reason that is not accepted gives the merge to a person. The skill now
  says which lines are in that count.
- No row in the decisions: the rule "accepted when the change corrected the finding since" exists (E23). This
  work item says it in words that leave no second reading.
- `docs/product.md` does not change: it does not describe the text of a brief or of a skill.
