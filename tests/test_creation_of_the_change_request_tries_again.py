"""Tests of the tries of the creation of the change request of a local run, and of the summary of the agent in its
record. Intent: work-item-318. The stand-in tools of `tests/test_local_run.py`: a fake `gh` whose `pr create` fails
FAKE_CREATE_FAILS times, through a count in a file, and whose `pr list` gives FAKE_LIST; a fake `docker`. The run
runs in the process of the test, with the pause patched to no wait and the sleep logged. No model, no network, and no
code host. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import io
import json
import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_local_run as tl  # noqa: E402
from test_local_run import ROOT, TITLE, URL, cl, option  # noqa: E402

FOUND = "https://github.com/bob/app/pull/13"
SUMMARY = "Added the greeting.\nCo-Authored-By: Claude\nThe app greets each person."
FILTERED = "Added the greeting.\nThe app greets each person."

# The fake gh of the local run, with a `pr create` that fails the first FAKE_CREATE_FAILS calls and a `pr list` that
# gives the text of FAKE_LIST, `[]` by default.
TRIES_GH = tl.FAKE_GH.replace('''elif args[:2] == ["pr", "create"]:
    print(os.environ.get("FAKE_URL", ""))
    sys.exit(int(os.environ.get("FAKE_PR_CODE", "0")))
''', '''elif args[:2] == ["pr", "create"]:
    count = os.environ["FAKE_CREATE_COUNT"]
    n = int(open(count).read()) + 1 if os.path.exists(count) else 1
    open(count, "w").write(str(n))
    if n <= int(os.environ.get("FAKE_CREATE_FAILS", "0")):
        sys.stderr.write(f"HTTP 502: server error {n}\\n")
        sys.exit(1)
    print(os.environ.get("FAKE_URL", ""))
elif args[:2] == ["pr", "list"]:
    print(os.environ.get("FAKE_LIST", "[]"))
''')
assert TRIES_GH != tl.FAKE_GH


class Temp(tl.Temp):
    def setUp(self):
        super().setUp()
        (self.fake / "gh").write_text(TRIES_GH)
        self.count = self.dir / "create-count"

    def run_local(self, **extra: str) -> tuple[int, str, list[float]]:
        """Runs `charter-local` on the issue 7 in this process, with no wait. Returns the exit code, the output, and the
        seconds of each pause."""
        env = self.env(FAKE_CREATE_COUNT=str(self.count), **extra)
        pauses: list[float] = []
        out = io.StringIO()
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(cl, "CREATE_PAUSE_SECONDS", 0), \
                mock.patch.object(cl.time, "sleep", side_effect=pauses.append), contextlib.redirect_stdout(out):
            code = cl.main(["--contract", str(self.contract), "--root", str(self.clone), "--issue", "7"])
        return code, out.getvalue(), pauses

    def looks(self) -> list[list[str]]:
        return [args for args in self.calls(self.gh_log) if args[:2] == ["pr", "list"]]


class Tries(Temp):
    def test_a_failed_creation_is_tried_again(self):
        """work-item-318, check 1."""
        code, out, pauses = self.run_local(FAKE_CREATE_FAILS="1")
        self.assertEqual(code, 0, out)
        self.assertIn("outcome: published", out)
        self.assertIn(f"change request: {URL}", out)
        prs = self.pr_calls()
        self.assertEqual(len(prs), 2)
        self.assertEqual(prs[0], prs[1])
        self.assertEqual((option(prs[0], "--base"), option(prs[0], "--head"), option(prs[0], "--title")),
                         ("main", "run/7", TITLE))
        self.assertEqual(self.looks(), [["pr", "list", "--head", "run/7", "--base", "main", "--state", "open",
                                         "--json", "url"]])
        self.assertEqual(pauses, [0])
        self.assertIn("local run: the code host refused the change request: try 2 of 3 in 0 seconds", out)
        self.assertNotIn("for the person:", out)
        self.assert_back()
        # A first try that passes: one call, no look, and no pause.
        self.gh_log.unlink()
        self.count.unlink()
        self.git("branch", "-D", "run/7")
        self.git("push", "-q", "origin", "--delete", "run/7")
        code, out, pauses = self.run_local()
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.pr_calls()), 1)
        self.assertEqual(self.looks(), [])
        self.assertEqual(pauses, [])
        self.assertNotIn("try 2 of 3", out)
        # The pause of the program, without the patch of the test.
        self.assertEqual((cl.CREATE_TRIES, cl.CREATE_PAUSE_SECONDS), (3, 60.0))

    def test_a_change_request_of_the_branch_is_used_and_not_created_again(self):
        """work-item-318, check 2."""
        code, out, pauses = self.run_local(FAKE_CREATE_FAILS="1", FAKE_LIST=json.dumps([{"url": FOUND}]))
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.pr_calls()), 1)
        self.assertEqual(len(self.looks()), 1)
        self.assertEqual(pauses, [0])
        self.assertIn(f"local run: the code host has a change request of the branch run/7 already: {FOUND}", out)
        self.assertIn("outcome: published", out)
        self.assertIn(f"change request: {FOUND}", out)
        self.assertEqual(self.records()[0]["url"], FOUND)
        # A look that the program cannot read counts as no change request: the next try runs.
        start = types.SimpleNamespace(root=self.clone, branch="run/7", main="main")
        for answer, code_ in (("not json", 0), ("[]", 0), ('[{"url": ""}]', 0), ('{"url": "x"}', 0),
                              (json.dumps([{"url": FOUND}]), 1)):
            with self.subTest(answer=answer, code=code_):
                result = types.SimpleNamespace(returncode=code_, stdout=answer, stderr="")
                with mock.patch.object(cl, "gh", return_value=result):
                    self.assertIsNone(cl.branch_request(start))

    def test_three_failed_tries_end_the_run_with_the_last_reason_and_the_count(self):
        """work-item-318, check 3."""
        code, out, pauses = self.run_local(FAKE_CREATE_FAILS="9")
        self.assertEqual(code, 1, out)
        self.assertIn("outcome: failed step", out)
        self.assertIn("reason: gh pr create failed after 3 tries: HTTP 502: server error 3", out)
        self.assertNotIn("server error 2", out.split("outcome:")[1])
        self.assertEqual(len(self.pr_calls()), 3)
        self.assertEqual(len(self.looks()), 2)
        self.assertEqual(pauses, [0, 0])
        for number in (2, 3):
            self.assertIn(f"try {number} of 3", out)
        record = next(line for line in out.splitlines() if line.startswith("record: ")).split(": ", 1)[1]
        self.assertIn(f"for the person: a person can create the change request from the summary in the record: "
                      f"{record}", out)
        self.assertLess(out.index("record: "), out.index("for the person:"))
        self.assertEqual(self.pushed(), "refs/heads/run/7\n")
        self.assert_back()


class Record(Temp):
    def test_the_record_keeps_the_summary_of_the_agent(self):
        """work-item-318, check 4."""
        for name, extra, outcome in (("a failed creation", {"FAKE_CREATE_FAILS": "9"}, "failed step"),
                                     ("a failed check", {"FAKE_CHECK_CODE": "1"}, "failed check"),
                                     ("a published run", {}, "published"),
                                     ("a failed gate", {"FAKE_AGENT": json.dumps({"RULES.md": "# Other rules\n",
                                                                                  "app.py": tl.CHANGED})},
                                      "failed gate"),
                                     ("no change", {"FAKE_AGENT": "{}"}, "no change")):
            with self.subTest(case=name):
                for path in (self.folder / "records").glob("*.json"):
                    path.unlink()
                self.count.unlink(missing_ok=True)
                if self.git("branch", "--list", "run/7"):
                    self.git("branch", "-D", "run/7")
                if self.pushed():
                    self.git("push", "-q", "origin", "--delete", "run/7")
                code, out, _ = self.run_local(FAKE_SUMMARY=SUMMARY, **extra)
                self.assertIn(f"outcome: {outcome}", out)
                record = self.records()[0]
                self.assertEqual(record["summary"], FILTERED)
                self.assertNotIn("Co-Authored-By", json.dumps(record))
                self.assertEqual(record["request_title"], TITLE)
                self.assertEqual(record["request_body"], f"Closes #7\n\n{FILTERED}")
                self.assertEqual("for the person:" in out, outcome == "failed step")
        # A run that ends before the agent: the fields are null.
        for path in (self.folder / "records").glob("*.json"):
            path.unlink()
        self.git("branch", "-D", "run/7")
        self.set_issue("CLOSED")
        code, out, _ = self.run_local()
        record = self.records()[0]
        self.assertEqual((record["outcome"], record["summary"], record["request_title"], record["request_body"]),
                         ("not ready", None, None, None))
        # A record of before, with no such field, reads as before in the steps that read records.
        start = types.SimpleNamespace(folder=self.folder, number=7)
        new = self.records()[0]
        new.update({"outcome": "published", "commit": "a" * 40, "turns": 4, "cost_usd": 0.42})
        old = {key: value for key, value in new.items() if key not in ("summary", "request_title", "request_body")}
        results = []
        for data in (new, old):
            path = next((self.folder / "records").glob("*.json"))
            path.write_text(json.dumps(data))
            results.append((cl.run_of(start), cl.records_of(start), cl.cost_of(self.folder, [path.name])))
        self.assertEqual(results[0], results[1])
        self.assertEqual(results[1][0]["commit"], "a" * 40)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-318, check 5."""
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        version = versions.pop()
        self.assertGreater(tuple(int(part) for part in version.split(".")), (0, 5, 23))
        contract = (ROOT / "docs" / "contract.md").read_text()
        part = contract.split("### The local run\n", 1)[1].split("\n### ", 1)[0]
        flat = " ".join(part.split())
        for text in ("three tries in all", "a pause of 60 seconds", "`gh pr list --head run/<N> --base <main branch> "
                     "--state open --json url`", "creates no second one",
                     "`gh pr create failed after 3 tries: <detail of the last try>`",
                     "a person can create the change request from the summary in the record", "`summary`",
                     "`request_title`", "`request_body`", "also at a failed step", "(version 0.5.24)"):
            self.assertIn(text, flat)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("A local run tries the creation of its change request again when the code host fails", product)
        self.assertIn("its record keeps the summary of the agent", product)


if __name__ == "__main__":
    unittest.main()
