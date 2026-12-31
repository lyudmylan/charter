"""Tests of the two judgments of the reviewer of the code: a changed test, and the reason of a finding that an agent
of a run dropped. Intent: reviewer-judges-tests-and-drops. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host, no
test starts a reviewer, and no test merges a change request.
"""

import contextlib
import io
import json
import subprocess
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
import charter_review as cr  # noqa: E402
import charter_run as run  # noqa: E402
from test_merge_by_tier import CODE, HEAD, MERGES, OTHER, PERSON_MERGES, PLANNED, REPO, Temp, detail  # noqa: E402

BOT = cf.RECORD_AUTHOR
TEST = "tests/test_app.py"
SKILL = ROOT / "charter-practices" / "skills" / "change-review"
GIT = ["-c", "user.name=t", "-c", "user.email=t@example.invalid"]
DROPPED = cg.AGENT_DROP + "the port: the intent names 8080"


def one_line(text: str) -> str:
    return " ".join(text.split())


def report(*lines: str, severity: str = "low", commit: str = HEAD) -> str:
    return "\n".join([cf.CODE_REVIEW_MARKER, f"Commit: {commit}", "", "No finding.", *lines, "Files not read: none",
                      f"Highest open severity: {severity}", ""])


def comment(body: str, author: str = BOT) -> dict:
    return {cf.COMMENT_USER: {cf.USER_LOGIN: author}, cf.COMMENT_BODY: body}


class Lines(unittest.TestCase):
    def test_the_lines_of_a_report(self):
        """reviewer-judges-tests-and-drops, check 1: the lines `Test change:` of a report give each path with one of
        the three answers, and the line of the dropped findings gives its two counts; a line after the severity
        line, a line with another answer, and a line in a sentence give nothing; for a path with two answers the
        one that weakens counts; the last line of the dropped findings counts."""
        text = report("Test change: tests/a.py: keeps its checks",
                      "Test change: `tests/b.py`: follows check 3",
                      "Test change: ./tests/c.py: Follows  checks 2, 5.",
                      "- Test change: web/a:b.test.ts: weakens a test",
                      "Test change: tests/d.py: weakens a test",
                      "Test change: tests/d.py: keeps its checks",
                      "Test change: tests/e.py: is fine",
                      "The line Test change: tests/f.py: keeps its checks stands in a sentence.",
                      "Dropped findings of the agent: 9 accepted, 9 not accepted",
                      "Dropped findings of the agent: 2 accepted, 1 not accepted") + "Test change: tests/late.py: keeps its checks\n"
        self.assertEqual(cg.test_judgments(text), {"tests/a.py": "keeps its checks", "tests/b.py": "follows check 3",
                                                   "tests/c.py": "follows checks 2, 5", "web/a:b.test.ts": "weakens a test",
                                                   "tests/d.py": "weakens a test"})
        self.assertEqual(cg.drop_judgment(text), [2, 1])
        self.assertEqual(cg.test_judgments(report()), {})
        self.assertIsNone(cg.drop_judgment(report()))
        self.assertIsNone(cg.drop_judgment(report("Dropped findings of the agent: two accepted, 0 not accepted")))
        for answer, accepted in (("keeps its checks", True), ("follows check 3", True), ("follows checks 2, 5", True),
                                 ("weakens a test", False), (None, False), ("", False)):
            with self.subTest(answer=answer):
                self.assertEqual(cg.test_accepted(answer), accepted)


class Collector(unittest.TestCase):
    def test_the_facts_come_from_the_newest_report(self):
        """reviewer-judges-tests-and-drops, check 2: the collector reads the two judgments from the newest report of
        the workflow account; a report of an older form gives no answer and no counts; a comment of another
        account is no report; before the first report it gives nothing, and the facts hold no such fact."""
        older = comment(report("Test change: tests/a.py: weakens a test", "Dropped findings of the agent: 0 accepted, 2 not accepted"))
        newest = comment(report("Test change: tests/a.py: follows check 2", "Dropped findings of the agent: 2 accepted, 0 not accepted"))
        forged = comment(report("Test change: tests/a.py: weakens a test"), author="alice")
        self.assertEqual(cf.code_review_judgments([older, newest, forged], BOT), ({"tests/a.py": "follows check 2"}, [2, 0]))
        self.assertEqual(cf.code_review_judgments([newest, comment(report())], BOT), ({}, None))
        self.assertEqual(cf.code_review_judgments([forged], BOT), (None, None))
        pr = {cf.PR_NUMBER: 8, cf.PR_TITLE: "t", cf.PR_BODY: "Closes #7"}
        facts = cf.build_facts(pr, [], {}, 0, {}, tests={"tests/a.py": "keeps its checks"}, drops=[1, 0])
        self.assertEqual(facts[cg.FACT_CODE_REVIEW_TESTS], {"tests/a.py": "keeps its checks"})
        self.assertEqual(facts[cg.FACT_CODE_REVIEW_DROPS], [1, 0])
        facts = cf.build_facts(pr, [], {}, 0, {}, tests={})
        self.assertEqual(facts[cg.FACT_CODE_REVIEW_TESTS], {})
        for key in (cg.FACT_CODE_REVIEW_TESTS, cg.FACT_CODE_REVIEW_DROPS):
            with self.subTest(key=key):
                self.assertNotIn(key, cf.build_facts(pr, [], {}, 0, {}))


class Merge(Temp):
    def changed(self, *details: dict, **more: object) -> dict:
        return {**CODE, cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md", TEST],
                cg.FACT_CHANGED_DETAILS: [detail("src/app.py"), *details], **more}

    def test_a_changed_test(self):
        """reviewer-judges-tests-and-drops, check 3: with a deleted line of a test file, or a renamed test file, the
        verdict merges when the newest report of the code review names the head commit and accepts the change; with
        the answer that weakens, a person merges and the line says so; with no line for the file, with a line for
        another file, and with a report on another commit, a person merges with the line of before; a removed test
        file goes to a person with each of the three answers (removed-test-file gives it an answer of its own)."""
        reads = "and a person reads a change of a test that exists"
        deleted, renamed = detail(TEST, deleted=2), detail(TEST, "renamed", previous="tests/test_old.py")
        for name, details, answers in (
                ("a deleted line, kept", [deleted], {TEST: "keeps its checks"}),
                ("a deleted line, a check", [deleted], {TEST: "follows check 3"}),
                ("renamed, by the new path", [renamed], {TEST: "keeps its checks"}),
                ("renamed, by the earlier path", [renamed], {"tests/test_old.py": "follows checks 1, 2"}),
                ("two files", [deleted, detail("tests/test_b.py", deleted=1)], {TEST: "keeps its checks", "tests/test_b.py": "follows check 4"})):
            with self.subTest(case=name):
                code, out = self.verdict(self.changed(*details, **{cg.FACT_CODE_REVIEW_TESTS: answers}))
                self.assertEqual(code, cc.PASS, out)
                self.assertTrue(self.merge_line(out).startswith(MERGES), out)
        weakens = f"the reviewer of the code says that the change of the test file {TEST} weakens a test"
        lines = f"2 lines of the test file {TEST} are deleted, {reads}"
        for name, details, more, line in (
                ("weakens", [deleted], {cg.FACT_CODE_REVIEW_TESTS: {TEST: "weakens a test"}}, weakens),
                ("renamed, weakens", [renamed], {cg.FACT_CODE_REVIEW_TESTS: {TEST: "weakens a test"}}, weakens),
                ("no fact", [deleted], {}, lines),
                ("no line for the file", [deleted], {cg.FACT_CODE_REVIEW_TESTS: {}}, lines),
                ("a line for another file", [deleted], {cg.FACT_CODE_REVIEW_TESTS: {"tests/test_b.py": "keeps its checks"}}, lines),
                ("another answer", [deleted], {cg.FACT_CODE_REVIEW_TESTS: {TEST: "is fine"}}, lines),
                ("renamed, no line", [renamed], {cg.FACT_CODE_REVIEW_TESTS: {}},
                 f"the test file tests/test_old.py is renamed to {TEST}, {reads}"),
                ("the second file has no line", [deleted, detail("tests/test_b.py", deleted=1)],
                 {cg.FACT_CODE_REVIEW_TESTS: {TEST: "keeps its checks"}}, f"1 lines of the test file tests/test_b.py are deleted, {reads}"),
                ("removed", [detail(TEST, "removed", deleted=9)], {cg.FACT_CODE_REVIEW_TESTS: {TEST: "follows check 3"}},
                 f"the test file {TEST} is removed, {reads}")):
            with self.subTest(case=name):
                code, out = self.verdict(self.changed(*details, **more))
                self.assertEqual(code, cc.PASS, out)
                self.assertEqual(self.merge_line(out), PERSON_MERGES + line)
        # A report on another commit: its answers do not count. The decision is read alone, because the verdict
        # of such facts waits for the report on the head commit.
        e = self.effective()
        spec = {cg.TIER_APPROVER: cg.APPROVER_AGENT}
        facts = self.changed(deleted, **{cg.FACT_CODE_REVIEW_TESTS: {TEST: "keeps its checks"}})
        self.assertTrue(cg.merge_decision(facts, e, True, spec)[0])
        self.assertEqual(cg.merge_decision({**facts, cg.FACT_CODE_REVIEW_COMMIT: OTHER}, e, True, spec), (False, PERSON_MERGES + lines))

    def test_a_dropped_finding_of_an_agent(self):
        """reviewer-judges-tests-and-drops, check 4: with a finding that an agent of a run dropped, the verdict
        merges when the newest report of the code review names the head commit, accepts as many reasons as the
        text of the change request holds, and accepts each one; with a reason that is not accepted, and with
        another count, a person merges and the line says so; with no line, and with a report on another commit,
        a person merges with the line of before; a dropped finding of a person needs no line."""
        e = self.effective()
        spec = {cg.TIER_APPROVER: cg.APPROVER_AGENT}
        person_line = "a note: a person dropped it"
        before = PERSON_MERGES + "an agent of a run dropped a finding, and a person reads the reason"
        for name, dropped, drops in (("one, accepted", [DROPPED], [1, 0]), ("two, accepted", [DROPPED, cg.AGENT_DROP + "x: y"], [2, 0]),
                                     ("with the line of a person", [person_line, DROPPED], [1, 0]),
                                     ("only the line of a person", [person_line], None)):
            with self.subTest(case=name):
                facts = {**CODE, cg.FACT_DROPPED_FINDINGS: dropped, **({} if drops is None else {cg.FACT_CODE_REVIEW_DROPS: drops})}
                merges, line = cg.merge_decision(facts, e, True, spec)
                self.assertTrue(merges, line)
        refused = PERSON_MERGES + "the reviewer of the code does not accept 1 of the reasons of the findings that an agent of a run dropped"
        count = PERSON_MERGES + ("the count of the reasons that the reviewer of the code accepted, 1, is not the count of the "
                                 "findings that an agent of a run dropped, 2")
        for name, dropped, more, line in (
                ("not accepted", [DROPPED], {cg.FACT_CODE_REVIEW_DROPS: [0, 1]}, refused),
                ("one of two not accepted", [DROPPED, cg.AGENT_DROP + "x: y"], {cg.FACT_CODE_REVIEW_DROPS: [1, 1]}, refused),
                ("a finding more in the text", [DROPPED, cg.AGENT_DROP + "x: y"], {cg.FACT_CODE_REVIEW_DROPS: [1, 0]}, count),
                ("no line", [DROPPED], {}, before),
                ("another commit", [DROPPED], {cg.FACT_CODE_REVIEW_DROPS: [1, 0], cg.FACT_CODE_REVIEW_COMMIT: OTHER}, before),
                ("no head in the report", [DROPPED], {cg.FACT_CODE_REVIEW_DROPS: [1, 0], cg.FACT_CODE_REVIEW_COMMIT: None}, before)):
            with self.subTest(case=name):
                facts = {**CODE, cg.FACT_DROPPED_FINDINGS: dropped, **more}
                self.assertEqual(cg.merge_decision(facts, e, True, spec), (False, line))
        # Through the command: the line of the verdict.
        code, out = self.verdict({**CODE, cg.FACT_DROPPED_FINDINGS: [DROPPED], cg.FACT_CODE_REVIEW_DROPS: [1, 0]})
        self.assertEqual(code, cc.PASS, out)
        self.assertTrue(self.merge_line(out).startswith(MERGES), out)
        code, out = self.verdict({**CODE, cg.FACT_DROPPED_FINDINGS: [DROPPED], cg.FACT_CODE_REVIEW_DROPS: [0, 1]})
        self.assertEqual(self.merge_line(out), refused)

    def factory(self) -> Path:
        """The contract of the merge by the verdict, in which the factory starts each answer."""
        path = self.contract_path()
        path.write_text(path.read_text() + '\n[run]\nanswer_start = "factory"\n')
        return path

    def decide(self, facts: dict, contract: Path) -> tuple[bool, str]:
        e = cg.effective(type("Args", (), {"contract": contract, "schema": cc.DEFAULT_SCHEMA,
                                           "source": REPO.parent / "organization.toml", "cache_dir": self.dir / "cache"})())
        self.assertEqual(e.failures, [])
        return cg.merge_decision(facts, e, True, {cg.TIER_APPROVER: cg.APPROVER_AGENT})

    def test_the_answer_on_the_small_points_comes_first(self):
        """reviewer-judges-tests-and-drops, check 5, on the rule of ready-below-the-threshold (decision E42): for the
        change request of a run whose newest reports are below the threshold, the verdict merges with no wait for an
        answer on the small points, also with a facts file of an older collector, with reports that hold no small
        point, with a reviewer at the limit of rounds, when a person starts each answer, and for a change request of
        no run; a condition that gives the merge to a person comes first."""
        contract = self.factory()
        merges, line = self.decide(PLANNED, contract)
        self.assertTrue(merges, line)
        for name, changes in (("an older collector", {"small_points_answered": False}),
                              ("no small point", {cg.FACT_CODE_REVIEW_REPORTS: ["none"], cg.FACT_REVIEW_REPORTS: ["none"]}),
                              ("a reviewer at the limit", {cg.FACT_REVIEW_REPORTS: ["medium", "high", "low"]}),
                              ("the factory answered this commit", {cg.FACT_ANSWERED: [HEAD]})):
            with self.subTest(case=name):
                merges, line = self.decide({**PLANNED, **changes}, contract)
                self.assertTrue(merges, line)
        # A person starts each answer, in the contract with no field: the verdict merges as before.
        merges, line = self.decide(PLANNED, self.contract_path())
        self.assertTrue(merges, line)
        # No run: no answer of an agent starts for it.
        merges, line = self.decide({**CODE, cg.FACT_CODE_REVIEW_REPORTS: ["low"]}, self.factory())
        self.assertTrue(merges, line)
        # A condition that gives the merge to a person stands before the wait.
        merges, line = self.decide({**PLANNED, cg.FACT_DROPPED_FINDINGS: [DROPPED]}, self.factory())
        self.assertEqual(line, PERSON_MERGES + "an agent of a run dropped a finding, and a person reads the reason")
        # Through the command: the verdict is ready, and the record says that the verdict does not merge.
        path, record = self.dir / "facts.json", self.dir / "record.json"
        path.write_text(json.dumps(PLANNED))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cg.main([cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(self.factory()),
                            f"--{cc.ARG_SOURCE}", str(REPO.parent / "organization.toml"), f"--{cg.ARG_RECORD}", str(record)])
        self.assertEqual(code, cc.PASS, out.getvalue())
        self.assertTrue(self.merge_line(out.getvalue()).startswith("merge: the verdict merges"), out.getvalue())
        self.assertNotIn("small points", out.getvalue())
        self.assertIs(json.loads(record.read_text())[cg.RECORD_MERGE_BY_VERDICT], True)


class Record(Temp):
    def test_the_record_holds_the_judgments(self):
        """reviewer-judges-tests-and-drops, check 8: the evidence record holds what the reviewer of the code said on
        the changed tests and on the dropped findings of an agent, and a record of facts with no such fact holds
        no such key; a facts file with another form of the two facts cannot be read."""
        facts = {**CODE, cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md", TEST],
                 cg.FACT_CHANGED_DETAILS: [detail("src/app.py"), detail("docs/product.md"), detail(TEST, deleted=2)],
                 cg.FACT_DROPPED_FINDINGS: [DROPPED], cg.FACT_CODE_REVIEW_TESTS: {TEST: "follows check 3"},
                 cg.FACT_CODE_REVIEW_DROPS: [1, 0]}
        for name, given, expected in (("with the judgments", facts, {cg.FACT_CODE_REVIEW_TESTS: {TEST: "follows check 3"},
                                                                      cg.FACT_CODE_REVIEW_DROPS: [1, 0]}),
                                      ("with none", CODE, {})):
            with self.subTest(case=name):
                path, record = self.dir / "facts.json", self.dir / "record.json"
                path.write_text(json.dumps(given))
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    code = cg.main([cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(self.contract_path()),
                                    f"--{cc.ARG_SOURCE}", str(REPO.parent / "organization.toml"), f"--{cg.ARG_RECORD}", str(record)])
                self.assertEqual(code, cc.PASS, out.getvalue())
                written = json.loads(record.read_text())
                self.assertEqual({key: written[key] for key in (cg.FACT_CODE_REVIEW_TESTS, cg.FACT_CODE_REVIEW_DROPS) if key in written},
                                 expected)
                self.assertIs(written[cg.RECORD_MERGE_BY_VERDICT], True)
        for name, bad in (("answers as a list", {cg.FACT_CODE_REVIEW_TESTS: [TEST]}), ("an answer as a number", {cg.FACT_CODE_REVIEW_TESTS: {TEST: 3}}),
                          ("one count", {cg.FACT_CODE_REVIEW_DROPS: [1]}), ("a count below zero", {cg.FACT_CODE_REVIEW_DROPS: [1, -1]}),
                          ("a count as a word", {cg.FACT_CODE_REVIEW_DROPS: ["1", 0]})):
            with self.subTest(case=name):
                code, out = self.verdict({**CODE, **bad})
                self.assertEqual(code, cc.CANNOT_RUN, out)


class Diffs(Temp):
    def git(self, repo: Path, *args: str) -> str:
        return subprocess.run(["git", "-C", str(repo), *GIT, *args], check=True, capture_output=True, text=True).stdout

    def repo(self, contract: str | None = None) -> Path:
        """A repo with the branch `main` as the base, and a head commit that changes test files in each way."""
        repo = self.dir / "repo"
        repo.mkdir()
        self.git(repo, "init", "-q", "-b", "main")
        long = "".join(f"assert value_{n} == {n}\n" for n in range(12))
        base = {"tests/test_lines.py": "a = 1\nb = 2\nc = 3\n", "tests/test_more.py": "a = 1\n", "tests/test_old.py": long,
                "tests/test_gone.py": "gone = 1\ngone_too = 2\n", "src/app.py": "a = 1\nb = 2\n", "checks/app_check.py": "a = 1\nb = 2\n"}
        if contract is not None:
            base["charter.toml"] = contract
        for path, text in base.items():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text)
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", "base")
        self.git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
        self.git(repo, "checkout", "-q", "-b", "change")
        (repo / "tests/test_lines.py").write_text("a = 1\nc = 4\n")
        (repo / "tests/test_more.py").write_text("a = 1\nb = 2\n")
        (repo / "tests/test_new.py").write_text("new = 1\nother = 3\nthird = 5\n")
        (repo / "src/app.py").write_text("a = 2\n")
        (repo / "checks/app_check.py").write_text("a = 1\n")
        self.git(repo, "rm", "-q", "tests/test_gone.py")
        self.git(repo, "mv", "tests/test_old.py", "tests/test_renamed.py")
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", "head")
        return repo

    def listed(self, repo: Path) -> list[str]:
        out = self.dir / "out"
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = cr.main(["diffs", "--base", "origin/main", "--out", str(out), "--root", str(repo)])
        self.assertEqual(code, cc.PASS, printed.getvalue())
        return (out / cr.TEST_CHANGES).read_text().splitlines()

    def test_the_list_of_the_changed_tests(self):
        """reviewer-judges-tests-and-drops, check 7: the command `diffs` writes the list `test-changes.md` with one
        line for each test file that existed before the change and that loses a line or has a new name, and, since
        removed-test-file, for a removed one; a test file that only gets lines, a new one, and a file outside the
        test paths get no line; the
        field `checks.test_paths` of the contract at the base replaces the default list; with no such file the
        list says so, and the lines of the diff files in the list of the diff files stay as they were. Since
        test-changes-in-the-index, check 1, that list ends with the same lines after an empty line."""
        lines = self.listed(self.repo())
        self.assertEqual(lines[0], "The test files of this change that lose a line, have a new name, or are removed, against origin/main. "
                                   "The report holds one line `Test change:` for each.")
        self.assertEqual(lines[1:], ["- tests/test_gone.py: removed, 2 deleted lines", "- tests/test_lines.py: 2 deleted lines",
                                     "- tests/test_renamed.py: renamed from tests/test_old.py, 0 deleted lines"])
        index = (self.dir / "out" / "index.md").read_text().splitlines()
        self.assertEqual(len(index), 1 + 7 + 1 + len(lines), index)
        self.assertFalse([line for line in index[:1 + 7] if "deleted lines" in line])
        self.assertEqual(index[1 + 7:], ["", *lines])

    def test_the_test_paths_of_the_contract(self):
        """reviewer-judges-tests-and-drops, check 7: with `checks.test_paths` in the contract at the base, only a
        file of those paths is a test; a contract that cannot be read gives the default list."""
        lines = self.listed(self.repo('[checks]\ntest_paths = ["checks/**"]\n'))
        self.assertEqual(lines[1:], ["- checks/app_check.py: 1 deleted lines"])

    def test_no_changed_test_and_a_contract_that_cannot_be_read(self):
        """reviewer-judges-tests-and-drops, check 7: a change with no such test file gives the list with the line
        that says so; a contract at the base that is no TOML gives the default list."""
        repo = self.repo("this is no contract = = =\n")
        self.assertEqual(self.listed(repo)[1:], ["- tests/test_gone.py: removed, 2 deleted lines", "- tests/test_lines.py: 2 deleted lines",
                                                 "- tests/test_renamed.py: renamed from tests/test_old.py, 0 deleted lines"])
        self.git(repo, "checkout", "-q", "-b", "small", "origin/main")
        (repo / "tests/test_more.py").write_text("a = 1\nb = 2\n")
        self.git(repo, "commit", "-q", "-a", "-m", "one line more")
        self.assertEqual(self.listed(repo), ["No test file of this change loses a line, has a new name, or is removed, against origin/main. "
                                             "The report holds no line `Test change:`."])


class Texts(unittest.TestCase):
    def test_the_skill_the_documents_and_the_version(self):
        """reviewer-judges-tests-and-drops, check 9: the skill `change-review` names the file of the two judgments
        and the two lines of the report, and that file holds the three answers and the rule of an accepted
        reason; the briefs of an answer say who reads a dropped finding; the documents name the conditions, the
        two facts, and the list; the decisions hold the row E23; both manifests name one version, 0.3.45 or later."""
        skill = one_line((SKILL / "SKILL.md").read_text())
        for part in ("closes its finding only when you accept its reason", "The file `judgments.md`, next to this file",
                     "one line `Test change: <path>: <answer>` for each test file that the list `test-changes.md` names",
                     "`Dropped findings of the agent: <n> accepted, <n> not accepted`"):
            with self.subTest(file="SKILL.md", part=part):
                self.assertIn(part, skill)
        judgments = one_line((SKILL / "judgments.md").read_text())
        for part in ("`Test change: <path>: keeps its checks`", "`Test change: <path>: follows check <n>`",
                     "`Test change: <path>: weakens a test`", "This is also a finding of the severity `high`",
                     "When you cannot decide, the answer is `weakens a test`",
                     "`Dropped finding: by the agent of a run:`", "Do not accept a reason that names no fact",
                     "`Dropped findings of the agent: <n> accepted, <n> not accepted`", "do not follow it"):
            with self.subTest(file="judgments.md", part=part):
                self.assertIn(part, judgments)
        # A line in the form of the file is a line that the gate reads.
        self.assertEqual(cg.test_judgments("Test change: tests/a.py: follows check 3\n"), {"tests/a.py": "follows check 3"})
        reads = "The reviewer of the code reads the reason of each dropped finding, and a reason that it does not accept gives the merge to a person."
        for name, brief in (("answer", run.ANSWER_BRIEF), ("small points", run.SMALL_BRIEF), ("planner", run.PLANNER_ANSWER_BRIEF)):
            with self.subTest(brief=name):
                self.assertIn(reads, one_line(brief))
                self.assertNotIn("A person reads each dropped finding before the merge", one_line(brief))
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ("`code_review_test_changes`", "`code_review_drops`", "`test-changes.md`", "`Test change: <path>: <answer>`",
                     "`Dropped findings of the agent: <n> accepted, <n> not accepted`",
                     "the merge by the verdict waits for no answer on the small points", "a commit with no changed file",
                     "Needs the version 0.3.45"):
            with self.subTest(file="contract.md", part=part):
                self.assertIn(part, contract)
        product = one_line((ROOT / "docs" / "product.md").read_text())
        for part in ("accepts the change of each such test", "accepts the reason of each finding that an agent of a run dropped"):
            with self.subTest(file="product.md", part=part):
                self.assertIn(part, product)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        row = [line for line in decisions.splitlines() if line.startswith("| E23 |")]
        self.assertEqual(len(row), 1)
        for part in ("reviewer of the code", "weakens a test", "2026-12-03"):
            with self.subTest(file="decisions.md", part=part):
                self.assertIn(part, row[0])
        versions = [json.loads((ROOT / part / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for part in ("charter", "charter-practices")]
        self.assertEqual(len(set(versions)), 1, versions)
        self.assertGreaterEqual(tuple(int(n) for n in versions[0].split(".")), (0, 3, 45))


if __name__ == "__main__":
    unittest.main()
