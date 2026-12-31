# Intent: a person starts the architect in a session, and it brings a feature from an interview to a chosen design and to work items that are ready to build

Work item: #332. Approval: the merge of the change request that carries this file and its code, by the leader, the
approver of the high tier of the tests. The issue named no intent when this file was written; this change request adds
the line `Intent:` to it, as a planned run does.

## Goal

A person starts the architect in a session of a repo, and it brings a feature from an interview to a chosen design and
to work items that are ready to build.

## In scope

- The reason, from the issue: the Design phase of `docs/product.md` is on the roadmap, and Charter has no skill that
  helps a person design a feature before the work items. The leader decided on 2026-12-30 that the architect designs
  with the leader and that the leader decides; this takes the place of "the architect checks; the leader designs" of
  2026-11-26 for the design, and the check of a change stays a job of the role. The leader also decided that Charter
  has its own architect, so that a repo does not depend on the architect of another factory.
- A new skill of the practices, `charter-practices/skills/architect/SKILL.md`, with the front matter of each skill of
  the practices: `name: architect`, a description with "Use when" and "Do not use", and under 40 lines, as the
  function `check_skill` of `tests/test_skills.py` asks.
- Only a person starts it. The front matter holds the line `disable-model-invocation: true`, the field of a skill of
  Claude Code that keeps the model from starting the skill by itself, so that only a person starts it with
  `/architect`. The text of the skill says it too: only a person starts the architect; a run of an agent with no
  person present does not use it. The description says "Do not use" for a run of an agent with no person present, for
  the build, and for a review of a change.
- The five steps of the skill, each under a heading or a numbered line of its own, in this order:
  1. Interview: it reads the code and the documents of the repo, then asks the person about each part that is not
     decided, one question at a time.
  2. Options: two or three designs, each with its cost, and a recommendation. The person chooses.
  3. Challenge: a fresh agent that did not write the design looks for reasons against it. The person sees what it
     found.
  4. Record: the design goes into the epic. Each work item goes into an issue that is ready to build, in the issue form
     that the contract of the repo names (the headings `issue.goal`, `issue.checks`, and `issue.out_of_scope`, or their
     defaults), with its "done" line as its title and its acceptance checks. The skill `tracker` does the tracker part;
     the architect names it and does not repeat its rules.
  5. Milestone: it composes the milestone with the person and names the work items that change the same code, so that
     they do not run side by side.
- The skill forces no file on a repo: a repo that keeps its design in the tracker and in its own documents keeps it
  there. The skill says so in one sentence.
- The person decides the design: the skill says that the architect asks, proposes, lets a fresh agent challenge the
  design, and records it, and that the choice is the person's.
- The documents that state it:
  - `docs/product.md`, the row of the Design phase: it names the skill `architect` of the practices, which a person
    starts, and its column "Included in Charter" says `Partly`, no longer `Roadmap`.
  - `docs/decisions.md`: a new row D22 in the group D (Lifecycle), after D21, dated 2026-12-30: the architect designs
    with the leader and the leader decides; Charter has its own architect; the reason names the official sources of the
    issue (Anthropic first, OpenAI agrees in direction, and the step of the challenge rests on Anthropic only).
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  version 0.5.27: a new skill asks nothing of an adopter, so the last digit rises (decision D20).
- A new test file `tests/test_architect.py`. No test of today pins the last row of the group D.
- The product test: no code of the product changes, and a skill is a text that a person starts in a session, not a
  command of `charter/bin`, so no scenario of `tests/product.py` shows the change. The product test runs as it is and
  passes; it gets no new scenario.

## Out of scope

- The review of a finished milestone by the architect: later, after the first use.
- The check of a change against the architecture: #146.
- The build and the merge: the factory does them from the issues.
- A change of the contract `charter.toml` (also its table `lifecycle.design`), of `AGENTS.md`, of `CLAUDE.md`, of a
  file under `intents/`, `.github/`, or `.claude/`: a run with no person does not change them.
- A change of the code of the scripts, and a new file that the architect writes into a repo.
- Eval cases of the skill: a case runs a model, and a run of an agent has no network.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The automatic checks run no model and call no code host.

## Automatic checks

1. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
2. The skill `architect` has the checks that each skill of the practices has: the function `check_skill` of
   `tests/test_skills.py` passes on it (its name, "Use when", "Do not use", under 40 lines).
   test: `tests/test_architect.py::Skill.test_size_and_description`
3. Only a person starts the skill: its front matter holds `disable-model-invocation: true`, and its text says that only
   a person starts it and that a run of an agent with no person present does not use it.
   test: `tests/test_architect.py::Skill.test_only_a_person_starts_the_skill`
4. The skill holds the five steps in their order, Interview, Options, Challenge, Record, Milestone, each with its core:
   one question at a time; two or three designs with a cost and a recommendation, and the person chooses; a fresh
   agent that did not write the design, and the person sees what it found; the epic, the issue form that the contract
   names, the "done" line, the acceptance checks, and the skill `tracker`; the work items that change the same code.
   It also holds the sentence that it forces no file on a repo.
   test: `tests/test_architect.py::Skill.test_the_five_steps_in_their_order`
5. Both manifests name one version, 0.5.27 or later; `docs/product.md` names the skill `architect` in the row of the
   Design phase, with `Partly`; `docs/decisions.md` holds the row D22 after D21, dated 2026-12-30.
   test: `tests/test_architect.py::Documents.test_the_version_and_the_documents`
6. The product test passes, as it is.
   command: `python3 tests/product.py`

## Manual checks

7. The leader designs one feature of a real repo with the architect and says what to change. who: the leader. Not
   automatic: only a use on a real feature, with a person who answers the interview and chooses, shows the value of a
   design dialogue, and a run of an agent has no person to interview.
