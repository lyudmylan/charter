# Plan: work item 234

## Steps

1. The schema (`charter/schema/contract.toml`): a new set field `container.hosts`, the hosts that the network of the
   container of a local run reaches.
2. The checker (`charter/scripts/charter_check.py`): a host of `container.hosts` is a bare name (letters, digits,
   hyphens, and dots between labels): a scheme, a port, a path, a wildcard, or a space fails, and the message names
   each such host. One regular expression, `BARE_HOST`, that the new script uses too.
3. The template of the contract of a person (`charter/templates/person.toml`): a table `[container]`, before
   `[checks]`, with `hosts = ["api.anthropic.com"]` and a comment that the person adds the hosts of the tools of the repo.
4. The recipe of the image, a new folder `charter/templates/container/`:
   - `Dockerfile`: `node` as the base, the tools of the firewall (`iptables`, `ipset`, `dnsutils`), `curl`, `git`,
     Claude Code from npm, the block of the toolchain between `# charter:toolchain:start` and
     `# charter:toolchain:end` (`%{toolchain}`), a user `agent` with the uid 1001, and one `COPY` of the two
     scripts. No `USER` line: the entry script starts as root and drops to `agent`.
   - `init-firewall.sh`: checks each host of `CHARTER_HOSTS` before any rule; the policies of INPUT, OUTPUT, and
     FORWARD are DROP (and of IPv6 too); loopback, DNS, and the answers of allowed connections are open; the
     addresses of the hosts go into one ipset, the one other way out; at the end, `example.com` must not be reached.
   - `entry.sh`: runs the firewall, ends when it fails, and starts `claude "$@"` as `agent` with `setpriv`, with no
     capability left.
5. A new script `charter/scripts/charter_container.py` and its command `charter/bin/charter-container`:
   `--contract FILE --root DIR`, the subcommands `build [--toolchain FILE] [--print]` and
   `run [--print] [-- ARGS...]`. It refuses (exit code 1, no command printed) a contract with no `[person]`, no or
   an empty `container.hosts`, a host that is not a bare name, a folder of the person that is the clone or inside
   it (the check of `charter-person`), a root that is no folder, a toolchain file with a marker line or that is
   missing, and, for `run`, neither `ANTHROPIC_API_KEY` nor `CLAUDE_CODE_OAUTH_TOKEN` set. A missing `docker` with
   no `--print` is "cannot run", exit code 2. `build` writes `container/` into the folder of the person and builds
   the image `charter-run-<repo>` from it. `run` builds `docker run --rm --interactive --mount type=bind,...,
   target=/workspace --workdir /workspace --cap-add NET_ADMIN --cap-add NET_RAW --security-opt no-new-privileges
   --env CHARTER_HOSTS=... --env <token name> IMAGE ARGS...`; `--tty` when the terminal is one.
6. Documents: `docs/product.md` (the level of a person, the packaging), `docs/contract.md` (the field, the command,
   the list of the commands), `docs/decisions.md` (a row B9, after B8, the level of a person),
   `README.md` (the list of the commands).
7. Both manifests: 0.3.63.

## Files

`charter/schema/contract.toml`, `charter/scripts/charter_check.py`, `charter/templates/person.toml`,
`charter/templates/container/Dockerfile`, `charter/templates/container/init-firewall.sh`,
`charter/templates/container/entry.sh`, `charter/scripts/charter_container.py`, `charter/bin/charter-container`,
`charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`, `docs/product.md`,
`docs/contract.md`, `docs/decisions.md`, `README.md`, `tests/test_container.py`, `tests/product.py`.

## Tests

`tests/test_container.py` with the classes `Contract`, `Recipe`, `Command`, and `Texts`: the eight named tests of
the intent. The test of the firewall also runs the script with fake `iptables`, `ip6tables`, `ipset`, `dig`, and
`curl` on the path: a value that is not a bare host ends it before any rule, the log shows the order of the rules,
and a reached outside host ends it with an error. The product test gets the scenario "the container of a run". The
existing tests run as they are.
