# Plan: a run does not stop because the reviewer of intents copied a line of the script as its answer (#217)

Intent: `intents/answer-word-of-the-intent-reviewer.md`, checks 1 to 5 and the manual check 1.
The boundary closes the scripts to a run with no person, so a person builds this here.

## Steps

1. `charter_review.py`, the answers of code: the three lines on question 3 that are no answer get a new start
   and the sentence that the reviewer writes its own line. The title of the file says that the reviewer copies
   no other line.
2. `charter_review.py`, the command `close`: the function `lines_with_no_word`, and in `closed` the reason
   `no_word` in the place of `no_answer` for a question with such a line.
3. The skill `intent-review`: one sentence, on the line of the four forms. The skill stays under 40 lines.
4. `docs/contract.md`: one sentence in the part on the answers of code, and one in the part on a report that
   is not complete.
5. Both manifests: 0.3.54.
6. `tests/product.py`: the scenario "done line" reads the new line of the answers of code and gets one more
   step for a line with no answer word.
7. Two older tests follow the change: they quote the start of the lines of code on question 3.

## Files

- `charter/scripts/charter_review.py`
- `charter-practices/skills/intent-review/SKILL.md`
- `docs/contract.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_answer_word_of_the_intent_reviewer.py`, `tests/product.py`, `tests/test_review.py`,
  `tests/test_done_line.py`
- `intents/answer-word-of-the-intent-reviewer.md`, `plans/answer-word-of-the-intent-reviewer.md`

## Tests

`tests/test_answer_word_of_the_intent_reviewer.py`: the classes `Before`, `Close`, and `Texts`. Each test cites
the intent and the number of its check. `Before` runs the command `before` in a repo with four intents, one for
each line of code. `Close` runs the command `close` on reports whose line of question 3 holds no answer word.

`tests/product.py`: the step that reads the answers of code in the scenario "done line" expects the new start of
the line and no line `- Q3:`. One step is added at the end of the scenario; the step that was last keeps its
assertion.

`tests/test_review.py` and `tests/test_done_line.py`: five assertions quote the start of a line of code on
question 3, `- Q3: each automatic check ...` and `- Q3: code found no part`. They now quote the new start;
check 1 asks for that. No assertion goes.

## Choices

- The cause is the form of a line of Charter, so the line changes. A sentence in the skill alone would leave a
  line that invites the copy.
- The command `close` stays strict. A line with no answer word is never read as `holds`: a reviewer can write
  such a line for a check that fails.
- The reason holds no word of the report. The log of a workflow of a public repo is open to each person, and
  the text of a report comes from a model.
- The lines on question 9 stay. They start as an answer too, and no report shows a copy of one. A change there
  touches the reading of question 9 by code, which is more than this fault needs.
- No second try in the workflow here. It needs a change request of a person in each repo, and the leader
  decides it.
- No row in the decisions: no rule changes.
- `docs/product.md` does not change: it does not describe the file of the answers of code.
