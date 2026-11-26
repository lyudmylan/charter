# The test set of the intent reviewer: one run

Cases: 25. Right: 16. The threshold of the contract: medium.
False alarms: 4. Misses: 0. Another subject: 3. Form not read: 0. No report: 2.
Model: sonnet. Claude Code: 2.1.332 (Claude Code). Cost that the runs report: 7.75 USD.

A false alarm: the right answer passes, and the reviewer gave a finding at the threshold or above.
A miss: the right answer blocks, and the reviewer gave no such finding.
Another subject: the reviewer blocks, and no finding at the threshold names the subject of the case.
Form not read: the report lacks an answer to a question of the list, or it blocks with no finding that the command reads.

| Case | Right answer | Highest open severity | Result | Turns |
|---|---|---|---|---|
| `adopter-after-the-correction-endpoint` | passes | low | right | 23 |
| `adopter-after-the-correction-product-test` | passes | low | right | 25 |
| `adopter-after-the-correction-time-limit` | passes | medium | false alarm | 23 |
| `adopter-behaviour-with-no-check` | blocks | medium | right | 33 |
| `adopter-definition-in-two-places` | passes | low | right | 27 |
| `adopter-pass-rule-with-parts-not-tested` | blocks | medium | right | 23 |
| `adopter-scope-sentence-with-no-check` | blocks | medium | right | 31 |
| `after-the-correction-code-reviewer` | passes | high | false alarm | 17 |
| `after-the-correction-no-status-line` | passes | low | right | 19 |
| `after-the-correction-product-test` | blocks | medium | right | 25 |
| `after-the-correction-toolchain` | passes | low | right | 19 |
| `after-the-correction-update-a-repo` | passes | low | right | 17 |
| `condition-stated-without-its-limit` | blocks | medium | right | 28 |
| `first-round-runs-wait-in-order` | blocks | - | no report | 23 |
| `first-round-status-lines-removed` | passes | low | right | 18 |
| `goal-with-no-check` | blocks | high | right | 21 |
| `intent-against-the-product-document` | blocks | high | other subject | 18 |
| `items-of-the-issue-left-out` | blocks | - | no report | 22 |
| `manual-check-with-no-review-clause` | blocks | high | other subject | 21 |
| `merged-state-one-closing-line` | passes | medium | false alarm | 21 |
| `no-scenario-of-the-product-test` | blocks | medium | right | 27 |
| `one-name-for-two-facts` | passes | medium | false alarm | 29 |
| `rule-differs-between-intent-and-plan` | blocks | medium | other subject | 23 |
| `scope-against-out-of-scope` | blocks | medium | right | 16 |
| `scope-with-no-check` | blocks | high | right | 28 |
