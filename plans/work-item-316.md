# Plan: a person turns the round for the small points off with one field of the contract, and each small point goes into a list (#316)

Intent: `intents/work-item-316.md`, checks 1 to 11.

## The field

`review.small_points`, a text field of the contract of a person, with two values:

- `answer` (the value of today, and the default without a value): the round for the small points runs as today.
- `list`: the round is off in a local run; each small point goes into the list `small-points.md` of the folder of the
  person.

Each command of `charter-local` that reads the contract (`check_start`) reads the field next to `run.mode`; another
value is refused with one line: `refused: <contract>: field review.small_points: expected answer or list: <value>`.
`charter.toml` of this repo does not change. The field is of the kind `text` in the schema, as `run.mode`; the code
host (`charter_gate.py`, `charter_run.py`, the workflows) never reads it.

## How the local run gives the shared decisions their facts

The decision `answer_of` of `charter_gate.py` does not change. The local run gives it the facts of today
(`local_facts` does not change), and reads its result:

- In `answer()`, when the decision starts the answer on the small points (`small=true`), or when it starts no answer at
  the limit with only small points open (`small_points_at_limit`), and the field is `list`: the program calls the new
  step `list_small_points` instead of `answer_once`. No agent, no commit, no push, no step of the isolation.
- In `verdict_facts`, with the field `list`, the fact `small_points_answered` is true: the shared verdict then gives no
  reason `merge_small_first` and no reason `small_not_started`, as for a change request whose small points were
  answered. Each other reason stays.
- The prototype mode does not change: its loop runs before this decision, and the field has no effect there.

## The failed gate of the documents

A failed gate of the documents is no small point of a reviewer and goes into no list. With the round off, no agent
answers it either: after the list step, when `documents_fault` holds, the answer ends with the exit code 3 (a person
decides) and the line `for the person: the gate of the documents failed, and the round for the small points is off:
a person changes a necessary document or adds the line No document change: <reason>; ...`. The verdict stays true to
it: the shared gate `documents` still fails, so the verdict is never ready with it.

## Steps

1. `charter/scripts/charter_local.py`:
   - constants: `FIELD_SMALL_POINTS = "review.small_points"`, `SMALL_ANSWER, SMALL_LIST = "answer", "list"`,
     `SMALL_POINTS_FILE = "small-points.md"` with its heading, the line form `- #{number}: {severity}: {text}` and
     ` (review of {commit})` (the form of `known-faults.md`), the record kind `KIND_LIST = "small points list"`, the
     record name `{stamp}-issue-{number}-small-points.json`, and the messages `bad_small_points`, `small_list`,
     `small_documents`.
   - `small_points_mode(contract)`: the value, refused as above; `Start.small_points`, read in `check_start`.
   - `small_points_of(report, threshold)`: each finding row below the threshold (with `finding_rows`) and each note
     (with `note_items`, severity `note`); with no row read and a highest open severity below the threshold that is not
     `none`, one point that names it.
   - `add_points(path, heading, number, points, head)`: the shared writer of the list of known faults and of the new
     list (one line per point; a point that the list holds for the issue already is not written again; earlier lines
     stay). `add_known_faults` uses it.
   - `list_small_points(start, report, head, round_, threshold)`: writes the list, prints `answer: the round for the
     small points is off (review.small_points = list): <path>: <count> added`, and writes the record of kind
     `small points list` with the fields `small_points` (`list`), `listed` (the count added), `points` (the count of
     the report), `list` (the path), `answered` (the head commit), and `round`; turns, duration, measured time, and cost
     are null, and no entry of an agent start goes to the measure.
   - `answer()`: the branch above; the end line with the reason `the round for the small points is off: <count> small
     points went into the list <path>: the next step is the verdict, charter-local --verdict`, exit code 0; or the
     line of the documents with the exit code 3.
   - `verdict_facts`: the fact `small_points_answered` true with the field `list` (not in the prototype mode).
   - the docstring: one paragraph on the field.
2. `charter/schema/contract.toml`: the field `review.small_points` with its note.
3. Templates: `charter/templates/person.toml` and `charter/templates/charter.toml`: a comment with the field, no value,
   and that it acts in a local run only.
4. Documents: `docs/contract.md` (the row of the field in "Fields", and a section "The list of the small points of a
   local run", version 0.5.22); `docs/product.md` (one sentence); `docs/decisions.md`: row B36 in the group "B. Model",
   beside the other choices of the local run (B20, B35).
5. Manifests: `charter/.claude-plugin/plugin.json` and `charter-practices/.claude-plugin/plugin.json`: 0.5.22.

## Tests

- New `tests/test_small_points_round_off_of_a_local_run.py`, with the fixture of `tests/test_local_answer.py` (its fake
  `gh` and fake `docker`, the reviewer report with a note added) and of `tests/test_local_verdict.py`:
  - `Field.test_without_the_field_the_round_runs_as_today` (check 1; another value is refused by `--answer` and by
    `--verdict`),
  - `List.test_each_small_point_goes_into_the_list_and_no_agent_starts` (check 2),
  - `List.test_the_list_keeps_earlier_points_and_holds_each_once` (check 3),
  - `List.test_a_finding_at_the_threshold_still_gets_its_answer` (check 4),
  - `Record.test_the_record_names_the_round_off_and_the_count` (check 5),
  - `Verdict.test_the_round_off_counts_as_answered_small_points` (check 6),
  - `Documents.test_a_failed_gate_of_the_documents_goes_to_a_person` (check 6: with the round off, a failed gate of
    the documents goes into no list, no agent starts, and a person decides, exit code 3),
  - `CodeHost.test_the_decisions_of_the_code_host_do_not_change` (check 7: `charter_gate.py answer` and `verdict`
    on the facts of the code host, with and without the field),
  - `Texts.test_the_version_and_the_documents` (check 8).
- `tests/product.py`: the scenario "the list of the small points of a local run" (check 11).
- `tests/test_real_numbers_of_a_run.py`: its check of the version takes 0.5.21 or a later version (check 9, and G7 of
  the decisions).

## Files to change

- `charter/scripts/charter_local.py`, `charter/schema/contract.toml`
- `charter/templates/person.toml`, `charter/templates/charter.toml`
- `charter/.claude-plugin/plugin.json`, `charter-practices/.claude-plugin/plugin.json`
- `docs/contract.md`, `docs/product.md`, `docs/decisions.md`
- `tests/test_small_points_round_off_of_a_local_run.py` (new), `tests/product.py`, `tests/test_real_numbers_of_a_run.py`
- `plans/work-item-316.md` (this plan)
