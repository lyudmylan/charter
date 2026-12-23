# Plan: each small point of this milestone is corrected or dropped with a reason (#320)

Intent: `intents/work-item-320.md`, checks 1 to 5.

## The points

The summary of the change request names each of the four points with one line: the point, `corrected` or
`dropped`, and for a dropped point its reason, in the words of the intent (check 5, by the leader).

1. "no automatic check shows that the reviewer starts fresh, in a step of its own" (#319): corrected, with one new
   test and one new step of the product test. No code changes: `review_folder` of `charter/scripts/charter_local.py`
   already writes no earlier report, no diff since one, and no answers in the prototype mode, and `review_container`
   already mounts the clone and the review folder read only.
2. "the intent is added in the same change request as the code, although the issue names it" (#321): dropped, with
   the reason of the intent.
3. "the line `Run:` on the code host gets the sum only after a person changes the form of the workflow" (#321):
   dropped, with the reason of the intent.
4. "the sum may double-count ... record manual check 8 with a real output of two parts" (#321): dropped, with the
   reason of the intent.

## Steps

1. `tests/test_prototype_mode_of_a_local_run.py`, class `Review`: a new test
   `test_the_reviewer_starts_fresh_in_a_step_of_its_own` (check 1), with the fake `gh` and the fake `docker` of the
   file. A published run of issue 7, then `--answer` with the reports `[HIGH, CLOSED]` and one change of the
   developer. It reads the log of the fake `docker` and asks:
   - two calls of the reviewer and two of the developer, each its own `run --rm` call; a call of a check holds
     `--check`; no call of the developer mounts `/review`;
   - each call of the reviewer mounts `/workspace` and `/review` read only (`,readonly`), mounts no folder under the
     folder of the person and none under the home folder of the test, and holds none of `--resume`, `--continue`,
     `--session-id`;
   - the copies `review-0` and `review-1` hold the same six entries, with no `earlier-reports.md`, `since.diff`,
     `answers.md`, or `judgments.md`; the `command.md` of `review-1` names the new head commit of `run/7`, and the
     one of `review-0` the first head;
   - the sources of the two `/review` mounts differ, and neither stays after the step;
   - the brief (`-p`) of each start of the reviewer names no earlier report (`earlier`) and no record (`record`, which also matches `records`).
2. `tests/product.py`, the function `prototype_steps`: after the step "a review with a low finding and no answer", a
   new step "the prototype mode of a local run, the reviewer in a step of its own". The stand-in `docker` of the
   scenario already logs each call to `FAKE_LOG` (`prototype.log`); the step reads the calls of that log after the
   start of the answer: exactly one call with a mount `,target=/review,readonly` and the mount `,target=/workspace,
   readonly`; before the start of the answer, at least one call of the agent of the run (no `--check` and no
   `/review`), which is not that call; after it, no call of an agent. The count of the agents is not taken over the
   whole log, so an earlier step that starts one more agent does not fail this step.

## Tests

- New: `tests/test_prototype_mode_of_a_local_run.py::Review.test_the_reviewer_starts_fresh_in_a_step_of_its_own`.
- New step in `tests/product.py`, scenario "the prototype mode of a local run".
- No expected result of an existing test changes; `python3 tests/suite.py` and `python3 tests/product.py` pass.

## Files to change

- `tests/test_prototype_mode_of_a_local_run.py`
- `tests/product.py`
- `plans/work-item-320.md` (this plan)
