# Intent: a run on the code host finds private material in its own change before it publishes it, and corrects it

Work item: #263. Approval: the merge of the change request that carries this file and its code.

## Goal

A run on the code host finds private material in its own change before it publishes it, and corrects it.

## In scope

- The reason, from the issue: the work item 253 built the check and its two commands, `charter_run.py private` and
  `charter_run.py brief --private`, and the local run calls them (E36). The workflow `run` does not, because a run of
  an agent does not change a workflow file. Until the steps exist, a run on the code host publishes first, and only
  the gate `private` of the verdict finds the text after it. A person makes this change.
- Three new steps in `.github/workflows/run.yml` and in `charter/templates/run.yml`, after the step "Check the result
  against the boundary" and before the step "Publish the change request", with the same text in both files. They run
  for a first run and for an answer of the agent.
  1. "Check the result for private material", id `private`. The step reads the place of the clone of the organization
     source with `charter_check.py source`; the step of the gate cloned it and left it. It asks the fetched Charter for
     the command with `charter_run.py private --help`, and since the version 0.3.79 for its option `--result`. Then it
     runs `charter_run.py private` with the contract that was copied before the agent, the folder, and the base of the
     run, on the commit of the result, and writes its output to a file of the run. The clone of the source is removed right after the check and, by a `trap` of the shell, at
     each end of the step, so it is not on the disk when a later agent starts. This is a point of security: the agent
     must never read a pattern. Exit code 0: the step writes `again=false`. Exit code 1: the step prints each hit line (place and
     field, never the value), writes the brief of a correction with `charter_run.py brief --private`, makes the folder
     ready for the correction (see the point on the commit below), and writes `again=true`.
  2. "Run the agent for the correction", id `correction`, only when `again` is `true`. It is the step "Run the agent"
     with two other files: the brief of the correction as input, and its result to a file of its own. The same
     sandbox, the same settings as text, the same limit of turns `MAX_TURNS`, the model of the developer, the token of
     the model as its one secret, no file of the commands of the runner, `continue-on-error`, and a time limit of 30
     minutes, as the second try of the planner.
  3. "Take and check the result of the correction", id `corrected`, only when `again` is `true`. It calls
     `charter_run.py result` with the result of the correction turn and the same options as the step "Take the result
     of the agent" (the base, the issue, the copy of `.git`, the round of an answer, the planned intent), then
     fetches the organization source with its token and runs `charter_gate.py boundary` on the new list of changed
     paths, with the options of the step of the gate, then runs `charter_run.py private` again with the same text. A
     hit that stays is printed, with one line that says that the run publishes and that the verdict gives the merge
     to a person; the step passes. The title of a first run comes from `issue.json` of the run, as in the step
     `private`.
- The text that the check reads. In a first run: `out/agent/change-request.md` of the run, which the step "Publish
  the change request" puts into the text of the change request, and the title of the issue in `issue.json` of the
  run, which the step "Read the issue and decide whether it is ready" saved (since the version 0.3.79; before, the
  step read it with `gh issue view` and the read token of the workflow). The
  commit message holds the title too, and the check reads each commit of the base to the head. In an answer: the
  file `out/agent/answers.md`, whose lines go into the text of the change request as `Dropped finding:` lines and
  into the comment of the outcome; no title, because an answer publishes no new title. The command `private` chooses
  the file and the title with `--result`, `--issue`, and `--answer` (since the version 0.3.79; before, the two steps
  chose them in shell). A file that is missing or a link adds no text: the command `text` and the command `body` then
  publish no text of it either.
- The correction joins the commit of the result, so no commit that the run pushes holds the removed text. The
  workflow does not amend a commit. Before the correction turn, the step `private` moves the branch of the run back
  to its base with `git reset --soft`, so the changes of the first turn stay in the folder and in the index and no
  commit holds them; it copies `.git` to the place of the copy, as the step "Open the branch of the run" does before
  the first agent; and it copies the folder `out/agent` of the first turn back to `.charter-run/`, so the agent sees
  its own text of the change request and its answers. After the turn, the command `result` puts the copy of `.git`
  in place, moves `.charter-run/` to `out/agent` again, and makes one commit on the base with the message that it
  gives in each case: the title of the issue with its number, or the round of the answer. The branch then holds one
  commit after its base, as after a run with no correction. The commit of the first turn is in no branch and is never
  pushed. An answer of the planner joined its lines into the answers in the first step `result`, so no second
  `join` runs.
- What the agent of the correction can read and write: the same folder, the same settings, the same sandbox, and the
  same limits as the first turn. Its one new input is the brief of `brief --private`, with each place and field and
  the text of the issue as data. The organization source is not on the machine while it works, so it learns no
  pattern and no value (E36). Its `.git` is replaced after it, as after the first turn.
- A known limit: in an answer, a hit in `answers.md` can stay. The brief of `brief --private` tells the agent to
  write the text of the change request again, and it does not name the file of the answers, so the agent may not
  correct that file. Such a hit then publishes, and the gate `private` of the verdict finds it in the text of the
  change request, where the lines `Dropped finding:` go. A change of the brief is out of scope.
- The cases, with the pattern of the earlier parts: one clear line, and no fallback in shell.
  - No hit, or a contract with no text pattern: the command prints its line, no correction turn runs, and the run
    publishes as today.
  - The exit code 2 of `private` in either step (it cannot run): the step copies the output to the file of the
    reason and fails, so nothing is published and the outcome comment names the reason. The local run ends so too
    on a check that cannot run.
  - A failed read of the title of the issue: this case no longer exists since the version 0.3.79, because the two
    steps take the title from `issue.json` of the run. The step `corrected` removes its clone of the source when it
    ends, as the step `private` does.
  - A fetched Charter with no command `private`, a version before 0.3.74: the step `private` prints the error of the
    probe and the line `the command private of Charter gave no answer, its error is above: the run publishes with no
    check of private material, and the verdict checks the text`, writes `again=false`, and passes. Each other fault
    of the probe fails the step, as the probe of the command `model` does.
  - A failed correction turn (an error of the agent, no result, or a reason of a stop): the command `result` of the
    step `corrected` ends with its reason, and nothing is published, as the local run ends with "failed agent". A
    correction that changes a path that the boundary closes fails the gate in that step, and nothing is published.
  - A hit that stays after the correction: the run publishes, and the verdict keeps its rule and gives the merge to
    a person (E36). A hit in the title or in a commit message is such a hit: the agent cannot change them.
- The cost: one more turn of the agent of the developer, only on a hit. The block of the run and the outcome comment
  count it: the steps "Publish the change request", "Publish the answer on the change request", and "Write the
  outcome on the issue" give the result of the correction turn as one more `--agent` to the commands `record` and
  `outcome`, which sum the turns, the duration, and the cost, and give nothing for a file that is not there. The
  counts of the hits before and after are the lines of the command in the log of the job; the comment and the block
  hold no count, because the commands give none.
- `docs/product.md`: the run on the code host checks its change too, for a first run and for an answer.
  `docs/contract.md`: the paragraph of the section "Private material before a run publishes" says that the
  workflow has the three steps since this version, and the steps of the section "The run" get the check after the
  gate. E36 holds the choice, so `docs/decisions.md` gets no new row.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same next version after 0.3.76.
- The existing tests that list the steps of the workflow `run`, its secrets, its agent steps, and the commands of
  each step take the three steps: `tests/test_run.py`, `tests/test_model_of_each_role.py`,
  `tests/test_points_of_the_workflow_files.py`, and `tests/test_run_calls_the_commands.py`. In the last one, the
  check of private material moves into the list of the steps that the local run and the workflows share: the local
  run calls the function `private_check`, the command `private` reaches the same function through `main`, both
  files of the workflow `run` call the command, and the local run holds no second copy of the rule. Its test that
  said that the check is not shared yet goes.
- The intent of the work item 240, `intents/run-calls-the-script-commands.md`, said that the check of private
  material is not shared yet and that its step is a work item of its own, and its check 6 named the test that goes.
  This change makes those lines false, so it corrects them: the scope, the bullet of the out of scope, and check 6.
  Nothing else of that intent changes.
- The row E36 of `docs/decisions.md` said that the run on the code host needs a step that a person adds later. Only
  that part of the row changes: the run on the code host does the check since this work item.
- The product test, `tests/product.py`, gets the scenario "private material before a run on the code host
  publishes": the workflow `run` that the setup writes for a new repo holds the three steps and the call of
  `charter_run.py private`.

## Out of scope

- A change of the commands `charter_run.py private` and `charter_run.py brief --private`, of the gate `private`, or
  of any other command of the scripts. No command needs a new option.
- The local run, which has the check since the version 0.3.74.
- More than one turn of correction.
- A count of the hits in the outcome comment or in the block of the run.
- A correction turn that is left out when each hit is in a place that the agent cannot change: the local run runs
  the turn in that case too.
- A brief of a correction that names the file of the answers: the brief of `brief --private` names the text of the
  change request.
- The choice of the text for the check (the text of the change request and the title, or the answers) in the
  command: it stayed in shell in the two steps here, and it is in the command `private` since the version 0.3.79
  (`intents/the-workflows-call-the-last-commands.md`).
- The workflows `review-code`, `review-intents`, `verdict`, and `milestone`.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The three steps stand after the step of the gate and before the two steps that publish, with their ids and
   their conditions, and their text is the same in the workflow of this repo and in its template. The step
   `private` holds no secret (since the version 0.3.79), and sets the `trap` that removes the clone of the source
   before it asks for the command; the step `correction` is the step "Run the agent" with the brief and the result of
   the correction, the model of the developer, and the token of the model as its one secret; the step `corrected`
   holds the token of the organization source and no other secret (since the version 0.3.79). The conditions of the
   two steps that publish do not change, and a failed step of the check stops them.
   test: `tests/test_run_checks_private_material.py::Steps.test_the_steps_stand_after_the_gate`
2. On each path of the step `private`, the clone of the organization source that the step of the gate left is not on
   the disk when the step ends: no hit, a hit, the exit code 2, a Charter with no command `private`, and a probe that
   fails. On a hit, the stand-in agent of the correction records at its start that no clone is on the disk.
   test: `tests/test_run_checks_private_material.py::Run.test_the_clone_is_gone_before_the_correction`
3. With no hit, and with a contract whose organization holds no text pattern, the step `private` writes
   `again=false`, writes no brief, leaves the commit of the result as it was, and calls no `gh`: the title comes from
   `issue.json` of the run (since the version 0.3.79).
   test: `tests/test_run_checks_private_material.py::Run.test_no_hit_publishes_after_one_turn`
4. The rule of E36 on the real result, in a shallow clone of the main branch, as the checkout of the code host makes
   it: a first run whose first turn adds a line with a sample value to a file and writes the sample value into its
   text of the change request. The step `private` prints both places with their fields and no value, writes
   `again=true`, writes a brief that names both places, and moves the branch back to its base. The stand-in agent of
   the correction finds its text of the change request. After it removes both values, the step `corrected` passes;
   exactly one commit stands on the base, with the message of the title of the issue; its tree does not hold the
   value; no object that the push of the branch sends (each commit, tree, and file from the base to the head) holds
   the value; the commit of the first turn is on no branch and no other ref; the list of changed paths is new; and
   the step prints that no added text matches.
   test: `tests/test_run_checks_private_material.py::Run.test_the_correction_joins_the_commit_of_the_result`
5. When the stand-in agent of the correction leaves the value, the step `corrected` passes, prints the hit that stays
   and the line of the verdict, the branch holds one commit after its base, and the condition of the step "Publish
   the change request" holds.
   test: `tests/test_run_checks_private_material.py::Run.test_a_hit_that_stays_publishes`
6. A correction turn that ends in an error, and a correction that changes a path that the boundary closes, fail the
   step `corrected` with the reason in the file of the reason, and the condition of the publish step does not hold.
   test: `tests/test_run_checks_private_material.py::Run.test_a_failed_correction_stops_the_run`
7. When the command `private` cannot run, as with a base that is no commit, the step `private` fails with the exit
   code 2, the file of the reason holds the line of the command, no brief is written, the clone is gone, and the
   condition of the publish step does not hold. The case of a title that `gh` cannot read no longer exists since the
   intent `the-workflows-call-the-last-commands` (version 0.3.79): the two steps take the title from the issue that
   the run saved, and read nothing from the code host, so its test went.
   test: `tests/test_run_checks_private_material.py::Run.test_a_check_that_cannot_run_stops_the_run`
8. An answer whose answers file holds a sample value, on the branch of the first run fetched with a depth of one: the
   step `private` checks the answers file, reads no title, and calls no `gh`; after the correction the branch holds
   one new commit after the head that the answer started from, with the message of the round, and
   `out/agent/answers.md` holds the lines of the agent; in an answer of the planner its line stays once.
   test: `tests/test_run_checks_private_material.py::Run.test_an_answer_checks_its_answers`
9. With a fetched Charter whose `charter_run.py` has no command `private`, the step `private` prints the error and its
   line, writes `again=false`, passes, and removes the clone; with a `charter_run.py` that cannot start, the step fails
   with the exit code 2 and the line of the failed probe. Since the version 0.3.79, a Charter whose command `private`
   has no option `--result` stops the run with one line.
   test: `tests/test_run_checks_private_material.py::Run.test_an_older_charter_publishes_with_one_line`
   test: `tests/test_the_workflows_call_the_last_commands.py::Run.test_an_older_charter_stops_or_publishes_with_one_line`
10. The comment of the outcome and the block of the run sum the turns, the duration, and the cost of the correction
    turn with the first turn; with no correction turn they are the same as before.
    test: `tests/test_run_checks_private_material.py::Run.test_the_block_and_the_outcome_count_the_correction`
11. Both manifests name the version 0.3.77; `docs/product.md` says that the run on the code host checks its change;
    `docs/contract.md` names the three steps, the version, and the known limit of the answers.
    test: `tests/test_run_checks_private_material.py::Texts.test_the_version_and_the_documents`
12. The check of private material is one of the steps that the local run and the workflows share: the local run
    calls `private_check`, the command `private` reaches it through `main`, both files of the workflow `run` call the
    command, and the local run holds no second copy of the rule.
    test: `tests/test_run_calls_the_commands.py::LocalRun.test_the_local_run_and_the_workflows_call_one_function_for_each_shared_step`
13. The existing tests still pass, with the three steps in the lists of the steps, the secrets, the agent steps,
    and the commands of each step.
    command: `python3 -m unittest discover -s tests`
14. The quality checks and the contract checks of this repo pass. The product test passes, with its new scenario
    "private material before a run on the code host publishes".
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
    command: `python3 tests/product.py`

## Manual checks

15. After the merge, a run of the workflow `run` in this repo on an issue whose work adds a home folder of a
    computer to a test corrects it before it opens the change request: the log shows the hit with its place and
    field, the correction turn, and no hit after it; the change request holds one commit after its base, and the
    verdict passes the gate `private`.
    who: the leader, who starts the run. Not automatic: the start of an agent run is the leader's, and the run needs
    the token of the model, the organization source, and a real code host. The workflow runs from the main branch
    with the scripts of the main branch, so this run is the first one of the new steps.
