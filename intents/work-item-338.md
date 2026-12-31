# Intent: a change request whose reports are below the threshold is ready with no further answer, and a fault of the documents gate starts an answer of its own

Work item: #338, the second part of the epic #331, after the part on the reviewers (#337). Approval: the merge of the
change request that carries this file and its code, by the leader, the approver of the high tier of the scripts and the
tests. The issue named no intent when this file was written; this change request adds the line `Intent:` to it, as a
planned run does.

## Goal

A change request whose newest reports are below the threshold is ready with no further answer of the agent. No answer
on the small points starts, on the code host and in the verdict of a local run. A fault of the documents gate, which
today starts through the answer on the small points, starts an answer of the developer of its own.

## In scope

- The decision on an answer, `answer_state` and `answer_of` of `charter/scripts/charter_gate.py`:
  - When each reviewer that takes part has its newest report on the head commit below the threshold, and the gate of
    the documents passes, no answer starts, for the factory and for a person, with the reason of today
    `no answer: no reviewer has an open finding at <threshold> or above`. A report at `low` starts nothing.
  - No decision is the answer on the small points: the messages `answer_small`, `answer_small_no_limit`, and
    `answer_small_done` go away. The command `answer` still prints the line `small=false` on each start, so the
    workflow `run` of today, which reads that output, takes none of its steps of the small points.
  - When no finding at the threshold is open (each newest report below it) and the gate of the documents fails, one
    answer of the developer starts: the answer of the documents. Its conditions are the ones of the answer on the
    small points of today: each reviewer that takes part is below the limit of rounds (`review.loop`), no newest
    report of the reviewer of the code names a changed file that it did not read, the factory answered the head
    commit not before, and no answer of the documents ran on this change request before, also for a start by a
    person. Its round is the round of today's answer on the small points. Its reason names the gate of the documents,
    for example `answer: round <n> of <limit>, closed below <threshold>: the gate of the documents fails`, and it
    prints `documents=true`, so the workflow of today gives `--documents` to the brief, and the brief of the answer
    names the fault (`DOCUMENTS_FAULT` of `charter_run.py`, as today).
  - A second fault of the documents gate on the same change request, after an answer of the documents ran, starts no
    answer: the reason says that the answer of the documents ran on this change request already, and a person
    decides. With an open loop, the answer of that loop names the fault in its brief, as today.
  - Which answer is an answer of the documents: an answer of an agent on the change request that ran while each
    reviewer that takes part had its newest report before that answer below the threshold. A new fact of the facts
    file says it, one item for each comment of an answer of an agent (the marker of a run and the line
    `Answered commit:`), oldest first; each item holds the severity line of the newest report of the reviewer of
    intents and of the reviewer of the code before that comment, a key absent when that reviewer had no report before
    it. The plan names the fact and its form. The gate reads an answer of the documents as ran when one item holds,
    for each reviewer that takes part, a severity below the threshold. A value of the fact in another form ends the
    command with the code 2 and names the fact, as for the other facts. A facts file with no such fact holds no such
    answer. No workflow file and no new option of a workflow step is needed for it: the facts collector derives it
    from the comments that it reads today.
- `small_points_at_limit` of `charter_gate.py`, its message `small_not_started`, the wait `merge_small_first` of the
  merge by the verdict, and the fact `small_points_answered` (`FACT_SMALL_POINTS`) and its check of the form go away.
  The verdict prints no line on the small points, and the merge by the verdict does not wait for an answer on the
  small points. A facts file of an older collector that still holds `small_points_answered` is read with no error, and
  the key changes nothing. The functions `answer_at_limit` and `answer_person_stop` give the same result as today for
  each open loop.
- `charter/scripts/charter_facts_github.py`: the function `small_points_answered`, its pattern `SMALL_POINTS_LINE`, and
  the fact that it writes go away; the collector writes the new fact of the answers above, when it read the comments,
  as it writes `answered_commits` today.
- The local run, `charter/scripts/charter_local.py`, follows:
  - The facts of the decision and of the verdict of a local run hold no `small_points_answered`, and hold the new fact
    of the answers, from the records of its answers and its reports of the code review.
  - With each newest report below the threshold and no fault of the documents gate, `charter-local --answer` starts no
    agent and ends with the code 0 and the reason of the closed loops; the message `small_at_limit` at the limit of
    rounds goes away, as the decision gives no answer on the small points to hold back.
  - A fault of the documents gate with no open finding starts the answer of the documents, one time, as on the code
    host, and the brief of that answer names the fault.
  - The round for the small points of a local run, `review.small_points`, stays as a field with its values. With
    `list`, the local run still writes the points of a newest report below the threshold into `small-points.md` one
    time and starts no agent for them, as the scenario "the list of the small points of a local run" shows; a fault of
    the documents gate under `list` still goes to a person, as decision B36 says. The plan names how the local run
    tells this case, now that the decision gives no answer on the small points.
- The documents:
  - `docs/product.md`: the sentences on the answer of the small points after the loop (the part of the answers, near
    "small points get one answer after the loop closes") say that a change request whose newest reports are below the
    threshold is ready with no further answer, and that a fault of the documents gate starts one answer of its own.
  - `docs/contract.md`: the part "The answer on the small points" and the other sentences that say the answer on the
    small points starts, waits the merge, or prints a line of the verdict (the decision of an answer, the gate of the
    documents, the merge by the verdict, and the program of a local run) follow the new rule; the commands `--small`,
    `moved`, and `small` stay described as commands that no decision reaches.
  - `docs/decisions.md`: a new row E42 in the group E, after E41, dated 2026-12-31: a change request whose newest
    reports are below the threshold is ready with no further answer; no answer on the small points starts; a fault of
    the documents gate with no open finding starts one answer of the developer, one time for each change request,
    under the limit of rounds. It names the parts of the rows that it replaces: the start of the answer on the small
    points by the fault (E26), the wait of the merge (E23 and C12), the answer on the small points at the limit (E28
    and B20); and the reason names the epic #331.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  version 0.5.30: the change asks nothing new of an adopter, and the last digit rises (decision D20).
- The tests of today that pin the answer on the small points of the decision or of the verdict change to the new rule,
  each to a check of this intent: among them `tests/test_small_points.py`, `tests/test_answer_to_the_gate_of_the_documents.py`,
  `tests/test_points_of_the_reviews.py`, `tests/test_unread_files.py`, `tests/test_reviewer_judges_tests_and_drops.py`,
  `tests/test_small_points_of_the_local_run.py`, `tests/test_small_points_round_off_of_a_local_run.py`, and
  `tests/test_charter_facts_github.py`; the plan names each one. The tests of the commands `--small`, `moved`, and
  `small` of the scripts, and the tests of the workflow files, stay.
- A new test file `tests/test_ready_below_the_threshold.py`.
- The product test, `tests/product.py`:
  - The scenario "small points": with the reviewer of the code closed at `low` on the head commit, the decision prints
    `start=false`, no `small=true`, and the reason of the closed loops; the verdict of the same facts names no answer
    on the small points. Its steps that call the command `outcome --small` and `moved` may stay, as the commands stay.
  - The scenario "the gate of the documents": the fault alone starts the answer of the documents, `start=true`,
    `small=false`, `documents=true`, and a reason that names the gate of the documents; the brief, written with
    `--documents` and without `--small`, names the fault; the text gets the line `No document change:` through `body`
    without `--small`; with that line the gate passes and the decision names no fault; and with the fault and the new
    fact holding an answer below the threshold, the decision starts none.
  - The scenario "the answer at the limit": its last step, the newest report below the threshold at the limit for a
    person, starts no answer and names no answer on the small points.
  - The scenario "the answers of a local run": its step of the small points at the limit ends with the loops closed,
    no agent started, and no answer on the small points named.
  - The other scenarios stay as they are and pass, also "a point left on the intent" and "the list of the small points
    of a local run".

## Out of scope

- The commands `--small`, `moved`, and `small` of the scripts, the brief `SMALL_BRIEF` of both scripts, the line
  `Small points:` that the commands write, and the issue of the small points of a milestone: they stay until the
  workflow files call them no more. After this part, no step of a workflow reaches them, because the decision prints
  `small=false` on each start.
- The removal of the round for the small points of a local run, `review.small_points`, and of its field in the schema
  and the templates of a contract: a later part.
- The workflow files, `.github/**` and the templates of a workflow under `charter/templates/*.yml`, and `AGENTS.md` and
  its template `charter/templates/AGENTS.md`: the part for a person.
- A change of `charter.toml`, `CLAUDE.md`, or a file under `intents/`, `.github/`, or `.claude/`: a run with no person
  does not change them.
- An answer to another gate than the gate of the documents.
- The prototype mode of a local run: it has no answer on the small points today.
- The eval cases of the skills under `evals/`: a case runs a model, and a run of an agent has no network.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The automatic checks run no model and call no code host.

## Automatic checks

1. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
2. With each newest report at `low` on the head commit and no other fault, the decision starts no answer, for the
   factory and for a person, prints no `small=true`, and gives the reason of the closed loops; the verdict of the same
   facts is ready, prints no line on the small points, and the merge by the verdict of a tier whose approver is
   `agent` does not wait; at the limit of rounds the result is the same; a facts file that holds
   `small_points_answered` gives the same result.
   test: `tests/test_ready_below_the_threshold.py::Decision.test_reports_below_the_threshold_start_no_answer`
   test: `tests/test_ready_below_the_threshold.py::Verdict.test_reports_below_the_threshold_are_ready_and_name_no_answer`
3. With no open finding and a fault of the documents gate, the decision starts one answer of the developer, with
   `small=false`, `documents=true`, and a reason that names the gate of the documents; it starts none at the limit of
   rounds, none with a changed file that the reviewer of the code did not read, and none when the new fact holds an
   answer that ran below the threshold, also for a person; with an open loop the answer of that loop starts as today;
   a value of the new fact in another form ends with the code 2.
   test: `tests/test_ready_below_the_threshold.py::Decision.test_a_fault_of_the_documents_gate_starts_one_answer`
   test: `tests/test_ready_below_the_threshold.py::Decision.test_a_second_fault_on_the_same_change_request_starts_none`
4. The facts collector writes no `small_points_answered`, and writes the new fact: one item for each comment of an
   answer of an agent, with the severity of the newest report of each reviewer before it; a comment of another account
   gives no item.
   test: `tests/test_ready_below_the_threshold.py::Facts.test_the_collector_reads_the_reports_before_each_answer`
5. In a local run, the facts hold no `small_points_answered` and hold the new fact; with each newest report at `low`
   and no fault, `charter-local --answer` starts no agent and ends with the code 0; a fault of the documents gate with
   no open finding starts one answer whose brief names the fault, and not a second one; with `review.small_points =
   "list"`, the points still go into `small-points.md` one time and a fault of the documents gate goes to a person.
   test: `tests/test_ready_below_the_threshold.py::Local.test_a_local_run_follows_the_new_rule`
6. `charter_gate.py` holds no `small_points_at_limit`, no message `small_not_started`, `merge_small_first`,
   `answer_small`, or `answer_small_done`, and no `FACT_SMALL_POINTS`; `charter_facts_github.py` holds no
   `small_points_answered`.
   test: `tests/test_ready_below_the_threshold.py::Code.test_the_parts_of_the_small_points_are_gone`
7. `docs/product.md` and `docs/contract.md` say that a change request whose newest reports are below the threshold is
   ready with no further answer and that a fault of the documents gate starts one answer of its own;
   `docs/decisions.md` holds the row E42 after E41, dated 2026-12-31, that names E26, E23, C12, E28, and B20; both
   manifests name one version, 0.5.30 or later.
   test: `tests/test_ready_below_the_threshold.py::Documents.test_the_documents_and_the_version`
8. The product test passes, with the scenarios "small points", "the gate of the documents", "the answer at the limit",
   and "the answers of a local run" on the new rule, and the scenario "the gate of the documents" showing the start of
   the answer of the documents with `small=false` and `documents=true`.
   command: `python3 tests/product.py`

## Manual checks

9. In the test repo, one change request of a run whose newest reports end at `low` is ready with no further answer,
   and one whose code changes with no necessary document and no reason gets one answer of the documents, which changes
   the document or writes the line `No document change:`; once on the code host and once in a local run.
   who: the leader. Not automatic: only a run of a model on a real change request shows the answers, and a run of an
   agent has no network and no code host.
