# Plan: a person starts one more answer of a local run, also at the limit of rounds and after a finding for a person (#280)

Intent: `intents/work-item-280.md`, checks 1 to 11.

## Steps

1. `charter/scripts/charter_local.py`:
   - Two new options of the parser: `--by {factory,person}` (no value given means `factory`) and `--word TEXT`. The
     parser refuses `--by` without `--answer`, `--word` without `--by person`, an empty `--word`, a `--word` with a
     line break, and a `--word` longer than 500 characters (`WORD_LIMIT`), before anything starts.
   - `answer(contract, root, number, skill, by_person=False, word=None)`: the first decision of the loop is
     `cg.answer_of(facts, effective, by_person)`; each later decision passes `False`. For a decision that starts an
     answer by a person, the line `decision: <reason>` ends with ` (started by a person)` (`BY_PERSON_MARK`).
   - A decision that starts no answer with the reason `answer_limit` and `cg.small_points_at_limit(facts, effective)`
     not None: the program prints its own reason, the new message `small_at_limit`, in the line `decision:` and in
     the line `for the person:`, and ends with the exit code 0. Each other decision keeps `exit_of`.
   - `answer_once` gets `by_person` and `word`: the line `answer: the answer of round <round> starts on <commit>` ends
     with ` (started by a person)`; `answer_brief` gets `by_person` and `word` and adds, after the fixed text and before
     the line that marks the data, the part `PERSON_PART` with the word, or `PERSON_NO_WORD`; a brief of a start by the
     factory does not change.
   - `AnswerRecord` writes `started_by` (`person` or `factory`) and `word` (the text, or `null`).
   - The docstring of the module and the help of `--answer`, `--by`, `--word`: the command line, step 3, step 6,
     and the list of the exit codes.
2. `docs/contract.md`, section "The answers of a local run": the first sentence, the command line, steps 3, 4, and 6,
   the paragraph of the record, and the paragraph of the exit codes, each new sentence with the version 0.5.4. The
   tests of earlier work items ask that four more places name the version of the manifests, so each gets one true
   sentence with the version 0.5.4: the row of `models.planner`, `models.developer` (an answer that a person started
   runs on the same model), "The reviewer of the code" (the review of such an answer does not change), "The isolation
   of a local run" (no file of the recipe changes), and "The local run" (the record of an answer holds `started_by`
   and `word`).
3. `docs/product.md`: one sentence in the paragraph of the answers of a local run.
4. `docs/decisions.md`: row B20 in group B, after B19, dated 2026-12-16.
5. Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: 0.5.4.
6. `tests/product.py`: in the scenario "the answers of a local run", after the step "the answers of a local run, the
   line for the person" and the steps of today that count its commits, reports, and records, so those counts hold,
   and before the step of the clone with no change, two new steps: "the answers of a local run, a person starts one more answer"
   (`--answer --by person --word <text>`: one more commit on `run/7` of the origin, the line `(started by a person)`,
   the exit code 3 at round 4 of 3, and a record with `"started_by": "person"`), and "the answers of a local run, the
   small points at the limit" (the newest report of the head set aside, the fake reviewer at `low`: the exit code 0
   and the line that names `charter-local --verdict`).

## Files

`charter/scripts/charter_local.py`, `docs/contract.md`, `docs/product.md`, `docs/decisions.md`,
`charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`,
`tests/test_local_answer_by_a_person.py`, `tests/product.py`, `plans/work-item-280.md`.

## Tests

`tests/test_local_answer_by_a_person.py`, a new file, with the fake `docker` and the fake `gh` of
`tests/test_local_answer.py` (imported from it, so the developer in the fake container is the stand-in of `claude`).
Classes: `Start` (checks 1, 2, 3: the start at the limit, after a line `For a person:`, after an answer with no commit
on the head, with `run.answer_start = "person"`, and the decision of the gate with `by_person` true and false on the
facts of `local_facts`), `Word` (checks 4 and 5: the part of the brief, the text in no commit message and no call of
`gh`, and the refusals of the parser), `Record` (check 6), `Limit` (check 7: the small points at the limit for both
starts, exit 3 for a report open at `high`, and `--queue` that goes on to the verdict), and `Texts` (check 8). The
product test gets its new steps (check 11). The existing tests must still pass (check 9), and the quality commands of
the contract (check 10).
