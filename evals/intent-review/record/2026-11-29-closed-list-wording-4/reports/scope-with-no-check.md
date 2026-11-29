<!-- charter-intent-review -->
Commit: 076e8da947a6b3bd4a306d21ce4d97fd5ff6bc30

## Answers

### intents/code-reviewer.md
- Q1: holds
- Q2: does not hold: "The depth follows `tiers.<tier>.review` of the tier of the change, which the workflow reads from the contract of the main branch.": no check tries where the contract comes from. Check 15 tries only the `tier` command on a given file. The workflow tests check that the depth reaches the prompt, or that the repo workflow matches the template. They would still pass if both read the change request's contract. Proposed check: "The workflow, template and this repo, reads the tier and the depth from the contract of the base branch, not from that of the change request", with a test that fails otherwise.
- Q3: holds
- Q4: holds
- Q5: does not hold: "The identity of the reviewer on the code host, more than what the workflow gives." (issue #95, Out of scope): this item is in neither the scope nor the out-of-scope part of the intent. Add the sentence to "Out of scope".
- Q6: does not hold: "The checklist, a skill `change-review` of `charter-practices`.": this contradicts decision D7 in `docs/decisions.md`: "Review uses the built-in code review and security review. Charter has no review skill." The intent explains what the built-ins lack, but the change leaves D7 as it is. A decision changes only through a reviewed change to that file. Proposed: replace or amend D7 in `docs/decisions.md`, with this reason, have a person approve it, and add the file to the plan.
- Q6: does not hold: "The allowed tools read files and post one comment, and no step runs the code of the change request.": the reviewer is an agent with no person present, and it posts with a code host token. `docs/product.md` says such an agent "holds no credential of the code host. A script publishes its result after a check of what it changed." E7 also says a run without a person holds no such credential. Following the form of `review-intents` does not change either rule. Proposed: "The allowed tools only read; a script step checks the report and posts it", with the scope, plan, workflows and tests to match. The other route is a reviewed change of the product document and E7 that allows this exception.
- Q7: holds
- Q8: holds

## Notes
- `intents/code-reviewer.md`: the issue asks that the evidence record hold "the findings and each dropped one with its reason". The intent promises the reports and the round. In the code, `code_review_reports` holds only severity lines, not the findings. Dropped reasons come from the existing lines in the change request text.
- `intents/code-reviewer.md`: the goal says that each change request with code "gets a report", but a change request from a fork gets none. The goal could name this exception.
- `plans/code-reviewer.md`: the plan records a leader decision of 2026-11-20 that the intent, plan and code arrive in one change request, with the merge accepting all three. `AGENTS.md` says code starts after the plan is accepted, and D5 requires approval of the acceptance checks before code. I found no such exception in `docs/decisions.md`.
- `intents/code-reviewer.md`, check 1: the allowed `gh api .../issues/*/comments*` pattern does not restrict the HTTP method. The test rejects the text `PATCH`, but does not show that the tools can only read and post one comment.
- Sources: `gh issue list` returned nothing, and issue #13 is not available in this review. I read no epic, so Q6 rests on the product document, `AGENTS.md` and `docs/decisions.md`.

Highest open severity: high
