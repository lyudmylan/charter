# Intent: a local run on a ready issue, with one command, that ends as a change request under the login of the person

Work item: #235. Approval: the merge of the change request that carries this file and its code.

## Goal

A person starts a local run on a ready issue of the repo with one command, and the run ends as a change request in
that repo under the login of the person.

## In scope

- The reason, from the issue: the run of today is a workflow of the code host, which a label starts. A repo that
  Charter does not control holds no workflow of Charter, and only an admin of a repo can attach a runner to it. So
  the run of a person is a program on the computer of the person, with the folder of the person (#233) and the
  container (#234).
- A new command of the plugin `charter`, `charter-local`, in `charter/bin/`, that runs a new script
  `charter/scripts/charter_local.py`, Python 3.11 and the standard library. It takes the contract of the person
  (`--contract FILE`), the clone (`--root DIR`), and the number of the issue (`--issue N`). The code host is GitHub,
  reached with the command `gh` of the person; the container tool is `docker`, as in `charter-container`. The
  program, not the agent, does each step, in this order, and stops at the first step that fails:
  1. The start: the contract has `[person]`; the folder of the person is not the clone or inside it; the work tree
     of the clone has no change; its `.git` is a folder; the login that `gh` gives (`gh api user`) is the
     `[person] name` of the contract, else the program refuses and names both logins. The program never changes
     the login of `gh` or the git config of the person.
  2. The issue is ready: `gh issue view` gives it open, and its text holds the three headings `## Goal`,
     `## Acceptance checks`, and `## Out of scope`. Else the program names the state or each missing heading.
  3. The brief: a fixed text, then the text of the issue under the line that marks it as data, as the brief of a
     run does today. The text of the issue serves as the intent: its goal, its checks, and what is out of scope.
     The fixed text names each instruction file of `instructions.read`, tells the agent to change only the clone,
     to commit nothing, and to end with a summary of the change; it names no file of Charter and holds no word
     `Charter`. The run writes no intent file and no plan file, and the brief asks for none.
  4. The developer in the container: a branch `run/<N>` from the head of the main branch of the contract, then
     one fresh container of the image of `charter-container`, with the command line of `charter-container run`
     (the clone at `/workspace`, the firewall, the hosts, the token of Claude by its name only) and one more mount:
     the `.git` folder of the clone, read only, over `/workspace/.git`, so the agent cannot change the git config,
     the hooks, or the branches that the program runs git on afterwards. The arguments for `claude`: the brief with
     `-p`, `--output-format json`, and `--dangerously-skip-permissions`, because the container is the boundary of a
     local run. The output of the container is the result of the agent, kept in a temporary folder.
     `charter-container run` itself does not change: the read-only mount is an option of the script that only the
     local run uses.
  5. The quality checks of the contract of the person: each command of `checks.quality` runs in a fresh container
     of the same image, with the same mounts, the same firewall, and no token of Claude, not on the computer of
     the person, because the agent changed the code that the checks run. The entry script of the recipe,
     `charter/templates/container/entry.sh`, gets a second form: with the first argument `--check`, it runs the one
     command after it with `sh -c` as the user that is not root, after the firewall, in place of `claude`.
  6. The gate of the boundary: the changed paths, each added, changed, or deleted path of the work tree against the
     base commit, go through the gate `boundary` of `charter_gate.py` with the contract of the person. A changed
     file of `instructions.read` also fails the gate. A run with no changed path ends with the outcome "no change".
  7. The push: one commit of the program on the branch of the run, by the git identity of the person, with each
     git command of the program run with `core.hooksPath=/dev/null`, then `git push` of the branch to `origin`,
     with no force.
  8. The change request: `gh pr create` on the main branch, with the title and the text in the form of the
     contract of the person. The commit message, the title, and the text hold no text of Charter (no word
     `Charter`, no marker of a run, no block of a run) and no attribution: a line of the summary of the agent that
     names a tool as the author, such as `Co-Authored-By:` or `Generated with`, is removed, as `charter_run.py text`
     removes it today.
- The form of the change request is a new table of the schema in the contract of a person, `[request]`, with three
  fields, `title`, `body`, and `commit`, each a text with the places `{number}`, `{title}` (the title of the
  issue), and `{summary}` (the summary of the agent). `charter/schema/contract.toml` names the table, and the checker
  refuses another place in braces and names it. The template `charter/templates/person.toml` writes the table with
  the title of the issue as the title and the commit message, and `Closes #{number}`, a blank line, and the summary
  as the text. With no table the program uses the same defaults.
- The record of the run: one JSON file in `records/` of the folder of the person for each run that passes the
  start, also for a run that fails: the issue, the branch, the outcome (published, not ready, no change, failed
  check, failed gate, failed agent), the reason, the turns, the duration in seconds, the cost in US dollars (from
  the result of the agent, empty when there is none), the commit, and the address of the change request. Nothing of
  the record goes into the clone or the change request.
- After a run that publishes nothing, the clone goes back to the branch where it was, the push and the change
  request do not happen, and the changes of the agent stay as one commit on the local branch `run/<N>`, so the person
  can read them. The exit code: 0 published, 1 refused or failed, 2 cannot run (no `gh`, no `docker`), and the tool
  is named.
- `docs/product.md`: the level of a person says that the person starts a local run on a ready issue with one
  command, and the run ends as a change request under the login of the person, with the record in the folder of the
  person; the packaging names the command `charter-local`. `docs/contract.md`: the command, its steps, the table
  `[request]`, and the record. `docs/decisions.md`: a row for the choice, the program and not the agent pushes and
  opens the change request, and the quality checks of a local run run in the container, with the reasons above.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  next version after 0.3.63.
- The tests use a fake `gh` and a fake `docker` on the path, as the tests of the run and of the container do: the
  fake `docker` changes a file in the folder of the mount of `/workspace` and prints a result of `claude`, and the
  origin of the clone is a bare git repo in a temporary folder.
- The product test, `tests/product.py`, gets the scenario "a local run".

## Out of scope

The planner and the reviewer of intents for such an issue, and the plan of a local run: they wait for the review of
the Plan phase by the leader. The reviewer, the answers, the verdict, the merge: their own work items. A start by a
label or by an event of the code host. A code host other than GitHub, a container tool other than `docker`, and
Windows. The choice of the model of the agent of a local run. A change of the run on the code host. A change of any
file under the closed paths, among them `charter.toml`, `AGENTS.md`, and `.github/**` of this repo.

## Acceptance checks

## Automatic checks

1. With a fake `gh` and a fake `docker`, `charter-local --issue 7` on a ready issue pushes the branch `run/7` to
   the bare origin with one commit that holds exactly the change of the fake agent and no intent file or plan file,
   calls `gh pr create` once with the base, the branch, and the title of the issue, exits with code 0, and the clone
   has no change and is back on the branch where it was.
   test: `tests/test_local_run.py::Run.test_a_ready_issue_ends_as_a_change_request`
2. The fake `gh` that gives an issue that is closed, or a text without `## Acceptance checks`, makes the program exit
   with code 1, name the state or the heading, start no container, push nothing, and call no `gh pr create`.
   test: `tests/test_local_run.py::Ready.test_an_issue_that_is_not_ready_starts_nothing`
3. A login of `gh` that is not the `[person] name` of the contract, a clone with a change in its work tree, a
   contract with no `[person]`, and a folder of the person inside the clone are refused with exit code 1, before any
   container; with no `gh` or no `docker` on the path the program exits with code 2 and names the tool.
   test: `tests/test_local_run.py::Start.test_the_program_refuses_before_the_container`
4. The brief names each file of `instructions.read`, holds the text of the issue after the line that marks it as
   data, and its fixed text holds no word `Charter`, no path of the plugin, and no name of an intent file or a plan
   file.
   test: `tests/test_local_run.py::Brief.test_the_brief_names_the_instruction_files_and_no_file_of_charter`
5. The command of the container of the agent, as the fake `docker` records it, mounts the clone at `/workspace` and
   its `.git` read only over `/workspace/.git`, names the token of Claude by its name only, and ends with `-p`, the
   brief, `--output-format json`, and `--dangerously-skip-permissions`; `charter-container run --print` prints the
   same command as before this work item, with no mount of `.git`.
   test: `tests/test_local_run.py::Container.test_the_agent_runs_in_the_container_with_git_read_only`
6. Each command of `checks.quality` runs as `--check` and the command in a fresh container with no token of Claude,
   and not on the computer of the person: a check command that would write a file outside the clone leaves no such
   file; a failed check gives the outcome "failed check", and nothing is pushed. The entry script runs the command
   after `--check` as the user that is not root, after the firewall.
   test: `tests/test_local_run.py::Checks.test_the_quality_checks_run_in_the_container`
7. A fake agent that changes a file of `instructions.read`, or a path under `boundary.no_write` of the contract of
   the person, gives the outcome "failed gate" and the path; a fake agent that changes nothing gives "no change";
   in both cases nothing is pushed, the clone is back on its branch, and the changes of the agent are a commit on the
   local branch `run/<N>`.
   test: `tests/test_local_run.py::Gate.test_a_change_of_a_closed_path_publishes_nothing`
8. With a summary of the agent that holds a line `Co-Authored-By:` and a line `Generated with` a tool, the commit
   message, the title, and the text of the change request hold neither line, no word `Charter`, and no marker of a
   run, and follow the form of `[request]` of the contract; each git command of the program runs with
   `core.hooksPath=/dev/null`, and the push uses no force.
   test: `tests/test_local_run.py::Text.test_the_commit_and_the_change_request_hold_no_text_of_charter_and_no_attribution`
9. The template of the contract of a person writes `[request]` with `title`, `body`, and `commit`; `charter-check
   all` with `--root` passes on a contract that `charter-person` wrote; a field of `[request]` with a place in braces
   other than `{number}`, `{title}`, and `{summary}` fails, and the message names the place.
   test: `tests/test_local_run.py::Contract.test_the_contract_of_a_person_gives_the_form_of_the_change_request`
10. After a published run and after a failed one, `records/` of the folder of the person holds one JSON file for
   each, with the issue, the branch, the outcome, the reason, the turns, the duration, the cost from the result of
   the fake agent, the commit, and the address of the change request; the clone holds no record.
   test: `tests/test_local_run.py::Record.test_each_run_writes_its_record_in_the_folder_of_the_person`
11. The command `charter-local` exists in `charter/bin/` and is executable, both manifests name the same version
   after 0.3.63, `docs/product.md` names the local run and the command, `docs/contract.md` names the command and
   `[request]`, and `docs/decisions.md` has a row that names the program as the one that pushes and opens the change
   request.
   test: `tests/test_local_run.py::Texts.test_the_command_the_version_and_the_documents`
12. The existing tests still pass, among them the tests of the folder of a person and of the container.
   command: `python3 -m unittest discover -s tests`
13. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
14. The product test passes. Its new scenario "a local run" shows the change: in a git clone of a sample app with a
   bare origin and the folder of a person beside it, with a fake `gh` and a fake `docker` on the path,
   `charter-local --issue` pushes the branch of the run to the origin, calls `gh pr create` with a text that holds
   no word `Charter`, writes the record in `records/` of the folder, and leaves the clone with no change.
   command: `python3 tests/product.py`

## Manual checks

15. On a Linux computer with `docker` and `gh` logged in as the person, from the folder of a person beside a clone
   of a repo of the person on GitHub, after `charter-container build`, `charter-local --issue <N>` on a ready issue
   with a small task ends as a change request in that repo, opened by the login of the person, with a commit by the
   person, no text of Charter and no attribution in the commit and the change request, and a record in `records/`
   with the turns, the duration, and the cost.
   who: the leader, on the computer of the leader. Not automatic: the check needs a container tool, a network, a
   real code host with a login, and a model call, and a run of an agent has none of them.
