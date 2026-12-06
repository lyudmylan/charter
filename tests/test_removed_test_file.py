"""Tests of the judgment of the reviewer of the code on a removed test file. Intent: removed-test-file.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test starts an agent.
"""

import contextlib
import io
import json
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_gate as cg  # noqa: E402
import test_reviewer_judges_tests_and_drops as judges  # noqa: E402
from test_merge_by_tier import CODE, MERGES, ORG, OTHER, PERSON_MERGES, Temp, detail  # noqa: E402
from test_reviewer_judges_tests_and_drops import BOT, comment, one_line, report  # noqa: E402

GONE, KEPT = "tests/test_gone.py", "tests/test_app.py"
MOVED = f"removed, its checks moved to {KEPT}"
READS = "and a person reads a change of a test that exists"


class Lines(unittest.TestCase):
    def test_the_line_of_a_removed_test_file(self):
        """removed-test-file, check 1: a line `Test change:` with the answer of a removed file gives the path with
        the answer and the path where the checks moved, as the line holds it, without marks of code and without a
        `./`; the words of the answer are read in each letter size and without the comma; a line with no path
        after the words, and one with two paths, gives nothing; the collector reads the answer from the newest
        report."""
        text = report("Test change: tests/a.test.ts: removed, its checks moved to tests/Config.test.ts",
                      "Test change: `tests/b.py`: Removed,  its checks moved to `./tests/c.py`.",
                      "- Test change: tests/d.py: removed its checks moved to tests/e.py",
                      "Test change: tests/f.py: removed, its checks moved to",
                      "Test change: tests/g.py: removed, its checks moved to tests/h.py and tests/i.py")
        self.assertEqual(cg.test_judgments(text), {"tests/a.test.ts": "removed, its checks moved to tests/Config.test.ts",
                                                   "tests/b.py": "removed, its checks moved to tests/c.py",
                                                   "tests/d.py": "removed, its checks moved to tests/e.py"})
        for answer, target in ((MOVED, KEPT), ("removed, its checks moved to ", None), ("removed, its checks moved to", None),
                               ("keeps its checks", None), ("follows check 2", None), (None, None)):
            with self.subTest(answer=answer):
                self.assertEqual(cg.test_moved_to(answer), target)
        self.assertFalse(cg.test_accepted(MOVED))
        newest = comment(report(f"Test change: {GONE}: {MOVED}"))
        self.assertEqual(cf.code_review_judgments([newest], BOT), ({GONE: MOVED}, None))


class Merge(Temp):
    def changed(self, *details: dict, **more: object) -> dict:
        return {**CODE, cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md", *[d[cg.DETAIL_PATH] for d in details]],
                cg.FACT_CHANGED_DETAILS: [detail("src/app.py"), *details], **more}

    def test_a_removed_test_file(self):
        """removed-test-file, check 2: with a removed test file, the verdict merges when the newest report of the
        code review names the head commit, says that the checks moved, and names another test file that the
        change adds, changes, or renames; a person merges when the named file is no file of the change, no test
        file, the removed file itself, or a second removed file, and the line says so; with the answer that
        weakens the line says so; with each other answer, with no line, and with a report on another commit, a
        person merges with the line of before; the named file with a deleted line needs its own answer."""
        gone = detail(GONE, "removed", deleted=9)
        answers = {cg.FACT_CODE_REVIEW_TESTS: {GONE: MOVED}}
        for name, target in (("a changed file", detail(KEPT)), ("an added file", detail(KEPT, "added")),
                             ("a renamed file", detail(KEPT, "renamed", previous="tests/test_old.py"))):
            with self.subTest(case=name):
                more = dict(answers)
                if target[cg.DETAIL_STATUS] == "renamed":
                    more = {cg.FACT_CODE_REVIEW_TESTS: {GONE: MOVED, KEPT: "keeps its checks"}}
                code, out = self.verdict(self.changed(gone, target, **more))
                self.assertEqual(code, cc.PASS, out)
                self.assertTrue(self.merge_line(out).startswith(MERGES), out)
        no_file = "the reviewer of the code says that the checks of the removed test file {gone} moved to {to}, and {to} is no test file that this change request adds, changes, or renames"
        removed = f"the test file {GONE} is removed, {READS}"
        for name, details, more, line in (
                ("no file of the change", [gone], answers, no_file.format(gone=GONE, to=KEPT)),
                ("no test file", [gone, detail("src/lib.py")], {cg.FACT_CODE_REVIEW_TESTS: {GONE: "removed, its checks moved to src/lib.py"}},
                 no_file.format(gone=GONE, to="src/lib.py")),
                ("the removed file itself", [gone, detail(KEPT)], {cg.FACT_CODE_REVIEW_TESTS: {GONE: f"removed, its checks moved to {GONE}"}},
                 no_file.format(gone=GONE, to=GONE)),
                ("a second removed file", [gone, detail(KEPT, "removed", deleted=3)],
                 {cg.FACT_CODE_REVIEW_TESTS: {GONE: MOVED, KEPT: f"removed, its checks moved to {GONE}"}}, no_file.format(gone=GONE, to=KEPT)),
                ("weakens", [gone, detail(KEPT)], {cg.FACT_CODE_REVIEW_TESTS: {GONE: "weakens a test"}},
                 f"the reviewer of the code says that the change of the test file {GONE} weakens a test"),
                ("keeps its checks", [gone, detail(KEPT)], {cg.FACT_CODE_REVIEW_TESTS: {GONE: "keeps its checks"}}, removed),
                ("follows a check", [gone, detail(KEPT)], {cg.FACT_CODE_REVIEW_TESTS: {GONE: "follows check 3"}}, removed),
                ("no line", [gone, detail(KEPT)], {cg.FACT_CODE_REVIEW_TESTS: {}}, removed),
                ("no fact", [gone, detail(KEPT)], {}, removed),
                ("a report on another commit", [gone, detail(KEPT)], {**answers, cg.FACT_CODE_REVIEW_COMMIT: OTHER}, None),
                ("the named file loses a line", [gone, detail(KEPT, deleted=2)], answers, f"2 lines of the test file {KEPT} are deleted, {READS}")):
            with self.subTest(case=name):
                code, out = self.verdict(self.changed(*details, **more))
                if line is None:
                    self.assertNotIn(MERGES, out)
                    continue
                self.assertEqual(code, cc.PASS, out)
                self.assertEqual(self.merge_line(out), PERSON_MERGES + line)
        code, out = self.verdict(self.changed(gone, detail(KEPT, deleted=2), **{cg.FACT_CODE_REVIEW_TESTS: {GONE: MOVED, KEPT: "follows check 1"}}))
        self.assertTrue(self.merge_line(out).startswith(MERGES), out)

    def test_the_test_paths_of_the_contract(self):
        """removed-test-file, check 2: the named file is a test file by `checks.test_paths` of the contract."""
        gone, kept = detail("spec/gone_spec.rb", "removed", deleted=4), detail("spec/app_spec.rb")
        answers = {cg.FACT_CODE_REVIEW_TESTS: {"spec/gone_spec.rb": "removed, its checks moved to spec/app_spec.rb"}}
        code, out = self.verdict(self.changed(gone, kept, **answers), test_paths='["spec/**"]')
        self.assertTrue(self.merge_line(out).startswith(MERGES), out)
        answers = {cg.FACT_CODE_REVIEW_TESTS: {"spec/gone_spec.rb": f"removed, its checks moved to {KEPT}"}}
        code, out = self.verdict(self.changed(gone, detail(KEPT), **answers), test_paths='["spec/**"]')
        self.assertTrue(self.merge_line(out).startswith(PERSON_MERGES + "the reviewer of the code says that the checks of the removed"), out)

    def test_the_record_keeps_the_answer(self):
        """removed-test-file, check 2: the evidence record holds the answer of the removed file."""
        facts = self.changed(detail(GONE, "removed", deleted=9), detail(KEPT), **{cg.FACT_CODE_REVIEW_TESTS: {GONE: MOVED}})
        path, record = self.dir / "facts.json", self.dir / "record.json"
        path.write_text(json.dumps(facts))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cg.main([cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(self.contract_path()),
                            f"--{cc.ARG_SOURCE}", str(ORG), f"--{cg.ARG_RECORD}", str(record)])
        self.assertEqual(code, cc.PASS, out.getvalue())
        self.assertEqual(json.loads(record.read_text())[cg.FACT_CODE_REVIEW_TESTS], {GONE: MOVED})


class Diffs(Temp):
    git, repo, listed = judges.Diffs.git, judges.Diffs.repo, judges.Diffs.listed

    def test_the_list_names_a_removed_test_file(self):
        """removed-test-file, check 3: the list `test-changes.md` holds one line for a removed test file, with the
        count of its lines, and none for a removed file outside the test paths; the first line of the list names
        the removed files too."""
        repo = self.repo()
        self.git(repo, "rm", "-q", "src/app.py")
        self.git(repo, "commit", "-q", "-m", "a removed source file")
        lines = self.listed(repo)
        self.assertIn("lose a line, have a new name, or are removed", lines[0])
        self.assertIn("- tests/test_gone.py: removed, 2 deleted lines", lines)
        self.assertFalse([line for line in lines if "src/app.py" in line])
        lines = self.listed(self.repo_with('[checks]\ntest_paths = ["checks/**"]\n'))
        self.assertEqual(lines[1:], ["- checks/app_check.py: 1 deleted lines"])

    def repo_with(self, contract: str) -> Path:
        shutil.rmtree(self.dir / "repo")
        shutil.rmtree(self.dir / "out", ignore_errors=True)
        return self.repo(contract)


class Texts(unittest.TestCase):
    def test_the_skill_the_documents_and_the_version(self):
        """removed-test-file, check 4: the file of the judgments of the skill `change-review` holds the answer of
        a removed file and says who merges with each answer; the skill stays within its limit of lines; the
        contract document and the product document say the rule; the decisions hold the row E27, and C12 names
        it; both manifests name one version, 0.3.49 or later."""
        skill = ROOT / "charter-practices" / "skills" / "change-review"
        judgments = one_line((skill / "judgments.md").read_text())
        for part in ("loses a line, has a new name, or is removed", "`Test change: <path>: removed, its checks moved to <path>`",
                     "Read the removed file and the named file before you say so", "`keeps its checks` is no answer for it",
                     "A person merges such a change, and it is no finding"):
            with self.subTest(file="judgments.md", part=part):
                self.assertIn(part, judgments)
        self.assertLessEqual(len((skill / "SKILL.md").read_text().splitlines()), 40)
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ("loses a line, has a new name, or is removed", "`removed, its checks moved to <path>`",
                     "the named path is another file of `checks.test_paths` that the same change request adds, changes, or renames",
                     "Needs the version 0.3.49 of the core"):
            with self.subTest(file="contract.md", part=part):
                self.assertIn(part, contract)
        product = one_line((ROOT / "docs" / "product.md").read_text())
        self.assertIn("removes a test file only when the reviewer of the code says that its checks moved into a test file of the same change", product)
        self.assertNotIn("The verdict merges no change that removes a test.", product)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        row = [line for line in decisions.splitlines() if line.startswith("| E27 |")]
        self.assertEqual(len(row), 1)
        for part in ("removed, its checks moved to <path>", "code checks that part", "2026-12-06"):
            with self.subTest(file="decisions.md", part=part):
                self.assertIn(part, row[0])
        c12 = next(line for line in decisions.splitlines() if line.startswith("| C12 |"))
        self.assertIn("does not count as removed (E27)", c12)
        versions = [json.loads((ROOT / part / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for part in ("charter", "charter-practices")]
        self.assertEqual(len(set(versions)), 1, versions)
        self.assertGreaterEqual(tuple(int(n) for n in versions[0].split(".")), (0, 3, 49))


if __name__ == "__main__":
    unittest.main()
