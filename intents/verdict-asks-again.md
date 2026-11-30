# Intent: the verdict asks the code host again after a server error

Work item: #137. Approval: a person merges the change request that adds this file.

## Goal

A short server error of the code host does not end the collector of the verdict at the first answer. When
each try fails, the check "verdict" says that the code host gave an error, and it does not say that the change
request is not ready.

## In scope

- The reader of the code host in `charter/scripts/charter_facts_github.py` asks again when the answer to a
  read is a server error, a status of 500 or above: three tries in all, with a pause of two seconds between
  them. The answer of a later try is the result.
- When each try fails, the message is one line. It says that the code host gave a server error, names the
  status, the address, and the count of the tries, and says that this is no verdict on the change request.
- An error of the request itself, a status of 400 to 499, is tried one time, as today. A network that is not
  reachable is tried one time, as today.
- A write, the command `record` and each write of `charter_milestone.py`, is tried one time: a second try
  could write two times.
- The workflow `verdict` and its template: the step that collects the facts keeps the message of a
  collector that could not run in the file `collect.txt`, and ends with the exit code of the collector. With
  no verdict, the step that publishes the check takes the title from the first line of that file, at most
  200 characters, and the text from the whole file. With neither file, the general text of today stays. The
  check is a failure in each of these cases.
- A human made this change: the boundary closes the workflow files to a run with no person.
- Three lines of `tests/test_product.py` and `tests/test_workflows.py` hold the layout of the flags of the
  step that collects the facts; they follow the new layout.
- `docs/contract.md` says each of these things. Both manifests: 0.3.38.

## Out of scope

- A check "verdict" that is neutral, or that starts the workflow again by itself, after a server error.
- The message of the step that finds the change request in the text of the check. That step uses the same
  reader, so its reads are asked again too.
- A second try after a network that is not reachable.
- A scenario of the product test: the product test calls no code host.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. A read that the code host answers with 503 one time, and then with a result, gives that result: two
   requests and one pause of two seconds. The same holds for 500 and for 502.
   test: `tests/test_verdict_asks_again.py::Retry.test_a_server_error_is_asked_again`
2. A read that the code host answers with 503 three times ends as "cannot run" after three requests and two
   pauses. The message is one line with the server error, the status, the count of the tries, and the
   sentence that this is no verdict on the change request. The command `collect` prints it and ends with 2.
   test: `tests/test_verdict_asks_again.py::Retry.test_each_try_fails`
3. A status of 403, 404, or 422, and a network that is not reachable, get one request and the message of
   today. A write that the code host answers with 503 gets one request and the message of today.
   test: `tests/test_verdict_asks_again.py::Retry.test_an_error_of_the_request_and_a_write_are_tried_one_time`
4. In the workflow and in its template, the step that collects the facts leaves `collect.txt` with the
   message and ends with the exit code of the collector when the collector could not run, and leaves no such
   file when it passed. The step that publishes the check, with no verdict, gives the first line of the
   message as the title and the message as the text, with the conclusion `failure`; with neither file it
   gives the general text; with a verdict it gives the verdict.
   test: `tests/test_verdict_asks_again.py::Workflow.test_the_check_publishes_the_message_of_the_collector`
5. `docs/contract.md` names the tries, the message, and the text of the check, and both manifests name the
   version 0.3.38 or a later one.
   test: `tests/test_verdict_asks_again.py::Texts.test_the_document_and_the_version`

## Manual checks

None.
