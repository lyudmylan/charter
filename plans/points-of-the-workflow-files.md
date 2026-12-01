# Plan: the small points on the workflow files and on the checkout of a run (#192)

Intent: `intents/points-of-the-workflow-files.md`, checks 1 to 7.
The boundary closes the workflow files to a run with no person, so a person builds the whole work item here.

## Steps

1. `review-code.yml`, in `.github/workflows/` and in `charter/templates/`: each of the four probes of a command
   of Charter loses the part that throws its error away, and gets a branch that prints one line.
2. The same two files: the step before the second read prints the denied commands of the first read after it
   moved the record, and two comments say what the record and the file of the names hold.
3. `review-code.yml` and `review-intents.yml`, in both folders: the comment above the step that posts.
4. `run.yml`, in both folders: the comment on the file of the second try of the planner, and `env -u` for the
   five variables of the runner in front of each of the three commands `claude -p`.
5. `charter/scripts/charter_run.py`: one paragraph on the files of the sandbox in the three briefs of the
   developer.
6. `docs/contract.md`: step 7 of the run, and the section of the reviewer of the code.
7. Both manifests: 0.3.40.
8. The older tests that hold the text of a probe.

## Files

- `.github/workflows/review-code.yml`, `charter/templates/review-code.yml`
- `.github/workflows/review-intents.yml`, `charter/templates/review-intents.yml`
- `.github/workflows/run.yml`, `charter/templates/run.yml`
- `charter/scripts/charter_run.py`
- `docs/contract.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_points_of_the_workflow_files.py`
- `tests/test_reviewer_reads.py`: the text of the probe of `diffs`, and the line of the denied commands, which
  is the one of the last step
- `tests/test_unread_files.py`: the text of the probe of `code` in the step that posts
- `intents/points-of-the-workflow-files.md`, `plans/points-of-the-workflow-files.md`

## Tests

`tests/test_points_of_the_workflow_files.py`: the classes `Probes`, `Agents`, and `Texts`. Each test cites the
intent and the number of its check. `Probes` runs each step of the workflow `review-code` with `bash -e`, in a
git repo, with the scripts of this repo and with a review script that fails. `Agents` runs each of the three
steps of an agent with a stand-in for `claude` that writes its environment to a file.

## Choices

- The error of a probe goes to the log, and one line follows. One line alone would say that the command gave
  no answer, and not why. For an older Charter the error is the usage text of the script, some lines long.
- The denied commands of the first read are printed in the step that moves the record. The last step is the
  same text in the two reviewer workflows, and a test compares them; a second place to read in that step
  would break that for one workflow.
- `env -u` in front of the command, and not `unset` in the step: the step keeps its own variables, and only
  the agent loses them.
- All five variables of the runner, and not the summary alone. The agent has no use for a file that gives a
  command to the runner, and the sandbox refuses the write to each of them.
- The variables are removed, and not set to a file that the agent can write. A file inside the folder would
  go into the commit, and the folder `.charter-run/` has a fixed list of files that the scripts read. A
  command that writes the summary without a look at the variable still fails; no case shows one.
- The command `result` does not change. It has no list of names of the sandbox, and such a list would be a
  guess: the names come from Claude Code. The brief tells the agent what the files are.
