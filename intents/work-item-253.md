# Intent: a run finds private material in its own change before it publishes it, and corrects it

Work item: #253. Approval: the merge of the change request that carries this file and its code.

## Goal

A run finds private material in its own change before it publishes it, and corrects it.

## In scope

- The reason, from the issue: the gate `private` of the verdict reads the added text of a change request only after
  the run published it. On a hit the verdict is "not ready", the rule of the answers starts no answer for it, and a
  person corrects the text. In this milestone one change request stopped so: a test named the home folder of the user
  of a container, and a pattern of the organization took it for a path of a computer.
- One check of the local state, with the rules of the gate `private` of today and no other: a new command of
  `charter/scripts/charter_run.py`, `private`, with `--contract FILE`, `--root DIR`, `--base COMMIT`, and the optional
  `--request FILE` (the text of the change request) and `--title TEXT`. It reads the effective contract with its
  organization source as the command `boundary` of `charter_check.py` does, builds the fact of the added text from the
  local state, in the form that `charter_facts_github.py` writes (each added line of each changed file of
  `<base>..HEAD` with its line number, each commit message of `<base>..HEAD`, the title, and the text), and gives it
  to `private_hits` of `charter_gate.py`, so the patterns, the fields, the signs of a search, and the name of the repo
  that is left out are the same as in the verdict. It prints one line for each hit, with the place (a path and a line
  number, the title, the text of the change request, or the message of a commit) and the field, and never the value.
  Exit codes: 0 no hit, or a contract with no text pattern (one line says that it checked nothing); 1 at least one
  hit; 2 cannot run, such as a contract that fails its checks or a base that is not a commit. A binary file and an
  empty file add no line, as in the collector.
- The brief of a correction: `charter_run.py brief` takes the optional `--private FILE`, the output of the command
  `private`, and then writes a brief for the developer that names each hit by its place and field, says that the
  patterns of the organization are not on this machine and that the agent removes or replaces the named text and
  changes nothing else, and says which places the agent cannot change: the title of the change request and the
  message of the commit come from the title of the issue. The text of the issue stays data under the line that marks
  it.
- The local run, `charter-local --issue N` of `charter/scripts/charter_local.py`: after the checks and the gate of the
  boundary, and before the push, the program checks the change with the same rules, on the contract of the person,
  the commits of the branch of the run against its base, the filled title, the filled text, and the commit message of
  the form. On a hit, the program prints one line for each hit, place and field, and the agent works once more in a
  container of the same form, on the same branch, with a brief that names the hits as the brief of a correction does;
  its change joins the commit of the run, made again with the same message, so that no commit that the run pushes
  holds the text that the turn removed; the texts are filled again from the result of that turn, the
  checks of the contract run again, and the change is checked again. A hit that stays after that turn does not stop
  the run: the run publishes as today, prints the hits that stay, and the verdict keeps its rule of today and gives
  the merge to a person. A change with no hit publishes as today, with no second turn. The record of the run says how
  many hits the check found before and after the correction, and holds no value.
- The run on the code host: its steps are in `.github/workflows/run.yml`, a file that a run of an agent does not
  change, and the source of the organization is removed before the agent starts, so the agent cannot read the
  patterns. This work item gives the two commands that the step needs, `charter_run.py private` and
  `charter_run.py brief --private`, and the change request names, in its section `## For the leader`, the step that a
  person adds in a work item of its own: after the step "Check the result against the boundary", with the source
  fetched, run `charter_run.py private` on the commit of the result, `out/agent/change-request.md`, and the title of
  the issue; on exit code 1, run the agent once more with the brief of a correction, fold its result into the commit of
  the result, and check again; a hit that stays publishes as today.
- `docs/product.md`: a run checks its own change against the patterns of the verdict before it publishes it, and the
  agent corrects each hit once; a hit that stays goes to a person by the verdict; the local run does it now, and the
  run on the code host after the step of its workflow. `docs/contract.md`: the command `private` of `charter_run.py`,
  its options, its output, and its exit codes, the option `--private` of `brief`, and the step of the local run.
  `docs/decisions.md`: a row in its group for the choice: the check runs where the source of the organization is,
  outside the agent, and gives the agent the place and the field and never the pattern or the value, because the
  source can be private and the agent machine holds none of it; the agent corrects once, and a hit that stays keeps
  the rule of the verdict.
- The docstrings of `charter_run.py` and `charter_local.py` name the new command and the new step.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same next version after 0.3.73.
- Tests in a new file `tests/test_private_material_before_publish.py`, with a temporary git repo for the command and
  the fakes of `gh` and `docker` of the tests of the local run. Each sample value is built from its parts when the test
  runs, as in `tests/test_private_material_in_each_change.py`, so no file of the repo holds a value that a pattern
  matches.
- The product test, `tests/product.py`, gets the scenario "private material before a local run publishes".

## Out of scope

A change of the patterns of the organization or of the rules of the gate `private`. The line
`False failure: private: <reason>`: a person writes it, and a run does not. A change of the verdict, of the rule of
the answers, or of the collector of the facts. A change of any file under the closed paths, among them
`.github/workflows/run.yml`, `charter.toml`, `AGENTS.md`, and `intents/**`: the step of the workflow is a work item
of a person. Patterns or a source of the organization on the machine of the agent. More than one turn of correction.
A change of the title of the issue or of the form of the commit message by the agent.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. In a temporary git repo with a contract whose `text.private_material_patterns`, `text.session_link_patterns`, and
   `text.project_name_patterns` each hold a sample value, a commit after the base that adds a line with a sample mail
   address, a commit message with a session link, and a text file of the change request with a project name make
   `charter_run.py private` exit with 1 and print the path with the line number, the message of the commit, and the
   text of the change request, each with its field; the output holds no sample value; a pattern next to a sign of a
   search, and the name of the repo, give no hit, as in the gate `private`.
   test: `tests/test_private_material_before_publish.py::Check.test_the_command_finds_each_hit_with_the_rules_of_the_verdict`
2. For the same added text, the hits of `charter_run.py private` are the hits of the gate `private` of
   `charter_gate.py` on the facts that the collector writes for it; a change with no hit exits with 0; a binary
   file and an empty file add no line; a contract with no text pattern exits with 0 and says that it checked nothing;
   a base that is not a commit exits with 2.
   test: `tests/test_private_material_before_publish.py::Check.test_the_command_and_the_gate_agree`
3. `charter_run.py brief --private FILE` writes a brief that names each place and field of the file, says that the
   title and the commit message come from the issue, holds no pattern of the contract, and keeps the text of the issue
   under the data line.
   test: `tests/test_private_material_before_publish.py::Brief.test_the_brief_names_each_hit_and_no_value`
4. A local run whose first agent turn, as the fake `docker` writes it, adds a line with a sample mail address: the
   program prints the hit with its place and field, starts a second container whose brief names the hit, and after
   the second turn removes the line publishes with `outcome: published`; the branch pushed to the fake origin holds
   one commit after its base, and no commit of it holds a sample value; the record counts one hit before and none
   after; no line of the output holds the value.
   test: `tests/test_private_material_before_publish.py::Local.test_the_agent_corrects_a_hit_before_the_push`
5. A local run whose second turn leaves the hit still publishes, prints the hit that stays, and the record counts it;
   a local run with no hit starts one container and publishes as today; a contract of a person with no text pattern
   starts one container.
   test: `tests/test_private_material_before_publish.py::Local.test_a_hit_that_stays_publishes_as_today`
6. Both manifests name the same version after 0.3.73; `docs/product.md` says that a run checks its own change for
   private material before it publishes it; `docs/contract.md` names `charter_run.py private` and `--private`;
   `docs/decisions.md` has a row that names the check of private material before a run publishes.
   test: `tests/test_private_material_before_publish.py::Texts.test_the_version_and_the_documents`
7. The existing tests still pass, among them the tests of the gate of private material, of the local run, and of
   `charter_run.py`.
   command: `python3 -m unittest discover -s tests`
8. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
9. The product test passes. Its new scenario "private material before a local run publishes" shows the change: with
   the clone, the bare origin, and a folder of a person whose contract holds a pattern of private material, a fake
   `gh` and a fake `docker` on the path, `charter-local --issue` on a ready issue whose first agent turn adds a line
   with a value of that pattern prints the hit with its place and field, starts a second turn, and prints
   `outcome: published`; no commit of the branch in the bare origin holds a value of the pattern.
   command: `python3 tests/product.py`

## Manual checks

10. After a person adds the step of the workflow `run` that the change request names, a run on the code host of an
   issue whose work adds a home folder of a computer to a test corrects it before it opens the change request, and
   the verdict of that change request passes the gate `private`. who: the leader, on the code host. Not automatic:
   the check needs the change of a workflow file, which a run of an agent does not make, a network, a real code host,
   the organization source, and a model.
11. On a Linux computer with `docker`, `gh` logged in as the person, and a token of Claude, with a contract of the
   person that holds a pattern of private material, `charter-local --issue` on an issue whose work writes such a
   value corrects it before the push. who: the leader, on the computer of the leader. Not automatic: the check needs a
   container tool, a network, a real code host with a login, and a model, and a run of an agent has none of them.
