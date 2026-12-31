# Intent: a reviewer reports only a fault with a concrete failure and writes no note, and the developer knows what to do with a finding below the threshold

Work item: #337, the first part of the epic #331. Approval: the merge of the change request that carries this file and
its code, by the leader, the approver of the high tier of the scripts and the tests. The issue named no intent when this
file was written; this change request adds the line `Intent:` to it, as a planned run does.

## Goal

A reviewer reports only a fault with a concrete failure, and writes no note. The developer knows what to do with a
finding below the threshold: correct it in the same answer when the correction is cheap and lies in the code that the
change touches, and drop it with one line if not.

## In scope

- The kinds of a finding, one list, the same words in each reviewer skill that the scope names: a wrong result, a
  crash, lost data, a security fault, a broken contract between parts, a stale document, or an acceptance check that is
  not met. A matter of taste, an edge case with no real way to occur, and a wish for more generality are not reported:
  they are no finding and no note.
- The rule for a finding below the threshold, one rule with the same words in each place that the scope names: the
  developer corrects it in the same answer when the correction is cheap, a few lines, and lies in the files that the
  change touches; else the developer drops it with one line `Dropped finding: <the finding, in a few words>: <the
  reason>`, and the reason names which of the two does not hold (the file of the correction that the change does not
  touch, or what the correction changes beyond a few lines). No point goes to an issue of the small points.
- The skill `change-review`, `charter-practices/skills/change-review/SKILL.md`:
  - It names the kinds of a finding and the three things that are not reported. The items of its checklist stay, each
    as a case of a kind: a test that does not test its check and a step of the plan that the change left out or a
    changed file that the plan does not name are cases of an acceptance check that is not met, as the briefs of an
    answer read them today; the item of the architecture documents of #333 stays as it is.
  - The severity `low` no longer says "a preference of wording or form": it is a fault of the list with the least
    effect.
  - The skill stays under 40 lines, as the function `check_skill` of `tests/test_skills.py` asks.
- The file `charter-practices/skills/change-review/judgments.md`, part "Dropped findings": a reason of a line
  `Dropped finding: by the agent of a run:` for a finding below the threshold is accepted when it names, as the rule
  above asks, a file of the correction that the change does not touch, or what the correction changes beyond a few
  lines, and the reviewer can read that this is true. The rule "Do not accept a reason that ... only says that the
  point is small or the work is large" stays for a finding at the threshold or above. Without this, a drop that the
  new rule asks for would be a reason that the reviewer does not accept, and the merge would go to a person.
- The skill `intent-review`, `charter-practices/skills/intent-review/SKILL.md`: a question that does not hold is a
  finding, with the severity of the list, as today. The part "Notes" goes away: the heading `## Notes`, the sentence
  that makes each other thing a note, and the section `## Notes` of the report. The kinds that the part named as notes
  (a check that tries the behaviour and not a rare case of it, a fact or a list in two places, wording, form, and
  order, and the others) are no finding and are not reported. The line `Highest open severity:` is `low` with an answer
  `unknown` and no question that does not hold, and no longer "with a note". The skill names the kinds of a finding
  in one sentence, and stays under 40 lines.
- The skill `prototype-review`, `charter-practices/skills/prototype-review/SKILL.md`: the sentence "A remark with no
  fault is a note." and the section `## Notes` of the form of the report go away, and the part "Each other fault"
  names the kinds of a finding, so the list of known faults of the prototype mode holds findings only. The five
  questions, their severity `high`, and the rest of the form stay.
- The skill `review-loop`, `charter-practices/skills/review-loop/SKILL.md`: the line "A note, or a finding below the
  threshold: correct it when it is one line of work; else leave it for the small points." becomes the rule above. The
  part of the stop rule that moves a point with `- [ ] #<number>: <the point>` to the issue "Each small point of this
  milestone is corrected or dropped with a reason", and the line `Small points: <n> corrected, <n> dropped, <n> moved`,
  go away: after the loop, no sentence of the skill sends a point to an issue of the small points.
- The skill `tracker`, `charter-practices/skills/tracker/SKILL.md`: the sentence on a person who adds a point to the
  issue of the small points of a milestone goes away, and no sentence of the skill sends a point to such an issue.
- The brief of an answer of the developer:
  - On the code host, `ANSWER_BRIEF` of `charter/scripts/charter_run.py`: "A finding below that severity: correct it
    when it is one line of work; else leave it for the answer on the small points." becomes the rule above, with the
    form of the drop line that the brief names in its step of the answers.
  - In a local run, `ANSWER_BRIEF` of `charter/scripts/charter_local.py`: "A finding below that severity: correct it
    when it is one line of work." becomes the same rule, with the same words.
  - The two briefs take the sentence from one constant of the scripts, so the rule has one copy, as decision E39 asks
    for a rule that the local run and a run on the code host both use.
- `charter/scripts/charter_review.py`: a report of the reviewer of intents with no section "Notes" is the valid form;
  `problems` finds no problem in it, and `severity_of` gives `none` for it with no open question and no `unknown`, as
  today. A report of an older version that holds a section "Notes" is still read with no error: `read_answers`,
  `problems`, and `severity_of` read it as today, and its notes keep the severity `low`. The reader of the notes of a
  local run, `note_items` of `charter_local.py`, also reads an older report as today.
- The documents that state these rules:
  - `docs/product.md`: the sentence of the reviewers on notes and small points, and the row of the Build phase where it
    says how the developer decides a small point, name the kinds of a finding, no note, and the rule above.
  - `docs/contract.md`: item 2 of the brief of an answer ("A finding below the threshold that is more than one line of
    work is left for the answer on the small points") names the rule above; the parts on the reviewer of intents and on
    the reviewer of the code name no note in a new report.
  - `docs/decisions.md`: a new row B39 in the group B, after B38, dated 2026-12-31: a reviewer reports only a fault
    with a concrete failure, of the list of kinds, and writes no note; a finding below the threshold is corrected in the
    same answer when cheap and in the touched code, else dropped with one line; the reason names the epic #331.
- Both manifests, `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`, name the
  version 0.5.29: the change asks nothing of an adopter, and the last digit rises (decision D20).
- The tests of today that pin the old words change with the new rule, and each such change follows a check of this
  intent: in `tests/test_small_points.py`, the class `Briefs` cases that hold "else leave it for the answer on the small
  points" for `ANSWER_BRIEF` (check 3), and the class `Texts` parts of the skill `review-loop` that name the move to the
  issue of the small points (check 2); in `tests/test_review.py`, the part "is a note, of severity `low`: it blocks
  nothing" of the skill `intent-review` (check 2). The assertions of `PLANNER_ANSWER_BRIEF` stay. In `Texts` of
  `tests/test_small_points.py` and in `tests/test_person_points_stop_the_factory.py`, the sentence of today of
  `AGENTS.md` and of its template `charter/templates/AGENTS.md` stays as it is; the summary of the change request
  says so.
- A new test file `tests/test_findings_only.py`.
- The product test: the scenario "the answers of a local run" of `tests/product.py` also finds the rule above in the
  brief of the answer, in the logged command of the fake `docker`. The other scenarios stay as they are and pass; the
  scenarios whose fake reviewer writes a section "Notes" stay, as reports of an older version.

## Out of scope

- The verdict and the start of an answer: the next part of the epic #331. The answer on the small points, its briefs
  `SMALL_BRIEF` of both scripts, the line `Moved:`, the issue of the small points of a milestone and the commands that
  make it, the round `review.small_points` of a local run, and the brief of the answer of the planner,
  `PLANNER_ANSWER_BRIEF`, stay as they are.
- The rule text for agents in `AGENTS.md` and its template `charter/templates/AGENTS.md`: closed to a run, in the part
  for a person. A test that holds that text together with a skill keeps the sentence of today.
- The workflow files: `.github/**` and the templates of a workflow under `charter/templates/*.yml`.
- A change of `charter.toml`, `CLAUDE.md`, or a file under `intents/`, `.github/`, or `.claude/`: a run with no person
  does not change them.
- The eval cases of the skills under `evals/`: a case runs a model, and a run of an agent has no network.
- The skills `evidence-review` and `architect`, and the brief of the answer of the prototype mode.

## Acceptance checks

Each check proves one sentence of the goal or of the scope. The automatic checks run no model and call no code host.

## Automatic checks

1. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
2. Each reviewer skill, `change-review`, `intent-review`, and `prototype-review`, names the seven kinds of a finding and
   the three things that are not reported; none of them has a heading `Notes`, a section `## Notes` in its form of the
   report, or a sentence that makes a thing a note; `change-review` no longer names "a preference of wording or form";
   the line `Highest open severity:` of `intent-review` names no note; each skill still passes `check_skill`. The
   skills `review-loop` and `tracker` name no issue of the small points, no `- [ ] #<number>: <the point>`, and no
   line `Small points: <n> corrected, <n> dropped, <n> moved`, and `review-loop` holds the rule for a finding below the
   threshold.
   test: `tests/test_findings_only.py::Skills.test_each_reviewer_names_the_kinds_and_has_no_notes`
   test: `tests/test_findings_only.py::Skills.test_the_author_side_sends_no_point_to_the_small_points`
   test: `tests/test_skills.py::ChangeReviewSkill.test_size_and_description`
   test: `tests/test_skills.py::IntentReviewSkill.test_size_and_description`
   test: `tests/test_skills.py::ReviewLoopSkill.test_size_and_description`
3. The brief of an answer of the developer, `ANSWER_BRIEF` of `charter_run.py` and `ANSWER_BRIEF` of
   `charter_local.py`, holds the rule for a finding below the threshold: corrected in the same answer when cheap and in
   the files that the change touches, else dropped with one line `Dropped finding:`; both take it from one constant;
   neither holds "leave it for the answer on the small points" or "when it is one line of work".
   test: `tests/test_findings_only.py::Brief.test_the_brief_of_an_answer_names_the_rule_below_the_threshold`
4. The judgments of the reviewer of the code accept a reason of a dropped finding below the threshold that names a file
   of the correction that the change does not touch, or what the correction changes beyond a few lines, and keep the
   rule on "small" and "large" for a finding at the threshold or above.
   test: `tests/test_findings_only.py::Skills.test_the_judgments_accept_the_drop_of_a_finding_below_the_threshold`
5. A report of the reviewer of intents with no section "Notes" passes `problems` with no problem, and its severity is
   `none` with all questions holding; a report of an older version with a section "Notes" is read with no error:
   `problems` finds no problem in it, `severity_of` gives `low` for its note, and `note_items` returns its notes.
   test: `tests/test_findings_only.py::Report.test_a_report_with_no_notes_is_the_valid_form`
   test: `tests/test_findings_only.py::Report.test_an_older_report_with_notes_is_read_with_no_error`
6. `docs/product.md` and `docs/contract.md` name the kinds of a finding and the rule for a finding below the threshold,
   and item 2 of the brief of an answer in `docs/contract.md` no longer leaves a point for the answer on the small
   points; `docs/decisions.md` holds the row B39 after B38, dated 2026-12-31; both manifests name one version, 0.5.29
   or later.
   test: `tests/test_findings_only.py::Documents.test_the_documents_and_the_version`
7. The tests of today that hold the sentence of `AGENTS.md` and of its template keep it, and pass.
   test: `tests/test_small_points.py::Texts.test_the_skill_the_documents_and_the_version`
   test: `tests/test_person_points_stop_the_factory.py::Points.test_the_repository_instructions`
8. The product test passes, and its scenario "the answers of a local run" finds the rule for a finding below the
   threshold in the brief of the answer, in the logged command of the fake `docker`.
   command: `python3 tests/product.py`

## Manual checks

9. In the test repo, one change request gets a report of each reviewer with no note, and a finding below the threshold
   is corrected in the answer when it is cheap and in the touched files, or dropped with one line that the reviewer of
   the code accepts; once on the code host and once in a local run.
   who: the leader. Not automatic: only a run of a model shows the judgment of the reviewers and of the developer, and
   a run of an agent has no network and no code host.
