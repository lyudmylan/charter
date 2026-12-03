# Plan: the verdict merges a run that changed a test or dropped a finding when the reviewer of the code accepts the change and the reason (#201)

Intent: `intents/reviewer-judges-tests-and-drops.md`, checks 1 to 10 and the manual checks 1 and 2.
The boundary closes the scripts and the skills to a run with no person, so a person builds this here.

## Steps

1. `charter_gate.py`: the two lines of a report and their readers; the two facts and their form in the facts
   file; the condition on a test that exists and the condition on a dropped finding read the facts when the
   newest report names the head commit; the condition on the answer on the small points; the record holds the
   two facts.
2. `charter_facts_github.py`: the collector reads the two judgments from the newest report of the code review.
3. `charter_review.py`: the command `diffs` writes the list `test-changes.md`.
4. `charter_run.py`: the command `result` gives a commit with no changed file for an answer that changed no
   file; the briefs of an answer say who reads a dropped finding.
5. The skill `change-review`: the exception for a finding that an agent of a run dropped, the pointer to
   `judgments.md`, and the two lines of the report. The new file `judgments.md` holds the rules.
6. `docs/contract.md`: the answer of an agent, the answer on the small points, the reviewer of the code, the
   conditions of the merge, and the table of the record. `docs/product.md`: the row "Deploy".
   `docs/decisions.md`: the row E23, and the row C12 with the conditions of today.
7. Two older intents get one sentence each that names E23: `intents/merge-by-tier.md` and
   `intents/answer-findings.md`.
8. Both manifests: 0.3.45.

## Files

- `charter/scripts/charter_gate.py`, `charter/scripts/charter_facts_github.py`,
  `charter/scripts/charter_review.py`, `charter/scripts/charter_run.py`
- `charter-practices/skills/change-review/SKILL.md`, `charter-practices/skills/change-review/judgments.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_reviewer_judges_tests_and_drops.py`
- `tests/product.py`: the scenario "the reviewer of the code judges"
- `tests/test_answer.py`, `tests/test_faults_with_the_merge_by_the_verdict.py`,
  `tests/test_small_point_on_a_planned_intent.py`, `tests/test_merge_by_tier.py`, `tests/test_milestone.py`: one
  test of each states the behaviour or the text of today
- `intents/reviewer-judges-tests-and-drops.md`, `plans/reviewer-judges-tests-and-drops.md`,
  `intents/merge-by-tier.md`, `intents/answer-findings.md`

## Tests

`tests/test_reviewer_judges_tests_and_drops.py`: the classes `Lines`, `Collector`, `Merge`, `Record`, `Diffs`,
and `Texts`. Each test cites the intent and the number of its check. `Merge` and `Record` run the command
`verdict` and the function of the decision on facts files. `Diffs` runs the command `diffs` on a small git
repo that changes test files in each way. No test starts a reviewer.

`tests/test_answer.py`: the test of an answer with no changed path now reads the commit that the command made.

`tests/product.py`: the scenario "the reviewer of the code judges", three steps through the command of the plugin.

## Choices

- The reviewer of the code gives the judgments, in the report that it writes on each push. It reads each
  changed test and the intent already, and it is not the author. A second model run for the judgments would
  cost a run for each round.
- The verdict reads two kinds of line in a fixed form, as it reads the line `Files not read:`. A script
  cannot check that an answer is right, so the conditions fail to a person: no line, another form, a report
  on another commit, and a count that does not agree all give the merge to a person.
- The old lines of the verdict stay for a report with no judgment. A repo on an earlier version of the skill
  acts as before, and the older tests hold.
- The line of the dropped findings holds counts, and no text of a finding. The findings are free text, and the
  count of the lines in the text of the change request is a fact that the collector reads.
- The rules of the judgments are a second file of the skill. The skill has a limit of 40 lines, and the
  reviewer reads a file that the skill names.
- The list of the changed tests is a file of its own, next to the list of the diff files. The list of the
  diff files keeps its form, which a step of the workflow reads.
- The test paths of the list come from the contract at the base, read with git. The workflow file does not
  change, and a change request cannot give itself another list.
- An answer always gives a commit. The reviewers start on a push only, so an answer that only drops findings
  had no reader. The cost is one round of the reviewers for such an answer, the same as for an answer that
  changes a file.
- The wait for the answer on the small points is a condition of the merge, and not a state of the verdict.
  The verdict stays ready, the check stays green, and the next commit decides the merge.
- A removed test file stays with a person. It is rare, and it takes away each check of the file.
