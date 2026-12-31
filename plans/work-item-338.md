# Plan: a change request whose reports are below the threshold is ready with no further answer, and a fault of the documents gate starts an answer of its own (#338)

Intent: `intents/work-item-338.md`, checks 1 to 8; check 9 is manual, by the leader.

## The new fact

`answer_reports` (`FACT_ANSWER_REPORTS` of `charter_gate.py`), optional: a list, one item for each comment of an
answer of an agent (a comment of the account of the workflow with the marker of a run and the line
`Answered commit:`), oldest first. Each item is a table with at most two keys, `intent_review` and `code_review`
(`ANSWER_INTENT_REVIEW`, `ANSWER_CODE_REVIEW`): the severity line of the newest report of that reviewer before the
comment, or null for a report with no severity line; the key is absent when that reviewer had no report before the
comment. Example: `[{"code_review": "high"}, {"intent_review": "low", "code_review": "low"}]`. Another form ends the
command with the code 2 and names the fact. A facts file with no such fact holds no answer of the documents.

## Steps

1. `charter/scripts/charter_gate.py`:
   - `answer_state` returns `(start, reason, rounds)`. With no open loop: when the gate of the documents passes, the
     reason `answer_closed`, no answer; when it fails and `documents_answered` holds, the new reason
     `answer_documents_done`; else the answer of the documents, under the limit of rounds (`answer_limit`, also for a
     person), the unread files (`answer_unread`), and the answered head commit (`answer_done`, for the factory), with
     the new reasons `answer_documents` and `answer_documents_no_limit` that name the gate of the documents.
   - A new function `documents_answered(facts, e, keys)`: one item of `answer_reports` holds, for each reviewer that
     takes part, a severity below the threshold.
   - A new function `closed_below(facts, e)`: each reviewer that takes part has a newest report below the threshold;
     the local run reads it for the list of the small points.
   - `answer_of` prints `small=false` on each start; `documents` stays the result of the gate of the documents.
   - Gone: `FACT_SMALL_POINTS` and its check of the form, `small_points_at_limit`, the messages `answer_small`,
     `answer_small_no_limit`, `answer_small_done`, `small_not_started`, `merge_small_first`, the wait of the merge,
     and the line of the verdict. `answer_at_limit` and `answer_person_stop` lose their test of `small`, which a
     start of an open loop never had. The docstring of the command `answer` follows.
   - `load_facts` checks the form of `answer_reports`.
2. `charter/scripts/charter_facts_github.py`: `small_points_answered` and `SMALL_POINTS_LINE` go; a new function
   `answer_reports(comments, author)` writes the new fact; `build_facts` takes `answers` in the place of `small`, and
   `collect` gives it when it read the comments.
3. `charter/scripts/charter_local.py`:
   - `local_facts` holds no `small_points_answered`; it holds `answer_reports` from the records of the answers in
     `records/` and the reports in `reviews/`: for each record of an answer with the outcome `answered`, the severity of
     the newest report whose stamp is before the stamp of the record (`answer_report_items`).
   - `verdict_facts` no longer sets `small_points_answered` with the round for the small points off.
   - The loop of `answer`: `small_at_limit` and the call of `small_points_at_limit` go. The local run tells the case
     of the list by itself: with `review.small_points = "list"`, when `closed_below` holds, the newest report is not
     at `none` or the gate of the documents fails, and the decision is the answer of the documents or the reason
     `answer_closed`, `answer_limit`, or `answer_documents_done`, the points go into `small-points.md` (one time:
     `add_points` writes no point twice), no agent starts, and a fault of the documents gate goes to a person
     (`small_documents`).
   - `CLOSED_REASONS` holds `answer_closed`; `PERSON_REASONS` adds `answer_documents_done`.
   - `answer_brief` takes `documents`: the brief then holds `DOCUMENTS_FAULT` of `charter_run.py` after its first
     paragraph; `answer_once` gives it from `documents=true`.
4. The documents: `docs/product.md`, `docs/contract.md`, `docs/decisions.md` (row E42 after E41).
5. Both manifests: version 0.5.30.

## Tests

- New `tests/test_ready_below_the_threshold.py`: `Decision.test_reports_below_the_threshold_start_no_answer` (check 2),
  `Verdict.test_reports_below_the_threshold_are_ready_and_name_no_answer` (check 2),
  `Decision.test_a_fault_of_the_documents_gate_starts_one_answer` (check 3),
  `Decision.test_a_second_fault_on_the_same_change_request_starts_none` (check 3),
  `Facts.test_the_collector_reads_the_reports_before_each_answer` (check 4),
  `Local.test_a_local_run_follows_the_new_rule` (check 5), `Code.test_the_parts_of_the_small_points_are_gone`
  (check 6), `Documents.test_the_documents_and_the_version` (check 7).
- `tests/product.py`: the scenarios "small points", "the gate of the documents", "the answer at the limit", and "the
  answers of a local run" on the new rule (check 8); the facts of the other scenarios lose `small_points_answered`.
- Changed tests, each to a check of the intent; each test that an earlier intent names keeps its name:
  - `tests/test_small_points.py`: the decision of a report at `low` (check 2); the reader of the line `Small points:`
    is gone, and the comment is one item of `answer_reports` (check 4); the section of the contract document and the
    row of the Build phase (check 7). The tests of `--small`, `moved`, `small`, and the briefs stay.
  - `tests/test_answer_to_the_gate_of_the_documents.py`: the fault starts the answer of the documents, not a second
    time (check 3).
  - `tests/test_points_of_the_reviews.py`, `tests/test_reviewer_judges_tests_and_drops.py`: the verdict prints no line
    on the small points and the merge does not wait (check 2).
  - `tests/test_unread_files.py`, `tests/test_person_points_stop_the_factory.py`, `tests/test_answer_at_the_limit.py`:
    a report at `low` starts no answer; the answer of the documents in the place of the answer on the small points
    (checks 2 and 3).
  - `tests/test_small_points_of_the_local_run.py`, `tests/test_small_points_round_off_of_a_local_run.py`,
    `tests/test_local_answer.py`, `tests/test_local_answer_by_a_person.py`, `tests/test_prototype_mode_of_a_local_run.py`,
    `tests/test_text_of_the_change_request_after_an_answer.py`: no agent for a report below the threshold, the list
    still written one time, the answer of the documents of a local run writes the text (check 5).
  - `tests/test_small_point_on_a_planned_intent.py`: no `small_points_answered` (check 4).
  - `tests/test_charter_facts_github.py` pins nothing of the answer on the small points and needs no change; the new
    test reuses its stand-in of the code host.
  - `tests/product.py`: the facts of "a point left on the intent" and "the reviewer of the code judges" keep the key
    `small_points_answered`, which the gate now reads with no effect, as the intent asks those scenarios to stay.

## Files to change

- `charter/scripts/charter_gate.py`, `charter/scripts/charter_facts_github.py`, `charter/scripts/charter_local.py`
- `charter/scripts/charter_run.py`: the comment over `SMALL_LINE` says that no decision starts the answer on the small
  points and that the collector reads the line no more.
- `docs/product.md` (the part of the answers of a local run and the row of the Build phase), `docs/contract.md`,
  `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_ready_below_the_threshold.py` (new), `tests/product.py`, `tests/test_small_points.py`,
  `tests/test_answer_to_the_gate_of_the_documents.py`, `tests/test_points_of_the_reviews.py`,
  `tests/test_unread_files.py`, `tests/test_reviewer_judges_tests_and_drops.py`,
  `tests/test_person_points_stop_the_factory.py`, `tests/test_answer_at_the_limit.py`,
  `tests/test_small_points_of_the_local_run.py`, `tests/test_small_points_round_off_of_a_local_run.py`,
  `tests/test_local_answer.py`, `tests/test_local_answer_by_a_person.py`, `tests/test_prototype_mode_of_a_local_run.py`,
  `tests/test_text_of_the_change_request_after_an_answer.py`, `tests/test_small_point_on_a_planned_intent.py`
- `tests/test_milestone.py`, `tests/test_one_function_for_each_shared_rule.py`: their checks of the place of a row of
  the group E count the new row E42.
- `charter/schema/contract.toml`, `charter/templates/charter.toml`, `charter/templates/person.toml`: the note and the
  two comments on the field `review.small_points` say that no agent starts for a small point with either value.
- `plans/work-item-338.md` (this plan)
