# Plan: a run finds private material in its own change before it publishes it, and corrects it (#253)

Intent: `intents/work-item-253.md`, checks 1 to 11.

## Steps

1. `charter/scripts/charter_run.py`: a new command `private` with `--contract FILE`, `--root DIR`, `--base COMMIT`, the
   optional `--request FILE` and `--title TEXT`, and the options of the contract of `charter_check.py boundary`
   (`--schema`, `--source`, `--cache-dir`). Functions:
   - `local_added_text(root, base, title, text)`: the fact `added_text` from the local state, in the form of
     `charter_facts_github.added_text`: for each changed file of `<base>..HEAD` that is not deleted, `git diff -M -U0`
     of that file, read by `cf.patch_lines` (a binary file and an empty file add no line, as in the collector); the
     message of each commit of `<base>..HEAD`; the title and the text.
   - `private_check(e, root, base, title, text)`: None when the contract holds no text pattern, else the hit lines of
     `cg.private_hits` on the facts. A base that is not a commit cannot run (exit 2); a contract that fails its checks
     cannot run (exit 2).
   - Output: one line `hit: <place>: matches a pattern of <field>` for each hit, then one line with the count; exit 1.
     With no hit one line and exit 0; with no text pattern one line that says that it checked nothing, exit 0.
2. `charter_run.py brief --private FILE`: the brief of a correction for the developer: each hit of FILE by its place
   and field, that the patterns of the organization are not on this machine, that the agent removes or replaces the
   named text and changes nothing else, and that the title of the change request and the message of the commit come
   from the title of the issue, so the agent cannot change them. The text of the issue stays under the data line.
   `--private` with `--reports` or with `--role planner` cannot run.
3. `charter/scripts/charter_local.py`: after the checks and the gate of the boundary, before the push, the check of
   private material with the contract of the person, the commits of `run/<N>` against the base, the filled title, and
   the filled text. On a hit: one line for each hit, one more agent turn in a container of the same form on the same
   branch with a brief that names the hits (`correction_brief`), its change joined to the commit of the run with the same message (`commit_changes(..., amend=True)`), so no pushed commit holds the removed text, the texts filled again
   from that turn, the checks and the gate again, the check again; a hit that stays is printed and publishes as today.
   A failed second turn ends the run as "failed agent". The record gets `private_hits_before` and
   `private_hits_after` (counts only) when the contract holds a text pattern, so a record of a contract with none keeps
   the keys of today, and its turns, duration, and cost sum both turns.
4. Docstrings of `charter_run.py` and `charter_local.py` name the new command and the new step.
5. Documents: `docs/product.md` (a run checks its own change before it publishes it), `docs/contract.md` (the
   command `private`, `--private` of `brief`, the step of the local run, the fields of the record, and the step of the
   workflow `run` that a person adds), `docs/decisions.md` (a row E36 in the group E).
6. Both manifests: 0.3.74.
7. The product test: the scenario "private material before a local run publishes", after the scenario of the headings.

## Files

`charter/scripts/charter_run.py`, `charter/scripts/charter_local.py`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `docs/product.md`, `docs/contract.md`, `docs/decisions.md`,
`tests/test_private_material_before_publish.py`, `tests/product.py`, `tests/test_milestone.py`, `plans/work-item-253.md`.

## Tests

`tests/test_private_material_before_publish.py`, a new file, with a temporary git repo and the sample organization for
the command, and the fakes of `gh` and `docker` of `tests/test_local_run.py` for the local run. Each sample value is
built from its parts. Classes: `Check` (checks 1 and 2), `Brief` (check 3), `Local` (checks 4 and 5), and `Texts`
(check 6). The product test gets the scenario of check 9. The existing tests must still pass (check 7);
`tests/test_milestone.py` reads the rows of the group E after E15, and its window grows by one for the row E36, as
for each row before it.
