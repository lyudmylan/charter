# Plan: work item 126

1. Add to the skills `intent-review` and `change-review` a section that names the form of the template (six
   headings at one level, one sentence under `## Acceptance checks`, then `## Automatic checks`) as no finding
   and no note, and says that no lower level of the two headings is proposed.
2. Raise the version of both manifests (`charter`, `charter-practices`) from 0.3.38 to 0.3.39; a test holds that
   they stay equal.
3. Add `tests/test_template_form.py`: the two skills, the version, and the template with the form check of the
   run script (`missing_headings`).
4. No change to the template, `charter_run.py`, or the reader of the checks.

Files: the two `SKILL.md`, the two `plugin.json`, `tests/test_template_form.py`.
