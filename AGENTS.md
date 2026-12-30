# Rules for work in this repo

Read `docs/product.md` for what Charter is. The contract is `charter.toml`; it references the organization
source. Each rule below ends with the identifier of its rule in the contract.

## How a change moves

- Each change to a source file (code, config, doc) has an issue in the tracker. [change.ticket_per_change]
- Work on a branch. Open a change request that closes the issue, `Closes #N`, or that is a part of it,
  `Part of #N`, for the intent of the Plan phase. A bare `#N` in the text is a mention, not a link. The
  approver of the tier merges: a person, or the verdict for a tier whose approver is `agent`.
  [tiers.high.approver]
- The author of a change is not its reviewer. [change.author_not_reviewer]
- The contract, the schema, the scripts, the tests, the workflows, and this file are in the high risk
  tier: a deep review, and the leader approves. [tiers.high.paths]
- A person approves each change to a contract. [change.person_approves_contract]
- A run of an agent without a person does not change the files that the contract closes to it. A person
  makes such a change, in its own change request. [boundary.no_write]
- On GitHub, the workflows `tests` and `verdict` run on each change request. A red check "verdict"
  blocks the merge; its reasons are in the check and in the job log. [checks.quality]

## Before the code

The plan of a milestone is the milestone of the tracker. The title of each issue is its "done" line: one
sentence that says what a user can do when the work item is finished. The leader approves and starts a
milestone with one start of the workflow `milestone`, which starts its work items one at a time.
[tools.issue_tracker]
A work item has an intent, `intents/<part>.md`, approved through a change request; its issue names it
with one line, `Intent: intents/<part>.md`. Before the code, the plan `plans/<part>.md`: the steps, the
files to change, the tests to add, in the words of the author. The agent stops and asks the person
who holds the work item to accept it; the code starts after the acceptance. In a tier whose approver is
`agent`, the review of the plan by the intent reviewer is its acceptance. In a run of an agent with no
person present, the plan comes with the code, and its acceptance follows: the review in such a tier, or
the merge of a person. The verdict checks that the plan exists. A change request that changes only intents needs no
plan: that is the Plan phase itself. A move of Charter, a change of the workflows of Charter and of the version line
of the contract only, needs no intent and no plan; its issue is in no milestone. [build.plan_before_code]
For an issue that names no intent, the planner of a run writes the intent, and the developer builds it in
the same change request; the merge by the approver of the tier approves both. [build.plan_before_code]
A work item of a milestone that the leader started can bring its intent in the same change request as its
code, also when its issue names the intent: the start approved its "done" line, the approval comment of the
workflow `milestone` on the issue shows it, and the merge by the approver of the tier approves the intent and
the code together. [build.plan_before_code]

## Before a push

Two commands must pass: `python3 charter/scripts/charter_gate.py quality --contract charter.toml` runs the
quality checks that the contract lists, and `python3 charter/scripts/charter_check.py all charter.toml` runs the
contract checks. [checks.quality] [instructions.file] [documents.text_checked]

When a file under a declared code path changes, `docs/product.md` changes too, or the change request
has one line in this exact form: `No document change: <reason>`. [documents.code_paths]
A false failure of a gate: `False failure: <gate>: <reason>`. A finding of the intent reviewer that the
author drops: `Dropped finding: <reason>`. One that the leader marks as wrong: `False finding: <reason>`. [checks.quality]
A choice of the architecture and its reason go into `docs/decisions.md`, in a row of its group. No
separate file holds one decision; a choice that must always hold becomes a check. [documents.absent]

## Text of commits, change requests, and issues

- No private material: no file paths of a computer, no mail addresses, no tokens. [text.private_material_patterns]
- No session links, and no names of other projects of this organization. [text.session_link_patterns]
  [text.project_name_patterns]

## Review and limits

In a review, look also for broken contracts between parts of the system, and for documents that the
change made stale. [documents.necessary]
Stop and ask a person after 3 failed runs of the acceptance checks, 3 review rounds, or 3 refusals in
sequence. [limits.acceptance_loop] [limits.review_loop] [limits.refusals]
The intent reviewer answers a closed list of questions for each intent; a question that does not hold is a
finding, with the severity of the list, and each other thing is a note. A finding at the threshold
(medium) or above keeps the author-reviewer loop open; below it, or at the limit, the loop ends and a
person decides. The author side is the skill `review-loop`.
After the loop, each small point, a finding below the threshold or a note, is corrected, dropped with a
reason, or moved to the issue of the small points of the milestone, one time; in a planned run, a point that
only a change of its intent corrects is left on the intent, `Left on the intent:`.
One question checks the intent against the "done" line of its work item. An intent with no open finding at
the end of the loop needs no read by the leader. [review.threshold] [limits.review_loop]
The reviewer of the code, the workflow `review-code`, reviews each change of a file outside `intents/` and
`plans/` with the skill `change-review`, under the same loop; while the contract leaves the flag false,
its findings block nothing. [review.code_blocks]
