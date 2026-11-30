# Plan: the verdict asks the code host again after a server error (#137)

Intent: `intents/verdict-asks-again.md`, checks 1 to 5.
A run of an agent built the part of the script and stopped at the workflow files, which the boundary closes
to it. A person builds the whole work item here, from the steps that the agent wrote in its reason.

## Steps

1. `charter/scripts/charter_facts_github.py`: the reader asks again after a server error, three tries with a
   pause; the message of the last try; a write is tried one time.
2. `.github/workflows/verdict.yml` and `charter/templates/verdict.yml`: the step that collects the facts
   keeps the message in `collect.txt` and its exit code; the step that publishes the check reads that file
   when there is no verdict.
3. `docs/contract.md`: the row of the workflow `verdict`.
4. Both manifests: 0.3.38.

## Files

- `charter/scripts/charter_facts_github.py`
- `.github/workflows/verdict.yml`, `charter/templates/verdict.yml`
- `docs/contract.md`
- `tests/test_verdict_asks_again.py`
- `tests/test_product.py`, `tests/test_workflows.py`: three lines that hold the layout of the flags of the
  step that collects the facts
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `intents/verdict-asks-again.md`, `plans/verdict-asks-again.md`

## Tests

`tests/test_verdict_asks_again.py`: the classes `Retry`, `Workflow`, `Texts`. Each test cites the intent and
the number of its check. `Retry` puts a stand-in in the place of the request of the standard library and of
the pause, so no test calls the code host and no test waits. `Workflow` runs the two steps with `bash -e`,
with a stand-in for `python3` and for `gh`, as `tests/test_setup.py` does for the step that publishes the check.

## Choices

- Three tries and two seconds: a short error of some seconds passes, and a longer one ends the run in about
  four seconds for each read. An error of some minutes, as on 2026-11-25, still ends as "cannot run"; then
  the check says what happened, and a start of the workflow by hand or a later run gives the verdict.
- The check stays a failure after three failed tries. A neutral check would let a rule of the main branch
  pass with no verdict.
- A write is not tried again. The code host can answer a server error after it wrote, and a second try of
  the record or of an issue would write two times.
- The step that collects the facts removes `collect.txt` when the collector passed, so the step that
  publishes the check never takes the line "facts written" for a message.
- The title is at most 200 characters, because the message holds an address.
