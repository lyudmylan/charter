# Charter

Engineering discipline framework for human-agent teams: the AI-native software
development lifecycle, including the software factory, through the eyes of the engineering
leader. This version is built
for Claude Code. The contract stays in open formats, so that other agent runtimes can
read it later.

## Purpose

An engineering leader is accountable for two outcomes: the organization delivers, and
production does not break. Charter removes the human as a bottleneck, step by step,
while the human stays in control and keeps full ownership of the result. It covers the
people and agents that build the software, not an agent inside a product. It answers
three questions:

1. What must be true before a change moves forward, whoever did the work?
2. Who decides what: a leader, a team lead, an engineer, an agent?
3. How do a leader and a human team keep a true picture of the software and the rules,
   without approving every step?

## How it works

- The **contract** is a file with the rules, the owner of each rule, and the rights of
  each role. Example: "a change to payment code needs the approval of a person". The rules
  of the organization live in their own repo. A repo contract references that repo by
  address and version; it holds no copy. The checker compares the two.
- A **gate** is a check that must pass before the next step. It is a deterministic
  script that checks the result, not the method.
- An **acceptance check** states what "it works" means for one work item, in a form that
  a script can run. It is part of the [intent](../intents/) of the work item, and a person
  approves it before the work starts.
- A **risk tier** says how dangerous a change is, for example low or high. It sets the
  depth of the review and who approves.
- The **evidence record** keeps what each gate found for every change, and the cost. It describes the head commit of the change request: a late run of the verdict for an earlier commit does not write over it.
  A person examines a sample, not every step.
- **Stop rules** return control to a person: limits on loops and on repeated refusals,
  and one switch that stops all agents.

A rule belongs to the organization, a team, a repository, or a person. A lower owner can
make a rule stricter, but cannot weaken a locked rule; a locked limit is exact, because
the number of rounds before a person steps in is a policy. Only a person changes the
contract. A repository declares its issue tracker, code host, CI, and release stages, so
Charter fits any set of tools.

The level of a person is the fourth owner of a rule. It serves a repo that another person leads, with its
own rule files and its own flow, which Charter does not control. The contract of the person and the records
of the runs live in a folder of the person beside the local clone, and the repo gets no file of Charter. The
contract names the repo, its main branch, its check commands, and the instruction files of the repo that an
agent reads; it has no organization source. One folder serves one repo, and the scripts take the root of the
code apart from the folder of the contract.
A local run of an agent works in the isolation that the contract of the person names, with the clone and no file
of Charter, and with a network that reaches only the hosts of that contract. On the computer of a person, an agent
with no person present could otherwise reach the files, the logins, and the other repos of that person, so the
isolation is the boundary of a local run: the folder of the person, its home folder, and its logins stay outside,
and the token of Claude comes from the environment of the person and goes to no check. The person chooses one of two
kinds, and a contract that names none gets the sandbox runtime. The sandbox runtime of Anthropic, the kind of a new
contract, limits the files and the network of each step on the computer itself, with no image, and the end of a
step ends each process that the step left running. The tools of the repo are then the tools of that computer, so a
check can pass there and fail on the code host; the agent runs on the kernel of that computer; a tool that ignores
`TMPDIR` and writes into the temporary folder of the user is refused that write; and the package is a beta research
preview, tested at version 0.0.83 on macOS. With the sandbox runtime a check reaches no host unless the contract of
the person names hosts for checks; then a check reaches only those hosts, so its command can fetch the main branch
or ask the tracker, gets only the variables of the person that the contract names, such as a token of the code host
that can only read the repo, and can write what a fetch writes, while the settings and the hooks of the git folder
and its local branches stay closed: a change of one of them stops the run before any git command of the program. A
container tool that the person names, Docker without a name, runs each step in a fresh container of an image with the tools of the repo. Two tools
are tested: Docker, and the container tool of Apple, which needs Apple silicon, macOS 26 or later, and its service
started. The image sets the limit "no new privileges" itself and proves it, so no tool needs an option for it. A build
writes the file `image.json` into the folder of the person, and a step starts only when that file names the tool, the
image, and the recipe of this version of Charter; else the program refuses and names `charter-container build`. On the
container tool of Apple, the tests covered a run of an issue to a change request and a review on a small test repo,
and not the check command of a real repo. The image takes disk space for each repo, DNS stays open, so a process in
the container can still send data out in the names of its queries, and the engine of Docker must run as root: on a
Linux computer with Docker Engine, or on macOS with Docker Desktop.
`charter-container checks` runs only the check commands of the contract of the person, each in a step of its
isolation, with no agent, no token, no code host, and no change of a branch, so a person proves the tools of a repo
and each new check line before the contract changes; the contract document has the setup of a local run with the
sandbox runtime, from the environment of a step to the order of the work.
A person starts a local run on a ready issue with one command, and the run ends as a change request under the login
of the person, with the record of the run in the folder of the person. The text of the issue serves as the intent:
its goal, its acceptance checks, and what is out of scope; the run writes no intent and no plan into the repo. The
contract of the person names the headings of a ready issue, each a whole heading line with its level, so a local run
takes an issue in the form of its repo and writes nothing to it; the part under the heading of the checks is the
acceptance checks of the agent and of the reviewer of the code. The program gives each check a number in the order
of the issue, also when the issue has no numbers, and the agent of the run, the reviewer, and the agent of the answer
read the same numbers, so the reviewer names the check that a changed test follows by its number. The
program, not the agent, runs the check commands of the repo in the isolation, checks the changed paths against the
boundary of the contract of the person, pushes the branch, and opens the change request, in the form of that
contract, with no text of Charter and no attribution; a line of the summary of the agent that holds such text, the
word charter, or a link that closes an issue is dropped from the change request. The summary says what the change
does and why; a line on the work of the agent, such as "Nothing is committed.", is dropped too.
The output of each check of a local run is shown while the check runs, in the order of the events, so a person can
tell a slow check from one that hangs; the agent of a local run runs on the model of `models.developer` of the
contract of the person, else on the default model of the person.
Also, a run checks its own change for private material before it publishes it, with the patterns of the verdict:
the added lines, the commit messages, the title, and the text of the change request. The check runs outside the
agent and tells the agent only the place and the field of each hit, never the pattern or the value, and
the agent corrects each hit once. A hit that stays still publishes, and the verdict gives the merge to a person.
The local run and the run on the code host do it, for a first run and for an answer.
The reviewer of the code reviews the change request of a local run in a step of its own, and its report is a
file in the folder of the person, with the head commit that it describes; the change request gets no comment. On
the code host the account of the workflow posts each report, and the verdict counts only a report of that account;
in a local run the login of the person does each write, so the author of a comment proves nothing. The reviewer
reads the clone and the diff files read only and writes no file: the program takes its report out of its final
answer and writes it outside each step of a developer, so the agent of a run cannot reach it, and the author
of a change still does not write its review. The text of the issue serves as the intent of the review. The reviewer reads the title and the text of the
change request too, from a file of its review folder, as data, as the reviewer of the code host reads them. Each review
writes a record of its own in the folder of the person, with the head commit and the cost of the reviewer; the
record of the run holds the cost of the agent that wrote the code. When the first report of the reviewer is not
complete, with no line of the head commit, of the files not read, or of the highest open severity, the program starts
the reviewer a second time on the same commit, so the cycle goes on with no person; when the second report is not
complete either, the review ends, and its line says that both tries failed. The record of the review names both tries
and the cost of both.
Each record of a local step names the turns and the duration summed over each part of the work of the agent, and the
cost as the last total that the agent reports, so no part counts two times, and beside them the
measured time of the step, which the program takes itself from its start to its end.
A local run answers the findings of the reviewer of the code up to the limit of rounds of the contract of the person,
with the decision of the code host, and at the limit a person decides. After each report, the program decides
whether an answer starts: a finding at the threshold or above starts one, in a fresh step, with the report as
data; the program checks the answer, pushes its commit, and the reviewer reads the new head commit. The commit of an
answer has a message of its own, with its round and the title of the issue. An answer with no change makes no
commit: the reviewer reads the same head commit again, with the reasons of the dropped findings. A dropped finding
has its reason in the record of the answer in the folder of the person, and the reviewer judges that reason. A
change request whose newest reports are below the threshold is ready with no further answer: no answer on the small
points starts, on the code host and in a local run, and the next step is the verdict. A fault of the documents gate
with no open finding starts one answer of its own, one time for each change request, under the limit of rounds, and
its brief names the fault. At the limit, and when an answer gives a finding to a person, the program stops and
prints one line for the person. A person then starts one more answer with `--by person`, also at the limit of rounds
and after a finding for a person, with a short text for the agent, `--word`. Each answer ends with
a new summary of the whole change, and the program writes the text of the change request again from the form of the
person and that summary, after the check of private material, with the same title, so the text of the change request
of a local run follows the answers. The program writes nothing to the code host but the push and that text.
A local run tries the creation of its change request again when the code host fails, three tries in all, and uses a
change request of its branch that already exists in place of a second one; its record keeps the summary of the agent,
also when the run ends with a failed step, so a person can create the change request from the record.
A local run tests the merge of the main branch before each review, in a copy
outside the clone, with the check commands on the merged files; on a conflict or a failed check the agent gets one
turn to correct it, the program makes and pushes the merge commit, and the reviewer reads it; only a turn that does
not resolve gives the merge to a person, who then merges by hand. With the field `run.newest_main` of the contract
of a person, the checks of a run and of an answer run on a commit that holds the newest main branch: the program
merges it into the head commit before those checks and pushes that merge commit with the step.
The verdict of a local run reads the results of the checks and the reports, with the decision of the code host, and
writes the evidence record as a file in the folder of the person, also when the change request is not ready. The
program runs the check commands of the repo on the head commit, each in a fresh step, and builds the facts of the
verdict from the reports and the records of the folder of the person. The tier comes from the changed paths. When the
tier gives the merge to `agent`, the program merges the change request under the login of the person, after it took
the newest main branch in and ran the checks again; for each other tier, and for a change that is not ready, it
prints that a person merges. The verdict posts no check and no comment: the program writes nothing to the code host
but the push of that update and the merge. The template of the contract of a person gives each path to a person,
until the person sets the approver `agent` and lets the findings of the reviewer of the code block.
A person gives the local factory a list of issues with one command. The program runs them one at a time, in the given
order, each through the run, the answers, and the verdict, to the merge or to a person, and starts the next one only
then. It keeps the state of the list in a file of the folder of the person, so the same command continues the list
after a stop or a restart of the computer. One command, or one file in the folder of the person, stops it: the agent
that works ends, and no new step starts. At the end, one line for each issue says merged, waits for a person and why,
or not started.
With the flag of the lines on in the contract of the person, a local run works in a copy of the repo that the program
makes and removes: the clone of the person gets no change, a list with one line works in one copy for all its issues, a
command alone in a copy of its own, and the program that made a copy removes it at its end, also at a stop or a Ctrl-C.
A copy whose program no longer lives, after a kill or a restart of the computer, goes at the next command. Without the
flag, each command works in the clone as before. With the flag on, a list works on a number of lines at the same time,
from one common list: three lines without a value, or the number of the contract of the person or of the command. Each
line works in a copy of its own and takes the next issue of the list when it is free; the output of each step goes into
a file of its own, the screen shows one line for each event, and the stop ends the agent of each line. With the flag
on, a session adds issues to a list while it runs, with one command: a free line takes them in their order within
some seconds, and after a stop the command prints the command that continues the list with them. With the flag on,
a session names the issues that an issue of a list needs: a free line starts that issue only when each of them is
closed, merged in the list or closed on the code host, and the summary says which issue still waits for which.
With the flag on, the work of a run that did not reach the code host stays for a person: before the program removes a
copy, it keeps each branch that the code host does not hold in one file of the folder of the person, out of the reach
of the agent, and prints the one git command that brings it into a clone; the person removes the file. A copy shares
no file with the clone of the person.
With the flag on, a session reads from the program the times of each issue of a list, the measure of a list: each
step of each issue with its start, its end, its line, and its exit code, the time from its start to ready and its
wait between ready and merged, the runs of the check commands, the turns on the main branch, the starts of an agent,
and the cost. The program writes one file for each list in the folder of the person, out of the reach of the agent,
and prints the measure after the summary, so two lists give their numbers in the same form.
With the flag of the merge line on too, the lines build and one merge line merges, one change request at a time: a
build line takes an issue to the decision of the verdict with no merge, hands a ready change request to the merge
line, and takes the next issue; the merge line takes the ready change requests in the order in which they became
ready, brings the newest main branch in, runs the checks again, and merges, with no agent and no token of Claude.
A change request that meets a conflict with the moved main branch, or a check that fails on the merged commit, goes
back to a build line, and the merge line takes the next one: there an agent takes the main branch in, the reviewer
reads the new commit, the answers and the decision follow, and the change request comes back ready with no stop for a
person, two times at most; a refusal of the code host still waits for a person.
The merge line tests the change requests that are ready at the same time as one group, with one run of the check
commands: the newest main branch with each of them merged into it, in the order in which they became ready, then the
merge of each, one after the other, at its own head commit. A conflict sends that one back to a build line, and a
failed check tests each one alone; the measure counts one run of the checks for the group and names its size.
A local run does not run the check commands a second time on a commit that passed them: it keeps the result of each
run of the check commands on a commit in the folder of the person, out of the reach of the agent, and an answer that
changed nothing and the verdict use that kept result of the check commands of the head commit, with one line that says
so; a failed result is never used again, and the measure counts the kept results apart from the runs.
In the prototype mode of a local run, set in the contract of a person, a person checks an idea fast with a result that
is true: each issue names one command that shows that the idea works, the program runs it after the agent with the
check commands, and an agent that finds the task not possible says so, and the issue waits for a person. One reviewer
looks for cheating only, with five questions; only a high finding goes back to the agent, one time, and each other
finding and note goes into a list of known faults in the folder of the person, which blocks nothing. The records and
the text of the change request say that the change was made in that mode.
With one field of the contract of a person, `review.small_points = "list"`, a local run writes each finding below the
threshold and each note into one list in the folder of the person, with the number of its issue and its severity, for
a later milestone. No agent starts for them with either value of the field, and the verdict does not wait for them.
The code host reads no such field.

## Who does the work

Two types of actor: a person with an agent, and an agent that works autonomously. Every
actor has an identity, a boundary (what it can touch), and decision rights. A person has
them already; an agent must get them. Accountability always stays with a person. The
contract holds one table of roles and rights for all actors; the code host and Claude
Code enforce it. Separation of duties holds at every size: the author of a change is not
its reviewer. A larger organization changes who holds a role, not the rules.

An agent that works with no person present cannot change the contract, the instructions, an approved
intent, or the workflows, and it holds no credential of the code host. A script publishes its result
after a check of what it changed. A person starts such a run with the label `charter-run` on a ready
issue; the workflow `run` builds the work item and opens its change request. An agent also answers the
findings of the reviewers on that change request, within the limit of rounds of the contract. At that limit a
person decides, and one start by a person runs one more answer of the agent. When an answer gives a finding
to a person, the factory starts no more answers, and the verdict tells the leader at once. The agent also answers
a failed gate of the documents: it changes the necessary document, or it gives the reason in one line. The
contract says what starts an answer: the factory, or a person. When that agent drops a finding, the reviewer
of the code judges the reason before the merge: the verdict merges such a change request only when that
reviewer accepts each reason.
Each reviewer reports only a fault with a concrete failure, of seven kinds: a wrong result, a crash, lost data,
a security fault, a broken contract between parts, a stale document, or an acceptance check that is not met. A
matter of taste, an edge case with no real way to occur, and a wish for more generality are not reported, and a
reviewer writes no note. The developer corrects a finding below the threshold in the same answer when the
correction is cheap, a few lines, and lies in the files that the change touches; else it drops the finding with one
line `Dropped finding:`, whose reason names which of the two does not hold. No point goes to an issue of the small
points from an answer.

## The lifecycle map

The phases are the six of the AI-native SDLC playbook of Anthropic (2026-08-21). The map says what
Charter adds in each phase.

| Phase | Artifacts of Charter | Verification | Included in Charter |
|---|---|---|---|
| Plan | `product.md`: the direction. The [intent](../intents/) of a work item: goal, in scope, out of scope, acceptance checks. The issue tracker: milestone, epic, issue. The milestone of the tracker is the plan, and the title of each issue is its "done" line. A person writes the intent, or the planner of a run writes the intent of an issue that names none, at `intents/work-item-<number>.md`. | A person approves the intent through a change request; the intent of a planned run comes in the change request of the run, and the merge of that change request approves it with the code. A work item of a milestone that the leader started can bring its intent with its code in the same way, also when its issue names the intent: the start approved its "done" line, and the intent reviewer asks no person for it. The leader approves and starts a milestone with one action: a start of the workflow `milestone` by hand approves the title of each work item and starts the first one. The intent reviewer answers a closed list of questions on it, and only a question that does not hold is a finding. An intent with no open finding at the end of the review loop needs no read by the leader; one with an open finding goes to the leader. | Yes |
| Design | The design spec of the work item. The architecture map, kept current, with each choice and its reason at the part. The skill `architect` of the practices, which only a person starts in a session: an interview, two or three designs with their costs and a recommendation, a challenge of the chosen design by a fresh agent, the design in the epic and each work item in an issue that is ready to build, and the milestone composed with the person. | The person chooses the design; a fresh agent that did not write it challenges it. | Partly |
| Build | `plan.md`, accepted before the code; in a run of an agent with no person present, the plan comes with the code and its acceptance follows, by the review or by the merge. The change on a branch. The repository instructions. The gates, as code. The run: a ready issue with the label `charter-run` starts an agent with no person present, and the run ends as a change request. In a planned run, a planner writes the intent, and a developer builds it; the change request begins with the line `Done:` and a summary for the leader. Each agent role of the factory runs on a model that the contract can name, by default Opus for the planner and the developer and Sonnet for the two reviewers. The start of a milestone starts runs: one work item at a time, in the order of the issue numbers after the "blocked by" links, and the next one when an issue closes. A reviewer reports only a fault of the seven kinds and writes no note. In an answer, the developer corrects a finding below the threshold when the correction is cheap, a few lines, and lies in the files that the change touches, and else drops it with one line that names which of the two does not hold. A change request whose newest reports are below the threshold is ready with no further answer of the agent, and a fault of the documents gate with no open finding starts one answer of its own. A point on the intent of a planned run is left, because no later run changes that intent; it is no dropped finding. The change request shows the counts. | The plan exists before the code. The quality checks pass before the push. In a run, the gate `boundary` passes before the publishing. | Yes |
| Test | The acceptance checks, which the agent cannot change alone. Each part of the "done" line of a work item has a check that proves it: the intent reviewer asks it. The tests. The product test, named in the contract: it starts the product and tests it from the outside, and each change request carries its result. The evals of the skills, and the test set of the intent reviewer, `evals/intent-review/run.py`: real change requests with the answer that is right. | A reviewer that is not the author, also for a reading that an agent drafts for a person. An agent that is not the author reviews the code. The reviewer of the code checks each change against the architecture documents that the contract names, and a change that does not fit is a high finding. The reviewer of intents writes a report that is not complete one more time in the same run, with each fault named. A report of the reviewer of the code names each changed file that it did not read; with one such file the review stays open, and a person decides. The reviewer of the code gets the diff of each changed file as a file of its own, and it reads the files that its first report names as not read in a second read of the same round. The check "verdict": finished when the verdict is ready or not ready, and in progress while the verdict waits for a result of a check, with no mark of a failure. | Yes |
| Deploy | The evidence record. The merge by the approver of the risk tier: a person, or the verdict for a tier whose approver is `agent`. A label `tier:<name>` of the leader on the issue of a work item raises its tier, and the approval of the milestone keeps it. The verdict merges a change that removes a test file only when the reviewer of the code says that its checks moved into a test file of the same change. It merges a change that renames a test or deletes a line of one when the reviewer of the code accepts the change of each such test, and it merges a change of a run with a dropped finding when that reviewer accepts the reason of each finding that an agent of a run dropped; else a person merges. A change request whose newest reports are below the threshold is ready with no further answer. The verdict reads the added lines, the title, the text, and the commit messages of each change request against the text patterns of the organization, such as a full path of a computer or a mail address; a hit stops the merge, and a person decides. The description of the milestone holds the scope of the release: each work item with its state, merged, open, or why it waits, and each change of the plan since the start. When no work item of the milestone is open, the factory tests the main branch and writes the record of the release on a draft release page: the work items, the result of each test, and whether the release is ready. A person publishes it, and that makes the tag. Before that, the person reads the About text and the topics of the repo against the release notes and changes them when they are stale: they are settings of the code host, so a person changes them, with the word of the leader on the About text. The release stages to production. | A person decides production. | Partly |
| Maintain | A failure re-enters the cycle as an intent and ends as a check. Each model upgrade is tested. The record of each run: the evidence record of a change request that an agent run built holds its outcome, its turns, its duration, and its cost, and the comment of the run names the models that it used. | Monitoring. | Partly |

Every phase has its own verification. The issue tracker connects all phases, from the plan to
production and back.

## Principles

1. The organization owns the gates. The team owns the skills.
2. Autonomy of an agent is a grant: given by risk tier, extended by evidence, withdrawn
   after a failure.
3. Every failure becomes a check. Every model upgrade is tested.
4. Built-in first, then install, then build.
5. A skill carries only what the model cannot know. Its cost is measured.
6. Charter follows its own contract.

## Packaging

Charter ships as two plugins.

- `charter` holds the contract, the gates, the agent boundary, the stop rules, the
  evidence record, and the setup step: one command sets a repo up. A second command, `charter-update`, moves a repo that is set up to a new version of Charter. Such a move, a change of the workflows of Charter and of the version line of the contract only, is a change of the tool and no work item: it needs no intent and no plan, and its issue is in no milestone. A third command, `charter-person`, sets the factory up for a repo that Charter does not control: it writes the folder of a person beside the clone, and nothing into the repo. A fourth command, `charter-container`, starts one agent of a local run in the isolation of the contract of the person: the sandbox runtime, or a fresh container of the image that it builds from a recipe in the folder of the person, with the clone as its one mount. A fifth command, `charter-local`, starts a local run on a ready issue and ends it as a change request under the login of the person; with `--review`, it reviews that change request with the reviewer of the code in a step of its own, and writes the report into the folder of the person; with `--answer`, it answers the findings of that reviewer up to the limit of rounds of the contract of the person; with `--verdict`, it gives the verdict of that change request, writes its evidence record into the folder of the person, and merges it under the login of the person when the tier gives the merge to `agent`; with `--queue`, it takes a list of issues through these steps one at a time, and `--stop` stops that list.
- `charter-practices` holds a small number of light skills. It needs `charter`, because
  its skills read the contract.
- An organization with its own skills installs `charter` and maps its skills to the
  phases of the lifecycle.
- The lifecycle map states, for every phase, what does the work, and names each built-in
  ability of Claude Code that Charter uses.
