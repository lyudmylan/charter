# Plan: work item 132

Steps:
1. `charter_gate.py`: add the key `plan_path` of an `intents` entry (optional string); the gate `plan` prints
   `plan: <plan_path> exists`, or `plan_of(intent)` when the entry holds none. Update the note of the fact.
2. `charter_facts_github.py`: the collector asks the new place, then the old place, and keeps the first path
   found; `build_facts` writes `plan_path` for a string and leaves it out for none. `plan` stays a boolean.
3. `docs/contract.md`: the field `intents` may hold `plan_path`.
4. Tests: the collector (plan at each place, both, neither), the verdict (a path at each place, a fact with no
   path); the product test's merge facts hold a `plan_path` and its output must name it.

Files: charter/scripts/charter_gate.py, charter/scripts/charter_facts_github.py, docs/contract.md,
tests/test_charter_facts_github.py, tests/test_charter_gate.py, tests/product.py.
