# Charter

[![tests](https://github.com/lyudmylan/charter/actions/workflows/tests.yml/badge.svg)](https://github.com/lyudmylan/charter/actions/workflows/tests.yml)
[![verdict](https://github.com/lyudmylan/charter/actions/workflows/verdict.yml/badge.svg)](https://github.com/lyudmylan/charter/actions/workflows/verdict.yml)

Engineering discipline framework for human-agent teams: the AI-native software development
lifecycle, including the software factory, through the eyes of the engineering leader. This
version is built for Claude Code.

Charter is a written contract and the checks that enforce it. The organization owns the gates,
the team owns the skills, and a person stays in control without approving every step.

## The factory

The factory takes a ready issue to a merged change request, with an agent that does the work and checks and
reviewers that are not its author. A person starts it and decides at its limits.

- **A run on the code host.** The workflow `run` runs an agent on a ready issue, with no person present, and
  opens a change request. See [The run](docs/contract.md#the-run).
- **The local run of a person.** `charter-local` runs the same steps on the computer of a person, for a repo
  that Charter does not control. See [The local run](docs/contract.md#the-local-run).
- **The isolation of a run.** On a computer of a person, each step of a local run runs in the sandbox runtime or
  in a container, with no file of Charter. See [The isolation](docs/contract.md#the-isolation-of-a-local-run).
- **Two reviewers.** The intent reviewer answers a closed list of questions for each intent and plan; the
  reviewer of the code reviews the change against its intent and its plan. See
  [The intent reviewer](docs/contract.md#the-intent-reviewer) and
  [The reviewer of the code](docs/contract.md#the-reviewer-of-the-code).
- **The verdict that merges by tier.** The approver of the risk tier merges: a person, or the verdict when the
  approver of the tier is `agent` and each condition holds. See
  [The merge by the verdict](docs/contract.md#the-merge-by-the-verdict).

## Documents

| Document | Content |
|---|---|
| [`docs/product.md`](docs/product.md) | What Charter is and why |
| [`docs/contract.md`](docs/contract.md) | The contract files, their fields, and the checker |
| [`AGENTS.md`](AGENTS.md) | The rules for work in this repo |
| [`intents/`](intents/) | The intent of each work item: goal, scope, acceptance checks |

## Layout

| Path | Content |
|---|---|
| `charter.toml` | The contract of this repo |
| `charter/schema/contract.toml` | The schema of a contract: fields, kinds, directions |
| `charter/scripts/charter_check.py` | The checker. Python 3.11 or later, standard library only. |
| `charter/scripts/charter_gate.py` | The gates of a change: link, documents, quality, verdict |
| `charter/scripts/charter_facts_github.py`, `.github/workflows/` | The gates on GitHub. With `done`, `small`, and `collect` of `charter/scripts/charter_milestone.py`, the only parts that know the code host |
| `charter/scripts/charter_setup.py`, `charter/templates/` | The setup step: one command sets a repo up, from the templates |
| `charter/bin/` | The commands of the plugin: `charter-setup`, `charter-update`, `charter-person`, `charter-container`, `charter-local`, `charter-check`, `charter-gate`, `charter-facts-github`, `charter-run`, `charter-review`, `charter-milestone` |
| `tests/` | The tests and the sample files |
| `evals/` | The test set of the intent reviewer: real cases, and the command that runs them, `python3 evals/intent-review/run.py`. Each case is one run of the model |
| `charter-practices/` | The practices plugin: light skills with their eval cases. To use it in a session: `claude --plugin-dir charter-practices` |

## Use Charter in a repo

Install the two plugins, then run `charter-setup --repo NAME --source ADDRESS --source-version TAG --leader LOGIN`
in the root of the repo. It writes the contract, the rules, the intents folder, and the workflows, and
prints the steps that a person does by hand. `docs/contract.md` has the details.

## Checks

Before a push, two commands: `python3 charter/scripts/charter_gate.py quality --contract charter.toml` runs the
quality checks that `charter.toml` lists, and `python3 charter/scripts/charter_check.py all charter.toml` runs
the contract checks. The quality checks of this repo run the test suite with `python3 tests/suite.py`, which runs each
test file in a process of its own, several at a time; its option `--jobs N` sets how many.

The checker reads the organization source from a local cache. `docs/contract.md` says how to populate it.

## License

Apache 2.0. See `LICENSE` and `NOTICE`.
