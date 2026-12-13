# Intent: each small point of this milestone is corrected or dropped with a reason

Work item: #246. Approval: the merge of the change request that carries this file and its code.

## Goal

Each small point that a review or a manual check of this milestone left open is corrected or dropped with a reason.

## The points

Six points of the issue of the small points of this milestone are open. Five are corrected; one is corrected in part
and dropped in part, with its reason.

1. From #245: only manual check 14 tries the real allowed-tools paths `//workspace/**` and `//review/**`.
   Corrected in part: an automatic check ties each path of the closed list of the reviewer of a local run to a mount
   of its container. Dropped in part, with this reason: whether Claude Code reads a path that starts with `//` as an
   absolute path of the container needs a real Claude Code and a model call in a container, which a run of an agent
   does not have; manual check 14 of `intents/work-item-236.md` stays the check of that part, and manual check 13
   below repeats it.
2. The text of a change request of a local run can hold a sentence of the agent about its own work rules, such as
   "Nothing is committed.". Corrected: the brief asks for a summary of what the change does and why only, and the
   program removes such a line.
3. The commit of an answer of a local run has the same message as the first commit, and an answer that changes no
   path gives an empty commit. Corrected: the commit of an answer gets a message of its own, and an answer that
   changes no path makes no commit.
4. The record of a local run holds the cost of the agent that writes the code, and not the cost of the reviewer.
   Corrected: the review of a local run writes a record of its own, with the cost of the reviewer.
5. Tests that compare a printed path fail on macOS, where the folder of temporary files is behind a link.
   Corrected: the tests compare the resolved paths, and one test runs them with the folder of temporary files behind
   a link, also on Linux.
6. Each manual check of the local run says "on a Linux computer", and the local run works on macOS with Docker
   Desktop too. Corrected: the documents say so. The intents stay as they are: a run does not change an intent.

## In scope

- Point 1. A test reads the command of the reviewer of a local run, as `reviewer_command` of
  `charter/scripts/charter_local.py` builds it, and checks that each path of `--allowedTools` and of
  `--disallowedTools` in the form `Tool(//<path>)` is the target of one of its two mounts, `/workspace` or `/review`,
  or a path inside one; a refused tool may also be on `/proc`, the mount that the container tool gives each
  container, and an allowed tool on `/proc` fails. Each of the two targets has `Read`, `Glob`, and `Grep`. A change of `REVIEW_TOOLS`
  or of the mounts that breaks this fails the test. The values of `REVIEW_TOOLS` and `REVIEW_DENIED` do not change.
- Point 2. Step 6 of the brief of a local run, `BRIEF` of `charter_local.py`, and the last step of the brief of a
  correction of private material, `PRIVATE_BRIEF`, say that the summary holds only what the change does and why, and
  no sentence on the work of the agent: its steps, the rules of the brief, or what it did not commit, push, or open.
  `summary_of` also removes each line of the summary in which a word `nothing`, `not`, or `never` stands at most
  three words before a word `committed` or `pushed`, in any case, such as "Nothing is committed." or "The change is
  not pushed."; a line such as "The hook no longer runs on push." stays. Such a line is lost from the summary, as a
  line with the word `charter` is today.
- Point 3. The commit of an answer of `charter-local --answer` (`answer_once`) has the message
  `Answer round <round> of the review: <title of the issue>`, and the commit of an answer on the small points the
  message `Answer the small points of the review: <title of the issue>`, with the title of the issue on one line as
  in the form of the first commit. The form `commit` of `[request]` gives the message of the first commit only. An
  answer that changes no path makes no commit and pushes nothing: its record has `outcome: answered` and
  `commit: null`, the head commit stays, and the program reviews that same head commit once more, so the reviewer
  reads the dropped findings of the answer; then the decision of today follows. When that decision starts no answer
  because an answer already handled that head commit (the reason `answer_done` of `charter_gate.py`), the loop ends
  with the line for the person and the exit code 3: a person decides. The decision of `charter_gate.py` does not
  change.
- Point 4. Each review of `charter-local --review`, also the review that `--answer` runs, writes one JSON file in
  `records/` of the folder of the person, `<stamp>-issue-<N>-review.json`, also for a review that ends with no
  complete report: `issue`, `branch`, `kind` (`review`), `commit` (the head commit that it reviewed), `outcome`
  (`reviewed` or `failed agent`), `reason`, `turns`, `duration_seconds`, and `cost_usd`, the sums over the first and
  the second read of the round, from the results of `claude` (`null` when no read reports it), `report` (the path of
  the report, or `null`), and `started`. The fact `run` of the verdict and the records of the answers do not read
  it: `run_of` reads only a record with no kind, and `records_of` only the kinds of an answer. Nothing of it goes into
  the clone or the change request.
- Point 5. Each test of `tests/` that compares a path that the program prints or writes with a path of a temporary
  folder compares the resolved paths. A test runs the test modules of the local run and of the folder of a person
  (`tests/test_local_run.py`, `tests/test_local_review.py`, `tests/test_local_answer.py`,
  `tests/test_local_verdict.py`, `tests/test_local_queue.py`, `tests/test_local_headings.py`, `tests/test_container.py`,
  `tests/test_person.py`, `tests/test_person_points_stop_the_factory.py`, and
  `tests/test_private_material_before_publish.py`) in a child process whose `TMPDIR` is a link to a temporary
  folder, as on macOS, and they pass. The program does not change for this point.
- Point 6. `docs/contract.md`, in "The container of a local run": the local run works on a Linux computer with a
  rootful Docker Engine and on macOS with Docker Desktop, where the manual checks of 2026-12-10 ran; the limit of
  rootless Docker and Podman stays. `docs/product.md` says the same in one sentence of the local run.
- The documents of the points: `docs/contract.md`, in "The local run" (the summary with no sentence on the work of the
  agent, and the line that the program removes), in "The review of a local run" (the record of a review), and in
  "The answers of a local run" (the message of the commit of an answer, and the answer with no changed path, in place
  of the empty commit); `docs/product.md`: the commit of an answer has a message of its own, an answer with no change
  makes no commit, and the record of a review holds the cost of the reviewer. `docs/decisions.md`: one row in its
  group: an answer that changes no path makes no commit, and the reviewer reads the same head commit again, because
  an empty commit is a change of the history with no change of the code.
- The docstrings of `charter_local.py` name the record of a review and the answer with no commit.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same next version after 0.3.74.
- New tests in `tests/test_small_points_of_the_local_run.py`, with the fakes of `gh` and `docker` of the tests of the
  local run.
- The product test, `tests/product.py`: new steps in the scenarios "the review of a local run" and "the answers of a
  local run".

## Out of scope

- A change of an intent: the manual checks of `intents/work-item-234.md` to `intents/work-item-253.md` keep the words
  "on a Linux computer".
- A change of any file under the closed paths: `charter.toml`, `AGENTS.md`, `CLAUDE.md`, `intents/**`, `.github/**`,
  and `.claude/**`.
- A change of the decision of the answers in `charter_gate.py`, of the closed list of the reviewer, or of the workflows
  of the code host.
- A form of the person for the message of the commit of an answer.
- The cost of the reviewer in the evidence record of the verdict: the record of the review holds it.
- A test on a real macOS computer or with a real Claude Code: manual checks 12 and 13.

## Acceptance checks

Each check proves one point, or one sentence of the scope.

## Automatic checks

1. Point 1: each path of the allowed and the refused tools of the command of the reviewer of a local run is a mount
   target of that command or inside one, or, for a refused tool only, on `/proc`, and each of `/workspace` and `/review` has `Read`, `Glob`, and `Grep`; a
   command with a changed mount target fails the same check.
   test: `tests/test_small_points_of_the_local_run.py::Tools.test_each_path_of_the_tools_of_the_reviewer_is_a_mount`
2. Point 2: the brief of a local run and the brief of a correction ask for a summary of what the change does and
   why, with no sentence on the work of the agent; `summary_of` removes "Nothing is committed." and "The change is not
   pushed.", and keeps "The hook no longer runs on push." and each other line; a local run whose fake agent ends with
   such a line opens a change request whose text does not hold it.
   test: `tests/test_small_points_of_the_local_run.py::Summary.test_a_sentence_on_the_work_of_the_agent_is_not_in_the_change_request`
3. Point 3: with a fake reviewer that stays open and a fake agent that changes a path, the commit of the answer has
   the message `Answer round <round> of the review: <title>`, not the message of the first commit; the commit of an
   answer on the small points has its own message.
   test: `tests/test_small_points_of_the_local_run.py::Answer.test_the_commit_of_an_answer_has_a_message_of_its_own`
4. Point 3: an answer whose fake agent changes no path makes no commit and pushes nothing; its record has
   `outcome: answered` and `commit: null`; the reviewer reads the same head commit once more; with that report still
   open, the loop ends with the line for the person and the exit code 3; with that report closed, it ends with 0.
   test: `tests/test_small_points_of_the_local_run.py::Answer.test_an_answer_with_no_change_makes_no_commit`
5. Point 4: a review with a first and a second read writes one record of the kind `review` in `records/`, with the
   head commit, the path of the report, and the sums of the turns, the duration, and the cost of the two reads; a
   review with no complete report writes one with `failed agent`; the verdict reads the fact `run` from the record of
   the run, and the answers read no review record.
   test: `tests/test_small_points_of_the_local_run.py::Record.test_the_record_of_a_review_holds_the_cost_of_the_reviewer`
6. Point 5: the test modules of the local run and of the folder of a person pass in a child process whose `TMPDIR`
   is a link to a temporary folder.
   test: `tests/test_small_points_of_the_local_run.py::Paths.test_the_tests_of_the_local_run_pass_when_the_temporary_folder_is_a_link`
7. Point 6 and the documents: `docs/contract.md` names macOS with Docker Desktop for the local run, the record of a
   review, the message of the commit of an answer, and the answer with no changed path, and no longer says that such
   an answer gives an empty commit; `docs/product.md` names macOS and the cost of the reviewer; `docs/decisions.md`
   has the row of the answer with no commit; both manifests name the same version after 0.3.74.
   test: `tests/test_small_points_of_the_local_run.py::Texts.test_the_documents_and_the_version`
8. The existing tests still pass, among them the tests of the local run, of its review, its answers, and its verdict.
   command: `python3 -m unittest discover -s tests`
9. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
10. The product test passes, and its scenarios show the change: in "the review of a local run", the step "the review of
   a local run, the record" finds one record of the kind `review` in `records/` with the head commit and `cost_usd`;
   in "the answers of a local run", the step "the answers of a local run, the message of each answer" finds that no
   commit of an answer in the bare origin has the message of the first commit.
   command: `python3 tests/product.py`

## Manual checks

11. Point 2 with a model: after a local run of a real issue, the text of the change request holds what the change
   does and why, and no sentence on the work of the agent. who: the leader, on the computer of the leader. Not
   automatic: it needs a container tool, a network, a real code host with a login, and a model call, and a run of an
   agent has none of them.
12. Point 6: on macOS with Docker Desktop, `gh` logged in as the person, and a token of Claude, after
   `charter-container build`, `charter-local --issue <N>`, `--review`, and `--answer` end as on Linux, and
   `python3 -m unittest discover -s tests` passes. who: the leader, on a macOS computer. Not automatic: a run of an
   agent has no macOS computer, no container tool, no network, and no model.
13. Point 1, the part that stays manual: on a computer with `docker`, `charter-local --review --issue <N>` on a change
   request of a local run gives a complete report, and the result of `claude` shows reads of files under
   `/workspace` and `/review` and no refused read, as manual check 14 of `intents/work-item-236.md` does. who: the leader, on the computer of the leader. Not automatic: whether Claude Code reads the paths of the
   form `//workspace/**` needs a real Claude Code in a container and a model call.
