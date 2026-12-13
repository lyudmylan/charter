# Intent: the commands `extract` and `round` serve the intent reviewer as well as the reviewer of the code

Work item: #240, the second of four change requests. Approval: the merge of the change request that carries this file and its code.

## Goal

The commands `extract` and `round` of `charter_review.py` take the report of the intent reviewer when a caller asks for
it, so the workflow `review-intents` can call them in the next change request, in place of its own shell. With no
such request they do as before.

## In scope

- The reason: the workflow `review-intents` takes the report out of the final answer of the reviewer, and chooses the
  report of the round, with `jq` and `awk`. The commands `extract` and `round` hold the same logic, and the workflow
  `review-code` and the review of a local run call them, but they know only the marker of the reviewer of the code.
- `charter_review.py`: the commands `extract` and `round` get the option `--reviewer`, with the choices `code` and
  `intent`, and the default `code`. With `intent`, the marker is `<!-- charter-intent-review -->`, and the three
  messages of `round` name a try, the word of the workflow `review-intents`, in place of a read. The help of the
  script names the option.
- With no option, or with `--reviewer code`, each command takes the same marker and prints the same messages as
  before, so the workflow `review-code` and the review of a local run do not change.
- `docs/contract.md`, the list of the commands in the section "The reviewer of the code": one item on the option.
- Both manifests name the next version after 0.3.70.

## Out of scope

- A change of a workflow: the next change request of the issue makes the workflow `review-intents` and its template
  call the two commands with `--reviewer intent`, and the one after it takes the workflow `run`. The workflow of this
  repo takes the scripts of its base branch, so the workflow change runs with the option only after this change is
  merged.
- The other commands of the script, and the marker of each other caller.
- A row in `docs/decisions.md`: the choice to call the commands from the workflow is the one of the next change
  request, and it writes the row.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. `extract --reviewer intent` takes the report from the marker of the intent reviewer by the rules of `extract`, and
   a final answer with only the marker of the reviewer of the code gives no report, no out file, and the exit code 1.
   test: `tests/test_extract_and_round_serve_the_intent_reviewer.py::Commands.test_extract_takes_the_marker_of_the_reviewer`
2. `round --reviewer intent` takes the second report when it holds the marker of the intent reviewer, else the first,
   and its messages name a try; with neither it writes no file and ends with 1.
   test: `tests/test_extract_and_round_serve_the_intent_reviewer.py::Commands.test_round_takes_the_marker_and_names_a_try`
3. With no option, or with `--reviewer code`, the two commands take the marker of the reviewer of the code and print
   the messages of a read, as before; the help of each command names the option; another value is refused.
   test: `tests/test_extract_and_round_serve_the_intent_reviewer.py::Commands.test_with_no_option_the_commands_do_as_before`
4. Both manifests name the same version after 0.3.70, and `docs/contract.md` names the option in the list of the
   commands.
   test: `tests/test_extract_and_round_serve_the_intent_reviewer.py::Texts.test_the_version_and_the_contract`
5. The existing tests of the two commands, of the workflow `review-code`, and of the review of a local run still pass.
   command: `python3 -m unittest discover -s tests`
6. The quality checks and the contract checks of this repo pass, and the product test passes as before: it runs the
   commands of `charter/bin` and no command of this change.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
   command: `python3 tests/product.py`

## Manual checks

None. The change is a script option with no caller yet; checks 1 to 5 run each case of it, and no step of a
workflow or a run of an agent calls it before the next change request.
