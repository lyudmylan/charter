# Plan: a local run starts the reviewer of the code a second time when its report is not complete (#283)

Intent: `intents/work-item-283.md`, checks 1 to 10.

## Steps

1. `charter/scripts/charter_local.py`:
   - `Incomplete`, a new subclass of `Ended`: `complete` raises it for the three causes of a second try, the messages
     `no_commit`, `no_unread_line`, and `no_severity` of `charter_review.py`; a result with no report (`extract`)
     still raises `Ended`, so it starts no second try.
   - `reviewed` takes the record of the review. After the first read, an `Incomplete` report prints the line
     `review: the first report is not complete: <reason>: the reviewer starts a second time on <head>`, moves the
     result of the first try to `first-try.json` of the work folder, notes the reason on the record, and starts the
     reviewer once more with the same arguments (the same brief, model, turns, review folder, and head commit), in a
     fresh step of the isolation. A second report that is not complete ends the review with the reason
     `the reviewer gave no complete report in two tries: first: <reason>; second: <reason>`, so the line of the step
     is `review: no report is written: ...`. The second read for the files not read and the report of the round do
     not change, and a report of the round that is not complete starts no try.
   - `ReviewRecord`: the fields `tries` (1 or 2) and `first_try` (`null`, or the reason, `turns`,
     `duration_seconds`, and `cost_usd` of the first try); `turns`, `duration_seconds`, and `cost_usd` are the sums
     over the first try, the second try, and the second read. `review_head` gives the result of the first try to
     the record, also when both tries failed.
   - The docstring and the help of `--review`, steps 6 and 8: the second try and the fields of the record.
2. `docs/contract.md`, section "The review of a local run", steps 6 and 8: the second try, its three causes, its two
   lines, and the fields `tries` and `first_try`, with the version 0.5.7. The tests of earlier work items ask for the
   version of the manifests in more sections; a note with the version goes where such a test asks for it.
3. `docs/product.md`: one sentence on the second try in the paragraph of the review of a local run.
4. `docs/decisions.md`: row B23 in the group B, after B22, dated 2026-12-16.
5. Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: 0.5.7.
6. `tests/product.py`: a new scenario "the second try of the reviewer of a local run", after the scenario "the review
   of a local run"; the fake `docker` of the scenario "a local run" gets `FAKE_FIRST_INCOMPLETE`, a flag file: the
   first reviewer writes it, and its report has no line `Files not read`.
7. `tests/test_numbers_of_the_checks_of_a_local_run.py` (work-item-282, check 6): it asked for the phrases
   `The numbers of the checks (version <current>)` and `each check with its number (version <current>` with the
   version of the manifests, so each later version would have to rewrite when the numbers came. The two phrases now
   name 0.5.6, the version that brought the numbers; its check that the manifests are after 0.5.5 stays.
8. `docs/contract.md`: the tests of earlier work items ask for the version of the manifests in more places, so a true
   note with 0.5.7 goes also into "The reviewer of the code", "The isolation of a local run", "The local run" (the
   record of a review), "The answers of a local run" (steps 2 and 6), and the row of `models.developer`.

## Files

`charter/scripts/charter_local.py`, `docs/contract.md`, `docs/product.md`, `docs/decisions.md`,
`charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`,
`tests/test_second_try_of_the_local_reviewer.py`, `tests/product.py`,
`tests/test_numbers_of_the_checks_of_a_local_run.py`, `plans/work-item-283.md`.

## Tests

`tests/test_second_try_of_the_local_reviewer.py`, a new file, with the fake `gh` and `docker` of
`tests/test_local_review.py` and its fixtures, and new fixtures written into the temporary folder of a test where a
cause needs one. Classes: `Review` (checks 1 to 4), `Record` (check 5), `Answer` (check 6, with the setup of
`tests/test_local_answer.py`), `Texts` (check 7). The product test gets its new scenario (check 10). The existing
tests must still pass (check 8), and the quality commands of the contract (check 9).
