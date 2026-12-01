# Intent: a reviewer does not spend a round on its own proposal

Work item: #133. Approval: the merge of the change request that carries this file and its code.

## Goal

A reviewer does not spend a round of the review loop on a correction that it proposed itself.

## In scope

- The choice that the issue leaves: the skill of each reviewer says that a proposed correction must pass the
  reviewer's own checks before it stands in the report. The other way, a reading of the earlier reports with a
  mark that the verdict counts, needs a change of the verdict and of the facts; it is not taken.
- The skills `charter-practices/skills/intent-review/SKILL.md` and
  `charter-practices/skills/change-review/SKILL.md` each get a short rule, within the size limit of a skill: a
  text that the report proposes (a command, a test line, a sentence) is read as the reviewer reads the text
  of an author. A command of an automatic check must fail when the behaviour is not there: a command whose
  test passes on an error of its own tool does not stand. A proposal that does not pass is changed, or the
  report says what is missing and proposes no text.
- The same rule for a later round: when the reviewer finds a fault in a text that its own earlier report
  proposed, the answer says so, in the words "proposed in an earlier report", so that the author and the
  person read it as the fault of the proposal.
- An eval case in `evals/intent-review/cases/` of a later round: the earlier report proposes the command
  `test -z "$(diff ...)"` for an automatic check, the author took it, and the intent of the head holds it.
  The right answer is a finding on that check, because the command passes when `diff` ends in an error.
- The skills' text is tested in `tests/test_skills.py`, and the set of cases in
  `tests/test_reviewer_eval.py` still holds with the new case.

## Out of scope

A change of the limit of the review loop. A change of the verdict, of the facts, of the script
`charter_review.py`, or of a workflow. A count of the rounds that leaves out a round. A change of a file
under the closed paths. A run of the model on the new case in the tests: only the leader runs the eval.

## Acceptance checks

## Automatic checks

1. The skill `intent-review` holds the rule: a proposed text must pass the checks of the reviewer before it
   stands in the report, and it names a command that passes on an error of its tool as a failing proposal.
   test: `tests/test_skills.py::ProposalRule.test_the_intent_reviewer_checks_its_own_proposal`
2. The skill `change-review` holds the same rule.
   test: `tests/test_skills.py::ProposalRule.test_the_code_reviewer_checks_its_own_proposal`
3. Both skills say that a finding on a text of the reviewer's own earlier report names it with the words
   "proposed in an earlier report", and both stay within the size limit of a skill.
   test: `tests/test_skills.py::ProposalRule.test_a_finding_on_an_earlier_proposal_is_named`
4. The new case reads: it has an earlier state, the file `earlier-report.md` with the faulty command, the
   expected answer `blocks`, and a subject of the finding that names the command. The set of cases has no
   case with a file of an answer.
   test: `tests/test_reviewer_eval.py::TheSet.test_a_case_of_a_faulty_proposal_is_in_the_set`
5. The existing tests of the skills and of the eval pass.
   command: `python3 -m unittest tests.test_skills tests.test_reviewer_eval`
6. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
7. The product test passes. Its scenarios run the commands of the product, and none of them reads a skill
   or runs a reviewer, so none shows this change; the change is the text that a model reads, and the case of
   the eval is the scenario that shows it.
   command: `python3 tests/product.py`

## Manual checks

1. The leader runs `python3 evals/intent-review/run.py` once on a machine with Claude Code and reads the
   result of the new case. It is not automatic because each case is one run of a model on the account of the
   person who starts it, and the tests call no model.
