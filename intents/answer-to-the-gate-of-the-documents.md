# Intent: a change request of a run does not stay not ready for the gate of the documents: an answer of the agent changes the document or gives the reason

Work item: #205. Approval: the leader approved, on 2026-12-02, that each fault that a first run of an adopter
shows comes before other work of this milestone. The change request that adds this file is merged under her
rule for the change requests of this milestone.

## Goal

When the gate of the documents fails for the change request of a run, an answer of the agent answers the
fault: it changes the necessary document that the change made stale, or it gives the reason in one line. The
change request does not stay not ready with a fault that no agent read.

## The fault

The first run of an adopter on the version 0.3.45 changed a file under a code path. It changed no necessary
document and wrote no line `No document change: <reason>`. The verdict was not ready from the first commit to
the last. Four runs of an agent worked on the change request. None read the failed gate: an answer reads the
reports of the two reviewers, and it can add only lines of dropped findings to the text.

## In scope

- The decision on an answer says whether the gate of the documents fails for the change request.
- The workflow `run` and its template give that line to the brief of the developer of an answer.
- The brief of an answer, and the brief of the answer on the small points, name the fault and the two ways to
  answer it.
- The script puts one line `No document change:` of the answers into a text that holds none, with the words
  that name the agent. A text that holds such a line gets no second one.
- With no open finding and no small point of a reviewer, the fault alone starts the answer on the small
  points, one time.
- The reviewer of the code still judges a stale document in each round: this work item changes no rule of
  that reviewer.
- `docs/contract.md` and the decision E26 in `docs/decisions.md` say the rules. `docs/product.md` says the
  rule in one sentence, and one sentence of it that was stale since the version 0.3.45 is corrected. Both
  manifests name the version 0.3.48.
- The product test holds the scenario "the gate of the documents".
- A person made this change: the boundary closes the scripts and the workflows to a run with no person.

## Out of scope

- A second turn of the developer in the first run, before the change request exists.
- An answer to another gate. A failed check shows in the results that the reviewers read.
- A check by a script that the reason of the line is true.
- A second answer for the fault after the answer on the small points ran: a person decides then.
- The answer of the planner: the planner changes the intent only.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The decision on an answer says whether the gate of the documents fails. With no open finding and no small
   point, the fault alone starts the answer on the small points, and not a second time. With a reason in the
   text, or with a changed necessary document, the decision names no fault.
   test: `tests/test_answer_to_the_gate_of_the_documents.py::Decision.test_the_decision_names_the_fault_and_the_fault_starts_an_answer`
2. With the flag, the brief of an answer and the brief of the answer on the small points name the fault, the
   two ways to answer it, and the form of the line. Without the flag they do not.
   test: `tests/test_answer_to_the_gate_of_the_documents.py::Brief.test_the_brief_names_the_fault_and_the_two_ways`
3. A line `No document change:` of the answers goes into a text that holds none, with the words that name the
   agent, and the gate reads it there. An answer with this line alone is an answer. A text that holds a
   reason gets no second one.
   test: `tests/test_answer_to_the_gate_of_the_documents.py::Text.test_the_line_of_the_reason_reaches_the_text`
4. The workflow `run` and its template give the line of the decision to the brief of the developer.
   test: `tests/test_answer_to_the_gate_of_the_documents.py::Workflow.test_the_workflow_gives_the_fault_to_the_brief`
5. The documents say the rules, the decisions hold the row E26, and both manifests name one version, 0.3.48
   or later.
   test: `tests/test_answer_to_the_gate_of_the_documents.py::Texts.test_the_documents_and_the_version`
6. The scenario "the gate of the documents" of the product test: through the commands `charter-gate` and
   `charter-run` of the plugin, the fault alone starts the answer on the small points, the brief of that
   answer names the fault, the text of the change request gets the line, and with that line the gate passes
   and the decision names no fault.
   command: `python3 tests/product.py`

## Manual checks

1. The author reads the first change request of a run of an adopter on this version whose first commit fails
   the gate of the documents: an answer changed a necessary document or wrote the line, and the verdict of
   the last commit is ready. It is not automatic: whether an agent answers the fault is a fact of a model
   run on the code host, and no test of this repo starts one.
