# Intent: each small point of this milestone is corrected or dropped with a reason

Work item: #320. Approval: the merge of the change request that carries this file and its code, by the leader,
the approver of the high tier of its tests; this intent rests on no earlier intent. Whether this change request may
carry the intent with the code, for an issue that names its intent, is the leader's decision at that merge.

## Goal

Each small point of this milestone is corrected or dropped with a reason.

## In scope

- The points. The issue holds four small points that agents of runs moved to it: one from the change request #319
  (the work item #314, the prototype mode of a local run) and three from the change request #321 (the work item #315,
  the real numbers of a run). This intent corrects the first one and drops the three others, each with the reason
  below. The summary of the change request names each of the four points with one line: the point, `corrected` or
  `dropped`, and for a dropped point its reason, in the words of this intent.
- Point 1, corrected: "no automatic check shows that the reviewer starts fresh, in a step of its own". The intent of
  #314 (`intents/work-item-314.md`, the part "The reviewer, in the mode") says that the reviewer of the prototype mode
  is not the author and starts fresh, in a step of its own, and the code does so (`review_folder` of
  `charter/scripts/charter_local.py` writes no earlier report, no diff since an earlier report, and no answers for
  the mode), but no test of `tests/test_prototype_mode_of_a_local_run.py` asks for it. One new test in that file, in
  the class `Review`, with the stand-in tools of the file (the fake `gh`, the fake `docker` that logs each call and
  copies each review folder to `review-<n>` of its state). In the mode, after a published run, a review with a high
  finding, and an answer whose second review closes the loop, it shows:
  - each start of the reviewer is its own call of the fake `docker` (`run --rm`), apart from each call of the
    developer and of each check command; the developer's calls mount no folder `/review`;
  - each call of the reviewer mounts the clone and the review folder read only (`readonly`), mounts no folder of the
    person (no records, no reviews, no evidence) and no home folder, and carries no flag that goes on with an earlier
    session of claude (`--resume`, `--continue`, `--session-id`);
  - the review folder of the second review, after the answer, holds the same files as the first one (`SKILL.md`,
    `change-request.md`, `checks.md`, `command.md`, `diff`, `issue.md`): no `earlier-reports.md`, no `since.diff`,
    no `answers.md`, and no `judgments.md`; its `command.md` names the new head commit;
  - the source of the review folder differs between the two starts, and no review folder stays after its review;
  - the brief of each start names no earlier report and no record.
  The test changes no code: when the code of today does not pass it, the developer stops and writes the reason in the
  summary, and a person decides.
- The product test. The scenario "the prototype mode of a local run" of `tests/product.py` gets one new step, "the
  prototype mode of a local run, the reviewer in a step of its own": the review of that scenario is one call of its
  stand-in `docker` with a mount `/review` and the clone read only, apart from the call of the agent of the run, as
  the log of the calls of that stand-in shows.
- Point 2, dropped: "the intent is added in the same change request as the code, although the issue names it; the
  leader confirms the path". The reason: the change request #321 is merged, and its intent stands at the path that the
  issue named, `intents/work-item-315.md`; the merge by the leader confirmed that path and approved the intent with the
  code. No file of the repo holds a fault, and a change of the rule for an issue that names an intent is a change of
  `AGENTS.md`, which a run does not make.
- Point 3, dropped: "the line `Run:` on the code host gets the sum only after a person changes the form of the
  workflow". The reason: the correction is a change of the call of claude in `.github/workflows/run.yml`
  (`--output-format json`, which gives the last result only), and the tests keep that workflow and the template
  `charter/templates/run.yml` the same but for the place of the scripts, so both change together; a run does not
  change a file under `.github/`, and a person makes that change in its own change request, as the plan of #315 said.
  Since #322, the cost of that line is right already: the one result of `--output-format json` holds the running total
  of the call. Only the turns and the duration of the earlier parts wait for that change.
- Point 4, dropped: "the sum may double-count if a later result of real `claude` output holds running totals; record
  manual check 8 with a real output of two parts". The reason: the work item #322, merged, corrected it: the cost of
  one output is its last total above zero, and the sum is over the outputs only. The record of a real output of two
  parts is the manual check 8 of `intents/work-item-322.md`, with the leader as its owner; a run of an agent has no
  real model and no network to do it.

## Out of scope

- A change of a file under `charter/` (code, skills, templates, manifests), so no new version and no change of
  `docs/product.md`, `docs/contract.md`, or `docs/decisions.md`.
- A change of the behaviour of the reviewer of the prototype mode, or of the review of the mode `product`.
- A change of a workflow file under `.github/`, of the template `charter/templates/run.yml`, of the contract
  `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.
- The manual check 8 of the intent of #322.

## Acceptance checks

Checks 1 to 4 are automatic, with the stand-in tools of the tests: no model, no network, and no code host. Check 5
is manual, by the leader, because a reason of a drop is a judgment.

## Automatic checks

1. In the prototype mode, after a published run, a review with a high finding, and one answer whose second review
   closes the loop: each start of the reviewer is its own call of the fake `docker`, apart from the developer and the
   checks; it mounts the clone and the review folder read only, no folder of the person and no home, and carries no
   flag of an earlier session; the review folder of the second review holds the six entries of the first one and no
   earlier report, no diff since one, no answers, and no judgments, and names the new head commit; the two review
   folders have different sources and none stays; no brief names an earlier report or a record.
   test: `tests/test_prototype_mode_of_a_local_run.py::Review.test_the_reviewer_starts_fresh_in_a_step_of_its_own`
2. The existing tests still pass, with no change of an expected result.
   command: `python3 tests/suite.py`
3. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
4. The product test passes. Its scenario "the prototype mode of a local run" shows the change with its new step "the
   prototype mode of a local run, the reviewer in a step of its own": the review is one call of the stand-in `docker`
   with the mount `/review` and the clone read only, apart from the call of the agent of the run. Each other step of
   the scenario still passes.
   command: `python3 tests/product.py`

## Manual checks

5. Manual, by the leader, at the merge, because a reason is a judgment: the summary of the change request names
   points 2, 3, and 4, each with `dropped` and its reason in the words of this intent, and the leader accepts each
   reason.
