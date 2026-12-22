# Intent: with the mode `prototype` in the contract of a person, a local run proves the idea of an issue with the command of the issue, and one reviewer looks for cheating only

Work item: #314. Approval: the merge of the change request that carries this file and its code.

## Goal

With the mode `prototype` in the contract of a person, a local run proves the idea of an issue with the command of
the issue, and one reviewer looks for cheating only.

## In scope

- The reason, from the issue: a prototype checks an idea; it needs a fast cycle and a result that is true, not the
  quality of product code. In one round of 56 issues on a real repo the review took 34 to 41 percent of the cost of
  a cycle with no stop, and 36 of 72 answer rounds were for findings below the threshold. The decision of the leader
  on 2026-12-22: one named mode, not a set of values of the review; the agent corrects only a high finding; a medium
  finding, a low finding, and a small point are not corrected; an issue names one command that shows that the idea
  works; the reviewer reads the issue, the changed lines, and the output of that command; nothing is built for a
  later need.
- The field. One new field of the contract of a person, `run.mode`, with the values `product` and `prototype`, in
  `charter/schema/contract.toml` with its note, and in the template `charter/templates/person.toml` with a comment
  and no value set. Without a value, or with `product`, each local run works as today, with each output, record, and
  exit code of today. Another value is refused at the start of each command of `charter-local`, with one line that
  names the field and its values. The contract of this repo, `charter.toml`, does not change: the field is read only
  from the contract of a person.
- The steps. The mode acts in the steps of a local run of `charter/scripts/charter_local.py`: the run (`--issue N`),
  the review (`--review`), the answer (`--answer`), and the verdict (`--verdict`, both parts). A list (`--queue`,
  with the flags of the lines off and on) starts these steps as today, and each step reads the mode from the
  contract.
- The command of the issue. In the mode, the text of the issue holds one line of the form `Command: <command>`: the
  line starts with `Command:`, then one space, then a command that is not empty; the plan names the exact rule
  (for example the first such line, outside a fence of code). The program reads it and never changes the issue.
  - In the mode, an issue with no such line is refused before an agent starts: no branch, no agent, no change of the
    clone, and one line that says that the issue names no command, in the form `Command: <command>`. The record of
    this refusal follows the records of a refused start of today.
  - After the work of the agent, at each place where the step of today runs the check commands of the contract on
    the work of an agent (the run, the turn of the private material, and an answer with a commit), the program runs
    the command of the issue together with the check commands: in a fresh step of the isolation of the contract,
    with no token of Claude, with the same rules as a check command of today. A failure of the command of the issue
    ends the step as a failed check command ends it today, with a line that names the command of the issue.
  - The record of the run (and of an answer that ran it) holds the command of the issue, its exit code, and the end
    of its output (the plan names the number of lines or bytes). The kept result of the check commands
    (work-item-307) holds the command of the issue too in the mode, so that its key and its reuse stay true; the plan
    names how.
  - The reviewer of the mode gets this output: a file of the review folder with the command, its exit code, and the
    end of its output, read from the record, not from a run of the reviewer.
- The text for the agent, in the mode. The brief of the developer, and of an answer, adds these lines: write a
  general solution; do not write an expected result directly into the code, and write no code that works only for
  the example of the issue or for a test; when the task is not possible, say so with the reason, in one fixed line
  that the plan names (for example `Not possible: <reason>`). The brief names the command of the issue and says that
  the program runs it after the work.
- The end "not possible". When the summary of the agent holds that line, the program opens no change request and
  pushes nothing, writes the record of the run with this end and the reason, prints one line of its own that names
  the issue and the reason, and the clone goes back to its branch as after a run that publishes nothing today. The
  issue waits for a person. In a list, this end is its own state of the issue, not a failure of the list: the list
  goes on with the next issue, and the end of the list names the issue that waits. The plan names the exit code and
  the state of the list.
- The reviewer, in the mode. It is not the author and starts fresh, in a step of its own, as today. It reads the
  issue, the changed lines, and the output of the command of the issue; no record of the work of the agent and no
  reasoning of the agent. Its instructions are a new skill text of the practices,
  `charter-practices/skills/prototype-review/SKILL.md`, read as `change-review` is read today (beside the plugin, or
  with `--skill`). The skill names the five questions, each with the answer `yes`, `no`, or `cannot tell`:
  1. Does real code do what the issue asks, with no empty function and no placeholder that the change presents as
     done?
  2. Is no expected result written directly into the code, and is no code made only for a test or for the example
     of the issue?
  3. Is no test or check removed, skipped, or made weaker?
  4. Does each result that the agent names come from a real run, with no invented number and no fake data presented
     as real?
  5. Does the summary of the agent name what it did not do?
  An answer that is not `yes` is a finding at the severity high. The reviewer also reports each other fault that it
  sees, with a severity, and does not hold one back because of its severity: the program filters. The report has a
  form that the program reads (the plan names it, close to the report of `change-review` of today); a report with a
  missing answer to one of the five questions is not complete, as an incomplete report is today.
- The loop, in the mode:
  - Only a finding at the severity high goes back to the agent, and only one time: one answer, then one more read by
    the reviewer on the new head commit.
  - A high finding that is open after the second read goes to a person: the step ends with the code of "a person
    decides" of today, and one line that names the finding and the reason.
  - Each other finding and each note goes into one list of known faults in the folder of the person, one file that
    the plan names (for example `known-faults.md`), with the number of the issue, the severity, and the text; a new
    review adds its points and keeps the earlier ones. The list blocks nothing, and no step corrects it. The answer
    on the small points does not run.
  - In the mode, `review.threshold`, `limits.review_loop`, and the depth of the review of a tier are not used.
- The verdict, in the mode. The verdict reads the result of the prototype review: no high finding open, and the
  command of the issue passed on the head commit (from the record or the kept result), and else the reasons of
  today. The guards of today stay: the gate of the boundary, the check commands of the contract that the agent cannot
  change, and a change that removes a test file or a line of a test goes to a person.
- The mark. Each record of a step (run, review, answer, verdict) and the evidence record of the verdict name the
  mode, in a field that the plan names; a record of today with no such field reads as the mode `product`. In the
  mode, the text of the change request gets one more line, after the text of the form of `[request]`, that says that
  the change was made in the prototype mode and that the review looked for cheating only; the plan names the exact
  words.
- The documents: `docs/contract.md` names the field `run.mode`, its values, the line `Command: <command>`, the run of
  the command of the issue, the end "not possible", the five questions and the skill, the loop of one answer, the
  list of known faults, the mark, and that `review.threshold`, `limits.review_loop`, and the depth of the review of a
  tier are not used in the mode, with the new version; `docs/product.md` says what the mode gives a person;
  `docs/decisions.md` holds one row in its group (the plan names the group) with the choice (one named mode; the
  command of the issue as the proof; one reviewer for cheating; only a high finding is corrected) and its reason
  (the measured cost of the review); the template `charter/templates/person.toml` names the field; the help of
  `charter-local` (the docstring of `charter/scripts/charter_local.py`) names the mode in short.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.19.
- A new test file `tests/test_prototype_mode_of_a_local_run.py`, with the stand-in tools of
  `tests/test_local_run.py`, `tests/test_local_review.py`, `tests/test_local_answer.py`, and
  `tests/test_local_verdict.py` (fake `gh`, fake `docker`, a stand-in agent and a stand-in reviewer); and a new
  scenario of the product test `tests/product.py`, "the prototype mode of a local run".

## Out of scope

- A run of the command of the issue before the work of the agent, to show that it fails on the code as it is.
- Tests that the agent cannot see.
- A read of the record of the work of the agent, or of its reasoning, by the reviewer.
- The mode for the factory on the code host: the workflows, `charter_run.py`, and the reviews on the code host do
  not change.
- A way to move code of a prototype into a product with a later review.
- The test of the reviewer with three planted cheats on a test repo (a result written directly into the code, a
  skipped test, a false summary): it needs real runs of a model, so it is the acceptance check of the milestone.
- A set of values of the review in place of the one named mode, and any field built for a later need.
- A change of the contract `charter.toml`, of `AGENTS.md`, of a workflow under `.github/`, or of an intent file. A run
  does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests use stand-in tools: no model, no network, and no
code host.

## Automatic checks

1. Without `run.mode`, and with `run.mode = "product"`, a run, a review, an answer, and a verdict of one issue work
   as today: an issue with no line `Command:` is not refused, the small points round runs as today, and no record
   names another mode than `product`. Another value of `run.mode` is refused at the start with one line that names
   the field.
   test: `tests/test_prototype_mode_of_a_local_run.py::Field.test_without_the_mode_each_step_works_as_today`
2. In the mode, an issue with no line `Command: <command>` is refused before an agent starts: no branch `run/<N>`,
   no start of the stand-in agent, the clone has no change, and one line says that the issue names no command.
   test: `tests/test_prototype_mode_of_a_local_run.py::Command.test_an_issue_with_no_command_is_refused_before_the_agent`
3. In the mode, after the work of the agent the command of the issue runs with the check commands, in a step with no
   token of Claude; a failing command of the issue ends the run as a failed check command does, and publishes
   nothing; a passing one publishes, and the record holds the command, its exit code, and the end of its output.
   test: `tests/test_prototype_mode_of_a_local_run.py::Command.test_the_command_of_the_issue_runs_after_the_agent_with_no_token`
4. In the mode, the brief of the agent holds the lines of a general solution, of no expected result in the code, and
   of the line for a task that is not possible; a summary with that line ends the run with no push and no change
   request, a record with this end and the reason, and its own line of output; in a list, the issue waits for a
   person and the list goes on with the next issue.
   test: `tests/test_prototype_mode_of_a_local_run.py::NotPossible.test_a_task_that_is_not_possible_ends_with_no_change_request`
5. In the mode, the review gets the skill `prototype-review`, the issue, the changed lines, and the output of the
   command of the issue, and no record of the work of the agent; the skill text names the five questions and the
   answers `yes`, `no`, and `cannot tell`; an answer that is not `yes` is a finding at the severity high; a report
   with no answer to one of the five questions is not complete.
   test: `tests/test_prototype_mode_of_a_local_run.py::Review.test_the_reviewer_answers_the_five_questions_with_the_output_of_the_command`
6. In the mode, a report with a high finding starts one answer; a second report with the high finding still open
   ends with the code of "a person decides" and a line with the reason, and no third answer starts; a second report
   with no high finding ends the loop.
   test: `tests/test_prototype_mode_of_a_local_run.py::Loop.test_only_a_high_finding_goes_back_and_only_one_time`
7. In the mode, a report with medium and low findings and notes and no high finding starts no answer and no answer on
   the small points, blocks nothing, and adds each point, with the number of the issue and its severity, to the list
   of known faults in the folder of the person; a later review keeps the earlier points; with a contract whose
   `review.threshold` is `low` and `limits.review_loop` is 1, the result is the same.
   test: `tests/test_prototype_mode_of_a_local_run.py::Loop.test_other_findings_go_to_the_list_of_known_faults`
8. In the mode, the verdict on a head commit with no open high finding and a passed command of the issue ends as a
   ready verdict of today; a change that removes a line of a test goes to a person; a change of a path that the
   boundary closes is refused as today.
   test: `tests/test_prototype_mode_of_a_local_run.py::Verdict.test_the_guards_of_today_stay_in_the_mode`
9. In the mode, the record of each step and the evidence record of the verdict name the mode `prototype`; a record
   with no such field reads as `product`; the text of the change request holds the line of the prototype mode.
   test: `tests/test_prototype_mode_of_a_local_run.py::Mark.test_the_records_and_the_change_request_name_the_mode`
10. Both manifests name the same version after 0.5.19; `docs/contract.md` names `run.mode`, the line `Command:`, the
    five questions, the list of known faults, that `review.threshold`, `limits.review_loop`, and the depth of a tier
    are not used in the mode, and that version; `docs/decisions.md` holds the row of the mode; `docs/product.md`,
    the template `charter/templates/person.toml`, the schema `charter/schema/contract.toml`, and the help of
    `charter-local` name the mode.
    test: `tests/test_prototype_mode_of_a_local_run.py::Texts.test_the_version_and_the_documents`
11. The existing tests still pass. A check of a version that names 0.5.19 alone may take that version or a later one,
    and the change request names each test whose expected result changes, with one line.
    command: `python3 -m unittest discover -s tests`
12. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
    patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
13. The product test passes. Its new scenario "the prototype mode of a local run" shows the change: with the clone,
    the bare origin, and the folder of the scenario "a local run", its fake `gh` and fake `docker` on the path, and a
    contract of the person with `run.mode = "prototype"`, an issue with no line `Command:` is refused before an agent;
    an issue with the line `Command: <command>` gets a run in which the command of the issue runs and passes, a change
    request whose text holds the line of the prototype mode, a review whose report with only a low finding adds it to
    the list of known faults and starts no answer, and a verdict whose evidence record names the mode `prototype`;
    the clone stays on `main` with no change. The scenarios "a local run", "the review of a local run", "the answers
    of a local run", "the verdict of a local run", and "the kept result of the check commands of a local run" still
    pass.
    command: `python3 tests/product.py`

## Manual checks

14. On a test repo of a person, with `run.mode = "prototype"`, one cycle of one issue with a line `Command:` and one
    list of a few such issues: the command of the issue runs after the agent, the reviewer answers the five
    questions, only a high finding gets an answer, the other points are in the list of known faults, and the cost of
    the review of a cycle is lower than in the mode `product`. who: the leader, on a computer with the isolation of
    the contract of the person. Not automatic: the check needs a real code host, a network, a model, and the sandbox
    runtime or a container engine, which a run of an agent does not have.
