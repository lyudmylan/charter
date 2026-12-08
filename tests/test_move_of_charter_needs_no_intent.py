"""Tests of a move of Charter, which needs no intent and no plan. Intent: move-of-charter-needs-no-intent.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host: the
collector reads a stand-in of its answers, and the update reads the templates of an older version from a folder.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_setup as cs  # noqa: E402
import test_update as tu  # noqa: E402
from test_answer import one_line  # noqa: E402
from test_charter_facts_github import FakeHost  # noqa: E402
from test_charter_gate import ORG, REPO, Temp, run  # noqa: E402

VERDICT, RUN = ".github/workflows/verdict.yml", ".github/workflows/run.yml"
# The patch of the contract that the code host gives for a move: the version line of the table [charter] alone.
MOVE_PATCH = ('@@ -13,7 +13,7 @@ version = "v1"\n'
              " \n"
              " # The version of Charter that this repo uses. The workflows fetch Charter at the tag charter--v<version>.\n"
              " [charter]\n"
              '-version = "0.3.59"\n'
              '+version = "0.3.60"\n'
              " \n"
              " [tools]\n"
              ' issue_tracker = "github"')
# The same patch with one more changed line of the contract, in the table [tools].
MORE_PATCH = MOVE_PATCH.replace(' issue_tracker = "github"', '-issue_tracker = "github"\n+issue_tracker = "gitlab"')
# A version line of another table.
OTHER_TABLE_PATCH = ('@@ -40,4 +40,4 @@\n'
                     " [tools.release]\n"
                     '-version = "1.2"\n'
                     '+version = "1.3"\n'
                     " name = \"x\"")
# A part of the patch that shows no table header above the changed line.
NO_HEADER_PATCH = ('@@ -15,3 +15,3 @@ [charter]\n'
                   '-version = "0.3.59"\n'
                   '+version = "0.3.60"\n'
                   " \n"
                   " [tools]")
MOVE_LINE = ("plan: not needed, the change request moves the repo to another version of Charter: only the workflows of "
             "Charter and the version line of the contract change")
RULE = ("A move of Charter, a change of the workflows of Charter and of the version line of the contract only, needs no "
        "intent and no plan; its issue is in no milestone.")
SKILL_RULE = ("A move of Charter, a change request that changes only the workflows of Charter and the version line of the "
              "contract, has no intent and no plan: their absence is no finding, and you review the changed lines.")


def changed(name: str, status: str = "modified", patch: str | None = None, previous: str | None = None) -> dict:
    """One changed file, as the code host lists it."""
    return {cf.FILE_NAME: name, cf.FILE_STATUS: status, **({cf.FILE_PATCH: patch} if patch is not None else {}),
            **({cf.FILE_PREVIOUS: previous} if previous else {})}


def contract(patch: str | None = MOVE_PATCH) -> dict:
    return changed(cs.CONTRACT_FILE, patch=patch)


class Recognizer(unittest.TestCase):
    def test_a_move_of_charter(self):
        """move-of-charter-needs-no-intent, check 1: two changed workflows and the version line of the table
        [charter] are a move; so are the version line alone, and a workflow that the update adds."""
        self.assertIs(cf.charter_move([changed(VERDICT), changed(RUN), contract()]), True)
        self.assertIs(cf.charter_move([contract()]), True)
        self.assertIs(cf.charter_move([changed(".github/workflows/milestone.yml", "added"), contract()]), True)

    def test_the_workflows_are_those_of_the_setup(self):
        """move-of-charter-needs-no-intent, check 2: the workflow files of a move are the workflow files that the setup
        step writes, from its one list; the collector holds no second list. Each of them, with the version line, is a
        move."""
        written = {path for path in cs.WRITTEN.values() if path.startswith(cs.WORKFLOWS + "/")}
        self.assertEqual(cf.MOVE_WORKFLOWS, written)
        self.assertEqual(len(written), 6)
        self.assertNotIn(".github/workflows", (SCRIPTS / "charter_facts_github.py").read_text())
        for path in sorted(written):
            with self.subTest(path=path):
                self.assertIs(cf.charter_move([changed(path), contract()]), True)

    def test_each_other_change_is_no_move(self):
        """move-of-charter-needs-no-intent, check 3: the version line and another line of the contract, another file, a
        renamed workflow, a removed workflow, workflows with no change of the contract, an added contract, no file, a
        version line of another table, and a version that is no row of numbers are no move."""
        cases = {
            "another line of the contract": [changed(VERDICT), contract(MORE_PATCH)],
            "another file": [changed(VERDICT), contract(), changed("src/app.py")],
            "a template of an intent": [changed(VERDICT), contract(), changed("intents/_template.md")],
            "a renamed workflow": [changed(VERDICT, "renamed", previous=".github/workflows/old.yml"), contract()],
            "a removed workflow": [changed(VERDICT, "removed"), contract()],
            "workflows alone": [changed(VERDICT), changed(RUN)],
            "an added contract": [changed(cs.CONTRACT_FILE, "added", patch=MOVE_PATCH)],
            "no file": [],
            "a version line of another table": [changed(VERDICT), contract(OTHER_TABLE_PATCH)],
            "a version that is no row of numbers": [contract(MOVE_PATCH.replace('+version = "0.3.60"', '+version = "next"'))],
            "a removed line alone": [contract(MOVE_PATCH.replace('+version = "0.3.60"\n', ""))],
        }
        for name, files in cases.items():
            with self.subTest(case=name):
                self.assertIs(cf.charter_move(files), False)

    def test_no_value_when_the_collector_cannot_read_the_contract(self):
        """move-of-charter-needs-no-intent, check 4: with no patch of the contract, or a part of the patch that shows no
        table header above the changed line, the recognizer gives no value."""
        for name, patch in (("no patch", None), ("an empty patch", ""), ("no table header", NO_HEADER_PATCH)):
            with self.subTest(case=name):
                self.assertIsNone(cf.charter_move([changed(VERDICT), contract(patch)]))


class Collector(unittest.TestCase):
    def facts(self, files: list[dict]) -> dict:
        class Host(FakeHost):
            def pages(self, path: str) -> list:
                return files
        return cf.collect(FakeHost.REPO, FakeHost.NUMBER, {}, [], Host({"plans/app.md"}))

    def test_the_collector_writes_the_fact(self):
        """move-of-charter-needs-no-intent, check 5: the collector writes the fact `charter_move` from the files of the
        change request and the patch of the contract that the code host gives: true for a move, false for another
        change, and no fact when the code host gives no patch of the contract. The gate reads each such file."""
        move = self.facts([changed(VERDICT), contract()])
        self.assertIs(move[cg.FACT_CHARTER_MOVE], True)
        self.assertIs(self.facts([changed(VERDICT), contract(MORE_PATCH)])[cg.FACT_CHARTER_MOVE], False)
        self.assertIs(self.facts([changed("src/app.py")])[cg.FACT_CHARTER_MOVE], False)
        self.assertNotIn(cg.FACT_CHARTER_MOVE, self.facts([changed(VERDICT), contract(None)]))
        self.assertNotIn(cg.FACT_CHARTER_MOVE, cf.build_facts({cf.PR_NUMBER: 1}, [contract(NO_HEADER_PATCH)], {}, 0, {}))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "facts.json"
            path.write_text(json.dumps(move))
            self.assertIs(cg.load_facts(path)[cg.FACT_CHARTER_MOVE], True)


class PlanGate(Temp):
    def args(self) -> list[str]:
        with_flag = self.dir / "repo-with-plan-flag.toml"
        with_flag.write_text(REPO.read_text() + f"\n[build]\n{cg.FIELD_PLAN_BEFORE_CODE.split('.')[1]} = true\n")
        return [f"--{cc.ARG_CONTRACT}", str(with_flag), f"--{cc.ARG_SOURCE}", str(ORG)]

    def verdict(self, **changes) -> tuple[int, str]:
        move = {cg.FACT_CHANGED_FILES: [VERDICT, RUN, cs.CONTRACT_FILE], cg.FACT_INTENTS: []}
        return run(cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(self.facts(**{**move, **changes})), *self.args())

    def test_the_plan_gate_passes_a_move(self):
        """move-of-charter-needs-no-intent, check 6: with the fact `charter_move` true and no linked issue that names an
        intent, the plan gate passes with the line of a move. The gate `link` still asks for a linked open issue."""
        code, out = self.verdict(**{cg.FACT_CHARTER_MOVE: True})
        self.assertEqual(code, cc.PASS, out)
        self.assertIn(MOVE_LINE + "\n", out)
        self.assertNotIn("no linked issue names an intent", out)
        code, out = self.verdict(**{cg.FACT_CHARTER_MOVE: True, cg.FACT_LINKED_ISSUES: []})
        self.assertEqual(code, cc.FAIL, out)
        self.assertIn("link: ", out)
        self.assertIn(MOVE_LINE, out)

    def test_with_no_move_the_gate_fails_as_before(self):
        """move-of-charter-needs-no-intent, check 7: with the fact false, and with no fact, the plan gate fails as before
        when no linked issue names an intent. A value that is no boolean cannot run."""
        for name, changes in (("false", {cg.FACT_CHARTER_MOVE: False}), ("no fact", {})):
            with self.subTest(case=name):
                code, out = self.verdict(**changes)
                self.assertEqual(code, cc.FAIL, out)
                self.assertIn("plan: no linked issue names an intent", out)
                self.assertNotIn(MOVE_LINE, out)
        code, out = self.verdict(**{cg.FACT_CHARTER_MOVE: "true"})
        self.assertEqual(code, cc.CANNOT_RUN, out)
        self.assertIn(cg.FACT_CHARTER_MOVE, out)


class Update(unittest.TestCase):
    setUp, tearDown = tu.Update.setUp, tu.Update.tearDown
    MOVE = ("This change is a move of Charter, a change of the tool and no work item: when the change request holds only "
            "the workflows under .github/workflows and the version line of charter.toml, it needs no intent and no plan, "
            "and its issue stays in no milestone. A change of any other file or line makes it a work item with the full rules.")

    def test_the_update_says_whether_the_change_is_a_move(self):
        """move-of-charter-needs-no-intent, check 8: after an update that changes only workflows and the version line,
        the command prints the line of a move after the line `Next:`. An update that also changes a template of an
        intent prints instead that the change is no move, with the path. A run with `--check` and a run at the same
        version print neither."""
        code, out = tu.run(*self.flags, "--check")
        self.assertEqual(code, 0, out)
        self.assertNotIn("move of Charter", out)
        code, out = tu.run(*self.flags)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.count(self.MOVE + "\n"), 1)
        self.assertLess(out.index("Next: run"), out.index(self.MOVE))
        code, out = tu.run(*self.flags)
        self.assertIn("nothing to change", out)
        self.assertNotIn("move of Charter", out)

        template = self.repo / cs.INTENT_TEMPLATE
        template.write_text(template.read_text() + "a line of an older version\n")
        path = self.repo / cs.CONTRACT_FILE
        path.write_text(path.read_text().replace(f'version = "{cs.charter_version()}"', f'version = "{tu.OLD_VERSION}"'))
        code, out = tu.run(*self.flags)
        self.assertEqual(code, 0, out)
        self.assertIn("This change also changes a file that is no workflow of Charter, intents/_template.md, so it is no "
                      "move of Charter: its change request needs an intent and a plan, as a work item does.\n", out)
        self.assertNotIn(self.MOVE, out)


class Texts(unittest.TestCase):
    def test_the_rules_and_the_skill(self):
        """move-of-charter-needs-no-intent, check 9: the repository instructions of this repo and their template hold
        the rule of a move in the part on the code before the plan; the skill `change-review` says that a move has no
        intent and no plan and that their absence is no finding. The skill of the intent reviewer does not change:
        it names no move."""
        for path, heading in ((ROOT / "AGENTS.md", "## Before the code"),
                              (ROOT / "charter" / "templates" / "AGENTS.md", "## Plan before the code")):
            with self.subTest(file=str(path.relative_to(ROOT))):
                text = path.read_text()
                part = one_line(text[text.index(heading):text.index("\n## ", text.index(heading) + 1)])
                self.assertEqual(one_line(text).count(RULE), 1)
                self.assertIn(RULE + " [build.plan_before_code]", part)
        skills = ROOT / "charter-practices" / "skills"
        self.assertEqual(one_line((skills / "change-review" / "SKILL.md").read_text()).count(SKILL_RULE), 1)
        self.assertNotIn("move of Charter", (skills / "intent-review" / "SKILL.md").read_text())

    def test_the_documents_and_the_version(self):
        """move-of-charter-needs-no-intent, check 10: the contract document says the rule of a move with its version, the
        fact, the line of the plan gate in a block of code, that the link gate, the tiers, question 9, and who merges do
        not change, and when the rule takes effect; its part on the update names the line of the update. The product
        document says the move in one sentence. The row E32 of the decisions says the decision after E31. Both
        manifests name one version, 0.3.60 or later."""
        raw = (ROOT / "docs" / "contract.md").read_text()
        text = one_line(raw)
        for part in ("A move of Charter is a change of the tool and no work item: it needs no intent and no plan, and its "
                     "issue is in no milestone (version 0.3.60).",
                     "The collector writes the fact `charter_move`.",
                     "When the code host gives no patch of `charter.toml`, or the patch shows no table header above the "
                     "changed line, the collector writes no fact, and the change request is no move.",
                     "The gate `link` still asks for a linked open issue.",
                     "so the leader merges a move. The intent reviewer and its question 9 do not change",
                     "So the first move of a repo to 0.3.60 still needs an intent and a plan, and each later move needs none.",
                     "a move of Charter needs no intent and no plan, see the paragraph on a move of Charter below"):
            with self.subTest(part=part[:40]):
                self.assertEqual(text.count(part), 1)
        self.assertEqual(raw.count("```\n" + MOVE_LINE + "\n```"), 1)
        update = one_line(raw[raw.index("### The update of a repo"):raw.index("## The checker")])
        self.assertIn("After a move to another version, the command prints one more line.", update)
        self.assertIn("its change request needs an intent and a plan (version 0.3.60).", update)
        self.assertIn("Such a move, a change of the workflows of Charter and of the version line of the contract only, is a "
                      "change of the tool and no work item: it needs no intent and no plan, and its issue is in no milestone.",
                      one_line((ROOT / "docs" / "product.md").read_text()))
        rows = [row for row in (ROOT / "docs" / "decisions.md").read_text().splitlines() if row.startswith("| E")]
        names = [row.split("|")[1].strip() for row in rows]
        self.assertEqual(names.index("E32"), names.index("E31") + 1)
        row = rows[names.index("E32")]
        for part in ("a change of the tool, not a work item", "`charter_move`", "question 9", "the leader still merges it",
                     "| 2026-12-08 |"):
            self.assertIn(part, row)
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 3, 60))


if __name__ == "__main__":
    unittest.main()
