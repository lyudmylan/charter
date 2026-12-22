"""Tests of the main branch of a local run: `charter-local --review` and `--answer` test whether the main branch merges
into the head commit with no conflict and whether the check commands pass on the merged files, before each review;
on a conflict or a failed check, the agent gets one turn to correct it, and a turn that does not resolve gives the
merge to a person. The fake `gh` of the tests of the answers of a local run, and a fake `docker` built from its fake:
a check fails when a file of its folder holds the word BROKEN; the developer writes the files of FAKE_CHANGES. The
origin is a bare git repo in a temporary folder. No container starts, no `claude`, and no network is used.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_local as cl  # noqa: E402
import test_local_answer as tla  # noqa: E402

BIN = tla.BIN
TITLE = tla.TITLE
CHECK = "python3 -m unittest"
OLD_CHECK = '''elif "--check" in args:
    count("check")
    sys.exit(int(os.environ.get("FAKE_CHECK_CODE", "0")))'''
NEW_CHECK = '''elif "--check" in args:
    count("check")
    with open(os.path.join(state, "checks.log"), "a") as log:
        log.write(workspace + "\\n")
    for folder, names, files in os.walk(workspace):
        names[:] = [name for name in names if name != ".git"]
        for name in files:
            if "BROKEN" in open(os.path.join(folder, name), errors="replace").read():
                print("FAIL: %s holds BROKEN" % name)
                sys.exit(1)
    sys.exit(int(os.environ.get("FAKE_CHECK_CODE", "0")))'''
assert OLD_CHECK in tla.FAKE_DOCKER
FAKE_DOCKER = tla.FAKE_DOCKER.replace(OLD_CHECK, NEW_CHECK, 1)
CONFLICT_LINE = "merge: a person merges: the main branch main conflicts with the head commit {head}: app.py"
CHECK_LINE = f"merge: a person merges: a check failed on the merge with the main branch main: {CHECK}"


class Temp(tla.Temp):
    """The clone, the bare origin, and the folder of the person of the tests of the answers, with the fake `docker` of
    this file."""

    def setUp(self):
        super().setUp()
        (self.fake / "docker").write_text(FAKE_DOCKER)

    def move_main(self, files: dict[str, str], message: str = "The main branch moves") -> str:
        """One commit on the main branch of the origin, from a second clone. Returns it."""
        other = self.dir / f"other-{len(list(self.dir.glob('other-*')))}"
        subprocess.run(["git", "clone", "-q", "-b", "main", str(self.origin), str(other)], check=True, capture_output=True)
        for path, text in files.items():
            (other / path).parent.mkdir(parents=True, exist_ok=True)
            (other / path).write_text(text)
        self.git("add", ".", cwd=other)
        self.git("-c", "user.name=ann", "-c", "user.email=ann@example.invalid", "commit", "-q", "-m", message, cwd=other)
        self.git("push", "-q", "origin", "main", cwd=other)
        return self.git("rev-parse", "HEAD", cwd=other).strip()

    def review(self, *more: str, **extra: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                               "--issue", "7", "--review", *more], capture_output=True, text=True, check=False,
                              stdin=subprocess.DEVNULL, env=self.env(**extra))

    def main_records(self) -> list[dict]:
        folder = self.folder / "records"
        return [json.loads(p.read_text()) for p in sorted(folder.glob("*-main.json"))] if folder.is_dir() else []

    def state_of_clone(self) -> tuple[str, str, str, str]:
        return (self.git("for-each-ref", "--format=%(refname) %(objectname)", "refs/heads"),
                self.git("ls-files", "--stage"), self.git("status", "--porcelain", "--ignored", "--branch"),
                self.git("for-each-ref", "--format=%(refname) %(objectname)", cwd=self.origin))

    def parents(self, commit: str) -> list[str]:
        return self.git("rev-list", "--parents", "-n", "1", commit, cwd=self.origin).split()[1:]


class Test(Temp):
    def test_a_main_branch_that_merges_changes_nothing(self):
        """work-item-281, check 1."""
        tip = self.git("rev-parse", "main", cwd=self.origin).strip()
        result = self.review(FAKE_SEVERITIES='["none"]')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"main branch: main at {tip} is in {self.head}: the main branch did not move", result.stdout)
        self.assertEqual(self.containers("developer"), [])
        self.assertEqual(self.containers("check"), [])
        self.assertIn(f"-issue-7-{self.head}.md", self.reports()[-1].name)
        # The main branch moves, with no conflict, and the checks pass on the merged files.
        tip = self.move_main({"other.txt": "other\n"})
        self.git("fetch", "-q", "origin")
        before = self.state_of_clone()
        result = self.review(FAKE_SEVERITIES='["none"]')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"main branch: main at {tip} merges into {self.head} with no conflict, and each check passes",
                      result.stdout)
        self.assertEqual(self.containers("developer"), [])
        self.assertEqual(self.main_records(), [])
        self.assertEqual(self.state_of_clone(), before)
        self.assertEqual(self.origin_head(), self.head)
        self.assertIn(f"-issue-7-{self.head}.md", self.reports()[-1].name)
        # Each check ran on the temporary copy, outside the clone, and the copy is gone.
        places = (self.state / "checks.log").read_text().split()
        self.assertEqual(len(places), 1)
        self.assertNotEqual(Path(places[0]), self.clone.resolve())
        self.assertFalse(Path(places[0]).exists())
        self.assertFalse(str(Path(places[0])).startswith(str(self.folder)))
        self.assert_back()


class Turn(Temp):
    def test_the_agent_resolves_a_conflict_before_the_review(self):
        """work-item-281, check 2."""
        tip = self.move_main({"app.py": "print('main')\n"})
        # A hook of the clone that refuses each commit and push: the turn runs no hook.
        hooks = self.clone / ".git" / "hooks"
        hooks.mkdir(parents=True, exist_ok=True)
        for name in ("pre-commit", "commit-msg", "pre-push"):
            (hooks / name).write_text("#!/bin/sh\nexit 1\n")
            (hooks / name).chmod(0o755)
        result = self.review(FAKE_SEVERITIES='["none"]', FAKE_CHANGES=json.dumps({"app.py": "print('hello main')\n"}))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"main branch: main at {tip} conflicts with {self.head}: app.py", result.stdout)
        self.assertEqual(len(self.containers("developer")), 1)
        new = self.origin_head()
        self.assertNotEqual(new, self.head)
        self.assertEqual(self.parents(new), [self.head, tip])
        message = self.git("log", "-1", "--format=%B", new, cwd=self.origin).strip()
        self.assertEqual(message, f"Merge main into run/7: {TITLE}")
        self.assertEqual(self.git("show", f"{new}:app.py", cwd=self.origin), "print('hello main')\n")
        self.assertIn(f"main branch: the merge commit {new} is pushed to run/7 of origin", result.stdout)
        report = self.reports()[-1]
        self.assertIn(f"-issue-7-{new}.md", report.name)
        self.assertIn(f"Commit: {new}", report.read_text())
        self.assertEqual(len(self.reports()), 1)
        self.assertEqual(self.git("rev-parse", "run/7").strip(), new)
        self.assertEqual(self.git("log", "-1", "--format=%an", new, cwd=self.origin).strip(), "bob")
        self.assert_no_write()
        self.assert_back()

    def test_the_agent_corrects_a_check_that_the_merge_broke(self):
        """work-item-281, check 3."""
        tip = self.move_main({"lib.py": "BROKEN = True\n"})
        changes = {"lib.py": "FIXED = True\n", "app.py": "print('answer <n>')\n"}
        result = self.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_CHANGES=json.dumps(changes),
                             FAKE_ANSWERS=tla.CORRECTED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"main branch: main at {tip} merges into {self.head} with no conflict, and a check fails: {CHECK}",
                      result.stdout)
        developers = self.containers("developer")
        self.assertEqual(len(developers), 2)          # the turn, then one answer
        turn = self.brief_of(developers[0])
        fixed, data = turn.split(cl.MAIN_DATA_LINE)
        self.assertIn(f"`{CHECK}`", fixed)
        self.assertIn("FAIL: lib.py holds BROKEN", data)
        records = self.main_records()
        self.assertEqual(len(records), 1)
        merge = records[0]["commit"]
        self.assertEqual(self.parents(merge), [self.head, tip])
        self.assertEqual(self.git("show", f"{merge}:lib.py", cwd=self.origin), "FIXED = True\n")
        # The next review reads the merge commit; the count of the rounds is the one with no turn.
        reports = self.reports()
        self.assertIn(f"-issue-7-{merge}.md", reports[0].name)
        self.assertIn("decision: answer: round 1 of 3, open at medium or above", result.stdout)
        answers = self.records()
        self.assertEqual([(a["round"], a["answered"]) for a in answers], [(1, merge)])
        self.assertEqual(self.parents(self.origin_head()), [merge])
        self.assertIn(f"main branch: main at {tip} is in {self.origin_head()}: the main branch did not move",
                      result.stdout)
        self.assert_back()

    def test_the_brief_of_the_turn(self):
        """work-item-281, check 4."""
        tip = self.move_main({"app.py": "print('main')\n"})
        result = self.review(FAKE_SEVERITIES='["none"]', FAKE_CHANGES=json.dumps({"app.py": "print('both')\n"}))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        args = self.containers("developer")[0]
        clone = self.clone.resolve()
        self.assertEqual([args[i + 1] for i, a in enumerate(args) if a == "--mount"],
                         [f"type=bind,source={clone},target=/workspace",
                          f"type=bind,source={clone / '.git'},target=/workspace/.git,readonly"])
        tail = args[args.index("charter-run-app") + 1:]
        self.assertEqual(tail[2:], ["--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions"])
        brief = self.brief_of(args)
        fixed, data = brief.split(cl.MAIN_DATA_LINE)
        for text in ("`main`", tip, "`app.py`", "`README.md`", f"`{CHECK}`", "Change no file of the `.git` folder",
                     "commit nothing", "Resolve each mark of a conflict"):
            self.assertIn(text, fixed)
        self.assertNotIn(tla.ISSUE_SENTENCE, fixed)
        self.assertNotIn("charter", fixed.lower())
        self.assertIn(f"Issue #7: {TITLE}", data)
        self.assertIn(tla.ISSUE_BODY, data)

    def test_a_turn_that_does_not_resolve_goes_to_a_person(self):
        """work-item-281, check 5."""
        cases = (
            ("a mark left", {}, CONFLICT_LINE, "conflict stays"),
            ("a failed check after the turn", {"app.py": "print('both')\n", "lib.py": "BROKEN = 1\n"}, CHECK_LINE,
             "failed check"),
            ("a closed path", {"app.py": "print('both')\n", "secret/key.txt": "x\n"}, CONFLICT_LINE, "failed gate"),
            ("an instruction file changed", {"app.py": "print('both')\n", "README.md": "Other rules.\n"},
             CONFLICT_LINE, "failed gate"),
        )
        for command in ("review", "answer"):
            for name, changes, line, outcome in cases:
                with self.subTest(command=command, case=name):
                    self.setUp()
                    with self.contract.open("a") as handle:
                        handle.write('\n[boundary]\nno_write = ["secret/**"]\n')
                    self.move_main({"app.py": "print('main')\n"})
                    run = self.review if command == "review" else self.answer
                    result = run(FAKE_SEVERITIES='["medium"]', FAKE_CHANGES=json.dumps(changes))
                    self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
                    self.assertIn(line.format(head=self.head), result.stdout.splitlines())
                    self.assertIn(f"main branch: the turn failed: {outcome}", result.stdout)
                    self.assertEqual(self.origin_head(), self.head)
                    self.assertEqual(self.git("rev-parse", "run/7").strip(), self.head)
                    self.assertEqual(self.containers("reviewer"), [])
                    self.assertEqual(len(self.containers("developer")), 1)
                    self.assertEqual(self.reports(), [])
                    self.assertEqual(self.records(), [])
                    self.assertEqual(self.main_records()[-1]["outcome"], outcome)
                    reasons = [x for x in result.stdout.splitlines() if x.startswith(cl.REASON_PREFIXES)]
                    self.assertTrue(reasons[-1].startswith("merge: a person merges: "), reasons)
                    self.assertFalse(self.git("branch", "--list", "run/7-*").strip())
                    self.assert_back()


class Record(Temp):
    def test_the_record_names_the_turn_and_its_cost(self):
        """work-item-281, check 6."""
        tip = self.move_main({"app.py": "print('main')\n"})
        result = self.review(FAKE_SEVERITIES='["none"]', FAKE_CHANGES=json.dumps({"app.py": "print('both')\n"}))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        records = self.main_records()
        self.assertEqual(len(records), 1)
        data = records[0]
        new = self.origin_head()
        for key, value in (("kind", "main branch"), ("issue", 7), ("branch", "run/7"), ("base", "main"), ("tip", tip),
                           ("head", self.head), ("cause", "conflict"), ("files", ["app.py"]), ("commit", new),
                           ("outcome", "resolved"), ("turns", 4), ("duration_seconds", 12.0), ("cost_usd", 0.3),
                           ("model", None), ("isolation", "container")):
            self.assertEqual(data[key], value, key)
        self.assertIn("started", data)
        self.assertIn("main branch: the turn: resolved, 4 turns, cost 0.3 USD", result.stdout)
        # A failed turn writes its record too, with the failed check and no commit.
        self.setUp()
        self.move_main({"lib.py": "BROKEN = True\n"})
        result = self.review(FAKE_SEVERITIES='["none"]', FAKE_CHANGES="{}")
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        data = self.main_records()[-1]
        for key, value in (("cause", "failed check"), ("check", CHECK), ("commit", None), ("outcome", "failed check"),
                           ("turns", 4), ("cost_usd", 0.3)):
            self.assertEqual(data[key], value, key)
        self.assertNotIn("files", data)
        # The verdict reads no record of a turn as the run, and the answer reads none as an answer.
        start = cl.Start(self.contract, self.clone, 7)
        self.assertIsNone(cl.run_of(start))
        self.assertEqual(cl.records_of(start), [])
        self.assertEqual(cl.dropped_lines(start), [])


class Queue(Temp):
    def test_a_list_stops_the_issue_for_a_person(self):
        """work-item-281, check 7: the issue 7 is at the step of the answers; its turn leaves a mark."""
        (self.folder / "queue.json").write_text(json.dumps(
            {"numbers": [7], "issues": [{"number": 7, "state": "at answer", "reason": None}], "pid": None,
             "label": "test"}))
        self.move_main({"app.py": "print('main')\n"})
        result = subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone),
                                 "--queue", "7"], capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL,
                                env=self.env(FAKE_SEVERITIES='["medium"]', FAKE_CHANGES="{}"))
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        line = CONFLICT_LINE.format(head=self.head)
        self.assertIn(f"#7: waits for a person: answer: {line}", result.stdout)
        state = json.loads((self.folder / "queue.json").read_text())
        self.assertEqual(state["issues"][0]["state"], "waits for a person")
        self.assertEqual(state["issues"][0]["reason"], f"answer: {line}")
        self.assertEqual(self.origin_head(), self.head)
        self.assert_back()


HEADING = "Notes\n=======\n\n"


class Marks(Temp):
    def test_a_line_of_equal_signs_alone_is_no_mark(self):
        """small-points-of-iteration-7, check 4."""
        cases = (
            ("a heading line", HEADING + "One line.\n", False),
            ("a line of equal signs with more text", "=======  \nOne line.\n", False),
            ("no line of a mark", "One line.\n", False),
            ("the start of a conflict", "<<<<<<< HEAD\nOne line.\n", True),
            ("the end of a conflict", "One line.\n>>>>>>> main\n", True),
            ("a whole conflict", "<<<<<<< HEAD\nOne.\n=======\nTwo.\n>>>>>>> main\n", True),
            ("a heading and a conflict", HEADING + "<<<<<<< HEAD\nOne.\n=======\nTwo.\n>>>>>>> main\n", True),
        )
        for name, text, marked in cases:
            with self.subTest(case=name):
                path = self.dir / "file.md"
                path.write_text(text)
                self.assertEqual(cl.has_marks(path), marked)
        self.assertFalse(cl.has_marks(self.dir / "no-such-file.md"))

    def test_a_turn_resolves_a_conflict_in_a_file_with_a_heading_line(self):
        """small-points-of-iteration-7, check 4."""
        # The main branch gets the document, run/7 takes it in and changes its last line, and the main branch then
        # changes the same line: the conflict is in that line, and the heading line stays outside it.
        self.move_main({"notes.md": HEADING + "The first line.\n"}, message="The notes")
        self.git("fetch", "-q", "origin")
        self.git("checkout", "-q", "run/7")
        self.git("merge", "-q", "--no-edit", "origin/main")
        (self.clone / "notes.md").write_text(HEADING + "The line of the change.\n")
        self.git("commit", "-q", "-am", "The line of the change")
        self.git("push", "-q", "origin", "run/7")
        self.git("checkout", "-q", "main")
        self.head = self.git("rev-parse", "run/7").strip()
        tip = self.move_main({"notes.md": HEADING + "The line of the main branch.\n"})
        resolved = HEADING + "The line of the change and of the main branch.\n"
        result = self.review(FAKE_SEVERITIES='["none"]', FAKE_CHANGES=json.dumps({"notes.md": resolved}))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"main branch: main at {tip} conflicts with {self.head}: notes.md", result.stdout)
        self.assertEqual(len(self.containers("developer")), 1)
        new = self.origin_head()
        self.assertNotEqual(new, self.head)
        self.assertEqual(self.parents(new), [self.head, tip])
        self.assertEqual(self.git("show", f"{new}:notes.md", cwd=self.origin), resolved)
        self.assertIn(f"main branch: the merge commit {new} is pushed to run/7 of origin", result.stdout)
        self.assertEqual(self.main_records()[-1]["outcome"], "resolved")
        self.assertNotIn("a mark of a conflict stays in", result.stdout)
        self.assert_back()

    def test_the_brief_and_the_documents_name_the_rule(self):
        """small-points-of-iteration-7, check 4."""
        self.assertEqual(cl.CONFLICT_MARKS, ("<<<<<<< ", ">>>>>>> "))
        brief = " ".join(cl.MAIN_BRIEF.split())
        self.assertIn("no line that starts with `<<<<<<< ` or `>>>>>>> ` stays", brief)
        self.assertIn("Remove the line `=======` that stands between the two sides of a conflict, and no other line of "
                      "the file", brief)
        self.assertNotIn("`<<<<<<< `, `=======`, or `>>>>>>> `", brief)
        contract = (ROOT / "docs" / "contract.md").read_text()
        review = " ".join(contract.split("### The review of a local run")[1].split("\n### ")[0].split())
        self.assertIn("no file of the conflict holds a mark, a line that starts with `<<<<<<< ` or with `>>>>>>> `; a "
                      "line that starts with `=======` alone is no mark, since a document can hold one, such as under "
                      "a heading (version 0.5.9)", review)
        self.assertNotIn("`<<<<<<< `, `=======`, or `>>>>>>> `", " ".join(contract.split()))
        self.assertEqual(contract.count("0.5.9"), 1)
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 5, 9))
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        rows = [row for row in decisions.splitlines() if row.startswith("| B24 |")]
        self.assertEqual(len(rows), 1)
        for part in ("`<<<<<<< `", "`>>>>>>> `", "`=======`", "| 2026-12-16 |"):
            self.assertIn(part, rows[0])


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """work-item-281, check 8. small-points-of-iteration-7, check 2."""
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        version = versions.pop()
        self.assertGreaterEqual(tuple(int(part) for part in version.split(".")), (0, 5, 5))
        contract = (ROOT / "docs" / "contract.md").read_text()
        review = contract.split("### The review of a local run")[1].split("\n### ")[0]
        answers = contract.split("### The answers of a local run")[1].split("\n### ")[0]
        for part in (review, answers):
            flat = " ".join(part.split())
            self.assertIn("test of the main branch", flat)
            self.assertIn("(version 0.5.5)", flat)
        flat = " ".join(review.split())
        for text in ("`records/<stamp>-issue-<N>-main.json`", "`main branch`", "one turn", "3 a person merges",
                     "merge: a person merges: the main branch <base> conflicts with the head commit <head>: <files>",
                     "merge: a person merges: a check failed on the merge with the main branch <base>: <command>",
                     "but the merge commit of a turn and its push"):
            self.assertIn(text, flat)
        self.assertIn("is no round", " ".join(answers.split()))
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("tests the merge of the main branch before each review", product)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertRegex(decisions, r"(?m)^\| B\d+ \|[^\n]*[Tt]he test of the main branch[^\n]*runs before each review "
                                    r"of a local run")
        self.assertRegex(cl.__doc__, r"records/<stamp>-issue-<N>-main\.json")
        self.assertIn("3 a person merges", " ".join(cl.__doc__.split()))


if __name__ == "__main__":
    unittest.main()
