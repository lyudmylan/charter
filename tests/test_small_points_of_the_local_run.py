"""Tests of the small points of the milestone of the local run (work-item-246): the paths of the closed list of the
reviewer of a local run against its mounts, the summary with no sentence on the work of the agent, the message of the
commit of an answer and the answer with no changed path, the record of a review with the cost of the reviewer, the
tests of the local run with the temporary folder behind a link, and the documents. The fakes of `gh` and `docker` are
the ones of the tests of the local run, of its review, and of its answers. No container starts and no network is
used. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(TESTS))
import charter_container as ccont  # noqa: E402
import charter_local as cl  # noqa: E402
import test_local_answer as la  # noqa: E402
import test_local_review as lv  # noqa: E402
import test_local_run as lr  # noqa: E402

# A tool of the closed list of the reviewer on a path of the container: `Read(//workspace/**)` is the path
# `/workspace/**`.
PATH_TOOL = re.compile(r"^(\w+)\((//[^)]*)\)$")
READ_TOOLS = ("Read", "Glob", "Grep")
TARGETS = ("/workspace", "/review")
# The mount that the container tool gives each container, with no `--mount` of the command: a refused tool may name it,
# as `Read(//proc/**)` of `REVIEW_DENIED` does; an allowed tool may not.
RUNTIME_MOUNTS = ("/proc",)
# The modules of the local run and of the folder of a person, run with the temporary folder behind a link.
LINKED_MODULES = ("test_local_run", "test_local_review", "test_local_answer", "test_local_verdict", "test_local_queue",
                  "test_local_headings", "test_container", "test_person", "test_person_points_stop_the_factory",
                  "test_private_material_before_publish")


def option(args: list[str], name: str) -> str:
    return args[args.index(name) + 1]


def tool_problems(command: list[str]) -> list[str]:
    """What breaks the tie of the closed list of the reviewer to the mounts of its command: each path of a tool that is
    no mount target and inside none (for a refused tool, also no mount of `RUNTIME_MOUNTS`), and each of `/workspace`
    and `/review` that is no mount target or lacks a read tool."""
    targets = []
    for i, arg in enumerate(command):
        if arg == "--mount":
            parts = dict(part.split("=", 1) for part in command[i + 1].split(",") if "=" in part)
            targets.append(parts["target"])
    problems = [f"{target}: no mount" for target in TARGETS if target not in targets]
    tools: dict[str, set[str]] = {}
    for flag in ("--allowedTools", "--disallowedTools"):
        for tool in option(command, flag).split(","):
            found = PATH_TOOL.match(tool)
            if not found:
                continue
            path = found.group(2)[1:]                       # `//workspace/**` is the absolute path `/workspace/**`
            bare = re.sub(r"/\*\*$", "", path)
            mounts = targets + (list(RUNTIME_MOUNTS) if flag == "--disallowedTools" else [])
            target = next((t for t in mounts if bare == t or bare.startswith(t + "/")), None)
            if target is None:
                problems.append(f"{tool}: the path is no mount target and inside none")
            elif flag == "--allowedTools" and bare == target:
                tools.setdefault(target, set()).add(found.group(1))
    for target in TARGETS:
        for name in READ_TOOLS:
            if name not in tools.get(target, set()):
                problems.append(f"{target}: no {name}")
    return problems


class Tools(unittest.TestCase):
    def test_each_path_of_the_tools_of_the_reviewer_is_a_mount(self):
        """work-item-246, check 1."""
        work = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        (work / "clone").mkdir()
        (work / "review").mkdir()
        start = cl.Start(work / "person" / "charter.toml", work / "clone", 7)
        start.image, start.hosts, start.tokens = "charter-run-app", ["api.anthropic.com"], []
        start.isolation = ccont.Isolation("container", "docker", ("api.anthropic.com",), (), "app")

        def command() -> list[str]:
            return cl.reviewer_command(start, work / "review", "the brief", "a-model", 10)

        self.assertEqual(tool_problems(command()), [])
        # The paths of the list are not empty: each read tool of each folder is there, and the refused paths too.
        allowed = option(command(), "--allowedTools")
        for target in TARGETS:
            for name in READ_TOOLS:
                self.assertIn(f"{name}(/{target}/**)", allowed)
        # A changed mount target of the review folder fails the same check.
        with mock.patch.object(cl, "REVIEW_MOUNT", "/other"):
            problems = tool_problems(command())
        self.assertIn("/review: no mount", problems)
        self.assertIn("Read(//review/**): the path is no mount target and inside none", problems)
        # A list that loses a read tool of a folder fails too.
        with mock.patch.object(cl, "REVIEW_TOOLS", cl.REVIEW_TOOLS.replace("Grep(//review/**),", "")):
            self.assertEqual(tool_problems(command()), ["/review: no Grep"])
        # An allowed tool on a path outside the two mounts fails, also on the mount of the container tool.
        with mock.patch.object(cl, "REVIEW_TOOLS", cl.REVIEW_TOOLS + ",Read(//proc/**),Read(//home/**)"):
            self.assertEqual(tool_problems(command()),
                             ["Read(//proc/**): the path is no mount target and inside none",
                              "Read(//home/**): the path is no mount target and inside none"])


class Summary(lr.Temp):
    def test_a_sentence_on_the_work_of_the_agent_is_not_in_the_change_request(self):
        """work-item-246, check 2."""
        for brief in (cl.BRIEF, cl.PRIVATE_BRIEF):
            text = " ".join(brief.split())
            self.assertIn("a few lines that say only what the change does and why", text)
            self.assertIn("Write no sentence on your own work: your steps, the rules of this brief, or what you did "
                          "not commit, push, or open.", text)
        removed = ("Nothing is committed.", "The change is not pushed.", "- NOTHING WAS COMMITTED", "I never pushed it.")
        kept = ("Added the greeting.", "The hook no longer runs on push.", "The tests pass.",
                "The commit hook is not used by the app.")
        summary = cl.summary_of({"result": "\n".join([kept[0], *removed, *kept[1:]])})
        self.assertEqual(summary, "\n".join(kept))
        # A local run whose agent ends with such lines opens a change request whose text does not hold them.
        text = "Added the greeting.\nNothing is committed.\nThe change is not pushed.\nThe hook no longer runs on push."
        result = self.local(FAKE_SUMMARY=text)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = self.pr_calls()
        self.assertEqual(len(calls), 1)
        body = option(calls[0], "--body")
        self.assertEqual(body, "Closes #7\n\nAdded the greeting.\nThe hook no longer runs on push.")
        message = self.git("log", "-1", "--format=%B", "run/7", cwd=self.origin)
        self.assertNotIn("committed", message)


class Answer(la.Temp):
    def message_of(self, commit: str) -> str:
        return self.git("log", "-1", "--format=%B", commit, cwd=self.origin).strip()

    def test_the_commit_of_an_answer_has_a_message_of_its_own(self):
        """work-item-246, check 3."""
        first = self.message_of(self.head)
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=la.CORRECTED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        new = self.origin_head()
        self.assertNotEqual(new, self.head)
        self.assertEqual(self.message_of(new), f"Answer round 1 of the review: {la.TITLE}")
        self.assertNotEqual(self.message_of(new), first)
        # The answer on the small points has its own message, with the title of the issue on one line.
        self.setUp()
        result = self.answer(FAKE_SEVERITIES='["low"]', FAKE_ANSWERS=la.CORRECTED,
                             FAKE_TITLE="A person  sees\na greeting")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.records()[-1]["kind"], "small points")
        # The one-line form of "A person  sees\na greeting" is `la.TITLE`.
        self.assertEqual(self.message_of(self.origin_head()), f"Answer the small points of the review: {la.TITLE}")
        self.assertEqual(cl.answer_message({"title": "A  b\nc"}, 1, False), "Answer round 1 of the review: A b c")
        # The form `commit` of `[request]` gives the message of the first commit only.
        self.assertEqual(cl.answer_message({"title": la.TITLE}, 2, False), f"Answer round 2 of the review: {la.TITLE}")

    def test_an_answer_with_no_change_makes_no_commit(self):
        """work-item-246, check 4."""
        refs = self.git("for-each-ref", cwd=self.origin)
        result = self.answer(FAKE_SEVERITIES='["medium", "medium"]', FAKE_ANSWERS=la.DROPPED, FAKE_CHANGES="{}")
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        # No commit and no push: the origin and the local branch of the run stay, and no branch keeps a failed answer.
        self.assertEqual(self.git("for-each-ref", cwd=self.origin), refs)
        self.assertEqual(self.git("rev-parse", "run/7").strip(), self.head)
        self.assertEqual(self.git("branch", "--list", "run/7-answer-*"), "")
        self.assertNotIn("is pushed to", result.stdout)
        records = self.records()
        self.assertEqual(len(records), 1)
        self.assertEqual((records[0]["outcome"], records[0]["commit"], records[0]["answered"]),
                         ("answered", None, self.head))
        # The reviewer reads the same head commit once more, with the dropped finding of the answer.
        reports = self.reports()
        self.assertEqual(len(reports), 2)
        for report in reports:
            self.assertIn(f"-issue-7-{self.head}.md", report.name)
        self.assertEqual(len(self.containers("reviewer")), 2)
        self.assertTrue((self.state / "review-1" / "answers.md").is_file())
        reason = f"no answer: an agent answered the reports for the head commit {self.head} already"
        self.assertIn(f"for the person: {reason}; change request: {la.URL}; report: {reports[-1]}", result.stdout)
        self.assertEqual(len(self.containers("developer")), 1)
        self.assert_back()
        # With the second report closed, the loop ends closed.
        self.setUp()
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=la.DROPPED, FAKE_CHANGES="{}")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.origin_head(), self.head)
        self.assertIn("for the person: no answer: no reviewer has an open finding at medium or above", result.stdout)
        self.assert_back()


class Record(lv.Temp):
    def review_records(self) -> list[dict]:
        folder = self.folder / "records"
        return [json.loads(p.read_text()) for p in sorted(folder.glob("*-issue-7-review.json"))]

    def test_the_record_of_a_review_holds_the_cost_of_the_reviewer(self):
        """work-item-246, check 5."""
        result = self.review(FAKE_RESULTS=json.dumps(["not-read.json", "one-report.json"]))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("a second read starts", result.stdout)
        records = self.review_records()
        self.assertEqual(len(records), 1)
        data = records[0]
        report = self.reports()[0]
        # The fixtures report 6 turns, 30 seconds, and 0.12 USD for each read.
        for key, value in (("issue", 7), ("branch", "run/7"), ("kind", "review"), ("commit", self.head),
                           ("outcome", "reviewed"), ("reason", ""), ("turns", 12), ("duration_seconds", 60.0),
                           ("report", str(report))):
            self.assertEqual(data[key], value, key)
        self.assertAlmostEqual(data["cost_usd"], 0.24)
        self.assertIn("started", data)
        self.assertIn(f"record: {self.folder / 'records'}", result.stdout)
        self.assertFalse([p for p in self.clone.rglob("*.json") if ".git" not in p.parts])
        # Nothing of the record goes into the clone or the change request: no change, no push, no write to the code host.
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all"), "")
        self.assertEqual(self.git("rev-parse", "run/7", cwd=self.origin).strip(), self.head)
        self.assertEqual(sorted({tuple(args[:2]) for args in self.calls(self.gh_log)}),
                         [("api", "user"), ("issue", "view"), ("pr", "view")])
        # A review with no complete report writes a record with `failed agent`.
        result = self.review(FAKE_RESULTS='["no-marker.json"]')
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        records = self.review_records()
        self.assertEqual(len(records), 2)
        failed = records[-1]
        self.assertEqual((failed["outcome"], failed["report"], failed["commit"], failed["turns"]),
                         ("failed agent", None, self.head, 6))
        self.assertIn("holds no marker line", failed["reason"])
        self.assertAlmostEqual(failed["cost_usd"], 0.12)
        # The verdict reads the fact `run` from the record of the run, and the answers read no review record.
        start = cl.Start(self.contract, self.clone, 7)
        run = {"issue": 7, "branch": "run/7", "outcome": "published", "commit": "a" * 40, "turns": 3,
               "duration_seconds": 9.0, "cost_usd": 0.25}
        (self.folder / "records" / "20260101T000000000000Z-issue-7.json").write_text(json.dumps(run))
        self.assertEqual(cl.run_of(start), {"commit": "a" * 40, "turns": 3, "duration_seconds": 9.0, "cost_usd": 0.25})
        self.assertEqual(cl.records_of(start), [])
        self.assertEqual(cl.dropped_lines(start), [])


class Paths(unittest.TestCase):
    def test_the_tests_of_the_local_run_pass_when_the_temporary_folder_is_a_link(self):
        """work-item-246, check 6: as on macOS, where the temporary folder is behind a link."""
        real = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, real, ignore_errors=True)
        holder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, holder, ignore_errors=True)
        link = holder / "tmp"
        link.symlink_to(real, target_is_directory=True)
        env = {**os.environ, "TMPDIR": str(link)}
        done = subprocess.run([sys.executable, "-m", "unittest", *LINKED_MODULES], cwd=TESTS, env=env,
                              capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL)
        self.assertEqual(done.returncode, 0, done.stdout[-4000:] + done.stderr[-4000:])
        self.assertRegex(done.stderr, r"(?m)^OK")


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """work-item-246, check 7."""
        contract = " ".join((ROOT / "docs" / "contract.md").read_text().split())
        for text in ("on macOS with Docker Desktop", "`<stamp>-issue-<N>-review.json`", "the cost of the reviewer",
                     "`Answer round <round> of the review: <title of the issue>`",
                     "`Answer the small points of the review: <title of the issue>`",
                     "An answer with no changed path makes no commit and pushes nothing",
                     "the review of the same head commit once more"):
            self.assertIn(text, contract)
        self.assertNotIn("gives an empty commit", contract)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        for text in ("on macOS with Docker Desktop", "the cost of the reviewer",
                     "The commit of an answer has a message of its own", "An answer with no change makes no commit"):
            self.assertIn(text, product)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertRegex(decisions, r"(?m)^\| E\d+ \| An answer of a local run that changes no path makes no commit[^\n]*"
                                    r"empty commit is a change of the history with no change of the code")
        core = json.loads((ROOT / "charter" / ".claude-plugin" / "plugin.json").read_text())["version"]
        practices = json.loads((ROOT / "charter-practices" / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertEqual(core, practices)
        self.assertGreater(tuple(int(part) for part in core.split(".")), (0, 3, 74))


if __name__ == "__main__":
    unittest.main()
