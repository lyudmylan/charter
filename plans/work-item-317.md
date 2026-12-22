# Plan: after an answer of the agent in a local run, the text of the change request says what the change is now (#317)

Intent: `intents/work-item-317.md`, checks 1 to 10.

## The summary of an answer

The three briefs of an answer, `ANSWER_BRIEF`, `SMALL_BRIEF`, and `PROTOTYPE_ANSWER_BRIEF` (the prototype brief gets
the same step, so each answer of a local run keeps its text true), end with one more step: after the answer lines, one
line `Summary:` and under it a new summary of the whole change after the answer, not of the answer alone, in the words
of the summary of the run (what the change does and why, no sentence on the work of the agent).

The program finds the summary with the new function `answer_summary(result)`: the last line of the final text of the
agent that is `Summary:` once a list marker, the code marks, and the bold marks come off (text after the colon on the
same line belongs to the summary), and each line after it. That text passes through `summary_of`, the filter of the
summary of the run. No such line, or an empty text after the filter, is no new summary. The answer lines are read as
today, by `answer_lines`, over the whole final text.

## The new text

`request_text(start, issue, result, record)`, which reads the url from `record.url`, called in `answer_once` at the end of a successful answer: after
its push, or after an answer with no changed path. A failed answer never reaches it, and its record holds
`request_text: null`; so does an answer of the prototype mode that says `Not possible:`.

1. No new summary: one line `answer: the answer gave no new summary: the text of the change request stays as it is`,
   no call of `gh`, and the record holds `no summary`.
2. Else `texts(start, issue, summary)`, the function of the creation: `request.body` with the number, the title of the
   issue, and the new summary; the line that closes the issue and the mark line of the prototype mode as `texts` gives
   them.
3. The check of private material on the filled title and the new text only, by the rules of the gate `private` of the
   contract of the person (`cr.private_check` on an added text with no lines and no commits). With a hit: one line
   for each hit by its field, never the value; the text is not written; the record holds `refused`; the answer ends
   as `answered` (its push stands), and the program raises `TextRefused`. `answer()` catches it and ends with the line
   `for the person: the new text of the change request holds private material, and it is not written: a person
   corrects the text of the change request: <count> hits; change request: ...; report: ...` and the exit code 3. A
   contract with no text pattern writes the text as at the creation.
4. The write: `gh pr edit <run/N> --body <text>`, only the text; the title is no part of the call. One line
   `answer: the text of the change request is written again from the form and the new summary: <url>`, and the record
   holds `written`. A failed call prints `answer: the text of the change request is not written: <detail>`, the record
   holds `failed`, and the loop goes on: the push stands, and the next review reads the text of before.

A text that a person changed by hand on the code host: the simple rule holds, the program writes its text again.

The record of the answer, `AnswerRecord`, gets the field `request_text`: `written`, `no summary`, `refused`, `failed`,
or `null`. A record of before has no such field; nothing reads it, so it reads as before.

## Steps

1. `charter/scripts/charter_local.py`: the step in the three briefs; the constants `SUMMARY_LINE`, `RECORD_REQUEST_TEXT`,
   `TEXT_WRITTEN`, `TEXT_NO_SUMMARY`, `TEXT_REFUSED`, `TEXT_FAILED`; the messages; `answer_summary`, `TextRefused`,
   `request_text`; the call in `answer_once`; the catch in `answer()`; the docstring of `--answer`.
2. `docs/contract.md`: in "The answers of a local run", the summary of an answer, the new text, the title that stays,
   the check of private material, the line of no new summary, the field of the record, the rule for a text changed by
   hand, the write of the text as the one write beside the push, version 0.5.23. `docs/product.md`: one sentence.
   `docs/decisions.md`: row B37 in the group "B. Model".
3. Manifests `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: 0.5.23.

## Tests

- New `tests/test_text_of_the_change_request_after_an_answer.py`, with the fixture of `tests/test_local_answer.py`
  (its fake `gh`, which now logs `pr edit` and answers it, and its fake `docker`):
  `Text.test_an_answer_writes_the_text_from_the_form_and_the_new_summary` (check 1),
  `Text.test_the_answer_on_the_small_points_writes_the_text_too` (check 2),
  `Text.test_the_summary_passes_the_filter_of_the_run` (check 3),
  `NoSummary.test_no_new_summary_leaves_the_text` (check 4),
  `Private.test_a_text_with_private_material_is_not_written` (check 5),
  `Record.test_the_record_says_if_the_text_changed` (check 6),
  `Texts.test_the_version_and_the_documents` (check 7).
- `tests/test_local_answer.py`: the fake `gh` answers `pr edit`; `assert_no_write` allows the one call
  `pr edit run/7 --body <text>` and still refuses each other write.
- `tests/product.py`: the scenario "the text of the change request after an answer of a local run" (check 10); the step
  "the answers of a local run, no write to the code host but the push" allows the one call that writes the text.

## Files to change

- `charter/scripts/charter_local.py`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `tests/test_text_of_the_change_request_after_an_answer.py` (new), `tests/test_local_answer.py`, `tests/product.py`
- `plans/work-item-317.md` (this plan)
