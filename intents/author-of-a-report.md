# Intent: each step of a reviewer workflow reads the author of a report

Work item: #135. Approval: a person merges the change request that adds this file.

## Goal

In a reviewer workflow, a comment counts as a report only when the account of the workflow wrote it and it
begins with the marker. Each step that reads the reports holds that rule, so a comment of another account
cannot make a run of the reviewer pass with no report.

## In scope

- The two older steps of each reviewer workflow, "Note the report before the review" and "The run fails
  when the reviewer posted no report": the expression that reads the comments reads the account too. The
  workflows `review-intents` and `review-code`, as templates and in this repo.
- A test over the four files: each expression that reads the marker of a report reads the account in the
  same expression.
- Two more cases of the test of the boundary of a reviewer, `tests/probe/reviewer_probe.py`: a refused
  flag that an expansion of the shell builds, and a refused flag with a letter in a hex form. Both must be
  refused, and no file is written.
- One sentence in `docs/contract.md`, in the section "The intent reviewer". Both manifests: 0.3.26.

## Out of scope

- The collector of the verdict: it reads the account already.
- A scenario of the product test: the product test starts no workflow of the code host, and this change
  moves no behaviour of a script.

## Acceptance checks

## Automatic checks

1. In the four workflow files, each expression that reads the marker of a report reads the account of the
   workflow too, and each file has three such expressions.
   test: `tests/test_workflows.py::ReviewerBoundary.test_each_step_reads_the_author_of_a_report`
2. With the flags of the template, a refused flag that an expansion of the shell builds and one with a
   letter in a hex form are refused, and no file is written. The workflow `reviewer-boundary` of this repo
   runs it.
   command: `python3 tests/probe/reviewer_probe.py`
3. The document says what a report is, and both manifests name the version 0.3.26 or a later one.
   test: `tests/test_workflows.py::ReviewerBoundary.test_the_document_says_what_a_report_is`

## Manual checks

4. On the change request of this work item, the two reviewers run with the changed steps, and each run
   ends with a report that names the head commit.
   who: the one who merges, before the merge, from the checks of the change request. Not automatic: the
   steps read the comments of the code host.
