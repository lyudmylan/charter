# Intent: a start of a run by hand with no number ends with a clear reason

Work item: #129. Approval: a person merges the change request that adds this file.

## Goal

A start of the workflow `run` by hand with no number of an issue and no number of a change request starts no
agent, and the run of the workflow ends as failed with a reason that the person who started it sees.

## In scope

- The workflow `run` and its template: the condition of the job `run` asks, for a start by hand that is no
  answer, that the number of an issue is there. With both numbers empty, the job `run` and the job `decide`
  do not start.
- A third job, `no_number`, starts only for a start by hand with both numbers empty. Its one step prints the
  reason, writes it to the summary of the run, and ends with a code that is not 0. The job asks for no
  permission and reads no secret. The stop switch, the variable `CHARTER_RUNS` with the value `off`, stops
  this job too.
- The reason is one line: the start names no issue and no change request, so no run starts, and the person
  starts the workflow again with the number of an issue, or with the number of the change request of a run.
- A person made this change: the boundary closes the workflow files to a run with no person. A run of an
  agent stopped after the planner, with that reason.
- The older tests that hold the form of the workflow follow it: the list of the steps, the count of the jobs
  that name the image of the machine, the cases of a start by hand in `tests/test_run.py`, and the two
  conditions that `tests/test_answer.py` reads.
- `docs/contract.md`, the section "The run", says what such a start does.
- No change of the version: the main branch holds 0.3.39, which has no release, and this change goes out
  with it.

## Out of scope

- A start with both numbers: the answer wins, as today.
- A check that the number of the issue is a number, or that the issue exists: the step that reads the issue
  ends with the reason of the code host, as today.
- A comment on an issue or on a change request: a start with no number names none.
- A scenario of the product test: the product test starts no workflow of the code host.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. In the workflow and in its template, a start by hand with both numbers empty starts the job `no_number`
   and neither the job `run` nor the job `decide`. With the stop switch, the job `no_number` does not start.
   test: `tests/test_start_with_no_number.py::Start.test_a_start_with_no_number_starts_the_job_of_the_reason_only`
2. A start by hand with the number of an issue starts the job `run`. A start by hand with the number of a
   change request starts the job `decide`, and the job `run` after a decision that an answer starts, also
   with both numbers. The label `charter-run` and a report of a reviewer start their jobs as before. The job
   `no_number` starts for none of these.
   test: `tests/test_start_with_no_number.py::Start.test_each_other_start_starts_as_before`
3. The step of the job `no_number` prints the reason, writes the same line to the summary of the run, and
   ends with a code that is not 0. The job has one step, asks for no permission, and reads no secret.
   test: `tests/test_start_with_no_number.py::Start.test_the_job_ends_as_failed_with_the_reason`
4. `docs/contract.md` says what a start by hand with no number does, and the comment of the job in the two
   workflow files says the same.
   test: `tests/test_start_with_no_number.py::Texts.test_the_document_names_the_start_with_no_number`
5. The older tests of the workflow `run` pass with the new form.
   command: `python3 -m unittest tests.test_run tests.test_answer`

## Manual checks

6. After the merge, the leader or a session on her word starts the workflow `run` of this repo by hand with
   no number, one time. The run ends as failed in less than one minute, the job `no_number`, with the name
   "no number" on the code host, shows the reason, and no agent starts. who: the leader. Not automatic: no test of this repo starts a workflow of the code host.
