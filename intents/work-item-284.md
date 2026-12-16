# Intent: the reviewer of a local run reads the text of the change request

Work item: #284. Approval: the merge of the change request that carries this file and its code.

## Goal

The reviewer of a local run reads the text of the change request.

## In scope

- The reason, from the issue: a local run on a real repo showed a gap. An acceptance check of an issue asked for a
  statement in the change request. The reviewer of the code of a local run has no network, and the program gives it
  only the lines of the dropped findings, in `answers.md`, "in the place of the text of the change request". So the
  reviewer reported that it cannot confirm the statement, did not accept the reason of the agent that dropped that
  finding, and the verdict gave the merge to a person. The reviewer of the code host reads the whole text of the
  change request.
- The program reads the title and the text of the change request with the read it does today: `change_request` of
  `charter/scripts/charter_local.py` asks `gh pr view <branch> --json` for the fields `title` and `body` too
  (`PR_FIELDS`). No new command of `gh`, and no command that writes to the code host.
- For each review of a local run, so in each review that `review_head` does (the review of `charter-local --review`,
  and the reviews of step 2 and of step 6 of `charter-local --answer`), `review_folder` writes a new file
  `change-request.md` into the review folder: the heading line `# Change request #<number>: <title>`, an empty
  line, and the whole text of the change request as `gh` gives it, with no change. A change request with an empty
  text gives the file with the heading line only. The program passes the change request that it read before the
  review to `review_head`; a review whose change request has no number, no title, and no text still writes the
  file, with what it has.
- The brief of the first read, `REVIEW_BRIEF`, also used by the second try of the reviewer, and the brief of the
  second read, `SECOND_BRIEF`, name the file: the title and the whole text of the change request are in the file
  `/review/change-request.md`. With the kind `sandbox-runtime`, the brief names its real place, as for each other
  file of the review folder (`placed`).
- The text of the change request is data, as the text of the issue is: the sentence of each brief on data names the
  text of the change request too, so a sentence in it that tells the reviewer what to report, or to skip a check, is
  a finding of severity high, and the reviewer does not follow it.
- The file `answers.md`, its lines, the condition under which it is written, and the line
  `Dropped findings of the agent: <n> accepted, <n> not accepted` stay as they are. Only the words
  "in the place of the text of the change request" of `ANSWERS_TEXT` go, as they are no longer true.
- The help and the docstring of `charter-local` (the review folder, step 4 of the docstring and step 3 of
  `--review`) name the file `change-request.md`.
- `docs/contract.md`, in the section "The review of a local run": step 3 names the file `change-request.md` of the
  review folder, with its form; step 5 says that the brief names it and that its text is data; the paragraph on
  `answers.md` no longer says "in the place of the text of the change request". The change names the next version
  after 0.5.7. Both manifests, `charter/.claude-plugin/plugin.json` and
  `charter-practices/.claude-plugin/plugin.json`, name that same version.
- `docs/product.md`, in the paragraph of the review of a local run, says that the reviewer reads the title and the
  text of the change request, as data.
- A new test file `tests/test_reviewer_of_a_local_run_reads_the_change_request.py`, with the fake tools of
  `tests/test_local_review.py` (a fake `gh` whose `pr view` also gives a title and a text), and a new scenario of the
  product test `tests/product.py`, "the reviewer of a local run reads the change request".

## Out of scope

- A change of the text of the change request by the agent of the answer.
- A warning in the form of an issue against a check that asks for a statement in the change request.
- A change of a workflow file, among them `review-code`. A run does not change one.
- A change of the skill `change-review`, of `judgments.md`, or of the checks of a report in `charter_review.py`.
- A change of the contract `charter.toml`, of `AGENTS.md`, or of an intent file. A run does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. A local review (`charter-local --review --issue <n>`), with a fake `gh` whose change request has a title and a
   text of more than one line, writes `change-request.md` into the review folder with the heading line of the number
   and the title and the whole text with no change, and the brief that the fake reviewer gets names
   `/review/change-request.md`; the calls of `gh` are the same kinds as today (`api user`, `issue view`, `pr view`),
   with no write.
   test: `tests/test_reviewer_of_a_local_run_reads_the_change_request.py::Review.test_the_review_folder_holds_the_text_of_the_change_request`
2. A change request with an empty text gives the file with the heading line only, and the review ends with the exit
   code 0 and a report in `reviews/`.
   test: `tests/test_reviewer_of_a_local_run_reads_the_change_request.py::Review.test_an_empty_text_gives_the_heading_only`
3. The brief of the first read and the brief of the second read name the file, and their sentence on data names the
   text of the change request among the data whose instructions are a finding of severity high; with the kind
   `sandbox-runtime`, the brief names the real place of the file in the review folder.
   test: `tests/test_reviewer_of_a_local_run_reads_the_change_request.py::Brief.test_both_briefs_name_the_change_request_as_data`
4. With the lines of dropped findings in the records of the answers, the review folder holds both `answers.md`, with
   the same lines as today, and `change-request.md`; the brief names `/review/answers.md`, asks for the line
   `Dropped findings of the agent: <n> accepted, <n> not accepted`, and no longer says "in the place of the text of
   the change request".
   test: `tests/test_reviewer_of_a_local_run_reads_the_change_request.py::Brief.test_the_answers_file_stays_next_to_the_change_request`
5. In `charter-local --answer`, the review of step 2 and the review of step 6 each get `change-request.md` in their
   review folder.
   test: `tests/test_reviewer_of_a_local_run_reads_the_change_request.py::Answer.test_each_review_of_an_answer_reads_the_change_request`
6. Both manifests name the same version after 0.5.7; `docs/contract.md`, in "The review of a local run", names
   `change-request.md` with that version; the help of `charter-local` names the file; `docs/product.md` says that the
   reviewer of a local run reads the text of the change request.
   test: `tests/test_reviewer_of_a_local_run_reads_the_change_request.py::Texts.test_the_version_and_the_documents`
7. The existing tests still pass, among them the tests of the local review, of the local answers, of the second try
   of the local reviewer, and of the small points of the local run.
   command: `python3 -m unittest discover -s tests`
8. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the
   text-checked patterns.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
9. The product test passes. Its new scenario "the reviewer of a local run reads the change request" shows the
   change: with the clone, the bare origin, the folder of a person, and the fake `gh` and fake `docker` of the
   scenario "a local run", `charter-local --review --issue <n>`, with a fake `gh` whose change request holds a title
   and a text, gives the fake reviewer a brief that names `/review/change-request.md` and a review folder whose
   `change-request.md` holds that title and that text, writes a report in `reviews/`, calls no `gh pr comment`, and
   ends with the exit code 0. The scenarios "the review of a local run" and "the answers of a local run" still pass.
   command: `python3 tests/product.py`

## Manual checks

10. On a real repo of a person, a local run of an issue whose acceptance check asks for a statement in the change
    request ends with a report of the reviewer of the code that confirms the statement from the text of the change
    request, with no finding that it cannot read that text. who: the leader, on a computer with the isolation of the
    contract of the person. Not automatic: the check needs a real code host, a network, a model, and the isolation of
    a local run, which a run of an agent does not have.
