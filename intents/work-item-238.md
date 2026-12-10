# Intent: the verdict of a local run, its evidence record in the folder of the person, and the merge by the tier

Work item: #238. Approval: the merge of the change request that carries this file and its code.

## Goal

The verdict of a local run writes the evidence record as a file and merges the change request under the login of the
person when the tier allows it.

## In scope

- The reason, from the issue: a local run (#235) ends as a change request, the reviewer of the code reviews it (#236),
  and the answers of a local run (#237) close its review loop, but no verdict reads the result. On the code host the
  workflow `verdict` reads the facts, writes the evidence record, and merges a tier whose approver is `agent`; a local
  run gets the same decision on the computer of the person, from local facts, and writes nothing to the code host but
  the push of an update and the merge.
- A new option of `charter-local`, `--verdict`, with `--contract`, `--root`, and `--issue N`. `--verdict` with
  `--review` or with `--answer` is refused by the parser, and `--skill` with `--verdict` is refused as today. The
  program, not an agent, does each step, and stops at the first step that fails:
  1. The start of `--review` today: the contract of the person, its hosts, the folder beside the clone, a clone with a
     `.git` folder and no change, the login of `gh`, and the change request of `run/<N>` open, with its head commit and
     its base branch fetched from `origin`. No token of Claude is needed: the verdict starts no agent.
  2. The quality checks on the head commit: the clone detached at the head commit, each command of `checks.quality` of
     the contract of the person in a fresh container of the image of `charter-container` with no token of Claude, as
     after the developer of a local run. Each command gives one result, `pass` or `fail`, in the fact of the checks,
     named by its command. A failed command does not stop the verdict: the verdict is then not ready.
  3. The facts: the program builds the facts of the verdict from the local state, in the form of the facts of the code
     host: the change request, from no fork, its branch `run/<N>`, the open issue `N` linked, the head commit, the
     changed paths against the merge base, the results of step 2, no unresolved thread, the severities of the reports
     of the issue in `reviews/`, oldest first, as the reports of the reviewer of the code, the commit of the newest
     report, the changed files that it did not read, the line of the reviewer on the dropped findings of the agent
     (`Dropped findings of the agent: <n> accepted, <n> not accepted`) of the newest report, the dropped findings of
     the records of the answers in the form of today, `Dropped finding: by the agent of a run: <finding>: <reason>`,
     the commits that an answer answered, the count of the lines `For a person:` of the newest answer, whether an
     answer on the small points ran, and the run, from the newest record of the local run of the issue in `records/`.
     The tier comes from the paths: the facts hold no label and no approval of an issue.
  4. The decision: the function of today, `gate_verdict` of `charter/scripts/charter_gate.py`, with the effective
     values of the contract of the person, and the record of today, `build_record`. The decision of the code host
     does not change: `charter_gate.py verdict` gives the same output and the same record as before this work item for
     the same facts. The program prints the verdict and each reason, as `charter-gate verdict` does.
  5. The evidence record: one JSON file in a new folder `evidence/` of the folder of the person,
     `evidence/<stamp>-issue-<N>.json`, in the form of the evidence record of today, with the head commit that the
     verdict read in `head_commit`, and with the fields of the local run: the address of the change request and, after
     step 6, the outcome of the merge (`merged`, `a person merges`, `update failed`, `merge refused`), the commit of
     the update when the main branch moved, and the results of the quality checks on it. The record is written also
     when the verdict is not ready. Nothing of it goes into the clone or the change request. The folder `records/`
     does not hold it, so the records of the runs and of the answers read as before.
  6. The merge: when the record says that the verdict merges (`merge_by_verdict` true), the program fetches the base
     branch again. When its tip is not an ancestor of the head commit, the main branch moved: the program merges that
     tip into the head commit in the clone with a merge commit by the git identity of the person and no hook, runs each
     command of `checks.quality` again in a fresh container on the merge commit, and pushes it to `run/<N>` of
     `origin` with no force and no hook. Then `gh pr merge <number> --merge --match-head-commit <commit>` with the
     login of the person, at the commit that the program pushed or at the head commit that the verdict read. A merge
     conflict, a failed check on the merge commit, a refused push, or a merge that the code host refuses merges
     nothing: the program prints that a person merges with the cause, a conflict or a failed check leaves the branch
     `run/<N>` of `origin` as it was, and the exit code is 1. When the record says that a person merges, the program
     merges nothing and prints one line, `merge: a person merges: <the reason>`, with the address of the change
     request and the path of the evidence record.
  7. The program posts no check, no status, no comment, and no review, changes no text of the change request, and
     calls no other command that writes to the code host. The clone goes back to the branch where it was at the end,
     also after a failure, with no change.
- The exit code: 0 the verdict merged, 3 the verdict is ready and a person merges, 1 not ready, refused, or a failed
  step, and 2 cannot run (no `gh`, no `docker`). The first line printed names the verdict.
- The template of the contract of a person, `charter/templates/person.toml`, writes one tier for each path,
  `[tiers.all]` with `paths = ["**"]`, `review = "deep"`, `approver = "leader"`, and `approvals = 1`, and
  `[review] code_blocks = false`, each with a comment line that says that a person merges until the person sets the
  approver `agent` and the flag `code_blocks` to true. So the verdict of a local run merges nothing until the person
  changes the contract. `charter-check all` with `--root` passes on a contract that `charter-person` writes.
- `docs/product.md`: the level of a person says that the verdict of a local run reads the results of the checks and
  the reports, writes the evidence record as a file in the folder of the person, and merges under the login of the
  person when the tier gives the merge to `agent`, after it took the newest main branch in and ran the checks again;
  the packaging names `--verdict`. `docs/contract.md`: the option `--verdict`, its steps, its exit codes, the folder
  `evidence/`, the fields of the local run in the record, and the tier of the contract of a person. `docs/decisions.md`:
  a row for the choice, the evidence record of a local run is a file in the folder of the person and the verdict
  posts no check, because the program writes nothing to the code host of a repo that Charter does not control but the
  push and the merge, and the login of the person does each write.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  next version after 0.3.66.
- Tests in a new file `tests/test_local_verdict.py`, with a fake `gh` and a fake `docker` on the path, as the tests of
  the answers of a local run do: the fake `docker` runs or fails a check command by its text, the fake `gh` records
  each call and answers `pr view` and `pr merge`, the reports and the records are fixtures in the folder of the
  person, and the origin is a bare git repo in a temporary folder.
- The product test, `tests/product.py`, gets the scenario "the verdict of a local run".

## Out of scope

A check of the code host that the verdict reads: the contract of the person names only commands. The rules of the
main branch in the repo, an approving review, and the auto-merge of the code host. The record of a release. A review
of the head commit or an answer started by `--verdict`: the verdict reads the reports that `--review` and `--answer`
wrote. A verdict that starts by itself at the end of `--answer`. A merge method other than a merge commit. A change of
the decision `gate_verdict`, of `answer_of`, of the facts collector of the code host, and of the workflow `verdict`. A
code host other than GitHub, a container tool other than `docker`, and Windows. A change of any file under the closed
paths, among them `charter.toml`, `AGENTS.md`, `intents/**`, and `.github/**` of this repo.

## Acceptance checks

## Automatic checks

1. With a contract of a person whose one tier has the approver `agent` and `review.code_blocks` true, quality checks
   that pass, a closed report of the reviewer of the code on the head commit, and a main branch that did not move,
   `charter-local --verdict --issue 7` writes one evidence record in `evidence/` with the verdict ready,
   `merge_by_verdict` true, and the head commit, calls `gh pr merge` with `--match-head-commit` and the head commit,
   exits with code 0, and leaves the clone with no change, on the branch where it was.
   test: `tests/test_local_verdict.py::Merge.test_a_ready_change_of_an_agent_tier_is_merged_under_the_login_of_the_person`
2. With the tier of the template, whose approver is `leader`, and an otherwise ready change, the program calls no
   `gh pr merge`, prints one line `merge: a person merges: <the reason>` with the address of the change request and
   the path of the evidence record, and exits with code 3; with a report of the reviewer of the code that is open at
   the threshold, or that names another commit, or a quality command that fails, the verdict is not ready, the
   record says so with its reasons, no merge is called, and the exit code is 1.
   test: `tests/test_local_verdict.py::Tier.test_each_other_tier_and_a_change_that_is_not_ready_leave_the_merge_to_a_person`
3. For local facts of each case (ready in an agent tier, a tier of a person, the shadow period of the code review, an
   open report, a report on another commit, files not read, a failed quality check, a dropped finding of the agent
   that the reviewer accepted, and one that it did not accept), the facts that the program builds from the folder of
   the person give the verdict, the reasons, and the merge of `charter_gate.gate_verdict`, and `charter_gate.py
   verdict` gives the same output and record as before this work item for the same facts.
   test: `tests/test_local_verdict.py::Decision.test_the_local_verdict_takes_the_decision_of_today`
4. With a main branch of the bare origin that moved after the merge base, the program merges its tip into the head
   commit, runs each quality command again in a fresh container on the merge commit, pushes the merge commit to
   `run/7` with no force, and calls `gh pr merge` with `--match-head-commit` and that commit; the record names the
   commit of the update and the results of the checks on it. With a quality command that fails on the merge commit,
   or a main branch that conflicts, the program pushes nothing, calls no `gh pr merge`, leaves `run/7` of the origin
   at the head commit of before, prints that a person merges with the cause, and exits with code 1.
   test: `tests/test_local_verdict.py::Update.test_a_moved_main_branch_is_taken_in_and_checked_again_before_the_merge`
5. The program calls no `gh pr comment`, no `gh pr review`, no `gh pr edit`, and no `gh api` that writes, and no
   other `gh` command but the reads, `pr merge`, and none at all for a tier of a person; the only push is the update
   of step 6.
   test: `tests/test_local_verdict.py::Host.test_the_verdict_writes_no_check_and_no_comment_on_the_code_host`
6. The commands of the containers of the checks, as the fake `docker` records them, hold no token of Claude; the
   evidence record is a JSON file in `evidence/` of the folder of the person, in the form of the record of
   `build_record`, with `head_commit`, the address of the change request, and the outcome of the merge, also for a
   verdict that is not ready; `records/` and the clone hold no evidence record. `--verdict` with `--review` or with
   `--answer` is refused; with no `gh` or no `docker` on the path the program exits with code 2 and names the tool; a
   change request of `run/<N>` that is not open is refused with exit code 1 before any container; a code host that
   refuses the merge gives the outcome `merge refused` and exit code 1.
   test: `tests/test_local_verdict.py::Record.test_the_evidence_record_is_a_file_in_the_folder_of_the_person`
7. The template of the contract of a person writes the tier `all` with the approver `leader` and `review.code_blocks`
   false, and `charter-check all` with `--root` passes on a contract that `charter-person` wrote; both manifests name
   the same version after 0.3.66; `docs/product.md` names the verdict of a local run and `--verdict`;
   `docs/contract.md` names `--verdict` and `evidence/`; and `docs/decisions.md` has a row that names the evidence
   record of a local run in the folder of the person.
   test: `tests/test_local_verdict.py::Texts.test_the_template_the_version_and_the_documents`
8. The existing tests still pass, among them the tests of the local run, of the review and of the answers of a local
   run, of the merge by tier, and of the verdict.
   command: `python3 -m unittest discover -s tests`
9. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
10. The product test passes. Its new scenario "the verdict of a local run" shows the change: with the clone, the bare
   origin, and the folder of the scenario "a local run", a fake `gh` and a fake `docker` on the path, a closed report
   of the reviewer of the code on the head commit, and a contract of the person whose tier has the approver `agent`
   and `review.code_blocks` true, `charter-local --verdict --issue` writes the evidence record of the head commit in
   `evidence/`, calls `gh pr merge` at the head commit, posts no comment, exits with code 0, and leaves the clone with
   no change; with the contract that `charter-person` wrote, it merges nothing and exits with code 3.
   command: `python3 tests/product.py`

## Manual checks

11. On a Linux computer with `docker` and `gh` logged in as the person, after a local run whose review loop closed on
   the head commit, with a contract of the person whose tier has the approver `agent` and `review.code_blocks` true,
   `charter-local --verdict --issue <N>` runs the checks, writes the evidence record in `evidence/`, takes in the main
   branch when it moved, and merges the change request under the login of the person; the change request has no new
   comment, no check, and no changed text; with the approver `leader`, it prints that a person merges and merges
   nothing. who: the leader, on the computer of the leader. Not automatic: the check needs a container tool, a
   network, and a real code host with a login, and a run of an agent has none of them.
