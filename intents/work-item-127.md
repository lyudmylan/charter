# Intent: the evidence record says which contract it read

Work item: #127. Approval: a person merges the change request that adds this file.

## Goal

The evidence record says which contract it read, so that a line of it does not contradict a check of the same
change request.

## In scope

- The choice: the line on the product test names the contract of the main branch in each case, not only when
  the contract of the change gives another answer. The verdict does not read the contract of the change, so it
  cannot know whether the two differ; one rule for each line needs no such knowledge.
- Each line of the verdict on the product test ends with ` (contract of the main branch)`: `passed`,
  `not passed`, `not reported`, `none, the contract says: <the reason>`, and `none, the contract names no
  product test`. The text is one message of `charter/scripts/charter_gate.py`, and the evidence record holds
  the same line among its reasons.
- The readiness of the verdict does not change: no line gets a new effect.
- `docs/contract.md` names the suffix in the part on the product test, and says that the job `product` reads
  the contract of the change, so a line and that job can differ on a change request that changes
  `checks.product`. Both manifests get the next version of the scripts.
- A test with a change request that changes `checks.product`: the contract of the main branch names a reason
  and no command, the contract of the change names the commands, the check `product` passes, and the line
  says the reason and names the main branch.

## Out of scope

- Which contract the verdict reads: the main branch, as today.
- A line that compares the two contracts, or that names the contract of the change.
- Other lines of the evidence record.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. Each line of the verdict on the product test names the contract of the main branch, in each of the five
   cases, and the readiness of each case is as before.
   test: `tests/test_product.py::Verdict.test_the_line_names_the_commands_or_the_reason`
2. The evidence record holds the line with the suffix among its reasons.
   test: `tests/test_product.py::Verdict.test_the_record_holds_the_state_and_the_reason`
3. For a change request that changes `checks.product`, with the contract of the main branch that names a
   reason and the check `product` that passed, the line says `none, the contract says: <the reason>` and names
   the main branch, so a reader sees which contract it read.
   test: `tests/test_product.py::Verdict.test_a_change_of_checks_product_is_read_from_the_main_branch`
4. `docs/contract.md` names the suffix and the difference with the job `product`, and both manifests name the
   new version.
   test: `tests/test_product.py::Texts.test_the_document_names_the_contract_of_the_line`
5. The scenario "steps" of the product test, whose verdict on a repo of the setup prints the line of the
   product test, shows the suffix.
   command: `python3 tests/product.py`

## Manual checks

None.
