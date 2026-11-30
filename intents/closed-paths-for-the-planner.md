# Intent: the planner of a run knows the paths that are closed to the run

Work item: #186. Approval: a person merges the change request that adds this file.

## Goal

The planner of a first run knows which paths are closed to the run. A work item that needs a change of a
closed path stops after the planner, with the reason that a person builds it, before the developer works.

## In scope

- The command `brief` of `charter-run`, for the planner of a first run, takes the settings of the run with
  `--settings`. It reads the rules that close a path to an edit, in the form that `charter-check boundary`
  writes, and gives each path under the folder of the repo as a path of the repo, in the order of the
  settings. These are the patterns of `boundary.no_write` of the contract.
- The brief of the planner names these paths, above the line that marks the issue as data. It says five
  things: a run with no person cannot change a file under them, and the developer works under the same rule;
  a script puts the intent at its path; the planner plans no part of the scope and no check that needs such
  a change; when the issue gives more than one way, the planner takes a way that needs none; when the work
  item cannot be done with no such change, the planner writes the reason to `.charter-run/blocked.md` and
  stops, names the files, and says that a person builds the work item.
- With no settings, or with settings that close no path of the repo, the brief holds no such part. Settings
  that close paths, none of them under the folder of the repo, give one line in the log. `--settings` with
  no `--root` cannot run.
- The workflow `run` and its template give the settings of the run to the brief of the planner of a first
  run.
- A reason of the planner ends the run as blocked before the developer works, with no second try, as today.
- `docs/contract.md` says each of these things.

## Out of scope

- A script that reads an intent for closed paths. The settings and the gate `boundary` hold the paths.
- A way to give one part of a work item to a person and the rest to the run.
- The brief of an answer of the planner, and the brief of the developer.
- A new version of the manifests: the change request of #137 holds 0.3.38 and merges after this one, and one
  release holds both.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The reader gives the patterns of the contract from settings that `charter-check boundary` built: each
   path of an edit rule under the folder of the repo, in the order of the settings. A rule of a read, a
   rule on a path outside the folder, and a rule in another form give nothing. Settings with no rule give
   an empty list, and a file that is no JSON object cannot run.
   test: `tests/test_closed_paths.py::Reader.test_the_closed_paths_are_the_patterns_of_the_contract`
2. With closed paths, the brief of the planner names each one above the line that marks the issue as data,
   and holds the five sentences of the scope. With none, the brief holds no such part. The command `brief`
   gives the part with `--settings` and `--root`, and gives no such part for the answer of a planner and
   for the developer. `--settings` with no `--root` cannot run, and settings that close paths, none of them
   under the folder of the repo, give no such part and one line in the log.
   test: `tests/test_closed_paths.py::Brief.test_the_brief_names_the_closed_paths`
3. In the workflow and in its template, the step that writes the brief of the planner gives the settings of
   the run in a first run. The steps run with `bash -e` and a fake planner: the brief that the planner gets
   names the closed paths, and a planner that writes a reason ends the run as blocked with that reason,
   with no second try and no brief of the developer.
   test: `tests/test_closed_paths.py::Workflow.test_a_work_item_that_needs_a_closed_path_stops_after_the_planner`
4. `docs/contract.md` names the option, the source of the paths, the stop after the planner, and the two
   cases of the option that give no such part.
   test: `tests/test_closed_paths.py::Texts.test_the_document`
5. The scenario "planned run" of the product test shows the closed paths in the brief of the planner.
   command: `python3 tests/product.py`

## Manual checks

6. In this repo, the planned run of #129, a work item of this milestone that needs a workflow file, ends as
   blocked after the planner, and the reason names the file and says that a person builds the work item.
   who: the leader, from the comment of the run on the issue. Not automatic: it needs an agent and the code
   host.
