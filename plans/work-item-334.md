# Plan: the workflow files, the rule text for agents, and the contract of this repo hold no small points (#334)

Intent: `intents/work-item-334.md`, checks 1 to 7; check 8 is manual, by the leader.

## What the decision still gives

`answer_of` of `charter/scripts/charter_gate.py` sets `small` to `"false"` for each start, and `cmd_answer` prints it.
No other code sets it. So the condition `needs.decide.outputs.small == 'true'` of the step that moves the points never
holds, and each branch `if [ "${SMALL:-}" = "true" ]` of a step never runs. `documents` is the result of
`documents_fault` and stays.

## Steps

1. `.github/workflows/run.yml` and `charter/templates/run.yml`, the same change in both:
   - the head comment: the paragraph on the answer on the small points goes; one sentence on the answer of the
     documents takes its place;
   - "Write the brief of the planner": the sentence of the comment on the small points, the line `SMALL`, and the
     list `KIND` with `--small` go;
   - "Write the brief": the line `SMALL` and the line that adds `--small` go; `KIND=()` and `--documents` stay;
   - "Publish the answer on the change request": the sentence of the comment on the line `Small points:`, the line
     `SMALL`, and the list `KIND` go;
   - the step "Move the small points to their issue" and its comment go;
   - "Write the outcome on the issue": the sentence of the comment on the line `Small points:`, the lines `SMALL` and
     `MOVED`, and the line that adds `--small` go;
   - the job `decide`: the output `small` goes.
2. `AGENTS.md` and `charter/templates/AGENTS.md`: the sentence of the small points goes, and the new sentence with
   `[review.threshold]` takes its place; "and each other thing is a note" becomes "A reviewer writes no note."
3. `charter.toml`: the comment of `[run]` loses "and the answer on the small points".
4. `.github/workflows/review-code.yml`: the step "Name the architecture documents to the reviewer" after the step of
   the model, and the line `${{ steps.architecture.outputs.line }}` after the line of the tier in the two prompts,
   as in the template. `tests/test_workflows.py`: the exemption block for this difference goes.
5. `docs/contract.md`: the commands of an answer lose `[--small]`; the part "A change request below the threshold"
   and the part "The commands of the small points", items 4 and 5, say that since 0.5.32 the workflow holds no step,
   output, or flag of the small points.
6. Both manifests: version 0.5.32.

## Files

- `.github/workflows/run.yml`, `charter/templates/run.yml`, `.github/workflows/review-code.yml`
- `AGENTS.md`, `charter/templates/AGENTS.md`, `charter.toml`
- `docs/contract.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_no_small_points_for_a_person.py` (new), `tests/test_small_points.py`, `tests/test_run.py`,
  `tests/test_run_calls_the_commands.py`, `tests/test_answer.py`, `tests/test_answer_to_the_gate_of_the_documents.py`,
  `tests/test_person_points_stop_the_factory.py`, `tests/test_workflows.py`
- `intents/work-item-334.md`, `plans/work-item-334.md`

## Tests

- New `tests/test_no_small_points_for_a_person.py`: `Texts.test_the_rule_text_for_agents` (check 3),
  `Contract.test_the_contract_of_this_repo_names_no_small_points` (check 4),
  `Workflow.test_the_review_of_the_code_of_this_repo_holds_the_step_of_the_architecture_documents` (check 5),
  `Documents.test_the_documents_and_the_version` (check 6).
- Changed, each test keeps its name:
  - `tests/test_small_points.py`: `Workflow.test_the_answer_on_the_small_points` checks that no part of the small
    points remains and runs the brief and publishing steps with no line `Small points:`; the test of the move goes
    (check 2). `Texts.test_the_skill_the_documents_and_the_version` finds the new sentence of `AGENTS.md` (check 3).
  - `tests/test_answer.py::Workflow.test_a_report_on_a_branch_of_a_run_and_a_person_start_the_decision`: no output
    `small` (check 2).
  - `tests/test_answer_to_the_gate_of_the_documents.py::Workflow.test_the_workflow_gives_the_fault_to_the_brief`: the
    list of the flags starts empty and the file holds no `--small` (check 2).
  - `tests/test_run.py` (the order of the steps, the steps with a token, the steps after the agent) and
    `tests/test_run_calls_the_commands.py`: no step "Move the small points to their issue" (check 2).
  - `tests/test_person_points_stop_the_factory.py::Points.test_the_repository_instructions`: the new sentence, no
    `Left on the intent:` (check 3).
  - `tests/test_workflows.py::CodeReviewer.test_the_workflow_of_this_repo_follows_the_template`: no exemption
    (check 5).
