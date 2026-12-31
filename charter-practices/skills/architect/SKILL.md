---
name: architect
description: Designs one feature with a person, from an interview to a chosen design and to work items that are ready to build. Use when a person starts it with /architect to design a feature before its work items. Do not use in a run of an agent with no person present, for the build, or for a review of a change.
disable-model-invocation: true
---
# Architect

Only a person starts the architect, with `/architect`; a run of an agent with no person present does not use it. The
architect asks, proposes, lets a fresh agent challenge the design, and records it; the choice of the design is the
person's. Read `charter.toml` first, when the repo has one.

## Steps

1. Interview: read the code and the documents of the repo, then ask the person about each part that is not decided,
   one question at a time. Wait for each answer before the next question.
2. Options: propose two or three designs, each with its cost, and a recommendation with its reason. The person
   chooses; do not go on before the choice.
3. Challenge: start a fresh agent that did not write the design, give it the chosen design and the repo, and let it
   look for reasons against the design. The person sees what it found and decides what changes.
4. Record: the design goes into the epic. Each work item goes into an issue that is ready to build, in the issue form
   that the contract of the repo names (`issue.goal`, `issue.checks`, `issue.out_of_scope`, or their defaults), with
   its "done" line as its title and its acceptance checks. The skill `tracker` does the tracker part; follow its
   rules, do not repeat them here.
5. Milestone: compose the milestone with the person, and name the work items that change the same code, so that
   they do not run side by side.

The architect forces no file on a repo: a repo that keeps its design in the tracker and in its own documents keeps it
there.
