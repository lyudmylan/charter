# Intent: a change of a run that moves the checks of a removed test file into another test file merges by the verdict

Work item: #207. Approval: the leader decided on 2026-12-06 that the reviewer of the code also judges a removed
test file, and that the verdict merges only when the named file is a test file of the same change request. The
change request that adds this file is merged under her rule for the change requests of this milestone.

## Goal

A change of a run that removes a test file merges by the verdict when the checks of that file moved into a test
file of the same change request and the reviewer of the code says so. Each other removal of a test file goes to
a person, as before.

## The fault

In the first series of work items of an adopter with one start, on the version 0.3.48, the second work item
removed a source file with its test file, as its text asked. The same check moved into another test file. Both
review loops closed with no finding, and the reviewer of the code said in free text that the check is covered.
The verdict gave the merge to a person, because a removed test file went to a person in each case. The series
stopped at its second work item.

## In scope

- The list `test-changes.md` names each removed test file, so that the reviewer of the code gives it a line.
  The first line of the list and the help of the command `diffs` say so.
- The reviewer of the code has one more answer for a removed test file:
  `Test change: <path>: removed, its checks moved to <path>`.
- The verdict accepts that answer only when the newest report names the head commit, and the named path is
  another test file that the same change request adds, changes, or renames. Code checks that part.
- With that answer and no such file, the line of the merge says so. With the answer `weakens a test`, the line
  says so.
- The file `judgments.md` of the skill `change-review`, `docs/contract.md`, `docs/product.md`, and the decision
  E27 in `docs/decisions.md` say the rule. The condition C12 names E27. Both manifests name the version 0.3.49.
- The product test shows the rule in its scenario "the reviewer of the code judges".
- A person made this change: the boundary closes the scripts to a run with no person.

## Out of scope

- A removal of a test file whose checks moved to no test file, also when an acceptance check of the intent asks
  for the removal: a person merges.
- A check by a script that the checks moved in fact: the reviewer of the code reads the two files.
- More than one named file in the line. The reviewer names one file, and names the others in a sentence.
- A change of the rules for a test file that is renamed or loses a line.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. A line `Test change:` with the answer of a removed file gives the path with the answer and the path where the
   checks moved. A line with no path after the words gives nothing. The collector reads the answer from the
   newest report.
   test: `tests/test_removed_test_file.py::Lines.test_the_line_of_a_removed_test_file`
2. With a removed test file, the verdict merges when the newest report names the head commit, says that the
   checks moved, and names another test file that the change adds, changes, or renames. A person merges when
   the named file is no such file, with each other answer, with no line, and with a report on another commit.
   The named file is a test file by `checks.test_paths`. The evidence record holds the answer.
   test: `tests/test_removed_test_file.py::Merge.test_a_removed_test_file`
   test: `tests/test_removed_test_file.py::Merge.test_the_test_paths_of_the_contract`
   test: `tests/test_removed_test_file.py::Merge.test_the_record_keeps_the_answer`
3. The list `test-changes.md` holds one line for a removed test file, and none for a removed file outside the
   test paths.
   test: `tests/test_removed_test_file.py::Diffs.test_the_list_names_a_removed_test_file`
4. The file of the judgments of the skill holds the answer and says who merges with each answer, the skill
   stays within its limit of lines, the documents say the rule, the decisions hold the row E27, and both
   manifests name one version, 0.3.49 or later.
   test: `tests/test_removed_test_file.py::Texts.test_the_skill_the_documents_and_the_version`
5. The scenario "the reviewer of the code judges" of the product test: through the command `charter-gate` of
   the plugin, the verdict merges a run with a removed test file whose checks moved to a test file of the
   change, and a person merges when the change holds no such file and with another answer.
   command: `python3 tests/product.py`

## Manual checks

1. The author reads the first change request of a run of an adopter on this version that removes a test file:
   the report of the reviewer of the code holds a line `Test change:` for the removed file, and the line of the
   merge follows it. It is not automatic: which answer a reviewer gives is a fact of a model run on the code
   host, and no test of this repo starts one.
2. The leader reads the line of the reviewer and the two test files of the first such change request that the
   verdict merges. It is not automatic: whether the checks moved in fact is the judgment that this work item
   gives to an agent, and the first case shows whether the judgment holds.
