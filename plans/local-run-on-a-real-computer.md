# Plan: local run on a real computer

## Steps

1. The firewall (`charter/templates/container/init-firewall.sh`): its last line, `firewall: set; the container
   reaches only: <hosts>`, goes to the error stream, with a comment that the standard output of the container belongs
   to `claude`.
2. The merge of the verdict (`charter/scripts/charter_local.py`):
   - New constants: `MERGE_WAIT_TRIES = 20`, `MERGE_WAIT_SECONDS = 3.0` (about one minute in all),
     `MERGE_STATE_FIELDS = "headRefOid,mergeable"`, and the states `MERGEABLE` and `CONFLICTING`; two new messages,
     `merge_wait` and `host_conflict`.
   - A new function `wait_mergeable`: it prints the line of the wait with `verdict_say`, then asks
     `gh pr view <number> --json headRefOid,mergeable`, and after each answer that is not ready sleeps
     `MERGE_WAIT_SECONDS`, up to `MERGE_WAIT_TRIES` asks. An answer that names another head commit, a failed ask, or
     no JSON counts as no state. It returns the cause of a refusal for `CONFLICTING` at the pushed commit, else None.
   - `merge_change`: when the target differs from the head commit that it started with, it calls `wait_mergeable`
     before `gh pr merge`; a cause gives the outcome `merge refused` with that cause, and no merge. With no push,
     nothing changes.
   - The text of the module names the wait.
3. Documents: `docs/contract.md` (the error stream of the firewall, in the part of `charter-container`; the wait, in
   step 5 of "The verdict of a local run"), `docs/decisions.md` (a row B15). `docs/product.md` has no sentence that
   the change makes stale.
4. Both manifests: 0.3.69.

## Files

`charter/templates/container/init-firewall.sh`, `charter/scripts/charter_local.py`,
`charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`, `docs/contract.md`,
`docs/decisions.md`, `tests/test_container.py`, `tests/test_local_verdict.py`,
`intents/local-run-on-a-real-computer.md`, `plans/local-run-on-a-real-computer.md`.

## Tests

`tests/test_container.py`, class `Recipe`: two new tests. The firewall script runs with fake `iptables`, `ip6tables`,
`ipset`, `dig`, and `curl`, and its standard output is empty. The entry script runs with the firewall script of the
recipe, fake tools of the firewall, a fake `setpriv` that runs the command after `--`, and a fake `claude` that prints
one JSON object; its standard output is that object alone, and `charter_run.agent_result` reads it.

`tests/test_local_verdict.py`, a new class `Wait` and a new test in `Texts`: the named tests of the intent. The fake
`gh` answers `pr view` with the field `mergeable` from a list of states in `FAKE_MERGEABLE`, one for each ask, at the
head commit of `run/7` of the bare origin, or at the head commit of before for a state with the prefix `old:`; with
that list set, it refuses `pr merge` as the code host does until the last answer was `MERGEABLE` at the commit of the
merge. With no list, each answer is `MERGEABLE`, so the existing tests do not wait. The tests of the wait run the
verdict in the process of the test, with `MERGE_WAIT_SECONDS` set to 0 and, for the limit, `MERGE_WAIT_TRIES` set to 4.
The existing tests run as they are.
