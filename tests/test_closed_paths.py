"""Tests of the closed paths in the brief of a planner. Intent: closed-paths-for-the-planner.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and
no test runs an agent: the settings come from the contract checker on a contract in a temporary folder, and the
steps of the workflow run with `bash -e` and a fake planner on the path.
"""

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_run as cr  # noqa: E402
import test_boundary  # noqa: E402
import test_planner  # noqa: E402
from test_boundary import DEFAULT_NO_WRITE, boundary  # noqa: E402
from test_planner import FILES, GOOD, INTENT, TITLE, git  # noqa: E402
from test_run import (AGAIN_STEP, BRANCH_STEP, BRIEF_STEP, FORM_STEP, PLANNED_STEP, PLANNER_BRIEF_STEP,  # noqa: E402
                      PLANNER_STEP, evaluate, fake, if_of, run_cli, run_step)
from test_workflows import run_block, step_text  # noqa: E402

ISSUE = {"number": 7, "title": TITLE, "body": "The store.\n"}
FIRST_SENTENCE = "A run with no person cannot change a file under the paths below."
SENTENCES = (
    FIRST_SENTENCE + " The developer after you works under the same rule, and no agent of this run can do that part.",
    "A script puts your intent at its path.",
    "Plan no part of the scope and no check that needs a change of a file under one of these paths.",
    "When the issue gives more than one way, take a way that needs no such change.",
    "When the work item cannot be done with no such change, write the reason to `.charter-run/blocked.md` and stop: "
    "name the files, and say that a person builds this work item.",
)
REASON = "This work item needs a change of `.github/workflows/run.yml`, a closed path. A person builds this work item."


def helpers_of(base: type) -> type:
    """The class with its helpers and without its tests, so that no test of another file runs a second time here."""
    return type(f"{base.__name__}Helpers", (base,), {name: None for name in dir(base) if name.startswith("test")})


def one_line(text: str) -> str:
    return " ".join(text.split())


def shown(paths: list[str]) -> str:
    return "\n\n" + "\n".join(f"    `{path}`" for path in paths) + "\n\n"


class Reader(helpers_of(test_boundary.Settings)):
    def file(self, data: object) -> Path:
        path = self.dir / "settings.json"
        path.write_text(json.dumps(data))
        return path

    def test_the_closed_paths_are_the_patterns_of_the_contract(self):
        """closed-paths-for-the-planner, check 1: from settings that the contract checker built, the reader gives
        each pattern of `boundary.no_write`, in its order, also a pattern that the list of the sandbox holds as
        files. A rule of a read, a rule on a path outside the folder, the folder itself, and a rule in another
        form give nothing. Settings with no rule give an empty list; a file that is no JSON object cannot run."""
        self.assertEqual(cr.closed_paths(self.file(self.settings(boundary(DEFAULT_NO_WRITE))), self.dir), DEFAULT_NO_WRITE)
        self.assertEqual(cr.closed_paths(self.file(self.settings()), self.dir), [])
        self.files("src/a.lock", "src/deep/b.lock")
        patterns = ["charter.toml", "locks/**", "src/**/*.lock"]
        settings = self.settings(boundary(patterns, [".env"]))
        self.assertEqual(cr.closed_paths(self.file(settings), self.dir), patterns)
        self.assertNotIn(f"{self.dir.as_posix()}/src/**/*.lock", settings[cc.SET_SANDBOX][cc.SET_FILESYSTEM][cc.SET_DENY_WRITE])
        # The folder of the repo, given as a relative path, is read from its real place.
        self.assertEqual(cr.closed_paths(self.file(settings), self.dir / "src" / ".."), patterns)
        base = self.dir.as_posix()
        rules = [cc.RULE_EDIT.format(path=f"{base}/docs/**"), cc.RULE_READ.format(path=f"{base}/.env"),
                 cc.RULE_EDIT.format(path="/elsewhere/intents/**"), cc.RULE_EDIT.format(path=f"{base}/"),
                 cc.RULE_EDIT.format(path=f"{base}-other/a.md"), f"Write(/{base}/b.md)", 7, f"{base}/c.md"]
        self.assertEqual(cr.closed_paths(self.file({cc.SET_PERMISSIONS: {cc.SET_DENY: rules}}), self.dir), ["docs/**"])
        for empty in ({}, {cc.SET_PERMISSIONS: {}}, {cc.SET_PERMISSIONS: {cc.SET_DENY: []}}, {cc.SET_PERMISSIONS: None}):
            self.assertEqual(cr.closed_paths(self.file(empty), self.dir), [])
        with self.assertRaises(cc.CannotRun):
            cr.closed_paths(self.file(["no object"]), self.dir)
        with self.assertRaises(cc.CannotRun):
            cr.closed_paths(self.dir / "missing.json", self.dir)


class Brief(helpers_of(test_boundary.Settings)):
    def test_the_brief_names_the_closed_paths(self):
        """closed-paths-for-the-planner, check 2: with closed paths, the brief of the planner names each one above
        the line that marks the issue as data and holds the five sentences of the scope. With none, the brief
        holds no such part. The command `brief` gives the part with `--settings` and `--root`; the answer of a
        planner and the brief of the developer hold no such part."""
        brief = cr.planner_brief(ISSUE, INTENT, None, DEFAULT_NO_WRITE)
        fixed = brief[:brief.index(cr.DATA_LINE)]
        for sentence in SENTENCES:
            with self.subTest(sentence=sentence[:40]):
                self.assertIn(sentence, one_line(fixed))
        self.assertIn(shown(DEFAULT_NO_WRITE), fixed)
        self.assertLess(fixed.index("8. When you cannot plan"), fixed.index(FIRST_SENTENCE))
        for none in (None, []):
            self.assertNotIn(FIRST_SENTENCE, cr.planner_brief(ISSUE, INTENT, None, none))
        self.assertEqual(cr.planner_brief(ISSUE, INTENT, None, []), cr.planner_brief(ISSUE, INTENT))
        # The command, on the settings of a contract. The lines of tests of the repo follow the closed paths.
        self.files("intents/a.md")
        (self.dir / "intents" / "a.md").write_text("1. A check.\n   test: `tests/a.py::A.test_one`\n")
        settings = self.dir / "settings.json"
        settings.write_text(json.dumps(self.settings(boundary(["charter.toml", "intents/**", ".github/**"]))))
        issue = self.dir / "issue.json"
        issue.write_text(json.dumps({**ISSUE, "state": "OPEN"}))
        out = self.dir / "brief.md"
        common = ("brief", "--issue", str(issue), "--intent", INTENT, "--root", str(self.dir), "--settings", str(settings),
                  "--out", str(out))
        self.assertEqual(run_cli(*common, "--role", "planner"), (cc.PASS, "planner=true\n"))
        text = out.read_text()
        fixed = text[:text.index(cr.DATA_LINE)]
        self.assertIn(shown(["charter.toml", "intents/**", ".github/**"]), fixed)
        self.assertLess(fixed.index(FIRST_SENTENCE), fixed.index("    test: `tests/a.py::A.test_one`"))
        self.assertEqual(text, cr.planner_brief(json.loads(issue.read_text()), INTENT, self.dir,
                                                ["charter.toml", "intents/**", ".github/**"]))
        # The settings with no folder of the repo cannot run.
        out.unlink()
        code, printed = run_cli("brief", "--role", "planner", "--issue", str(issue), "--intent", INTENT,
                                "--settings", str(settings), "--out", str(out))
        self.assertEqual(code, cc.CANNOT_RUN, printed)
        self.assertIn("--settings needs --root", printed)
        self.assertFalse(out.exists())
        # Settings that close paths, none of them under this folder: the brief holds no part, and the log says it.
        other = self.dir / "other"
        other.mkdir()
        log = io.StringIO()
        with contextlib.redirect_stderr(log):
            code, printed = run_cli("brief", "--role", "planner", "--issue", str(issue), "--intent", INTENT, "--root", str(other),
                                    "--settings", str(settings), "--out", str(out))
        self.assertEqual((code, printed), (cc.PASS, "planner=true\n"))
        self.assertNotIn(FIRST_SENTENCE, out.read_text())
        self.assertEqual(log.getvalue(), f"the settings close paths to an edit, and none is under {other.as_posix()}: the brief "
                                         "names no closed path\n")
        # The answer of a planner, and the developer.
        reports = self.dir / "comments.json"
        reports.write_text(json.dumps([test_planner.report("high")]))
        self.assertEqual(run_cli(*common, "--role", "planner", "--reports", str(reports)), (cc.PASS, "planner=true\n"))
        self.assertNotIn(FIRST_SENTENCE, out.read_text())
        self.assertEqual(run_cli(*common), (cc.PASS, ""))
        self.assertNotIn(FIRST_SENTENCE, out.read_text())


class Workflow(test_planner.Temp):
    def test_a_work_item_that_needs_a_closed_path_stops_after_the_planner(self):
        """closed-paths-for-the-planner, check 3: in each file, the step that writes the brief of the planner gives
        the settings of the run in a first run and not in an answer. The steps run with `bash -e` and a fake
        planner: the brief that the planner gets names the closed paths; a planner that writes a reason ends the
        run as blocked with that reason, with no second try and no brief of the developer; a planner that writes
        a good intent goes on."""
        for name, text in FILES.items():
            with self.subTest(file=name):
                script = run_block(text, PLANNER_BRIEF_STEP)
                self.assertEqual(script.count('--settings "$RUN/settings.json"'), 1)
                first = script[script.index("else\n"):]
                self.assertIn('--root . --settings "$RUN/settings.json" --out "$RUN/planner-brief.md"', first)
                self.assertNotIn("--reports", first)
                self.assertEqual(script, run_block(FILES["this workflow"], PLANNER_BRIEF_STEP))
        self.run_the_steps("stops", REASON)
        self.run_the_steps("goes on", None)

    def run_the_steps(self, case: str, reason: str | None) -> None:
        with self.subTest(case=case):
            folder = self.dir / case.replace(" ", "-")
            repo, runner = (folder / "repo").resolve(), folder / "runner"
            run = runner / "run"
            run.mkdir(parents=True)
            (repo / "intents").mkdir(parents=True)
            (repo / "intents" / "a.md").write_text("# Intent a\n")
            git(repo, "init", "-q", "-b", "main")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "base")
            closed = ["charter.toml", "intents/**", ".github/**"]
            rules = [cc.RULE_EDIT.format(path=f"{repo.resolve().as_posix()}/{path}") for path in closed]
            (run / "settings.json").write_text(json.dumps({cc.SET_PERMISSIONS: {cc.SET_DENY: rules}}))
            (run / "issue.json").write_text(json.dumps({**ISSUE, "state": "OPEN"}))
            writes = ('printf "%s\\n" "$REASON" > .charter-run/blocked.md\n' if reason is not None
                      else 'printf "%s" "$GOOD" > .charter-run/intent.md\n')
            fake(folder, "claude", 'mkdir -p .charter-run\ncat > "$SEEN"\n' + writes
                 + 'echo \'{"type": "result", "subtype": "success", "is_error": false, "num_turns": 3}\'\n')
            output = folder / "output"
            env = {"RUNNER_TEMP": str(runner), "BRANCH": "run/7", "MAX_TURNS": "5", "CLAUDE_CODE_OAUTH_TOKEN": "model",
                   "INTENT": INTENT, "GITHUB_OUTPUT": str(output), "CHARTER_SCRIPTS": str(SCRIPTS), "PLANNER": "true",
                   "SEEN": str(folder / "seen.md"), "REASON": reason or "", "GOOD": GOOD}
            text = FILES["this workflow"]
            first = "".join(run_block(text, step) for step in (BRANCH_STEP, PLANNER_BRIEF_STEP, PLANNER_STEP, FORM_STEP))
            code, out = run_step(first, repo, env, folder / "bin")
            self.assertEqual(code, 0, out)
            seen = (folder / "seen.md").read_text()
            fixed = seen[:seen.index(cr.DATA_LINE)]
            self.assertIn(FIRST_SENTENCE, one_line(fixed))
            self.assertIn(shown(closed), fixed)
            self.assertEqual(output.read_text(), "planner=true\nagain=false\n")
            self.assertFalse(evaluate(if_of(step_text(text, AGAIN_STEP)), {"steps.form.outputs.again": "false"}))
            code, out = run_step(run_block(text, PLANNED_STEP) + run_block(text, BRIEF_STEP), repo, {**env, "AGAIN": "false"},
                                 folder / "bin")
            self.assertFalse((repo / ".charter-run").exists())
            if reason is None:
                self.assertEqual(code, 0, out)
                self.assertEqual((repo / INTENT).read_text(), GOOD)
                self.assertTrue((run / "brief.md").is_file())
            else:
                self.assertEqual(code, 1, out)
                self.assertEqual((run / "reason").read_text().strip(), f"the planner: the agent stopped: {reason}")
                self.assertFalse((repo / INTENT).exists())
                self.assertFalse((run / "brief.md").exists())


class Texts(unittest.TestCase):
    def test_the_document(self):
        """closed-paths-for-the-planner, check 4: the document of the contract names the option, the source of the
        paths, what the brief says, the stop after the planner, and the two cases of the option that give no such
        part."""
        contract = (ROOT / "docs" / "contract.md").read_text()
        section = one_line(contract[contract.index("### A planned run\n"):contract.index("## The record of a run\n")])
        for part in ("--root . --settings settings.json --out brief.md",
                     "With `--settings`, the brief names the paths that the settings of the run close to a write, as the "
                     "contract gives them in `boundary.no_write`.",
                     "the planner plans no part and no check that needs a change of such a path",
                     "takes a way of the issue that needs none",
                     "stops with the reason in `.charter-run/blocked.md`: the files, and the sentence that a person builds "
                     "the work item",
                     "Such a run ends as blocked after the planner, before the developer works.",
                     "`--settings` with no `--root` cannot run.",
                     "Settings that close paths, none of them under the folder of the repo, give a brief with no such part "
                     "and one line in the log of the step."):
            with self.subTest(part=part):
                self.assertIn(part, section)
        self.assertIn("With --settings and --root, that brief names the paths that the settings of the run in FILE close "
                      "to a write", one_line(cr.__doc__))


if __name__ == "__main__":
    unittest.main()
