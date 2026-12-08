# Intent: a finding that an answer gives to a person stops the factory at once and tells the leader

Work item: #227. Approval: the leader decided on 2026-12-08 that a finding that an answer gives to a person stops the
factory, and that these small points of #160 go into the same version. She also decided on 2026-12-08 how a person
approves a test change that weakens a test. The change request that adds this file is merged under her rule for
the change requests of this milestone.

## Goal

When the newest answer of an agent gives a finding to a person with a line `For a person:`, and a reviewer is
still open at the threshold, the factory starts no more answers on that change request. The verdict tells the
leader in one line at once. Seven small points of the issue of the small points, and two points of the reviews of
the moves of adopters, are corrected in the same change request.

## Why

In one series of 21 work items of an adopter, the factory stopped two times at the limit of rounds, and each time
all three rounds went to a finding that no agent could close. In the first case the run had written an example
env file that no later run could read, and the first answer gave the finding to a person with a line
`For a person:`. The factory still started the next answer on the same finding. In the second case three
acceptance checks needed Docker, and a run has none. In both cases the leader heard of it only at the limit.

## In scope

- The facts collector reads one more fact from the comments of a run: `person_points`, the count of the lines
  `For a person:` in the newest comment of an answer, a comment of the account of the workflow with the marker of a
  run and the line `Answered commit:`. The fact is written only when such a comment exists. A comment of another
  account is no fact.
- The decision on an answer, for a start by the factory: with `person_points` above 0 and a reviewer that takes
  part still open at the threshold on the head commit, the factory starts no answer, and the reason says that the
  newest answer gave findings to a person and that a person decides. A start by a person still starts an answer.
  The answer on the small points does not change.
- The verdict prints one line for the leader in that case: the newest answer gave findings to a person, the factory
  starts no answer, a person decides, and a start of the workflow `run` by hand runs one more answer.
- The brief of the planner says that an acceptance check that needs a tool that a run of an agent does not have,
  such as a container engine (Docker), a network service, or a device, is a manual check, with who runs it and why.
- The brief of an answer and the brief of the answer of the planner say that `For a person:` is only for a finding
  that no change of a file that the run may change can close, because the line stops the factory. The brief of the
  answer on the small points holds no such form, and it does not change.
- The function `answer_at_limit` takes the name of the reviewer from the reviewers that take part only.
- The lines of the answers of code on question 9 no longer start as an answer, `- Q9:`. They take the form of the
  lines on question 3, `- Code gives the line for Q9:` or `- Code gives no line for Q9:`, say that they are no
  answer, and keep what each line said.
- `docs/contract.md`, in the part on the boundary of a run, says that an example of an env file with no secret gets
  a name that no pattern of `boundary.no_read` matches, such as `example.env`.
- `AGENTS.md` and `charter/templates/AGENTS.md` name the fourth outcome of a small point in a planned run,
  `Left on the intent:`.
- `AGENTS.md` of this repo says that a choice of the architecture goes into `docs/decisions.md`, in a row of its
  group. The template keeps `docs/architecture.md`.
- In `run.yml` and its template, a start that names no number of an issue writes its reason to the file of the
  reason too, so the step of the outcome prints that reason and not its default one.
- The first prompt of the reviewer of the code in `review-code.yml` and its template says that a changed file under
  `intents/` or `plans/` that is no intent and no plan of a work item, such as a template, has no diff file, and
  that the reviewer reads it with `git diff origin/<base>...HEAD -- <path>`. The second read names no list of diff
  files, and it does not change.
- The probe of the command `model` in `run.yml`, `review-intents.yml`, `review-code.yml`, and their three templates
  runs one time and keeps its error text. Only the error of a Charter with no such command, `invalid choice: 'model'`,
  takes the default model. Each other failure prints its error and ends the step with the code 2.
- The file `judgments.md` of the skill `change-review` and `docs/contract.md` say the one way in which a person
  approves a test change that weakens a test: a commit of a person adds to the intent an acceptance check that asks
  for the new behaviour, the reviewer then answers `follows check <n>`, and the leader merges.
- `docs/contract.md` says the rules, `docs/product.md` says the stop in one sentence, the row E31 of
  `docs/decisions.md` says the decision on the stop, and both manifests name the version 0.3.59.
- A person made this change: the boundary closes the workflows, the scripts, and the instruction file to a run
  with no person.

## Out of scope

- A change of the limit of rounds.
- A change of the answer on the small points.
- A change of the contract of this repo.
- The other open points of the issue of the small points.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The collector counts the lines `For a person:` of the newest comment of an answer of the account of the
   workflow, with and without a list marker. An older answer, a comment of another account, and a comment of a run
   with no line `Answered commit:` do not count. With no comment of an answer the fact is absent.
   test: `tests/test_person_points_stop_the_factory.py::Collector.test_the_collector_counts_the_lines_of_the_newest_answer`
2. With a line `For a person:` in the newest answer and a reviewer open at the threshold on the head commit, the
   factory starts no answer, with the reason; also for a head commit that an answer handled. With no such line it
   starts one as before. At the limit the reason of the limit stays. The facts refuse a value that is no whole
   number.
   test: `tests/test_person_points_stop_the_factory.py::Decision.test_the_factory_starts_no_answer_after_a_finding_for_a_person`
3. A start by a person still starts an answer, and the answer on the small points starts as before.
   test: `tests/test_person_points_stop_the_factory.py::Decision.test_a_person_and_the_small_points_start_as_before`
4. The verdict prints the line for the leader one time in that case. It prints no such line with no line
   `For a person:`, when a person starts each answer, after the loops closed, at the limit, and for a change request
   that no run built.
   test: `tests/test_person_points_stop_the_factory.py::Verdict.test_the_verdict_tells_the_leader`
5. The brief of the planner holds the sentence on a check that needs a tool that a run does not have. The brief of
   an answer and the brief of the answer of the planner hold the sentence on `For a person:`.
   test: `tests/test_person_points_stop_the_factory.py::Briefs.test_the_briefs`
6. At the limit, the line of the verdict names the reviewer that takes part, and not a reviewer that takes no part
   whose old reports are open.
   test: `tests/test_person_points_stop_the_factory.py::Verdict.test_the_name_at_the_limit_comes_from_the_reviewers_that_take_part`
7. Each line of the answers of code on question 9 starts with `- Code`, says that it is no answer, and keeps its
   words; no such line starts with `- Q9:`.
   test: `tests/test_person_points_stop_the_factory.py::Points.test_the_lines_on_question_9_are_no_answer`
8. Both files of the repository instructions name `Left on the intent:`. This repo names `docs/decisions.md`, and
   the template names `docs/architecture.md`.
   test: `tests/test_person_points_stop_the_factory.py::Points.test_the_repository_instructions`
9. A start with spaces as the number writes its reason to the file of the reason, and the step of the outcome
   prints that reason, writes no comment, and ends with success. The two files hold the same steps.
   test: `tests/test_person_points_stop_the_factory.py::Workflows.test_a_start_with_no_number_writes_its_reason`
10. The first prompt of the reviewer of the code, in the workflow and in its template, holds the sentence on a file
    with no diff file.
    test: `tests/test_person_points_stop_the_factory.py::Workflows.test_the_prompt_names_a_file_with_no_diff_file`
11. In each of the three workflows and their templates, a Charter with no command `model` takes the default model
    and prints its line, and a script that fails in another way ends the step with the code 2 and prints its error.
    test: `tests/test_person_points_stop_the_factory.py::Workflows.test_the_probe_of_the_command_model`
12. `judgments.md` and the contract document say that a person approves a test change that weakens a test with a
    commit that adds an acceptance check to the intent, and that the reviewer then answers `follows check <n>`.
    test: `tests/test_person_points_stop_the_factory.py::Texts.test_a_person_approves_a_weaker_test_with_a_check`
13. The contract document says the rule of the stop, with the line of the verdict, the sentence on an example of
    an env file, and the probe; the product document says the stop; the row E31 says the decision; both manifests
    name one version, 0.3.59 or later.
    test: `tests/test_person_points_stop_the_factory.py::Texts.test_the_documents_and_the_version`
14. The product test: with `person_points` 1 and an open report, the decision by the factory says `start=false`
    with the reason, a start by a person says `start=true`, and the verdict prints the line, in the steps "a
    finding for a person, the factory starts no answer", "a finding for a person, a person starts an answer", and
    "a finding for a person, the verdict".
    command: `python3 tests/product.py`

## Manual checks

1. The author reads the first stop of the factory at an adopter after it moves to this version: the decision of
   the job `decide` and the line of the verdict on the change request. It is not automatic: an answer that gives a
   finding to a person is a fact of a run on the code host, and no test of this repo starts one.
