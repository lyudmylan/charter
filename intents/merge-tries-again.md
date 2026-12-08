# Intent: the step of the merge tries again when the code host refuses the merge in the first seconds

Work item: #221. Approval: the leader approved, on 2026-12-02, that each fault that a first run of an adopter
shows comes before other work of this milestone. The change request that adds this file is merged under her
rule for the change requests of this milestone.

## Goal

A change request that the verdict merges does not stay open because the code host refused the merge in the
first seconds after the check "verdict". The step of the merge tries again after a short wait.

## The fault

In a series of work items of an adopter on the version 0.3.55, the verdict decided `merge: the verdict
merges`, and its step of the merge failed some seconds later: "the base branch policy prohibits the merge".
Each check was green. No other run of the verdict came after it, so the change request stayed open with a red
run, and the series of the milestone stood still with no line for the leader. Some minutes later the merge
state was clean, and a start of the workflow `verdict` by hand, with no other change, merged the change
request. The step writes the check "verdict" and calls the merge in the same run, and the rules of the main
branch require that check. The state of a required check can reach those rules some seconds late.

## In scope

- The step "Merge, for a tier whose approver is agent" of the workflow `verdict` tries the merge up to four
  times. After a refusal it prints the number of the next try and waits 20 seconds.
- Each try is the same call, with the commit that the verdict read. A push after the verdict is never merged.
- After the fourth refusal the step fails. Its line says that a person merges, or starts the workflow
  `verdict` by hand.
- The template of the workflow holds the same step, so the setup step and the update of a repo write it.
- `docs/contract.md` says the rule. Both manifests name the version 0.3.56.
- The product test shows that the workflow of a new repo holds the tries.
- A person made this change: the boundary closes the workflows to a run with no person.

## Out of scope

- A change request whose merge the code host refuses for longer than one minute, as after an incident of the
  code host.
- A check of the factory for a change request that stays open after a verdict that merges.
- A change of the cases in which the verdict merges.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. After one, two, or three refusals the step waits 20 seconds before each new try, calls the merge again with
   the same commit, and ends with success when the code host takes the merge. With no refusal it calls one time
   and waits no time.
   test: `tests/test_merge_tries_again.py::Step.test_the_step_tries_again_after_a_refusal`
2. A code host that refuses each call gets four calls and three waits. The step then fails and says what a
   person can do.
   test: `tests/test_merge_tries_again.py::Step.test_the_fourth_refusal_fails_the_step`
3. The script holds one call of the merge, with the commit that the verdict read, and the step is the same
   text in the workflow and in its template.
   test: `tests/test_merge_tries_again.py::Step.test_each_try_names_the_commit_and_the_two_files_agree`
4. The contract document says the rule, and both manifests name one version, 0.3.56 or later.
   test: `tests/test_merge_tries_again.py::Texts.test_the_document_and_the_version`
5. The product test: the workflow `verdict` that the command `charter-setup` of the plugin writes into a new
   repo holds the loop of the tries and the wait, in the step "the merge tries again, the workflow of a new
   repo".
   command: `python3 tests/product.py`

## Manual checks

1. The author reads the first run of the workflow `verdict` on the code host, in an adopter on this version,
   whose log holds the line `the code host refused the merge: try 2 of 4`: a later try merges the change
   request, and the run ends with success. It is not automatic: the late state of a required check is a fact
   of the code host, and no test of this repo calls it.
