# Decision record

Decisions for Charter, with their reasons. What Charter is and why: see
[product.md](product.md).

- **Accepted**: decided by the product owner.
- **Proposed**: written down, not yet confirmed.
- **Open**: not decided.

A decision changes only through a reviewed change to this file.

## A. Direction

| ID | Decision | Reason | Date |
|---|---|---|---|
| A1 | Charter serves the engineering leader. It works for one leader with agents and for an organization of 20 to 50 people in several teams, with any technology stack. | Tools for one engineer do not answer the questions of the leader. | 2026-09-28 |
| A2 | Skills are light. The organization model is part of the core. | The first iteration had heavy skills, and the organization could not lock a rule. | 2026-09-28 |
| A3 | Claude Code first. The contract stays in open formats. | Full use of one runtime, without loss of portability for the rules. | 2026-09-28 |
| A4 | Built-in first, then install, then build. New parts come from practical work, one at a time. | No reinvention, and no cost without evidence of need. | 2026-09-28 |
| A5 | Charter is a public product. | Adoption by other organizations is a goal. | 2026-09-28 |
| A6 | Out of scope: how to build or evaluate an agent inside a product. | A different subject with a different user. | 2026-09-28 |
| A7 | Two plugins in one marketplace: `charter`, which depends on nothing, and `charter-practices`, which depends on `charter`. | An adopter with other practice skills can take the control layer alone. | 2026-09-28 |
| A8 | Charter follows its own contract. The Charter repository gets no special machinery. | First user and first test; protection against effort on the plugin itself. | 2026-09-29 |
| A9 | No method framework at the start. A team that uses one binds it in the lifecycle map. | Follows from A4 and C3. | 2026-09-29 |

## B. Model

| ID | Decision | Reason | Date |
|---|---|---|---|
| B1 | Four owners of rules: organization, team, repository, person. A person is free in the method, not in the gates. The contract says if personal skills are permitted. | An engineer needs an own way of work; the gate checks the result. | 2026-09-28 |
| B2 | Three types of actor: a person, a person with an agent, an agent alone. An agent is an actor, not an owner of rules. | The owner of a rule and the doer of the work are different questions. | 2026-09-28 |
| B3 | An agent that works alone holds a grant: identity, boundary, decision rights by risk tier, named human owner. | Accountability stays with a person. | 2026-09-28 |
| B4 | The contract names roles. One person can hold more than one role. There is no special mode for a team of one. | The size of the organization changes who holds a role, not the rules. | 2026-09-29 |
| B5 | The writer does not review its own work. An agent has its own identity. | Agents praise their own work. Most code hosts do not let an author approve the own change. | 2026-09-29 |
| B6 | A small organization can be simulated: agents hold team roles, and a reference organization proves that the contract and the overrides work. | The organization model must be tested before real teams exist. | 2026-09-28 |
| B7 | The contract holds a minimum table of roles and rights from the first iteration: what a leader, a team lead, an engineer, and an agent can do. Detail comes later. | The gates must know who can approve. | 2026-09-29 |

## C. Control

| ID | Decision | Reason | Date |
|---|---|---|---|
| C1 | A person always decides: direction and scope, a change to the contract, a production release. | Ownership and control stay with a person. | 2026-09-28 |
| C2 | Merge: risk tiers from the start. A person approves the high tier. | Approval of every merge is a bottleneck. Both official sources accept risk-based approval. | 2026-09-28 |
| C3 | A gate checks the result. It checks the process only where the organization locked a process rule. | The official sources differ on result against process; this is the choice. | 2026-09-28 |
| C4 | Three types of drift are controlled: the agent skips the process, the agent does more than the task, and erosion with time. | | 2026-09-28 |
| C5 | Three limits return control to a person: the loop for the acceptance checks, the loop between writer and reviewer, repeated refusals by the boundary. Each is a contract value; the default is 3. | Official guidance asks for stopping conditions and gives no fixed number. | 2026-09-29 |
| C6 | A stop switch: one setting stops all agents. | A simple way to stop. | 2026-09-29 |
| C7 | The contract files, the gate scripts, the approved acceptance checks, and the eval cases are protected. A change to them needs a person. Gates run from the main branch. | A change must not be able to change its own gate. | 2026-09-29 |
| C8 | Each contract section names its owner as a role. The code owners file of the code host is written from the roles. | Use the enforcement that the code host has. | 2026-09-29 |
| C9 | The evidence record holds, for each change: the gate verdicts, the dropped findings with reasons, false failures of a gate, eval results, and cost. | The leader audits by sample, not by approval of every step. | 2026-09-29 |
| C10 | Additions to C2: a shadow period for a new agent reviewer; a log of each approval with reasons; a risk-weighted sample for a person; automatic return of a tier to human approval after an escaped defect. | The first three come from official guidance. The fourth withdraws a grant after a failure. | 2026-09-29 |
| C11 | A reading that an agent drafts for a person (a manual check whose result is a judgment on evidence, such as the error analysis of an eval round) reaches the person after a review by an agent that is not the author, as a list of disagreements with the evidence on each side; the person decides the disagreements and confirms the rest in one word. | B5: agents praise their own work. C2: approval of every item by a person is the bottleneck. C10: the person decides on a sample, and the disagreements are that sample. | 2026-11-03 |
| C12 | The verdict merges a change request of a tier whose approver is `agent` when each of these holds: the verdict is ready; the approver of the tier is `agent`, and so is the approver of the tier of the changed paths; `review.code_blocks` is true; the facts name the head commit; the reviewer of the code accepts the reason of each finding that an agent of a run dropped (E23); a change request of a run links the open issue of its branch; no test that exists is removed, and the reviewer of the code accepts the change of each test that is renamed or loses a line (E20, E23); no file under `intents/` changed other than the intent of a planned run, because a person approves an intent; for the intent of a planned run, which the run added and whose head commit is the commit of the run, the newest report of the intent reviewer is below the threshold and names the head commit; for a change of code, the newest report of the code review is closed on the head commit and names no changed file that the reviewer did not read; and, for a change of a file under `plans/`, the newest report of the intent reviewer is below the threshold and names the head commit; and, for the change request of a run, the factory cannot start the answer on the small points now (E23). Else a person merges. Three settings of a person turn the merge on: the approver `agent` in a tier, the flag `review.code_blocks`, and the secret `CHARTER_MERGE_TOKEN`. | Autonomy is a grant by risk tier (B3, C10). Each condition is a fact that a script reads. The author never merges, because the verdict runs from the main branch. | 2026-11-20 |
| C13 | The plan of a milestone is the milestone of the tracker. The title of an issue is its "done" line: one sentence that says what a user can do when the work item is finished. One start of the workflow `milestone` by the leader approves the titles and starts the work items, one at a time. No file holds the plan. | A file holds each work item in a second place, and the two places drift. The start is the approval: one action, not two. | 2026-11-29 |

## D. Lifecycle

| ID | Decision | Reason | Date |
|---|---|---|---|
| D1 | A repository declares its tracker, code host, and CI in the contract. | Independence of tools. | 2026-09-28 |
| D2 | The lifecycle map binds each phase to what does the work. | A team can replace a skill; the gate stays. | 2026-09-28 |
| D3 | Tracker skill (light): plan from one product document and write decisions back; milestone, epic, work item; look for existing items first. | No ready-made skill creates the tracker structure. | 2026-09-28 |
| D4 | A work item states: goal, in scope, out of scope, acceptance checks. | The test is planned at the planning phase. | 2026-09-28 |
| D5 | A person approves the acceptance checks before the code starts. The agent works until they pass, up to a limit. The agent cannot change an approved check alone. | Agreement on "done" before code; a check that the agent can run closes the loop. | 2026-09-28 |
| D6 | The link from a change to its work item is a gate. | | 2026-09-28 |
| D7 | Review uses the built-in code review and security review. Charter has no review skill. The repository instructions add two lines: broken contracts between parts, and documents made stale by the change. | The built-in review covers the rest. | 2026-09-28 |
| D8 | The risk tier sets the depth of the review. | It is a decision right, so it belongs in the contract. | 2026-09-28 |
| D9 | Findings: one that affects correctness or an acceptance check is corrected. One that is out of scope or a preference is recorded, not corrected. Disagreement, or a reached limit, goes to a person. | To correct every finding causes over-engineering. | 2026-09-28 |
| D10 | Quality checks run before the push. The contract names them. | | 2026-09-29 |
| D11 | Documents gate, two parts: a script (named code paths changed, so the related document changes, or a reason is recorded) and the review. | A script cannot fully know if a document is stale. | 2026-09-29 |
| D12 | The change request needs no skill; the runtime does it. No change goes directly to the main branch. | The model knows this work. | 2026-09-29 |
| D13 | One merge-readiness script gives one verdict after all other checks: required checks passed; no open finding on correctness; the approval of the risk tier is there; the work item is linked; the documents gate passed. | Green CI alone is not sufficient. | 2026-09-29 |
| D14 | No merge around a failed check. An override needs a person with that right, and is recorded. | | 2026-09-29 |
| D15 | A setup step creates the contract and the first documents in a repository. Later. | The contract format must exist first. | 2026-09-28 |
| D16 | The lifecycle map names each built-in ability of the runtime that Charter uses. | Nothing is used in silence; an upgrade of the runtime shows what to check. | 2026-09-29 |
| D17 | The repository instructions are written from the contract and carry lines from all owners. They are advice; the gates enforce. | The file is the location where the agent reads the rules, not the owner of the rules. | 2026-09-29 |
| D18 | The plan of the intent `intents/<part>.md` is the file `plans/<part>.md`. | The path patterns of a tier have no exclusion, so a file under `intents/` cannot leave the high tier; a folder of its own needs no special rule. The plan is the words of the author, and it is no rule: the intent holds the acceptance checks and stays in the high tier. | 2026-11-20 |
| D19 | Charter enforces that a product tests itself as a whole: a contract with code names its product test in `checks.product`, or the reason for none in `checks.no_product_reason`, and each change request carries the result of the job `product`. Charter writes no product test. | A repo passes each gate with unit tests alone, and a review reads the change but does not show that the product works. Official: a run of the app catches what tests and typechecks miss, and an agent that can check its own work does better (Anthropic, Claude Code best practices); the app starts for each change (OpenAI, Harness engineering). Community: scenarios kept outside the repo, so that the author agent does not see them (StrongDM); they stay out of scope, a decision of the leader later. | 2026-11-20 |

## E. Agent boundary

| ID | Decision | Reason | Date |
|---|---|---|---|
| E1 | The boundary is a section of the contract. The organization sets the minimum and locks it. | | 2026-09-29 |
| E2 | Three layers, in this order: sandbox, permission rules, a script that reads the command. | A rule on command text is not a security boundary; the sandbox does not depend on the text. | 2026-09-29 |
| E3 | The sandbox is mandatory for an agent that works alone, and optional for a person with an agent. | The person is the second control when present. The products of the two vendors have different defaults. | 2026-09-29 |
| E4 | Boundary tests run as a gate: decision tests (input, expected decision, with forms that try to go around a rule) and a conformance check (the repository settings contain the minimum of the organization). For a run without a person, E8 replaces the conformance check. | A rule without a test fails silently. | 2026-09-29 |
| E5 | Rules that must never fail live in the sandbox and the deny rules, not only in a script. | A script that stops or exceeds its time limit lets the action continue. | 2026-09-29 |
| E6 | In a run without a person, an action that needs a question is refused. | | 2026-09-29 |
| E7 | A run without a person holds no credential of the code host. A step that is a script pushes the branch and opens the change request, after the gate `boundary` passed. | "A run never pushes to the main branch and never merges" then needs no rule on the text of a command (E2): the agent has nothing to do it with. | 2026-11-20 |
| E8 | The settings of a run are written from the contract at the start of each run, by `charter-check boundary`. They are not a file of the repo. The workflow of the run checks that the run used them. | A file can differ from the contract, and a change request can change it. Claude Code gives settings from the command line the precedence over the files of a repo, and a sandbox that is set there ignores a file of the repo that loosens it (the pages on settings and on the sandbox). | 2026-11-20 |
| E9 | For `boundary.no_write` there are two layers. The sandbox and the deny rules stop the agent (E5). The gate `boundary` reads the result, whatever wrote it, and runs between the run and the push; a gate that fails or does not run publishes nothing. | The gate is the layer for a writer that the sandbox and the permission rules do not cover: in Claude Code the sandbox covers the shell, and the permission rules cover the file tools. On Linux the sandbox closes no file that does not exist yet. | 2026-11-20 |
| E10 | A run can write the plan of a work item, `intents/<part>.plan.md`, also under a pattern of `boundary.no_write`. Replaced by D18: the plan lives in `plans/`, outside the closed patterns. | The run is the author of the plan. The approved intent holds the acceptance checks, and it stays closed to the run. | 2026-11-20 |
| E11 | A person starts each run of an agent on an issue: the label `charter-run` on a ready issue, or a start of the workflow `run` by hand with the number of the issue. | Only a person with write access can do either on the code host, so each run has a person who asked for it. | 2026-11-20 |
| E12 | One variable of the repo, `CHARTER_RUNS`, stops the start of every run with the value `off`. The cancel of the code host stops a run that works. | One switch that a person sets without a change request, in one place (#12). | 2026-11-20 |
| E13 | A token of a person, the secret `CHARTER_RUN_TOKEN`, publishes the result of a run, in the publishing step only. The step that reads the issue gets only the answer to the question whether the secret has a value. No step after the agent runs a file that the agent wrote. | A change request that the token of the workflow opens starts no workflow on the code host. A later step holds a token, so a file of the agent must not run beside it. | 2026-11-20 |
| E14 | A reviewer in CI has a closed list of tools: `--permission-mode dontAsk`, read tools that name their folder, five shell commands that read, and a checkout that keeps no credentials. It has no command that writes to the code host: its report is its final answer, and a step of the workflow posts it. A test with a local server in the place of the model repeats the cases. | A reviewer reads text that it did not write, and it runs next to two tokens. With the bare tools `Read`, `Glob`, and `Grep` it read each file of the machine, the credentials file of git too, and `git diff --output` wrote a file at any path. A command such as `gh pr comment --body-file <path>` or `gh api --input <path>` reads a file by itself, outside the read rules, and a pattern cannot refuse each form of its flags; so the reviewer has no such command. The limit: the test runs the program that the action runs, not the action. | 2026-11-25 |
| E15 | A start of a milestone by a person is the third way to start a run, after the two of E11. The workflow `milestone` starts the workflow `run` for the next work item, and again when an issue of the milestone closes. | The person who starts the milestone asked for each of its runs, and only a person with write access can start it on the code host. | 2026-11-29 |
| E16 | For an issue that names no intent, a planner writes the intent in the run, and a different agent, the developer, builds to it, in the same change request. The planner writes one file of the folder of the run; a script puts the folder back and puts the intent at its path, `intents/work-item-<number>.md`, and the gate `boundary` passes that one file only with that content. | The engineering post of Anthropic on harness design for long tasks (official) splits the work of an agent into a planner, a generator, and an evaluator, so that the agent that builds is not the agent that wrote the target. The settings of the boundary stay as they are: no agent writes into `intents/`. One change request for the intent and the code saves a round of review for each work item; the leader approves both with one merge. | 2026-11-29 |
| E17 | The intent reviewer checks each intent against the "done" line of its work item, the title that the leader approved at the start of the milestone: question 9, severity high. A script with the token of the workflow writes the line to a file, and the review script reads that file and calls no code host. An intent with no open finding at the end of the review loop needs no read by the leader. | The leader approves the "done" lines of a milestone, not each intent; the intent is the target of the developer. The engineering post of Anthropic on harness design for long tasks (official) has the evaluator agree with the generator on what "done" means before the work and grade against it. The reviewer answers the question only with a line from code, so a workflow of an older version, the test set of the reviewer, and a use by hand work as before. | 2026-11-29 |
| E18 | After the review loops of a change request of a run close below the threshold, one more answer of an agent decides each small point of the newest reports, one time: it corrects the point when the correction is small and inside the scope of the intent, drops it with a reason, or moves it. A script puts each moved point into one issue of the milestone with a fixed title, and the start of the milestone takes that issue last. The planner does not work in this answer. | A finding below the threshold ends the loop, so without this answer it stays in a report that no one reads again. One answer for each change request, not a loop: each round of a reviewer can give new notes, and a loop on notes has no end. The agent decides what moves, because a script that copies each note fills the issue with points of form. The issue waits for the approval of the leader as each work item. | 2026-11-29 |
| E19 | A report of the reviewer of the code holds one line before the severity line, `Files not read: none` or `Files not read: <path>, <path>`, with each changed file whose diff the reviewer did not read. Code checks the form of the line and that each path is a changed file before the report is posted; a report with no line is not posted. With one file or more in the line the review stays open, no answer of an agent starts for it, and a person decides. The limit of the turns of the reviewer is 40, and 2 more for each changed file, at most 120. | A report that names no finding does not say whether the reviewer read each file, and a run on a large change can end its turns before the last file. The count of the files comes from git, not from the reviewer. The line is what the reviewer says; a check against the record of its tool calls waits for a case in use. A report of an older version has no line and blocks nothing, so a repo that did not move keeps its verdict. | 2026-11-29 |
| E20 | A label `tier:<name>` of the leader on a linked open issue gives a change request that tier when it stands before the tier of the changed paths in the order of the contract, and the approval of the milestone keeps it in a line `Tier: <name>`. The leader gives the label to a work item with a yes to one of five questions: it acts on the outside with no way back, guards security, changes stored data, controls the factory itself, or changes the architecture. The intent of a planned run gives no tier by its path, and in a tier whose approver is `agent` the verdict merges it when the newest report of the intent reviewer is below the threshold on the head commit. A change that removes or renames a test, or deletes a line of one, goes to a person. | The leader approves the "done" lines of a milestone, not each change request, so a work item with a risk that its paths do not show needs a mark of its own. A label raises a tier and never lowers one, so a person who can set a label cannot take a change request away from the leader. The intent reviewer checks the intent of a planned run against its approved "done" line (E17), so it needs no second read by the leader. Most work items add tests to a file that exists, so a rule on each changed test file would send each of them to the leader; an agent that weakens a test deletes or changes a line of it. | 2026-11-29 |
| E21 | The reviewer of the code gets the diff of each changed file outside `intents/` and `plans/` as a file of its own, with a list `index.md`, and reads each file of the list with the Read tool, the tests and the scenarios of the product test too. When its first report names changed files as not read, the workflow starts the reviewer one more time in the same round, with the same flags and the same closed list of tools, and that second read gives the whole report again. The report of the second read is posted when its final answer holds the marker, else the report of the first read. One second read at most: a report that names files again leaves the review open, and a person decides. | On two real runs the reviewer read only some of the changed files and left the tests out by its own choice, after 8 turns of 72 and 11 turns of 76, and its line `Files not read:` said so. A larger limit of turns did not help, so the reviewer needs a list that shows how many files the change holds, and a run whose one task is the files that it left out. The Read tool has no limit of a command output. A check of the line against the record of the tool calls still waits for a case in use. | 2026-11-29 |
| E22 | In the answer on the small points, a point that only a change of the intent of a planned run corrects is left: the agent writes a line `Left on the intent:`, and the script counts it after the three counts. Such a line is no dropped finding, so it gives no merge to a person. The command `brief` names the form only when the intent is the one of the planned run of the issue. A finding that the agent drops by its own judgment stays a dropped finding, and a person reads the reason before the merge (C12). | In the first planned run of an adopter with the merge by the verdict turned on, one note of the intent reviewer on the intent gave the merge to the leader: the brief told the agent to drop a point on an intent that no run can change, and C12 gives each finding that an agent dropped to a person. The two rules together sent nearly each planned run to a person. The drop of such a point is no judgment of the agent. The newest report of the intent reviewer must still be below the threshold on the head commit (E20), and the point stays in the report and in the comment of the answer. The script does not check that a point with this form is on the intent: a point of this answer is below the threshold. | 2026-12-02 |
| E23 | In a tier whose approver is `agent`, the reviewer of the code judges two things that a person read before: the change of a test that exists, and the reason of a finding that an agent of a run dropped. Its report holds one line for each test file that is renamed or loses a line, with the answer `keeps its checks`, `follows check <n>`, or `weakens a test`, and one line with the counts of the reasons that it accepts and that it does not accept. The verdict merges when the newest report on the head commit accepts each one; else a person merges, and a removed test file goes to a person in each case. An answer of an agent always gives a commit, also with no changed file, so that the reviewers read the answer. The verdict does not merge the change request of a run while the factory can still start the answer on the small points. | The first two runs of an adopter with the merge by the verdict ended ready, and the verdict merged none: each one changed a test for a behaviour that its intent changed, and one dropped a finding. Most work items change a behaviour that has a test, so the leader merged almost each change request, and asked that such a case ends at her much less often. An agent that is not the author reads each changed test already, so no second model run is needed. The answer is what the reviewer says: no script checks it against the diff, the record keeps it, and a report with no line gives the merge to a person. The small points were answered after the merge, because no condition waited for the answer. | 2026-12-03 |
| E24 | The scope of a release is the state of each work item of a started milestone: merged and by which change request, closed with no merge, started, or why it waits. One command prints it, and code decides it from the tracker. The same lines stand in one block at the end of the description of the milestone, which the last step of the workflow `milestone` writes after each decision. The block holds the plan at the start, the work items of the milestone at the first write by a start of the leader, so a work item that came later or that left shows as a change of the plan. The text of the leader outside the block stays as it is. | The leader approves a milestone and then needs one place that says what the release holds. The page of the milestone on the code host shows open and closed issues, and not whether a merge closed an issue, why a work item waits, or what changed since the approval. The description of the milestone is on that page, so no second place holds the plan. The plan at the start is recorded in the block because no other record of the tracker says which issues a milestone held on a past day. The workflow gets one permission more, the read of the change requests, so that the code host names the change request that closed an issue also in a private repo; it gets no new permission to write. | 2026-12-03 |
| E25 | The record of a release is the text of a draft release page of the code host. When no work item of a started milestone is open, the workflow `milestone` runs the tests of the repo on the main branch, and a script writes the record: the work items of the release from the scope (E24), the result of each job of the tests, and whether the release is ready. A person publishes the draft, and that makes the tag; the factory makes no tag. One job holds write access to the contents of the repo for it; that job starts no agent and runs no file of the product. The tester as a role of its own is decided after the first record. | The leader found that no public repo of the organization had a published release, and decided that each release comes from the process. A draft release page is the place where a reader of the code host looks for a release, and a draft changes nothing for a user until a person publishes it. The code host gives a release page only to a token with write access to the contents, so the access stands in one job that does nothing else, apart from the job that runs the code of the main branch. The tests of a release are the tests of a change request, called for the main branch, so the repo holds its toolchain in one place. | 2026-12-03 |

## F. Skills, evals, model upgrades

| ID | Decision | Reason | Date |
|---|---|---|---|
| F1 | A skill is added only for knowledge that the model cannot have, or after practical work shows a failure. | Official guidance: add only context that the model does not have. | 2026-09-29 |
| F2 | The core is tested with usual tests. Each skill has three eval cases, run with the built-in eval tool: pinned model, cost ceiling, graders without a model where possible. | A script is deterministic; a model is not. | 2026-09-29 |
| F3 | Evals run when a skill changes and when a model upgrade is planned. | Cost. | 2026-09-29 |
| F4 | A model upgrade is a planned procedure and a contract change: run the full suite with and without each skill; then keep, shorten, or correct; remove one item at a time. Rules and gates stay. | Each part of a harness holds an assumption about the model, and assumptions become stale. | 2026-09-29 |
| F5 | When a gate fails, examine the gate first, then the case, then the work. Record each false failure. | A new gate fails falsely more frequently than truly. | 2026-09-29 |

## G. Documents

| ID | Decision | Reason | Date |
|---|---|---|---|
| G1 | Documents serve people and agents. Living documents are kept current: the product document, the README, the architecture map, this record. | The code cannot tell the reason for a decision. | 2026-09-29 |
| G2 | Plans, specs of one change, and review findings are not updated after the merge. No document describes how the code operates in detail. | A stored document costs nothing until it is read, but a stale one misleads. | 2026-09-29 |
| G3 | The contract lists the necessary documents. Default: one architecture map. | Teams and systems differ. | 2026-09-29 |
| G4 | Diagram skill (light), ten rules: draw at a level that changes rarely; show the mechanism, not names; prefer a sentence when it is faster; one claim, with title and caption; label every arrow; short labels; one color with a meaning; draw boundaries explicitly; planned parts dashed; diagrams stay as text. | | 2026-09-29 |
| G5 | Two drawing tools for now: Mermaid for diagrams that change with the code, SVG for a small number of important diagrams. | Practice will show if SVG alone is sufficient. | 2026-09-29 |
| G6 | A choice of the architecture and its reason live in the architecture map, next to the part, in one or two sentences. A choice that must always hold becomes a check. The history is in git. No separate file holds one decision; this record of the process decisions is one file and is not affected. | With one file for each decision a fact has two homes. A rule that only a document holds does not hold: the rule of 2026-10-01 lived in an epic, and an agent wrote eight decision files while both contract checks passed. Official: the design spec holds the decisions of a work item (Anthropic, the AI-native SDLC playbook); "When documentation falls short, we promote the rule into code" (OpenAI, Harness engineering). Community: one file for each decision (Nygard, 2011); neither official source asks for it. | 2026-11-18 |

## H. Sources and cost

| ID | Decision | Reason | Date |
|---|---|---|---|
| H1 | Official guidance from Anthropic and OpenAI first. Community sources fill gaps. Where the official sources differ, the record states the difference and the choice. | | 2026-09-28 |
| H2 | Cost is measured. The cost of each change goes into the evidence record. | Token use is a real cost of an organization. | 2026-09-29 |
| H3 | Decisions live in the repository, not in session logs. | Review, history, and access for people and agents. | 2026-09-29 |

## P. Proposed

None at this time.

## O. Open

| ID | Question |
|---|---|
| O1 | The scope of the first iteration |
| O2 | The real risk tiers |
| O3 | The format of the contract file, and its checker |
| O4 | The design of the evidence record, with the cost of each change |
| O5 | Agents in team roles: the design must limit cost |
| O6 | The sandbox rule on a platform that has no sandbox |
| O7 | The rows of the table of roles and rights |

## V. To verify before build

| ID | Item |
|---|---|
| V1 | The built-in code review reads the repository instructions |
| V2 | What a script can see of the refusals of each boundary layer |
| V3 | How a Mermaid theme shows on the code hosts |
| V4 | Statements from OpenAI were read through summaries, not on the primary pages |

## Sources read on the primary page

- Anthropic, "Building effective agents", 2024-12-19
- Anthropic, "Effective context engineering for AI agents", 2025-09-29
- Anthropic, "Harness design for long-running application development", 2026-03-24
- Anthropic, postmortem on Claude Code quality, 2026-04-23
- Anthropic, "How Anthropic secures its AI-native software development lifecycle", 2026-07-21
- Anthropic, skill authoring best practices
- Claude Code documentation: best practices, extension overview, costs, skills, memory, permissions, sandboxing, plugin dependencies, plugins for organizations, plugin evals
- `anthropics/claude-code-action`, example `agent-approval-check`
