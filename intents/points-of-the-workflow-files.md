# Intent: the small points on the workflow files and on the checkout of a run

Work item: #192. Approval: a person merges the change request that adds this file.

## Goal

Each of the seven small points on the workflow files and on the checkout of a run, from the list of the issue
of the small points, is corrected or dropped with a reason.

## In scope

- The reviewer of the code, the workflow `review-code` and its template. Each probe of a command of the
  fetched Charter, `turns --help`, `diffs --help`, and the two of `code --help`, lets the error of the script
  into the log and prints one line when the command gives no answer. What the step does after a probe that
  fails stays as it is.
- The step before the second read prints the denied commands of the first read, after it moved the record of
  the first read. The last step prints the denied commands of the record at the old place, which is the one
  of the second read. A comment says that no later step reads the record of the first read.
- A comment in the same step says that the file of the names for the second reviewer holds only names that
  are changed files of the change request.
- The comment above the step that posts the report, in the two reviewer workflows and their templates, says
  each case one time.
- The workflow `run` and its template. A comment says why the commands `record` and `outcome` name the file
  of the second try of the planner in each case.
- The command of each agent of a run, the planner, the planner in its second try, and the developer, gets no
  file of the commands of the runner: the variables `GITHUB_STEP_SUMMARY`, `GITHUB_OUTPUT`, `GITHUB_ENV`,
  `GITHUB_PATH`, and `GITHUB_STATE` are not in its environment. The step itself keeps them.
- The three briefs of the developer, for a first run, for an answer, and for the answer on the small points,
  say that the sandbox puts empty files and folders into the folder, and that they are not of the repo.
- `docs/contract.md` says the three things that change what a reader of a log or of a run sees: the probes,
  the denied commands of the first read, and the environment of the agent with the files of the sandbox.
- Both manifests name the version 0.3.40: the templates and a script change after the release 0.3.39.
- A person made this change: the boundary closes the workflow files to a run with no person.

## Out of scope

- The probe `done --help` of the workflow `review-intents`: no point names it, and its step has one more
  condition.
- A change of the command `result`: it commits each file that the agent left and that git does not ignore.
  The four change requests of runs of this repo hold no file of the sandbox, so the point "look whether the
  step `result` keeps them out of the commit" is dropped with this reason: no case shows such a file in a
  commit, and the gate of the boundary refuses a file under `.claude/`.
- A scenario of the product test: the product test starts no workflow of the code host.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. With a review script that fails, each of the four steps with a probe ends with the code 0, and its output
   holds the error of the script and the line of the probe. With the script of this repo, no step prints such
   a line. The template and this repo hold the same steps.
   test: `tests/test_points_of_the_workflow_files.py::Probes.test_a_probe_that_fails_says_so_in_the_log`
2. The step before the second read prints the denied commands of the first read when a second read starts.
   test: `tests/test_points_of_the_workflow_files.py::Probes.test_the_denied_commands_of_the_first_read_are_printed`
3. The comments are in the workflow files and in their templates: the names for the second reviewer, the
   record of the first read, the one sentence for each case above the step that posts, and the file of the
   second try of the planner. The command `record` prints the same block with and without the name of a file
   that is not there.
   test: `tests/test_points_of_the_workflow_files.py::Texts.test_the_comments_say_each_thing_one_time`
4. The command of each of the three agents of a run starts with none of the five variables of the runner in
   its environment, and with the token of the model in it.
   test: `tests/test_points_of_the_workflow_files.py::Agents.test_the_agent_gets_no_file_of_the_runner`
5. Each of the three briefs of the developer says what the files of the sandbox are.
   test: `tests/test_points_of_the_workflow_files.py::Texts.test_the_briefs_name_the_files_of_the_sandbox`
6. `docs/contract.md` names the probes, the denied commands of the first read, and the environment of the
   agent. Both manifests name one version, 0.3.40 or later.
   test: `tests/test_points_of_the_workflow_files.py::Texts.test_the_document_and_the_version`
7. The older tests of the workflows pass with the new form.
   command: `python3 -m unittest tests.test_workflows tests.test_reviewer_reads tests.test_unread_files tests.test_run`

## Manual checks

None.
