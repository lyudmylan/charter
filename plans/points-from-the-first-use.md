# Plan: the points that the first use at an adopter showed are corrected (#174)

Intent: `intents/points-from-the-first-use.md`, checks 1 to 9.
The intent, the plan, and the code reach the leader together.

## Steps

1. `charter/scripts/charter_update.py`: the fields of the two schemas, the line on the change request
   after the update, the line for a missing old schema; the paragraphs of the two rules templates in the
   place of the line `new rule:`.
2. `charter/scripts/charter_gate.py`: two patterns more in the default list of the test paths.
   `charter/schema/contract.toml`: the note of `checks.test_paths`.
3. `charter/scripts/charter_run.py`: the reason for an intent that is no file; one sentence of the brief
   of the small points.
4. `charter/scripts/charter_milestone.py`: the place of the moved points.
5. `charter-practices/skills/change-review/SKILL.md`: the line of the file.
6. `docs/contract.md`: the row of `run.answer_start`, the row of `checks.test_paths`, the section on the
   update, the paragraph on an answer with no whole intent.
7. Both manifests: 0.3.32.

## Files

- `charter/scripts/charter_update.py`, `charter/scripts/charter_gate.py`, `charter/scripts/charter_run.py`,
  `charter/scripts/charter_milestone.py`
- `charter/schema/contract.toml`
- `charter-practices/skills/change-review/SKILL.md`
- `docs/contract.md`
- `tests/test_first_use.py`, and each older test that pins a line which this change moves
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/points-from-the-first-use.md`, `plans/points-from-the-first-use.md`

## Tests

`tests/test_first_use.py`, one class for each part: `Update`, `Tests`, `Run`, `Points`, `Texts`. Each test
cites the intent and the number of its check. No test calls the code host, no test fetches a tag, and no
test runs an agent: the old templates and the old schema are folders of the test.

## Choices

- The schema is the list of the fields, so the command compares two schemas. The contract template holds
  only some fields as keys, and that is why the command named no line for two new fields.
- The old schema is read next to the old templates, `../schema/contract.toml`. The fetch at the tag
  brings both, and `--old-templates` needs no second flag.
- One way to name a change of the rules file, the paragraph with its text. A new rule is a new paragraph,
  so the line `new rule:` goes.
- A point on the intent of a planned run is dropped. The run on the issue of the small points cannot
  change an intent, so a moved point there waits for no one.
- The red run of the verdict while the tests run is not here: it changes what the check `verdict` says
  while it waits, and it needs its own intent.
