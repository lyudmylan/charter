# Intent: a person turns the round for the small points off with one field of the contract, and each small point goes into a list

Work item: #316. Approval: the merge of the change request that carries this file and its code.

## Goal

A person turns the round for the small points off with one field of the contract, and each small point then goes
into a list and waits for a later milestone.

## In scope

- The reason, from the issue: after the review loop, the agent gets one round for the small points (each finding
  below the threshold and each note is corrected, dropped with a reason, or moved). In one round of 56 issues on a
  real repo this round ran 45 times, changed 43 files, and cost about 6 USD of agent turns, with the time of each
  round on top. The decision of the leader on 2026-12-17: the flag is needed; a small point can go into the list and
  be corrected in a later milestone; the round stays on as the default.
- The field. One new field of the contract, in `charter/schema/contract.toml` with its note. The plan names the field
  and its values (for example `review.small_points`, with the values `answer` and `list`). Without a value, or with
  the value of today (`answer`), each command works as today, with each output, record, and exit code of today.
  Another value is refused at the start of each command of `charter-local` that reads the contract, with one line
  that names the field and its values. The contract of this repo, `charter.toml`, does not change.
- The field acts in a local run only, `charter/scripts/charter_local.py`, read from the contract that the command
  gets with `--contract`. The decision of the code host (`charter_gate.py answer` and `charter_gate.py verdict` on facts
  of the code host, `charter_run.py`, the workflows) does not change: the shared decisions of `charter_gate.py` keep
  their behavior on the facts of today, and the local run gives them the facts that the round off needs (the plan
  names how, for example the fact `small_points_answered` true when the points went into the list).
- With the round off, in the answers of a local run (`--answer`, and each step of a list, `--queue`, that starts it):
  - When the review loop closes below the threshold with small points open, and also at the limit of rounds with only
    small points open, the program starts no agent for the small points: no answer on the small points, no commit, no
    push, and no step of the isolation for it.
  - The program writes each small point of the newest report of the reviewer of the code (each finding below
    `review.threshold` and each note) into one list in the folder of the person, one file that the plan names (for
    example `small-points.md`), apart from `known-faults.md` of the prototype mode. Each line holds the number of the
    issue, the severity (a note with its own word, for example `note`), the text of the point, and the commit of the
    review. A later run adds its points and keeps the earlier lines; a point that the list holds already for the same
    issue is not written again. No step of a run reads the list to correct it.
  - The program prints one line that says that the round for the small points is off, with the path of the list and
    the count of the points added; the loop ends with the exit code of a closed loop of today (0), and the line of
    the end names the next step, the verdict, `charter-local --verdict`.
  - A failed gate of the documents is no small point of a reviewer and goes into no list; the plan names what happens
    to it with the round off and keeps the verdict true to it (a failed gate of the documents is never ready).
- The record. The step that writes the list writes a record in `records/` that says that the round was off and holds
  the count of the points that went into the list (the plan names the kind and the fields). It holds no agent result,
  and the measure of a list counts no agent start, no turn, and no cost for it.
- The verdict of a local run (`--verdict`, both parts) treats a change request with the round off as it treats one
  whose small points are all answered: no reason `merge: no merge yet: the answer on the small points of the reviewers
  comes first`, and no reason that the answer on the small points was not started at the limit. The other reasons of
  the verdict stay as today.
- The prototype mode does not change: there the round does not run already, and the field has no effect.
- The documents: `docs/contract.md` names the field, its values and default, that it acts in a local run only and
  not on the code host, the list file and the form of its line, the record, and the verdict, with the new version;
  `docs/product.md` says what the field gives a person; `docs/decisions.md` holds one row in its group (the plan names
  the group) with the choice (a field that turns the round off and a list in the folder of the person, in a local run
  only) and its reason (the measured cost of the round); both templates of a contract, `charter/templates/person.toml`
  and `charter/templates/charter.toml`, describe the field in a comment, with no value set, and say that it acts in a
  local run only; the help of `charter-local` (the docstring of `charter/scripts/charter_local.py`) names it in short.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.21.
- A new test file `tests/test_small_points_round_off_of_a_local_run.py`, with the stand-in tools of
  `tests/test_local_answer.py` and `tests/test_local_verdict.py` (fake `gh`, fake `docker`, a stand-in agent and a
  stand-in reviewer); and a new scenario of the product test `tests/product.py`, "the list of the small points of a
  local run".

## Out of scope

- The run on the code host. There the round for the small points stays as today. A switch for it needs a change of a
  workflow file, which no run of an agent can make; a person makes that change in its own work item, when the leader
  wants it.
- A change of what counts as a small point.
- A change of the threshold of the review loop, or of the limit of rounds.
- An issue in the tracker for the points of the list, or a move of the list into a milestone: the list stays a file
  of the folder of the person.
- A change of the contract `charter.toml`, of `AGENTS.md`, of a workflow under `.github/`, or of an intent file other than this
  one, which the planner of a run writes for an issue that names no intent. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests use stand-in tools: no model, no network, and no
code host.

## Automatic checks

1. Without the field, and with the value of today, an answer of a local run on a report with only small points
   starts the answer on the small points as today, and the verdict before it gives the reason that the answer on the
   small points comes first; another value of the field is refused at the start with one line that names the field.
   test: `tests/test_small_points_round_off_of_a_local_run.py::Field.test_without_the_field_the_round_runs_as_today`
2. With the round off, an answer of a local run on a report with findings below the threshold and notes starts no
   agent, makes no commit and no push, writes each point into the list of the folder of the person with the number
   of the issue and the severity, prints the line of the round off with the path and the count, and ends with the
   exit code 0 and the next step, the verdict.
   test: `tests/test_small_points_round_off_of_a_local_run.py::List.test_each_small_point_goes_into_the_list_and_no_agent_starts`
3. With the round off, at the limit of rounds with only small points open, the points go into the list too, no agent
   starts, and the exit code is 0; a second run on the same report adds no line twice and keeps the earlier lines.
   test: `tests/test_small_points_round_off_of_a_local_run.py::List.test_the_list_keeps_earlier_points_and_holds_each_once`
4. With the round off, a report with a finding at or above the threshold still starts the answer of the review loop
   as today; the round off acts only on the small points.
   test: `tests/test_small_points_round_off_of_a_local_run.py::List.test_a_finding_at_the_threshold_still_gets_its_answer`
5. With the round off, the record of the step says that the round was off and holds the count of the points of the
   list, with no agent result; the measure of a list counts no agent start for it.
   test: `tests/test_small_points_round_off_of_a_local_run.py::Record.test_the_record_names_the_round_off_and_the_count`
6. With the round off, the verdict of a local run on a change request whose small points went into the list gives
   no reason on the answer on the small points, neither before the merge nor at the limit, and ends as the verdict
   of a change request whose small points are answered; a failed gate of the documents is still not ready.
   test: `tests/test_small_points_round_off_of_a_local_run.py::Verdict.test_the_round_off_counts_as_answered_small_points`
7. The decision of the code host does not change: `charter_gate.py answer` and `charter_gate.py verdict` on the facts
   of the code host with small points open give the decisions of today, also with the field in the contract.
   test: `tests/test_small_points_round_off_of_a_local_run.py::CodeHost.test_the_decisions_of_the_code_host_do_not_change`
8. Both manifests name the same version after 0.5.21; `docs/contract.md` names the field, its values, that it acts in
   a local run only, the list, and that version; `docs/decisions.md` holds the row; `docs/product.md`, both
   templates of a contract, the schema `charter/schema/contract.toml`, and the help of `charter-local` name the field.
   test: `tests/test_small_points_round_off_of_a_local_run.py::Texts.test_the_version_and_the_documents`
9. The existing tests still pass. A check of a version that names 0.5.21 alone may take that version or a later one,
   and the change request names each test whose expected result changes, with one line.
   command: `python3 tests/suite.py`
10. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
    patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
11. The product test passes. Its new scenario "the list of the small points of a local run" shows the change: with
    the clone, the bare origin, and the folder of the scenario "a local run", its fake `gh` and fake `docker` on the
    path, and a contract of the person with the round off, a run of an issue, a review whose report holds only a low
    finding and a note, and `charter-local --answer` that starts no agent and writes both points into the list with
    the number of the issue and the severity, a record that names the round off and the count 2, and a verdict with
    no reason on the small points; the clone stays on `main` with no change. The scenarios "a local run", "the answers
    of a local run", "the verdict of a local run", and "the prototype mode of a local run" still pass.
    command: `python3 tests/product.py`

## Manual checks

12. On a test repo of a person, with the round off in the contract of the person, one list of a few issues: no agent
    starts for the small points, the list in the folder of the person holds each small point with the number of the
    issue and the severity, the verdict is not held back by the small points, and the cost and time of a cycle are
    lower than with the round on. who: the leader, on a computer with the isolation of the contract of the person.
    Not automatic: the check needs a real code host, a network, a model, and the sandbox runtime or a container
    engine, which a run of an agent does not have.
