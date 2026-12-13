"""Tests of the check of private material in the workflow `run`, before a run on the code host publishes its change.
Intent: a-run-on-the-code-host-checks-private-material. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test runs an agent: the real steps of the workflow run with `bash -e`, the scripts of this version, and stand-ins on
the path for `gh`, for `claude`, and for the clone of the organization source, which copies a local repo of the sample
organization and hands each other call to git. The repo of a run is a shallow clone, as the checkout of the code host
makes it. Each sample value is built from its parts when the test runs, so no file of the repo holds a value that a
text pattern of the sample organization, or of the organization of this repo, matches.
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
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_run as cr  # noqa: E402
from test_answer import READARRAY  # noqa: E402
from test_private_material_before_publish import MAIL, no_value  # noqa: E402
from test_run import (AGENT_STEP, ANSWER_PUBLISH_STEP, BRANCH_STEP, GATE_STEP, ORG, OUTCOME_STEP,  # noqa: E402
                      PUBLISH_STEP, REPO, RESULT_STEP, TEMPLATES, WORKFLOWS, env_of, evaluate, if_of, steps_of)
from test_workflows import run_block, step_text  # noqa: E402

FILES = {"this workflow": (WORKFLOWS / "run.yml").read_text(), "the template": (TEMPLATES / "run.yml").read_text()}
SCRIPTS = ROOT / "charter" / "scripts"
PRIVATE_STEP = "Check the result for private material"
CORRECTION_STEP = "Run the agent for the correction"
CORRECTED_STEP = "Take and check the result of the correction"
NEW_STEPS = (PRIVATE_STEP, CORRECTION_STEP, CORRECTED_STEP)
GIT = shutil.which("git")
GIT_USER = ("-c", "user.name=tester", "-c", "user.email=tester@example.invalid")
TITLE = "Add the owner of the app"
INTENT = "intents/a.md"
PLANNED_INTENT = "intents/work-item-7.md"
ADDRESS = "https://example.com/org/rules"
FIELD = "text.private_material_patterns"
STAYS = "private material stays after the correction: the run publishes, and the verdict gives the merge to a person"
NO_COMMAND = ("the command private of Charter gave no answer, its error is above: the run publishes with no check of "
              "private material, and the verdict checks the text")
TITLE_FAILED = ("the title of the issue could not be read for the check of private material, its error is above: the run "
                "stops")
PROBE_FAILED ="the probe of the command private of Charter failed, its error is above: the run stops"
GOOD = {"type": "result", "subtype": "success", "is_error": False, "num_turns": 12, "duration_ms": 65400,
        "total_cost_usd": 1.5, "modelUsage": {"claude-opus-5-5": {}}}
GOOD_CORRECTION = {**GOOD, "num_turns": 3, "duration_ms": 9000, "total_cost_usd": 0.25}
FAILED = {"type": "result", "subtype": "error_max_turns", "is_error": True}
URL = "https://example.invalid/owner/name/pull/8"
# The stand-ins. `claude` records what the agent of the correction finds when it starts: whether the clone of the
# organization source is on the disk, its brief, and the files of `.charter-run/`; then it runs the change of the test
# and prints its result. `git` copies the sample organization for a clone and hands each other call to git.
CLAUDE = ('cat > "$SEEN/brief.md"\n'
          'if [ -e "$CLONE" ]; then echo present > "$SEEN/clone"; else echo absent > "$SEEN/clone"; fi\n'
          'ls -A .charter-run > "$SEEN/files" 2>/dev/null || true\n'
          'sh "$ACTION"\n'
          'cat "$AGENT_RESULT"\n')
GIT_STAND_IN = ('for a in "$@"; do\n'
                '  if [ "$a" = clone ]; then\n'
                '    for b in "$@"; do last="$b"; done\n'
                '    mkdir -p "$(dirname "$last")"; cp -R "$ORG_REPO" "$last"; echo clone >> "$SEEN/clones"; exit 0\n'
                '  fi\n'
                'done\n'
                f'exec {GIT} "$@"\n')
GH = 'printf "%s\\n" "$*" >> "$SEEN/gh"\nprintf "%s\\n" "$TITLE_OF_ISSUE"\n'


def publish_if(text: str, private: str = "success", corrected: str = "skipped") -> bool:
    """The condition of the step that publishes a first run, after the steps of the gate, of the check, and of the
    correction: a step that failed makes `success()` false."""
    ok = private == "success" and corrected in ("success", "skipped")
    return evaluate(if_of(step_text(text, PUBLISH_STEP)), {"success": ok, "always": True, "failure": not ok,
                                                          "steps.result.outcome": "success",
                                                          "steps.gate.outcome": "success"})


class Steps(unittest.TestCase):
    def test_the_steps_stand_after_the_gate(self):
        """a-run-on-the-code-host-checks-private-material, check 1."""
        for name, text in FILES.items():
            with self.subTest(file=name):
                steps = steps_of(text)
                at = steps.index(GATE_STEP)
                self.assertEqual(steps[at + 1:at + 4], list(NEW_STEPS))
                self.assertEqual(steps[at + 4], PUBLISH_STEP)
                for step, step_id in zip(NEW_STEPS, ("private", "correction", "corrected")):
                    block = step_text(text, step)
                    self.assertIn(f"        id: {step_id}\n", block)
                    self.assertEqual(block, step_text(FILES["this workflow"], step))
                self.assertIsNone(if_of(step_text(text, PRIVATE_STEP)))
                for step in (CORRECTION_STEP, CORRECTED_STEP):
                    self.assertEqual(if_of(step_text(text, step)), "steps.private.outputs.again == 'true'")
                secrets = {step: {value for value in env_of(step_text(text, step)).values() if "secrets." in value}
                           for step in NEW_STEPS}
                self.assertEqual(secrets[PRIVATE_STEP], {"${{ secrets.GITHUB_TOKEN }}"})
                self.assertEqual(secrets[CORRECTION_STEP], {"${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}"})
                self.assertEqual(secrets[CORRECTED_STEP], {"${{ secrets.CHARTER_ORG_TOKEN }}", "${{ secrets.GITHUB_TOKEN }}"})
                correction = step_text(text, CORRECTION_STEP)
                self.assertEqual(env_of(correction), {"CLAUDE_CODE_OAUTH_TOKEN": "${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}",
                                                      "MODEL": "${{ steps.settings.outputs.developer_model }}"})
                self.assertIn("        continue-on-error: true\n        timeout-minutes: 30\n", correction)
                self.assertEqual(run_block(text, CORRECTION_STEP),
                                 run_block(text, AGENT_STEP).replace("brief.md", "private-brief.md")
                                 .replace("agent.json", "agent-private.json"))
                check = run_block(text, PRIVATE_STEP)
                self.assertLess(check.index("trap 'rm -rf \"${S[3]}\"' EXIT"), check.index("charter_run.py\" private --help"))
                self.assertLess(check.index('rm -rf "${S[3]}"\n'), check.index("charter_run.py\" brief"))
                # The conditions of the steps that publish do not change: a failed step of the check stops them.
                self.assertTrue(publish_if(text))
                self.assertTrue(publish_if(text, corrected="success"))
                self.assertFalse(publish_if(text, private="failure"))
                self.assertFalse(publish_if(text, corrected="failure"))
                for step in (PUBLISH_STEP, ANSWER_PUBLISH_STEP):
                    self.assertIn('--agent "$RUN/planner-again.json" --agent "$RUN/agent-private.json" --commit',
                                  run_block(text, step))
                self.assertIn('--agent "$RUN/planner-again.json" --agent "$RUN/agent-private.json" --url',
                              run_block(text, OUTCOME_STEP))


class Flow(unittest.TestCase):
    """An origin repo with the sample contract, a shallow clone of it as the folder of the run, the folder of the
    runner, a repo of the sample organization source, and the stand-ins."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.bin, self.seen, self.cache = self.dir / "bin", self.dir / "seen", self.dir / "cache"
        for folder in (self.bin, self.seen, self.dir / "home"):
            folder.mkdir()
        self.clone = cc.cache_path(ADDRESS, self.cache)
        self.scripts = SCRIPTS
        self.org = self.org_repo(ORG.read_text())
        for name, script in (("claude", CLAUDE), ("git", GIT_STAND_IN), ("gh", GH)):
            (self.bin / name).write_text("#!/bin/sh\n" + script)
            (self.bin / name).chmod(0o755)
        self.origin = self.dir / "origin"
        self.setUp_origin()
        self.action = self.dir / "action.sh"
        self.action.write_text("true\n")
        self.result = self.dir / "agent-result.json"
        self.result.write_text(json.dumps(GOOD_CORRECTION))
        self.answer = False
        self.planner = False

    def setUp_origin(self) -> None:
        """The origin: the sample contract, with a closed path, on a main branch of two commits."""
        self.origin.mkdir()
        self.git(self.origin, "init", "-q", "-b", "main")
        self.write(self.origin, {"charter.toml": REPO.read_text() + '\n[boundary]\nno_write = ["contract.toml"]\n',
                                 "README.md": "The app.\n"})
        self.commit(self.origin, "one")
        self.write(self.origin, {"docs/product.md": "The product.\n"})
        self.commit(self.origin, "two")

    def org_repo(self, text: str) -> Path:
        org = self.dir / "org-source"
        shutil.rmtree(org, ignore_errors=True)
        org.mkdir()
        (org / "organization.toml").write_text(text)
        self.git(org, "init", "-q", "-b", "main")
        self.commit(org, "rules")
        self.git(org, "tag", "v1")
        # A clone has the remote `origin`; the steps set its address after the clone.
        self.git(org, "remote", "add", "origin", ADDRESS)
        return org

    def git(self, cwd: Path, *args: str) -> str:
        return subprocess.run([GIT, *GIT_USER, *args], cwd=cwd, capture_output=True, text=True, check=True).stdout

    def write(self, root: Path, files: dict) -> None:
        for path, text in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text)

    def commit(self, root: Path, message: str) -> str:
        self.git(root, "add", "--all")
        self.git(root, "commit", "-q", "-m", message)
        return self.git(root, "rev-parse", "HEAD").strip()

    def start(self, answer: bool = False, planner: bool = False) -> None:
        """The folder of the run, a shallow clone of the main branch, on the branch of the run after the step that
        opens it. An answer fetches the branch of the first run first, as the step that reads the issue does."""
        self.answer, self.planner = answer, planner
        if answer:
            self.git(self.origin, "switch", "-q", "-c", "run/7")
            files = {"src/app.py": "x = 1\n"}
            if planner:
                files[PLANNED_INTENT] = "# Intent: the owner\n"
            self.write(self.origin, files)
            self.commit(self.origin, f"{TITLE} (#7)")
            self.git(self.origin, "switch", "-q", "main")
        self.work = self.dir / "work"
        self.git(self.dir, "clone", "-q", "--depth", "1", f"file://{self.origin}", str(self.work))
        self.assertEqual(self.git(self.work, "rev-parse", "--is-shallow-repository").strip(), "true")
        if answer:
            self.git(self.work, "fetch", "-q", "--no-tags", "--depth", "1", "origin",
                     "+refs/heads/run/7:refs/remotes/origin/run/7")
        self.run_dir = self.dir / "runner" / "run"
        self.run_dir.mkdir(parents=True)
        shutil.copy(self.work / "charter.toml", self.run_dir / "charter.toml")
        (self.run_dir / "issue.json").write_text(json.dumps({"number": 7, "title": TITLE, "state": "OPEN",
                                                             "body": f"Goal.\n\nIntent: {INTENT}\n"}))
        (self.run_dir / "settings.json").write_text("{}")
        if planner:
            (self.run_dir / "planned").mkdir()
            (self.run_dir / "planned" / "intent.md").write_text("# Intent: the owner\n")
            (self.run_dir / "planner-answers.md").write_text("Corrected: the intent names the owner\n")
        code, out, _ = self.step(BRANCH_STEP)
        self.assertEqual(code, 0, out)
        self.base = (self.run_dir / "base").read_text().strip()

    def step(self, name: str, text: str | None = None) -> tuple[int, str, dict[str, str]]:
        """Run the script of one step in the folder of the run, with the values of its `env:`; returns the exit code,
        the log, and the outputs."""
        output = self.dir / "output"
        output.write_text("")
        env = {"PATH": f"{self.bin}:{os.environ['PATH']}", "HOME": str(self.dir / "home"),
               "RUNNER_TEMP": str(self.run_dir.parent), "CHARTER_SCRIPTS": str(self.scripts),
               "CHARTER_CACHE_DIR": str(self.cache), "GITHUB_OUTPUT": str(output), "GITHUB_REPOSITORY": "owner/name",
               "ISSUE": "7", "INTENT": PLANNED_INTENT if self.planner else INTENT, "BRANCH": "run/7",
               "ANSWER": "true" if self.answer else "", "ANSWER_ROUND": "2" if self.answer else "",
               "PLANNER": "true" if self.planner else "", "PLANNED": "true" if self.planner else "",
               "CHARTER_ORG_TOKEN": "org-secret-value", "GITHUB_TOKEN": "read-secret-value",
               "CLAUDE_CODE_OAUTH_TOKEN": "model", "MODEL": "", "MAX_TURNS": "5", "ORG_REPO": str(self.org),
               "SEEN": str(self.seen), "CLONE": str(self.clone), "ACTION": str(self.action),
               "AGENT_RESULT": str(self.result), "TITLE_OF_ISSUE": TITLE}
        # A shell before bash 4 has no `readarray`: the stand-in of the other tests of the workflow gives it.
        done = subprocess.run(["bash", "-e", "-c", READARRAY + run_block(text or FILES["this workflow"], name)], cwd=self.work,
                              capture_output=True, text=True, env=env)
        outputs = dict(line.split("=", 1) for line in output.read_text().splitlines() if "=" in line)
        return done.returncode, done.stdout + done.stderr, outputs

    def first_turn(self, files: dict, request: str | None = None, answers: str | None = None) -> None:
        """What the first agent left: files of the change and the folder `.charter-run/`; then the steps that take the
        result and check it against the boundary."""
        self.write(self.work, files)
        if request is not None:
            self.write(self.work, {".charter-run/change-request.md": request})
        if answers is not None:
            self.write(self.work, {".charter-run/answers.md": answers})
        (self.run_dir / "agent.json").write_text(json.dumps(GOOD))
        for step in (RESULT_STEP, GATE_STEP):
            code, out, _ = self.step(step)
            self.assertEqual(code, 0, f"{step}: {out}")
        self.first = self.git(self.work, "rev-parse", "HEAD").strip()
        self.assertTrue(self.clone.is_dir(), "the step of the gate leaves the clone of the source")

    def correction(self, action: str, result: dict = GOOD_CORRECTION) -> tuple[int, str]:
        """The agent of the correction, with the change of the test; then the step that takes and checks its result."""
        self.action.write_text(action)
        self.result.write_text(json.dumps(result))
        code, out, _ = self.step(CORRECTION_STEP)
        self.assertEqual(code, 0, out)
        code, out, _ = self.step(CORRECTED_STEP)
        return code, out

    def commits(self) -> list[str]:
        return self.git(self.work, "rev-list", f"{self.base}..HEAD").split()

    def pushed_objects(self) -> list[bytes]:
        """The content of each object that a push of the branch sends: each commit, tree, and file of the commits from
        the base to the head that the base does not hold."""
        ids = [line.split()[0] for line in self.git(self.work, "rev-list", "--objects", f"{self.base}..HEAD").splitlines()]
        return [subprocess.run([GIT, "cat-file", "-p", oid], cwd=self.work, capture_output=True, check=True).stdout
                for oid in ids]

    def old_charter(self, broken: bool = False) -> Path:
        """The scripts of a fetched Charter whose `charter_run.py` has no command `private`, as a version before 0.3.74,
        or one whose `charter_run.py` cannot start."""
        old = self.dir / "old" / "charter"
        shutil.rmtree(old.parent, ignore_errors=True)
        shutil.copytree(SCRIPTS, old / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SCRIPTS.parent / "schema", old / "schema")
        source = (old / "scripts" / "charter_run.py").read_text()
        line = "    p = sub.add_parser(CMD_PRIVATE)\n"
        self.assertEqual(source.count(line), 1)
        source = "this is no python (\n" if broken else source.replace(line, "    p = argparse.ArgumentParser()\n")
        (old / "scripts" / "charter_run.py").write_text(source)
        return old / "scripts"


class Run(Flow):
    def test_no_hit_publishes_after_one_turn(self):
        """a-run-on-the-code-host-checks-private-material, check 3."""
        self.start()
        self.first_turn({"src/app.py": "x = 1\n"}, request="The app.\n")
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual(code, 0, out)
        self.assertEqual(outputs, {"again": "false"})
        self.assertIn("no added text matches a text pattern of the contract", out)
        self.assertFalse((self.run_dir / "private-brief.md").exists())
        self.assertEqual(self.git(self.work, "rev-parse", "HEAD").strip(), self.first)
        self.assertFalse(self.clone.exists())
        self.assertFalse((self.work / ".charter-run").exists())
        self.assertEqual((self.seen / "gh").read_text(), "issue view 7 --repo owner/name --json title --jq .title\n")
        # A contract whose organization holds no text pattern checks nothing.
        shutil.rmtree(self.dir / "runner")
        shutil.rmtree(self.work)
        text = ORG.read_text()
        start, end = text.index("[text]\n"), text.index("[change]\n")
        self.org = self.org_repo((text[:start] + text[end:]).replace('  "text.private_material_patterns",\n', ""))
        self.start()
        self.first_turn({"src/app.py": f"owner = '{MAIL}'\n"}, request="The app.\n")
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual(code, 0, out)
        self.assertEqual(outputs, {"again": "false"})
        self.assertIn(cr.msg("private_none"), out)
        self.assertFalse((self.run_dir / "private-brief.md").exists())
        self.assertFalse(self.clone.exists())

    def test_the_clone_is_gone_before_the_correction(self):
        """a-run-on-the-code-host-checks-private-material, check 2: on each path of the step of the check, the clone of
        the organization source is not on the disk when the step ends, and the agent of the correction finds none."""
        cases = {"no hit": ("x = 1\n", None, False), "a hit": (f"owner = '{MAIL}'\n", None, False),
                 "cannot run": ("x = 1\n", "0" * 40, False), "older Charter": ("x = 1\n", None, "old"),
                 "probe fails": ("x = 1\n", None, "broken")}
        for case, (line, base, charter) in cases.items():
            with self.subTest(case=case):
                shutil.rmtree(self.dir / "runner", ignore_errors=True)
                shutil.rmtree(self.dir / "work", ignore_errors=True)
                (self.seen / "clone").unlink(missing_ok=True)
                self.scripts = SCRIPTS
                self.start()
                self.first_turn({"src/app.py": line}, request="The app.\n")
                if base is not None:
                    (self.run_dir / "base").write_text(base + "\n")
                if charter:
                    self.scripts = self.old_charter(broken=charter == "broken")
                code, out, outputs = self.step(PRIVATE_STEP)
                self.assertFalse(self.clone.exists(), out)
                if case == "a hit":
                    self.assertEqual((code, outputs), (0, {"again": "true"}), out)
                    code, out, _ = self.step(CORRECTION_STEP)
                    self.assertEqual(code, 0, out)
                    self.assertEqual((self.seen / "clone").read_text().strip(), "absent")

    def test_the_correction_joins_the_commit_of_the_result(self):
        """a-run-on-the-code-host-checks-private-material, check 4: the rule of E36 on the real result, in a shallow
        clone."""
        self.start()
        self.first_turn({"src/app.py": f"x = 1\nowner = '{MAIL}'\n", "docs/notes.md": "The notes.\n"},
                        request=f"The owner is {MAIL}.\n")
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual((code, outputs), (0, {"again": "true"}), out)
        hits = [f"hit: src/app.py:2: matches a pattern of {FIELD}",
                f"hit: the text of the change request: matches a pattern of {FIELD}"]
        for hit in hits:
            self.assertIn(hit, out)
        no_value(self, out)
        brief = (self.run_dir / "private-brief.md").read_text()
        for hit in hits:
            self.assertIn(f"- {hit[len('hit: '):]}", brief)
        no_value(self, brief)
        self.assertEqual(self.git(self.work, "rev-parse", "HEAD").strip(), self.base)
        code, out = self.correction("printf 'x = 1\\nowner = \"the owner\"\\n' > src/app.py\n"
                                    "printf 'The owner is set.\\n' > .charter-run/change-request.md\n")
        self.assertEqual(code, 0, out)
        self.assertEqual((self.seen / "clone").read_text().strip(), "absent")
        self.assertEqual((self.seen / "files").read_text().split(), ["change-request.md"])
        no_value(self, (self.seen / "brief.md").read_text())
        self.assertIn("no added text matches a text pattern of the contract", out)
        self.assertNotIn(STAYS, out)
        # Exactly one commit stands on the base, with the message of the title of the issue.
        commits = self.commits()
        self.assertEqual(len(commits), 1)
        self.assertEqual(self.git(self.work, "log", "-1", "--format=%B").strip(), f"{TITLE} (#7)")
        self.assertEqual(self.git(self.work, "rev-parse", "HEAD^").strip(), self.base)
        # Its tree holds no value, and no object that the push of the branch sends holds it.
        self.assertEqual(subprocess.run([GIT, "grep", "-F", MAIL, "HEAD"], cwd=self.work, capture_output=True).returncode, 1)
        objects = self.pushed_objects()
        self.assertGreaterEqual(len(objects), 4)
        for content in objects:
            self.assertNotIn(MAIL.encode(), content)
        # The commit of the first turn is on no branch and no other ref.
        self.assertNotEqual(self.first, commits[0])
        self.assertEqual(self.git(self.work, "for-each-ref", "--contains", self.first), "")
        self.assertEqual(self.git(self.work, "branch", "--show-current").strip(), "run/7")
        self.assertEqual((self.run_dir / "out" / "changed").read_bytes().split(b"\0")[:-1], [b"docs/notes.md", b"src/app.py"])
        self.assertEqual((self.run_dir / "out" / "agent" / "change-request.md").read_text(), "The owner is set.\n")
        self.assertTrue(publish_if(FILES["this workflow"], corrected="success"))

    def test_a_hit_that_stays_publishes(self):
        """a-run-on-the-code-host-checks-private-material, check 5."""
        self.start()
        self.first_turn({"src/app.py": f"owner = '{MAIL}'\n"}, request="The app.\n")
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual(outputs, {"again": "true"}, out)
        code, out = self.correction("printf 'The notes.\\n' > notes.md\n")
        self.assertEqual(code, 0, out)
        self.assertIn(f"hit: src/app.py:1: matches a pattern of {FIELD}", out)
        self.assertIn(STAYS, out)
        no_value(self, out)
        self.assertEqual(len(self.commits()), 1)
        self.assertTrue(publish_if(FILES["this workflow"], corrected="success"))

    def test_a_failed_correction_stops_the_run(self):
        """a-run-on-the-code-host-checks-private-material, check 6."""
        for case in ("an error", "a closed path"):
            with self.subTest(case=case):
                shutil.rmtree(self.dir / "runner", ignore_errors=True)
                shutil.rmtree(self.dir / "work", ignore_errors=True)
                self.start()
                self.first_turn({"src/app.py": f"owner = '{MAIL}'\n"}, request="The app.\n")
                code, out, outputs = self.step(PRIVATE_STEP)
                self.assertEqual(outputs, {"again": "true"}, out)
                if case == "an error":
                    code, out = self.correction("printf 'x = 1\\n' > src/app.py\n", FAILED)
                    expected = cr.msg("agent_error", subtype="error_max_turns")
                else:
                    code, out = self.correction("printf 'x = 1\\n' > src/app.py\nprintf 'x\\n' > contract.toml\n")
                    expected = "contract.toml"
                self.assertEqual(code, 1, out)
                self.assertIn(expected, (self.run_dir / "reason").read_text())
                self.assertFalse(publish_if(FILES["this workflow"], corrected="failure"))

    def test_a_check_that_cannot_run_stops_the_run(self):
        """a-run-on-the-code-host-checks-private-material, check 7."""
        self.start()
        self.first_turn({"src/app.py": f"owner = '{MAIL}'\n"}, request="The app.\n")
        (self.run_dir / "base").write_text("0" * 40 + "\n")
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual(code, 2, out)
        self.assertEqual(outputs, {})
        self.assertIn(cr.msg("not_a_commit", base="0" * 40), (self.run_dir / "reason").read_text())
        self.assertFalse((self.run_dir / "private-brief.md").exists())
        self.assertFalse(self.clone.exists())
        self.assertFalse(publish_if(FILES["this workflow"], private="failure"))

    def test_a_title_that_cannot_be_read_stops_the_run(self):
        """a-run-on-the-code-host-checks-private-material, check 7: a failed read of the title of the issue, in the step
        of the check and in the step after the correction, ends the step with the exit code 2 and the line of the
        reason; the clone of the source is gone, and nothing is published."""
        failing = '#!/bin/sh\necho "gh: the request failed" >&2\nexit 1\n'
        self.start()
        self.first_turn({"src/app.py": f"owner = '{MAIL}'\n"}, request="The app.\n")
        working = (self.bin / "gh").read_text()
        (self.bin / "gh").write_text(failing)
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual((code, outputs), (2, {}), out)
        self.assertEqual((self.run_dir / "reason").read_text(), TITLE_FAILED + "\n")
        self.assertIn("gh: the request failed", out)
        self.assertFalse(self.clone.exists())
        self.assertFalse((self.run_dir / "private-brief.md").exists())
        self.assertFalse(publish_if(FILES["this workflow"], private="failure"))
        # The step after the correction: the check before it read the title, and the read fails now.
        (self.run_dir / "reason").unlink()
        for step in (GATE_STEP, PRIVATE_STEP):
            (self.bin / "gh").write_text(working)
            code, out, outputs = self.step(step)
            self.assertEqual(code, 0, out)
        self.assertEqual(outputs, {"again": "true"})
        self.action.write_text("printf 'x = 1\\n' > src/app.py\n")
        code, out, _ = self.step(CORRECTION_STEP)
        self.assertEqual(code, 0, out)
        (self.bin / "gh").write_text(failing)
        code, out, _ = self.step(CORRECTED_STEP)
        self.assertEqual(code, 2, out)
        self.assertEqual((self.run_dir / "reason").read_text(), TITLE_FAILED + "\n")
        self.assertFalse(self.clone.exists())
        self.assertFalse(publish_if(FILES["this workflow"], corrected="failure"))

    def test_an_answer_checks_its_answers(self):
        """a-run-on-the-code-host-checks-private-material, check 8."""
        for planner in (False, True):
            with self.subTest(planner=planner):
                shutil.rmtree(self.dir / "runner", ignore_errors=True)
                shutil.rmtree(self.dir / "work", ignore_errors=True)
                shutil.rmtree(self.origin, ignore_errors=True)
                (self.seen / "gh").unlink(missing_ok=True)
                self.setUp_origin()
                self.start(answer=True, planner=planner)
                head = self.base
                self.first_turn({}, answers=f"Dropped finding: the owner stays {MAIL}\n")
                code, out, outputs = self.step(PRIVATE_STEP)
                self.assertEqual(outputs, {"again": "true"}, out)
                self.assertIn(f"hit: the text of the change request: matches a pattern of {FIELD}", out)
                self.assertNotIn("the title", out)
                self.assertFalse((self.seen / "gh").exists(), "an answer reads no title")
                # The agent replaces the one line of the hit and keeps each other line of its answers.
                code, out = self.correction('grep -v "the owner stays" .charter-run/answers.md > "$SEEN/answers.md"\n'
                                            "printf 'Dropped finding: the owner stays as it is\\n' >> \"$SEEN/answers.md\"\n"
                                            'mv "$SEEN/answers.md" .charter-run/answers.md\n')
                self.assertEqual(code, 0, out)
                self.assertEqual(self.commits()[-1:], self.commits())
                self.assertEqual(self.git(self.work, "rev-parse", "HEAD^").strip(), head)
                self.assertEqual(self.git(self.work, "log", "-1", "--format=%B").strip(),
                                 "Answer the findings of review round 2 (#7)")
                answers = (self.run_dir / "out" / "agent" / "answers.md").read_text()
                self.assertIn("Dropped finding: the owner stays as it is", answers)
                no_value(self, answers)
                self.assertEqual(answers.count("Corrected: the intent names the owner"), 1 if planner else 0)

    def test_an_older_charter_publishes_with_one_line(self):
        """a-run-on-the-code-host-checks-private-material, check 9."""
        self.start()
        self.first_turn({"src/app.py": f"owner = '{MAIL}'\n"}, request="The app.\n")
        self.scripts = self.old_charter()
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual((code, outputs), (0, {"again": "false"}), out)
        self.assertIn("invalid choice: 'private'", out)
        self.assertIn(NO_COMMAND, out)
        self.assertFalse(self.clone.exists())
        self.assertFalse((self.run_dir / "private-brief.md").exists())
        self.scripts = self.old_charter(broken=True)
        code, out, outputs = self.step(GATE_STEP)
        self.assertEqual(code, 0, out)
        code, out, outputs = self.step(PRIVATE_STEP)
        self.assertEqual((code, outputs), (2, {}), out)
        self.assertIn(PROBE_FAILED, (self.run_dir / "reason").read_text())
        self.assertFalse(self.clone.exists())

    def test_the_block_and_the_outcome_count_the_correction(self):
        """a-run-on-the-code-host-checks-private-material, check 10."""
        self.start()
        (self.run_dir / "agent.json").write_text(json.dumps(GOOD))
        agents = [self.run_dir / "agent.json"]
        for correction in (False, True):
            with self.subTest(correction=correction):
                if correction:
                    (self.run_dir / "agent-private.json").write_text(json.dumps(GOOD_CORRECTION))
                    agents.append(self.run_dir / "agent-private.json")
                (self.bin / "gh").write_text('#!/bin/sh\ncp "$7" "$SEEN/comment.md"\n')
                env_url = {"URL": URL}
                done = subprocess.run(["bash", "-e", "-c", run_block(FILES["this workflow"], OUTCOME_STEP)], cwd=self.work,
                                      capture_output=True, text=True,
                                      env={"PATH": f"{self.bin}:{os.environ['PATH']}", "RUNNER_TEMP": str(self.run_dir.parent),
                                           "CHARTER_SCRIPTS": str(SCRIPTS), "ISSUE": "7", "GITHUB_TOKEN": "read-secret-value",
                                           "GITHUB_REPOSITORY": "owner/name", "SEEN": str(self.seen), **env_url})
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertEqual((self.seen / "comment.md").read_text(), cr.outcome("published", "", agents, URL))
                block = cr.record(agents, "1" * 40)
                self.assertIn(f"turns={15 if correction else 12}", block)
                self.assertIn(f"cost_usd={'1.75' if correction else '1.50'}", block)


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """a-run-on-the-code-host-checks-private-material, check 11."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        # one-function-for-each-shared-rule: a later version keeps the check; both manifests name the same version.
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 77))
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("The local run and the run on the code host do it, for a first run and for an answer", product)
        contract = " ".join((ROOT / "docs" / "contract.md").read_text().split())
        for part in ("Check the result for private material", "Run the agent for the correction",
                     "Take and check the result of the correction", "(version 0.3.77)",
                     "A hit in the answers can stay"):
            with self.subTest(part=part):
                self.assertIn(part, contract)


if __name__ == "__main__":
    unittest.main()
