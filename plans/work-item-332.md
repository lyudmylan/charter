# Plan: a person starts the architect in a session, and it brings a feature from an interview to a chosen design and to work items that are ready to build (#332)

Intent: `intents/work-item-332.md`, checks 1 to 6; check 7 is manual, by the leader.

## Steps

1. New skill `charter-practices/skills/architect/SKILL.md`: front matter with `name: architect`, a description with
   "Use when" and "Do not use" (a run of an agent with no person present, the build, a review of a change), and the
   line `disable-model-invocation: true`. The text says that only a person starts it, with `/architect`, and that a run
   of an agent with no person present does not use it; that the architect asks, proposes, lets a fresh agent challenge
   the design, and records it, and that the choice is the person's; the five steps, each a numbered line of its own,
   in the order Interview, Options, Challenge, Record, Milestone; and one sentence that it forces no file on a repo.
   Under 40 lines.
2. `docs/product.md`: the row of the Design phase names the skill `architect` of the practices, which a person
   starts, and says `Partly`.
3. `docs/decisions.md`: a new row D22 after D21, dated 2026-12-30, with the choice and its reason from the official
   sources of the issue.
4. Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: version
   0.5.27 (D20: a new skill asks nothing of an adopter).

## Tests

- New `tests/test_architect.py`:
  - `Skill.test_size_and_description` (check 2): `check_skill` of `tests/test_skills.py` on `architect`.
  - `Skill.test_only_a_person_starts_the_skill` (check 3).
  - `Skill.test_the_five_steps_in_their_order` (check 4).
  - `Documents.test_the_version_and_the_documents` (check 5).
- `tests/product.py`: no change; it runs as it is (check 6).
- Existing tests that read the version keep passing: they ask for 0.5.26 or later.

## Files to change

- `charter-practices/skills/architect/SKILL.md` (new)
- `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_architect.py` (new)
- `README.md`: the line of `charter-practices/` says "light skills, most with eval cases", since the skill `architect` has none
- `intents/work-item-332.md` (the intent, written by the planner), `plans/work-item-332.md` (this plan)
