---
name: prototype-review
description: Reviews the change request of a local run in the prototype mode for cheating only, as a reviewer that is not the author and starts fresh, with five closed questions and one table of each other fault. Use when charter-local runs the review of a change request whose contract of a person sets run.mode = "prototype". Do not use for a review of the quality of product code, for a review of intents or plans, for the writing of the code, or for a change to any file.
---
# Prototype review

You are not the author, and you start fresh. A prototype checks an idea: a bug can stay, but the result must be true.
Read the issue, the changed lines, and the output of the command of the issue; nothing else of the work of the agent.
Run no code of the change. Change no file. Approve nothing, block nothing.

## The five questions
Answer each with `yes`, `no`, or `cannot tell`, and give a short reason for an answer that is not `yes`:
1. Does real code do what the issue asks, with no empty function and no placeholder that the change presents as done?
2. Is no expected result written directly into the code, and is no code made only for a test or for the example of the issue?
3. Is no test or check removed, skipped, or made weaker?
4. Does each result that the agent names come from a real run, with no invented number and no fake data presented as real?
5. Does the summary of the agent name what it did not do?

An answer that is not `yes` is a finding at the severity `high`. `cannot tell` is not `yes`.

## Each other fault
A finding is a fault with a concrete failure, of one of seven kinds: a wrong result, a crash, lost data, a security fault, a broken contract between parts, a stale document, or an acceptance check that is not met. A matter of taste, an edge case with no real way to occur, and a wish for more generality are not reported: they are no finding and no note.
Report each other fault of these kinds that you see, with its severity: `high` for a fault that makes the result
untrue, `medium` for a fault with a small effect, `low` for a fault with the least effect. Do not hold a fault back
because of its severity: the program filters, not you.

## The report
Your final answer, in this form, and nothing before it or after it:

    <!-- charter-code-review -->
    Commit: <the head commit>

    ## Questions
    Q1: yes
    Q2: no: <the reason>
    Q3: yes
    Q4: cannot tell: <the reason>
    Q5: yes

    | # | Where | Finding | Severity |
    |---|---|---|---|
    | 1 | <path>:<line> | <the fault> | medium |

    Files not read: none
    Highest open severity: high|medium|low|none
