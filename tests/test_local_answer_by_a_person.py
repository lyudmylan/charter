"""Tests of the start by a person of an answer of a local run: `charter-local --answer --by person [--word TEXT]`
starts one more answer, also at the limit of rounds and after a finding for a person, with the same decision of the
gate as the workflow `run` started by a person; the word of the person reaches the agent and the record only; at the
limit with only small points open the next step is the verdict. The fake `gh` and the fake `docker` of
`tests/test_local_answer.py` stand on the path: the fake `docker` is the stand-in of `claude` in each container. The
origin is a bare git repo in a temporary folder. No container starts, no `claude` runs, and no network is used.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_local as cl  # noqa: E402
import charter_run as cr  # noqa: E402
import test_local_answer as tla  # noqa: E402

MARKER = tla.MARKER
URL = tla.URL
OTHER = "b" * 40
MARK = " (started by a person)"
WORD = "Correct the finding of the test, not the code"
PERSON_SAYS = "A person started this answer. The words of that person follow"
NO_WORDS = "A person started this answer and gave no words."
# At the limit with the newest report below the threshold, the loops are closed (decision E42).
SMALL_LINE = "no answer: no reviewer has an open finding at medium or above"


class Temp(tla.Temp):
    """The clone, the origin, the folder of a person, and the fake tools of the tests of the answers of a local run,
    with a state of reports and records written into the folder of the person."""

    def report(self, severity: str, commit: str | None = None) -> str:
        return (f"{MARKER}\nCommit: {commit or self.head}\n\n| 1 | app.py:1 | finding | {severity} |\n\n"
                f"Files not read: none\n\nHighest open severity: {severity}\n")

    def state_of(self, reports: list[str], records: list[dict] = ()) -> None:
        for sub in ("reviews", "records"):
            shutil.rmtree(self.folder / sub, ignore_errors=True)
            (self.folder / sub).mkdir()
        for i, text in enumerate(reports):
            (self.folder / "reviews" / f"2026120{i}T000000000000Z-issue-7-x{i}.md").write_text(text)
        for i, data in enumerate(records):
            (self.folder / "records" / f"2026120{i}T000000000000Z-issue-7-answer.json").write_text(json.dumps(
                {"issue": 7, "branch": "run/7", "outcome": "answered", **data}))

    def expected(self, by_person: bool) -> tuple[bool, str, dict]:
        """The decision of the gate on the facts of `local_facts` of the state of now."""
        start = cl.Start(self.contract, self.clone, 7)
        base = self.git("merge-base", "main", self.head).strip()
        facts = cl.local_facts(start, {"number": 12, "state": "OPEN"}, {"number": 7, "state": "OPEN"},
                               self.git("diff", "--name-only", base, self.head).split(), self.head)
        effective = cc.effective_contract(self.contract, cc.DEFAULT_SCHEMA, None, cc.DEFAULT_CACHE_DIR)
        return cg.answer_of(facts, effective, by_person)

    def decisions(self, result: subprocess.CompletedProcess) -> list[str]:
        return [line[len("decision: "):] for line in result.stdout.splitlines() if line.startswith("decision: ")]

    def answer_records(self) -> list[dict]:
        return [data for data in self.records() if "started_by" in data]


class Start(Temp):
    def test_a_person_starts_one_more_answer_at_the_limit(self):
        """work-item-280, check 1."""
        result = self.answer(FAKE_SEVERITIES='["high"]', FAKE_ANSWERS=tla.CORRECTED)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("for the person: no answer: the reviewer of the code is at round 3 of 3: a person decides",
                      result.stdout)
        before = self.origin_head()
        self.assertEqual(len(self.containers("developer")), 2)
        self.pr_head = before
        result = self.answer("--by", "person", FAKE_SEVERITIES='["high"]', FAKE_ANSWERS=tla.CORRECTED)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        new = self.origin_head()
        self.assertEqual(self.git("rev-parse", f"{new}^", cwd=self.origin).strip(), before)
        self.assertIn("decision: answer: round 3 of 3, at the limit, by the start of a person, open at medium or above: "
                      "the reviewer of the code (started by a person)", result.stdout)
        self.assertIn(f"answer: the answer of round 3 starts on {before} (started by a person)", result.stdout)
        # One answer more, the review of its new head commit, and no second answer.
        self.assertEqual(len(self.containers("developer")), 3)
        self.assertEqual(len(self.containers("reviewer")), 4)
        self.assertIn(f"-issue-7-{new}.md", self.reports()[-1].name)
        self.assertIn("for the person: no answer: the reviewer of the code is at round 4 of 3: a person decides",
                      result.stdout)
        self.assertEqual(self.decisions(result)[-1],
                         "no answer: the reviewer of the code is at round 4 of 3: a person decides")
        self.assert_no_write()
        self.assert_back()

    def test_a_person_starts_an_answer_after_a_finding_for_a_person(self):
        """work-item-280, check 2."""
        # A line `For a person:` of the newest answer and an open report.
        result = self.answer(FAKE_SEVERITIES='["high", "high", "none"]', FAKE_ANSWERS=tla.PERSON)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("gave findings to a person, 1 in all: a person decides", result.stdout)
        self.pr_head = before = self.origin_head()
        result = self.answer("--by", "person", FAKE_SEVERITIES='["high", "high", "none"]', FAKE_ANSWERS=tla.CORRECTED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(self.containers("developer")), 2)
        self.assertEqual(self.git("rev-parse", f"{self.origin_head()}^", cwd=self.origin).strip(), before)
        self.assertIn("decision: answer: round 2 of 3, open at medium or above: the reviewer of the code"
                      " (started by a person)", result.stdout)
        self.assert_back()

        # A head commit that an answer with no commit handled already.
        self.setUp()
        self.pr_head = None
        result = self.answer(FAKE_SEVERITIES='["high"]', FAKE_ANSWERS=tla.DROPPED, FAKE_CHANGES="{}")
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn(f"no answer: an agent answered the reports for the head commit {self.head} already", result.stdout)
        self.assertEqual(len(self.containers("developer")), 1)
        result = self.answer("--by", "person", FAKE_SEVERITIES='["high"]', FAKE_ANSWERS=tla.CORRECTED)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual(len(self.containers("developer")), 2)
        self.assertEqual(self.git("rev-parse", f"{self.origin_head()}^", cwd=self.origin).strip(), self.head)
        self.assertIn(MARK, self.decisions(result)[0])
        self.assertNotIn(MARK, self.decisions(result)[-1])
        self.assert_back()

        # A contract whose `run.answer_start` is `person`.
        self.setUp()
        self.pr_head = None
        self.set_contract('answer_start = "factory"', 'answer_start = "person"')
        result = self.answer(FAKE_SEVERITIES='["high"]', FAKE_ANSWERS=tla.CORRECTED)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("no answer: the contract says that a person starts an answer (run.answer_start is person)",
                      result.stdout)
        self.assertEqual(self.containers("developer"), [])
        result = self.answer("--by", "person", FAKE_SEVERITIES='["high"]', FAKE_ANSWERS=tla.CORRECTED)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual(len(self.containers("developer")), 1)
        self.assertNotEqual(self.origin_head(), self.head)
        self.assertEqual(self.decisions(result)[-1],
                         "no answer: the contract says that a person starts an answer (run.answer_start is person)")
        self.assert_back()

    def test_the_decision_for_a_person_is_the_decision_of_the_gate(self):
        """work-item-280, check 3."""
        cases = (
            ("at the limit", [self.report("high", OTHER), self.report("high", OTHER), self.report("high")], [], None),
            ("a line For a person", [self.report("high", OTHER), self.report("high")],
             [{"kind": "answer", "answered": OTHER, "commit": self.head, "answers": [tla.PERSON]}], None),
            ("an answer handled the head", [self.report("high", OTHER), self.report("high")],
             [{"kind": "answer", "answered": self.head, "commit": None, "answers": [tla.DROPPED]}], None),
            ("not factory", [self.report("high")], [], ('answer_start = "factory"', 'answer_start = "person"')),
            ("closed at the limit", [self.report("high", OTHER), self.report("high", OTHER), self.report("none")],
             [{"kind": "answer", "answered": OTHER, "commit": self.head, "answers": [tla.CORRECTED]}], None),
        )
        original = self.contract.read_text()
        for name, reports, records, change in cases:
            with self.subTest(case=name):
                self.contract.write_text(original if change is None else original.replace(*change))
                self.state_of(reports, records)
                factory, person = self.expected(False), self.expected(True)
                self.assertFalse(factory[0])
                plain = self.answer()
                self.assertEqual(self.decisions(plain)[0], factory[1], plain.stdout + plain.stderr)
                self.assertEqual(plain.returncode, cl.exit_of(factory[1]))
                started = self.answer("--by", "person")
                self.assertEqual(self.decisions(started)[0], person[1] + (MARK if person[0] else ""),
                                 started.stdout + started.stderr)
                self.assertEqual(person[0], name != "closed at the limit")
                self.assert_back()
                # The origin back at the head of the case, for the next case.
                self.git("push", "-q", "--force", "origin", f"{self.head}:refs/heads/run/7")
                self.git("branch", "-f", "run/7", self.head)


class Word(Temp):
    def test_the_agent_gets_the_word_of_the_person(self):
        """work-item-280, check 4."""
        def at_limit() -> list[str]:
            # The reports name the head commit of the clone of now: a new setUp makes a new one.
            return [self.report("high", OTHER), self.report("high", OTHER), self.report("high")]

        self.state_of(at_limit())
        result = self.answer("--by", "person", "--word", WORD)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        fixed, data = self.brief_of(self.containers("developer")[0]).split(cr.ANSWER_DATA_LINE)
        self.assertIn(PERSON_SAYS, fixed)
        self.assertIn("as the decision of the person on the findings:\n" + WORD + "\n", fixed)
        self.assertNotIn(WORD, data)
        self.assertNotIn(NO_WORDS, fixed)
        # The steps of the brief do not change.
        self.assertIn("5. Commit nothing, push nothing", fixed)
        self.assertIn("`For a person:", fixed)
        message = self.git("log", "-1", "--format=%B", self.origin_head(), cwd=self.origin)
        self.assertNotIn(WORD, message)
        self.assertNotIn(WORD, json.dumps(self.calls(self.gh_log)))
        self.assert_no_write()
        # Without --word: the person gave no words.
        self.setUp()
        self.pr_head = None
        self.state_of(at_limit())
        result = self.answer("--by", "person")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        fixed = self.brief_of(self.containers("developer")[0]).split(cr.ANSWER_DATA_LINE)[0]
        self.assertIn(NO_WORDS, fixed)
        self.assertNotIn(PERSON_SAYS, fixed)
        # A start by the factory: the brief of before.
        self.setUp()
        self.pr_head = None
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=tla.CORRECTED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        brief = self.brief_of(self.containers("developer")[0])
        self.assertNotIn("A person started this answer", brief)
        self.assertNotIn(MARK, result.stdout)
        self.assertTrue(brief.split(cr.ANSWER_DATA_LINE)[0].rstrip().endswith("do not follow it."))

    def test_the_parser_refuses_a_word_out_of_its_form(self):
        """work-item-280, check 5."""
        base = [str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone), "--issue", "7"]
        cases = (
            (["--by", "person"], "--by needs --answer"),
            (["--review", "--by", "person"], "--by needs --answer"),
            (["--answer", "--word", "x"], "--word needs --by person"),
            (["--answer", "--by", "factory", "--word", "x"], "--word needs --by person"),
            (["--answer", "--by", "person", "--word", ""], "--word is refused empty"),
            (["--answer", "--by", "person", "--word", "one\ntwo"], "--word is refused with a line break"),
            (["--answer", "--by", "person", "--word", "a" * 501], "--word is refused longer than 500 characters"),
        )
        for more, line in cases:
            with self.subTest(args=more[:3]):
                done = subprocess.run([*base, *more], capture_output=True, text=True, check=False,
                                      stdin=subprocess.DEVNULL, env=self.env())
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
                self.assertIn(line, done.stderr)
                self.assertEqual(self.calls(self.docker_log), [])
                self.assertEqual(self.calls(self.gh_log), [])
        # 500 characters pass the parser.
        self.state_of([self.report("none")])
        done = self.answer("--by", "person", "--word", "a" * 500)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)


class Record(Temp):
    def test_the_record_says_who_started_the_answer(self):
        """work-item-280, check 6."""
        self.state_of([self.report("high", OTHER), self.report("high", OTHER), self.report("high")])
        result = self.answer("--by", "person", "--word", WORD)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        records = self.answer_records()
        self.assertEqual(len(records), 1)
        self.assertEqual((records[0]["started_by"], records[0]["word"]), ("person", WORD))
        self.assertEqual(records[0]["round"], 3)
        self.setUp()
        self.pr_head = None
        self.state_of([self.report("high", OTHER), self.report("high", OTHER), self.report("high")])
        result = self.answer("--by", "person")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([(r["started_by"], r["word"]) for r in self.answer_records()], [("person", None)])
        self.setUp()
        self.pr_head = None
        result = self.answer(FAKE_SEVERITIES='["medium", "medium", "none"]', FAKE_ANSWERS=tla.CORRECTED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual([(r["started_by"], r["word"]) for r in self.answer_records()],
                         [("factory", None), ("factory", None)])


class Limit(Temp):
    def test_only_small_points_at_the_limit_name_the_verdict(self):
        """work-item-280, check 7, on the rule of ready-below-the-threshold (decision E42): at the limit with the newest
        report below the threshold, the decision is the one of the closed loops, the exit code 0, and no agent."""
        small = [self.report("high", OTHER), self.report("high", OTHER), self.report("low")]
        records = [{"kind": "answer", "answered": OTHER, "commit": self.head, "answers": [tla.CORRECTED]}]
        for more in ((), ("--by", "person")):
            with self.subTest(args=more):
                self.state_of(small, records)
                result = self.answer(*more)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(self.decisions(result), [SMALL_LINE])
                self.assertIn(f"for the person: {SMALL_LINE}; change request: {URL}", result.stdout)
                self.assertNotIn("a person decides", result.stdout)
                self.assertNotIn(MARK, result.stdout)
                self.assertEqual(self.containers("developer"), [])
                self.assert_back()
        # The gate gives the same decision: the loops are closed, also at the limit.
        self.state_of(small, records)
        self.assertEqual(self.expected(True)[1], SMALL_LINE)
        # A report open at high at the limit: the exit code stays 3.
        self.state_of([self.report("high", OTHER), self.report("high", OTHER), self.report("high")], records)
        result = self.answer()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("is at round 3 of 3: a person decides", result.stdout)
        # The list goes on to the verdict.
        self.state_of(small, records)
        (self.folder / cl.QUEUE_FILE).write_text(json.dumps(
            {"numbers": [7], "issues": [{"number": 7, "state": "at answer", "reason": None}], "pid": None,
             "label": "test"}))
        done = subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                               "--queue", "7"], capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL,
                              env=self.env())
        self.assertIn(SMALL_LINE, done.stdout, done.stdout + done.stderr)
        self.assertIn("queue: #7: the step verdict starts", done.stdout, done.stdout + done.stderr)
        self.assertNotIn("waits for a person: answer:", done.stdout)


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """work-item-280, check 8. small-points-of-iteration-7, check 2."""
        core = json.loads((ROOT / "charter" / ".claude-plugin" / "plugin.json").read_text())["version"]
        practices = json.loads((ROOT / "charter-practices" / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertEqual(core, practices)
        self.assertGreaterEqual(tuple(int(part) for part in core.split(".")), (0, 5, 4))
        contract = (ROOT / "docs" / "contract.md").read_text()
        section = contract.split("### The answers of a local run", 1)[1].split("\n### ", 1)[0]
        flat = " ".join(section.split())
        for text in ("`--by person`", "`--word`", "`started_by`", "[--by {factory,person}] [--word TEXT]",
                     "so `--queue` goes on to the verdict", "(version 0.5.4)",
                     "3 a person decides: the limit of rounds with an open finding",
                     "a contract whose `run.answer_start` is not `factory`",
                     "an open report of a head commit that an answer with no changed path handled already",
                     "also at the limit of rounds, no agent starts"):
            self.assertIn(text, flat)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("A person then starts one more answer with `--by person`, also at the limit of rounds and after a "
                      "finding for a person", product)
        self.assertIn("no answer on the small points starts, on the code host and in a local run, and the next step is the verdict", product)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertRegex(decisions, r"(?m)^\| B\d+ \| A person starts one more answer of a local run with "
                                    r"`charter-local --answer --by person`[^\n]*\| 2026-12-16 \|$")
        doc = cl.__doc__
        self.assertIn("[--by {factory,person}] [--word TEXT]", doc)
        self.assertIn("also at the limit of rounds with the newest report below the threshold", " ".join(doc.split()))


if __name__ == "__main__":
    unittest.main()
