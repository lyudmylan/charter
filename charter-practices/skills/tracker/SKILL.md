---
name: tracker
description: Plans and records work in the issue tracker the way this organization does it, with a milestone, epics, issues, and an intent for each work item that holds its goal, its scope, and its acceptance checks. Use when the user wants to plan an iteration, create or update a milestone, an epic, or an issue, or close an epic. Do not use for a code review, for an explanation of code or scripts, or for a change to the code itself.
---
# Tracker

Read `charter.toml` first; `tools.issue_tracker` names the tracker (`gh` for `github-issues`). Issues follow the text rules of the organization
source: no private material, no names of other projects, no session links. Plan from `docs/product.md`, not from memory. Search first: update an item
on the same subject, no duplicates. Record a decision in its epic or work item, never in a new issue.

## Structure

- A milestone is a goal, with its acceptance check in the description, and it is the plan. The leader approves and starts it with the workflow
  `milestone`. When you draft a milestone, answer five questions for each work item. Does it: 1. act on the outside with no way back: send a message
  to a person, spend money, delete data, or publish; 2. guard security: secrets, the login, permissions, the boundary of a run; 3. change stored data,
  or the form of that data; 4. control the factory itself: the contract, the checks, the verdict, the hooks, the workflows; 5. change the
  architecture? For a yes, propose the label `tier:high` (or the name of the first tier of the contract) and write the question in one line on the
  issue. The start of the milestone by the leader approves it.
- An epic is what we want to do. Label `epic`. Body: "What we want", the issues as a task list, "Decisions made". The milestone "Roadmap" holds the
  epics of parts that are decided but not scheduled; their issues come when the part comes near.
- An issue is one actionable item; each change to a source file has one. Its title is its "done" line: one sentence that says what a user can do when
  the work item is finished. Body: goal, in scope, out of scope, `Intent: intents/<part>.md`.

## The intent of a work item

`intents/<part>.md`: goal, in scope, out of scope, acceptance checks. A person writes and approves an intent through a change request; for an issue that
names none, the planner of a run writes it. The work starts after the approval. In a started milestone, the intent can come with its code, also when the
issue names it. An automatic check names its test or its command. A manual check names who does it and why it is not automatic; automatic is the
default. A manual check whose result the agent drafts, a reading of evidence, carries the clause `drafted by the agent, reviewed by an agent that is not
the author, confirmed by <the role>`; the skill `evidence-review` runs that review. Each test cites the intent and the number of its check. Before the
code, the agent writes the plan `plans/<part>.md` (the steps, the files, the tests), then stops and asks the person who holds the work item to accept
it, in the conversation; the code starts after that. A work item for a run (the label `charter-run`): one change request that one run can finish,
automatic checks only, no network and no secret during the work. A change of a file that the boundary closes is its own work item, for a person.

## Changes and closing

A change request names its issue: `Closes #N`; the change request of the Plan phase, the intent alone, says `Part of #N`, which links without closing.
When a file under a code path changes and no necessary document, the change request carries one line: `No document change: <reason>`. A false failure
of a gate: `False failure: <gate>: <reason>`. An epic closes when its last issue closes, with a comment on what it delivered. A person who adds a point to the issue of the small points of a milestone adds it as a line of its text, not as a comment: a run reads the text of its issue and not the comments.
