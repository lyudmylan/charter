# Intent: the reviewer of the code checks each change against the architecture documents that the contract names, and a change that does not fit stops for a person

Work item: #333. Approval: the merge of the change request that carries this file and its code, by the leader, the
approver of the high tier of the schema, the scripts, the tests, and the skill. The issue named no intent when this file
was written; this change request adds the line `Intent:` to it, as a planned run does.

## Goal

The reviewer of the code checks each change against the architecture documents that the contract names, and a change
that does not fit stops for a person.

## In scope

- The reason, from the issue: this is the check of the architect role (#146), in its lean form. The leader decided on
  2026-12-30 that the check is a job of the reviewer of the code, not a new agent: the reviewer reads the change already.
- A new field of the contract, `documents.architecture`, kind `set`: the paths of the architecture documents of the
  repo, relative to the root of the code. It works in the contract of a repo and in the contract of a person, for a repo
  that Charter does not control. With no value, the check does not run and nothing changes for a repo of today.
  - The schema `charter/schema/contract.toml` holds the field with its note.
  - The contract checks, `charter_check.py all`, fail and name each path of the field that is absolute, that leaves the
    root of the code, that holds a space or a line break, or that is not a file under the root, as they do for
    `instructions.read`. A contract with no value passes as today.
  - The templates `charter/templates/charter.toml` and `charter/templates/person.toml` hold the field as a comment line
    with an example, `# architecture = ["docs/architecture.md"]`, so a new contract gets no value.
- The brief of the reviewer of the code names each architecture document of the field and says that the reviewer
  checks the change against them, as the skill says. With no value, the brief is the brief of today, word for word.
  - In a local run, `charter_local.py`: the brief of the review and the brief of the second read name each document
    under the clone, `/workspace/<path>`, from the contract of the person. The prototype mode does not change: its
    reviewer looks for cheating only.
  - On the code host: one new function of the scripts gives the line of the brief from a contract, and a new command,
    `charter_review.py architecture --contract <path>`, prints that line, or nothing with no value. The template
    `charter/templates/review-code.yml` calls it on the contract of the base branch, `$RUNNER_TEMP/base-charter.toml`,
    in a step of its own before the reviewer, so a change request that sets the field gets no check of it before its
    merge. The prompt of the first run and of the second read of the reviewer holds the output of that step. A Charter
    without the command gives an empty line, with the guard of `--help` that the other steps of the template use. The
    local run uses the same function, so the line has one copy.
- The skill `change-review`, `charter-practices/skills/change-review/SKILL.md`, holds the rule as one item of its
  checklist and its severity:
  - A change that does not fit an architecture document that the brief names: it breaks a rule, an invariant, or a
    boundary between parts that a named document states, or it adds a part that the documents do not hold.
  - A change that needs a change of the architecture that its work item does not name.
  - Such a finding is `high`, and it names the sentence of the document with its path.
  - A change that also changes the named document, as its work item asks, fits.
  - With no architecture document in the brief, the item is "no finding".
  - The skill stays under 40 lines, as the function `check_skill` of `tests/test_skills.py` asks: the rule goes into
    existing lines, not into new ones, where the line count needs it.
- A high finding keeps the loop of the reviewer of the code open, and at the end of the loop a person decides, by the
  rules of today; nothing new is built for the stop.
- The documents:
  - `docs/contract.md`: the row of `documents.architecture` in the table of the fields, and one paragraph in "The
    reviewer of the code" on the check, the base contract on the code host, and the contract of the person in a local
    run.
  - `docs/product.md`: one sentence in the row of the Test phase or of the reviewer of the code: the reviewer checks
    each change against the architecture documents that the contract names, and a change that does not fit is a high
    finding.
  - `docs/decisions.md`: a new row D23 in the group D (Lifecycle), after D22, dated 2026-12-30: the check of a change
    against the architecture is a job of the reviewer of the code, not a new agent, and it runs only when the contract
    names the documents; the reason names the official source of the issue ("Building effective agents" of Anthropic:
    add a part only when it improves the result).
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  version 0.5.28: a new field with no value asks nothing of an adopter, so the last digit rises (decision D20). The
  template `review-code.yml` changes, so a repo gets the step with its next move of Charter.
- A new test file `tests/test_architecture_review.py`.
- The product test: a new scenario, "the architecture documents of a local review", in `tests/product.py`. A copy of
  the folder of the person of the scenario "a local run" names `docs/architecture.md` of the clone in
  `documents.architecture`; `charter-local --review --issue 7` runs with the fake `gh` and the fake `docker`, and the
  brief in the logged command of the container names `/workspace/docs/architecture.md`. The scenario "the review of a
  local run" stays as it is and passes: with no value, its brief is the brief of today.

## Out of scope

- The mark `Tier: high` on a work item at the plan (#146).
- The review of a finished milestone by the architect.
- A check of the architecture by a program with no model.
- A value of the field in the contract `charter.toml` of this repo, and the copy `.github/workflows/review-code.yml` of
  this repo: a run with no person does not change them. A person sets the field and moves the workflow of this repo
  later, in a change request of their own.
- A change of `AGENTS.md`, of `CLAUDE.md`, of a file under `intents/`, `.github/`, or `.claude/`.
- A change of the prototype mode of a local run, and of the reviewer of intents.
- A new rule of the verdict: the high finding works through the loop and the shadow period of today
  (`review.code_blocks`).
- Eval cases of the skill: a case runs a model, and a run of an agent has no network.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The automatic checks run no model and call no code host.

## Automatic checks

1. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
2. The schema holds the field `documents.architecture` of kind `set`; a contract that names an existing document
   passes the contract checks; a path that is missing, absolute, leaves the root, or holds a space fails them and is
   named; a contract with no value passes as today.
   test: `tests/test_architecture_review.py::Contract.test_the_field_and_its_check`
3. In a local run, with the field set to two documents, the brief of the review and the brief of the second read name
   `/workspace/<path>` of each of them and say that the reviewer checks the change against them; with no value, both
   briefs equal the brief of today, word for word; the brief of the prototype mode does not change.
   test: `tests/test_architecture_review.py::Brief.test_the_brief_of_a_local_review_names_each_document`
4. On the code host, `charter_review.py architecture --contract <path>` prints one line that names each document of the
   field, and prints nothing with no value; the template `review-code.yml` calls it on `$RUNNER_TEMP/base-charter.toml`
   in a step before the reviewer, with the guard of `--help`, and the prompt of the first run and of the second read
   holds the output of that step; the local run and the command use one function for the line.
   test: `tests/test_architecture_review.py::Brief.test_the_workflow_takes_the_documents_from_the_base_contract`
5. The skill `change-review` holds the checklist item of the architecture, the two cases that do not fit (a rule, an
   invariant, or a boundary between parts that a named document states; a part that the documents do not hold), the
   change of the architecture that its work item does not name, the severity `high`, the sentence of the document with
   its path, the fit of a change that also changes the named document as its work item asks, and "no finding" with no
   document in the brief; the skill still passes `check_skill`, and the test of the checklist of the skill,
   `ChangeReviewSkill`, passes.
   test: `tests/test_architecture_review.py::Skill.test_the_rule_and_its_severity`
   test: `tests/test_skills.py::ChangeReviewSkill.test_size_and_description`
   test: `tests/test_skills.py::ChangeReviewSkill.test_the_skill_holds_the_checklist_and_the_form`
6. Both manifests name one version, 0.5.28 or later; `docs/contract.md` names `documents.architecture` in the table of
   the fields; `docs/product.md` names the check of the architecture documents; `docs/decisions.md` holds the row D23
   after D22, dated 2026-12-30; both templates of a contract hold the field as a comment line only.
   test: `tests/test_architecture_review.py::Documents.test_the_version_and_the_documents`
7. The product test passes, with the new scenario "the architecture documents of a local review", and the scenario
   "the review of a local run" as it is.
   command: `python3 tests/product.py`

## Manual checks

8. In the test repo, with the field set, one change that breaks a sentence of a named document gets a high finding that
   names that sentence and its path, and one change that fits gets none; once on the code host and once in a local run.
   who: the leader. Not automatic: only a run of a model shows the judgment of the reviewer, and a run of an agent has
   no network and no code host.
