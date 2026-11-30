# Plan: the evidence record says which contract it read (#127)

Steps:
1. `charter/scripts/charter_gate.py`: the five messages of the product test line end with
   ` (contract of the main branch)`. The readiness does not change.
2. `docs/contract.md`: the part on the product test names the suffix and says that the job `product` reads the
   contract of the change, so a line and that job can differ on a change request that changes `checks.product`.
3. Both manifests: version 0.3.37.
4. `tests/product.py`: the scenario "steps" expects the suffix.

Not changed: `intents/work-item-127.md`, the intent of this item, approved in the Plan phase.

Tests (`tests/test_product.py`):
- `Verdict.test_the_line_names_the_commands_or_the_reason`: five cases, the suffix and the readiness.
- `Verdict.test_the_record_holds_the_state_and_the_reason`: the record holds the line with the suffix.
- `Verdict.test_a_change_of_checks_product_is_read_from_the_main_branch`: new.
- `Texts.test_the_document_names_the_contract_of_the_line`: new.
