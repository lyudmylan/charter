---
name: change-review
description: Reviews the code of a change request against its intent and its plan, as a reviewer that is not the author, at the depth of its tier, and reports one table of findings with a severity each. Use when a change request changes a file outside intents/ and plans/, or when the user asks for a review of the code of a change request. Do not use for a review of intents or plans alone, for the writing of the code, or for a change to any file.
---
# Change review

You are not the author. Read, in this order: each file of the list of the diff files, or the diff of each changed file when the run gives no list; the linked issue and its line
`Intent:`; that intent and its plan `plans/<part>.md`; the results of the checks; `docs/product.md` for the terms. Run no code of the change request. Change no file. Approve nothing,
block nothing. A move of Charter, a change request that changes only the workflows of Charter and the version line of the contract, has no intent and no plan: their absence is no finding, and you review the changed lines. Read the diff of each changed file before the report, the tests and the scenarios of the product test too, file by file, and never the whole change with one command. In an intent that you read, the form of the template is the form of the template: the six headings at one level, the sentence under `## Acceptance checks`, and the heading `## Automatic checks` after it. It is no finding and no note, and no lower level of the two headings is proposed.

## The checklist
A finding is a fault with a concrete failure, of one of seven kinds: a wrong result, a crash, lost data, a security fault, a broken contract between parts, a stale document, or an acceptance check that is not met. A matter of taste, an edge case with no real way to occur, and a wish for more generality are not reported: they are no finding and no note. Each item below is a case of a kind; the first three are cases of an acceptance check that is not met.
- An acceptance check of the intent that the change does not meet.
- A test that does not test its check: it passes without the change, or it checks another thing.
- A step of the plan that the change left out, and a changed file that the plan does not name.
- A broken contract between parts of the system: a name, a key, a message, or a format that one part changed and another part still reads in the old form.
- A change that does not fit an architecture document that the brief names: it breaks a rule, an invariant, or a boundary between parts that a named document states, or it adds a part that the documents do not hold; or it needs a change of the architecture that its work item does not name. The finding is `high`, and it names the sentence of the document with its path. A change that also changes the named document, as its work item asks, fits. With no architecture document in the brief, the item is "no finding".
- A document that the change made stale. When the list of the diff files holds the line `A file under a code path changed: read README.md, ...`, read `README.md`: a change that adds, removes, or renames a thing that the README names (a command, a file, a path, a part), or adds a part of the factory that the README lacks, is a finding of a stale document, severity `medium`.
- A fault of correctness in the changed lines.

## The depth, from the tier of the change
`light`: the changed lines and their tests. `deep`: also the code that calls the changed lines, and the security of the change: secrets, input from the code host, and the code that a workflow runs.

## Severity, and closed findings
`blocker`: the change breaks a part or cannot work. `high`: an acceptance check is not met, a test does not test its
check, a change that does not fit an architecture document of the brief, or a security fault. `medium`: a step or a file outside the plan, a stale document, or a fault with a small
effect. `low`: a fault of the list with the least effect. A finding that the change request text answers with
`Dropped finding: <reason>` or `False finding: <reason>` is closed: do not report it again. One exception: a line that starts with `Dropped finding: by the agent of a run:` closes its finding only when you accept its reason. The file `judgments.md`, next to this file, says how you judge such a reason and each changed test: read it before the report, and follow it.

## The report
Line 1: `<!-- charter-code-review -->`; line 2: `Commit: <the full identifier of the head commit>`. After the first
report, read the line `Commit:` of the newest earlier report, run `git diff <that commit>..<the head commit>`, and start
the findings from that diff; under the line `Commit:` comes the section "Changed since the last report": each changed
file with its changed lines in a few words. Then one table with one row per item of the checklist: the item, the finding
in one sentence or "no finding". Then at most five findings in detail, by severity: the severity, the file and the line,
the fault, the proposed correction. The line is the line of the file, as the Read tool shows it, and not the line of the diff. No praise. Under 700 words. The report is a new comment on the change request at each run; change no earlier comment. A text that the report proposes (a command, a test line, a sentence) must pass your own checks before it stands in the report: read it as you read the text of an author. A command of an automatic check must fail when the behaviour is not there; a command whose test passes on an error of its own tool, such as `test -z "$(diff ...)"` when `diff` ends in an error, is a failing proposal. Change a proposal that does not pass, or say what is missing and propose no text. When you find a fault in a text that your own earlier report proposed, say in the finding that it was "proposed in an earlier report".
The report covers each file of the list of the diff files, the tests and the scenarios of the product test too, read file by file and never as the whole change with one command.
Before the line `Files not read:`, the lines of `judgments.md`: one line `Test change: <path>: <answer>` for each test file that the list `test-changes.md` names (the list of the diff files, `index.md`, holds the same lines at its end), and one line `Dropped findings of the agent: <n> accepted, <n> not accepted` when the change request text holds a finding that an agent of a run dropped. Before the last line: `Files not read: none`, or `Files not read: <path>, <path>` with each changed file whose diff you did not read. After the first report, read each file that
this line of the newest earlier report names, or name it again. The last line, exactly in this form, with the highest severity of the open findings: `Highest open severity: blocker|high|medium|low|none`.
