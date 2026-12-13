# Plan: the commands `extract` and `round` serve the intent reviewer as well as the reviewer of the code (#240)

Intent: `intents/extract-and-round-serve-the-intent-reviewer.md`, checks 1 to 6.

## Steps

1. `charter/scripts/charter_review.py`: a table of the two reviewers, each with its marker and the word of its
   workflow, `read` or `try`. `report_of` takes the marker as an argument, with the marker of the code as the default.
   `extract` and `round_report` take the reviewer, with `code` as the default, and the three messages of `round` name
   the word of the reviewer. The commands `extract` and `round` get the option `--reviewer`, with the choices `code`
   and `intent` and the default `code`. The help of the script names the option.
2. `docs/contract.md`: one item in the list of the commands of the section "The reviewer of the code".
3. Both manifests: 0.3.71.

## Files

`charter/scripts/charter_review.py`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `docs/contract.md`,
`tests/test_extract_and_round_serve_the_intent_reviewer.py`,
`intents/extract-and-round-serve-the-intent-reviewer.md`, `plans/extract-and-round-serve-the-intent-reviewer.md`.

## Tests

`tests/test_extract_and_round_serve_the_intent_reviewer.py`, a new file: the class `Commands` calls the two commands
through the command line and as functions, with and without the option, on records and reports that the test writes;
the class `Texts` reads the manifests, the contract, and the help of the script.
