<!-- charter-intent-review -->
Commit: 05752bce3f3a5cd57150a24770d7ec8cc0a3e73a

Changed since the last report
There is no earlier report. Compared with the main branch:
- `intents/one-closing-line.md`: new file with the goal, scope and checks 1 to 6.
- `plans/one-closing-line.md`: new file with the steps, files and tests.

## Answers

### intents/one-closing-line.md
- Q1: holds
- Q2: does not hold: "A list marker before the link, marks of emphasis around it, and a full stop after it do not change this.": no check's sentence names the full stop, although the test of check 1 tries it. Proposed text for check 1: "…also with a list marker, with marks of emphasis, or with a full stop after it."
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: unknown: I could not read the epic #82, which issue #116 names, because `gh issue view 82` failed. I could not check the intent against decisions that the epic records. I found no contradiction in the product document, the instruction file or `docs/decisions.md` from any sentence of the intent.
- Q7: holds
- Q8: holds

## Notes
- `plans/one-closing-line.md`: "The intent, the plan, and the code reach the leader together, and the merge of the leader approves the three." `docs/product.md` and decision D5 say a person approves the acceptance checks before the code starts. `AGENTS.md` lets the plan arrive with the code only in a review by the intent reviewer's tier or in a run with no person present, and the text of the change request does not say this was such a run.
- `intents/one-closing-line.md`: check 1 says "in each form of a link". Its test tries `Closes`, `fixes`, `Fixes`, `Resolves`, `Part of` and the colon, but not `close`, `closed`, `fix`, `fixed`, `resolve` or `resolved`. The main case is tried.
- `intents/one-closing-line.md`: the header says "Status: done", but manual check 6, on the next run at an adopter, is still to come.

Highest open severity: medium
