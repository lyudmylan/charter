# Plan: work item 133

Steps:
1. The skills `intent-review` and `change-review` each get one short paragraph, joined to an existing line so
   that the skill stays under 40 lines: a proposed text must pass the reviewer's own checks before it stands in
   the report; a command of an automatic check must fail when the behaviour is not there (`test -z "$(diff ...)"`
   is the example that fails); a proposal that does not pass is changed, or the report says what is missing and
   proposes no text; a fault in an earlier own proposal is named "proposed in an earlier report".
2. The eval case `evals/intent-review/cases/later-round-faulty-proposal/`: an earlier state and report that
   propose the faulty command, a head state that holds it, expected `blocks`, subject `test -z` and `diff`.
3. Tests: class `ProposalRule` in `tests/test_skills.py` (checks 1 to 3); a test of the case in
   `tests/test_reviewer_eval.py` (check 4).
4. Run the quality commands and the product test.

Files: charter-practices/skills/intent-review/SKILL.md, charter-practices/skills/change-review/SKILL.md,
evals/intent-review/cases/later-round-faulty-proposal/*, tests/test_skills.py, tests/test_reviewer_eval.py.
