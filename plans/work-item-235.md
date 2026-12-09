# Plan: work item 235

## Steps

1. The schema (`charter/schema/contract.toml`): three text fields, `request.title`, `request.body`, and
   `request.commit`, the form of the change request of a local run.
2. The checker (`charter/scripts/charter_check.py`): a field of `[request]` is one text, and each place in braces in
   it is `{number}`, `{title}`, or `{summary}`; another place fails, and the message names it.
3. The template of the contract of a person (`charter/templates/person.toml`): the table `[request]`, with the title
   of the issue as the title and the commit message, and `Closes #{number}`, a blank line, and the summary as the text.
4. The container script (`charter/scripts/charter_container.py`): `run_command` gets an option, off by default, that
   mounts the `.git` folder of the clone read only over `/workspace/.git`. `charter-container run` does not use it.
5. The entry script (`charter/templates/container/entry.sh`): with the first argument `--check`, it runs the one
   command after it with `sh -c` as the user that is not root, after the firewall, in place of `claude`.
6. A new script `charter/scripts/charter_local.py` and its command `charter/bin/charter-local`:
   `--contract FILE --root CLONE --issue N`. The steps, in order, each stopping the run when it fails:
   - the tools: `gh` and `docker` on the path, else exit code 2 with the name of the tool;
   - the start: `[person]` in the contract, the contract valid, the hosts of the container, the folder of the
     person outside the clone, a token of Claude, `.git` a folder, a work tree with no change, no local branch
     `run/<N>` yet, and the login of `gh api user` equal to `[person] name`; else exit code 1, no record;
   - the issue: `gh issue view` gives it open with the three headings, else the outcome "not ready";
   - the brief: a fixed text with the instruction files of `instructions.read` and the check commands, then the
     text of the issue under the line of the data;
   - the agent: `git fetch` of the main branch from `origin`, the branch `run/<N>` from it, then one container with
     the command of `charter-container run` and the read-only `.git`, with `-p`, the brief, `--output-format json`,
     and `--dangerously-skip-permissions`; its output in a temporary folder;
   - the changes of the agent as one commit of the program on `run/<N>` (the person's git identity, the commit text
     of `[request]`); the outcome "failed agent" on an error of the agent;
   - each command of `checks.quality` in a fresh container, `--check COMMAND`, with no token: the outcome
     "failed check";
   - the gate `boundary` of `charter_gate.py` on the changed paths, and a changed file of `instructions.read`:
     the outcome "failed gate"; no changed path: the outcome "no change";
   - `git push origin run/<N>` with no force, then `gh pr create` with the base, the branch, and the title and text
     of `[request]`; the outcome "published";
   - each git command with `core.hooksPath=/dev/null`; at the end the clone is back on its branch; a failed git or
     `gh` step gives the outcome "failed step" with the step;
   - the record: one JSON file in `records/` of the folder of the person for each run that passes the start.
7. Documents: `docs/product.md` (the level of a person, the packaging), `docs/contract.md` (the command, its steps,
   `[request]`, the record, the list of the commands), `docs/decisions.md` (a row B10), `README.md` (the list of
   the commands).
8. Both manifests: 0.3.64.

## Files

`charter/schema/contract.toml`, `charter/scripts/charter_check.py`, `charter/templates/person.toml`,
`charter/scripts/charter_container.py`, `charter/templates/container/entry.sh`, `charter/scripts/charter_local.py`,
`charter/bin/charter-local`, `charter/scripts/charter_person.py` (its one git command, the top level of the clone,
runs with no hook, so each git command of a local run does), `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`,
`docs/product.md`, `docs/contract.md`, `docs/decisions.md`, `README.md`, `tests/test_local_run.py`,
`tests/product.py`, `plans/work-item-235.md`.

## Tests

`tests/test_local_run.py` with the classes `Run`, `Ready`, `Start`, `Brief`, `Container`, `Checks`, `Gate`, `Text`,
`Contract`, `Record`, and `Texts`: the eleven named tests of the intent. They put a fake `gh` and a fake `docker` on
the path; the fake `docker` logs each command, changes a file in the folder of the mount of `/workspace` and prints a
result of `claude`, and the origin of the clone is a bare git repo in a temporary folder. The test of the checks also
runs the entry script with fake tools on the path, as the test of the container does. The product test gets the
scenario "a local run". The existing tests run as they are.
