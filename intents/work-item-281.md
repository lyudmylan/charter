# Intent: a local run finds a conflict with the main branch before the verdict, and the agent gets one turn to resolve it

Work item: #281. Approval: the merge of the change request that carries this file and its code.

## Goal

A local run finds a conflict with the main branch before the verdict, and the agent gets one turn to resolve it.

## In scope

- The reason, from the issue: a night of about 25 local runs on a real repo, with several clones at work at the same
  time, showed a gap. The merge of the main branch into the head commit happens only in step 5 of the verdict of a
  local run (`merge_change` of `charter/scripts/charter_local.py`). With a conflict the verdict merges nothing and
  gives the merge to a person, after the loop of the reviews closed; the person merges by hand, pushes, and starts the
  review and the verdict again. About one conflict in ten was an ordinary paragraph of a document that two work items
  changed at the same place. In one more case the main branch merged with no conflict, but the merge broke a test of
  the change and made two sentences of a document stale, and no agent of the run took these corrections.
- The test of the main branch, in `charter-local --review` and in `charter-local --answer`, before each review that
  the command starts (for `--answer`: before the review of step 2 when it runs, and before each review of step 6).
  The program fetches the base branch of the change request from `origin`. When its tip is an ancestor of the head
  commit, the test passes at once and prints one line that says the main branch did not move. Else the program
  merges that tip into the head commit in a temporary copy, outside the clone, and removed at the end: it reads the
  files with a conflict; with no conflict it runs each command of `checks.quality` on the merged files, in a fresh
  step of the isolation of the contract with no token of Claude, as the checks of a run do, with a git folder, so a
  check that calls git sees the merged commit. The test changes no branch, no ref, no index, and no file of the clone,
  and pushes nothing. It prints one line: `main branch: <base> at <tip> merges into <head> with no conflict, and each
  check passes`, `main branch: <base> at <tip> conflicts with <head>: <files>`, or `main branch: <base> at <tip>
  merges into <head> with no conflict, and a check fails: <command>`. A test that passes changes nothing; the review
  runs as today.
- The turn: with a conflict, or with a failed check after a merge with no conflict, the agent gets one turn to
  correct it, before the review. The program, in the clone on the local branch `run/<N>` at the head commit, starts
  the merge, `git merge --no-commit --no-ff` of the tip with no hook, which leaves the files of the conflict with
  their marks. Then one step of the developer in the isolation of the contract, with the command line of an answer of
  a local run (`.git` of the clone closed for writes, the model of `models.developer`, or no `--model`), and a brief:
  a fixed text with the instruction files of the repo, the check commands, the base branch and its tip, the files of
  the conflict, or the check that failed and the end of its output, and the steps: resolve each mark of a conflict
  in the files, keep the intent of the change and the change of the main branch, correct what the failed check
  names, change no file of `.git`, commit nothing; then the text of the issue under the line that marks it as data.
  The agent writes no file of the `.git` folder: the program does each git step.
- After the turn, the program checks that no file of the conflict still holds a line that starts with `<<<<<<< `,
  `=======`, or `>>>>>>> `; it stages the files, makes the merge commit by the git identity of the person, with two
  parents and the message `Merge <base> into run/<N>: <title of the issue>` on one line; it runs each command of
  `checks.quality` on that commit in a fresh step with no token of Claude, the gate `boundary` on the paths that the
  agent changed against the state that the program left before the turn, and no changed file of
  `instructions.read`; then it pushes the commit to `run/<N>` of `origin` with no force and no hook, and the local
  branch `run/<N>` moves to it. The reviewer then reads the new head commit: the review of `--review`, or the review
  of step 2 or step 6 of `--answer`.
- A turn that does not resolve the conflict (a mark left, a failed agent), a failed check after the turn, a refused
  gate, or a refused push ends as a conflict of the verdict ends today: the program aborts the merge, pushes nothing,
  `run/<N>` of `origin` and the local branch `run/<N>` stay at the head commit, the clone goes back to the branch where
  it was with no change, and one line gives the merge to a person, in the form of the verdict:
  `merge: a person merges: the main branch <base> conflicts with the head commit <head>: <files>`, or
  `merge: a person merges: a check failed on the merge with the main branch <base>: <command>`. The command then
  starts no review and no answer, and ends with the exit code 3, a person decides; `--review` gets the exit code 3
  for this case, and the help, the docstring, and the contract document name it. `--queue` stops the issue for a
  person with that line, by its prefix `merge: `, as it does for the line of the verdict today.
- One turn for each test that fails: a turn that resolves gives a new head commit, the review reads it, and a later
  test of the same command (the main branch moved again) can give one more turn. The turn is no round of the review
  loop: it starts no answer and holds no line of an answer, and the count of the rounds does not change.
- The record of the turn: one JSON file `records/<stamp>-issue-<N>-main.json` of the folder of the person, also for a
  turn that failed, with `kind` `main branch`, `issue`, `branch`, `base`, `tip`, `head` (the head commit before the
  turn), `cause` (`conflict` or `failed check`), `files` (the files of the conflict) or `check` (the command that
  failed), `commit` (the pushed merge commit, or `null`), `outcome` (`resolved`, `failed agent`, `conflict stays`,
  `failed check`, `failed gate`, or `failed step`), `turns`, `duration_seconds`, `cost_usd`, `model`, the kind of the
  isolation, and `started`. Its kind keeps it out of the fact `run` of the verdict and out of the records of the
  answers. The program prints one line with the outcome, the turns, and the cost of the turn.
- The verdict keeps its own merge of the main branch, step 5 of "The verdict of a local run", as it is.
- `docs/contract.md`: the sections "The review of a local run" and "The answers of a local run" describe the test,
  its lines, the turn, the record of the turn, the line for a person, and the exit code 3 of `--review`, each new
  sentence with the next version. The sentence of `--review` that says it writes nothing into the clone and nothing
  to the code host says the exception: the merge commit of a turn and its push. The docstring of `charter_local.py`
  and the help of `--review` and `--answer` say the same.
- `docs/product.md`: one sentence in the paragraph of the review and the answers of a local run says that a local run
  tests the merge of the main branch before each review, and that on a conflict or a failed check the agent gets one
  turn to correct it, before a person merges by hand.
- `docs/decisions.md`: one row in the group of the rows of the local run, with the date of the work: the test of the
  main branch runs before each review of a local run, in a copy, and changes nothing of the clone; the program does
  the merge and its commit and the agent changes only the files, since `.git` stays closed to the agent; the turn is
  no round; the verdict keeps its own merge.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same next version after 0.5.4.
- A new test file `tests/test_local_main_branch.py`, with a bare origin, a clone, the stand-in `claude`, the fake
  `docker`, and the fake `gh` of `tests/test_local_answer.py`; no test starts a real container tool, `claude`, or the
  code host.
- The product test, `tests/product.py`: a new scenario "the main branch of a local run".

## Out of scope

- A run on the code host. The workflow `run` and each workflow file do not change.
- The layout of the files of a repo, and a lock between runs at the same time.
- The count of the rounds, and the decision `answer_of` of `charter_gate.py`: the turn is no round.
- A change of the merge of the verdict, of its lines, or of its outcomes.
- A turn in the first run of an issue (`charter-local --issue`) and in `--verdict`.
- A second turn for the same failed test.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of any file under the closed paths: `CLAUDE.md`,
  `intents/**`, `.github/**`, and `.claude/**`.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. Each is automatic; this work item has no manual check.

## Automatic checks

1. With a main branch of `origin` that did not move, `--review` prints the line that the main branch did not move,
   starts no turn, and reviews the head commit as today; with a main branch that moved and merges with no conflict and
   checks that pass, it prints the line of a passing test, starts no turn, and the clone, its branches, its index, and
   the refs of `origin` are the same before and after the test.
   test: `tests/test_local_main_branch.py::Test.test_a_main_branch_that_merges_changes_nothing`
2. With a main branch that changed the same paragraph of a document as the change, `--review` prints the line of the
   conflict with the file, starts one turn of the stand-in agent that resolves the marks, pushes one merge commit with
   two parents, the head commit and the tip of the main branch, and the message of the scope, to `run/7` of the
   origin, and the report of the review names that merge commit.
   test: `tests/test_local_main_branch.py::Turn.test_the_agent_resolves_a_conflict_before_the_review`
3. With a main branch that merges with no conflict but breaks a check, `--answer` starts one turn before its review,
   the brief names the command of the check that failed, and the pushed merge commit holds the correction of the agent;
   the next review reads that commit, and the count of the rounds is the same as with no turn.
   test: `tests/test_local_main_branch.py::Turn.test_the_agent_corrects_a_check_that_the_merge_broke`
4. The brief of the turn holds the base branch, its tip, the files of the conflict or the failed check, the step that
   says to change no file of `.git` and to commit nothing, and the text of the issue after the line that marks it as
   data; the step of the agent has `.git` of the clone closed for writes.
   test: `tests/test_local_main_branch.py::Turn.test_the_brief_of_the_turn`
5. A turn whose agent leaves a mark of a conflict, a turn after which a check fails, a turn whose agent changes a
   closed path, and a turn whose agent changes an instruction file of `instructions.read` each push nothing, leave
   `run/7` of the origin and the local `run/7` at the head commit, leave the clone on its branch with no change, print
   the line `merge: a person merges: ...` that names the file or the check, start no review, and end with the exit
   code 3, for `--review` and for `--answer`.
   test: `tests/test_local_main_branch.py::Turn.test_a_turn_that_does_not_resolve_goes_to_a_person`
6. The record of a turn holds `"kind": "main branch"`, the cause, the files or the check, the commit, the outcome,
   the turns, and the cost, also for a failed turn; the verdict reads no record of a turn as the run, and the answer
   reads none as an answer.
   test: `tests/test_local_main_branch.py::Record.test_the_record_names_the_turn_and_its_cost`
7. `--queue` with a turn that does not resolve stops the issue with `#7: waits for a person: answer: merge: a person
   merges: ...` and starts the next issue.
   test: `tests/test_local_main_branch.py::Queue.test_a_list_stops_the_issue_for_a_person`
8. `docs/contract.md` in "The review of a local run" and "The answers of a local run" names the test, the turn, the
   record `-main.json`, the exit code 3 of `--review`, and the version of both manifests; `docs/product.md` and
   `docs/decisions.md` hold their sentences; both manifests name the same version after 0.5.4.
   test: `tests/test_local_main_branch.py::Texts.test_the_documents_and_the_version`
9. The existing tests still pass, among them the tests of the review, the answers, the verdict, and the list of a
   local run.
   command: `python3 -m unittest discover -s tests`
10. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
11. The product test passes, and its new scenario "the main branch of a local run" shows the change: with the clone,
   the bare origin, and the folder of the scenario "a local run", a fake `gh` and a fake `docker` on the path, a commit
   on the main branch of the origin that conflicts with `run/7`, the step "the main branch of a local run, the
   conflict" runs `charter-local --review` and finds the line of the conflict, one merge commit pushed to `run/7` of
   the origin, a report that names it, and a record with `"kind": "main branch"`; the step "the main branch of a local
   run, a turn that does not resolve" finds the exit code 3 and the line `merge: a person merges:`; the step "the main
   branch of a local run, the clone has no change" finds the clone on `main` with no change. The steps of today still
   pass.
   command: `python3 tests/product.py`

## Manual checks

None.
