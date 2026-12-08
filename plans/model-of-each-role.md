# Plan: each role of the factory runs on a model that the contract names (#225)

Intent: `intents/model-of-each-role.md`, checks 1 to 10 and the manual check 1.
The boundary closes the workflows, the scripts, and the schema to a run with no person, so a person builds this here.

## Steps

1. `charter/schema/contract.toml`: four fields of the kind `text` under `models.`, each with a note that names
   the role and the default.
2. `charter/scripts/charter_check.py`: the fields of a model and the pattern of a model name, as constants. The
   validation of a contract refuses another value with the line of a bad value, which names the field.
3. `charter/scripts/charter_gate.py`: the constant `DEFAULT_MODELS` and the command `model`, with `--role` and
   `--repo-only`. The wrapper `charter/bin/charter-gate` needs no change.
4. `.github/workflows/run.yml` and `charter/templates/run.yml`: the step that writes the settings gets the id
   `settings` and writes the outputs `planner_model` and `developer_model` before it removes the clone of the
   source. The steps "Run the planner" and "Run the planner again" get `MODEL` from the planner model, and the
   step "Run the agent" from the developer model. Each call is `claude -p ${MODEL:+--model "$MODEL"} --settings ...`.
5. `.github/workflows/review-code.yml` and its template: the step of the tier reads the model of the reviewer of
   the code and writes the output `model`. `.github/workflows/review-intents.yml` and its template: a new step
   "Read the model of the reviewer" writes the base contract and reads the model of the reviewer of intents.
   The first line of `claude_args` of each run is the output `model`.
6. `.github/workflows/review-intents.yml`: the step that takes the scripts of the base branch takes
   `charter/schema` too. The command reads the contract with the schema, and the archive held only the scripts.
   The template fetches the whole of Charter, so it does not change.
7. `charter/scripts/charter_run.py`: the function `models` reads the keys of `modelUsage`, and `outcome` adds
   the line `Models:` after the line of the cost.
8. `docs/contract.md`: the four fields in the table, one paragraph in "The run", one in "The reviewer of the
   code". `docs/product.md`: one sentence in the row of the Build phase. `docs/decisions.md`: the row E30.
9. Both manifests: 0.3.58.
10. `tests/product.py`: two steps after the step "the merge tries again, the workflow of a new repo".

## Files

- `charter/schema/contract.toml`, `charter/scripts/charter_check.py`, `charter/scripts/charter_gate.py`,
  `charter/scripts/charter_run.py`
- `.github/workflows/run.yml`, `charter/templates/run.yml`, `.github/workflows/review-code.yml`,
  `charter/templates/review-code.yml`, `.github/workflows/review-intents.yml`, `charter/templates/review-intents.yml`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_model_of_each_role.py`, `tests/product.py`, `tests/test_milestone.py`, `tests/test_planner.py`,
  `tests/test_second_try.py`, `tests/test_review.py`, `tests/test_unread_files.py`, `tests/test_workflows.py`
- `intents/model-of-each-role.md`, `plans/model-of-each-role.md`

## Tests

`tests/test_model_of_each_role.py`: the classes `Command`, `Contract`, `Run`, `Reviewers`, `Comment`, and
`Texts`. Each test cites the intent and the number of its check. The steps of the workflows run with `bash -e`.
A stand-in for `git` makes the clone of the organization source a copy of a local repo. A stand-in for the gate
refuses the command `model` as an older Charter does and runs each other command. A stand-in for `claude` writes
its arguments.

`tests/product.py`: two steps after the step "the merge tries again, the workflow of a new repo".

Older tests that pin a changed text. No assertion becomes weaker:

- `tests/test_planner.py::Workflow.test_the_planner_runs_first_in_a_planned_run` and
  `tests/test_second_try.py::Workflow.test_the_planner_works_a_second_time_after_a_fault_of_form`: the list of
  the names of the `env:` of the step of the planner becomes the whole `env:`, the token and the planner model.
  Check 5 asks for it.
- `tests/test_unread_files.py::Workflow.test_the_limit_of_the_turns_and_the_post_step` and
  `tests/test_workflows.py::CodeReviewer.test_the_depth_comes_from_the_base_contract`: the outputs of the step of
  the tier hold one more line, `model=--model claude-sonnet-5-5`. Check 6 asks for it.
- `tests/test_review.py::TheWorkflow.test_the_scripts_of_the_base_branch` and
  `test_code_answers_before_the_reviewer_and_runs_no_code_of_the_change`: the archive of the base branch takes
  `charter/schema` too; the base of the test repo holds a schema, and the test reads that the schema of the base
  arrived. Check 6 asks for it.
- `tests/test_milestone.py`: the window of the last rows of group E goes from 15 to 16, for the row E30. Check 9
  asks for it.

## Choices

- The output of the step of a reviewer holds the whole flag, `--model <name>`, or no text. The first line of
  `claude_args` is that output in both runs, so the two runs keep equal flags with and without a model. A
  folded line with no text leaves one blank, and the action reads the flags as words.
- The run workflow reads the two models in the step that writes the settings: that step already reads the
  contract with its organization source, and it runs in a first run and in each answer. The outputs reach the
  steps of the agents through `env`, and each call adds `--model` only when the value is not empty.
- A reviewer reads the contract of the base branch with `--repo-only`: the run has no access to the
  organization source. A value that only the organization source sets is not read there, as for the tier.
- The value check lives in the contract check, for these four fields only. The pattern leaves out a space, a
  quote, and a leading `-`, so the value cannot become a second flag of a command line. An alias such as `opus`
  fits the pattern; the documents ask for a full name, and the defaults are full names.
- A step that reads a model and gets the code 2 prints the line of the command and fails. The command prints
  the line on its standard output, so the step echoes it, as the step of the source does. The step of the tier
  of `review-code` gets the same echo: it reads the same contract first, and with no echo its failure left an
  empty log.
- The line `Models:` comes only when an agent file holds `modelUsage`, so the comment of an older Claude Code
  and the block of the run do not change.
- No change of the contract of this repo: it names no model and gets the defaults.
