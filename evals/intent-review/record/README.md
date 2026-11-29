# The record of the full runs of the test set

Each folder is one run: `report.md` with the numbers, `result.json`, and each report of the reviewer under
`reports/`. The command wrote these files; nobody changed a report. The numbers were graded again on
2026-11-26 with `--reports` and `--out`, after the match of the subject became stricter and 8 cases became contested.

- `2026-11-26/`: the first full run, check 14 of `intents/intent-reviewer-test-set.md`. 25 cases, the model
  `sonnet`. Of the 17 counted cases 14 are right: each of the 14 `blocks` cases was blocked, 11 on the
  subject of the case and 3 on another subject, and each of the 3 `passes` cases passed. Of the 8 contested
  cases the reviewer blocked 7.
- `2026-11-26-pass-cases-run-2/` and `2026-11-26-pass-cases-run-3/`: the 11 cases with the answer `passes`,
  two more times. Over the three runs: 3 cases were never blocked, 4 cases were blocked in each run, and 4
  cases were blocked in one or two runs of three.

## The closed list of questions, 2026-11-26

Three runs for check 13 of `intents/closed-list-of-questions.md`, each with another wording of the skill
`intent-review`. The model is `sonnet` in each. The set holds 14 cases with the answer `blocks` and 11 with
the answer `passes`. A case that the reviewer blocks on another subject than its own counts as blocked.

- `2026-11-26-closed-list-wording-1/`: 25 cases, the wording of the first commit of the change. Q2 asked for
  a check "whose sentence names" each behaviour of the scope. Of the 14 `blocks` cases 12 were blocked and
  2 gave no report. Of the 11 `passes` cases 4 were blocked: 2 for a behaviour that a test tries and that no
  sentence of a check names, 2 for a part of a behaviour with no check. The two runs with no report held a
  sentence before the marker, on the same line.
- `2026-11-26-closed-list-wording-2/`: 22 cases, the 11 `passes` cases and 11 `blocks` cases. This wording is
  in no commit: Q2 did "not hold only when no check tries the behaviour", and a check that leaves out a part
  of a behaviour was a note. Of the 11 `blocks` cases 4 were not blocked: the reviewer wrote the subject as
  a note. Of the 11 `passes` cases 9 passed and 2 gave no report, for the same cause as before; the two
  files hold the answer of the reviewer, with the severity `low` in one and `high` in the other.
- `2026-11-26-closed-list-wording-3/`: 25 cases, the wording of the change as it stands: Q2 asks for a
  check that tries each behaviour, by its sentence or by its test. The step that takes the report reads it
  from the first marker on, and no run gave no report. Of the 14 `blocks` cases 12 were blocked and 2 were
  not: `goal-with-no-check`, where the reviewer wrote the subject as a note, and
  `rule-differs-between-intent-and-plan`, where the plan and the intent differ in a rare case, which is a
  note by the list. Of the 11 `passes` cases 10 passed and 1 was blocked, for a part of a sentence of the
  scope with no check.
- `2026-11-29-closed-list-wording-4/`: 25 cases, the wording of the change as it stands. Two things changed
  after the third run. The skill says that a thing that fails a question and is of none of the kinds of a
  note is a finding, never a note. The case `rule-differs-between-intent-and-plan` has the answer `passes`,
  so the set holds 13 `blocks` cases and 12 `passes` cases. Of the 13 `blocks` cases 12 were blocked, 2 of
  them on another subject, and 1 was not: `condition-stated-without-its-limit`, where the reviewer wrote
  the subject as a note, a sentence of the scope that is wider than the code in a rare case; the third run
  blocked this case on another sentence. `goal-with-no-check` was blocked on its subject. Of the 12
  `passes` cases 11 passed and 1 was blocked, the same case for the same part of a sentence as in the
  third run. No run gave no report. The cost that the runs report: 8.22 USD.

On 2026-11-26, before the closed list, the reviewer blocked each of the 14 `blocks` cases, and it blocked 14
of 27 runs of 9 of the cases that have the answer `passes` today. The two more runs of the `passes` cases
that check 13 names were not started for the third wording.
