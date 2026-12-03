# Intent: a release has its test and its evidence

Work item: #150. Approval: the leader decided the smallest form of this work item on 2026-12-02, the place of
the record on 2026-12-03, and the write access of one job on 2026-12-03. The change request that adds this
file is merged under her rule for the change requests of this milestone.

## Goal

When the last work item of a started milestone is merged, the factory tests the main branch and writes one
record: the work items of the release, and the result of each test. The record is on a draft release page of
the code host. The release tag stays an action of the leader: she publishes the draft.

## In scope

- The smallest form that the leader decided: the record holds the work items of the release, from the scope
  of the release, and the result of the tests on the main branch. A script writes it, with no model.
- The test: when no work item of the milestone is open, the workflow `milestone` calls the workflow `tests`
  of the repo for the main branch: the quality checks and the product test of the contract.
- The record: the mark of the milestone, whether the release is ready, the line of each work item with the
  count line, the commit of the tests, and the result of each job.
- A failed test: the release is not ready, and the record names the job that did not pass.
- The place: a draft release page. A new draft gets the title of the milestone as its name and that title in
  the form of a tag. A draft that exists gets the record of today and keeps its name and its tag. A published
  release is not changed.
- A milestone with an open work item gets no record, and so does a milestone that the workflow never started.
- The test and the record run only for a run of the main branch: a start by hand from another branch gives
  none, because its commit is no commit of the main branch.
- One job holds the write access to the contents of the repo that the code host needs for a release page. It
  starts no agent and no workflow, and it runs no file of the product. No other job of the workflow holds
  that access.
- `docs/contract.md`, `docs/product.md`, and the decision E25 in `docs/decisions.md` say the rules. Both
  manifests name the version 0.3.47.
- A person made this change: the boundary closes the scripts and the workflows to a run with no person.

## Out of scope

- A release tag by the factory, and the publishing of a release.
- The tester as a role with its own instructions and its own list of tools. The leader decides it after the
  first record.
- The deploy and the environments.
- Release notes in the words of a person. The record holds the titles of the work items.
- The fetch of Charter by its commit in a repo that fetches Charter by its tag: the open part of #151.
- A record for a milestone that was started before the version 0.3.46 and has no block of the scope.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The record holds the mark of the milestone, the line of each work item with the count line, the commit of
   the tests, and the result of each job. The release is ready when each job passed. With a job that did not
   pass, the record names it, and the release is not ready. With no result, the release is not ready.
   test: `tests/test_record_of_a_release.py::Record.test_the_text_of_the_record`
2. The results are the jobs of the run that the job of the tests called, each by its name.
   test: `tests/test_record_of_a_release.py::Record.test_the_results_of_the_jobs_of_the_test`
3. With no release of the milestone, the command makes a draft with the title of the milestone as its name
   and in the form of a tag. A draft with the mark gets the record and keeps its name and its tag. A
   published release with the mark is not changed.
   test: `tests/test_record_of_a_release.py::Page.test_the_draft_release_page`
4. A milestone with an open work item gets no record, and so does one whose description holds no block of
   the scope. For a complete started milestone, the command prints the record, writes nothing without
   `--write`, and makes the draft with it.
   test: `tests/test_record_of_a_release.py::Command.test_the_command_writes_only_for_a_complete_started_milestone`
5. In the workflow `milestone` and in its template, the job `test` calls the workflow `tests` only for a
   complete milestone, with the read of the contents. The job `record` runs after it, also after a failed
   test, holds the write of the contents and three reads, starts no agent and no workflow, and runs the
   command. No other place of the workflow holds the write of the contents. The workflow `tests` can be called.
   test: `tests/test_record_of_a_release.py::Workflow.test_the_two_jobs_of_a_release`
   The step that writes the scope gives the output `complete`, and fails when the script fails. A run of
   another branch than the main branch starts no test and no record.
   test: `tests/test_record_of_a_release.py::Workflow.test_the_step_of_the_scope_gives_the_output_and_fails_with_the_script`
6. The documents say the rules, the decisions hold the row E25, and both manifests name one version, 0.3.47
   or later.
   test: `tests/test_record_of_a_release.py::Texts.test_the_documents_and_the_version`

## Manual checks

1. The leader reads the draft release page of the first milestone that ends on this version: it holds each
   work item of the milestone and the result of each job, and no tag exists before she publishes it. It is
   not automatic: no test of this repo asks the code host, and the call of a workflow, the names of its jobs
   in a run, and a draft release are facts of the code host.
