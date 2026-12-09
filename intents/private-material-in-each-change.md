# Intent: the verdict reads the added text of each change request for private material

Work item: #231. Approval: the leader decided on 2026-12-08 that a gate reads the added text of each change request for
private material. The change request that adds this file is merged under her rule for the change requests of this
milestone.

## Goal

The verdict reads the text that each change request adds against the text patterns of the contract: each added line
of each changed file, the title, the text of the change request, and the message of each commit. A hit fails the new
gate `private`, so the merge goes to a person. Each line of the gate names the place and the field, never the value.

## Why

Charter checked the patterns of private material only in the files of `documents.text_checked`: the README and the
product document. No check read the changed lines of code, the commit messages, or the text of a change request. So an
agent could write a full path of a computer or a mail address into a public repo, and the verdict could merge it. The
code host blocks many known forms of a token in a public repo. It does not block paths or mail addresses.

## In scope

- The facts collector writes one fact, `added_text`: the added lines of each changed file, from the patch that the
  code host gives, each with its path and its line number in the new file; the changed files whose patch the code host
  does not give; the title and the text of the change request; the identifier and the message of each commit; and the
  count of the commits that the code host names. A removed file adds no text, and neither does a file with no patch and
  no added and no deleted line: a renamed file, an empty new file, or a change of the mode only.
- The gate `private` of the verdict, and the command `private` of the gates, check this text against the three fields
  `text.private_material_patterns`, `text.session_link_patterns`, and `text.project_name_patterns` of the effective
  contract, with the rules of the command `text`: the case of the letters as each field says, and no hit for the name
  of the repo itself. The checker holds these rules in one place, and both read them there.
- For `text.private_material_patterns`, a place of a pattern is no hit only when a sign of a search stands next to it,
  in the gate and in the contract checks of the documents alike: right after the pattern, or right before it for a
  pattern that starts with `@`, one of `|`, `[`, `(`, `{`, `*`, `+`, `?`, `^`, `$`, or `\`. A quote (`'`, `"`, or a
  backtick) or a closing bracket (`)`, `]`, or `}`) is such a sign only next to a part of a value: a pattern that ends
  with `/`, `_`, or `-`, or that starts with `@`. After each other pattern, a full value such as a home folder with a
  user name, a quote or a closing bracket ends a real value, so it is a hit. Each other character there, and the end
  or the start of the line, is a hit. Each place of the pattern in a line counts, and the case rules of the field
  stay. The session links and the names of projects keep their rules. The leader decided this on 2026-12-08 after the
  measurement: each of its six hits was a check that searches for private material on purpose.
- A hit fails the gate. Each line names the place, `<path>:<line>`, `the title`, `the text of the change request`, or
  `the message of the commit <first seven characters>`, and the field. No line holds the text of the line, the value,
  or the pattern.
- A line `False failure: private: <reason>` in the text of the change request closes the hits: the gate passes and
  still names each hit. Any writer of the text can write such a line, so a person merges such a change request in
  each tier.
- A changed file whose patch the code host does not give is named in one line as not read. The gate does not fail for
  it, and in a tier whose approver is `agent` a person merges, with a reason that names the count of such files.
- When the collector read fewer commits than the count that the code host names, which lists at most 250, the gate
  names the count of the commits not read in one line, and in a tier whose approver is `agent` a person merges.
- With no fact `added_text`, from an older collector, the gate passes with one line that says so, and in a tier whose
  approver is `agent` a person merges.
- The record that the verdict writes and posts holds no added line, no title, no text, and no commit message.
- `docs/contract.md` names the gate in the list of the gates and in its own part, `docs/product.md` says it in one
  sentence, the row E33 of `docs/decisions.md` says the decision, and both manifests name the version 0.3.61.
- A person made this change: the boundary closes the scripts and the tests to a run with no person.

## Out of scope

- Secrets that the code host already blocks.
- A scan of the whole history of a repo.
- A list of exceptions by path.
- A change of the patterns, or of the fields of the contract.
- A change of the workflows: the workflow `verdict` already gives the collector and the verdict what they need.

## Acceptance checks

Each check proves one sentence of the goal or of the scope.

## Automatic checks

1. The added lines of a patch carry their numbers in the new file, also in a patch with two parts. A removed line that
   holds a pattern, and a header `+++` before the first part, are no added lines.
   test: `tests/test_private_material_in_each_change.py::Patch.test_the_added_lines_and_their_numbers`
2. From a stand-in of the answers of the code host, the collector writes `added_text` with the added lines, the files
   with no patch, the title, the text, and the messages of the commits, for the head commit and for an older commit.
   A removed file and a renamed file with no changed line add nothing. The gate reads the facts file, and a value of
   another form cannot run.
   test: `tests/test_private_material_in_each_change.py::Collector.test_the_collector_writes_the_added_text`
3. An added line that holds a pattern fails the gate with the line `<path>:<line>` and the field, and the verdict is
   not ready.
   test: `tests/test_private_material_in_each_change.py::Gate.test_a_hit_in_an_added_line`
4. A pattern in the title, in the text, and in the message of a commit fails the gate, with one line for each place and
   field, and the commit by its first seven characters.
   test: `tests/test_private_material_in_each_change.py::Gate.test_the_title_the_text_and_the_commits`
5. Each of the three fields gives its own line.
   test: `tests/test_private_material_in_each_change.py::Gate.test_each_field`
6. The names of projects match in any case; the patterns of private material and of session links match only in their
   own case.
   test: `tests/test_private_material_in_each_change.py::Gate.test_the_case_of_each_field`
7. A pattern that is the name of the repo itself is no hit.
   test: `tests/test_private_material_in_each_change.py::Gate.test_the_name_of_the_repo`
8. A file with no patch is named as not read, the gate passes, and in a tier whose approver is `agent` a person merges,
   with the count of such files.
   test: `tests/test_private_material_in_each_change.py::Gate.test_a_file_with_no_patch`
9. With no fact `added_text`, the gate passes with its line, and in a tier whose approver is `agent` a person merges.
   A contract with no text pattern checks nothing.
   test: `tests/test_private_material_in_each_change.py::Gate.test_no_fact`
10. A line `False failure: private: <reason>` closes the hits, the verdict is ready, and a person merges. A false
    failure of another gate closes nothing.
    test: `tests/test_private_material_in_each_change.py::Gate.test_the_false_failure_of_the_leader`
11. The output of the gate and of the verdict, as text and as JSON, holds no value, no added line, and no pattern.
    test: `tests/test_private_material_in_each_change.py::Gate.test_the_output_names_no_value`
12. The record of the verdict, and the comment that carries it, hold no added line, no title, no text, and no commit
    message.
    test: `tests/test_private_material_in_each_change.py::Gate.test_the_record_holds_no_text`
13. The contract document names the gate in the list of the gates and in its own part with its version; the product
    document says it; the row E33 says the decision after E32; both manifests name one version, 0.3.61 or later.
    test: `tests/test_private_material_in_each_change.py::Texts.test_the_documents_and_the_version`
14. The product test: with one added line that holds a pattern of the sample organization, the gate fails, names
    `<path>:<line>` and the field, and prints no value; with the line `False failure: private: <reason>` it passes;
    with no such added line it passes, in the steps "the gate of private material, a hit", "the gate of private
    material, a false failure of the leader", and "the gate of private material, no hit".
    command: `python3 tests/product.py`
15. A place of a pattern of private material is no hit only when a sign of a search stands next to it. The six forms
    of the measurement, a `grep` alternation and a regular expression with a character class for a home folder, a
    token start, and a key start, and a mail form with `+@`, are no hits, and neither is a quoted list of the patterns
    that are parts of a value or a `grep` alternation of a full value. A real home folder that goes on with a name, a
    `/`, or a `-`, a pattern with no trailing separator followed by `/`, a token that goes on with `_` or `-`, a value
    at the end of a line, a full value in quotes or before a closing bracket, and a mail address with a name are hits;
    a line with a search and a real value is a hit. The check of the documents follows the same rule, and the other
    fields keep theirs.
    test: `tests/test_private_material_in_each_change.py::MatchRule.test_a_search_is_no_hit_and_a_value_is_one`
16. An empty new file, a change of the mode only, and a binary file add no text and are no files not read; a large
    file with no patch is not read.
    test: `tests/test_private_material_in_each_change.py::EmptyFiles.test_an_empty_file_and_a_change_of_the_mode_are_empty`
17. With fewer commits read than the count that the code host names, the gate names the count of the commits not read,
    and in a tier whose approver is `agent` a person merges.
    test: `tests/test_private_material_in_each_change.py::Commits.test_fewer_commits_read_than_the_count`

## Manual checks

1. The author reads the first change request of an adopter on this version where the gate fails, and the leader
   decides whether it is a real hit. It is not automatic: a real hit is a change request of an adopter on the code
   host, and no test of this repo opens one.
