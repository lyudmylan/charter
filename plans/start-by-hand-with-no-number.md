# Plan: a start of a run by hand with no number ends with a clear reason (#129)

Intent: `intents/start-by-hand-with-no-number.md`, checks 1 to 6.
A run of an agent stopped after the planner: the work item needs the workflow files, which the boundary closes
to a run with no person. A person builds the whole work item here.

## Steps

1. `.github/workflows/run.yml` and `charter/templates/run.yml`: the condition of the job `run` gets the part
   `inputs.issue != ''` for a start by hand that is no answer.
2. The same two files: the job `no_number` at the end, with one step that prints the reason, writes it to the
   summary of the run, and ends with 1.
3. `docs/contract.md`: one sentence in the section "The run".
4. The older tests that hold the form of the workflow.

## Files

- `.github/workflows/run.yml`, `charter/templates/run.yml`
- `docs/contract.md`
- `tests/test_start_with_no_number.py`
- `tests/test_run.py`: the name of the new step in the list of the steps, three jobs that name the image of
  the machine, and the number of an issue in the cases of a start by hand
- `tests/test_answer.py`: the test reads the first two conditions of the file
- `intents/start-by-hand-with-no-number.md`, `plans/start-by-hand-with-no-number.md`

## Tests

`tests/test_start_with_no_number.py`: the classes `Start` and `Texts`. Each test cites the intent and the
number of its check. `Start` reads the condition of each job as text and tries it with the context of each
start, with the helper `evaluate` of `tests/test_run.py`; it runs the step of the reason with `bash -e`.

## Choices

- A job that fails, and not only a condition. With the condition alone, a start with no number ends as a run
  with no job, and the person sees no reason. The "done" line of the work item asks for a clear reason.
- The reason goes to the log and to the summary of the run. No issue and no change request gets a comment,
  because the start names none.
- The job is the last one of the file, so that the order of the two older jobs stays.
- The job sets `permissions: {}`: it needs no token of the code host.
- The version stays. 0.3.39 is on the main branch with no release, and one release takes both changes.
