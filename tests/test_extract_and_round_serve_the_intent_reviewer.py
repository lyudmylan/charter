"""Tests of the option `--reviewer` of the commands `extract` and `round` of `charter_review.py`, which lets the two
commands serve the intent reviewer as well as the reviewer of the code.
Intent: extract-and-round-serve-the-intent-reviewer. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test runs a reviewer.
"""

import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_review as cr  # noqa: E402
from test_review import MARKER, answers, report  # noqa: E402
from test_workflows import CODE_MARKER  # noqa: E402

# A final answer has no newline at its end; the report that the commands write has one.
COMPLETE = report(answers())
CODE_REPORT = f"{CODE_MARKER}\nCommit: {'c' * 40}\n\nFiles not read: none\nHighest open severity: low\n"


def one_line(text: str) -> str:
    return " ".join(text.split())


def record_of(result: str) -> str:
    return json.dumps([{"type": "system"}, {"type": "result", "result": result}])


class Commands(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)
        self.intent, self.code = self.temp / "intent.json", self.temp / "code.json"
        self.intent.write_text(record_of("Here.\n" + COMPLETE.rstrip("\n")))
        self.code.write_text(record_of("Here.\n" + CODE_REPORT.rstrip("\n")))

    def cli(self, *args: str) -> tuple[int, str]:
        done = subprocess.run([sys.executable, str(SCRIPTS / "charter_review.py"), *args], capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def test_extract_takes_the_marker_of_the_reviewer(self):
        """extract-and-round-serve-the-intent-reviewer, check 1."""
        self.assertEqual(cr.REVIEWERS, {"code": (CODE_MARKER, "read"), "intent": (MARKER, "try")})
        self.assertEqual(cr.report_of("Here.\n" + CODE_REPORT.rstrip("\n")), CODE_REPORT)
        self.assertIsNone(cr.report_of("Here.\n" + COMPLETE.rstrip("\n")))
        self.assertEqual(cr.report_of("Here.\n" + COMPLETE.rstrip("\n"), MARKER), COMPLETE)
        out = self.temp / "intent.md"
        code, printed = self.cli("extract", "--reviewer", "intent", "--result", str(self.intent), "--out", str(out))
        self.assertEqual(code, 0, printed)
        self.assertEqual(out.read_text(), COMPLETE)
        # The report of the other reviewer is no report for this one: no out file, exit 1.
        other = self.temp / "other.md"
        code, printed = self.cli("extract", "--reviewer", "intent", "--result", str(self.code), "--out", str(other))
        self.assertEqual((code, printed.strip()), (1, cr.msg("no_marker", marker=MARKER)))
        self.assertFalse(other.exists())
        self.assertEqual(cr.extract(self.code, other, "intent"), (False, cr.msg("no_marker", marker=MARKER)))

    def test_round_takes_the_marker_and_names_a_try(self):
        """extract-and-round-serve-the-intent-reviewer, check 2."""
        first, second = self.temp / "first.md", self.temp / "second.md"
        first.write_text(COMPLETE.replace("- none", "- the first try"))
        second.write_text(COMPLETE)
        out = self.temp / "round.md"
        code, printed = self.cli("round", "--reviewer", "intent", "--first", str(first), "--second", str(second), "--out", str(out))
        self.assertEqual((code, printed.strip()), (0, "the report of the round is the report of the second try"))
        self.assertEqual(out.read_text(), COMPLETE)
        # A second report with the marker of the other reviewer does not count; the first report does.
        second.write_text(CODE_REPORT)
        self.assertEqual(cr.round_report(first, second, out, "intent"), (True, "the report of the round is the report of the first try"))
        self.assertEqual(out.read_text(), first.read_text())
        # Neither: no out file, exit 1, and the message names the marker and a try.
        none = self.temp / "none.md"
        code, printed = self.cli("round", "--reviewer", "intent", "--first", str(self.temp / "absent.md"), "--second", str(second),
                                 "--out", str(none))
        self.assertEqual(code, 1, printed)
        self.assertEqual(printed.strip(), f"no report of the round: neither the second try nor the first try holds the marker {MARKER}")
        self.assertFalse(none.exists())

    def test_with_no_option_the_commands_do_as_before(self):
        """extract-and-round-serve-the-intent-reviewer, check 3: the default is the reviewer of the code, which the
        workflow `review-code` and the review of a local run use; another value is refused."""
        out = self.temp / "code.md"
        self.assertEqual(cr.extract(self.code, out), (True, cr.msg("extracted", lines=5, path=out)))
        self.assertEqual(out.read_text(), CODE_REPORT)
        self.assertEqual(cr.extract(self.intent, self.temp / "none.md"), (False, cr.msg("no_marker", marker=CODE_MARKER)))
        code, printed = self.cli("extract", "--reviewer", "code", "--result", str(self.code), "--out", str(self.temp / "same.md"))
        self.assertEqual(code, 0, printed)
        self.assertEqual((self.temp / "same.md").read_text(), CODE_REPORT)
        code, printed = self.cli("round", "--first", str(out), "--second", str(self.temp / "absent.md"), "--out", str(self.temp / "r.md"))
        self.assertEqual((code, printed.strip()), (0, "the report of the round is the report of the first read"))
        self.assertEqual(cr.round_report(self.temp / "absent.md", self.temp / "absent.md", self.temp / "n.md"),
                         (False, f"no report of the round: neither the second read nor the first read holds the marker {CODE_MARKER}"))
        for command in ("extract", "round"):
            with self.subTest(command=command):
                code, printed = self.cli(command, "--help")
                self.assertEqual(code, 0, printed)
                self.assertIn("--reviewer", printed)
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                cr.main(["extract", "--reviewer", "other", "--result", "a", "--out", "b"])


class Texts(unittest.TestCase):
    def test_the_version_and_the_contract(self):
        """extract-and-round-serve-the-intent-reviewer, check 4."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreater(tuple(int(part) for part in versions[0].split(".")), (0, 3, 70))
        contract = (ROOT / "docs" / "contract.md").read_text()
        code = one_line(contract[contract.index("## The reviewer of the code\n"):contract.index("## The merge by the verdict\n")])
        self.assertIn("`extract` and `round` take `--reviewer intent` (version 0.3.71)", code)
        self.assertIn("With no option, or with `--reviewer code`, they do as before", code)
        self.assertIn("--reviewer code|intent", cr.__doc__)


if __name__ == "__main__":
    unittest.main()
