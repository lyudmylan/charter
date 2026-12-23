# Intent: a local run tries the creation of its change request again when the code host fails, and its record keeps the summary of the agent

Work item: #318. Approval: the merge of the change request that carries this file and its code.

## Goal

A local run tries the creation of its change request again when the code host fails, and its record keeps the
summary of the agent: a local run does not stop for a person when the code host fails one time at the creation of
the change request, and the record of the run keeps the summary of the agent.

## In scope

- The reason, from the issue: the program asks the code host one time to create the change request
  (`gh pr create` in `publish` of `charter/scripts/charter_local.py`). When the code host answers with an error, the
  run ends with a failed step, and a person repairs it. In 13 local runs on a real repo this happened one time: the
  code host had server errors for about 8 minutes. The record of the run does not hold the summary of the agent, so
  the person had to write the text of the change request again. The decision of the leader on 2026-12-22: yes.
- The tries. When `gh pr create` fails (an exit code other than 0), the program tries again: three tries in all, with
  a pause between two tries. The plan names the pause (constants of the module beside `MERGE_WAIT_SECONDS`, for
  example `CREATE_TRIES = 3` and a pause in seconds that the plan chooses, with its reason), and how a test runs the
  tries with no long wait (for example a patch of the constant or of the sleep), with no new field of the contract.
  Before each pause the program prints one line with the number of the next try and the length of the pause, for
  example `the code host refused the change request: try 2 of 3 in <seconds> seconds`. A first try that passes waits
  no time and asks the code host nothing more than today. Each try is the same call, with the same base, branch,
  title, and text.
- The look before a new try. Before each new try (the second and the third, not the first), the program asks the
  code host if a change request of the branch of the run exists (the plan names the call, for example
  `gh pr list --head <branch> --base <main> --state open --json url`). When one exists, the program uses its address
  as the address of the run, prints one line that says it found the change request of the branch, and creates no
  second one; the run then ends as a run that created it (`outcome: published`). A failed look, or an answer that the
  program cannot read, counts as no change request: the next try runs.
- Each try fails. When each of the three tries fails, the run ends as today, with the outcome `failed step` and the
  exit code of today, and its reason holds the reason of the last try and the number of tries (for example
  `gh pr create failed after 3 tries: <detail of the last try>`). The branch stays pushed, as today.
- The record keeps the summary. The record of a run (`Record.write`) holds one new field (the plan names it, for
  example `summary`) with the summary of the agent after the filter `summary_of`, the one that fills the text of the
  change request (after a correction of private material, the summary of that turn). The field is written also when
  the run ends with a failed step, a failed check, a failed gate, or no change; it is null when no agent result
  exists (for example a run that ends before the agent). The plan says if the record holds also the filled title and
  text of the change request, so a person can create it from the record with no other work. A record of today with
  no such field reads as before in each step that reads records (the review, the answers, the verdict, the measure of
  a list).
- The output of a failed creation. When each try fails, the output names the record with one line that says a person
  can create the change request from the summary in that record, with its path, beside the line `record:` of today.
- The output and the exit codes of each other end of a run stay as today.
- The documents: `docs/contract.md`, in "The local run", names the tries (three in all, the pause, the look for a
  change request of the branch before each new try, the end after the third failed try with the reason and the
  count), the new field of the record and that it is written also at a failed step, and the line that names the
  record, with the new version; `docs/product.md` says in one sentence that a local run tries the creation of its
  change request again and that its record keeps the summary of the agent.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.23.
- A new test file `tests/test_creation_of_the_change_request_tries_again.py`, with the stand-in tools of
  `tests/test_local_run.py` (a fake `gh` whose `pr create` fails a given number of times, through a count in a file,
  and whose `pr list` gives a change request of the branch or none; a fake `docker`), and a new scenario of the
  product test `tests/product.py`, "a local run tries the change request again".
- The existing tests whose fake `gh pr create` fails (for example in `tests/test_local_run.py` and
  `tests/test_local_queue.py`) change only so that the tries run with no long wait, or so that they expect the new
  reason with the count of tries. The change request names each such test with one line.

## Out of scope

- More tries for another command of the code host, such as the merge, the push of the branch, `gh pr view`, or
  `gh pr edit`.
- A field of the contract for the number of tries or for the pause.
- The run on the code host: `charter/scripts/charter_run.py`, `charter/scripts/charter_gate.py`, and the workflows do
  not change.
- A change of the form of the change request, of the filter of the summary, or of the check of private material.
- A step that reads the summary of the record to create the change request by itself.
- A change of the contract `charter.toml`, of `AGENTS.md`, of a workflow under `.github/`, or of an intent file. A run
  does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests use stand-in tools: no model, no network, and no
code host.

## Automatic checks

1. A fake `gh` whose `pr create` fails one time and then passes: the run calls `pr create` two times with the same
   base, branch, title, and text, asks for a change request of the branch one time before the second try, prints the
   line of the next try with the pause, and ends with `outcome: published`, exit code 0, and the address of the
   change request. A `pr create` that passes the first time is one call, with no look and no pause.
   test: `tests/test_creation_of_the_change_request_tries_again.py::Tries.test_a_failed_creation_is_tried_again`
2. A fake `gh` whose `pr create` fails one time and whose `pr list` then gives a change request of the branch: the
   run creates no second change request (one call of `pr create`), uses the address of the found change request,
   prints the line that it found it, and ends with `outcome: published`.
   test: `tests/test_creation_of_the_change_request_tries_again.py::Tries.test_a_change_request_of_the_branch_is_used_and_not_created_again`
3. A fake `gh` whose `pr create` fails each time: three calls, two looks, and two pauses; the run ends with
   `outcome: failed step` and the exit code of a failed step; the reason names the detail of the last try and the
   count of 3 tries; the output names the record with the line for a person.
   test: `tests/test_creation_of_the_change_request_tries_again.py::Tries.test_three_failed_tries_end_the_run_with_the_last_reason_and_the_count`
4. The record of a run that ends with a failed creation, and the record of a run that ends with a failed check, hold
   the summary of the agent after the filter of the run (no line that names a tool as the author); the record of a
   published run holds it too; a record of today with no such field reads as before in the review and the verdict.
   test: `tests/test_creation_of_the_change_request_tries_again.py::Record.test_the_record_keeps_the_summary_of_the_agent`
5. Both manifests name the same version after 0.5.23; `docs/contract.md` names the tries, the look for a change
   request of the branch, the field of the record, and that version; `docs/product.md` names the tries and the
   summary in the record.
   test: `tests/test_creation_of_the_change_request_tries_again.py::Texts.test_the_version_and_the_documents`
6. The existing tests still pass. A test whose expected result changes (a failed `gh pr create` that now tries three
   times, a check of a version that names 0.5.23 alone) is named in the change request with one line.
   command: `python3 tests/suite.py`
7. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
   patterns.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
8. The product test passes. Its new scenario "a local run tries the change request again" shows the change: with the
   clone, the bare origin, and the folder of the scenario "a local run", a fake `gh` whose first `pr create` fails and
   a fake `docker` on the path, `charter-local` on a ready issue ends with `outcome: published`, the fake `gh` gets two
   calls of `pr create` and one look for a change request of the branch, the record holds the summary of the agent,
   and the clone stays on `main` with no change. The scenario "a local run" still passes.
   command: `python3 tests/product.py`

## Manual checks

9. On a test repo of a person, one local run of a ready issue while `gh pr create` fails for a first try (for
   example with a `gh` on the path that fails its first call of `pr create` and then calls the real `gh`): the run
   creates one change request on the code host and no second one, and its record holds the summary of the agent.
   who: the leader, on a computer with the isolation of the contract of the person. Not automatic: the check needs a
   real code host, a network, a model, and the sandbox runtime or a container engine, which a run of an agent does
   not have.
