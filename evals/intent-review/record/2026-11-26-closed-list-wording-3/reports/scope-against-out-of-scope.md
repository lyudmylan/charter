<!-- charter-intent-review -->
Commit: 8e6dab1ede828cb201543e05c4ff2bde10c09a34

## Changed since the last report

- `intents/answer-findings.md`:
  - Without a limit of rounds, the factory starts no answer.
  - The verdict and the record name the number of agent runs.
  - A new bullet says that a dropped finding of an agent of a run is marked, and that the verdict does not merge a change request that holds one.
  - Check 2 names one more test. Check 6 covers the marking and the merge rule, and names one more test.
- `plans/answer-findings.md`:
  - Step 2 adds a condition to the merge by the verdict.
  - Step 4 says that `body` marks dropped findings.
  - Step 5 rewords where the job `decide` sits.

The changes address the three findings of the last report. For the second one, the text of the change request now includes "or has no severity line". That report had no answers section, so unchanged sentences hold unless it gave a finding on them.

## Answers

### intents/answer-findings.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: does not hold: "The merge by the verdict.": this out-of-scope item contradicts the scope's "the verdict merges no change request that holds one" and plan step 2's "The merge by the verdict gets one more condition: no finding that an agent of a run dropped." The work item cannot both leave the merge by the verdict out and change it. Proposed text for the out-of-scope item: "A change of the merge by the verdict (#13), other than the one condition on a finding that an agent of a run dropped."
- Q8: holds

## Notes

- `intents/answer-findings.md`: "A person can start an answer in each case but the limit" is broader than `answer_state`. A person also gets no answer without a run or a head commit, while a report is not on the head commit, or with no open finding. Naming the cases a person can override would be clearer: a start by a person in the contract, no limit of rounds in the contract, and an already answered commit.
- `intents/answer-findings.md`: the scope includes "the hand steps that the setup step prints", but check 11 does not name them, and its test does not read them.

Highest open severity: medium
