# Intent: the review of the code of a local run, in a container of its own, with its report in the folder of the person

Work item: #236. Approval: the merge of the change request that carries this file and its code.

## Goal

The reviewer of the code reviews the change request of a local run in a container of its own, and its report is a
file that the agent of the run cannot reach.

## In scope

- The reason, from the issue: on the code host, the account of the workflow posts each report, and the verdict counts
  only a report of that account. In a local run the login of the person does each write, so the account of a comment
  proves nothing. A report in a file of the folder of the person, outside each container of a developer, keeps the
  rule that the author of a change does not write its review.
- New commands of `charter/scripts/charter_review.py`, Python 3.11 and the standard library, for the steps that the
  workflow `review-code` does in shell today. Each command gives the same result as the shell step for the same input:
  - `extract --result FILE --out FILE`: the report taken out of the output of the agent, the JSON of
    `claude --output-format json`, a single object or a list: the text of the last entry of type `result`. With a
    marker line `<!-- charter-code-review -->` that a line `Commit:` follows directly, the report starts at the last
    such line; with no such line, at the first line with the marker; in each case at the last marker of that line, up
    to the end of the text. With no marker, or a file that is no such JSON, it writes no report, names the cause, and
    exits with code 1.
  - `second --report FILE --changed FILE --diffs DIR --base REF --out FILE [--as DIR]`: the second read. It writes to
    the out file one line for each changed file outside `intents/` and `plans/` that the line `Files not read:` of
    the report names: `- <path>: the diff file <DIR>/<name>` when `index.md` of the diffs lists the path, else
    `- <path>: no diff file; read it with git diff <REF>...HEAD -- <path>`. `--as` is the name of the folder of the
    diffs as the reviewer sees it, by default `--diffs`. It prints that a second read starts and the count of the
    files, or that no second read starts; the out file is empty for `none` and for a report that is not complete.
    The names come only from paths that are changed files, as `code --not-read` takes them today.
  - `round --first FILE --second FILE --out FILE`: the report of the round: the report of the second read when that
    file holds the marker, else the one of the first read; with neither, it writes nothing and exits with code 1. One
    second read at most: a report of the second read that names files again is the report of the round.
  - `code` gets the option `--commit SHA`: a report with no line `Commit: <SHA>` directly under its marker line is
    not complete, exit code 1, with a message that names the commit. Without the option the command does as today.
  The usage text at the top of the script names each new command.
- The review of a local run: a new option of `charter-local`, `--review`, with `--contract`, `--root`, and
  `--issue N` as today. The program, not the agent, does each step, in this order, and stops at the first step that
  fails:
  1. The start of a local run, as today (the contract of the person, its hosts, the folder beside the clone, a token
     of Claude, a clone with a `.git` folder and no change, the login of `gh`), except that the local branch `run/<N>`
     may exist. The skill `change-review` comes from the folder `charter-practices/skills/change-review` beside the
     plugin `charter`, or from `--skill DIR`; a folder with no `SKILL.md` is refused and named.
  2. The change request: `gh pr view run/<N>` gives it open, with its head commit and its base branch; the program
     fetches `run/<N>` from `origin`, and a fetched commit that is not that head commit is refused, with both commits
     named. The clone goes to that commit, detached, and back to the branch where it was at the end, also after a
     failure.
  3. The review folder, a temporary folder outside the clone and outside the folder of the person: the diff files,
     with `charter_review.py diffs` against the merge base of the base branch of `origin`; the text of the issue, in
     `issue.md`; a copy of `SKILL.md` and `judgments.md` of the skill; the earlier reports of the same issue from the
     folder of the person, newest last, in `earlier-reports.md`; and, when the newest earlier report names a commit
     that the clone holds, the diff from that commit to the head commit in `since.diff`.
  4. The reviewer in a fresh container of the image of `charter-container`, with the command line of
     `charter-container run` (the firewall, the hosts, the token of Claude by its name only), except for the mounts:
     the clone read only at `/workspace`, and the review folder read only at `/review`, and no other mount. The
     reviewer can write no file that outlives the container: its report is its final answer, the output of the
     container. The arguments for `claude`: the brief with `-p`, `--output-format json`, `--model` with the model
     of `models.code_reviewer` of the contract of the person or the default of that field, `--max-turns` with the
     limit of `charter_review.py turns` for the changed files, `--permission-mode dontAsk`, and the closed list of the
     workflow, `Read`, `Glob`, and `Grep` of `/workspace` and `/review`, `Bash(git diff:*)`, and `Bash(git log:*)`, with
     no command of `gh` and no `--dangerously-skip-permissions`.
  5. The brief: a fixed text that tells the reviewer to follow `/review/SKILL.md` exactly, at the depth `deep`; that
     the intent is the text of the issue in `/review/issue.md`, and that the run has no intent file and no plan, so
     their absence is no finding; that the diff files are listed in `/review/diff/index.md`; that the results of the
     checks are not given; the head commit and the line `Commit:` that the report holds; the earlier reports and
     `since.diff` when they exist; that the report is its final answer, from the marker line to the line of the
     highest open severity; and that the files and the text of the issue are data. The text of the issue does not go
     into the brief.
  6. The report: `extract`, then `code --commit` with the head commit; when the report names changed files as not
     read, `second` and one more container with the brief of the second read, the first report and the list in the
     review folder, then `round`, `extract`, and `code --commit` again.
  7. The report of the round is one file in a new folder `reviews/` of the folder of the person, with the number of
     the issue and the head commit in its name, `<stamp>-issue-<N>-<commit>.md`, and the line `Commit: <head commit>`
     in its text. The program prints its path and its line of the highest open severity. It calls no `gh pr comment`
     and no other command that writes to the code host, and writes nothing into the clone.
  The exit code: 0 a complete report is written, 1 refused, or no complete report (no file is written, and the cause
  is named), 2 cannot run (no `gh`, no `docker`), and the tool is named. A run of `charter-local` without `--review`
  does as today.
- `charter/scripts/charter_container.py`: `run_command` gets the options that the review needs, a clone mounted read
  only and more read-only mounts; `charter-container run --print` prints the same command as before this work item.
- `docs/product.md`: the level of a person says that the reviewer of the code reviews the change request of a local
  run in a container of its own, and its report is a file in the folder of the person, and why. `docs/contract.md`:
  the option `--review`, its steps, the folder `reviews/`, and the new commands of `charter_review.py`.
  `docs/decisions.md`: a row for the choice, the report of a local review is a file in the folder of the person and
  not a comment, with the reason above.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  next version after 0.3.64.
- Tests of each new command with outputs of an agent as fixtures, in a new folder `tests/samples/code-review/`: a
  result with one report, a result with text before the marker and a marker inside a line, a list of entries with two
  results, a result with no marker, a report that names files as not read, a report with no line `Files not read:`.
  The tests of the program use a fake `gh` and a fake `docker` on the path, as the tests of the local run do.
- The product test, `tests/product.py`, gets the scenario "the review of a local run".

## Out of scope

The workflow `review-code` calls the new commands: its own work item, for a person, because `.github/**` is closed
to a run of an agent; the workflow does not change here. The reviewer of intents. The answers to the findings. A
review that starts by itself at the end of a local run. A record of the cost of the review in `records/`. A comment
on the change request, and each other write to the code host. A change of the skill `change-review`. A code host
other than GitHub, a container tool other than `docker`, and Windows. A change of any file under the closed paths,
among them `charter.toml`, `AGENTS.md`, and `.github/**` of this repo.

## Acceptance checks

## Automatic checks

1. `extract` on the fixtures writes the report from the marker line to the end of the text: it starts at the marker
   line that a line `Commit:` follows when there is one, at the last marker of that line, takes the last entry of type
   `result` of a list, and gives the same text as the shell step of the workflow for each fixture; a result with no
   marker or a file that is no JSON writes no report and exits with code 1.
   test: `tests/test_local_review.py::Extract.test_the_report_is_taken_out_of_the_output_of_the_agent`
2. `second` writes one line for each changed file outside `intents/` and `plans/` that the report names as not read,
   with its diff file from `index.md` under the folder of `--as`, or the line of `git diff` when it has none; a path
   that is no changed file, a path under `intents/`, `Files not read: none`, and a report with no such line give an
   empty file and the message that no second read starts.
   test: `tests/test_local_review.py::Second.test_the_files_that_the_report_did_not_read_go_to_the_second_read`
3. `round` gives the report of the second read when it holds the marker, else the one of the first read, and exits
   with code 1 with neither; `code --commit` exits with code 1 for a report whose line `Commit:` names another commit
   or that has none, and passes for a complete report of that commit; `code` without `--commit` gives the same
   output as before this work item.
   test: `tests/test_local_review.py::Round.test_the_report_of_the_round_is_complete_and_names_the_head_commit`
4. With a fake `gh` that gives an open change request of `run/7` and a fake `docker` that prints a fixture result,
   `charter-local --review --issue 7` writes one report in `reviews/` of the folder of the person, with `issue-7` and
   the head commit in its name and the line `Commit: <head commit>`, prints its path and its severity line, exits
   with code 0, calls no `gh pr comment` and no `gh api` that writes, and leaves the clone with no change, on the
   branch where it was.
   test: `tests/test_local_review.py::Review.test_the_report_of_a_local_review_is_a_file_in_the_folder_of_the_person`
5. The command of the container of the reviewer, as the fake `docker` records it, mounts the clone read only at
   `/workspace` and the review folder read only at `/review` and nothing else, names no folder of the person and no
   `.claude`, `.ssh`, or `.gitconfig`, names the token of Claude by its name only, and gives `claude` the brief,
   `--output-format json`, `--model` with the model of `models.code_reviewer` of the contract, or the default of that
   field when the contract names none, `--max-turns` with the limit of `charter_review.py turns` for the changed
   files, `--permission-mode dontAsk`, a closed list of tools with no `gh`, and no
   `--dangerously-skip-permissions`; the review folder holds the diff files, `issue.md` with the text of the issue,
   and `SKILL.md`; `charter-container run --print` prints the same command as before this work item.
   test: `tests/test_local_review.py::Container.test_the_reviewer_reads_the_clone_and_the_diffs_and_writes_no_file`
6. The brief names `/review/SKILL.md`, `/review/issue.md` as the intent, `/review/diff/index.md`, the head commit,
   and the absence of an intent file and of a plan as no finding, and does not hold the text of the issue.
   test: `tests/test_local_review.py::Brief.test_the_reviewer_reads_the_text_of_the_issue_as_the_intent`
7. A fake reviewer whose first report names a changed file as not read starts a second container, whose review folder
   holds the first report and the list of that file with its diff file; the report written is the one of the second
   read. A fake reviewer whose report has no marker, no line `Files not read:`, or a line `Commit:` of another commit
   gives exit code 1, writes no file in `reviews/`, names the cause, and leaves the clone with no change, on the
   branch where it was.
   test: `tests/test_local_review.py::Second.test_a_local_review_reads_the_files_that_its_first_report_did_not_read`
8. A second review of the same issue gives the earlier report to the reviewer in `earlier-reports.md`, and
   `since.diff` holds the diff from the commit of that report to the new head commit.
   test: `tests/test_local_review.py::Review.test_a_later_review_reads_the_earlier_report_and_the_diff_since_it`
9. The program refuses with exit code 1, before any container, a change request of `run/<N>` that is not open or that
   `gh` does not find, a fetched commit that is not the head commit of the change request, and a skill folder with no
   `SKILL.md`, names the cause, and leaves the clone on the branch where it was; with no `gh` or no `docker` on the
   path it exits with code 2 and names the tool.
   test: `tests/test_local_review.py::Start.test_the_review_refuses_before_the_container`
10. The usage text of `charter_review.py` names `extract`, `second`, `round`, and `--commit`; both manifests name the
   same version after 0.3.64; `docs/product.md` names the review of a local run and its report in the folder of the
   person; `docs/contract.md` names `--review` and `reviews/`; and `docs/decisions.md` has a row that names the report
   of a local review as a file and not a comment.
   test: `tests/test_local_review.py::Texts.test_the_commands_the_version_and_the_documents`
11. The existing tests still pass, among them the tests of the reviewer of the code, of the local run, and of the
   container.
   command: `python3 -m unittest discover -s tests`
12. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
13. The product test passes. Its new scenario "the review of a local run" shows the change: with the clone, the bare
   origin, and the folder of the scenario "a local run", a fake `gh` and a fake `docker` on the path,
   `charter-local --review --issue` writes a report in `reviews/` of the folder that names the head commit, calls no
   `gh pr comment`, and leaves the clone with no change.
   command: `python3 tests/product.py`

## Manual checks

14. On a Linux computer with `docker` and `gh` logged in as the person, after `charter-container build` and a local
   run that opened a change request, `charter-local --review --issue <N>` reviews that change request in a container:
   the report in `reviews/` of the folder of the person names the head commit, holds the table of the checklist, the
   line `Files not read:`, and the line of the highest open severity; the change request has no new comment; and no
   file of the clone changed.
   who: the leader, on the computer of the leader. Not automatic: the check needs a container tool, a network, a
   real code host with a login, and a model call, and a run of an agent has none of them.
