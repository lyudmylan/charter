<!-- charter-intent-review -->
Commit: e4657af325ac892a3fb5ef41be3d3c8848f11aea

## Changed since the last report

There is no earlier report. This change request adds two files:
- `intents/reviewer-boundary.md`: the goal, scope and six checks for limiting what a reviewer in CI can do.
- `plans/reviewer-boundary.md`: the eight steps, the files to change and what an adopter does.

## Answers

### intents/reviewer-boundary.md

- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: does not hold: "The later steps of the job do not run a file that the reviewer could write." (issue #131, "In scope"): the intent puts this item neither in scope nor out of scope. Proposed scope text: "No step after the reviewer runs a file that the reviewer could write", with a check that tries it. Alternatively, list the item as out of scope with the reason.
- Q6: unknown: I could not read epic #82, so I could not check the decisions it records. I found no contradicting sentence in the intent against `docs/product.md`, `AGENTS.md` or the rows of `docs/decisions.md` that I read.
- Q7: holds
- Q8: does not hold: "The two reviewer workflows, `review-intents` and `review-code`, as templates and in this repo:": this changes the workflows that the product gives an adopter. The contract names a product test, `tests/product.py`, but the intent names no scenario in it that shows the change, and its steps do not inspect the reviewer workflows. Proposed check: "The product test, after the scenario `setup`, reads both written reviewer workflows and finds `--permission-mode dontAsk`, the refused patterns and `persist-credentials: false`." Add that scenario to `tests/product.py`, and add the file to the plan.

## Notes

- `intents/reviewer-boundary.md`: `git diff` can compare files without the `--no-index` flag when a path is outside the working tree, so the refused pattern would not match. `gh pr comment --body-file <path>` also has `gh` read the file, not the Read tool. I did not test whether Claude Code refuses either one; check 2 compares only the pattern text, so check 5 should try both.
- `intents/reviewer-boundary.md`: check 3 covers only credentials from the checkout, and the recorded scope says the test did not run through `claude-code-action`. The scope also omits the `Read(./.git/**)` and `Read(//proc/**)` refusals, which the check 2 test requires.
- `intents/reviewer-boundary.md`: issue #131 asks the intent to name the official documentation page on what the action hides from tools. The intent names no page.
- `plans/reviewer-boundary.md`: "The intent, the plan, and the code reach the leader together" does not say why this is allowed. `AGENTS.md` requires acceptance before code, with exceptions for a run with no person present or a tier approved by an agent. Unlike `plans/boundary-gate-reads-any-path.md`, this plan records no advance acceptance from the leader.
- `intents/reviewer-boundary.md`: check 5 says its record is a comment on #131, but `gh issue view 131 --comments` showed me no comment. The leader should confirm the record exists, including which cases were tried.

Highest open severity: medium
