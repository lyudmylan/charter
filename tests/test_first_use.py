"""Tests of the points that the first use at an adopter showed. Intent: points-from-the-first-use.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host, no
test fetches a tag, and no test runs an agent: the old templates and the old schema are folders of the test.
"""

import contextlib
import io
import json
import shutil
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
import charter_check as cc  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_milestone as cm  # noqa: E402
import charter_run as cr  # noqa: E402
import charter_setup as cs  # noqa: E402
import charter_update as cu  # noqa: E402

SCHEMA = ROOT / "charter" / "schema" / "contract.toml"
FLAGS = ["--repo", "sample", "--source", "https://example.com/org/rules", "--source-version", "v1",
         "--leader", "alice", "--quality", "python3 -m unittest discover -s tests"]
OLD_VERSION = "0.3.1"
OPTIONAL, TEMPLATE_FIELD, HELD = "run.answer_start", "boundary.no_read", "roles.leader"
AFTER_UPDATE = "goes into the contract in a change request after the update"


def without_field(text: str, key: str) -> str:
    """The schema text with no table of the field `key`; the test fails when the schema has no such table."""
    lines, kept, skip = text.splitlines(keepends=True), [], False
    for line in lines:
        if line.startswith("["):
            skip = line.strip() == f'[fields."{key}"]'
        if not skip:
            kept.append(line)
    assert len(kept) < len(lines), key
    return "".join(kept)


def replaced(text: str, old: str, new: str) -> str:
    """The text with `old` in the place of `new`; the test fails when the text does not hold `old` one time."""
    assert text.count(old) == 1, old
    return text.replace(old, new)


class Update(unittest.TestCase):
    def setUp(self):
        self.work = Path(tempfile.mkdtemp())
        self.old = self.work / "old" / "templates"
        shutil.copytree(cs.TEMPLATES, self.old)
        # The older version: a contract template with one field less, and a schema with three fields less.
        contract = self.old / "charter.toml"
        contract.write_text("".join(line for line in contract.read_text().splitlines(keepends=True) if "no_read =" not in line))
        schema = SCHEMA.read_text()
        for key in (OPTIONAL, TEMPLATE_FIELD, HELD):
            schema = without_field(schema, key)
        self.schema = self.work / "old" / "schema" / "contract.toml"
        self.schema.parent.mkdir(parents=True)
        self.schema.write_text(schema)
        self.assertNotIn(OPTIONAL, tomllib.loads(schema)["fields"])

    def tearDown(self):
        shutil.rmtree(self.work, ignore_errors=True)

    def set_up_repo(self) -> Path:
        repo = self.work / "repo"
        repo.mkdir()
        with mock.patch.object(cs, "TEMPLATES", self.old), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cs.main([*FLAGS, "--target", str(repo)]), 0)
        contract = repo / cs.CONTRACT_FILE
        contract.write_text(contract.read_text().replace(f'version = "{cs.charter_version()}"', f'version = "{OLD_VERSION}"'))
        return repo

    def update(self, repo: Path) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cu.main(["--target", str(repo), "--old-templates", str(self.old), "--check"])
        return code, out.getvalue()

    def test_each_new_field_of_the_schema_is_named(self):
        """points-from-the-first-use, check 1: a field that the old schema lacks is named with its note as a new
        optional field; a field that the contract of the repo holds is not named; a field that the contract
        template sets gets one line; the line on the change request after the update is printed."""
        repo = self.set_up_repo()
        self.assertIn(HELD.split(".")[1], tomllib.loads((repo / cs.CONTRACT_FILE).read_text())["roles"])
        code, out = self.update(repo)
        self.assertEqual(code, 0, out)
        note = tomllib.loads(SCHEMA.read_text())["fields"][OPTIONAL]["note"]
        self.assertIn(f"new optional field: {OPTIONAL}. {note} The contract of this repo is not changed.\n", out)
        self.assertNotIn(HELD, out)
        self.assertEqual([line for line in out.splitlines() if TEMPLATE_FIELD in line],
                         [line for line in out.splitlines() if line.startswith(f"new field: {TEMPLATE_FIELD}.")])
        self.assertEqual(out.count(TEMPLATE_FIELD), 1, out)
        self.assertEqual(out.count(AFTER_UPDATE), 1, out)
        lines = out.splitlines()
        self.assertGreater(next(i for i, line in enumerate(lines) if AFTER_UPDATE in line),
                           next(i for i, line in enumerate(lines) if line.startswith(f"new optional field: {OPTIONAL}.")))
        # A field of the schema with a part `*` that the old schema holds is not named.
        self.assertNotIn("tiers.*", out)

    def test_a_field_with_a_part_for_each_name(self):
        """points-from-the-first-use, check 1: a key of the schema with a part `*` that the old schema lacks is
        named when no key of the contract of the repo matches it, and not named when one matches."""
        schema = self.schema.read_text()
        for key in ("tiers.*.approvals", "tiers.*.review"):
            schema = without_field(schema, key)
        self.schema.write_text(schema)
        repo = self.set_up_repo()
        contract = repo / cs.CONTRACT_FILE
        text = contract.read_text()
        self.assertIn("approvals = ", text)
        contract.write_text("".join(line for line in text.splitlines(keepends=True) if not line.startswith("approvals = ")))
        held = tomllib.loads(contract.read_text())["tiers"]
        self.assertTrue(all("review" in tier and "approvals" not in tier for tier in held.values()), held)
        code, out = self.update(repo)
        self.assertEqual(code, 0, out)
        note = tomllib.loads(SCHEMA.read_text())["fields"]["tiers.*.approvals"]["note"]
        self.assertIn(f"new optional field: tiers.*.approvals. {note} The contract of this repo is not changed.\n", out)
        self.assertNotIn("tiers.*.review", out)
        self.assertEqual(out.count(AFTER_UPDATE), 1, out)

    def test_no_schema_of_the_old_version(self):
        """points-from-the-first-use, check 2: with no schema next to the old templates, the command says so,
        names the field of the contract template, and ends with the exit code 0."""
        self.schema.unlink()
        code, out = self.update(self.set_up_repo())
        self.assertEqual(code, 0, out)
        self.assertIn(f"the schema of Charter {OLD_VERSION} is not here", out)
        self.assertIn(f"new field: {TEMPLATE_FIELD}.", out)
        self.assertNotIn("new optional field", out)
        self.assertNotIn(AFTER_UPDATE, out)

    def test_each_changed_paragraph_is_named(self):
        """points-from-the-first-use, check 3: one paragraph with other words and one item of a list that is
        absent in the old rules template: the command prints the text of both paragraphs of this version, no
        paragraph that is the same in both versions, and no paragraph that the rules file of the repo holds."""
        rules = self.old / "AGENTS.md"
        text = (cs.TEMPLATES / "AGENTS.md").read_text()
        item = "- The author of a change is not its reviewer. [change.author_not_reviewer]\n"
        text = replaced(text, item, "")
        text = replaced(text, "for what this repo builds.", "for what this repo makes.")
        text = replaced(text, "Two commands must pass:", "The two commands must pass:")
        rules.write_text(text)
        repo = self.set_up_repo()
        # The rules file of the repo holds the paragraph of today on the commands, in other line ends.
        held = repo / cs.INSTRUCTIONS_FILE
        held.write_text(held.read_text().replace("The two commands must pass:", "Two commands\n  must pass:"))
        code, out = self.update(repo)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count("changed paragraph of the rules file, against Charter"), 2, out)
        self.assertIn("\n  " + item, out)
        self.assertIn("\n  Read `docs/product.md` for what this repo builds. The contract is `charter.toml`; it references the\n", out)
        self.assertIn("\n  path of the shell while the plugin is enabled.\n", out)
        last = f"The rules file of this repo, {cs.INSTRUCTIONS_FILE}, is not changed: change these paragraphs by hand."
        lines = out.splitlines()
        self.assertEqual(lines.count(last), 1, out)
        self.assertGreater(lines.index(last), max(lines.index("  " + item.strip()),
                                                  lines.index("  path of the shell while the plugin is enabled.")))
        self.assertNotIn("must pass", out)
        self.assertNotIn("[change.ticket_per_change]", out)
        self.assertNotIn("# Rules for work", out)
        self.assertNotIn("new rule:", out)
        self.assertEqual(held.read_text().count("Two commands\n  must pass:"), 1)


class Tests(unittest.TestCase):
    def test_the_default_list_holds_the_two_names(self):
        """points-from-the-first-use, check 4: a file `tests.py` and a file `test.py`, in the root and in a folder,
        are tests with no value of `checks.test_paths`: a change that removes one goes to a person."""
        effective = cc.Effective({}, {}, [], "", {})
        for path in ("tests.py", "test.py", "app/tests.py", "src/app/test.py"):
            with self.subTest(path=path):
                self.assertTrue(cc.matches(path, cg.DEFAULT_TEST_PATHS))
                facts = {cg.FACT_CHANGED_FILES: [path], cg.FACT_CHANGED_DETAILS: [
                    {cg.DETAIL_PATH: path, cg.DETAIL_STATUS: cg.STATUS_REMOVED, cg.DETAIL_PREVIOUS: None, cg.DETAIL_DELETED: 3}]}
                self.assertEqual(cg.test_change(facts, effective), ("merge_test_removed", {"path": path}))
        self.assertFalse(cc.matches("src/contests.py", cg.DEFAULT_TEST_PATHS))
        note = tomllib.loads(SCHEMA.read_text())["fields"][cg.FIELD_TEST_PATHS]["note"]
        contract = " ".join((ROOT / "docs" / "contract.md").read_text().split())
        for pattern in ("**/tests.py", "**/test.py"):
            self.assertIn(pattern, note)
            self.assertIn(f"`{pattern}`", contract)


class Run(unittest.TestCase):
    def test_the_reason_for_an_intent_that_is_no_file(self):
        """points-from-the-first-use, check 5: the reason of `ready` for an issue that names an intent which is no
        file tells the person to take the line `Intent:` out of the issue."""
        root = Path(tempfile.mkdtemp())
        try:
            (root / "intents").mkdir()
            issue = {cr.ISSUE_STATE: "OPEN", cr.ISSUE_NUMBER: 7, cr.ISSUE_BODY: "Intent: intents/b.md\n"}
            with self.assertRaises(cr.Blocked) as caught:
                cr.ready(issue, root)
            reason = str(caught.exception)
            self.assertTrue(reason.startswith("the intent intents/b.md is no file of the main branch."), reason)
            self.assertIn("Take the line `Intent:` out of the issue, and the planner of the run writes the intent", reason)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    def test_a_point_on_a_planned_intent_is_not_moved(self):
        """points-from-the-first-use, check 6, as small-point-on-a-planned-intent changed it: the brief of the answer
        on the small points says that a small point on the intent of a planned run is not moved. Since the later
        intent it is left with a line of its own, and no longer dropped."""
        part = " ".join(cr.SMALL_PLANNED.format(intent="intents/work-item-7.md").split())
        self.assertIn("`intents/work-item-7.md` is the intent of a planned run, and no later run can change it.", part)
        self.assertIn("is not dropped and not moved", part)
        formatted = cr.SMALL_BRIEF.format(intent="intents/work-item-7.md", threshold="medium", plan="plans/work-item-7.md",
                                          answers="answers.md", blocked="blocked.md", planned=cr.SMALL_PLANNED.format(
                                              intent="intents/work-item-7.md"), left_form=cr.SMALL_LEFT_FORM)
        self.assertIn(part, " ".join(formatted.split()))


class Points(unittest.TestCase):
    def test_the_points_go_before_the_last_lines(self):
        """points-from-the-first-use, check 7: the moved points go before a last line `Intent:`, before a last line
        `Part of`, and before both when the issue ends with the two lines. A second call adds no line."""
        lines = ["- [ ] #8: `the log has no time`"]
        head = "Each point below.\n\n## The points\n\n- [x] #5: an old point\n"
        cases = {
            "Intent": ("Intent: intents/work-item-9.md\n", head + lines[0] + "\n\nIntent: intents/work-item-9.md\n"),
            "Part of": ("Part of #2\n", head + lines[0] + "\n\nPart of #2\n"),
            "both": ("Part of #2\n\nIntent: intents/a.md\n", head + lines[0] + "\n\nPart of #2\n\nIntent: intents/a.md\n"),
            "none": ("", head + lines[0] + "\n"),
        }
        for name, (tail, expected) in cases.items():
            with self.subTest(case=name):
                text = head + ("\n" + tail if tail else "")
                once = cm.with_points(text, lines)
                self.assertEqual(once, expected)
                self.assertEqual(cm.with_points(once, lines), once)


class Texts(unittest.TestCase):
    def test_the_skill_the_document_and_the_version(self):
        """points-from-the-first-use, check 8: the skill `change-review` says that a finding names the line of the
        file; the document names six workflows in the section on the update; both manifests name the version
        0.3.32 or a later one."""
        skill = " ".join((ROOT / "charter-practices" / "skills" / "change-review" / "SKILL.md").read_text().split())
        self.assertIn("The line is the line of the file, as the Read tool shows it, and not the line of the diff.", skill)
        contract = (ROOT / "docs" / "contract.md").read_text()
        start = contract.index("### The update of a repo")
        section = " ".join(contract[start:contract.index("\n## ", start)].split())
        self.assertIn("the six workflows", section)
        self.assertNotIn("five workflows", section)
        for part in ("each optional field", "a change request after the update", "`../schema/contract.toml`"):
            self.assertIn(part, section)
        whole = " ".join(contract.split())
        self.assertIn("The organization source can set the value for its repos, and a repo can move it toward `person`. "
                      "When the organization sets none, the contract of the repo holds the line", whole)
        self.assertIn("Each shown line stands after a fixed start, so that no line is a command of the workflow log.", whole)
        for plugin in ("charter", "charter-practices"):
            version = json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
            self.assertGreaterEqual(tuple(int(part) for part in version.split(".")), (0, 3, 32))


if __name__ == "__main__":
    unittest.main()
