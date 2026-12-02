# Intent: the faults that the first runs with the merge by the verdict showed are corrected

Work item: #199. Approval: a person merges the change request that adds this file.

## Goal

After the first runs of an adopter with the merge by the verdict turned on, three things are right: the evidence
record of a change request describes its head commit, a moved small point stays in an open issue, and a finding
that the planner corrected does not read as a finding that an agent dropped.

## The faults

1. A run of the verdict for an earlier commit ended after the run for the head commit. Its record took the
   place of the record of the head: the one record comment said "not ready" and another tier, while the check
   `verdict` of the head commit was a success.
2. A run built the issue of the small points of its milestone. Its answer on the small points moved one point,
   and the script wrote the point into the same issue, which the change request of the run closes.
3. The planner corrected a finding on the intent. The developer of the same answer wrote a line
   `Dropped finding:` for that finding, with the reason that the planner had corrected it. The text of the
   change request showed it as a finding that an agent dropped, which gives the merge to a person.

## In scope

- The record holds the commit of the facts under `head_commit`, `null` when the facts name none. The comment
  of the record shows the commit in a row.
- The command `record` of the facts collector writes no record whose commit is not the head commit of the
  change request. It prints the two commits and ends with success, so the step of the workflow does not fail.
  A record that names no commit, from an earlier version of the gate, is written as before.
- The command `small` of the milestone script never takes the issue of the run itself as the issue of the
  small points. It takes another open issue of the milestone with the title, or makes one.
- The brief of the developer of an answer, after an answer of the planner, says that a finding that the planner
  corrected gets no line, and no line of a dropped finding.
- `docs/contract.md` says the three rules and names the field `head_commit`. `docs/product.md` says what the
  record describes. Both manifests name the version 0.3.44.
- A person made this change: the boundary closes the scripts to a run with no person.

## Out of scope

- The check `verdict` of an earlier commit. It stands on that commit, and a merge names the head commit.
- A change of the head commit between the read of the head and the write of the record. The next run of the
  verdict for the head writes its record.
- A check by a script that a line `Dropped finding:` of the developer is on a finding that the planner
  corrected. The findings are free text; the brief is the rule.
- A way for the agent of a run to open an issue. A point that it moves goes to the issue of the small points.
- The condition of the merge on a test that exists.
- The workflow files. An adopter gets the corrections with the scripts of the version.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The record holds the commit of the facts under `head_commit`, `null` when the facts name none, and the
   comment shows the commit in a row.
   test: `tests/test_faults_with_the_merge_by_the_verdict.py::Record.test_the_record_names_its_commit`
2. The command `record` writes no record whose commit is not the head commit of the change request: it changes
   no comment, makes none, prints the two commits, and ends with success.
   test: `tests/test_faults_with_the_merge_by_the_verdict.py::Record.test_a_record_of_an_earlier_commit_is_not_written`
3. A record of the head commit is written, in the place of the record that stands or as a new comment. A
   record that names no commit is written as before.
   test: `tests/test_faults_with_the_merge_by_the_verdict.py::Record.test_a_record_of_the_head_commit_is_written`
4. When the run builds the issue of the small points, a moved point does not go into that issue: the command
   makes an issue with the title in the milestone, or takes another open one.
   test: `tests/test_faults_with_the_merge_by_the_verdict.py::Moved.test_a_moved_point_does_not_go_into_the_issue_of_the_run`
5. The brief of the developer, after an answer of the planner, says that a finding that the planner corrected
   gets no line and no line of a dropped finding. The brief with no answer of the planner does not say it.
   test: `tests/test_faults_with_the_merge_by_the_verdict.py::Brief.test_the_developer_writes_no_line_for_a_finding_that_the_planner_corrected`
6. The documents say the rules, and both manifests name one version, 0.3.44 or later.
   test: `tests/test_faults_with_the_merge_by_the_verdict.py::Texts.test_the_documents_and_the_version`
7. The product test shows the commit in the record, in its scenario "the record names its commit": through the
   command `charter-gate` of the plugin, the record that the verdict writes holds the commit of the facts.
   command: `python3 tests/product.py`

## Manual checks

1. The author reads the record comment of the next change request of an adopter on this version that got two
   pushes: the row "Commit" names the head commit. It is not automatic: no test of this repo asks the code host,
   and the order in which two runs of the verdict end is a fact of the code host.
