<!-- charter-intent-review -->
Commit: 671dd86329b005463fb502d2846ff716b0bf086d

## Changed since the last report

This is the first report. The change request changes these files in the two folders:
- `intents/one-closing-line.md`: new, with the goal, the scope and checks 1 to 6.
- `plans/one-closing-line.md`: new, with the steps, files and tests.

## Answers

### intents/one-closing-line.md
- Q1: holds
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: holds
- Q6: unknown: I could not read epic #82, which issue #116 names, because `gh issue view 82` returned an error. I also could not check the epics of a milestone. I found no contradiction with `docs/product.md`, `AGENTS.md` or `docs/decisions.md`, and no sentence that tells the reviewer what to report or skip.
- Q7: holds
- Q8: holds

## Notes

- `intents/one-closing-line.md`: the scope says "A list marker before the link, marks of emphasis around it, and a full stop after it do not change this." `LIST_MARKER` in `charter/scripts/charter_run.py` matches only `-`, `*` and `+`, so the command would keep `1. Closes #7`. Either handle numbered markers or limit the sentence to bullet markers. Check 1's test tries only `-` and `*`.
- `intents/one-closing-line.md`: check 1 says "in each form of a link". Its test tries `Closes`, `Fixes`, `Resolves` and `Part of`, but not forms such as `closed`, `fix` or `resolved`. The command reuses the facts collector's pattern, which includes them.
- `plans/one-closing-line.md`: "The intent, the plan, and the code reach the leader together". `AGENTS.md` allows the plan to come with the code, and be accepted afterwards, in an agent run with no person present. Otherwise the code starts after the plan is accepted. The plan does not say which case applies.

Highest open severity: low
