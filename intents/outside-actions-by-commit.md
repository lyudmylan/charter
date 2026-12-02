# Intent: the workflows name each outside action by its full commit

Work item: #151. Approval: a person merges the change request that adds this file.

## Goal

Each workflow that the setup step writes, and each workflow of this repo, names an outside action by its full
commit and not by a tag.

## In scope

- Each line `uses:` of the seven workflows of this repo and of the six workflow templates names the action,
  a full commit of 40 signs, and the full version in a comment: `actions/checkout@<commit> # v7.0.1`.
- The commits are the ones that the tags `v4` and `v7` of `actions/checkout` and the tag `v1` of
  `anthropics/claude-code-action` name on the day of this change: the versions 4.4.0, 7.0.1, and 1.0.292. On
  that day no workflow runs other code than before. After it, a workflow keeps this code until a person
  renews a commit.
- The files agree: one commit for one version of an action, one version for one major version of an action,
  and a workflow of this repo names the lines of its template.
- The setup step writes the lines of the templates into a repo. The update of a repo brings them to a repo
  whose workflows name a tag. In both cases the steps of the toolchain block of the repo stay as the repo
  gave them.
- `docs/contract.md` says that the written workflows name a commit and why, that the steps of the toolchain
  block are of the repo, and how a person renews a commit in the Charter repo.
- Both manifests name the version 0.3.41: the templates change after the release 0.3.40.
- A person made this change: the boundary closes the workflow files to a run with no person.

## Out of scope

- The fetch of Charter itself at the tag `charter--v<version>`, which the issue names too. It needs a change
  of the contract or of each written workflow, and a person decides which. It gets its own intent in the
  same work item, so this change request is a part of the work item and does not close it.
- The fetch of the organization source at its tag, and the install of Claude Code in the workflow `run`:
  the issue names neither.
- The steps of the toolchain block of a repo. They are of the repo, and Charter does not change them.
- One version of `actions/checkout` for all workflows. A move from the version 4 to the version 7 changes
  the code that three workflows run; this change keeps the code.
- A program that renews the commits. No renewal happened yet; the document says the steps by hand.
- The workflow files in the cases of the test set of the intent reviewer. They are copies of a repo at one
  time, and no code host runs them.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. Each line `uses:` of each workflow of this repo and of each workflow template names a full commit with the
   full version in a comment. The form refuses a tag, a branch, a short commit, and a line with no version.
   test: `tests/test_outside_actions.py::Lines.test_each_line_names_a_full_commit_and_the_version`
   test: `tests/test_outside_actions.py::Lines.test_the_form_refuses_a_tag_a_branch_and_a_short_commit`
2. The files agree on the commit of a version, and a workflow of this repo names the lines of its template.
   test: `tests/test_outside_actions.py::Lines.test_the_files_agree_on_the_commit_of_a_version`
   test: `tests/test_outside_actions.py::Lines.test_a_workflow_of_this_repo_names_the_lines_of_its_template`
3. Each workflow that the setup step writes names the lines of its template, and the step of the toolchain
   of the repo stays.
   test: `tests/test_outside_actions.py::Repo.test_the_setup_writes_the_lines`
4. The update of a repo whose workflows name a tag writes the commits, and the step of the toolchain of the
   repo stays.
   test: `tests/test_outside_actions.py::Repo.test_the_update_brings_the_lines`
5. `docs/contract.md` names the commit, the toolchain block, and the way to renew. Both manifests name one
   version, 0.3.41 or later.
   test: `tests/test_outside_actions.py::Texts.test_the_document_and_the_version`
6. The older tests of the workflows pass with the new lines.
   command: `python3 -m unittest tests.test_workflows tests.test_run tests.test_product tests.test_milestone`

## Manual checks

1. The author compares each of the three commits with the code host, with `git ls-remote` on the repo of the
   action, and writes the three lines of the answer into the change request. It is not automatic: no test of
   this repo uses the network.
