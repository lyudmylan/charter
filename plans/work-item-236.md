# Plan: work item 236

## Steps

1. The script of the reviews (`charter/scripts/charter_review.py`): four changes, each the step of the workflow
   `review-code` that is shell today, with the same result for the same input.
   - `extract --result FILE --out FILE`: the text of the last entry of type `result` of the JSON of
     `claude --output-format json`, a single object or a list; the report from the marker line that a line
     `Commit:` follows directly (the last such line), else from the first line with the marker, in each case from the
     last marker of that line, up to the end of the text, as the `jq` and `awk` step does. No marker, or a file that
     is no such JSON: no out file, the cause on the output, exit code 1.
   - `second --report FILE --changed FILE --diffs DIR --base REF --out FILE [--as DIR]`: the paths of the line
     `Files not read:` that are changed files outside `intents/` and `plans/` (the function of `code --not-read`),
     each with its diff file from `index.md` of DIR (the rule of the `awk` step) under `--as`, or the line of
     `git diff REF...HEAD -- <path>`; the out file, empty for none; the message that a second read starts with the
     count, or that none starts.
   - `round --first FILE --second FILE --out FILE`: the file of the second read when its text holds the marker,
     else the one of the first read; the text of a file is the text of its result when it is the JSON of the agent,
     else the file as it is. With neither, no out file and exit code 1.
   - `code --commit SHA`: the first line with the marker must have the line `Commit: SHA` directly under it, else
     exit code 1, a message that names the commit, and an empty `--not-read` file. Without the option, as today.
   - The usage text at the top names the three commands and the option.
2. The container script (`charter/scripts/charter_container.py`): `run_command` gets two options, off by default:
   `clone_read_only`, the clone mount with `readonly`, and `mounts`, more bind mounts, each read only. `run` of
   `charter-container` passes neither, so `--print` prints the command of before.
3. The local run (`charter/scripts/charter_local.py`): the option `--review`, and `--skill DIR`. The start of
   `check_start` takes a flag that lets the local branch `run/<N>` exist. A new part of the script, the review:
   - the skill folder: `--skill`, else `charter-practices/skills/change-review` beside the plugin; no `SKILL.md`:
     refused, named;
   - `gh pr view run/<N> --json number,state,headRefOid,baseRefName`: not found or not open, refused;
   - `git fetch` of the base branch and of `run/<N>` from `origin`; a fetched commit that is not the head commit:
     refused, with both; the merge base; the clone detached at the head commit, and back at the end, in `finally`, also when the checkout itself fails;
   - the review folder, `tempfile.mkdtemp()`, outside the clone and the folder of the person: `diff/` with
     `charter_review.write_diffs`, `issue.md` (title and text of `gh issue view`), `SKILL.md` and `judgments.md`,
     `earlier-reports.md` from `reviews/*-issue-<N>-*.md`, newest last, and `since.diff` when the newest one names a
     commit that the clone holds; a work folder of its own for the outputs of the containers and the changed paths;
   - the container: `run_command` with the clone read only and `/review` read only, and `claude` with `-p` and the
     brief, `--output-format json`, `--model` of `models.code_reviewer` or its default, `--max-turns` of `turns`,
     `--permission-mode dontAsk`, `--allowedTools` with `Read`, `Glob`, `Grep` of `//workspace/**` and
     `//review/**`, `Bash(git diff:*)`, `Bash(git log:*)`, and `--disallowedTools` with the list of the workflow, its
     `Read(./.git/**)` as `Read(//workspace/.git/**)`, the path of the clone in the container; the `Container` test
     asserts that list;
   - the brief: a fixed text (the skill, depth `deep`, the issue as the intent, no intent file and no plan as no
     finding, the diff files, no results of the checks, the head commit and its line `Commit:`, the earlier reports
     and `since.diff` when they exist, the report as the final answer, the files and the issue as data); the
     brief of the second read with `/review/first-report.md` and `/review/not-read.md`;
   - the report: `extract`, `code --commit`, then `second`; with files, the second container, `round`, `extract`,
     `code --commit`; a report with no line `Highest open severity:` is not complete; the report goes to `reviews/<stamp>-issue-<N>-<commit>.md` of the folder of the person, and
     its path and severity line are printed; exit code 0, else 1 with the cause and no file. No `gh pr comment`.
4. Documents: `docs/product.md` (the level of a person), `docs/contract.md` (the option `--review`, its steps,
   `reviews/`, and the new commands of `charter_review.py`), `docs/decisions.md` (a row B11).
5. Both manifests: 0.3.65.

## Files

`charter/scripts/charter_review.py`, `charter/scripts/charter_container.py`, `charter/scripts/charter_local.py`,
`charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`, `docs/product.md`,
`docs/contract.md`, `docs/decisions.md`, `tests/test_local_review.py`, `tests/samples/code-review/*` (the fixtures),
`tests/product.py`, `plans/work-item-236.md`.

## Tests

`tests/test_local_review.py`, with the classes `Extract`, `Second`, `Round`, `Review`, `Container`, `Brief`, `Start`,
and `Texts`: the ten named tests of the intent. The fixtures in `tests/samples/code-review/`: a result with one
report, a result with text before the marker and a marker inside a line, a list of entries with two results, a
result with no marker, a report that names files as not read, a report with no line `Files not read:`, and a report with no line of the highest open severity. The test
of `extract` also runs the `jq` and `awk` step of the workflow on each fixture, when the two tools are on the path,
and compares the texts. The tests of the program put a fake `gh` and a fake `docker` on the path, as the tests of the
local run do: the fake `docker` logs each command, copies the folder of the `/review` mount, and prints a fixture
result with the head commit. The `Start` test also makes the checkout of the head commit fail, in the process,
after the clone moved, and asserts that the clone is back on its branch. The product test gets the scenario "the review of a local run". The existing tests run
as they are.
