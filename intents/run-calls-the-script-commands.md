# Intent: the workflow `run` calls a script command for each step of the factory, and its one shell copy gives the lines of the command

Work item: #240, the fourth of four change requests. Approval: the merge of the change request that carries this file and its code.

## Goal

Each step of the workflow `run` and of its template that holds logic of the factory calls a command of the scripts of
Charter, and the one copy in shell, the comment of the outcome for a run with no scripts, gives the same lines as the
command `outcome`, so a correction of that logic in the script reaches each place. Each step that a workflow of the
factory and the local run both do calls one function of the scripts on both sides, and a test shows it.

## In scope

- The reason, from the issue: the workflows hold logic of the factory as shell, and the local run needs the same
  logic, so two copies exist, and a correction of one does not reach the other. The workflows of the two reviewers
  call the commands of `charter_review.py` since the three change requests before this one.
- The result of the inventory of the workflow `run`, in both files: each step with logic of the factory calls a
  command already. The job `run` calls `ready`, `brief`, `form`, `planned`, `result`, `join`, `text`, `record`,
  `body`, `moved`, `outcome`, and `link` of `charter_run.py`, `boundary` and `model` of `charter_gate.py`, `source`
  and `boundary` of `charter_check.py`, `collect` of `charter_facts_github.py`, and `small` of
  `charter_milestone.py`. The job `decide` calls `find` and `collect` of `charter_facts_github.py` and `answer` of
  `charter_gate.py`. The local run and the workflow `run` share the functions `gate_boundary` and `answer_of` of
  `charter_gate.py`; each other step of the local run is its own code for the repo of a person, with no intent, no
  planner, a container, and the form `[request]` of its contract. So no step of the workflow moves to a command.
- The steps that a workflow of the factory and the local run (`charter/scripts/charter_local.py`) both do, each with
  the one function behind it. The workflow calls the command of the script, the command reaches the function through
  the `main` of the script, and the local run calls the function itself:
  - the report out of the output of a reviewer: `extract` of `charter_review.py`, in `review-code` and
    `review-intents`;
  - the report of the round: `round_report`, the command `round`, in `review-code` and `review-intents`;
  - the list of the second read: `second_lines`, the command `second`, in `review-code`;
  - the check of a complete report: `has_commit` and `code_report`, the command `code`, in `review-code`;
  - the diff files of the review: `write_diffs`, the command `diffs`, in `review-code`;
  - the limit of turns of the reviewer: `turns`, the command `turns`, in `review-code`;
  - the gate of the boundary: `gate_boundary` of `charter_gate.py`, the command `boundary`, in `run`;
  - the decision on an answer: `answer_of`, the command `answer`, in `run`;
  - the verdict and its evidence record: `gate_verdict` and `build_record`, the command `verdict`, in `verdict`;
  - the model of an agent role: `model_of`, the command `model`, in `review-code`, `review-intents`, and `run`.
  The check of private material before a run publishes, `private_check` of `charter_run.py`, is not shared yet: the
  local run calls it, and the step of the workflow `run` is a work item of its own.
- What "one copy" means after this issue: each step that a workflow and the local run both do has one function in the
  scripts, and both call it. The steps that only one side does are the code of that side and no copy: on the code
  host the planner, the intent and its form, the sandbox, the comments and the texts of the code host, and the
  reviewer of intents; in the local run the container, the form `[request]` of the contract of a person, the
  records and the reports as files of the folder of the person, the checks in a container, and the list of issues.
- The one copy of a rule of a shared step that the inventory found in the local run: the model of the reviewer of
  the code was the same expression as the command `model`, written again in `charter_local.py`. It moves into the
  function `model_of` of `charter_gate.py`; the command `model` and the review of a local run call it, with the same
  result as before.
- What the inventory means for the issue: its text said that about 450 lines of shell in the workflow files hold
  logic of the factory; for the workflow `run` that shell is not a copy, so this part pins the state with a test
  and corrects the one difference.
- The shell that stays, with its reason: the reads of the code host with `gh`, the fetch of the branch of the run
  with the token, and the clone of the organization source with its token, because no command reads the code host or
  holds a token; the checks of the two secrets and of the number of a start by hand, which are rules of this workflow
  alone; the sandbox, the start of `claude -p`, and the copy of `.git`, the boundary of a run on the code host; the
  choice of the options of each command from the outputs of the steps before; the probe of the command `model` for
  a Charter without it, which holds no copy of the logic of the command and stands the same in the two workflows of
  the reviewers.
- The one copy in shell: when the command `outcome` gives no comment, as with no scripts at all, the step that
  writes the outcome writes the marker line and the lines `Outcome:`, `Answered commit:`, and `Reason:` itself, so
  that the issue or the change request gets one comment in each case. This copy stays: with no scripts, no command
  can write the comment. Today it writes a reason of several lines as several lines, and the command puts the reason
  on one line with single spaces. After this change the step puts the reason on one line with single spaces before
  it calls the command, so the comment with no scripts is the first lines of the comment of the command for the same
  state, reason, and answered commit.
- A new test file pins the result: each step calls its command, in both files; no other step holds a form of the
  scripts; the copy in shell gives the lines of `outcome`; and for each shared step, the local run calls its
  function and holds no name or text of the rule inside it, the command reaches that function, and each workflow of
  the step calls the command.
- `docs/contract.md`, the section "The run": the workflow calls a command of the scripts for each step of the
  factory, and the step of the outcome keeps one copy of the first lines of the comment for a run with no scripts.
  `docs/decisions.md`: a row in the group E. The window of the rows of the group E in `tests/test_milestone.py` grows
  by one for the new row.
- Both manifests name the next version after 0.3.75.

## Out of scope

- A new step, and each other change of behavior of the workflow.
- A change of a script beyond the function `model_of`: no command needs a new option.
- The probe of the command `model`, in this workflow and in the workflows of the reviewers.
- The clone of the organization source in three steps, and the block of the run at the end of the text of the change
  request in two steps: each is a copy inside the workflow files, not a copy of logic of the local run, and a command
  for it would be a new command.
- A change of the local run beyond the call of `model_of`, such as a call of `charter_run.py` commands from
  `charter_local.py`.
- Four rules that the local run and a script of the code host each hold as code of their own, which the inventory
  found: the check of a failed result of an agent (`check_agent` of `charter_run.py` also reads the subtype of the
  result, the local run does not); the removal of a line that names a tool as the author (`text` of `charter_run.py`
  and `summary_of` of `charter_local.py`, with the same patterns in two loops); the line `Commit:` of the newest
  report (`COMMIT_LINE` of `charter_facts_github.py` and `REPORT_COMMIT` of `charter_local.py`, with different
  forms); and the forms of the answer lines (`ANSWER_LINE` of `charter_run.py` and `ANSWER_FORM` of
  `charter_local.py`). One function for each changes the behavior of the local run or of the code host, so each goes
  to a work item of its own.
- The check of private material before a run publishes, with the commands `charter_run.py private` and
  `charter_run.py brief --private` (E36): the local run does it, and the workflow `run` has no such step, so the
  workflow holds no copy of it. The step is a new step of the workflow, which a person adds in a work item of its
  own.
- The workflows `review-code`, `review-intents`, `verdict`, and `milestone`.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. Each step of the jobs `run` and `decide` with logic of the factory calls its commands of the scripts of Charter,
   as the list of in scope names them, and the steps are the same in the workflow of this repo and in its template,
   apart from the fetch of Charter and the place of the toolchain.
   test: `tests/test_run_calls_the_commands.py::Steps.test_each_step_calls_its_command`
2. No step of the workflow holds a marker of a comment or of a block, the lines `Run:`, `Closes #`, `Done:`,
   `Dropped finding:`, `Small points:`, `Intent:`, or `Models:`, or a program of `jq`, `awk`, or `sed` on a file of
   the run, apart from the `--jq` of a call of `gh` and from the copy in the step of the outcome.
   test: `tests/test_run_calls_the_commands.py::Steps.test_no_step_holds_a_form_of_the_scripts`
3. For a blocked run and a blocked answer, each with a reason of one line, a reason of several lines, and no reason,
   the step of the outcome with no scripts posts one comment whose lines are the first lines of the comment that it
   posts with the scripts of this version.
   test: `tests/test_run_calls_the_commands.py::Steps.test_the_copy_gives_the_lines_of_outcome`
4. Both manifests name the same version after 0.3.75; `docs/contract.md` says that the workflow calls a command for
   each step of the factory and keeps the one copy of the outcome; `docs/decisions.md` has the row.
   test: `tests/test_run_calls_the_commands.py::Texts.test_the_version_and_the_documents`
5. The "done" line of the issue as a whole: the three workflows `review-code`, `review-intents`, and `run`, each in
   the workflow of this repo and in its template, call the script commands of Charter for their steps of the
   factory, the commands that the local run uses where it has the same step.
   test: `tests/test_review_code_calls_the_commands.py::Steps.test_the_steps_call_the_commands`
   test: `tests/test_review_intents_calls_the_commands.py::Steps.test_the_steps_call_the_commands`
   test: `tests/test_run_calls_the_commands.py::Steps.test_each_step_calls_its_command`
6. "One copy" of the "done" line: for each step of the list of in scope that a workflow and the local run both do,
   `charter_local.py` calls its function and defines no function of that name, the command of the script reaches the
   same function through its `main`, each workflow of the step and its template call that command, and
   `charter_local.py` takes no name of the rule inside the function and holds none of the texts of these rules: the
   markers of the two reviewers, the field of the boundary, the field and the default names of the models. The check
   of private material is called by the local run and by no workflow yet.
   test: `tests/test_run_calls_the_commands.py::LocalRun.test_the_local_run_and_the_workflows_call_one_function_for_each_shared_step`
   test: `tests/test_run_calls_the_commands.py::LocalRun.test_the_check_of_private_material_is_not_shared_yet`
7. The existing tests of the workflow `run` still pass: one comment of the outcome in each case, also with no
   scripts.
   command: `python3 -m unittest discover -s tests`
8. The quality checks and the contract checks of this repo pass. The product test passes as before: it runs the
   commands of `charter/bin` and no workflow, so no scenario of it shows this change; checks 1 to 3 and 6 do.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
   command: `python3 tests/product.py`

## Manual checks

9. The first run of the workflow `run` in this repo after the merge publishes a change request, and its comment of
   the outcome on the issue holds the same lines as before.
   who: the leader, who starts the run. Not automatic: the start of an agent run is the leader's, and the run needs
   the token of the model and a real code host. The workflow runs from the main branch with the scripts of the main
   branch, so this run is the first one of the changed step.
10. One run of the workflow `run` in an adopter after its move to this version publishes a change request, and the
   two reviewers post their reports on it.
   who: the leader, in the adopter. Not automatic: the issue asks for one run in an adopter, and that run needs the
   token of the model and a real code host. It shows the four change requests of the issue together.
