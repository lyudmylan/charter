# Intent: the workflow files, the rule text for agents, and the contract of this repo hold no small points

Work item: #334, the part for a person of the epic #331, after the part on the reviewers (#337) and the part on the
verdict (#338). Approval: the merge of the change request that carries this file and its change, by the leader. A run
of an agent cannot change these files, so a person makes the change, and the merge approves the intent and the change
together. This change request adds the line `Intent:` to the issue.

## Goal

The workflow files, the rule text for agents, and the contract of this repo hold no small points: no step, no line,
and no sentence of the answer on the small points or of the move of points to the issue of the small points remains,
and the rule text says what happens to a finding below the threshold today.

## In scope

- `.github/workflows/run.yml` and its template `charter/templates/run.yml`. Since the version 0.5.30 the decision on an
  answer, `answer_of` of `charter/scripts/charter_gate.py`, prints `small=false` on each start (decision E42), so no
  decision reaches a step or a branch of a step that needs `small=true`. These parts go away:
  - the output `small` of the job `decide`;
  - the step "Move the small points to their issue", which ran only with `needs.decide.outputs.small == 'true'`;
  - the environment line `SMALL` and the flag `--small` of the steps "Write the brief of the planner", "Write the
    brief", and "Publish the answer on the change request";
  - the environment lines `SMALL` and `MOVED` and the flag `--small` of the step "Write the outcome on the issue";
  - the comments on the answer on the small points: the paragraph at the head of the file, and the sentences of the
    steps above.
  The parts that the answer to the findings and the answer of the documents need stay: the output `documents`, the
  environment line `DOCUMENTS`, and the flag `--documents` of the brief. The head of the file says in one sentence
  when the answer of the documents starts.
- `AGENTS.md` and its template `charter/templates/AGENTS.md`, part "Review and limits": the sentence that starts
  "After the loop, each small point" goes away. One sentence takes its place: a finding below the threshold blocks
  nothing; the author corrects it in the same answer when the correction is small, or drops it with a reason; no later
  answer and no issue takes it. It ends with the identifier `[review.threshold]`. The sentence before it says that a
  reviewer writes no note, in the place of "each other thing is a note".
- `charter.toml`: the comment of the table `[run]` names the answer on the small points; that part of the comment goes
  away. The contract holds no line of the field `review.small_points`. Nothing else in it changes, and it gets no
  field `documents.architecture`.
- The move of the workflow `review-code` of this repo, the one point of the issue #341: `.github/workflows/review-code.yml`
  gets the step "Name the architecture documents to the reviewer" and its line in the two prompts, from
  `charter/templates/review-code.yml`. The temporary exemption of `tests/test_workflows.py` for this difference goes
  away, so that test compares the whole template. With no `documents.architecture` in `charter.toml` the step writes
  an empty line, and the prompts of the reviewer do not change.
- The tests that pin the removed lines or the old sentences follow, each to a check of this intent:
  `tests/test_small_points.py`, `tests/test_run.py`, `tests/test_run_calls_the_commands.py`, `tests/test_answer.py`,
  `tests/test_answer_to_the_gate_of_the_documents.py`, `tests/test_person_points_stop_the_factory.py`, and
  `tests/test_workflows.py`. A new test file `tests/test_no_small_points_for_a_person.py`.
- `docs/contract.md`: the sentences on the steps and the flags of the small points of the workflow `run` say that
  since the version 0.5.32 the workflow holds none of them and that no workflow file calls the commands of the small
  points.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  version 0.5.32. An adopter does nothing by hand: a workflow `run` of an older template reaches no step of the small
  points either, because the decision prints `small=false`, so the last digit rises (decision D20).

## Out of scope

- The commands `--small`, `moved`, and `small` of `charter/scripts/charter_run.py` and
  `charter/scripts/charter_milestone.py`, the brief `SMALL_BRIEF`, and the issue of the small points of a milestone:
  the issue #335.
- The round for the small points of a local run and the field `review.small_points` of the schema and of the
  templates of a contract: the issue #336.
- The other workflow files and their templates: they hold no part of the small points.
- `docs/product.md`: it already says that a change request below the threshold is ready with no further answer, and
  it names no step of a workflow of the small points.
- A row of `docs/decisions.md`: the change carries out the decisions E42 and B39 and makes no new choice of the
  architecture.
- The open issues of the small points of earlier milestones: the leader decides each.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The automatic checks run no model and call no code host.

## Automatic checks

1. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
2. In the workflow `run` and in its template, the job `decide` gives no output `small`, no step holds `SMALL`,
   `MOVED`, `--small`, or a comment on small points, and no step moves the points or calls `moved` or `small`; the brief
   steps and the step of the publishing of an answer give the brief of an answer and a text with no line `Small
   points:`; the flag `--documents` stays.
   test: `tests/test_small_points.py::Workflow.test_the_answer_on_the_small_points`
   test: `tests/test_answer.py::Workflow.test_a_report_on_a_branch_of_a_run_and_a_person_start_the_decision`
   test: `tests/test_answer_to_the_gate_of_the_documents.py::Workflow.test_the_workflow_gives_the_fault_to_the_brief`
   test: `tests/test_run.py::Workflow.test_the_gate_stands_before_the_publishing`
   test: `tests/test_run_calls_the_commands.py::Steps.test_each_step_calls_its_command`
3. `AGENTS.md` and its template hold the sentence that a finding below the threshold blocks nothing, ending with
   `[review.threshold]`, a field of the schema, and the sentence that a reviewer writes no note; they hold no sentence
   on small points, on notes, or on the issue of the small points.
   test: `tests/test_no_small_points_for_a_person.py::Texts.test_the_rule_text_for_agents`
   test: `tests/test_person_points_stop_the_factory.py::Points.test_the_repository_instructions`
4. `charter.toml` names no small point, in a field or in a comment, and names no `documents.architecture`.
   test: `tests/test_no_small_points_for_a_person.py::Contract.test_the_contract_of_this_repo_names_no_small_points`
5. The workflow `review-code` of this repo holds the step of the architecture documents and its line in the two
   prompts; it differs from the template only in the three ways of before; with the contract of this repo the step
   writes an empty line.
   test: `tests/test_no_small_points_for_a_person.py::Workflow.test_the_review_of_the_code_of_this_repo_holds_the_step_of_the_architecture_documents`
   test: `tests/test_workflows.py::CodeReviewer.test_the_workflow_of_this_repo_follows_the_template`
6. `docs/contract.md` says that since the version 0.5.32 the workflow `run` holds no step, output, or flag of the
   small points and that no workflow file calls their commands; both manifests name one version, 0.5.32 or later.
   test: `tests/test_no_small_points_for_a_person.py::Documents.test_the_documents_and_the_version`
7. The product test passes with the changed workflow files.
   command: `python3 tests/product.py`

## Manual checks

8. The leader reads the diff of the workflow files, of the rule text for agents, and of the contract, and merges.
   who: the leader. Not automatic: a person approves each change of a workflow file and of a contract.
