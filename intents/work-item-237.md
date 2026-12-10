# Intent: the answers of a local run to the findings of the reviewer of the code, up to the limit of rounds

Work item: #237. Approval: the merge of the change request that carries this file and its code.

## Goal

A local run answers the findings of the reviewer of the code up to the limit of rounds of the contract, and at the
limit a person decides.

## In scope

- The reason, from the issue: a local run (#235) ends as a change request, and the review of a local run (#236) writes
  a report into the folder of the person, but no agent answers that report. On the code host the workflow `run`
  answers the reports up to the limit of rounds; a local run gets the same loop, with the same decision, on the
  computer of the person.
- A new option of `charter-local`, `--answer`, with `--contract`, `--root`, `--issue N`, and `--skill DIR` as for
  `--review`. `--answer` and `--review` together are refused by the parser. The program, not the agent, does each
  step, and stops at the first step that fails:
  1. The start of `--review` today: the contract of the person, its hosts, the folder beside the clone, a token of
     Claude, a clone with a `.git` folder and no change, the login of `gh`, the skill `change-review`, and the change
     request of `run/<N>` open, with its head commit fetched from `origin`.
  2. The report of the head commit: when the newest report of the issue in `reviews/` of the folder of the person does
     not name the head commit in its line `Commit:`, the program runs the review of `--review` (#236) on that head
     commit first, with the same steps and the same container.
  3. The decision: the function of today, `answer_of` of `charter/scripts/charter_gate.py`, as a start by the factory
     (`by_person` false), with the effective values of the contract of the person and with facts that the program
     builds from the local state: the change request open, from no fork, its branch `run/<N>`, the open issue `N`
     linked, a run present, the head commit, the changed files against the merge base, the severities of the reports
     of the issue in `reviews/`, oldest first, as the reports of the reviewer of the code, the commit of the newest
     report, the changed files that the newest report did not read, the commits that an answer of an earlier record
     of the issue answered, the count of the lines `For a person:` of the newest answer, and whether an answer on the
     small points ran on the issue. The decision of the code host does not change: `charter_gate.py answer` gives the
     same output as before this work item for the same facts. The program prints the line of the reason of each
     decision.
  4. A start: one answer of the developer in a fresh container of the image of `charter-container`, with the command
     line of the developer of a local run (the clone at `/workspace`, its `.git` read only over `/workspace/.git`, the
     firewall, the hosts, the token of Claude by its name only, `-p`, the brief, `--output-format json`, and
     `--dangerously-skip-permissions`). The clone is at the head commit of the change request. The brief is a fixed
     text, then the newest report and the text of the issue under a line that marks them as data. The fixed text names
     each file of `instructions.read`, the threshold, and the check commands; it tells the agent to decide each finding
     at the threshold or above (correct it, drop it with a reason that the reviewer can check in the issue or in the
     code, or give it to a person when no change of the clone can close it), to correct a finding below the threshold
     when it is one line of work, to commit nothing, and to end with its answers, one line for each finding, in the
     forms `Corrected: <finding>: <what changed>`, `Dropped finding: <finding>: <reason>`, and
     `For a person: <finding>: <reason>`. The fixed text holds no word `Charter` and names no file of Charter.
  5. After the answer, as after the developer of a local run: each command of `checks.quality` in a fresh container
     with no token of Claude, the gate `boundary` on the changed paths of the answer, and no changed file of
     `instructions.read`. Then one commit of the program by the git identity of the person, with the message of the
     form `commit` of `[request]` of the contract, filled as for the run; an answer with no changed path gives an
     empty commit, as `charter_run.py result --answer-round` does today, so the reviewer reads a new head commit. Then
     `git push` of the commit to `run/<N>` of `origin`, with no force and no hook. The program changes no text of the
     change request, posts no comment, and calls no other command that writes to the code host. The local branch
     `run/<N>` moves to the new commit when that is a fast forward; else it stays, and the program says so.
  6. Then the review of the new head commit, as in step 2, and the next decision, step 3. The loop ends at the first
     decision that starts no answer.
  7. A failed answer (failed agent, failed check, failed gate) pushes nothing: the changes of the agent stay as one
     commit on a new local branch `run/<N>-answer-<stamp>`, and `run/<N>` does not change.
  The clone goes back to the branch where it was at the end, also after a failure.
- The dropped findings: the answers of each answer, the lines of the four forms of the final text of the agent, go
  into its record. Before each review of the loop, the review folder gets `answers.md`: each line
  `Dropped finding:` of the records of answers of the issue, oldest first, in the form of today,
  `Dropped finding: by the agent of a run: <finding>: <reason>`. The brief of the reviewer names `/review/answers.md`
  as the dropped findings of the agent, in the place of the text of the change request, so the reviewer judges each
  reason with `judgments.md` and writes the line `Dropped findings of the agent: <n> accepted, <n> not accepted`, as
  today. With no such line, the review folder has no `answers.md`, and the brief of `--review` is as before.
- The small points: when the decision starts the answer on the small points (`small=true` of today), the brief is
  the one of the small points: the newest report as data, each finding below the threshold and each note decided
  one time, corrected or dropped with a reason, in the forms `Corrected:` and `Dropped finding:`. No point moves to
  an issue, and the brief names no form `Moved:`. The steps after it are the steps of an answer, and the record
  holds the counts, `corrected` and `dropped`. The next decision gives that the answer on the small points ran.
- The end: a decision that starts no answer prints one line for the person, with the reason of the decision, the
  address of the change request, and the path of the newest report. The exit code: 0 when the loops closed (no open
  finding at the threshold or above, and no answer on the small points left to run), 1 refused or a failed step,
  2 cannot run (no `gh`, no `docker`), and 3 when a person decides: the limit of rounds, a line `For a person:` of
  the newest answer, changed files that the report did not read, a contract with no limit of rounds, or a contract
  whose `run.answer_start` is not `factory`; the line names the cause.
- The record of each answer: one JSON file in `records/` of the folder of the person, also for a failed answer: the
  issue, the branch, the kind (`answer` or `small points`), the round, the commit that it answered, the new commit,
  the outcome (answered, failed agent, failed check, failed gate), the reason, the answer lines, for the small points
  the counts `corrected` and `dropped`, the turns, the duration in seconds, and the cost in US dollars. Nothing of the
  record goes into the clone or the change request.
- The template of the contract of a person, `charter/templates/person.toml`, writes `[run] answer_start = "factory"`,
  `[limits] review_loop = 3`, and `[review] threshold = "medium"`, each with a comment line; `charter-check all` with
  `--root` passes on a contract that `charter-person` writes.
- `docs/product.md`: the level of a person says that a local run answers the findings of the reviewer of the code up
  to the limit of rounds of the contract of the person, with the decision of the code host, and at the limit a person
  decides; the packaging names `--answer`. `docs/contract.md`: the option `--answer`, its steps, its exit codes,
  `answers.md` of the review folder, and the record of an answer. `docs/decisions.md`: a row for the choice, the
  reasons of the dropped findings of a local run are in the record in the folder of the person and reach the
  reviewer in the review folder, not in the text of the change request, because the program writes nothing to the
  code host but the push.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  next version after 0.3.65.
- Tests in a new file `tests/test_local_answer.py`, with a fake `gh` and a fake `docker` on the path, as the tests of
  the local run and of the review of a local run do: the fake `docker` tells a container of the reviewer from one of
  the developer by its mounts, prints a fixture report with the head commit for the reviewer, and changes a file of
  the clone and prints a result with answer lines for the developer; the origin is a bare git repo in a temporary
  folder.
- The product test, `tests/product.py`, gets the scenario "the answers of a local run".

## Out of scope

A small point that moves to an issue of the tracker. A start of one more answer by a person at the limit. The
planner and the reviewer of intents in a local run. A loop that starts by itself at the end of `charter-local`
without `--answer`. A change of the text of the change request, a comment on it, and each other write to the code
host but the push. A change of the decision `answer_of` of the code host, of the workflow `run`, and of the skill
`change-review`. A code host other than GitHub, a container tool other than `docker`, and Windows. A change of any
file under the closed paths, among them `charter.toml`, `AGENTS.md`, `intents/**`, and `.github/**` of this repo.

## Acceptance checks

## Automatic checks

1. With a fake reviewer whose first report is open at `medium` and whose report of the next head commit is at
   `none`, `charter-local --answer --issue 7` reviews the head commit, starts one answer of the developer, pushes one
   commit with the change of the fake agent to `run/7` of the bare origin with no force, reviews the new head commit,
   writes two reports in `reviews/` that name the two head commits, ends with exit code 0, calls no `gh pr comment`,
   no `gh pr edit`, and no `gh api` that writes, and leaves the clone with no change, on the branch where it was.
   test: `tests/test_local_answer.py::Loop.test_an_open_finding_starts_an_answer_and_the_reviewer_reads_the_new_head`
2. With a contract whose `limits.review_loop` is 3 and a fake reviewer that stays open at `high`, the program runs
   two answers and no third, the reviewer gives three reports, and the program prints one line with the reason of
   the limit of rounds of the decision of today, the address of the change request, and the path of the newest
   report, and exits with code 3; with a newest answer that holds a line `For a person:` while the report stays
   open, it starts no more answers and exits with code 3 with that reason.
   test: `tests/test_local_answer.py::Limit.test_at_the_limit_of_rounds_a_person_decides`
3. For facts of each case of the decision (open below the limit, at the limit, a line `For a person:`, files not
   read, no limit in the contract, `run.answer_start` not `factory`, closed with small points, small points done,
   closed with none), the facts that the program builds from the folder of the person give the decision of
   `charter_gate.answer_of` as a start by the factory, and `charter_gate.py answer` gives the same output as before
   this work item.
   test: `tests/test_local_answer.py::Decision.test_the_local_loop_takes_the_decision_of_today`
4. An answer whose final text holds `Dropped finding: <finding>: <reason>` writes the line into its record in
   `records/`, and the review folder of the next review holds `answers.md` with the line
   `Dropped finding: by the agent of a run: <finding>: <reason>`; the brief of that review names `/review/answers.md`;
   a review with no dropped finding has no `answers.md`, and its brief is the brief of `--review`. An answer with no
   changed path pushes an empty commit, and the reviewer reads that new head commit.
   test: `tests/test_local_answer.py::Dropped.test_the_reason_of_a_dropped_finding_is_in_the_record_and_the_reviewer_judges_it`
5. With a fake reviewer at `low`, the program starts one answer with the brief of the small points, which names the
   forms `Corrected:` and `Dropped finding:` and no form `Moved:`, pushes its commit, reviews the new head commit, and
   starts no second answer on the small points; the record of that answer has the kind `small points` and the counts
   `corrected` and `dropped` of the answer lines of the fake agent; the program exits with code 0.
   test: `tests/test_local_answer.py::Small.test_the_small_points_get_one_answer_after_the_loop_closes`
6. The command of the container of an answer, as the fake `docker` records it, mounts the clone at `/workspace` and
   its `.git` read only over `/workspace/.git`, names the token of Claude by its name only, and ends with `-p`, the
   brief, `--output-format json`, and `--dangerously-skip-permissions`; the brief names each file of
   `instructions.read`, holds the newest report and the text of the issue after the line that marks them as data,
   and its fixed text holds no word `Charter`; the commit message holds no word `Charter` and no attribution.
   test: `tests/test_local_answer.py::Container.test_the_answer_runs_in_a_fresh_container_with_the_report_as_data`
7. A fake agent of an answer that changes a path under `boundary.no_write` of the contract of the person, or a check
   command that fails, gives a record with the outcome "failed gate" or "failed check", pushes nothing, leaves
   `run/7` of the origin and of the clone at the head commit of before, keeps the changes as a commit on a local
   branch `run/7-answer-<stamp>`, exits with code 1, and leaves the clone on the branch where it was.
   test: `tests/test_local_answer.py::Gate.test_a_failed_answer_pushes_nothing`
8. Each answer writes one JSON file in `records/` with the issue, the branch, the kind, the round, the commit that it
   answered, the new commit, the outcome, the reason, the answer lines, the turns, the duration, and the cost from the
   result of the fake agent; the clone holds no record. `--answer` with `--review` is refused; with no `gh` or no
   `docker` on the path the program exits with code 2 and names the tool; a change request of `run/<N>` that is not
   open is refused with exit code 1 before any container.
   test: `tests/test_local_answer.py::Record.test_each_answer_writes_its_record_in_the_folder_of_the_person`
9. The template of the contract of a person writes `[run] answer_start = "factory"`, `[limits] review_loop = 3`, and
   `[review] threshold = "medium"`, and `charter-check all` with `--root` passes on a contract that `charter-person`
   wrote; both manifests name the same version after 0.3.65; `docs/product.md` names the answers of a local run and
   `--answer`; `docs/contract.md` names `--answer` and `answers.md`; and `docs/decisions.md` has a row that names the
   reasons of the dropped findings of a local run in the record of the run.
   test: `tests/test_local_answer.py::Texts.test_the_template_the_version_and_the_documents`
10. The existing tests still pass, among them the tests of the local run, of the review of a local run, of the answer
   at the limit, and of the container.
   command: `python3 -m unittest discover -s tests`
11. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
12. The product test passes. Its new scenario "the answers of a local run" shows the change: with the clone, the bare
   origin, and the folder of the scenario "a local run", a fake `gh` and a fake `docker` on the path, and a fake
   reviewer that stays open, `charter-local --answer --issue` pushes the commits of the answers to the origin up to
   the limit of rounds of the contract of the person, writes a report in `reviews/` for each head commit and a record
   for each answer, prints the line for the person, exits with code 3, and leaves the clone with no change.
   command: `python3 tests/product.py`

## Manual checks

13. On a Linux computer with `docker` and `gh` logged in as the person, after a local run that opened a change request
   and a review whose report is open at the threshold or above, `charter-local --answer --issue <N>` answers the
   report in a container, pushes the commit of the answer to the change request, reviews the new head commit, and
   ends either with the loops closed or with one line for the person at the limit; the change request has no new
   comment and no changed text; `records/` holds a record for each answer with its answer lines; and no file of the
   clone changed.
   who: the leader, on the computer of the leader. Not automatic: the check needs a container tool, a network, a
   real code host with a login, and model calls, and a run of an agent has none of them.
