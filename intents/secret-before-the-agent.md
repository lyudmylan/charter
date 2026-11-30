# Intent: a run stops before the agent works when the secret of the run has no value

Work item: #177. Approval: a person merges the change request that adds this file.

## Goal

A run whose secret has no value cannot publish its result. It stops before an agent works, so that no work
of a model is lost.

## In scope

- The step of the workflow `run` that reads the issue also reads whether the secret `CHARTER_RUN_TOKEN` has
  a value. With no value, or with no such secret, the step stops before it calls the code host, with the
  reason `the secret CHARTER_RUN_TOKEN has no value, so no agent starts and nothing is published`.
- The step gets the answer to the question whether the secret has a value, and not the value.
- No planner and no agent starts after that stop. This holds for a run of a work item and for a run that
  answers the findings of the reviewers: both use this step.
- The last step of the run writes the outcome `blocked` with that reason, as for each other reason: on the
  issue for a run of a work item, and on the change request for an answer.
- The two steps that publish keep their own check of the token.
- The change is in the workflow of this repo and in the template.
- `docs/contract.md` names the check in the steps of the run. `docs/decisions.md`, in the row on the token
  of a person, says what the step gets.
- Both manifests: 0.3.34.

## Out of scope

- A check that the token of the secret has the permissions that a run needs.
- A saved copy of the result of a run that fails at a step that publishes.
- A scenario of the product test: the change moves no command of `charter/bin`; the tests below run the
  steps of the workflow.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The step that reads the issue, run with the answer `false`, with an empty answer, and with no answer,
   ends with the exit code 1, prints the reason, writes it to the file of the reason, and calls the code
   host zero times. With the answer `true` it goes on to the read of the issue.
   test: `tests/test_secret_before_the_agent.py::Ready.test_no_value_stops_the_step`
2. In this workflow and in the template: the step gets the answer to the question, and no variable of it
   holds the value of the secret. The step stands before the planner and the agent. Each step between it
   and the last step starts only after a step that passed. Each step that publishes holds its own check of
   the token.
   test: `tests/test_secret_before_the_agent.py::Ready.test_the_step_gets_the_answer_and_no_agent_starts_after_it`
3. After that stop, the last step writes one comment with the outcome `blocked` and the reason: on the
   issue for a run of a work item, and on the change request, with the answered commit, for an answer.
   test: `tests/test_secret_before_the_agent.py::Outcome.test_the_reason_goes_on_the_issue_or_on_the_change_request`
4. `docs/contract.md` and `docs/decisions.md` hold their sentences, and both manifests name the version
   0.3.34 or a later one.
   test: `tests/test_secret_before_the_agent.py::Texts.test_the_documents_and_the_version`

## Manual checks

5. On the code host, in a repo whose secret `CHARTER_RUN_TOKEN` has no value: a run ends in the step that
   reads the issue, and the issue gets the outcome `blocked` with the reason.
   who: the leader, from the log of the run and the comment on the issue, at the next repo that starts its
   first run with no secret. Not automatic: only the code host answers the question on a secret.
