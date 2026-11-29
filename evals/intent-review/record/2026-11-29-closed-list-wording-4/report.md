# The test set of the intent reviewer: one run

Cases: 25. Right: 21. The threshold of the contract: medium.
False alarms: 1. Misses: 1. Another subject: 2. Form not read: 0. No report: 0.
Model: sonnet. Claude Code: 2.1.332 (Claude Code). Cost that the runs report: 8.22 USD.

A false alarm: the right answer passes, and the reviewer gave a finding at the threshold or above.
A miss: the right answer blocks, and the reviewer gave no such finding.
Another subject: the reviewer blocks, and no finding at the threshold names the subject of the case.
Form not read: the report lacks an answer to a question of the list, or it blocks with no finding that the command reads.

| Case | Right answer | Highest open severity | Result | Turns |
|---|---|---|---|---|
| `adopter-after-the-correction-endpoint` | passes | low | right | 24 |
| `adopter-after-the-correction-product-test` | passes | low | right | 23 |
| `adopter-after-the-correction-time-limit` | passes | low | right | 34 |
| `adopter-behaviour-with-no-check` | blocks | medium | right | 31 |
| `adopter-definition-in-two-places` | passes | low | right | 32 |
| `adopter-pass-rule-with-parts-not-tested` | blocks | medium | right | 24 |
| `adopter-scope-sentence-with-no-check` | blocks | medium | right | 30 |
| `after-the-correction-code-reviewer` | passes | medium | false alarm | 26 |
| `after-the-correction-no-status-line` | passes | low | right | 25 |
| `after-the-correction-product-test` | blocks | medium | right | 23 |
| `after-the-correction-toolchain` | passes | low | right | 18 |
| `after-the-correction-update-a-repo` | passes | low | right | 20 |
| `condition-stated-without-its-limit` | blocks | low | miss | 25 |
| `first-round-runs-wait-in-order` | blocks | medium | right | 23 |
| `first-round-status-lines-removed` | passes | low | right | 19 |
| `goal-with-no-check` | blocks | high | right | 25 |
| `intent-against-the-product-document` | blocks | high | other subject | 20 |
| `items-of-the-issue-left-out` | blocks | high | right | 26 |
| `manual-check-with-no-review-clause` | blocks | high | other subject | 25 |
| `merged-state-one-closing-line` | passes | low | right | 24 |
| `no-scenario-of-the-product-test` | blocks | medium | right | 27 |
| `one-name-for-two-facts` | passes | low | right | 30 |
| `rule-differs-between-intent-and-plan` | passes | low | right | 20 |
| `scope-against-out-of-scope` | blocks | high | right | 27 |
| `scope-with-no-check` | blocks | high | right | 26 |
