# Intent: an answer on a planned run goes on when the planner gives no whole intent

Work item: #168. Approval: a person merges the change request that adds this file.

## Goal

The answer of an agent on the change request of a planned run goes on to its end when the planner gives no
whole intent, and the answers of code give no false finding for a test whose path has a mark of a sentence
after it.

## In scope

- The path of a test. Code reads the path after `test:` without a comma, a semicolon, or a full stop at its
  end. So `test: tests/a.py, the case "x"` names the file `tests/a.py`.
- The brief of the planner, in a first run and in an answer: each automatic check has the form of the
  template, with the name in marks of code. The brief of an answer says that the planner writes each
  section of the intent, and not the changed lines alone.
- An answer whose planner gives no whole intent. When the file of the planner is missing, is no regular
  file, or has no line `## Goal` or no line `## Acceptance checks`, and the intent of the first run is a
  file of the branch, that intent stays as it is. The developer answers. The answers of the planner are
  left out, and one line takes their place: `For a person: the intent: the planner gave no whole intent
  (<the reason>), so the intent of before stays`. The gate `boundary` gets the intent of before as the
  planned intent.
- A first run whose planner gives no whole intent ends as blocked, as today: no intent of before exists.
- The log of the step shows the first lines of a file of the planner that has a wrong form, each after a
  fixed start, so that no line of the planner is a command of the workflow log. They do not go into the
  reason, which goes on the issue.
- The brief of the answer on the small points says that a point that is right and small is corrected, not
  dropped.
- `docs/contract.md`. Both manifests: 0.3.31.

## Out of scope

- A blocked answer counts for its head commit, and a person starts the next one.
- A planner that says that it cannot finish, with its file of the reason: the answer ends as blocked, as
  today.
- A scenario of the product test: the change moves no command of `charter/bin` that the product test runs
  in another way; the tests below run the commands.

## Acceptance checks

## Automatic checks

1. For an intent with a plan, code gives no finding for `test: <file>, <words>` when the file is in the
   repo, and it names the path without the comma when the file is not.
   test: `tests/test_first_runs.py::Paths.test_a_mark_after_the_path_is_no_part_of_it`
2. The brief of the planner and the brief of its answer hold the form of a check in marks of code, and the
   brief of the answer tells the planner to write each section of the intent.
   test: `tests/test_first_runs.py::Briefs.test_the_form_of_a_check`
3. In an answer, with the intent of the first run on the branch: a file of the planner with no line
   `## Goal`, a missing file, and a link in its place leave that intent as it is, the command passes, the
   copy for the gate is that intent, the answers hold the one line for a person and no line of the planner,
   and the log shows the first lines of a file with a wrong form, each after a fixed start. In a first run the same files end as
   blocked.
   test: `tests/test_first_runs.py::Answer.test_the_intent_of_before_stays`
4. The brief of the answer on the small points tells the agent to correct a point that is right and small.
   test: `tests/test_first_runs.py::Briefs.test_a_small_point_is_corrected`
5. The document says what an answer does when the planner gives no whole intent, and both manifests name
   the version 0.3.31 or a later one.
   test: `tests/test_first_runs.py::Texts.test_the_document_and_the_version`

## Manual checks

6. On the code host, in an adopter: the next answer on the change request of a planned run ends as
   answered, or as blocked with a reason of the developer, and not with the reason of the form of the
   intent.
   who: the leader or the session of the adopter, from the comment of the answer. Not automatic: it needs
   the code host and the token of the model.
