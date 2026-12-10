# Plan: work item 239

## Steps

1. The local run (`charter/scripts/charter_local.py`): the options `--queue N [N ...]` and `--stop`.
   - The parser: `--issue` is no longer required by argparse; the program asks for it in each form but `--queue` and
     `--stop`, and refuses it with them. `--queue` with `--review`, `--answer`, `--verdict`, or `--stop` is refused,
     and so is a number that the list holds twice. `--skill` goes with `--queue` as with `--answer`. `--root` is
     required for each form but `--stop`.
   - The state, `queue.json` in the folder of the person (the folder of the contract): the numbers in their order, a
     state for each issue (`not started`, `at run`, `at answer`, `at verdict`, `merged`, `waits for a person`), the
     reason of an issue that waits, the process id of the program, and the label of its containers. Each write goes to
     a temporary file in the same folder, is flushed to the disk, and is renamed over `queue.json`.
   - The start of a list: the tools (`gh`, `docker`, else exit 2); a `queue.stop` left from before is removed with
     one line; a `queue.json` whose process lives and is not this one refuses the start; a `queue.json` with other
     numbers is refused when it is not finished and replaced when it is; the same numbers continue it. An issue
     `at run` goes on with the answers when `gh pr view run/<N> --json state` gives it open, else it waits for a
     person with the reason that the run was stopped before its change request.
   - Each step is a child process, `charter-local --contract --root --issue N [--answer [--skill] | --verdict]`, in a
     process group of its own (`start_new_session`), with the environment variable `CHARTER_LOCAL_QUEUE` set to the
     label of the list; its output is shown line by line and kept, to find the last line that starts with `reason: `
     or `merge: `. The program looks for `queue.stop` before each step and each second while a step runs.
   - The decisions: the run goes on with `outcome: published`; a run that ends with exit code 1 and printed no line
     `outcome: ` was refused by its start: the list stops with exit code 1 and the issue is `not started` again; each
     other outcome waits for a person. The answers and the verdict: 0 goes on or is `merged`, 1 or 3 waits for a
     person. An exit code 2 of each step stops the list with exit code 2, the issue at its step.
   - The stop: `docker ps --quiet --filter label=charter-local-queue=<label>` and `docker kill` of the ids, then
     SIGTERM to the process group of the child, and SIGKILL after a short wait. The issue stays at its step; the
     summary; exit code 1. A Ctrl-C of the program does the same.
   - `--stop`: writes `queue.stop` into the folder of the person, and, when `docker` is on the path and `queue.json`
     names a label, kills the containers of that label; exit 0.
   - The summary: one line for each issue in order, `#N: merged`, `#N: waits for a person: <reason>`, `#N: at <step>`,
     `#N: not started`, then `queue: <path of queue.json>`. Exit codes: 0 each merged, 3 the list ended and an issue
     waits, 1 a stop or a refused start, 2 cannot run. At the end the process id in `queue.json` is cleared.
   - The label: the commands of the containers (`container` and `reviewer_command`) get `--label
     charter-local-queue=<label>` after `docker run` when `CHARTER_LOCAL_QUEUE` is set; else they are as before.
   - The docstring names `--queue` and `--stop`.
2. Documents: `docs/product.md` (the level of a person and the packaging), `docs/contract.md` (`--queue`, `--stop`,
   the steps, `queue.json`, `queue.stop`, the label, the summary, the exit codes), `docs/decisions.md` (a row B14).
3. Both manifests: 0.3.68.

## Files

`charter/scripts/charter_local.py`, `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`,
`docs/product.md`, `docs/contract.md`, `docs/decisions.md`, `tests/test_local_queue.py`, `tests/product.py`,
`plans/work-item-239.md`.

## Tests

`tests/test_local_queue.py`, with the classes `Order`, `Person`, `Continue`, `Stop`, `Label`, `Refusal`, and `Texts`:
the seven named tests of the intent, and in `Stop` one more test, a Ctrl-C of the program, that ends the step as
the stop does. The list runs in the process of the test, with `charter_local.STEP_PROGRAM`
replaced by a fake step, a Python script that reads a plan of the test (a JSON file: for each issue and step, the lines
to print, the exit code, and whether it waits), records each call with its arguments and the label of its environment,
and, when it waits, starts a grandchild in its group and sleeps. A fake `docker` and a fake `gh` on the path record each
call; `gh pr view` answers the state that the test sets. The `Stop` test runs `charter-local --stop` as a process of its
own while the step waits, and checks that the child and its grandchild ended. The `Label` test runs the real
`charter-local --issue 7` on the clone, the bare origin, and the fake `docker` and `gh` of the fixture of
`tests/test_local_run.py` (its class `Temp`, imported, not changed), with and without
`CHARTER_LOCAL_QUEUE`, and compares the recorded commands. The product test gets the scenario "a list of issues of a
local run". The existing tests run as they are.
