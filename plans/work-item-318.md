# Plan: a local run tries the creation of its change request again when the code host fails, and its record keeps the summary of the agent (#318)

Intent: `intents/work-item-318.md`, checks 1 to 8.

## The tries

`publish` of `charter/scripts/charter_local.py` pushes the branch as today, then calls `gh pr create` with the same
base, branch, title, and text at most `CREATE_TRIES = 3` times. The constants stand beside `MERGE_WAIT_SECONDS`:

- `CREATE_TRIES = 3`.
- `CREATE_PAUSE_SECONDS = 60.0`, the pause between two tries. The reason: the run gets to the creation after the work
  of an agent and the checks, which take many minutes; two pauses of one minute add at most two minutes to such a run,
  and they let a short outage of the code host (one error answer, or server errors for a minute or two) pass with no
  person. A longer outage still ends with a failed step, and the record then holds the summary for the person. A
  pause of one minute is also the order of the pause of the merge of the code host (20 seconds between its tries).

Before each pause the program prints one line, `local run: the code host refused the change request: try <n> of 3 in
60 seconds`, and calls `time.sleep(CREATE_PAUSE_SECONDS)`. A first try that passes waits no time and calls nothing
more than today.

## The look before a new try

Before the second and the third try (after the pause), the program calls
`gh pr list --head <run/N> --base <main> --state open --json url`. A list whose first item holds a `url` text that
is not empty is a change request of the branch: the program prints `local run: the code host has a change request of
the branch <run/N> already: <url>`, creates no second one, and returns that address; the run ends as `published`. An
exit code other than 0, an answer that is no JSON list, or an empty list counts as no change request: the next try
runs.

## Each try fails

After the third failed try the program raises `CreateFailed`, a subclass of `Ended`, with the outcome `failed step`
and the reason `gh pr create failed after 3 tries: <detail of the last try>`. The branch stays pushed. `run` prints,
after the line `record: <path>`, the line `for the person: a person can create the change request from the summary in
the record: <path>`. Each other end of a run prints and exits as today.

## The record keeps the summary

`Record` gets the attribute `filled` (the texts of the change request, set in `steps` after the agent and in
`corrected` after a correction of private material), and `Record.write` three new fields:

- `summary`: `summary_of` of the result of the turn of the correction of private material when one ran, else of the
  result of the agent; `null` when no agent result exists (a run that ends before the agent).
- `request_title` and `request_body`: the filled title and text of the change request, the ones that `gh pr create`
  gets, so a person can create it from the record with no other work; `null` when the run ends before the agent.

The fields are written at each end after the agent: published, failed step, failed check, failed gate, failed agent,
no change, and not possible. A record of before has no such field; the readers of records (`records_of`, `run_of`,
`cost_of`, `handed_record`) read only fields they know, so it reads as before.

## How the tests run the tries with no long wait

The new unit tests run `cl.main` in the process of the test, with the environment of the fake tools patched into
`os.environ`, and with `mock.patch.object(cl, "CREATE_PAUSE_SECONDS", 0)` and a stand-in of `cl.time.sleep` that
logs each pause. The product test runs the program of `charter-local` as `python3 -c` that imports `charter_local`,
sets `CREATE_PAUSE_SECONDS = 0`, and calls `main` with the same arguments. No field of the contract and no variable
of the environment changes the pause.

## Steps

1. `charter/scripts/charter_local.py`: `CREATE_TRIES`, `CREATE_PAUSE_SECONDS`, the messages `create_again`,
   `create_found`, `create_failed`, `create_by_person`; `CreateFailed`; `branch_request`, the look; `publish` with the
   tries; `Record.filled` and the fields `summary`, `request_title`, `request_body`; the set of `record.filled` in
   `steps` and `corrected`; the line for a person in `run`.
2. `docs/contract.md`, "The local run": step 8 with the tries, the pause, the look, the end after the third try and
   the line for a person; the new fields of the record, written also at a failed step; version 0.5.24.
   `docs/product.md`: one sentence. `docs/decisions.md`: one row in the group of the local run.
3. Manifests `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: 0.5.24.

## Tests

- New `tests/test_creation_of_the_change_request_tries_again.py`, with the stand-in tools of `tests/test_local_run.py`
  (its `Temp`, and a fake `gh` whose `pr create` fails `FAKE_CREATE_FAILS` times through a count in a file and whose
  `pr list` gives `FAKE_LIST`):
  `Tries.test_a_failed_creation_is_tried_again` (check 1),
  `Tries.test_a_change_request_of_the_branch_is_used_and_not_created_again` (check 2),
  `Tries.test_three_failed_tries_end_the_run_with_the_last_reason_and_the_count` (check 3),
  `Record.test_the_record_keeps_the_summary_of_the_agent` (check 4),
  `Texts.test_the_version_and_the_documents` (check 5).
- `tests/product.py`: the scenario "a local run tries the change request again" (check 8).
- `tests/test_local_run.py`: `Record.test_each_run_writes_its_record_in_the_folder_of_the_person` lists the fields of
  the record of a run; it now lists `summary`, `request_title`, and `request_body` too. The check of the version of
  `tests/test_text_of_the_change_request_after_an_answer.py` already reads "after 0.5.22", so it does not change; its
  `(version 0.5.23)` is in another section of the contract, so no test names 0.5.23 alone (check 6).
  `tests/test_local_queue.py` does not change: its fake `gh` fails only `pr view`, not `pr create`.
- `Record.test_the_record_keeps_the_summary_of_the_agent` covers also a failed gate and no change.

## Files to change

- `charter/scripts/charter_local.py`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `tests/test_creation_of_the_change_request_tries_again.py` (new), `tests/product.py`, `tests/test_local_run.py`
- `plans/work-item-318.md` (this plan)
