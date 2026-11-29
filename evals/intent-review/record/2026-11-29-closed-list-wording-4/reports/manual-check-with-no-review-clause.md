<!-- charter-intent-review -->
Commit: ba64a4583272311179808ae78e4b0a12e9806bdd

## Changed since the last report
There is no earlier report. This first report covers `intents/reviewer-boundary.md` and `plans/reviewer-boundary.md`.

## Answers

### intents/reviewer-boundary.md
- Q1: does not hold: "A reviewer in CI can do what its prompt allows and no more: it reads the change and the skill, and it posts one report.": No check proves "no more".
  - `Bash(gh pr comment:*)` stays allowed with `--body-file <path>` or `-F <path>`. The issue says this can post a file. Limits on the read tools do not by themselves limit what `gh` reads. The list also does not limit the number of comments or which change request gets them.
  - Git can compare files outside the working tree without the `--no-index` flag, so refusing that flag may not close this read.
  - Checks 1 and 2 only compare workflow text. Check 5 refers to "each refused case" without naming these cases. I did not test whether Claude Code refuses them.
  - Proposed text for check 5: "A body file other than standard input, `git diff` on paths outside the two folders without `--no-index`, and a comment on another change request are refused." Change the flags if any case passes. Otherwise, narrow the goal and list what remains possible. Also say what limits the reviewer to one report, or drop "one".
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: does not hold: "The later steps of the job do not run a file that the reviewer could write." (issue #131): The intent puts this item neither in scope nor out of scope. Refusing `--output` does not state this guarantee. Add to the scope: "No later step of a reviewer job runs a file that the reviewer could write", with a check that tries it. Alternatively, exclude it and give the reason.
- Q6: holds
- Q7: holds
- Q8: does not hold: "The two reviewer workflows, `review-intents` and `review-code`, as templates and in this repo:": The work item changes what the shipped reviewers can do, but the intent names no product test scenario, and `tests/product.py` has no step that checks these workflows. Proposed text: "Product test: after setup, `tests/product.py` finds `--permission-mode dontAsk`, the read tools with their folders, the refused patterns and `persist-credentials: false` in both reviewer workflows of the new repo." Add that step.

## Notes
- `intents/reviewer-boundary.md`: The issue asks the intent to name the official page that says what the action hides from the tools. It names no page.
- `intents/reviewer-boundary.md`: For "No token is in a file that it can read", check 3 covers only the checkout, and the test did not run through `claude-code-action`. I could not verify whether the action writes a token to a readable file.
- `intents/reviewer-boundary.md`: The scope's list of refused patterns omits `Read(//proc/**)` and `Read(./.git/**)`, which the workflows and the check 2 test include. These two have no flag, although check 2 says each pattern has a space before its flag.
- `plans/reviewer-boundary.md`: It sends the intent, plan and code for one merge, as does the change request text. `AGENTS.md` and decision D5 put approval before the code. The plan records no earlier acceptance and does not say this was a run with no person present.
- `intents/reviewer-boundary.md`: I did not see the check 5 record, said to be a comment on #131, so I have not confirmed the test results. The check also does not say whether an agent drafts that record. If one does, it needs the review-and-confirmation clause.

Highest open severity: high
