# Intent: the verdict merges a run that changed a test or dropped a finding when the reviewer of the code accepts the change and the reason

Work item: #201. Approval: the leader agreed to the concept of this work item on 2026-12-03. The change request
that adds this file is merged under her rule for the change requests of this milestone.

## Goal

In a tier whose approver is `agent`, a run that changes a test that exists, or whose agent drops a finding, no
longer ends at the leader for that reason alone. The reviewer of the code, an agent that is not the author,
judges the change of each such test and the reason of each such finding. The verdict merges when it accepts
each one, and a person merges when it does not. The answer on the small points comes before the merge.

## The faults

The first two runs of an adopter with the merge by the verdict turned on ended ready, and the verdict merged
none of them.

1. Each run changed lines of a test that exists, because its intent changed a behaviour that had a test. The
   condition "no line of a test that exists is deleted" gave the merge to the leader. Most work items change a
   behaviour that has a test, so this condition gives almost each merge to the leader.
2. In one run the agent dropped a finding with a reason. The condition "no agent of a run dropped a finding"
   gave the merge to the leader. The reviewers read such a line as a closed finding, so no agent judged the
   reason.
3. No condition of the merge waits for the answer on the small points. With each other condition true, the
   verdict merges before that answer starts, and the small points stay as they are.

## In scope

- The report of the reviewer of the code holds one line `Test change: <path>: <answer>` for each test file that
  existed before the change and that loses a line or has a new name. The answer is `keeps its checks`,
  `follows check <n>`, or `weakens a test`. The last one is also a finding of the severity `high`.
- The report holds one line `Dropped findings of the agent: <n> accepted, <n> not accepted` when the text of
  the change request holds a finding that an agent of a run dropped. A finding whose reason the reviewer does
  not accept is open again.
- The rules of the two judgments stand in a file of the skill `change-review`, `judgments.md`, and the skill
  names it. The skill stays under its limit of lines.
- The command `diffs` of the review script writes the list `test-changes.md` next to the list of the diff
  files, so that the reviewer knows which files need a line. The test paths come from the repo contract at the
  base, or from the default list.
- The collector reads the lines of the newest report into two facts. The merge by the verdict counts them only
  when that report names the head commit. With an accepted change of each such test file, the condition on a
  test that exists holds. With as many accepted reasons as the text holds dropped findings of an agent, and
  none not accepted, the condition on a dropped finding holds.
- With no such line in the report, a person merges with the line of before. So does a repo whose reviewer
  runs an earlier version of the skill.
- A removed test file goes to a person, as before.
- An answer of an agent that changed no file gives a commit with no changed file. The push starts the
  reviewers on a new head commit, and they read the answer.
- For the change request of a run, the verdict does not merge while the factory can still start the answer on
  the small points. Its line says so and names no person.
- The evidence record holds the two facts.
- The briefs of an answer say that the reviewer of the code reads the reason of a dropped finding.
- `docs/contract.md`, `docs/product.md`, and the decision E23 in `docs/decisions.md` say the rules. Both
  manifests name the version 0.3.45.
- A person made this change: the boundary closes the scripts and the skills to a run with no person.

## Out of scope

- A check by a script that an answer of the reviewer is right. The answer is what the reviewer says, and the
  record keeps it for a later read.
- A test set for the two judgments. Real runs come first.
- A second reviewer, or a second model run in the same round, for the two judgments.
- The reviewer of intents. It reads a line `Dropped finding:` as a closed finding, as before.
- A check of the form of the two lines before the report is posted. A line in another form gives no fact, and a
  person merges.
- The test paths of the organization source in the list `test-changes.md`. The run of the reviewer has no
  access to that source.
- A change request of a run on which a person starts each answer (`run.answer_start`): the verdict does not
  wait for an answer that the factory does not start.
- The workflow files. An adopter gets the change with the scripts and the skill of the version.
- A change of the tier rules, of the label of the leader, or of the paths of the high tier.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The lines `Test change:` of a report give each path with one of the three answers, and the line of the
   dropped findings gives its two counts. A line after the severity line and a line with another answer give
   nothing. For a path with two answers, the one that weakens counts.
   test: `tests/test_reviewer_judges_tests_and_drops.py::Lines.test_the_lines_of_a_report`
2. The collector reads the two judgments from the newest report of the workflow account. A report with no such
   line gives no answer and no counts, and a comment of another account is no report.
   test: `tests/test_reviewer_judges_tests_and_drops.py::Collector.test_the_facts_come_from_the_newest_report`
3. With a deleted line of a test file, or a renamed test file, the verdict merges when the newest report of the
   code review names the head commit and accepts the change. With the answer that weakens, a person merges and
   the line says so. With no line for the file, and with a report on another commit, a person merges with the
   line of before. A removed test file goes to a person with each answer.
   test: `tests/test_reviewer_judges_tests_and_drops.py::Merge.test_a_changed_test`
4. With a finding that an agent of a run dropped, the verdict merges when the newest report of the code review
   names the head commit, accepts as many reasons as the text holds, and accepts each one. With a reason that
   is not accepted, and with another count, a person merges and the line says so. With no line, a person
   merges with the line of before. A dropped finding of a person needs no line.
   test: `tests/test_reviewer_judges_tests_and_drops.py::Merge.test_a_dropped_finding_of_an_agent`
5. For the change request of a run, the verdict does not merge while the factory can still start the answer on
   the small points, and the line says so. It merges after that answer ran, with a reviewer at the limit of
   rounds, when a person starts each answer, and for a change request of no run.
   test: `tests/test_reviewer_judges_tests_and_drops.py::Merge.test_the_answer_on_the_small_points_comes_first`
6. An answer with no changed path gives a commit with no changed file, which names the round.
   test: `tests/test_answer.py::Result.test_an_answer_with_no_changed_path_is_a_result`
7. The command `diffs` writes the list `test-changes.md`, with one line for each test file that existed before
   the change and that loses a line or has a new name. The field `checks.test_paths` of the contract at the
   base replaces the default list. With no such file the list says so.
   test: `tests/test_reviewer_judges_tests_and_drops.py::Diffs.test_the_list_of_the_changed_tests`
   test: `tests/test_reviewer_judges_tests_and_drops.py::Diffs.test_the_test_paths_of_the_contract`
   test: `tests/test_reviewer_judges_tests_and_drops.py::Diffs.test_no_changed_test_and_a_contract_that_cannot_be_read`
8. The evidence record holds what the reviewer said on the changed tests and on the dropped findings.
   test: `tests/test_reviewer_judges_tests_and_drops.py::Record.test_the_record_holds_the_judgments`
9. The skill names the file of the two judgments and the two lines, that file holds the three answers and the
   rule of an accepted reason, the briefs say who reads a dropped finding, the documents say the rules, the
   decisions hold the row E23, and both manifests name one version, 0.3.45 or later.
   test: `tests/test_reviewer_judges_tests_and_drops.py::Texts.test_the_skill_the_documents_and_the_version`
   The skill stays under its limit of lines.
   test: `tests/test_skills.py::ChangeReviewSkill.test_size_and_description`
10. The product test shows the merge, in its scenario "the reviewer of the code judges": through the command
    `charter-gate` of the plugin, the verdict merges a run with deleted lines of a test and a dropped finding
    when the reviewer accepts both, and a person merges when it does not.
    command: `python3 tests/product.py`

## Manual checks

1. The author reads the first change request of a run of an adopter on this version that changes a test that
   exists: the report of the reviewer of the code holds a line `Test change:` for each file of the list, and
   the line of the verdict on the merge agrees with the answers. It is not automatic: the answer of the
   reviewer comes from a model run on the code host, and no test of this repo starts one.
2. The leader reads the lines `Test change:` and the line of the dropped findings of the first three change
   requests that the verdict merged by these judgments, and says whether each answer was right. It is not
   automatic: whether a change weakens a test is a judgment, and this read is the first evidence on the
   judgment of the reviewer.
