# Intent: a person starts one more answer of a local run, also at the limit of rounds and after a finding for a person

Work item: #280. Approval: the merge of the change request that carries this file and its code.

## Goal

A person starts one more answer of a local run, also at the limit of rounds and after a finding for a person.

## In scope

- The reason, from the issue: a night of about 25 local runs on a real repo showed a gap. When the newest answer of
  the agent gave a finding to a person, with a line `For a person:`, or when the reviewer of the code is at the limit
  of rounds with an open finding, `charter-local --answer` ends with the exit code 3. The decision of the gate,
  `answer_of` of `charter/scripts/charter_gate.py`, has a start by a person for these cases (`by_person` true), and
  the workflow `run` uses it when a person starts it with the number of a change request (`--by person` of
  `charter_gate.py answer`). `charter-local` has no option for it, so the one way on is a commit by hand on the branch
  of the run.
- A new option of `charter-local --answer` in `charter/scripts/charter_local.py`: `--by {factory,person}`, with the
  default `factory`, the same words as the option `--by` of `charter_gate.py answer`. `--by person` says: a person
  starts this answer. The parser refuses `--by` without `--answer`, as it refuses `--skill` without its commands today.
- With `--by person`, the first decision of the command, step 3 of "The answers of a local run", is
  `answer_of(facts, effective, True)` on the same facts from the local state as today (`local_facts`), so the local
  run and the workflow `run` give the same decision for the same facts: at the limit of rounds with an open finding,
  after a line `For a person:` of the newest answer, after an answer with no commit that handled the head commit
  already, with a contract whose `run.answer_start` is not `factory`, and with a contract that holds no limit of
  rounds, the answer starts, as the gate decides for a person. Each other condition of the gate holds as today: the
  answer on the small points does not start at the limit, also not for a person; with no open finding nothing starts.
  When the decision for a person starts no answer, the loop ends with the line for the person and the exit code of
  today for that reason.
- The start by a person covers one answer. After it, the program reviews the new head commit as today, and each later
  decision of the same command is a start by the factory, as today: so at the limit the loop ends after the one
  answer, with the exit code 3 when the new report is still open, and the person starts the next one again.
- A short text of the person: a new option `--word TEXT`, allowed only with `--by person`; the parser refuses it
  without `--by person`, an empty text, a text with a line break, and a text longer than 500 characters. The brief of
  the answer that the person started holds, in its fixed part before the line that marks the data, a part that says:
  a person started this answer, and the words of that person follow, as the decision of the person on the findings;
  then the text. The steps of the brief do not change: the agent still changes only the files of the folder, commits
  nothing, and ends with its answer lines. With `--by person` and no `--word`, the brief says that a person started
  the answer and gave no words. A brief of a start by the factory is the brief of today. The text goes to the agent
  and to the record of the answer only: not into the message of the commit, the change request, or any write to the
  code host.
- The reason line: for an answer that a person started, the line `decision: <reason>` of the program ends with
  ` (started by a person)`, after the reason of the gate, which does not change; the line `answer: the answer of round
  <round> starts on <commit>` names the start by a person in the same way. The messages of `charter_gate.py` do not
  change, so the workflow and the tests of the gate keep their lines.
- The record of each answer, `records/<stamp>-issue-<N>-answer.json`, holds two more fields: `started_by`, `person` or
  `factory`, and `word`, the text of `--word` for an answer that a person started with one, else `null`.
- At the limit of rounds with only small points open (each newest report below the threshold and one of them with a
  small point, the case of `small_points_at_limit` of `charter_gate.py`), the decision of the gate is still no answer
  (`answer_limit`), for the factory and for a person. The program prints in its line `decision:` and in its line
  `for the person:` its own reason in the place of the reason of the gate, which ends in "a person decides":
  `no answer: <reviewer> is at round <rounds> of <limit> with only small points open, and the answer on the small points does not start at the limit: the next step is the verdict, charter-local --verdict`.
  The exit code of this case is 0, the loops closed, since the verdict has no condition on the limit: a decision that
  starts no answer on the small points blocks no merge. So the list of a local run (`--queue`), which goes on after
  the answers with the exit code 0, goes on to the verdict. The case is read with the function of the gate,
  `small_points_at_limit`, on the same facts, not with a second copy of the rule.
- The exit codes of `--answer`: 0 the loops closed, now also the case above; 1 refused or a failed step; 2 cannot run;
  3 a person decides: the limit of rounds with an open finding, a line `For a person:`, changed files that the report
  did not read, a contract with no limit of rounds, a contract whose `run.answer_start` is not `factory`, or an open
  report of a head commit that an answer with no changed path handled already. The docstring of `charter_local.py`,
  the help of its options, and `docs/contract.md` say the same list.
- `docs/contract.md`, section "The answers of a local run": the command line with `[--by {factory,person}]
  [--word TEXT]`; step 3 says the first decision is a start by a person with `--by person`, and each later decision
  a start by the factory; step 4 says the part of the brief with the word of the person; step 6 and the paragraph of
  the exit codes say the case of the small points at the limit, its line, and its exit code 0; the paragraph of the
  record names `started_by` and `word`. Each new sentence names the next version. The first sentence of the section,
  "at the limit a person decides", says that a person can start one more answer with `--by person`.
- `docs/product.md`: one sentence of the answers of a local run says that a person starts one more answer with
  `--by person`, also at the limit of rounds and after a finding for a person, with a short text for the agent, and
  that at the limit with only small points open the next step is the verdict.
- `docs/decisions.md`: one row in the group of the rows of the local run, with the date of the work: the local run
  gives the start by a person to the same `answer_of` as the workflow `run`, for one answer, so the two ways give the
  same result; the word of the person goes to the agent and to the record only; at the limit with only small points
  open the exit code is 0, since the verdict has no condition on the limit.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same next version after 0.5.3.
- A new test file `tests/test_local_answer_by_a_person.py`, with the stand-in `claude`, the fake `docker`, and the
  fake `gh` of `tests/test_local_answer.py`; no test starts a real container tool, `claude`, or the code host.
- The product test, `tests/product.py`: new steps in the scenario "the answers of a local run".

## Out of scope

- The answer on the small points at the limit of rounds. It does not start there, also not for a person.
- The count of the rounds, and what starts it again.
- A change of the decision `answer_of` of `charter_gate.py` and of its messages.
- A change of a workflow file. A run does not change one; the workflow `run` passes `--by person` already.
- The option `--by` for `--queue`: a list starts each answer as the factory.
- A new line at the end of `--answer` or in the verdict that names the new option; the lines of the verdict stay.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of any file under the closed paths: `CLAUDE.md`,
  `intents/**`, `.github/**`, and `.claude/**`.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. Each is automatic; this work item has no manual check.

## Automatic checks

1. With a limit of 3 and a fake reviewer that stays open at `high`, a first `charter-local --answer` ends with the exit
   code 3 at round 3 of 3; then `charter-local --answer --by person` starts one answer, pushes one more commit to
   `run/7` of the origin, prints `decision: answer: round 3 of 3, at the limit, by the start of a person, open at medium or above: the reviewer of the code (started by a person)`,
   reviews the new head commit, starts no second answer, and ends with the exit code 3 at round 4 of 3.
   test: `tests/test_local_answer_by_a_person.py::Start.test_a_person_starts_one_more_answer_at_the_limit`
2. With a newest answer that holds a line `For a person:` and an open report, `--answer` ends with the exit code 3,
   and `--answer --by person` starts one answer; the same for a head commit that an answer with no commit handled
   already, and for a contract whose `run.answer_start` is `person`.
   test: `tests/test_local_answer_by_a_person.py::Start.test_a_person_starts_an_answer_after_a_finding_for_a_person`
3. For each case of checks 1 and 2, and for a report closed below the threshold at the limit, the reason that
   `--answer --by person` prints after `decision: ` is the reason of `charter_gate.answer_of` with `by_person` true on
   the facts of `local_facts` of the same state, and `--answer` with no `--by` prints the reason of `by_person` false.
   test: `tests/test_local_answer_by_a_person.py::Start.test_the_decision_for_a_person_is_the_decision_of_the_gate`
4. `--answer --by person --word "Correct the finding of the test, not the code"`: the brief of the answer holds the
   part of the start by a person and the text, before the line that marks the data; without `--word` it says that
   the person gave no words; a brief of a start by the factory holds neither; the text is in no commit message and in
   no call of the fake `gh`.
   test: `tests/test_local_answer_by_a_person.py::Word.test_the_agent_gets_the_word_of_the_person`
5. The parser refuses `--by person` without `--answer`, `--word` without `--by person`, an empty `--word`, a
   `--word` with a line break, and a `--word` of 501 characters, and starts nothing.
   test: `tests/test_local_answer_by_a_person.py::Word.test_the_parser_refuses_a_word_out_of_its_form`
6. The record of the answer that a person started holds `"started_by": "person"` and the text in `word`; the record of
   an answer of the factory holds `"started_by": "factory"` and `"word": null`.
   test: `tests/test_local_answer_by_a_person.py::Record.test_the_record_says_who_started_the_answer`
7. At round 3 of 3 with a newest report at `low` and no answer on the small points before, `--answer` and
   `--answer --by person` both start no answer, print the line of the small points at the limit that names
   `charter-local --verdict`, hold no "a person decides", and end with the exit code 0; with a report open at `high`
   at the limit the exit code stays 3; `--queue` with a report at `low` at the limit goes on to the verdict.
   test: `tests/test_local_answer_by_a_person.py::Limit.test_only_small_points_at_the_limit_name_the_verdict`
8. `docs/contract.md` in "The answers of a local run" names `--by person`, `--word`, `started_by`, the line of the
   small points at the limit, and the exit codes of the scope, with the version of both manifests; `docs/product.md`
   and `docs/decisions.md` hold their sentences; both manifests name the same version after 0.5.3.
   test: `tests/test_local_answer_by_a_person.py::Texts.test_the_documents_and_the_version`
9. The existing tests still pass, among them the tests of the answers of a local run, of the answer at the limit, of
   the list of a local run, and of the decision of the gate.
   command: `python3 -m unittest discover -s tests`
10. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
11. The product test passes, and its scenario "the answers of a local run" shows the change: after the step "the
   answers of a local run, the line for the person", the step "the answers of a local run, a person starts one more
   answer" runs `charter-local --answer --by person --word <text>`, finds one more commit pushed to `run/7` of the
   origin, the line `(started by a person)`, the exit code 3 at round 4 of 3, and a record with
   `"started_by": "person"`; the step "the answers of a local run, the small points at the limit" runs `--answer`
   with the fake reviewer at `low` and finds the exit code 0 and the line that names `charter-local --verdict`. The
   steps of today still pass.
   command: `python3 tests/product.py`

## Manual checks

None.
