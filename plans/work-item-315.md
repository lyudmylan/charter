# Plan: the record of a run of an agent names the real number of turns and the real duration of the step (#315)

Intent: `intents/work-item-315.md`, checks 1 to 8.

## The cause

Two parts of the code together give the numbers of the last part of the work of an agent only:

- `charter/scripts/charter_local.py`, line 374: `CLAUDE_ARGS = ("--output-format", "json", ...)`, and line 503:
  `REVIEW_ARGS = ("--output-format", "json")`. The form `json` of `claude -p` prints one result, the last one: when
  the work of the agent has more than one part (each part ends with a message of type `result`, for example a part
  that a background task or a sub-agent starts again), the earlier results never reach the file of the output.
- `charter/scripts/charter_run.py`, `agent_result` (line 625): it reads one JSON value of the file; of a list of
  messages it keeps `results[-1]`, the last result message, and each other result counts for nothing. `numbers` and
  `models` (lines 1170 to 1190), the records of `charter_local.py` (`Record.number`, `ReviewRecord.number`), and the
  line `Run:` of `record` all read the numbers through it. A file of `stream-json` (one JSON value on each line) is no
  JSON for it, so it counts for nothing.

So the first read of the intent holds, with one addition: the output form of the local run (and of the run on the code
host, see below) gives only the last result, so a change of the reader alone does not give the sum.

## The output form

This run has no network, so it cannot read the pages of the documentation of Claude Code (the page of the headless mode,
`docs/en/headless`, and the page of the CLI reference, `docs/en/cli-reference`). From these pages as the author knows
them, and from `claude --help` of the tool that is installed here:

- `--output-format json`: "single result", the help says; one object of type `result` with `num_turns`,
  `duration_ms`, `total_cost_usd`, and `modelUsage`; with `--verbose`, a JSON list of each message of the session.
- `--output-format stream-json`: "realtime streaming"; one JSON message on each line, each message of the session,
  each result message among them. With `-p`, the CLI asks for `--verbose` with this form (the help names
  `--verbose` beside the options that "only work with --print and --output-format=stream-json").

The form that gives each part is `stream-json` with `--verbose`. The local run uses it:
`CLAUDE_ARGS = ("--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions")` and
`REVIEW_ARGS = ("--output-format", "stream-json", "--verbose")`. The reader accepts each of the three forms: one JSON
object, a JSON list of messages, and lines of `stream-json`.

## Steps

1. `charter/scripts/charter_run.py`:
   - a new function `agent_results(path) -> list[dict]`: each message of type `result` of the output, in order. The
     whole file as one JSON value first (an object, or a list whose items are the messages); else each line that is
     a JSON object (a line that is no JSON, such as a cut last line, counts for nothing). An object that is no message
     of a list (the form `json`) is the result itself, as today, also without the field `type`.
   - `agent_result(path)`: the result of the whole output. None when `agent_results` gives nothing. With one result, that
     result as it is (so one output with one result gives the numbers of today). With more: a copy of the last result
     (so `agent_failed`, `subtype`, `is_error`, and the text `result` are those of the last part), whose `num_turns`,
     `duration_ms`, and `total_cost_usd` are the sums over the results that hold a number (no such key when none does),
     and whose `modelUsage` is the union of the objects of each result.
   - `numbers`, `models`, `record`, and `outcome` stay; they read `agent_result` of each `--agent`, so they give the
     sums over each part and over each file.
2. `charter/scripts/charter_review.py`: `result_text` reads the lines of `stream-json` too (a text that is no JSON
   value: each line that is a JSON object), so `extract`, `round`, and the review of a local run read the final answer
   of the reviewer in the new form. A text with no line that is a JSON object is no JSON, as today.
3. `charter/scripts/charter_local.py`:
   - `CLAUDE_ARGS` and `REVIEW_ARGS` as above.
   - the measured time: `agent()` and `reviewer()` take a list `measured`; each takes `time.monotonic()` before the
     step of the isolation starts and after its process ends, and appends the seconds. `Record` holds
     `self.measured: list[float]`; each caller passes the list of its record: the run and the turn of the private
     material (`steps`, `private_turn`), the review (`first_read`, `reviewed`), the answer (`answer_once`), and the turn
     on the main branch (`main_turn`).
   - the new field `measured_seconds` of the record of the run, of the review (and of its `first_try`, the measured
     time of the first start), of the answer, and of the turn on the main branch: the sum of the measured times,
     rounded to 3 places as `duration_seconds`, or null when no agent started. `duration_seconds` stays the sum that the
     agent reports.
   - the measure of a list reads only `cost_usd` of the records (`cost_of`), so a record of today with no
     `measured_seconds` reads as before; nothing in the measure changes.
4. The code host: `charter_run.py record` and `charter_run.py outcome` call the same `agent_result`, so the line
   `Run:` and the comment of the outcome get the sums of what the file holds, with no change of a workflow file. The
   workflow `run.yml` and the template `charter/templates/run.yml` call `claude -p --output-format json`, which gives the
   last result only: the change request names this in one line, and a person changes the form of the workflow in its own
   change request (out of scope of a run). The measured time of the step on the code host needs a change of the workflow
   too, and is left to that change.
5. Documents: `docs/contract.md` (the record of a run, the commands `extract` and `round`, the arguments of claude of
   the local run, the records of the local run with `measured_seconds`, version 0.5.21); `docs/product.md` (one
   sentence); `docs/decisions.md` (one row, H4, in the group "H. Sources and cost": the sum over each result of the
   output and the measured time beside the reported duration, for the records of 56 issues).
6. Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: 0.5.21.

## Tests

- New `tests/test_real_numbers_of_a_run.py`, with the stand-in tools of `tests/test_local_run.py` (fake `gh`, fake
  `docker`, a stand-in agent that prints the lines of `stream-json` with two results):
  - `Sum.test_the_numbers_are_the_sums_over_each_part_of_the_work` (check 1),
  - `Local.test_a_run_of_two_parts_holds_the_sum` (check 2),
  - `Measured.test_the_record_holds_the_measured_time_of_the_step` (check 3: the run, the review, the answer, and the
    turn of the main branch, with the fixture of `tests/test_local_main_branch.py`; the review, the answer, and
    the turn of the main branch also hold the sum of the turns of their two parts),
  - `Texts.test_the_version_and_the_documents` (check 4).
- `tests/product.py`: a new scenario "the real numbers of a run of an agent" (check 7).
- Existing tests whose expected arguments of claude change to the new form: `tests/test_local_run.py`,
  `tests/test_local_main_branch.py`, `tests/test_local_answer.py`, `tests/test_local_review.py`,
  `tests/test_output_and_model_of_a_local_run.py`.

## Files to change

- `charter/scripts/charter_run.py`, `charter/scripts/charter_review.py`, `charter/scripts/charter_local.py`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `tests/test_real_numbers_of_a_run.py` (new), `tests/product.py`
- `tests/test_local_run.py`, `tests/test_local_main_branch.py`, `tests/test_local_answer.py`,
  `tests/test_local_review.py`, `tests/test_output_and_model_of_a_local_run.py`,
  `tests/test_second_try_of_the_local_reviewer.py` (its `first_try` holds `measured_seconds` now)
- `plans/work-item-315.md` (this plan)
