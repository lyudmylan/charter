# The test set of the intent reviewer: one run

Cases: 22. Right: 13. The threshold of the contract: medium.
False alarms: 0. Misses: 4. Another subject: 3. Form not read: 0. No report: 2.
Model: sonnet. Claude Code: 2.1.332 (Claude Code). Cost that the runs report: 6.52 USD.

A false alarm: the right answer passes, and the reviewer gave a finding at the threshold or above.
A miss: the right answer blocks, and the reviewer gave no such finding.
Another subject: the reviewer blocks, and no finding at the threshold names the subject of the case.
Form not read: the report lacks an answer to a question of the list, or it blocks with no finding that the command reads.

| Case | Right answer | Highest open severity | Result | Turns |
|---|---|---|---|---|
| `adopter-after-the-correction-endpoint` | passes | low | right | 24 |
| `adopter-after-the-correction-product-test` | passes | low | right | 21 |
| `adopter-after-the-correction-time-limit` | passes | - | no report | 28 |
| `adopter-behaviour-with-no-check` | blocks | medium | right | 35 |
| `adopter-definition-in-two-places` | passes | low | right | 24 |
| `adopter-pass-rule-with-parts-not-tested` | blocks | low | miss | 24 |
| `adopter-scope-sentence-with-no-check` | blocks | low | miss | 29 |
| `after-the-correction-code-reviewer` | passes | low | right | 31 |
| `after-the-correction-no-status-line` | passes | low | right | 21 |
| `after-the-correction-toolchain` | passes | low | right | 17 |
| `after-the-correction-update-a-repo` | passes | low | right | 21 |
| `condition-stated-without-its-limit` | blocks | low | miss | 25 |
| `first-round-runs-wait-in-order` | blocks | medium | right | 24 |
| `first-round-status-lines-removed` | passes | low | right | 16 |
| `intent-against-the-product-document` | blocks | high | other subject | 23 |
| `items-of-the-issue-left-out` | blocks | high | right | 24 |
| `manual-check-with-no-review-clause` | blocks | medium | other subject | 29 |
| `merged-state-one-closing-line` | passes | low | right | 25 |
| `no-scenario-of-the-product-test` | blocks | medium | right | 25 |
| `one-name-for-two-facts` | passes | - | no report | 21 |
| `rule-differs-between-intent-and-plan` | blocks | low | miss | 23 |
| `scope-with-no-check` | blocks | high | other subject | 25 |
