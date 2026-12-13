"""Tests of the small points on the workflow files and on the checkout of a run.
Intent: points-of-the-workflow-files. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host
and no test runs a model: the steps of the workflows run with `bash -e` and stand-ins on the path.
"""

import json
import os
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
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_run as cr  # noqa: E402
from test_run import AGAIN_STEP, AGENT_STEP, PLANNER_STEP, fake, run_cli, run_step  # noqa: E402
from test_workflows import POST_STEP, TEMPLATES, WORKFLOWS, run_block  # noqa: E402

FOLDERS = {"this repo": WORKFLOWS, "the template": TEMPLATES}
TIER_STEP = "Read the tier of the change and the depth of its review"
DIFF_STEP = "Give the diff of each changed file to the reviewer"
FIRST_STEP = "Read the files that the first report did not read"
HEAD = "a" * 40
GIT = ["-c", "user.name=test", "-c", "user.email=test@example.invalid"]
# A review script that fails: it writes an error and ends with 1 for each command.
ERROR = "the review script of the test failed"
FAILS = f'import sys\nsys.stderr.write("{ERROR}\\n")\nsys.exit(1)\n'
NO_ANSWER = "of Charter gave no answer"
PROBE_LINES = {
    TIER_STEP: "the command turns of Charter gave no answer, its error is above: the limit of the turns is 40",
    DIFF_STEP: "the command diffs of Charter gave no answer, its error is above: no diff files, and the reviewer reads the change with git",
    # review-code-calls-the-script-commands, check 4: the two steps ask for the commands of the report.
    FIRST_STEP: "the command second of Charter gave no answer, its error is above: no first report and no second read",
    POST_STEP: "the command round of Charter gave no answer, its error is above: no report to post",
}
RUNNER_FILES = ("GITHUB_STEP_SUMMARY", "GITHUB_OUTPUT", "GITHUB_ENV", "GITHUB_PATH", "GITHUB_STATE")
BRIEFS = {PLANNER_STEP: ("planner-brief.md", "planner.json"), AGAIN_STEP: ("planner-again-brief.md", "planner-again.json"),
          AGENT_STEP: ("brief.md", "agent.json"),
          # a-run-on-the-code-host-checks-private-material: the agent of a correction.
          "Run the agent for the correction": ("private-brief.md", "agent-private.json")}
SANDBOX_SENTENCES = ("The sandbox of this machine puts empty files and folders into this folder, with names such as "
                     "`.bashrc`, `.gitconfig`, `.mcp.json`, and `.claude`.",
                     "They are not of the repo and not of your work: leave them, and do not report them as a change.")


def one_line(text: str) -> str:
    return " ".join(text.split())


def comments(text: str) -> str:
    """The comment lines of a workflow file as one line, without the comment signs."""
    return " ".join(line.strip().lstrip("#").strip() for line in text.splitlines() if line.strip().startswith("#"))


def report(line: str) -> str:
    return (f"{cf.CODE_REVIEW_MARKER}\nCommit: {HEAD}\n\n| item | finding |\n|---|---|\n| a test | no finding |\n\n"
            f"{line}\n\nHighest open severity: low\n")


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def runner(self, review: str | None) -> Path:
        """The folder of the runner: the scripts of Charter as the step of the fetch leaves them, with a stand-in
        for the review script when one is given."""
        runner = self.dir / "runner"
        shutil.rmtree(runner, ignore_errors=True)
        scripts = runner / "charter" / "charter" / "scripts"
        shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SCRIPTS.parent / "schema", scripts.parent / "schema")
        if review is not None:
            (scripts / "charter_review.py").write_text(review)
        (runner / "changed").write_bytes("\0".join(["src/a.py", "src/b.py", "intents/x.md"]).encode())
        return runner

    def repo(self) -> Path:
        """A git repo with a contract, a base commit that the name `origin/main` holds, and a head commit."""
        repo = self.dir / "repo"
        shutil.rmtree(repo, ignore_errors=True)
        repo.mkdir()
        git = ["git", "-C", str(repo), *GIT]
        subprocess.run([*git, "init", "-q", "-b", "main"], check=True, capture_output=True)
        (repo / "charter.toml").write_text((ROOT / "tests" / "samples" / "repo.toml").read_text())
        subprocess.run([*git, "add", "-A"], check=True, capture_output=True)
        subprocess.run([*git, "commit", "-q", "-m", "base"], check=True, capture_output=True)
        subprocess.run([*git, "update-ref", "refs/remotes/origin/main", "HEAD"], check=True, capture_output=True)
        for path in ("src/a.py", "src/b.py"):
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text("x\n")
        subprocess.run([*git, "add", "-A"], check=True, capture_output=True)
        subprocess.run([*git, "commit", "-q", "-m", "head"], check=True, capture_output=True)
        return repo

    def step(self, folder: Path, name: str, review: str | None, record: dict | None = None) -> tuple[int, str, Path]:
        """Runs one step of the workflow `review-code` of the folder. Returns the exit code, the output, and the
        folder of the runner. The record is the result message of the first run of the reviewer."""
        runner, repo = self.runner(review), self.repo()
        (self.dir / "bin").mkdir(exist_ok=True)
        gh = self.dir / "bin" / "gh"
        gh.write_text('#!/bin/sh\ncp "$5" "$POSTED"\n')
        gh.chmod(0o755)
        execution, output = self.dir / "execution.json", self.dir / "output"
        output.write_text("")
        execution.unlink(missing_ok=True)
        if record is not None:
            execution.write_text(json.dumps([{"type": "system"}, record]))
        env = {**os.environ, "PATH": f"{self.dir / 'bin'}:{os.environ['PATH']}", "BASE_REF": "main",
               "RUNNER_TEMP": str(runner), "GITHUB_OUTPUT": str(output), "PR_NUMBER": "7",
               "EXECUTION_FILE": str(execution) if record is not None else "", "FIRST_FILE": str(execution),
               "POSTED": str(self.dir / "posted.md")}
        script = run_block((folder / "review-code.yml").read_text(), name)
        done = subprocess.run(["bash", "-e", "-c", script], cwd=repo, capture_output=True, text=True, env=env)
        return done.returncode, done.stdout + done.stderr, runner


class Probes(Temp):
    @unittest.skipUnless(shutil.which("jq"), "jq is not on this computer; the runner of the host has it")
    def test_a_probe_that_fails_says_so_in_the_log(self):
        """points-of-the-workflow-files, check 1: with a review script that fails, each step with a probe ends
        with 0, and its output holds the error of the script and the line of the probe; with the script of this
        repo no step prints such a line. The template and this repo hold the same steps."""
        record = {"type": "result", "result": report("Files not read: src/b.py")}
        for name, line in PROBE_LINES.items():
            self.assertEqual(run_block((WORKFLOWS / "review-code.yml").read_text(), name),
                             run_block((TEMPLATES / "review-code.yml").read_text(), name), name)
            for where, folder in FOLDERS.items():
                with self.subTest(step=name, file=where):
                    code, out, runner = self.step(folder, name, FAILS, record)
                    self.assertEqual(code, 0, out)
                    self.assertIn(ERROR, out)
                    self.assertIn(line, out.splitlines())
                    code, out, runner = self.step(folder, name, None, record)
                    self.assertEqual(code, 0, out)
                    self.assertNotIn(NO_ANSWER, out)
        # What each step does after a probe that fails stays: 40 turns, no diff files, and no second read. Since
        # review-code-calls-the-script-commands, check 4, no report is posted.
        code, out, runner = self.step(WORKFLOWS, TIER_STEP, FAILS, record)
        self.assertIn("turns=40", (self.dir / "output").read_text().splitlines())
        code, out, runner = self.step(WORKFLOWS, DIFF_STEP, FAILS, record)
        self.assertFalse((runner / "review" / "diff").exists(), out)
        code, out, runner = self.step(WORKFLOWS, FIRST_STEP, FAILS, record)
        self.assertIn("second=false", (self.dir / "output").read_text().splitlines())
        (self.dir / "posted.md").unlink(missing_ok=True)
        code, out, runner = self.step(WORKFLOWS, POST_STEP, FAILS, record)
        self.assertFalse((self.dir / "posted.md").exists(), out)

    @unittest.skipUnless(shutil.which("jq"), "jq is not on this computer; the runner of the host has it")
    def test_the_denied_commands_of_the_first_read_are_printed(self):
        """points-of-the-workflow-files, check 2: when a second read starts, the step prints the denied commands
        of the first read and moves its record; with no second read it prints none, because the last step
        prints the ones of the record that stays."""
        denied = [{"tool_name": "Bash", "tool_input": {"command": "git status"}}]
        line = 'denied: Bash {"command":"git status"}'
        for where, folder in FOLDERS.items():
            with self.subTest(file=where):
                record = {"type": "result", "result": report("Files not read: src/b.py"), "permission_denials": denied}
                code, out, runner = self.step(folder, FIRST_STEP, None, record)
                self.assertEqual(code, 0, out)
                self.assertIn("second=true", (self.dir / "output").read_text().splitlines())
                self.assertIn(line, out.splitlines())
                self.assertFalse((self.dir / "execution.json").exists())
                self.assertTrue((runner / "review" / "first-record.json").is_file())
                record = {"type": "result", "result": report("Files not read: none"), "permission_denials": denied}
                code, out, runner = self.step(folder, FIRST_STEP, None, record)
                self.assertEqual(code, 0, out)
                self.assertIn("second=false", (self.dir / "output").read_text().splitlines())
                self.assertNotIn(line, out)
                self.assertTrue((self.dir / "execution.json").is_file())


class Agents(Temp):
    def test_the_agent_gets_no_file_of_the_runner(self):
        """points-of-the-workflow-files, check 4: the command of the planner, of its second try, of the
        developer, and of the agent of a correction starts with none of the five variables of the runner, and with the token of the model."""
        for where, folder in FOLDERS.items():
            text = (folder / "run.yml").read_text()
            for name, (brief, result) in BRIEFS.items():
                with self.subTest(file=where, step=name):
                    work = self.dir / "work"
                    shutil.rmtree(work, ignore_errors=True)
                    (work / "runner" / "run").mkdir(parents=True)
                    (work / "repo").mkdir()
                    (work / "runner" / "run" / "settings.json").write_text("{}")
                    (work / "runner" / "run" / brief).write_text("the brief\n")
                    fake(work, "claude", 'env > "$SEEN"\ncat > /dev/null\necho \'{"type": "result", "subtype": "success"}\'\n')
                    env = {"RUNNER_TEMP": str(work / "runner"), "MAX_TURNS": "5", "CLAUDE_CODE_OAUTH_TOKEN": "model",
                           "SEEN": str(work / "seen.txt"), **{key: str(work / key) for key in RUNNER_FILES}}
                    code, out = run_step(run_block(text, name), work / "repo", env, work / "bin")
                    self.assertEqual(code, 0, out)
                    seen = dict(line.split("=", 1) for line in (work / "seen.txt").read_text().splitlines() if "=" in line)
                    for key in RUNNER_FILES:
                        self.assertNotIn(key, seen)
                    self.assertEqual(seen.get("CLAUDE_CODE_OAUTH_TOKEN"), "model")
                    self.assertEqual(seen.get("MAX_TURNS"), "5")
                    self.assertEqual(json.loads((work / "runner" / "run" / result).read_text())["subtype"], "success")


class Texts(Temp):
    def test_the_comments_say_each_thing_one_time(self):
        """points-of-the-workflow-files, check 3: the comments of the workflow files and of their templates, and
        the command `record` with the name of a file that is not there."""
        for where, folder in FOLDERS.items():
            with self.subTest(file=where):
                code = comments((folder / "review-code.yml").read_text())
                for part in ("The command above took only the names that are changed files of the change request: "
                             "no other text of the report reaches the file.",
                             "so this step prints the ones of the first read. No later step reads the record of the first read."):
                    self.assertEqual(code.count(part), 1, part)
                for name in ("review-code.yml", "review-intents.yml"):
                    post = comments((folder / name).read_text())
                    self.assertEqual(post.count("With a marker line that a line `Commit:` follows directly, the text starts at "
                                                "the last such line. With no such line, it starts at the first line with a marker. "
                                                "In each case it starts at the last marker of that line."), 1, name)
                    self.assertNotIn("A sentence before the last marker of the line is left out", post)
                run = (folder / "run.yml").read_text()
                self.assertEqual(comments(run).count(
                    "The commands `record` and `outcome` of this workflow name the file of the second try of the planner in "
                    "each case. The script gives nothing for a file that is not there, so a run with no second try is no fault."), 1)
                self.assertEqual(run.count('--agent "$RUN/planner-again.json"'), 4)
        agent = self.dir / "agent.json"
        agent.write_text(json.dumps({"type": "result", "subtype": "success", "num_turns": 12, "duration_ms": 65400,
                                     "total_cost_usd": 1.5}))
        commit = "abcdef0123456789abcdef0123456789abcdef01"
        code, alone = run_cli(cr.CMD_RECORD, "--agent", str(agent), "--commit", commit)
        self.assertEqual(code, cc.PASS, alone)
        code, both = run_cli(cr.CMD_RECORD, "--agent", str(agent), "--agent", str(self.dir / "planner-again.json"), "--commit", commit)
        self.assertEqual(code, cc.PASS, both)
        self.assertEqual(both, alone)
        self.assertIn("turns=12", alone)

    def test_the_briefs_name_the_files_of_the_sandbox(self):
        """points-of-the-workflow-files, check 5: each of the three briefs of the developer says what the files
        of the sandbox are, in its fixed part."""
        for name, brief in (("first run", cr.BRIEF), ("answer", cr.ANSWER_BRIEF), ("small points", cr.SMALL_BRIEF)):
            with self.subTest(brief=name):
                for sentence in SANDBOX_SENTENCES:
                    self.assertEqual(one_line(brief).count(sentence), 1)
        issue = self.dir / "issue.json"
        issue.write_text(json.dumps({"number": 7, "title": "Add the store", "body": "Goal.\n\nIntent: intents/a.md\n", "state": "OPEN"}))
        out = self.dir / "brief.md"
        code, printed = run_cli("brief", "--issue", str(issue), "--intent", "intents/a.md", "--out", str(out))
        self.assertEqual(code, cc.PASS, printed)
        text = out.read_text()
        self.assertIn(SANDBOX_SENTENCES[0], one_line(text[:text.index(cr.DATA_LINE)]))

    def test_the_document_and_the_version(self):
        """points-of-the-workflow-files, check 6."""
        document = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ("The error of the script stays in the log, and the step prints one line when the command gives no answer.",
                     "The step before the second read prints the denied commands of the first read",
                     "the variables `GITHUB_STEP_SUMMARY`, `GITHUB_OUTPUT`, `GITHUB_ENV`, `GITHUB_PATH`, and `GITHUB_STATE` "
                     "are not in its environment",
                     "the brief says that they are not of the repo"):
            self.assertIn(part, document)
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 40))


if __name__ == "__main__":
    unittest.main()
