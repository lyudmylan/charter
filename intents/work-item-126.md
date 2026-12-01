# Intent: the reviewers give no finding on the form of the template of an intent

Work item: #126. Approval: the merge of the change request that carries this file and its code.

## Goal

An intent that follows the template of an intent gets no finding of a reviewer on the form of the template.

## In scope

- The choice: the skills of the two reviewers say that the form of the template is the form of the
  template and is no finding; the template keeps its headings at one level. The reasons: the script of a
  run reads the six headings at the level `##`, `FORM_HEADINGS` in `charter_run.py`, and a lower level
  for two of them would change that reader, the intents, and the adopters that follow the form of today.
- The skill `intent-review` (`charter-practices/skills/intent-review/SKILL.md`) lists, among the things
  that are no finding and no note, the form of the template: the six headings at one level, the sentence
  under `## Acceptance checks`, and the heading `## Automatic checks` after it. A change of the level of
  those headings is not proposed.
- The skill `change-review` (`charter-practices/skills/change-review/SKILL.md`) says the same for an
  intent that it reads.
- The version of the plugin `charter-practices` goes up, so that an adopter gets the new skills.
- The template `charter/templates/intent.md` is as it is: it already holds one sentence between the two
  headings. A test holds that form.
- Tests for the choice, in the form below.

## Out of scope

The intents of an adopter that follow the form of today. A change of the level of a heading of the
template, of `charter_run.py`, or of the reader of the checks. A new question in the closed list of the
intent reviewer. A change of the severity of any question. A change of a file under the closed paths of a
run with no person.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The skill `intent-review` names the form of the template as no finding, and says that no lower level
   of the two headings is proposed.
   test: `tests/test_template_form.py::Skills.test_the_intent_review_says_that_the_form_of_the_template_is_no_finding`
2. The skill `change-review` says the same.
   test: `tests/test_template_form.py::Skills.test_the_change_review_says_that_the_form_of_the_template_is_no_finding`
3. The template keeps the six headings at the level `##`, with the sentence between `## Acceptance checks`
   and `## Automatic checks`, and an intent made from it passes the form check of the run script.
   test: `tests/test_template_form.py::Template.test_the_template_keeps_its_headings_at_one_level`
4. The version of the plugin `charter-practices` is higher than before this change.
   test: `tests/test_template_form.py::Skills.test_the_version_of_the_plugin_went_up`
5. The existing tests of the template and of the points of the reviews pass.
   command: `python3 -m unittest tests.test_points_of_the_reviews`
6. The quality checks and the contract checks of this repo pass.
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`

The change touches the text of two skills and no command of `charter/bin`, so no scenario of the product
test (`python3 tests/product.py`) shows it; its tests are the ones above.

## Manual checks

None.
