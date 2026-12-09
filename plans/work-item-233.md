# Plan: work item 233

## Steps

1. The schema (`charter/schema/contract.toml`): a new field `instructions.read`, a set: the instruction files of the
   repo that an agent reads, relative to the root of the code.
2. The checker (`charter/scripts/charter_check.py`):
   - a new reserved table `[person]` with a text `name`. A repo contract with `[person]` needs no `[source]`; one with
     both is refused. A contract with neither still needs `[source]`, as today.
   - `effective_contract` takes a contract of a person as its own effective contract, with no organization source;
     its origin says so.
   - `source` on a contract of a person fails with code 1 and a message: it has no source.
   - `all` and `boundary` get `--root DIR`, the root of the code; with no `--root` it is the folder of the contract.
     `all` reads the instruction file, the text-checked files, the absent paths, and each file of
     `instructions.read` under the root; a missing file of `instructions.read` is a failure that names it.
3. The gate (`charter/scripts/charter_gate.py`): `quality` and `product` get `--root DIR`; the commands run there, by
   default in the folder of the contract. `boundary` keeps its `--root`.
4. A new script `charter/scripts/charter_person.py` and its command `charter/bin/charter-person`: the flags
   `--folder`, `--target`, `--repo`, `--branch`, `--person`, `--quality` (repeatable), `--instructions` (repeatable).
   A missing value of `--folder`, `--repo`, `--person`, or `--quality` is named (asked in a terminal, as the setup
   step does). It refuses a folder that is the work tree of the clone or inside it (the top level of git, or the
   clone itself without git), a folder with a contract of another repo (it names the repo), and an instruction file
   that is not relative to the clone. A folder with the contract of the same repo gets no write and the output says
   that it is set up already. Else it writes `charter.toml` from a new template `charter/templates/person.toml` and
   an empty `records/`. It writes nothing into the clone.
5. Documents: `docs/product.md` (the level of a person, the command `charter-person` in the packaging),
   `docs/contract.md` (the table `[person]`, the field `instructions.read`, `--root`, the command), `docs/decisions.md`
   (a row in group B), `README.md` (the list of the commands).
6. Both manifests: 0.3.62.

## Files

`charter/schema/contract.toml`, `charter/scripts/charter_check.py`, `charter/scripts/charter_gate.py`,
`charter/scripts/charter_person.py`, `charter/bin/charter-person`, `charter/templates/person.toml`,
`charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`, `docs/product.md`,
`docs/contract.md`, `docs/decisions.md`, `README.md`, `tests/test_person.py`, `tests/product.py`.

## Tests

`tests/test_person.py` with the classes `Setup`, `Contract`, `Root`, and `Texts`: the nine named tests of the
intent, and four more that no check names: a folder inside a clone with no git, a clone or a folder of the person
that is no folder (exit code 2), an instruction file outside the clone, and a contract with neither `[person]` nor
`[source]`. The test of check 7 also tries `no_read` and an `instructions.read` path outside the root. The product test gets the scenario "the folder of a person". The existing tests run as they are.
