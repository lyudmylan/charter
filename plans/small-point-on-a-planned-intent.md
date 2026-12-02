# Plan: a small point on the intent of a planned run does not give the merge to a person (#197)

Intent: `intents/small-point-on-a-planned-intent.md`, checks 1 to 8 and the manual check 1.
The boundary closes the scripts to a run with no person, so a person builds this here.

## Steps

1. `charter_run.py`: the form `Left on the intent:` among the lines of an answer; the count of such lines at
   the end of the line of the counts; the part of the brief for the intent of a planned run, which the function
   of the brief puts in when the intent is the planned intent of the issue.
2. `docs/contract.md`, the section "The answer on the small points" and one sentence under the review loop.
   `docs/product.md`, the row of the phase Build. `docs/decisions.md`, the row E22.
3. Both manifests: 0.3.43.
4. The older test of the brief in `tests/test_first_use.py`, which held the sentence of the drop, and the
   check 6 of its intent, which names that test. A test of this repo reads each test that an intent names.

## Files

- `charter/scripts/charter_run.py`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_small_point_on_a_planned_intent.py`
- `tests/test_first_use.py`: the test of the brief, with a new name
- `intents/points-from-the-first-use.md`: check 6 names the new test and the decision that replaced the drop
- `tests/test_milestone.py`: the count of the rows after the row E15
- `tests/product.py`: the scenario "a point left on the intent"
- `intents/small-point-on-a-planned-intent.md`, `plans/small-point-on-a-planned-intent.md`

## Tests

`tests/test_small_point_on_a_planned_intent.py`: the classes `Brief`, `Answer`, `Merge`, and `Texts`. Each test
cites the intent and the number of its check. `Brief` writes the brief with the command `brief` and reads its
fixed part. `Answer` reads the line of the counts, the text of the change request, and the comment. `Merge`
takes the text of the change request after an answer, reads its dropped findings as the facts collector does,
and gives them to the decision of the merge.

`tests/product.py`: the scenario "a point left on the intent", five steps through the commands of the plugin.

## Choices

- A form of its own, and no change of the condition of the merge. The condition "no finding that an agent of
  a run dropped" stays whole, so a drop by the judgment of the agent still reaches a person. The other way, a
  condition that reads the reason of a dropped finding, would let a text of the agent decide the merge.
- The point is not moved. The issue of the small points is built by a run, and no run changes the intent of
  another work item, so the point would come back with no end.
- The script decides whether the brief names the form, from the path of the intent and the number of the
  issue. The agent does not decide what a planned run is.
- No script checks that a point with the form is on the intent. The points are free text. A point of this
  answer is below the threshold, the comment of the answer shows each line, and the reviewer of the code reads
  the change again after the push of the answer.
- The count of the points left stands after the three counts, and only when it is above zero. Each reader
  of the line of today, a script or a person, reads the same line for an answer with no such point.
- The text of the change request holds the count and not the point. The comment of the answer holds the
  line, and the report of the reviewer holds the point.
- No change of a workflow file and no change of the repository instructions. An adopter gets the rule with
  the scripts of the version. The sentence of the repository instructions on the small points is for the
  session of an author, who can ask a person to change an intent.
- The form is valid in each answer of a run, and only the brief of the answer on the small points of a
  planned run names it. In an answer to a finding at the threshold the line changes nothing: the finding stays
  open, and the loop stays open.
