# Plan: a reviewer reports only a fault with a concrete failure and writes no note, and the developer knows what to do with a finding below the threshold (#337)

Intent: `intents/work-item-337.md`, checks 1 to 8; check 9 is manual, by the leader.

## Steps

1. `charter/scripts/charter_run.py`: a new constant `BELOW_THRESHOLD_RULE`, the one copy of the rule for a finding
   below the threshold. `ANSWER_BRIEF` takes it in its step 2 through `{below}`, in the place of "correct it when it is
   one line of work; else leave it for the answer on the small points", and `brief` fills it. `PLANNER_ANSWER_BRIEF`
   stays as it is.
2. `charter/scripts/charter_local.py`: step 3 of `ANSWER_BRIEF` is `{below}`, filled by `answer_brief` with
   `cr.BELOW_THRESHOLD_RULE`. The docstring of `note_items` says that it reads a report of an older version.
3. `charter/scripts/charter_review.py`: the docstrings of `has_a_note` and `severity_of` say that a report with no
   section "Notes" is the valid form and that a note is read only in a report of an older version. No change of the
   logic: `problems` asks for no such section today.
4. The skills, each under 40 lines:
   - `change-review/SKILL.md`: the sentence of the kinds of a finding and of the three things that are not reported;
     the checklist items stay, each as a case of a kind; `low` is a fault of the list with the least effect.
   - `change-review/judgments.md`, part "Dropped findings": the reason of a drop of a finding below the threshold that
     names a file of the correction that the change does not touch, or what the correction changes beyond a few lines,
     is accepted when the reviewer can read that it is true; the rule on "small" and "large" holds for a finding at the
     threshold or above.
   - `intent-review/SKILL.md`: the heading `## Notes` and the sentence that makes each other thing a note go; the
     sentence of the kinds; the kinds of the old part are no finding and are not reported; the report has no section
     `## Notes`; the line `Highest open severity:` names no note.
   - `prototype-review/SKILL.md`: "Each other fault" names the kinds; no note and no section `## Notes` in the form.
   - `review-loop/SKILL.md`: the rule for a finding below the threshold, in the words of `BELOW_THRESHOLD_RULE`; the
     move to the issue of the small points and the line `Small points: ...` go.
   - `tracker/SKILL.md`: the sentence on a point of the issue of the small points goes.
5. The documents: `docs/product.md` (the sentence of the reviewers on the small points of a local run, and the row
   of the Build phase), `docs/contract.md` (item 2 of the brief of an answer, the reviewer of intents, the reviewer of
   the code), `docs/decisions.md` (the row B39 after B38).
6. Both manifests: version 0.5.29.

## Tests

- New `tests/test_findings_only.py`:
  - `Skills.test_each_reviewer_names_the_kinds_and_has_no_notes` (check 2).
  - `Skills.test_the_author_side_sends_no_point_to_the_small_points` (check 2).
  - `Skills.test_the_judgments_accept_the_drop_of_a_finding_below_the_threshold` (check 4).
  - `Brief.test_the_brief_of_an_answer_names_the_rule_below_the_threshold` (check 3).
  - `Report.test_a_report_with_no_notes_is_the_valid_form` and
    `Report.test_an_older_report_with_notes_is_read_with_no_error` (check 5).
  - `Documents.test_the_documents_and_the_version` (check 6).
- `tests/product.py`: the scenario "the answers of a local run" also finds the rule in the brief of the answer, in the
  logged command of the fake `docker` (check 8).
- Changed tests, each after a check of the intent: `tests/test_small_points.py` (`Briefs`: the old words of
  `ANSWER_BRIEF`, check 3; `Texts`: the move to the issue of the small points in `review-loop`, check 2; the sentence
  of `AGENTS.md` and of its template stays), `tests/test_review.py` (the part "is a note, of severity `low`: it blocks
  nothing" and the sentence "never a note" of `intent-review`, check 2), `tests/test_points_of_the_reviews.py`
  (`Texts`: the sentence of `tracker` on a point that a person adds to the issue of the small points is gone, check 2).

## Files to change

- `charter/scripts/charter_run.py`, `charter/scripts/charter_local.py`, `charter/scripts/charter_review.py`
- `charter-practices/skills/change-review/SKILL.md`, `charter-practices/skills/change-review/judgments.md`,
  `charter-practices/skills/intent-review/SKILL.md`, `charter-practices/skills/prototype-review/SKILL.md`,
  `charter-practices/skills/review-loop/SKILL.md`, `charter-practices/skills/tracker/SKILL.md`
- `docs/product.md`, `docs/contract.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_findings_only.py` (new), `tests/product.py`, `tests/test_small_points.py`, `tests/test_review.py`,
  `tests/test_points_of_the_reviews.py`
- `plans/work-item-337.md` (this plan)
