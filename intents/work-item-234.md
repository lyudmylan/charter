# Intent: the container of a local run, with the code of the repo, no file of Charter, and a list of hosts

Work item: #234. Approval: the merge of the change request that carries this file and its code.

## Goal

An agent of a local run works in a container that holds the code of the repo and no file of Charter, and its
network reaches only the hosts of a list.

## In scope

- The reason, from the issue: on the computer of a person, an agent with no person present can reach the files,
  the logins, and the other repos of that person. The documentation of Claude Code puts such a run in a container
  or a virtual machine, with its sandbox as an optional second layer, and a test on 2026-12-09 showed that
  bubblewrap does not start in a default container. So the container is the boundary of a local run.
- The list of hosts is a new field of the schema, `container.hosts`, a set of host names, in the contract of a
  person. The template `charter/templates/person.toml` writes it with the host of the model, `api.anthropic.com`,
  and a comment that the person adds the hosts of the tools of the repo, such as a package registry. The checker
  accepts a contract of a person with the field. A host is a bare name: no scheme, no port, no path, no wildcard,
  no space. `charter/schema/contract.toml` and `docs/contract.md` name the field.
- The recipe of the image, in a new folder `charter/templates/container/`:
  - `Dockerfile`: a base image with Node, Claude Code installed with npm, the tools of the firewall (iptables,
    ipset, and a resolver tool), a user that is not root with a uid other than 0, and a block for the tools of the
    repo between the two marker lines `# charter:toolchain:start` and `# charter:toolchain:end`, as the toolchain
    block of the workflows. The recipe copies no file of Charter into the image apart from the firewall script and
    the entry script.
  - `init-firewall.sh`, as the script of the reference dev container of Claude Code: the policies of the chains
    INPUT, OUTPUT, and FORWARD are DROP; loopback and DNS are open; each other connection out goes only to the
    addresses that the hosts of the list resolve to, held in one ipset; answers to allowed connections come back.
    The hosts come in one variable of the environment, `CHARTER_HOSTS`, and the script refuses a value that is not
    a bare host name. At its end the script checks that a fixed host outside the list is not reached, and ends
    with an error when it is.
  - `entry.sh`: runs the firewall as root, ends the container when the firewall fails, and then starts `claude`,
    with the arguments that the command gave, as the user that is not root, with no way back to root: no sudo rule
    for that user.
- A new command of the plugin `charter`, `charter-container`, in `charter/bin/`, that runs a new script
  `charter/scripts/charter_container.py`, Python 3.11 and the standard library. It takes the contract of the
  person (`--contract FILE`) and the clone (`--root DIR`), as the other commands of a person do, and has two
  subcommands:
  - `build` writes the recipe into the folder of the person, under `container/`, with the block of the toolchain
    filled from a file of the person (`--toolchain FILE`, optional; no file gives an empty block, and a file with a
    marker line is refused as in the setup step), and builds the image with the container tool, `docker`. It writes
    no file into the clone.
  - `run` starts one agent in a fresh container of that image, with the arguments after `--` for `claude`. The
    command that it builds: the container is removed at its end (`--rm`); the clone is the one mount, at
    `/workspace`, which is the folder where the agent works; the folder of the person, the home folder of the
    person, the folder of the settings of Claude of the person, the git config, the SSH keys and the socket of the
    SSH agent, and the socket of the container tool are not mounted; the container gets the capabilities
    `NET_ADMIN` and `NET_RAW` that the firewall needs, and no other added capability, and is not privileged; the
    hosts of `container.hosts` go in `CHARTER_HOSTS`.
  - The token of Claude comes from the environment of the person: the command passes each of
    `ANTHROPIC_API_KEY` and `CLAUDE_CODE_OAUTH_TOKEN` that is set by its name only (`--env NAME`), so its value is
    in no argument, no printed line, and no file. With neither set, `run` refuses and names the two. No token of
    the code host goes in (`GITHUB_TOKEN`, `GH_TOKEN`, and the other tokens of the code host that the boundary of a
    run names), also when the environment of the person holds one; no env file is used.
  - Both subcommands take `--print`: they print the command of the container tool, one argument per line, and run
    nothing. The tests use it, with no container tool.
  - It refuses, and starts nothing: a contract with no `[person]`; a contract with no `container.hosts` or an empty
    one, or a host that is not a bare name, naming the host; a folder of the person that is the clone or inside it,
    as `charter-person` refuses it; a root that is no folder. A missing container tool, when it must run, is
    "cannot run", exit code 2, and names the tool.
- `docs/product.md`: the level of a person says that a local run of an agent works in a container that holds the
  clone and no file of Charter, with a network that reaches only the hosts of the contract of the person; the
  packaging names the command `charter-container`. `docs/contract.md`: the command, its two subcommands, the
  mounts, the token, and the field. `docs/decisions.md`: a row for the choice, the container is the boundary of a
  local run and not the sandbox of Claude Code, with the reason of the issue.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  next version after 0.3.62.
- The product test, `tests/product.py`, gets the scenario "the container of a run".

## Out of scope

A sandbox of Claude Code inside the container. Windows. A container tool other than `docker`. The records of a
local run in `records/`, and the brief and the publishing of a local run: their own work items. A change of the
run on the code host. A run of the container in the tests: a run of an agent has no container tool, so the start
of a real container is the manual check. A change of any file under the closed paths, among them `charter.toml`,
`AGENTS.md`, and `.github/**` of this repo.

## Acceptance checks

## Automatic checks

1. The template of the contract of a person writes `container.hosts` with `api.anthropic.com`; `charter-check all`
   with `--root` passes on a contract that `charter-person` wrote; a contract with a host that holds a scheme, a
   port, a path, a wildcard, or a space fails, and the message names the host.
   test: `tests/test_container.py::Contract.test_the_contract_of_a_person_holds_the_list_of_hosts`
2. The recipe creates a user with a uid other than 0, installs Claude Code, holds the two marker lines of the
   toolchain once each, and copies no file of Charter apart from the firewall script and the entry script; the
   entry script runs the firewall before `claude`, ends when the firewall fails, starts `claude` as the user that
   is not root, and no file of the recipe gives that user a sudo rule.
   test: `tests/test_container.py::Recipe.test_the_image_holds_claude_code_a_user_that_is_not_root_and_the_block_of_the_toolchain`
3. The firewall script sets the policies of INPUT, OUTPUT, and FORWARD to DROP, opens loopback and DNS, allows
   out only the addresses of one ipset filled from the hosts of `CHARTER_HOSTS`, refuses a value that is not a bare
   host name, and ends with an error when a fixed host outside the list is reached.
   test: `tests/test_container.py::Recipe.test_the_firewall_refuses_each_connection_except_to_the_hosts_of_the_list`
4. `charter-container build --print` writes the recipe into `container/` of the folder of the person, with the
   steps of a toolchain file between the marker lines, and the clone has no change (`git status --porcelain` is
   empty); a toolchain file with a marker line is refused with exit code 1; the printed command builds the image
   from that folder.
   test: `tests/test_container.py::Command.test_build_writes_the_recipe_into_the_folder_of_the_person`
5. `charter-container run --print -- -p hello` prints a command that removes the container at its end, mounts the
   clone at `/workspace` and nothing else, works in `/workspace`, adds `NET_ADMIN` and `NET_RAW` and no other
   capability, is not privileged, passes the hosts of the contract in `CHARTER_HOSTS`, and ends with `-p` and
   `hello` for `claude`; no argument names the folder of the person, the home folder, `.claude`, `.ssh`,
   `.gitconfig`, `SSH_AUTH_SOCK`, or the socket of the container tool.
   test: `tests/test_container.py::Command.test_run_mounts_the_clone_and_no_folder_of_the_person`
6. With a fake `CLAUDE_CODE_OAUTH_TOKEN` and a fake `GH_TOKEN` and `GITHUB_TOKEN` in the environment, the printed
   command holds `--env CLAUDE_CODE_OAUTH_TOKEN` by name, does not hold the value of any of the three, and names no
   token of the code host; no file in the folder of the person holds a value; with neither token of Claude set,
   `run` exits with code 1 and names `ANTHROPIC_API_KEY` and `CLAUDE_CODE_OAUTH_TOKEN`.
   test: `tests/test_container.py::Command.test_the_token_of_claude_comes_from_the_environment_by_name`
7. The command refuses with exit code 1, and prints no command, a contract with no `[person]`, a contract with no
   or an empty `container.hosts`, and a folder of the person inside the clone; with no `--print` and no container
   tool on the path, it exits with code 2 and names `docker`.
   test: `tests/test_container.py::Command.test_the_command_refuses_and_starts_nothing`
8. The command `charter-container` exists in `charter/bin/` and is executable, both manifests name the same
   version after 0.3.62, `docs/product.md` names the container of a local run and the command, `docs/contract.md`
   names `container.hosts` and the command, and `docs/decisions.md` has a row that names the container as the
   boundary of a local run.
   test: `tests/test_container.py::Texts.test_the_command_the_version_and_the_documents`
9. The existing tests still pass, among them the tests of the folder of a person.
   command: `python3 -m unittest discover -s tests`
10. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
11. The product test passes. Its new scenario "the container of a run" shows the change: in a git clone of a sample
   app with the folder of a person beside it, `charter-container build --print` writes the recipe into the folder
   and the clone has no change, and `charter-container run --print` prints a command that mounts the clone and not
   the folder, names the token of Claude by name only, and passes the hosts of the contract.
   command: `python3 tests/product.py`

## Manual checks

12. On a Linux computer with `docker`, from the folder of a person beside a clone, `charter-container build` and
   then `charter-container run -- -p "<a prompt that tries the limits>"` start one agent in the container. The
   agent reads and changes a file of the clone, cannot read the folder of the person or the home folder of the
   person, holds no token of the code host and no git login, reaches `api.anthropic.com`, and cannot reach a host
   outside the list; after the run the container is gone.
   who: the leader, on the computer of the leader. Not automatic: the check needs a container tool, a network, and
   a model call, and a run of an agent has none of them.
