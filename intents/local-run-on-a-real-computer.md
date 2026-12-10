# Intent: a local run on a real computer reads the result of its agent, and its verdict merges after it took the main branch in

Work item: #250. Approval: the merge of the change request that carries this file and its code.

## Goal

A local run on a real computer ends as "published" when its agent succeeds, and its verdict merges a change request
after it took a moved main branch in.

## In scope

- The reason, from the issue: the manual checks of a local run on a real computer found two faults that the tests with
  fake tools did not show.
  1. The firewall of the container, `charter/templates/container/init-firewall.sh`, printed its last line,
     `firewall: set; the container reaches only: <hosts>`, on the standard output. The standard output of the
     container is the output of `claude --output-format json`, and the program reads it as JSON, so each real run
     ended as "failed agent" with no result.
  2. After the verdict pushed a merge commit, it asked for the merge at once. The code host had not yet computed the
     state of the new commit and refused: "Pull Request is not mergeable". Seconds later the change request could
     merge.
- The firewall writes that line on the error stream. Each other line of the firewall and of the entry script goes
  to the error stream already, so the two write nothing on the standard output before `claude` starts.
- The merge of the verdict, in `charter_local.merge_change`: only when the program pushed a merge commit in this
  verdict, it prints one line, `verdict: the merge waits until the code host gives the state of <commit>, up to
  <seconds> seconds`, and asks `gh pr view <number> --json headRefOid,mergeable` up to a limit of tries, a fixed
  number of seconds apart, about one minute in all, until the head commit is the pushed commit and the state is
  `MERGEABLE`. Then `gh pr merge` as today.
  - The state `CONFLICTING` at the pushed commit ends the wait at once: no merge, the outcome `merge refused`, with
    the cause `the code host reports a conflict at <commit>` on the line `merge: a person merges: ...`, exit code 1.
  - At the limit with no state, the program asks for the merge one time, and its result gives the outcome as today.
  - With no push, there is no wait and one `gh pr merge`, as today.
  - The number of tries and the seconds between them are constants of the module, so a test sets the seconds to 0.
    The `<seconds>` of the printed line is the number of tries less one, times the seconds between them: the time
    between the first ask and the last one.
- `docs/contract.md`: the error stream of the firewall, and the wait before the merge. `docs/decisions.md`: a row for
  the wait.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  next version after 0.3.68.

## Out of scope

A wait for the checks of the code host or for an approving review. A wait before a merge with no push. A change of the
decision `gate_verdict`, of the outcomes of the merge, and of the workflow `verdict` of the code host. A code host
other than GitHub. A change of any file under the closed paths, among them `charter.toml`, `AGENTS.md`, and
`.github/**` of this repo.

## Acceptance checks

## Automatic checks

1. A run of the firewall script with fake tools that succeeds writes nothing on the standard output, and the line
   `firewall: set; the container reaches only: <hosts>` is on the error stream.
   test: `tests/test_container.py::Recipe.test_the_firewall_writes_nothing_on_the_standard_output`
2. The entry script, with the firewall script of the recipe and fake tools, writes on the standard output only the
   output of `claude`, and `charter_run.agent_result` reads it as the result of the agent.
   test: `tests/test_container.py::Recipe.test_the_standard_output_of_the_container_is_the_output_of_claude_alone`
3. With a moved main branch, and a code host that gives first the head commit of before, then the state `UNKNOWN`,
   then `MERGEABLE` at the pushed commit, the program prints the line of the wait once, asks three times, and then
   calls `gh pr merge` at the pushed commit; the outcome is `merged` and the exit code is 0.
   test: `tests/test_local_verdict.py::Wait.test_the_merge_waits_until_the_code_host_can_merge_the_pushed_commit`
4. With the state `CONFLICTING` at the pushed commit, the wait ends, no `gh pr merge` is called, the evidence record
   has the outcome `merge refused`, the line `merge: a person merges:` names the conflict at the pushed commit, and
   the exit code is 1.
   test: `tests/test_local_verdict.py::Wait.test_a_conflict_that_the_code_host_reports_merges_nothing`
5. The default wait is about one minute. With the state `UNKNOWN` at each ask, the program asks up to the limit and
   then calls `gh pr merge` one time; a refusal of the code host gives the outcome `merge refused`, as today.
   test: `tests/test_local_verdict.py::Wait.test_at_the_limit_the_merge_is_asked_one_time`
6. With a main branch that did not move, the program asks no state, prints no line of the wait, and calls
   `gh pr merge` one time at the head commit.
   test: `tests/test_local_verdict.py::Wait.test_with_a_main_branch_that_did_not_move_the_merge_does_not_wait`
7. Both manifests name the same version after 0.3.68; `docs/contract.md` names the error stream of the firewall, the
   ask `gh pr view <number> --json headRefOid,mergeable`, and the cause of a conflict; `docs/decisions.md` has a row
   for the wait.
   test: `tests/test_local_verdict.py::Texts.test_the_version_and_the_documents_of_the_wait`
8. The existing tests still pass, among them the tests of the container and of the verdict of a local run.
   command: `python3 -m unittest discover -s tests`
9. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
10. The product test passes, among its scenarios "the verdict of a local run", where the merge goes at the head
   commit with no wait. That scenario has no moved main branch, so it does not show the wait: checks 3 to 6 do.
   command: `python3 tests/product.py`

## Manual checks

11. On the computer of the leader, with `docker` and `gh` logged in as the person, a local run of a ready issue ends
   as "published"; after its review loop closed, with a contract whose tier has the approver `agent` and
   `review.code_blocks` true, and a main branch that moved after the run, `charter-local --verdict --issue <N>` pushes
   the merge commit, prints the line of the wait, and merges the change request.
   who: the leader, on the computer of the leader. Not automatic: the check needs a container tool, a network, a
   model call, and a real code host with a login, and a run of an agent has none of them.
