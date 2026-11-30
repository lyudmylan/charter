# Plan: a run stops before the agent works when the secret of the run has no value (#177)

Intent: `intents/secret-before-the-agent.md`, checks 1 to 5.
The intent, the plan, and the code reach the leader together.

## Steps

1. The step "Read the issue and decide whether it is ready" of the workflow `run`, in this repo and in the
   template: one more variable, `RUN_TOKEN_SET`, and the check as the first command after the folder of the
   run.
2. `docs/contract.md`, step 10 of the run, and `docs/decisions.md`, the row on the token of a person.
3. Both manifests: 0.3.34.

## Files

- `.github/workflows/run.yml`, `charter/templates/run.yml`
- `docs/contract.md`, `docs/decisions.md`
- `tests/test_secret_before_the_agent.py`, and `tests/test_run.py`: the count of the places that name the
  secret
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/secret-before-the-agent.md`, `plans/secret-before-the-agent.md`

## Tests

`tests/test_secret_before_the_agent.py`: the classes `Ready`, `Outcome`, `Texts`. Each test cites the intent
and the number of its check. A test of a step runs its shell with `bash -e` and a stand-in for `gh`, as
`tests/test_run.py` does. No test calls the code host, and no test runs an agent.

## Choices

- The step gets `true` or `false` from an expression of the code host, and not the secret. The token of a
  person stays in the two steps that publish.
- The check stands in the step that reads the issue, and not in a step of its own: that step already
  writes the file of the reason, and each later step starts only after it passed.
- The two steps that publish keep their check. A step that holds a token checks it itself.
- No script changes. The check is one comparison of the shell.
