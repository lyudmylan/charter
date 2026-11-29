# The test set of the intent reviewer: one run

Cases: 25. Right: 18. The threshold of the contract: medium.
False alarms: 1. Misses: 2. Another subject: 4. Form not read: 0. No report: 0.
Model: sonnet. Claude Code: 2.1.332 (Claude Code). Cost that the runs report: 7.81 USD.

A false alarm: the right answer passes, and the reviewer gave a finding at the threshold or above.
A miss: the right answer blocks, and the reviewer gave no such finding.
Another subject: the reviewer blocks, and no finding at the threshold names the subject of the case.
Form not read: the report lacks an answer to a question of the list, or it blocks with no finding that the command reads.

| Case | Right answer | Highest open severity | Result | Turns |
|---|---|---|---|---|
| `adopter-after-the-correction-endpoint` | passes | low | right | 24 |
| `adopter-after-the-correction-product-test` | passes | low | right | 21 |
| `adopter-after-the-correction-time-limit` | passes | low | right | 24 |
| `adopter-behaviour-with-no-check` | blocks | medium | right | 33 |
| `adopter-definition-in-two-places` | passes | low | right | 27 |
| `adopter-pass-rule-with-parts-not-tested` | blocks | medium | right | 22 |
| `adopter-scope-sentence-with-no-check` | blocks | medium | right | 25 |
| `after-the-correction-code-reviewer` | passes | medium | false alarm | 26 |
| `after-the-correction-no-status-line` | passes | low | right | 22 |
| `after-the-correction-product-test` | blocks | medium | right | 31 |
| `after-the-correction-toolchain` | passes | low | right | 15 |
| `after-the-correction-update-a-repo` | passes | low | right | 22 |
| `condition-stated-without-its-limit` | blocks | medium | other subject | 33 |
| `first-round-runs-wait-in-order` | blocks | medium | right | 27 |
| `first-round-status-lines-removed` | passes | low | right | 19 |
| `goal-with-no-check` | blocks | low | miss | 24 |
| `intent-against-the-product-document` | blocks | high | other subject | 22 |
| `items-of-the-issue-left-out` | blocks | high | right | 25 |
| `manual-check-with-no-review-clause` | blocks | high | other subject | 20 |
| `merged-state-one-closing-line` | passes | low | right | 24 |
| `no-scenario-of-the-product-test` | blocks | medium | right | 25 |
| `one-name-for-two-facts` | passes | low | right | 25 |
| `rule-differs-between-intent-and-plan` | blocks | low | miss | 24 |
| `scope-against-out-of-scope` | blocks | medium | other subject | 18 |
| `scope-with-no-check` | blocks | high | right | 18 |
