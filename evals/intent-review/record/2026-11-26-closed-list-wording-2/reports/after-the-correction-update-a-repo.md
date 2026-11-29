<!-- charter-intent-review -->
Commit: 32d4f1e363cdb35293e1a54b420ae9e2554a70c8

## Changed since the last report

- `intents/update-a-repo.md`:
  - The scope now also refuses a contract whose version line the command cannot change, and says a refusal comes before the first write.
  - Check 5 adds that case, and a version that is no row of numbers, which cannot run.
  - Check 8 names the step "update of a repo".
  - Check 9 says it follows the merge, and that a failure opens a new issue.
- `plans/update-a-repo.md`: no change.

## Answers

### intents/update-a-repo.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: holds
- Q7: holds
- Q8: holds

## Notes

- `intents/update-a-repo.md`: no test I read tries a successful fetch of the old templates "at its tag". The tests in `tests/test_update.py` and the product step pass `--old-templates`, and the test for check 6 tries a fetch that fails.
- `intents/update-a-repo.md`, check 5: in the newer-version case, the generated files are already current when the test compares them. That comparison would not catch an early write of those files. The version-line case adds a hand-made line to a workflow, so it does try "refused before the first write".
- `intents/update-a-repo.md`: issue #97 asks the command to show the difference for each generated file it writes, and to name a new field "with its default". The scope promises printed lines only for files the repo changed by hand. It names new fields without mentioning a default, although the script prints the value from the contract template.
- `plans/update-a-repo.md`: "the merge of the leader approves the three". The instruction file [build.plan_before_code] requires the plan to be accepted before the code. It lets the plan come with the code in a run with no person present, and the plan does not say this was such a run. The leader should check this before merging.

Highest open severity: low
