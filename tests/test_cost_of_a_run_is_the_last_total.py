"""Tests of work-item-322: the cost in the record of a run of several parts is the last total that the agent reports,
and no part is counted two times. Each result of one output carries the running total of the cost of the whole call,
so the reader takes the last value above zero; over more outputs, one for each start of an agent, the cost is the sum.
The turns and the duration stay the sums over each result. The stand-in tools of the tests of the local run (fake `gh`,
fake `docker` behind the wrapper of `tests/test_real_numbers_of_a_run.py`) stand on the path. No model, no network,
and no code host.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_facts_github as cf  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_run as cr  # noqa: E402
import test_local_run as lr  # noqa: E402
import test_real_numbers_of_a_run as rn  # noqa: E402

COMMIT = "b" * 40
SYSTEM = {"type": "system", "subtype": "init"}
ASSISTANT = {"type": "assistant", "message": {"content": []}}


def result(turns: int, ms: int, cost: object = None, models: dict | None = None, text: str = "A part.") -> dict:
    data = {"type": "result", "subtype": "success", "is_error": False, "result": text, "num_turns": turns,
            "duration_ms": ms}
    if cost is not None:
        data["total_cost_usd"] = cost
    if models is not None:
        data["modelUsage"] = models
    return data


# Two parts of one call: the second result holds the running total of the cost, 0.30 after 0.10.
FIRST = result(3, 4000, 0.10, {"claude-haiku-5-5": {"costUSD": 0.10}, "claude-opus-5-5": {"costUSD": 0.0}},
               "The first part.")
SECOND = result(5, 6000, 0.30, {"claude-opus-5-5": {"costUSD": 0.20}}, "The second part.")


def lines_of(*messages: dict) -> str:
    return "".join(json.dumps(message) + "\n" for message in messages)


def run_cli(*argv: str) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = cr.main(list(argv))
    return code, out.getvalue()


class Cost(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def file(self, name: str, text: str) -> Path:
        path = self.dir / name
        path.write_text(text)
        return path

    def test_the_cost_of_one_output_is_its_last_total(self):
        """work-item-322, check 1."""
        forms = {
            "a list of messages": json.dumps([SYSTEM, FIRST, ASSISTANT, SECOND]),
            "lines of stream-json": lines_of(SYSTEM, FIRST, ASSISTANT, SECOND),
            "lines with a cut last line": lines_of(SYSTEM, FIRST, ASSISTANT, SECOND) + '{"type": "resu',
        }
        for form, text in forms.items():
            with self.subTest(form=form):
                whole = cr.agent_result(self.file("agent.json", text))
                self.assertAlmostEqual(whole["total_cost_usd"], 0.30)
                self.assertEqual((whole["num_turns"], whole["duration_ms"]), (8, 10000))
                self.assertEqual(whole["result"], "The second part.")
                # The union of the names, with the values of the last result that names each.
                self.assertEqual(whole["modelUsage"], {"claude-haiku-5-5": {"costUSD": 0.10},
                                                       "claude-opus-5-5": {"costUSD": 0.20}})
        cases = {
            "a last result with a cost of zero": ([FIRST, result(2, 1000, 0)], 0.10),
            "a last result with no cost": ([FIRST, result(2, 1000)], 0.10),
            "a last result whose cost is no number": ([FIRST, result(2, 1000, "0.9")], 0.10),
            "three results, the middle one the last above zero": ([FIRST, SECOND, result(1, 10, 0.0)], 0.30),
            "each result with zero": ([result(1, 10, 0), result(2, 20, 0.0)], 0),
            "no result with a cost": ([result(1, 10), result(2, 20)], None),
        }
        for case, (results, cost) in cases.items():
            with self.subTest(case=case):
                path = self.file("case.json", lines_of(SYSTEM, *results))
                whole = cr.agent_result(path)
                turns, duration, total = cr.numbers([path])
                self.assertEqual(turns, sum(r["num_turns"] for r in results))
                self.assertEqual(duration, sum(r["duration_ms"] for r in results))
                if cost is None:
                    self.assertNotIn("total_cost_usd", whole)
                    self.assertIsNone(total)
                else:
                    self.assertAlmostEqual(whole["total_cost_usd"], cost)
                    self.assertAlmostEqual(total, cost)
        # One output with one result gives the numbers of today: the result as it is.
        for name, text in (("one object", json.dumps(SECOND)), ("one line", lines_of(SYSTEM, SECOND))):
            with self.subTest(one=name):
                path = self.file("one.json", text)
                self.assertEqual(cr.agent_result(path), SECOND)
                self.assertEqual(cr.numbers([path]), (5, 6000, 0.30))

    def test_the_cost_of_more_outputs_is_the_sum_of_their_totals(self):
        """work-item-322, check 2."""
        one = self.file("one.json", lines_of(SYSTEM, FIRST, SECOND))
        two = self.file("two.json", lines_of(SYSTEM, result(2, 1500, 0.05, {"claude-sonnet-5-5": {}}),
                                             result(4, 2500, 0.15, {"claude-sonnet-5-5": {}})))
        # The cost: 0.30 + 0.15; the turns: 3 + 5 + 2 + 4; the duration: 4 + 6 + 1.5 + 2.5 seconds.
        turns, duration, cost = cr.numbers([one, two])
        self.assertEqual((turns, duration), (14, 14000))
        self.assertAlmostEqual(cost, 0.45)
        code, out = run_cli(cr.CMD_RECORD, "--agent", str(one), "--agent", str(two), "--commit", COMMIT)
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines(), [cg.RUN_MARKER,
                                            f"Run: commit={COMMIT} turns=14 duration_seconds=14 cost_usd=0.45"])
        block = cf.run_block("The change.\n\n" + out)
        self.assertEqual((block[cg.RUN_TURNS], block[cg.RUN_DURATION]), (14, 14))
        self.assertAlmostEqual(block[cg.RUN_COST], 0.45)
        code, out = run_cli(cr.CMD_OUTCOME, "--state", "published", "--agent", str(one), "--agent", str(two),
                            "--url", "https://github.com/bob/app/pull/12")
        self.assertEqual(code, 0, out)
        for line in ("Turns: 14", "Duration: 14 s", "Cost: 0.45 USD",
                     "Models: claude-haiku-5-5, claude-opus-5-5, claude-sonnet-5-5"):
            self.assertIn(line, out.splitlines())


class Local(lr.Temp):
    def setUp(self):
        super().setUp()
        rn.wrap(self.fake)

    def test_the_record_of_a_run_of_two_parts_holds_the_last_total(self):
        """work-item-322, check 3."""
        # The first part reports 0.10; the stand-in agent of the tests of the local run reports 4 turns, 12.5 s, and
        # the running total 0.42 USD in its second part.
        result_of = self.local(FAKE_FIRST=json.dumps(result(3, 4000, 0.10)))
        self.assertEqual(result_of.returncode, 0, result_of.stdout + result_of.stderr)
        self.assertIn("outcome: published", result_of.stdout)
        record = self.records()[0]
        self.assertAlmostEqual(record["cost_usd"], 0.42)
        self.assertEqual(record["turns"], 3 + 4)
        self.assertEqual(record["duration_seconds"], 4.0 + 12.5)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-322, check 4."""
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 5, 25))
        contract = (ROOT / "docs" / "contract.md").read_text()
        for text in ("version 0.5.25", "last total above zero", "the page on cost tracking of the Agent SDK"):
            self.assertIn(text, contract)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertRegex(decisions, r"(?m)^\| H5 \| .*last total.*\| .*cost tracking.*\|")
        self.assertLess(decisions.index("| H4 |"), decisions.index("| H5 |"))
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("the last total that the agent reports", product)
        self.assertNotIn("the cost summed over each part", product)


if __name__ == "__main__":
    unittest.main()
