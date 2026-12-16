# Plan: the reviewer of a local run reads the text of the change request (#284)

Intent: `intents/work-item-284.md`, checks 1 to 10.

## Steps

1. `charter/scripts/charter_local.py`:
   - `PR_FIELDS` asks `gh pr view` for `title` and `body` too: the same read, no new command of `gh`.
   - `CHANGE_REQUEST_FILE = "change-request.md"` and `CHANGE_REQUEST_HEADING = "# Change request #{number}: {title}"`.
   - `review_folder` takes the change request and writes `change-request.md`: the heading line, then, when the text
     is not empty, an empty line and the whole text as `gh` gives it, with no change. An empty text gives the heading
     line only. A change request with no number, no title, or no text gives what it has.
   - `review_head` takes the change request and passes it to `review_folder`; `review` and the loop of `answer` pass
     the change request that they read before the review (steps 2 and 6 of `--answer`).
   - `REVIEW_BRIEF` and `SECOND_BRIEF` get one sentence each: the title and the whole text of the change request are
     in the file `/review/change-request.md`; their sentence on data names the text of the change request too.
     `placed` gives the real place with the kind `sandbox-runtime`, as for each other file.
   - `ANSWERS_TEXT` loses the words "in the place of the text of the change request"; the rest stays.
   - The docstring and the help: the review folder (step 4 of the docstring, step 3 of `--review`) names
     `change-request.md`; the paragraph on `answers.md` stays.
2. `docs/contract.md`, "The review of a local run": step 3 names `change-request.md` with its form, version 0.5.8;
   step 5 says that the brief names it and that its text is data; the paragraph on `answers.md` loses "in the place
   of the text of the change request". Where tests of earlier work items ask for the version of the manifests in a
   section, a true note with 0.5.8 goes there: the row of `models.developer`, "The reviewer of the code", "The local
   run" (the numbers of the checks), "The answers of a local run", and "The isolation of a local run".
3. `docs/product.md`: one sentence in the paragraph of the review of a local run: the reviewer reads the title and
   the text of the change request, as data.
4. Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: 0.5.8.
5. `tests/product.py`: a new scenario "the reviewer of a local run reads the change request", after "the second try
   of the reviewer of a local run", with the fake `gh` of the scenario "a local run" giving a title and a text of the
   change request, and the fake `docker` copying the review folder.

## Files

`charter/scripts/charter_local.py`, `docs/contract.md`, `docs/product.md`, `charter/.claude-plugin/plugin.json`,
`charter-practices/.claude-plugin/plugin.json`, `tests/test_reviewer_of_a_local_run_reads_the_change_request.py`,
`tests/product.py`, `plans/work-item-284.md`.

## Tests

`tests/test_reviewer_of_a_local_run_reads_the_change_request.py`, a new file, with the fake `gh` and `docker` of
`tests/test_local_review.py` (the fake `gh` gives a title and a text of the change request, and the fake `docker`
copies the review folder of each reviewer). Classes: `Review` (checks 1 and 2), `Brief` (checks 3 and 4), `Answer`
(check 5, with the setup of `tests/test_local_answer.py`), `Texts` (check 6). The product test gets its new scenario
(check 9). The existing tests must still pass (check 7), and the quality commands of the contract (check 8).
