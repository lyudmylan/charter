# Intent: after an answer of the agent in a local run, the text of the change request says what the change is now

Work item: #317. Approval: the merge of the change request that carries this file and its code.

## Goal

After an answer of the agent in a local run, the text of the change request says what the change is now.

## In scope

- The reason, from the issue: a local run writes the text of a change request one time, at `gh pr create`, from the
  form `request.body` of the contract of the person and the summary of the agent. The reviewer of the code reads that
  text. When the reviewer finds a fault in it, or when an answer changes what the text says, the agent of the answer
  can change the code but not the text, the finding stays open, and the run stops for a person. In 13 local runs on a
  real repo a stale text was the last open point in 3 runs. The decision of the leader on 2026-12-22: yes.
- The summary of an answer. The brief of an answer to the findings (`ANSWER_BRIEF`) and the brief of the answer on the
  small points (`SMALL_BRIEF`) of `charter/scripts/charter_local.py` end with one more step: after the answer lines,
  a new summary of the whole change, after the answer (not of the answer alone), in the same form as the summary of
  the run: a few lines that say only what the change does and why, with no sentence on the work of the agent. The
  plan names how the program finds the summary in the final text of the agent, apart from the answer lines (for
  example one line `Summary:` before it), and the answer lines are read as today. The summary passes through the same
  filter as the summary of the run, `summary_of` (no line that names a tool as the author, no line of
  `NOT_IN_A_SUMMARY`, no line of `WORK_OF_THE_AGENT`). The prototype answer brief may get the same step; the plan
  says if it does.
- The new text. After an answer that gives a new summary, the program fills the form of `[request]` of the contract
  again with the function `texts` (the same function as at the creation): `request.body` with the number of the issue,
  the title of the issue, and the new summary. The title of the change request does not change, and the line that
  closes the issue, and each other part of the form, stay as the form gives them; the mark line of the prototype mode
  stays as `texts` gives it. The program writes only the text, with `gh pr edit <branch> --body <text>` (or the call
  of `gh` that the plan names), at the end of a successful answer, after its push, or after an answer with no changed
  path that gives a summary. A failed answer writes no text.
- The check of private material. Before the write, the program runs the check of private material on the title and
  the new text, by the rules of the gate `private` on the contract of the person, as `private_of` does for the text
  at the creation. A text with a hit is not written: the program prints each hit by its field, never the value, the
  answer ends with the reason for a person (the exit code of a decision of a person, 3, and a reason that the plan
  names), and the text of the change request stays as it was. A contract with no text pattern writes the text as at
  the creation.
- No new summary. An answer whose final text gives no summary (or whose summary is empty after the filter) leaves the
  text of the change request as it is, writes nothing to the code host, and prints one line that says so.
- A text that a person changed by hand on the code host: the simple rule holds, the program writes its text again;
  the plan says this and the contract document names it.
- The record. The record of each answer (`AnswerRecord`) holds one new field (the plan names it, for example
  `request_text`) that says if the text changed: one value for a text written, one for no new summary, and one for a
  text refused by the check of private material. A record of today with no such field reads as before.
- The output. The program prints one line when it writes the text, with the address of the change request.
- The reviewer of the code reads the new text in the next review, as today, through `gh pr view` and the file of the
  change request of the review folder; that read does not change.
- The documents: `docs/contract.md`, in "The answers of a local run", names the summary of an answer, the new text
  from the form and the summary, the title that stays, the check of private material before the write, the line of no
  new summary, the field of the record, the rule for a text changed by hand, and that the write of the text is the one
  write to the code host of an answer beside the push, with the new version; `docs/product.md` says in one sentence
  that the text of the change request of a local run follows the answers.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  same version after 0.5.22.
- A new test file `tests/test_text_of_the_change_request_after_an_answer.py`, with the stand-in tools of
  `tests/test_local_answer.py` (fake `gh`, fake `docker`, a stand-in agent and a stand-in reviewer); and a new
  scenario of the product test `tests/product.py`, "the text of the change request after an answer of a local run".
- The existing checks that an answer writes nothing to the code host but the push (for example in
  `tests/test_local_answer.py` and the step "the answers of a local run, no write to the code host but the push" of
  `tests/product.py`) change to allow the one call that writes the text, and still refuse each other write (a comment,
  an edit of the title, a new change request, a call of `gh api` that writes). The change request names each such test
  with one line.

## Out of scope

- A change of the title of a change request.
- The run on the code host: `charter/scripts/charter_run.py`, `charter/scripts/charter_gate.py` and its decisions,
  and the workflows do not change.
- A change of the text of the change request by the step of the merge, the verdict, or the review.
- A change of what the answer lines are, or of how the program reads them.
- A change of the contract `charter.toml`, of `AGENTS.md`, of a workflow under `.github/`, or of an intent file. A run
  does not change one.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The tests use stand-in tools: no model, no network, and no
code host.

## Automatic checks

1. An answer of a local run whose stand-in agent ends with answer lines and a new summary writes the text of the
   change request again, with one call of the fake `gh` that changes only the text: the text is the form
   `request.body` of the contract filled with the number of the issue, the title of the issue, and the new summary;
   the line that closes the issue stays; the title is not part of the call; the answer lines are read as today.
   test: `tests/test_text_of_the_change_request_after_an_answer.py::Text.test_an_answer_writes_the_text_from_the_form_and_the_new_summary`
2. The answer on the small points writes the text again in the same way, and the brief of an answer and the brief of
   the small points each ask for the summary of the whole change.
   test: `tests/test_text_of_the_change_request_after_an_answer.py::Text.test_the_answer_on_the_small_points_writes_the_text_too`
3. A summary line that names a tool as the author, holds text of Charter or a line that closes an issue, or speaks of
   the work of the agent does not reach the text, as at the creation.
   test: `tests/test_text_of_the_change_request_after_an_answer.py::Text.test_the_summary_passes_the_filter_of_the_run`
4. An answer whose final text gives no summary writes nothing to the code host, prints the one line that says so, and
   its record says that the text did not change.
   test: `tests/test_text_of_the_change_request_after_an_answer.py::NoSummary.test_no_new_summary_leaves_the_text`
5. With a contract of the person whose patterns of private material match a line of the new summary, the text is not
   written, the output names the hit by its field and not its value, the answer ends with the exit code 3 and the
   reason for a person, and the record says that the text was refused.
   test: `tests/test_text_of_the_change_request_after_an_answer.py::Private.test_a_text_with_private_material_is_not_written`
6. The record of an answer that wrote the text says so; a failed answer writes no text; a record of today with no such
   field reads as before.
   test: `tests/test_text_of_the_change_request_after_an_answer.py::Record.test_the_record_says_if_the_text_changed`
7. Both manifests name the same version after 0.5.22; `docs/contract.md` names the new text after an answer, the check
   of private material, the field of the record, the rule for a text changed by hand, and that version;
   `docs/product.md` names that the text follows the answers.
   test: `tests/test_text_of_the_change_request_after_an_answer.py::Texts.test_the_version_and_the_documents`
8. The existing tests still pass. A test whose expected result changes (a check that an answer makes no `gh pr edit`,
   a check of a version that names 0.5.22 alone) is named in the change request with one line.
   command: `python3 tests/suite.py`
9. The quality checks and the contract checks of this repo pass; `docs/product.md` holds no text of the text-checked
   patterns.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
10. The product test passes. Its new scenario "the text of the change request after an answer of a local run" shows
    the change: with the clone, the bare origin, and the folder of the scenario "a local run", its fake `gh` and fake
    `docker` on the path, a run of an issue, a review with an open finding, and `charter-local --answer` whose
    stand-in agent ends with a corrected finding and a new summary, the fake `gh` gets one call that writes the text
    of the change request with the new summary and the line that closes the issue, and no call that changes the
    title; the record of the answer says that the text changed; the clone stays on `main` with no change. The
    scenarios "a local run" and "the answers of a local run" still pass, the latter with the write of the text as the
    one write to the code host beside the push.
    command: `python3 tests/product.py`

## Manual checks

11. On a test repo of a person, one local run of an issue whose review finds a fault in the text of the change
    request: after `charter-local --answer`, the text of the change request on the code host says what the change is
    now, the title is the same, the issue is still closed by the change request at the merge, and the next review does
    not find the text stale. who: the leader, on a computer with the isolation of the contract of the person. Not
    automatic: the check needs a real code host, a network, a model, and the sandbox runtime or a container engine,
    which a run of an agent does not have.
