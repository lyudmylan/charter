# Intent: a session names for an issue of a list the issues that it needs, and the program starts it only when they are closed

Work item: #295. Approval: the merge of the change request that carries this file and its code.

## Goal

A session names for an issue of a list the issues that it needs, and the program starts it only when they are closed.

## In scope

- The reason, from the issue: a session worked through 56 issues of a real repo on some lines at the same time, and
  some issues build on the result of others. With fixed lists for each line, a script of the session held an issue
  back until the issues that it needs were closed; with the one common list of `charter-local`, a free line takes the
  next issue, and takes such an issue too early. The same report: the code host showed an issue as closed some seconds
  after its merge, and a line that asked the code host skipped an item one time.
- The form of a number of `--queue` and of `--add` of `charter-local`: `N` as today, or `N:D1,D2`, issue N needs the
  issues D1 and D2, each a whole number in digits, one need at least. The parser refuses, with the code of a refusal
  of the parser and a message that names the wrong value: a form with no need (`20:`), an empty need (`20:3,`), a need
  that is no number (`20:x`), and a need that the form holds twice (`20:3,3`). The rule of a number twice of `--queue`
  and of `--add` reads the number N of each form.
- With the flag `lines.on` off or absent, a list or an add with one form `N:D...` is refused before each other work,
  with exit code 1 and a message that names `lines.on`, as `--lines` is refused today; it writes nothing into the folder
  of the person and asks the code host nothing. With the flag off, each command with numbers alone does what it does
  today.
- The start of a list with the flag on refuses, with exit code 1, a message that names the numbers, and no change of
  `queue.json`: an issue that needs itself (`20:20`), and a circle of issues that need each other, also through more
  issues (`20:21 21:22 22:20`); a circle reads the needs of the command together with each need that `queue.json`
  holds. An add refuses the same, with exit code 1 and no change, for its own forms together with the needs of the list
  and of each add that waits, such as `--add 30:10` to a list that holds `10:30`.
- The rule of a free line: it takes the next issue in the order of the list that is not finished, that no line holds,
  and whose needed issues are each closed. A needed issue of the list is closed when its state in the list is
  `merged`, with no question to the code host; each other state of the list, `waits for a person` too, is not closed. A
  needed issue outside the list is closed when the code host gives the state `CLOSED` for it (`gh issue view D --json
  state`, a read only); a failed question counts as not closed. An issue whose needs are not closed is skipped, and an
  issue after it in the list that can start starts. A needed issue that an add puts into the list counts by its state
  of the list from then on.
- The questions to the code host: the program keeps an answer `CLOSED` for the life of the program, and asks again for
  a needed issue that is not closed no sooner than a number of seconds that the plan names (more than the poll of the
  stop, at most one minute). Before the list ends because no issue can start, it asks once more for each needed issue
  outside the list that is not closed, with no wait, so a need closed in the meantime is not skipped. A list with no
  form `N:D...` asks the code host nothing more than today.
- An issue whose needed issue is not closed stays `not started`. The summary says `#N: waits for #D` for it, with each
  needed issue that is not closed, in the order of its form (`#N: waits for #D1 #D2`); each other line of the summary
  stays as today.
- The end of a list: when each issue is finished, as today; or when no issue can start and no line is at work, with the
  last take of the adds of today under the lock before it, so an add that gives an issue that can start is run. In the
  second case the exit code is 3, the code of a list with an issue that waits for a person. With one line and with two
  lines or more alike: a line with no issue that can start waits while another line is at work, since a merge on that
  line can close a need; a list does not make the copy of a further line for an issue that cannot start; and a list
  with no issue that can start at its start makes no copy and ends with exit code 3. A stop, a refused start, and a step
  that cannot run end the list with the codes of today.
- The state: each issue of `queue.json` with needs holds them in a field `needs`, a list of numbers in the order of the
  form; an issue with no needs has no such field, so a `queue.json` of today reads as today. A `queue.json` whose
  `needs` is not a list of whole numbers is refused with the message of today for a file that holds no state of a list.
  An add file under `adds/` holds the needs of its forms, and the program and the add that writes `queue.json` itself
  carry them into `queue.json`.
- The continue: the same command continues the list, and the needs of `queue.json` stay. A continue with the numbers
  alone in the same order keeps the needs of the state; a continue that gives a form `N:D...` for a number whose needs
  in the state differ is refused, with exit code 1, a message that names the number and its needs in the state, and no
  change. The command of the continue that an add prints gives each number of the list in the form with its needs.
- The documents: `docs/contract.md`, in "The list of a local run", gives the form `N:D1,D2` of `--queue` and of `--add`,
  the flag that it needs, the refusals, the rule of a free line, the questions to the code host, the summary line, the
  end of a list with an issue that waits for a need and its exit code, the field `needs` of `queue.json`, and the
  continue, with the new version; the help of `charter-local` names the form; `docs/decisions.md` holds one row in the
  group B with the choice (the state `merged` of the list for a need of the list, the code host for a need outside it)
  and its reason (the delay of the code host after a merge); `docs/product.md` says that with the flag on a session
  names the issues that an issue of a list needs.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.12, and "The list of a local run" names that version for the needs.
- A new test file `tests/test_needs_of_a_local_run.py`, with the stand-in tools of `tests/test_lines_of_a_local_run.py`
  (the fake step program and fake `docker`) and a fake `gh` that gives the state of an issue from a file of the test,
  and a new scenario of the product test `tests/product.py`, "the needs of a local run".

## Out of scope

- Needed issues that the program reads from the text of an issue.
- An order by priority.
- A needed issue that counts before it is closed, such as one with an open change request, and a needed issue of the
  list that a person merged while the list holds it as `waits for a person`.
- A change of the needs of an issue while its list runs, and an add of needs to a number that the list holds already.
- A form `N:D...` with the flag off, and the needs with `--issue`, `--review`, `--answer`, and `--verdict`.
- The run on the code host, the workflows, and the workflow `milestone`.
- A change of the template of the contract of a person, `charter/templates/person.toml`.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests of a list that runs wait for files that the
stand-in steps write, not for a time, so that they do not fail under load; the fake `gh` reads the state of each issue
from a file that the test changes.

## Automatic checks

1. The parser refuses `--queue 20:`, `--queue 20:3,`, `--queue 20:x`, `--queue 20:3,3`, `--queue 20 20:3`, and the same
   forms of `--add`, each with the code of a refusal of the parser and a message that names the wrong value; it takes
   `--queue 20:3,4 21`.
   test: `tests/test_needs_of_a_local_run.py::Parser.test_the_parser_takes_the_form_of_the_needs_and_refuses_wrong_forms`
2. With the flag off and with no table `[lines]`, `--queue 20:21 21` and `--add 22:20` each exit with 1 and print a
   message that names `lines.on`; no `queue.json` is written or changed, and the log of the fake `gh` and of the
   stand-in step is empty.
   test: `tests/test_needs_of_a_local_run.py::Off.test_the_needs_are_refused_without_the_flag`
3. With the flag on, `--queue 20:20` and `--queue 20:21 21:22 22:20` exit with 1 and print the numbers, and
   `--add 30:10` to a stopped list that holds `10:30` exits with 1; no `queue.json` changes and no step runs.
   test: `tests/test_needs_of_a_local_run.py::Circles.test_an_issue_that_needs_itself_and_a_circle_are_refused`
4. With the flag on and one line, `--queue 21:20 20`: the step log shows each step of 20 before the first step of 21;
   the fake `gh` gets no question on 20; both are merged, and the exit code is 0.
   test: `tests/test_needs_of_a_local_run.py::Order.test_one_line_starts_an_issue_after_its_need_of_the_list_is_merged`
5. With the flag on and two lines, `--queue 20 21:20 22`: while the step of 20 waits for a release file, the second
   line takes 22, not 21; 21 starts only after 20 is `merged` in `queue.json`; each issue is merged once, and no
   folder under `copies/` stays.
   test: `tests/test_needs_of_a_local_run.py::Order.test_a_free_line_skips_an_issue_whose_need_is_not_merged`
6. With the flag on, an issue `21:20` whose need 20 of the list ends `waits for a person`: 21 stays `not started`, the
   summary holds `#21: waits for #20`, and the exit code is 3; with one line and with two lines alike.
   test: `tests/test_needs_of_a_local_run.py::End.test_a_list_ends_with_three_when_no_issue_can_start`
7. With the flag on, a need outside the list: with the fake `gh` giving `OPEN` for 90, `--queue 20:90` runs no step,
   makes no copy, prints `#20: waits for #90`, and exits with 3; with `CLOSED` for 90, the same continue runs 20 and
   exits with 0. While a step of another issue runs, the change of the file of the fake `gh` to `CLOSED` lets a line
   take the issue within some seconds, and the `gh` log shows no more questions on 90 than one for each wait of the
   plan, and none after the answer `CLOSED`.
   test: `tests/test_needs_of_a_local_run.py::Outside.test_a_need_outside_the_list_is_asked_of_the_code_host`
8. A need outside the list that is closed between the last question and the end: the last question before the end
   finds it, and the issue runs.
   test: `tests/test_needs_of_a_local_run.py::Outside.test_the_list_asks_once_more_before_it_ends`
9. `queue.json` holds `needs` for each issue with needs and no such field for the others; after a stop, the continue
   with the numbers alone keeps the needs and runs the list in their rule; a continue with other needs for a number is
   refused with exit 1 and a message that names the number and its needs; a `queue.json` with `needs` that is no list
   of numbers is refused.
   test: `tests/test_needs_of_a_local_run.py::State.test_the_state_holds_the_needs_and_the_continue_keeps_them`
10. With the flag on, `--add 22:20` to a living list of two lines: the add file and `queue.json` hold the need, and 22
    starts only after 20 is merged; `--add 23:20` to a stopped list writes the need into `queue.json` and prints the
    command of the continue with `23:20` in it.
    test: `tests/test_needs_of_a_local_run.py::Add.test_an_add_carries_the_needs_of_its_forms`
11. A list with numbers alone, with the flag on and with the flag off, asks the fake `gh` no `issue view` question and
    runs as today.
    test: `tests/test_needs_of_a_local_run.py::Order.test_a_list_with_no_needs_asks_the_code_host_nothing_more`
12. Both manifests name the same version after 0.5.12; "The list of a local run" of `docs/contract.md` names the form
    `N:D1,D2`, `lines.on`, `waits for #`, `needs`, and that version; `docs/decisions.md` holds one row in the group B
    on the needs; the help of `charter-local` names the form; `docs/product.md` names the needs of an issue of a list.
    test: `tests/test_needs_of_a_local_run.py::Texts.test_the_version_and_the_documents`
13. The existing tests still pass, among them the tests of the list, the add, the copies, and the lines of a local
    run; no expected result changes, except that a check of a version that names 0.5.12 alone may take that version
    or a later one.
    command: `python3 -m unittest discover -s tests`
14. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
    patterns.
    command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
    command: `python3 charter/scripts/charter_check.py all charter.toml`
15. The product test passes. Its new scenario "the needs of a local run" shows the change: with the clone, the bare
    origin, and the folder of the scenario "a local run", a contract of the person with `[lines] on = true`, and the
    fake `gh` and fake `docker` of the scenario "a list of issues of a local run", `charter-local --queue` with an issue
    that needs another issue of the list, on two lines, runs the needed issue first and the other after its merge,
    merges both, prints a summary in the order of the list, leaves no folder under `copies/`, and the clone stays on
    `main` with no change. The scenarios "a list of issues of a local run", "the lines of a local run", and "an add to
    a local run" still pass.
    command: `python3 tests/product.py`

## Manual checks

16. On a real repo of a person, with `[lines] on = true`, a list of three issues on two lines where one issue needs
    another issue of the list and one needs an issue outside the list that the person closes on the code host while
    the list runs: the issue with a need of the list starts only after that merge, the other starts within the wait of
    the plan after the close, and the summary and the exit code match. who: the leader, on a computer with the
    isolation of the contract of the person. Not automatic: the check needs a real code host, a network, a model, and
    the sandbox runtime or a container engine, which a run of an agent does not have.
