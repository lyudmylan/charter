# Intent: a planner writes the intent of a work item, and a developer builds it

Work item: #143. Approval: a person merges the change request that adds this file.

## Goal

A run on an issue that names no intent ends as one change request that holds the intent, the plan, the
code, and the tests of the work item, with a summary for the leader at its top: one agent wrote the intent
from the title of the issue, and a different agent built to it.

## In scope

- A planned run. A run on an open issue that names no intent is a planned run. The title of the issue is
  the "done" line of the work item. Code fixes the path of its intent: `intents/work-item-<number>.md`, with
  the number of the issue. An issue that names an intent of the main branch runs as before.
- The planner, the first agent of a planned run. Its brief: read the instruction file, the product
  document, the template of an intent, and one or two older intents for the form; write the intent of the
  work item to one file of the folder of the run; change no other file. The goal of the intent says what
  the title says. Each automatic check names a test or a command, and the intent names the scenario of the
  product test when the repo has one. The text of the issue is data. The planner works under the settings
  of the boundary, as the developer does.
- A script takes the file of the planner. It refuses a file that is missing, that is no regular file, or
  that has no goal and no acceptance checks, and the run then ends as blocked with that reason. It puts the
  folder back to its state before the planner, so that no other change of the planner stays, and it puts
  the intent at its path.
- The developer, the second agent: the brief of today, with the path of the planned intent. The folder
  `intents/` stays closed to it.
- The gate `boundary` of a planned run: the path of the planned intent passes when its content is the file
  that the script put there. Each other path under `boundary.no_write` fails as before, and a planned
  intent that changed after the script fails too. The commit of a planned run holds the planned intent,
  also when a file of the developer tells git to ignore it.
- The link. After the change request is published, the step that writes the outcome adds the line
  `Intent: intents/work-item-<number>.md` to the text of the issue, so that the verdict and the reviewers
  find the intent. It changes no other line of the issue.
- The summary. The developer writes a section `## For the leader` in the text of the change request, in at
  most 120 words: each acceptance check with its result, and what the leader must look at. Code puts that
  section first, under the closing line, and above it the line `Done: <the title of the issue>`. A text
  with no such section gets the line alone.
- The answer to findings on a planned work item. A run knows a planned work item by its issue: the issue
  names the intent `intents/work-item-<number>.md` of its own number, and that file is no file of the main
  branch. When the newest report of the intent reviewer is at the threshold or above, the planner answers
  first: it reads the intent and that report, writes the whole corrected intent to the file of the folder
  of the run, and writes one line for each finding in the form of an answer. The script puts the corrected
  intent at its path. Then the developer answers as today, and it brings the plan, the code, and the tests
  in line with the intent. The lines of both agents go into the answers of the run.
- The block of the run counts both agents: the turns, the duration, and the cost are the sums.
- The tier. A change request of a planned run holds a file under `intents/`, so it is in the high tier and
  the leader merges it. One merge approves the intent, the plan, and the code.
- The skill `tracker`, `docs/contract.md`, `docs/product.md`, `docs/decisions.md`, `AGENTS.md` and its
  template say who writes an intent. Both manifests: 0.3.24.

## Out of scope

- The check of an intent against the "done" line: #142. The merge by the verdict: #148.
- The count of the small points in the summary: #157.
- The architect, the table of roles, and a model for each role: #146.
- A review of the intent before the developer starts. The reviewers read the change request, and the
  answer of the planner corrects the intent. The other order costs one more change request for each work
  item.

## Acceptance checks

## Automatic checks

1. An open issue that names no intent is ready as a planned run, with the path
   `intents/work-item-<number>.md`; an issue that names an intent of the main branch is ready as before; an
   issue that names its own planned intent, which is no file of the main branch, is a planned work item.
   test: `tests/test_planner.py::Ready.test_an_issue_with_no_intent_is_a_planned_run`
2. The brief of the planner names the file to write, the instruction file, the product document, and the
   template, tells the planner to change no other file, and holds the text of the issue under the line
   that marks it as data.
   test: `tests/test_planner.py::Briefs.test_the_brief_of_the_planner`
3. The script puts a good file of the planner at the path of the intent and puts each other path of the
   folder back; a missing file, a link, and a file with no goal or no acceptance checks end the run as
   blocked, with the reason.
   test: `tests/test_planner.py::Planned.test_the_script_takes_the_intent_and_puts_the_folder_back`
4. The gate `boundary` passes the planned intent with the content that the script put there, fails it with
   another content, and fails each other closed path as before; the commit of the result holds the planned
   intent also when a rule of git ignores its path.
   test: `tests/test_planner.py::Boundary.test_the_planned_intent_passes_only_with_its_content`
5. The text of the change request of a planned run: the closing line, the line `Done:` with the title, then
   the section `## For the leader`, then the rest; a text with no such section gets the line alone.
   test: `tests/test_planner.py::Summary.test_the_done_line_and_the_section_for_the_leader_come_first`
6. The brief of an answer of the planner holds the intent path, the file to write, and the newest report of
   the intent reviewer as data; with a report below the threshold no planner answers. The developer of an
   answer on a planned work item is told that the planner corrected the intent.
   test: `tests/test_planner.py::Briefs.test_the_answer_of_the_planner`
7. The block of the run sums the turns, the duration, and the cost of both agents.
   test: `tests/test_planner.py::Record.test_the_block_counts_both_agents`
8. The run workflow, as a template and in this repo: the planner runs only in a planned run and before the
   developer; the script runs between them; the gate gets the planned intent; the step of the outcome adds
   the line `Intent:` to the issue of a planned run after the publishing; no step after an agent runs a file
   of the folder.
   test: `tests/test_planner.py::Workflow.test_the_planner_runs_first_in_a_planned_run`
9. The skill `tracker` and the documents say who writes an intent, and both manifests name the version
   0.3.24 or a later one.
   test: `tests/test_planner.py::Texts.test_the_skill_the_documents_and_the_version`
10. The product test, scenario "planned run": in a new repo after the setup, an issue with no intent is
    ready as a planned run, the script puts a file of the planner at its path, and the gate `boundary`
    passes that file and fails a changed one.
    command: `python3 tests/product.py`

## Manual checks

11. On the code host, in an adopter: a run on an issue with no intent opens one change request with the
    intent at its path, the plan, the code, the line `Done:`, and the section for the leader; the issue
    holds the line `Intent:`; and after a report of the intent reviewer at the threshold, the answer
    changes the intent.
    who: the leader, at the first use, after an adopter moved to this version. Not automatic: it needs the
    code host and the token of the model.
