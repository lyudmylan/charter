# Intent: each role of the factory runs on a model that the contract names

Work item: #225. Approval: the leader decided on 2026-12-08 that each role of the factory runs on a model that
the contract can name, with these defaults. The planner and the developer run on `claude-opus-5-5`, and the
reviewer of intents and the reviewer of the code on `claude-sonnet-5-5`. No role uses Fable by default. The
change request that adds this file is merged under her rule for the change requests of this milestone.

## Goal

Each of the four agent roles of the factory runs on a model that the contract can name: the planner, the
developer, the reviewer of intents, and the reviewer of the code. Without a value, Charter gives Opus for the
planner and the developer and Sonnet for the two reviewers. The comment of a run names the models that it used.

## Why

The factory named no model. The reviewers ran on the default model of the action, and the developer on the
default model of Claude Code. The record of a run named no model. The leader could not choose a model for a
role while her limit of the top model was near its end.

## In scope

- Four fields of the contract, `models.planner`, `models.developer`, `models.intent_reviewer`, and
  `models.code_reviewer`, of the kind `text`. The note of each field names its role and its default.
- The contract check refuses a value that is not a full model name of Claude Code: one pattern,
  `^[a-z0-9][a-z0-9.-]*(\[1m\])?$`. Its line names the field and not the value.
- The command `charter-gate model --role <role> --contract C [--repo-only]` prints one line: the value of the
  contract, else the default of Charter. One constant of the script holds the four defaults. A value that the
  check refuses ends the command with the code 2.
- The workflow `run` reads the model of the planner and of the developer in the step that writes the settings,
  with the organization source. Each call of `claude -p` passes the model of its role. The developer model goes
  to the agent that builds and to each answer. A fetched Charter without the command passes no model, and the
  log says so in one line.
- The workflows `review-intents` and `review-code` read the model of their reviewer from the contract of the
  base branch with `--repo-only`, so that a change request cannot pick the model of its own reviewer. Both runs
  of each reviewer get the same flags, with the model first. A fetched Charter without the command passes no
  model.
- The comment of a run holds one line `Models: <name>, <name>`, from `modelUsage` of each agent, when Claude
  Code reports it.
- The templates of the three workflows hold the same steps, so the setup step and the update of a repo write
  them.
- `docs/contract.md`, `docs/product.md`, and the row E30 of `docs/decisions.md` say the rule. Both manifests
  name the version 0.3.58.
- The product test shows the default of the developer in a new repo, and the model in its workflow `run`.
- A person made this change: the boundary closes the workflows, the scripts, and the schema to a run with no
  person.

## Out of scope

- A fallback model at a usage limit.
- The effort of a role.
- A change of the contract of this repo.
- A model for each tier.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The command prints the model of each role: the default of Charter, a value of the repo contract, and a value
   of the organization source. With `--repo-only` it reads the repo contract alone. A value that is no model
   name ends the command with the code 2 and one line that names the field and not the value.
   test: `tests/test_model_of_each_role.py::Command.test_the_model_of_each_role`
   test: `tests/test_model_of_each_role.py::Command.test_a_value_that_is_no_model_name`
2. The contract check refuses a value of a field of a model that is no full model name, also a list, and names
   the field. A full model name passes, also with `[1m]`.
   test: `tests/test_model_of_each_role.py::Contract.test_the_contract_check_refuses_a_bad_value`
3. The note of each field in the schema names the default of the one constant of the gate. The defaults are
   Opus for the planner and the developer and Sonnet for the two reviewers, and no default is Fable.
   test: `tests/test_model_of_each_role.py::Contract.test_the_schema_and_the_defaults_agree`
4. The step that writes the settings of a run writes the model of the planner and of the developer as outputs,
   from the contract with its organization source, and the clone of the source is gone at its end. A Charter
   without the command writes empty outputs and one line.
   test: `tests/test_model_of_each_role.py::Run.test_the_settings_step_writes_the_models`
5. Each call of `claude -p` passes the model of its step: the two runs of the planner the model of the planner,
   and the run of the agent the model of the developer. An empty model passes no `--model`. The steps are the
   same in the workflow and in its template.
   test: `tests/test_model_of_each_role.py::Run.test_each_call_of_an_agent_takes_its_model`
6. The step of each reviewer workflow reads the model of its role from the contract of the base branch and
   writes the whole flag. A model in the contract of the change request does not change it. A Charter without
   the command gives an empty output and one line. A value that is no model name fails the step, and the log
   names the field and not the value. The step is the same in the workflow and in its template.
   test: `tests/test_model_of_each_role.py::Reviewers.test_the_model_comes_from_the_base_contract`
7. The first line of the flags of both runs of each reviewer is the output of that step, and the two runs keep
   equal flags. With an empty output the flags hold no `--model`.
   test: `tests/test_model_of_each_role.py::Reviewers.test_each_run_of_a_reviewer_takes_the_model`
8. The comment of a run holds one line `Models:` with the models of each agent, each one time, in sorted
   order. With no `modelUsage` there is no such line, and the other lines and the block of the run do not change.
   test: `tests/test_model_of_each_role.py::Comment.test_the_comment_names_the_models`
9. The contract document, the product document, and the row E30 of the decisions say the rule, and both
   manifests name one version, 0.3.58 or later.
   test: `tests/test_model_of_each_role.py::Texts.test_the_documents_and_the_version`
10. The product test: in a new repo, the command `charter-gate model --role developer` prints `claude-opus-5-5`,
    and the workflow `run` that the command `charter-setup` of the plugin wrote passes the model to the agent,
    in the steps "the model of the developer, a new repo" and "the model of the developer, the workflow of a new
    repo".
    command: `python3 tests/product.py`

## Manual checks

1. The author reads the first run of each role on the code host after an adopter moves to this version: the line
   `Models:` of the comment of a run and the `modelUsage` of the log of each reviewer name the models of the
   contract, or the defaults. It is not automatic: the run of a model is a fact of the code host, and no test of
   this repo starts one.
