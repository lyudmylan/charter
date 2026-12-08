# Plan: a finding that an answer gives to a person stops the factory at once and tells the leader (#227)

Intent: `intents/person-points-stop-the-factory.md`, checks 1 to 14 and the manual check 1.
The boundary closes the workflows, the scripts, and the instruction file to a run with no person, so a person builds
this here.

## Steps

1. `charter/scripts/charter_facts_github.py`: the pattern `PERSON_LINE` and the function `person_points`, which
   counts the lines `For a person:` of the newest comment of an answer of the author. `build_facts` takes
   `person` and writes the fact `person_points` only when it is not None. `collect` reads it from the comments.
2. `charter/scripts/charter_gate.py`: the fact `FACT_PERSON_POINTS` and its check in `load_facts`. In
   `answer_state`, after the check of the limit and before the check of an answered commit: for a start by the
   factory, with an open loop and `person_points` above 0, no answer, with the reason `answer_person_points`. The
   function `answer_person_stop` gives the count when the decision of the factory has that reason and a start by a
   person runs an answer; the verdict then prints the line `answer_person_stop`. `answer_at_limit` reads only the
   reviewers that take part.
3. `charter/scripts/charter_run.py`: one sentence in step 5 of `PLANNER_BRIEF` on a check that needs a tool that a
   run does not have. One sentence under the forms of the answers in `ANSWER_BRIEF` and in `PLANNER_ANSWER_BRIEF`
   on `For a person:`. `SMALL_BRIEF` holds no such form and does not change.
4. `charter/scripts/charter_review.py`: the four lines `done_*` start with `- Code gives the line for Q9:` or
   `- Code gives no line for Q9:` and say that they are no answer.
5. `AGENTS.md` and `charter/templates/AGENTS.md`: one clause on `Left on the intent:`. `AGENTS.md`: the sentence
   on a choice of the architecture names `docs/decisions.md`. The template keeps `docs/architecture.md`. No test
   holds the two files equal in that sentence, so no test changes for it.
6. `.github/workflows/run.yml` and `charter/templates/run.yml`: the line of a start with no number writes to the
   file of the reason too. The probe of the command `model` runs one time with its error text; only
   `invalid choice: 'model'` takes the default, and each other failure prints the error, removes the clone of the
   organization source, and ends the step with the code 2.
7. `.github/workflows/review-code.yml` and `charter/templates/review-code.yml`: the same probe, and one sentence in
   the first prompt on a file under `intents/` or `plans/` with no diff file. The second read names no list of
   diff files, so its prompt does not change. `.github/workflows/review-intents.yml` and its template: the same
   probe.
8. `charter-practices/skills/change-review/judgments.md`: one sentence after the answer `weakens a test` on the way
   in which a person approves such a change.
9. `docs/contract.md`: the rule of the stop and the line of the verdict in "The answer to the findings of the
   reviewers", the sentence on an example of an env file in "The boundary of a run", the sentence of the brief in
   "A planned run", the lines on Q9, the sentence on a file with no diff file and the way to approve a weaker
   test in "The reviewer of the code", and the probe in "The run". `docs/product.md`: one sentence on the stop
   in the paragraph on the answers. `docs/decisions.md`: the row E31.
10. Both manifests: 0.3.59.
11. `tests/product.py`: the scenario "a finding for a person stops the factory", after "the answer at the limit".

## Files

- `charter/scripts/charter_facts_github.py`, `charter/scripts/charter_gate.py`, `charter/scripts/charter_run.py`,
  `charter/scripts/charter_review.py`
- `.github/workflows/run.yml`, `charter/templates/run.yml`, `.github/workflows/review-code.yml`,
  `charter/templates/review-code.yml`, `.github/workflows/review-intents.yml`, `charter/templates/review-intents.yml`
- `AGENTS.md`, `charter/templates/AGENTS.md`, `charter-practices/skills/change-review/judgments.md`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_person_points_stop_the_factory.py`, `tests/product.py`, `tests/test_done_line.py`,
  `tests/test_small_points.py`, `tests/test_milestone.py`
- `intents/person-points-stop-the-factory.md`, `plans/person-points-stop-the-factory.md`

## Tests

`tests/test_person_points_stop_the_factory.py`: the classes `Collector`, `Decision`, `Verdict`, `Briefs`, `Points`,
`Workflows`, and `Texts`. Each test cites the intent and the number of its check. The steps of the workflows run
with `bash -e`, with the helpers of `tests/test_model_of_each_role.py`: a stand-in for `git` for the clone of the
organization source, and a stand-in for the gate that refuses the command `model` as an older Charter does. A second
stand-in fails on that command with an error of an import. A stand-in for `gh` writes its calls.

`tests/product.py`: three steps, "a finding for a person, the factory starts no answer", "a finding for a person, a
person starts an answer", and "a finding for a person, the verdict". The contract of the scenario is the contract of
the new repo with `run.answer_start = "factory"`.

Older tests that pin a changed text. No assertion becomes weaker:

- `tests/test_done_line.py::Before.test_the_text_for_the_reviewer` and
  `tests/test_done_line.py::Workflow.test_the_step_of_the_lines`: the lines on Q9 start with `- Code gives the line
  for Q9:` or `- Code gives no line for Q9:` and hold `This line is no answer.`. The count of the lines `- Q9:`
  goes from 4 to 0, and the test counts the new lines, 3 and 1. Check 7 asks for it.
- `tests/product.py`, the step "done line, the answers of code": the line of Q9 in its new form, and `- Q9:` is
  absent. Check 7 asks for it.
- `tests/test_small_points.py::Texts.test_the_skill_the_documents_and_the_version`: the sentence on the small
  points goes on after "one time" with the clause on `Left on the intent:`, so the test holds the sentence up to
  "one time" without its full stop. The new test of check 8 holds the whole sentence. Check 8 asks for it.
- `tests/test_milestone.py`: the window of the last rows of group E goes from 16 to 17, for the row E31. Check 13
  asks for it.

## Choices

- The check of `person_points` comes after the check of the limit, so at the limit the reason of the limit and its
  line stay. It comes before the check of an answered commit, so the leader gets the line also when the answer
  changed no file and no new commit came.
- The verdict prints the line only when the decision of the factory has this reason, read with the same function.
  So a repo in which a person starts each answer gets no such line.
- The fact counts the lines of the newest comment of an answer only. A later answer that a person starts and that
  gives no finding to a person lets the factory start answers again.
- A line `For a person:` of the planner of an answer, also the line that code writes when the planner gives no
  whole intent, counts too: in each case no agent can close the finding.
- The probe of the command `model` keeps its error text and prints it, so the log shows the error in both
  branches. A Charter with no such command is told by the text of argparse, `invalid choice: 'model'`.
