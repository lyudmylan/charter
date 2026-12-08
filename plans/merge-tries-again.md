# Plan: the step of the merge tries again (#221)

Intent: `intents/merge-tries-again.md`, checks 1 to 5 and the manual check 1.
The boundary closes the workflows to a run with no person, so a person builds this here.

## Steps

1. `.github/workflows/verdict.yml` and `charter/templates/verdict.yml`, the same text in both: the call of the
   merge becomes the condition of a loop with four tries and a wait of 20 seconds.
2. `docs/contract.md`: the part "The step of the merge".
3. Both manifests: 0.3.56.
4. `tests/product.py`: one step that reads the workflow of the repo that the setup step made.
5. One older helper follows the change: it gets a stand-in for `sleep`.

## Files

- `.github/workflows/verdict.yml`, `charter/templates/verdict.yml`
- `docs/contract.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_merge_tries_again.py`, `tests/product.py`, `tests/test_workflows.py`
- `intents/merge-tries-again.md`, `plans/merge-tries-again.md`

## Tests

`tests/test_merge_tries_again.py`: the classes `Step` and `Texts`. Each test cites the intent and the number of
its check. `Step` runs the script of the step with `bash -e`, with a stand-in for `gh` that refuses the first
calls and a stand-in for `sleep` that writes its seconds to a file.

`tests/product.py`: one step before the step on the second try of the reviewer of intents.

`tests/test_workflows.py`: the helper `run_merge` puts a stand-in for `sleep` on the path, so that the older
test of a refused merge does not wait one minute. No assertion changes: that test still expects a failed step
and a call with the commit. One sentence of its docstring names the four tries.

## Choices

- Four tries and 20 seconds: one minute in all. In the one case that we saw, the state was clean "some minutes
  later" at the latest, and the run before the merge took 17 seconds. One minute costs little time of a runner
  and covers a late state of a check. A longer block is another case, and a person decides it.
- A loop on each refusal, and not on one text of the code host. The text of a refusal is not a stable form, and
  each try names the commit, so a try that should not merge cannot merge.
- The wait is a plain `sleep 20` with no variable of the environment. A value that a repo can set is one more
  thing to keep right.
- No row in the decisions: the cases of a merge by the verdict do not change.
- `docs/product.md` does not change: it does not describe the steps of a workflow.
