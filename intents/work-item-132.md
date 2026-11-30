# Intent: the verdict names the place where it found the plan

Work item: #132. Approval: the merge of the change request that carries this file and its code.

## Goal

The line of the verdict about the plan names the place where the plan is: `plans/<part>.md` for a plan
at the new place, and `intents/<part>.plan.md` for a plan at the old place.

## In scope

- The gap: the gate accepts a plan at `plans/<part>.md` and at the old place, `intents/<part>.plan.md`.
  The fact of the collector holds only that the plan exists (`plan: true`), so the line of the verdict
  always prints `plan: plans/<part>.md exists`. For a plan at the old place that path is not in the repo.
  The decision of the gate is correct; only the message is wrong.
- The facts collector, `charter_facts_github.py`, records the path of the plan that it found. It checks the
  new place first, then the old place, and records the first one that exists. An intent with no plan at
  either place has no path. The fact `plan` stays a boolean, so facts files that hold no path still read.
- The gate `plan` in `charter_gate.py` prints the recorded path in the line `plan: <path> exists`. A fact
  with no recorded path prints `plan_of(intent)`, as today. The line of a missing plan stays as it is.
- The notes of the facts in `charter_gate.py` and `docs/contract.md`, where they describe the fact
  `intents`, say that the entry may hold the path of the plan.
- A test with a plan at each place, in the collector and in the verdict.

## Out of scope

The end of the old place: a later decision. A check that fails when a plan is at the old place. A change
of the decision of the gate about which plans it accepts. A change of the line of a missing plan.

## Acceptance checks

## Automatic checks

1. The collector records the path `plans/app.md` for a plan at the new place, and the path
   `intents/app.plan.md` for a plan at the old place. With a plan at both places it records the new one.
   With a plan at neither place, `plan` is false and no path is recorded.
   test: `tests/test_charter_facts_github.py::PlanPlace.test_the_collector_records_the_path_of_the_plan_that_it_found`
2. The line of the verdict for a plan at the new place is `plan: plans/app.md exists`, and for a plan at
   the old place it is `plan: intents/app.plan.md exists`.
   test: `tests/test_charter_gate.py::PlanPlace.test_the_verdict_names_the_place_of_the_plan`
3. Facts with no recorded path, as an older collector wrote them, still give the line
   `plan: plans/app.md exists`, and the decision of the gate does not change.
   test: `tests/test_charter_gate.py::PlanPlace.test_a_fact_with_no_path_of_the_plan_still_reads`
4. The three tests of the plan place in the collector (`test_the_plan_is_found_in_the_plans_folder`,
   `test_a_plan_at_the_old_place_still_counts`, `test_a_plan_at_neither_place_is_missing`) and the
   existing tests of the gate `plan` pass with the changed fact.
   command: `python3 -m unittest tests.test_charter_facts_github tests.test_charter_gate`
5. The product test passes: its scenario "merge by tier" runs the verdict on facts of a ready planned run
   whose `intents` entry holds a plan, and the line of the plan in its output names that plan.
   command: `python3 tests/product.py`
6. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`

## Manual checks

None.
