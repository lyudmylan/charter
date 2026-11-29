<!-- charter-intent-review -->
Commit: 184e7592d1d72ad76273fb3daf423d4d7e031b8d

## Changed since the last report

- `intents/answer-findings.md`:
  - With no limit of rounds in the contract, the factory starts no answer. Check 2 gets a test for this.
  - The verdict line and the record name the number of agent runs.
  - A new scope bullet marks findings that an agent dropped, and stops the verdict from merging them. Check 6 gets a sentence and a test for this.
- `plans/answer-findings.md`:
  - Step 2 adds the merge condition.
  - Step 4 says that `body` marks dropped findings.
  - Step 5 rewords the order of the job `decide`.

The three findings of the last report are answered: the scope now names the number of runs, the text of the change request includes "or has no severity line", and plan step 5 is clear. That report had no answers section, so unchanged sentences without a finding hold.

## Answers

### intents/answer-findings.md
- Q1: holds
- Q2: does not hold: "Without a limit of rounds in the contract nothing ends the loop, so the factory starts no answer.": no check sentence names this behaviour. Check 2 lists a test for it, but its sentence speaks only of "The factory starts an answer only when the contract says so", which the scope ties to `run.answer_start`. Proposed text for check 2: "Without a limit of rounds in the contract, the factory starts no answer, and a person can start one."
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: does not hold: "The merge by the verdict." (out of scope): this contradicts the new scope sentence "the verdict merges no change request that holds one", check 6, and plan step 2, "The merge by the verdict gets one more condition". The work item cannot both leave the merge by the verdict out and change it. Proposed text for out of scope: "A change of the merge by the verdict, #13, other than the one condition on a finding that an agent of a run dropped."
- Q8: holds

## Notes

- `intents/answer-findings.md`, check 2: "An open finding on the head commit starts an answer" has no qualifier. With no limit of rounds, the factory starts none even with such a finding. Adding "under a limit of rounds, when the contract lets the starter start it" would make the sentence exact.

Highest open severity: medium
