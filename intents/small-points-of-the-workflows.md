# Intent: two lines of the log of a review of intents, and the paths closed to a read for the planner

Work item: #223. Approval: the leader approved on 2026-12-08 that these small points of #160 go into the version
of the step of the merge. The change request that adds this file is merged under her rule for the change
requests of this milestone.

## Goal

The log of the workflow `review-intents` names the right reason when the step that posts has no report, and
the step of the first try names the code of the command `close` when no second try starts. The planner of a run
plans no file under a path that a run cannot read.

## The points

Four points of the list of the small points of this milestone (#160) are open.

- After a second try that left no record at the place of the records, the step that posts prints `the run of
  the reviewer left no record`. The record of the first try exists as `first-record.json`, so the line names
  the wrong reason. The run fails in this case, as it must.
- When the command `close` ends with another code than 1, the step of the first try prints no line with that
  code.
- The step that posts covers a first final answer with no report and a second try with no report: it posts
  nothing, prints `no report to post`, and the last step fails the run. No test holds this one case.
- The default of `boundary.no_read` closes `.env.*`, and that pattern also matches an example file with no
  secret. In a run of an adopter on 0.3.52, the first run wrote such a file, and no later run could read it
  back to correct it. The brief of the planner names the paths that a run cannot change, and not the paths
  that it cannot read, so the planner planned such a file.

## In scope

- The step "Post the report of the reviewer" of the workflow `review-intents`. When the run left no record at
  the place of the records and the file `first-record.json` exists, it prints `the second try of the reviewer
  left no record: no report to post`. With no such file it prints the old line. It ends with 0 in both cases.
- The step "Check the report of the first try". When the command `close` ends with another code than 0 or 1,
  it prints `the command close ended with the code <code>: no second try starts, and the step that posts
  decides`.
- A test for a first and a second final answer with no marker.
- The template of the workflow holds the same two steps, so the setup step and the update of a repo write them.
- The brief of the planner of a first run names the paths that the settings of the run close to a read, as the
  contract gives them in `boundary.no_read`. One sentence before them says that a run with no person cannot
  read a file there, and that the planner plans no file under them. With no such path, the brief holds no such
  sentence.
- `docs/contract.md` says the three changes. Both manifests name the version 0.3.57.
- The product test shows that the brief of a planned run names a path closed to a read.
- A person made this change: the boundary closes the workflows to a run with no person.

## Out of scope

- A narrower default list of `boundary.no_read`.
- A document on what a repo does for an example of an env file: another name, or a narrower list.
- The other open points of #160.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. After a second try that left no record, the step that posts prints the line of the second try, posts
   nothing, and ends with 0. With no second try and no record, it prints the old line.
   test: `tests/test_second_try_of_the_intent_reviewer.py::Steps.test_a_second_try_that_left_no_record`
2. When the command `close` cannot run, the step of the first try prints the line with the code 2, and in each
   other case of no second try it prints no such line.
   test: `tests/test_second_try_of_the_intent_reviewer.py::Steps.test_no_second_try_starts_in_each_other_case`
3. After a first and a second final answer with no marker, the step that posts posts nothing, prints `no
   report to post`, and ends with 0.
   test: `tests/test_second_try_of_the_intent_reviewer.py::Steps.test_no_marker_in_the_first_and_the_second_try`
4. From settings that the contract checker built, the reader gives each pattern of `boundary.no_read`, in its
   order and in the form of the contract.
   test: `tests/test_small_points_of_the_workflows.py::Planner.test_the_paths_closed_to_a_read_are_the_patterns_of_the_contract`
5. The brief of the planner names each path closed to a read after the sentence of the scope, and with no
   such path it holds no such sentence. The command `brief` gives the part with `--settings` and `--root`.
   test: `tests/test_small_points_of_the_workflows.py::Planner.test_the_brief_names_the_paths_closed_to_a_read`
6. The contract document says the three changes, and both manifests name one version, 0.3.57 or later.
   test: `tests/test_small_points_of_the_workflows.py::Texts.test_the_document_and_the_version`
7. The two steps are the same text in the workflow and in its template.
   test: `tests/test_second_try_of_the_intent_reviewer.py::Steps.test_the_second_run_of_the_reviewer`
8. The product test: the brief of the planner of a new repo names the path `.env.*` under the sentence on the
   paths closed to a read, in the step "planned run, the brief names the closed paths" of the scenario
   "planned run".
   command: `python3 tests/product.py`

## Manual checks

None.
