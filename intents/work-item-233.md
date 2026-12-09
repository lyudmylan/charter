# Intent: the contract of a person, in a folder beside a repo that Charter does not control

Work item: #233. Approval: the merge of the change request that carries this file and its code.

## Goal

A person sets the factory up for a repo that Charter does not control with one command: the contract of the
person and the records of the runs are in a folder beside the local clone of the repo, and the repo gets no
file of Charter.

## In scope

- A new command of the plugin `charter`, `charter-person`, in `charter/bin/`, that runs a new script
  `charter/scripts/charter_person.py`, Python 3.11 and the standard library. It takes the folder of the person
  (`--folder DIR`), the local clone of the repo (`--target DIR`, here by default), the name of the repo
  (`--repo NAME`), its main branch (`--branch NAME`, `main` by default), the login of the person
  (`--person LOGIN`), the check commands of the repo (`--quality COMMAND`, repeatable), and the instruction
  files of the repo that an agent reads (`--instructions FILE`, repeatable, relative to the clone). A missing
  value is named, as in the setup step.
- It writes into the folder of the person, and nowhere else: the contract `charter.toml`, from a new template
  `charter/templates/person.toml`, and an empty folder `records/` for the records of the runs. It writes no file
  into the clone: after the command, the work tree and the index of the clone are as before.
- It refuses, and writes nothing, when the folder is the work tree of the clone or is inside it. The work tree
  is the top level that git gives for the clone, or the clone itself when it is no git work tree.
- One folder serves one repo. When the folder holds a contract of another repo (another `[repo]` name), the
  command refuses, names that repo, and writes nothing. When it holds the contract of the same repo, it writes
  nothing and says that the folder is set up already.
- The contract of a person: the table `[repo]` with `name` and `main_branch`; a new reserved table `[person]`
  with `name`, the login; no table `[source]`; `[checks] quality` with the check commands of the repo; and a new
  field of the schema `instructions.read`, a set, the instruction files of the repo that an agent reads. The
  checker `charter/scripts/charter_check.py` accepts a contract with `[person]` and no `[source]`, and takes it
  as its own effective contract, with no organization source. It refuses a contract with both `[person]` and
  `[source]`, because the rules of an organization for a person are out of scope. The command `source` on such a
  contract says that it has no source, and does not end in an error of Python.
- The scripts take the root of the code apart from the root of the contract. The commands that take the folder
  of the contract as the root of the code today get a parameter `--root DIR`: `charter-check all`,
  `charter-check boundary`, `charter-gate quality`, and `charter-gate product`. `charter-gate boundary` has it
  already. With no `--root`, the root stays the folder of the contract, so the commands of this repo and of a
  repo that the setup step wrote do not change. With `--root`, the quality checks and the product test run in
  that folder, and the files of the contract checks (the instruction files, the text-checked files, the absent
  paths) are read under it. `charter-check all` on a contract of a person fails when a file of
  `instructions.read` is missing under the root of the code.
- `docs/product.md` says what the level of a person is: the fourth owner of a rule, a contract in a folder of
  the person beside the clone, for a repo that another person leads, with no file of Charter in that repo; and
  the packaging names the command `charter-person`. `docs/contract.md` names the table `[person]`, the field
  `instructions.read`, and the parameter `--root`. `docs/decisions.md` gets a row for the choice: the contract
  and the records of a person live outside the repo, and the scripts take the root of the code as a parameter.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`,
  name the next version after 0.3.61.
- The product test, `tests/product.py`, gets the scenario "the folder of a person".

## Out of scope

The run, the reviewer, and the verdict for a repo of a person: their own work items. The records that a run
writes into `records/`. A change of the setup step for a repo that Charter controls and that has instruction
files of its own. The rules of an organization or a team for the contract of a person. A change of any file
under the closed paths, among them `charter.toml` and `AGENTS.md` of this repo.

## Acceptance checks

## Automatic checks

1. In a temporary git clone with one commit, the command writes `charter.toml` and an empty `records/` into a
   folder beside the clone; the written contract names the repo, the main branch, the person, the quality
   commands, and the instruction files; and `git status --porcelain` of the clone is empty after it.
   test: `tests/test_person.py::Setup.test_writes_the_folder_of_a_person_and_no_file_into_the_repo`
2. A folder that is the work tree of the clone, and a folder inside it, are refused with exit code 1, and
   nothing is written.
   test: `tests/test_person.py::Setup.test_refuses_a_folder_inside_the_work_tree`
3. A folder that holds the contract of another repo is refused with exit code 1, the message names that repo,
   and the contract is unchanged. A folder that holds the contract of the same repo gets no write, and the
   output says that it is set up already.
   test: `tests/test_person.py::Setup.test_one_folder_serves_one_repo`
4. A missing value is named, and nothing is written.
   test: `tests/test_person.py::Setup.test_a_missing_value_is_named`
5. The checker validates a written contract of a person with no source; it refuses a contract with both
   `[person]` and `[source]`; the command `source` on a contract of a person exits with code 1 and a message.
   test: `tests/test_person.py::Contract.test_the_contract_of_a_person_has_no_source`
6. `charter-gate quality --contract <folder>/charter.toml --root <clone>` runs the commands in the clone: a
   command that passes only in the clone passes, and without `--root` it fails.
   test: `tests/test_person.py::Root.test_the_quality_gate_runs_in_the_root_of_the_code`
7. `charter-check all <folder>/charter.toml --root <clone>` passes when the instruction files exist in the
   clone, and fails and names the file when one is missing; `charter-check boundary` with `--root` writes
   absolute paths under the clone.
   test: `tests/test_person.py::Root.test_the_contract_checks_read_the_files_under_the_root`
8. `charter-gate product` with `--root` runs the product test in that folder.
   test: `tests/test_person.py::Root.test_the_product_gate_runs_in_the_root_of_the_code`
9. The command `charter-person` exists in `charter/bin/` and is executable, both manifests name the same
   version, and `docs/product.md` names the level of a person and the command.
   test: `tests/test_person.py::Texts.test_the_command_the_version_and_the_product_document`
10. The existing tests still pass, among them the setup step and the commands with no `--root`.
   command: `python3 -m unittest discover -s tests`
11. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
12. The product test passes. Its new scenario "the folder of a person" shows the change: in a git clone of a
   sample app, `charter-person` writes the folder beside the clone, the clone has no change, `charter-gate
   quality` and `charter-check all` with `--contract` in the folder and `--root` at the clone pass, and a
   folder inside the clone is refused.
   command: `python3 tests/product.py`

## Manual checks

None.
