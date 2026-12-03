# Plan: a change request of a run does not stay not ready for the gate of the documents (#205)

Intent: `intents/answer-to-the-gate-of-the-documents.md`, checks 1 to 6 and the manual check 1.
The boundary closes the scripts and the workflows to a run with no person, so a person builds this here.

## Steps

1. `charter_gate.py`: the decision on an answer holds the line `documents`; the fault counts as a point of the
   answer on the small points.
2. `charter_run.py`: the flag `--documents` of the command `brief` and the paragraph of the fault; the form
   `No document change:` of an answer line; the command `body` puts the line into the text.
3. `.github/workflows/run.yml` and `charter/templates/run.yml`: the output of the job of the decision, and the
   flag in the step of the brief of the developer.
4. `docs/contract.md`: one more item in the steps of an answer. `docs/decisions.md`: the row E26.
   `docs/product.md`: the rule in one sentence, and the stale sentence on a dropped finding.
5. Both manifests: 0.3.48.
6. `tests/product.py`: the scenario "the gate of the documents".

## Files

- `charter/scripts/charter_gate.py`, `charter/scripts/charter_run.py`
- `.github/workflows/run.yml`, `charter/templates/run.yml`
- `docs/contract.md`, `docs/decisions.md`, `docs/product.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_answer_to_the_gate_of_the_documents.py`, `tests/product.py`
- `tests/test_answer.py`, `tests/test_small_points.py`: the facts of their change request hold a reason, so
  that their decisions hold no fault of the documents, and their lines hold the new output; one test of the
  text holds the new line. `tests/test_milestone.py`: the count of the rows of the group E.
- `intents/answer-to-the-gate-of-the-documents.md`, `plans/answer-to-the-gate-of-the-documents.md`

## Tests

`tests/test_answer_to_the_gate_of_the_documents.py`: the classes `Decision`, `Brief`, `Text`, `Workflow`, and
`Texts`. Each test cites the intent and the number of its check. `Decision` runs the command `answer` on facts
files, `Brief` and `Text` run the commands `brief` and `body`, and `Workflow` reads the two workflow files.

`tests/product.py`: the scenario "the gate of the documents" runs the commands `answer`, `brief`, `body`, and
`verdict` of the plugin on the facts of a run with the fault, and then with the line of the reason.

## Choices

- The decision gives the fault, as it gives the kind of the answer. It reads the facts and the contract of the
  head commit; the record comment can be of an earlier commit.
- The brief names the fault only when it is there. A brief that always names the gate would give each answer
  one more thing to read.
- The line goes into the text with the words that name the agent, as a dropped finding does. A person who
  reads the text sees who gave the reason.
- No new answer of its own: the fault is a point of the answer on the small points, with its limit of one
  time. A loop on a gate has no end when the agent cannot answer it.
- The first run is not changed. Its brief already asks for the line, and a second turn of the developer
  would cost a run of an agent for each first run that forgets it.
