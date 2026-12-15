# Plan: a person sees the lines of a check of a local run while it runs, in the order of the events, and chooses the model of the agent of a local run in the contract (#273)

Intent: `intents/work-item-273.md`, checks 1 to 10.

## Steps

1. `charter/scripts/charter_container.py`:
   - A new function `run_streamed(launch, out)`: it starts the step with its standard output a pipe and its error
     output joined into it (`stderr=subprocess.STDOUT`), reads that stream line by line in a thread, writes each line
     to `out`, flushed, when the command writes it, and keeps the whole text; a last line with no line break is still
     written. Its end is the end of `run_launch`: with a group of its own, each process of the group ends, also on a
     signal, and only then the reader joins, so a process left in the background cannot hold the stream open. It
     returns a `CompletedProcess` with the exit code and the whole output.
   - `checks` calls it in place of `run_launch(..., capture_output=True)`, between the line `check: <command>` and the
     line of the result; its lines, exit codes, refusals, and `--print` stay.
   - The docstring of the module and of `checks` say that the output is one stream, printed while it runs.
2. `charter/scripts/charter_local.py`:
   - `checks` calls `ccont.run_streamed` through the step of a check (`isolated`), writes each line to its standard
     output while the command runs, and keeps the exit code for "failed check" and its reason, as today.
   - A new function `model_args(start)`: `["--model", <models.developer>]` when the effective contract of the person
     holds a value, else `[]`. `agent` passes it to `claude` after `-p TEXT` and before `CLAUDE_ARGS`, so the agent of
     the run, the turn of a correction of private material, and each answer get the same; the steps of the checks and
     the reviewer do not call it.
   - `Start` gets `model`, read at the start; `Record.write` writes the field `model`, the value or `null`; the record
     of an answer extends it; the record of a review is not a `Record` and does not change.
   - The docstring: step 4 names `--model`, step 5 the one stream, and the record its field `model`.
3. `charter/scripts/charter_gate.py`: a new function `model_given(values, role)`, the value of the contract for the
   model of a role, or None; `model_of` adds the default of Charter to it. The local run calls `model_given`, so it
   holds no name and no text of the rule of the model (the test of the shared steps asks for that).
4. `docs/contract.md`: "The local run" steps 4 and 5 and the paragraph of the record; "The answers of a local run",
   step 4; "The isolation of a local run", the paragraph of `checks`; the row of `models.planner`, `models.developer`.
   Each new sentence names the version 0.5.3. "The reviewer of the code" says, with the version 0.5.3, that the
   reviewer of a local run keeps its model (the test of work-item-272 asks that this section names the version of the
   manifests).
5. `docs/product.md`: one sentence in the part of the local run.
6. `docs/decisions.md`: row B19 in group B, after B18, dated 2026-12-15.
7. Both manifests: 0.5.3.
8. `tests/product.py`: in the scenario "a local run", the record of today holds `"model": null`; two new steps, "a
   local run, the order of a check" and "a local run, the model", with a second clone and folder of their own, the fake
   `gh`, and a fake `docker` that writes `one`, `two`, `three` on both streams for `--check`.

## Files

`charter/scripts/charter_container.py`, `charter/scripts/charter_local.py`, `charter/scripts/charter_gate.py`,
`docs/contract.md`, `docs/product.md`,
`docs/decisions.md`, `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`,
`tests/test_output_and_model_of_a_local_run.py`, `tests/test_local_run.py`, `tests/product.py`,
`plans/work-item-273.md`.

## Tests

`tests/test_output_and_model_of_a_local_run.py`, a new file, with the stand-in `srt` and `claude` of
`tests/test_isolation_of_a_local_run.py` and the fake `docker` and `gh` of `tests/test_local_run.py`. Classes: `Checks`
(checks 1 to 4: the order of the lines on both streams for both kinds, a line seen while the check waits for a file,
the exit code 3 and a last line with no line break, `charter-container checks`, and a process left in the background),
`Model` (checks 5 and 6: `--model` for the agent, the correction, and the answer, for both kinds, the record field,
and no `--model` with no value), and `Texts` (check 7). The product test gets its new steps (check 10). `tests/test_local_run.py`: the
test of the record of a run names the new field `model`, `null` with no `models.developer`, in its set of the fields of
a record. The existing tests must still pass (check 8), and the quality commands of the contract (check 9).
