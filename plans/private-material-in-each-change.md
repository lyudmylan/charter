# Plan: the verdict reads the added text of each change request for private material (#231)

Intent: `intents/private-material-in-each-change.md`, checks 1 to 17 and the manual check 1.
The boundary closes the scripts and the tests to a run with no person, so a person builds this here.

## Steps

1. `charter/scripts/charter_check.py`: the function `checked_patterns` holds the rules of the three fields once: the
   case of each field, no empty pattern, and no pattern that is the name of the repo. `holds_pattern` checks one line,
   and `fields_hit` gives the fields that one line holds. `pattern_hits`, and so the commands `text` and `all`, read
   the same function. For `text.private_material_patterns`, `holds_pattern` takes the match rule: a place is no hit
   only when a sign of a search stands next to it, at each place of the pattern in the line.
2. `charter/scripts/charter_facts_github.py`: `patch_lines` numbers the added lines of one patch. `added_text` builds
   the fact from the files, the change request, and the commits. `collect` reads the commits of the change request,
   or the commits of the comparison for an older commit, with the count of the commits that the code host names, and
   `build_facts` writes `added_text` when it gets them. A file with no patch and no changed line is empty.
3. `charter/scripts/charter_gate.py`: the fact `added_text` and its form in `load_facts`; `private_hits`,
   `private_closed`, and `gate_private`; the gate in `gate_verdict` after the plan gate; the command `private`; in
   `merge_decision`, four last conditions: no fact, files not read, commits not read, and hits that a line
   `False failure: private` closes. `build_record` does not change: it copies no fact of the added text.
4. `docs/contract.md`: the command, the row of the gate, the gate in the row `verdict`, the part "The gate of private
   material", and one item in "The merge by the verdict". `docs/product.md`: one sentence in the row Deploy.
   `docs/decisions.md`: the row E33.
5. Both manifests: 0.3.61.
6. `tests/product.py`: the scenario "the gate of private material", after "a move of Charter". The facts of the
   scenarios hold an empty `added_text`, as the collector of this version writes it.

## Files

- `charter/scripts/charter_check.py`, `charter/scripts/charter_facts_github.py`, `charter/scripts/charter_gate.py`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `tests/test_private_material_in_each_change.py`, `tests/product.py`, `tests/test_milestone.py`,
  `tests/test_charter_gate.py`, `tests/test_answer.py`, `tests/test_merge_by_tier.py`, `tests/test_product.py`,
  `tests/test_small_point_on_a_planned_intent.py`, `tests/test_unread_files.py`, `tests/test_verdict_waits.py`
- `intents/private-material-in-each-change.md`, `plans/private-material-in-each-change.md`

## Tests

`tests/test_private_material_in_each_change.py`: the classes `Patch`, `Collector`, `Gate`, `MatchRule`, `EmptyFiles`,
`Commits`, and `Texts`. `MatchRule` reads an organization file with other patterns of private material, each built
from its parts. Each test cites
the intent and the number of its check. The collector reads a stand-in of the code host, the class `FakeHost` of
`tests/test_charter_facts_github.py`. The gate and the verdict run on the sample contracts, with the approver `agent`
for the low tier, as in `tests/test_merge_by_tier.py`. Each sample value is built from its parts when the test runs,
so no file of the repo holds it, and the gate does not hit its own tests.

`tests/product.py`: three steps, "the gate of private material, a hit", "the gate of private material, a false failure
of the leader", and "the gate of private material, no hit", with the command `charter-gate private` on the contract of
the repo of the setup.

Older tests that pin a changed text. No assertion becomes weaker:

- `tests/test_charter_gate.py`: `test_json_verdict` pins the list of the gates of the verdict; it now holds `private`
  after `link` and `documents`. Check 3 asks for the gate in the verdict. The facts `FACTS_READY` hold an empty
  `added_text`, the new constant `NO_ADDED_TEXT`, as the collector of this version writes it.
- `tests/test_answer.py`, `tests/test_merge_by_tier.py`, `tests/test_product.py`,
  `tests/test_small_point_on_a_planned_intent.py`, `tests/test_unread_files.py`, `tests/test_verdict_waits.py`: their
  facts of a change request that the verdict merges hold `NO_ADDED_TEXT`. Check 9 asks for it: with no fact of the
  added text, a person merges in a tier whose approver is `agent`. Each assertion stays as it was.
- `tests/test_milestone.py`: the window of the last rows of group E goes from 18 to 19, for the row E33. Check 13
  asks for it.

## Choices

- One function of the checker holds the rules of the patterns, so the gate and the command `text` cannot drift apart.
- The gate names a hit in the title, the text, or a commit message once for each field, with no line number: the place
  is enough to find it, and a line number of the text of a change request changes with each edit.
- The existing line `False failure: <gate>: <reason>` closed no gate before: the collector copied it into the facts
  and the record only. Any writer of the text of the change request can write it, also the script of a run, which
  copies the text of the agent. So the line closes the hits of this gate, and a person merges such a change request in
  each tier. In a tier whose approver is a person, nothing changes.
- The conditions of the gate in `merge_decision` come last, after each earlier condition, so each earlier reason of a
  person merge stays the first one named.
- A file with no patch: the code host gives no patch for a large file, and it counts as not read. A file with no patch
  and no added and no deleted line holds no new text: a renamed file, an empty new file, or a change of the mode only.
  It is no file not read, by review round 1. A binary file holds no text lines and has the same counts, so it counts
  as empty too. A removed file adds no text.
- The match rule: a place is no hit only when a sign of a search stands next to it. For a pattern of
  `text.private_material_patterns`, the sign stands right after it, or right before it for a pattern that starts with
  `@`, and it is one of `|`, `[`, `(`, `{`, `*`, `+`, `?`, `^`, `$`, or `\`. A quote (`'`, `"`, or a backtick) or a
  closing bracket (`)`, `]`, or `}`) is such a sign only next to a part of a value: a pattern that ends with `/`, `_`,
  or `-`, or that starts with `@`. After each other pattern, a full value such as a home folder with a user name, a
  quote or a closing bracket ends a real value, so it is a hit. Each other character, and the end or the start of the
  line, is a hit. In review round 1 the leader first chose that a letter or a digit must follow. In review round 2 the
  reviewer of the code found the gap: a value that goes on with a separator, such as a home folder with a user name
  followed by `/work`, gave no hit. So the rule now names the signs of a search instead, and the measurement decides
  that it still gives no false alarm. In review round 3 the reviewer of the code found that a quote or a closing
  bracket also ends a full value, such as a home folder with a user name; the leader chose that these signs count only
  next to a part of a value. Each place of the pattern in a line is tried, so a search next to a real value does not
  hide it. The rule is in `holds_pattern`, so the contract checks of the documents use it too. The session links and
  the names of projects count each place, as before.
- The commits: the code host lists at most 250 commits of a change request or of a comparison. The collector writes the
  count that the code host names, `commits` of the change request or `total_commits` of the comparison, and the gate
  compares it with the commits that it read.
- The workflow `verdict` and its template do not change: the collector already reads the files with their patches, and
  the verdict already runs with the effective contract of the main branch and its organization source. The one more
  read, the list of the commits of the change request, needs no other permission.
- The verdict of a repo runs with the scripts of the version that the contract of its main branch names. So the gate
  takes effect in a repo with the first change request after its move to 0.3.61.
- The measurement, before the merge, read-only, on the last 30 merged change requests of each repo, with the effective
  contract of this repo and the name of each repo as its own exception. This repo: 14208 added lines, no change
  request with a hit. The first adopter: 16295 added lines, 1 change request with a hit, one added line of a test file,
  in the field of private material. The second adopter: 46953 added lines, 5 change requests with a hit, each one
  added line of an intent under `intents/`, in the field of private material. No change request had a file with no
  patch. The design does not change for the result: the leader reads the numbers. Each of the six hits was a check that
  searches for private material on purpose, and the leader chose a match rule. With the rule of review round 2, the
  signs of a search, the same 30 change requests of each repo give no hit: 0 in this repo, 0 in the first adopter, and
  0 in the second adopter.
