# Plan: the reviewer of intents writes its report one more time in the same run (#219)

Intent: `intents/second-try-of-the-intent-reviewer.md`, checks 1 to 6 and the manual check 1.
The boundary closes the workflows to a run with no person, so a person builds this here.

## Steps

1. `.github/workflows/review-intents.yml` and `charter/templates/review-intents.yml`, the same text in both:
   the step `Check the report of the first try`, the second run of the reviewer, and the step that posts with
   the two records.
2. `docs/contract.md`: one item in the part on the intent reviewer. `docs/product.md`: one sentence in the row
   of the phase Test. `docs/decisions.md`: the row E29.
3. Both manifests: 0.3.55.
4. `tests/product.py`: one step that reads the workflow of the repo that the setup step made.
5. Six older tests follow the change: they pin one run of the reviewer in this workflow, or the name of the
   variable of its record.

## Files

- `.github/workflows/review-intents.yml`, `charter/templates/review-intents.yml`
- `.github/workflows/review-code.yml`, `charter/templates/review-code.yml`: the condition of the second read
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_second_try_of_the_intent_reviewer.py`, `tests/product.py`
- `tests/test_review.py`, `tests/test_done_line.py`, `tests/test_outside_actions.py`, `tests/test_verdict_waits.py`,
  `tests/test_workflows.py`, `tests/test_milestone.py`, `tests/test_reviewer_reads.py`
- `intents/second-try-of-the-intent-reviewer.md`, `plans/second-try-of-the-intent-reviewer.md`

## Tests

`tests/test_second_try_of_the_intent_reviewer.py`: the classes `Steps` and `Texts`. Each test cites the intent and
the number of its check. `Steps` runs the script of a step with `bash -e`, as the host does, in a repo with one
intent, with the review script of this repo and a record that the test writes. A stand-in for `gh` keeps the
posted file.

`tests/product.py`: one step after the scenario "the answer at the limit".

The older tests, each with what changes and the check that asks for it:
- `tests/test_review.py` and `tests/test_done_line.py`: the helper that runs the step that posts gives the record
  under the new name `FIRST_FILE`, and an empty `SECOND_FILE`. No assertion changes. Check 4.
- `tests/test_outside_actions.py`: the count of the lines `uses:` goes from 27 to 29. Check 3.
- `tests/test_verdict_waits.py`: the count of the prints of denied commands goes from 3 to 4, and the count in
  the workflow `review-intents` from 1 to 2. Check 1.
- `tests/test_workflows.py`: each reviewer workflow holds two runs of the reviewer. Check 3.
- `tests/test_milestone.py`: the window of the last rows of the group E goes from 14 to 15. Check 5.
- `tests/test_reviewer_reads.py`: the condition of the second read holds `!cancelled()`. Check 3.

## Choices

- The form follows the second read of the reviewer of the code: a step that decides, a second run with the same
  flags, and a step that posts from two records. A reader of one workflow knows the other.
- The step runs `close` on a copy. The first report stays as the reviewer wrote it, for the second run and for
  the step that posts.
- The second run gets the reasons of code and its first report as files, and not as text in the prompt. The
  prompt of a workflow holds no word of a model.
- A final answer with no marker starts a second try too. It is the same fault of form: the run left no report.
- No second try when `close` ends with another code than 1. Then the fault is not in the report, and a second
  report would meet the same fault.
- One second try. A second report that is not complete fails the run, and a person reads the log, as before.
- The condition of the second run holds `!cancelled()`, and not `always()`. A first run that failed still gets
  its second try, and a cancel of a person starts no new run of a model. The second read of the reviewer of the
  code had the same fault, and the repos move their workflows for this version, so it gets the same line here.
- The second prompt repeats the rules of the first one on the shell, the data, and the files. The second run is
  a new session and reads no other prompt.
