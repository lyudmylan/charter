<!-- charter-intent-review -->
Commit: dce1f1da69575ce5ddfa6a1778489f4f597b44ca

## Changed since the last report

- `intents/update-a-repo.md`:
  - The scope now also refuses a contract whose version line cannot be changed, and says a refusal comes before the first write.
  - Check 5 adds that case, the refusal before the first write, and "cannot run" for a version that is not a row of numbers.
  - Check 8 names the step "update of a repo".
  - Check 9 says it follows the merge, and that a failure opens a new issue.
- `plans/update-a-repo.md`: no change.

The last report had two findings, on checks 8 and 9. The new text resolves both. It had no answers, so unchanged sentences without a finding count as holding.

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

- `intents/update-a-repo.md`: no check sentence names a successful fetch of the older templates "at its tag". In `tests/test_update.py`, the comparison tests pass `--old-templates`, and check 6 tries only a failed fetch.
- `tests/test_update.py`: for check 5, the newer-version case starts with current generated files, so comparing files would miss an early rewrite of the same text. The version-line case adds a hand-written line first, so it does test refusal before writing.
- `intents/update-a-repo.md`: issue #97 asks the command to "show the difference" for a generated file. The scope narrows printed lines to files that the repo changed by hand; other files are named, or marked as not compared.
- `intents/update-a-repo.md`: check 9 expects only "the version line and the changed workflows". The scope also updates the intent and plan templates, so check 9 would not allow for a change to those templates.
- `plans/update-a-repo.md`: step 5 reports a try on one adopter copy at 0.3.19, but the change request text reports copies of two adopters.

Highest open severity: low
