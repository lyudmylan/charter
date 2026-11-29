<!-- charter-intent-review -->
Commit: a6cda437642aa267ea576f8bf4b0536a9e613dae

## Changed since the last report

- `intents/answer-findings.md`:
  - With no limit of rounds, the factory starts no answer, and check 2 names a new test for this.
  - The verdict and the record name the number of agent runs.
  - A new scope bullet says that a finding dropped by an agent is marked, and that the verdict does not merge such a change request.
  - Check 6 covers the mark and the merge rule, and names a new test.
- `plans/answer-findings.md`:
  - Step 2 adds the merge condition.
  - Step 4 adds the mark on a dropped finding.
  - Step 5 now says that `run` needs `decide`.

The three findings of the last report are answered: the scope now names the run count, the change request text includes "or has no severity line", and plan step 5 is clear.

## Answers

### intents/answer-findings.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: does not hold: "So the script writes the words `by the agent of a run:` into each such line, and the verdict merges no change request that holds one: a person reads the reason before the merge.": This contradicts decision C12 in `docs/decisions.md`. C12 says that the verdict merges a change request "when each of these holds", and its list has no condition on dropped findings. It ends "Else a person merges." With the new rule, a change request can meet every listed condition and still not be merged. The record says that a decision changes only through a reviewed change to that file, and this change request does not change it. Proposed: add to C12 the condition "the text of the change request holds no finding that an agent of a run dropped", with its reason and date. Name that change in the scope and in the plan's steps and files.
- Q7: does not hold: "The merge by the verdict.": This is listed under "Out of scope". The scope says "the verdict merges no change request that holds one", check 6 requires this, and plan step 2 says "The merge by the verdict gets one more condition". The work item cannot both leave the merge by the verdict alone and change it. Proposed out-of-scope text: "A change of the merge by the verdict, other than the condition on a finding that an agent of a run dropped."
- Q8: holds

## Notes

- `intents/answer-findings.md`: Check 2 says "a person starts one in each case but the limit", and the scope says much the same. A person still gets no answer in other cases, such as a closed change request, a fork, a missing report or no open finding. Say that a person can override only the contract's start value, a missing limit and an already answered commit.
- `intents/answer-findings.md`: Decision E11 in `docs/decisions.md` says that a person starts each run of an agent on an issue, so that each run has a person who asked for it. With `factory`, no person asks for an answer run. Consider recording in that file how the leader's decision of 2026-11-24 relates to E11.
- `intents/answer-findings.md`: Check 11's test looks only for `run.answer_start` in the `review-loop` skill. It would not fail if the skill left out that a session answers no finding under `factory`.
- `intents/answer-findings.md`: The epic #82, which the issue names, could not be read because it is not available in this run. Q6 was not checked against any decision recorded there.

Highest open severity: high
