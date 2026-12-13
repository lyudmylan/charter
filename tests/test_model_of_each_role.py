"""Tests of the model of each agent role of the factory. Intent: model-of-each-role.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test starts Claude Code or
calls the code host: the commands run on the sample contracts, and the steps of the workflows run with `bash -e`,
as the host runs them, with stand-ins on the path where a step needs one.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_run as cr  # noqa: E402
from test_answer import READARRAY  # noqa: E402
from test_workflows import TEMPLATES, WORKFLOWS, reviewer_args, reviewer_runs, run_block, step_text  # noqa: E402

SAMPLES = ROOT / "tests" / "samples"
ORG, REPO = SAMPLES / "organization.toml", SAMPLES / "repo.toml"
GATE, BIN_GATE = SCRIPTS / "charter_gate.py", ROOT / "charter" / "bin" / "charter-gate"
ROLES = ("planner", "developer", "intent_reviewer", "code_reviewer")
OPUS, SONNET = "claude-opus-5-5", "claude-sonnet-5-5"
BAD = ("claude opus", "--dangerously-skip-permissions", "Claude-Opus-5-5", "claude-opus-5-5; echo x", "claude-opus-5-5\n",
       "-model", "", "claude-opus-5-5[2m]")
GOOD = (OPUS, SONNET, "claude-opus-5-5[1m]", "claude-haiku-4-5-20251001", "opus")
GIT_USER = ["-c", "user.name=test", "-c", "user.email=test@example.invalid"]

SETTINGS_STEP, PLANNER_STEP, AGAIN_STEP, AGENT_STEP = ("Write the settings of the run", "Run the planner", "Run the planner again",
                                                       "Run the agent")
CORRECTION_STEP = "Run the agent for the correction"   # a-run-on-the-code-host-checks-private-material
TIER_STEP, MODEL_STEP = "Read the tier of the change and the depth of its review", "Read the model of the reviewer"
RUN_FILES = {"this workflow": (WORKFLOWS / "run.yml").read_text(), "the template": (TEMPLATES / "run.yml").read_text()}
# The reviewer workflows: the step that reads the model, and the id of that step.
REVIEWERS = {"review-intents.yml": (MODEL_STEP, "model"), "review-code.yml": (TIER_STEP, "tier")}
NO_COMMAND = "the command model of Charter gave no answer"
# A Charter without the command: argparse refuses the command with the code 2, and each other command runs.
OLD_GATE = ("import subprocess, sys\n"
            "if sys.argv[1:2] == ['model']:\n"
            "    print(\"charter_gate: error: argument command: invalid choice: 'model'\", file=sys.stderr)\n"
            "    sys.exit(2)\n"
            f"sys.exit(subprocess.run([sys.executable, {str(GATE)!r}, *sys.argv[1:]]).returncode)\n")


def with_models(path: Path, **models: str) -> str:
    """The text of a sample contract with a table `[models]` at its end."""
    return path.read_text() + "\n[models]\n" + "".join(f"{role} = {json.dumps(name)}\n" for role, name in models.items())


def outputs(path: Path) -> dict[str, str]:
    return dict(line.split("=", 1) for line in path.read_text().splitlines())


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def fake(self, name: str, script: str) -> None:
        (self.dir / "bin").mkdir(exist_ok=True)
        path = self.dir / "bin" / name
        path.write_text("#!/bin/sh\n" + script)
        path.chmod(0o755)

    def old_charter(self) -> Path:
        """The folder of a fetched Charter whose gate has no command `model`."""
        old = self.dir / "old" / "charter"
        shutil.rmtree(old.parent, ignore_errors=True)
        shutil.copytree(SCRIPTS, old / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SCRIPTS.parent / "schema", old / "schema")
        (old / "scripts" / "charter_gate.py").write_text(OLD_GATE)
        return old.parent

    def bash(self, script: str, cwd: Path, **env: str) -> tuple[int, str]:
        done = subprocess.run(["bash", "-e", "-c", script], cwd=cwd, capture_output=True, text=True,
                              env={**os.environ, "PATH": f"{self.dir / 'bin'}:{os.environ['PATH']}", **env})
        return done.returncode, done.stdout + done.stderr


class Command(Temp):
    def gate(self, *args: str, program: Path = GATE) -> tuple[int, str]:
        command = [str(program)] if program == BIN_GATE else [sys.executable, str(program)]
        done = subprocess.run([*command, *args], capture_output=True, text=True)
        return done.returncode, done.stdout + done.stderr

    def test_the_model_of_each_role(self):
        """model-of-each-role, check 1: the command prints one line for each role: the default of Charter when the
        contract names no model, the value of the repo contract, and a value of the organization source. With
        `--repo-only` it reads the repo contract alone. The wrapper of the plugin gives the same line."""
        for role in ROLES:
            with self.subTest(role=role):
                expected = OPUS if role in ("planner", "developer") else SONNET
                self.assertEqual(self.gate("model", "--role", role, "--contract", str(REPO), "--source", str(ORG)), (0, expected + "\n"))
                self.assertEqual(self.gate("model", "--role", role, "--contract", str(REPO), "--repo-only"), (0, expected + "\n"))
        self.assertEqual(self.gate("model", "--role", "developer", "--contract", str(REPO), "--source", str(ORG), program=BIN_GATE),
                         (0, OPUS + "\n"))
        repo, org = self.dir / "repo.toml", self.dir / "organization.toml"
        repo.write_text(with_models(REPO, developer="claude-opus-5-5[1m]"))
        org.write_text(with_models(ORG, planner="claude-sonnet-5-5", code_reviewer="claude-opus-5-5"))
        found = {role: self.gate("model", "--role", role, "--contract", str(repo), "--source", str(org)) for role in ROLES}
        self.assertEqual(found, {"planner": (0, "claude-sonnet-5-5\n"), "developer": (0, "claude-opus-5-5[1m]\n"),
                                 "intent_reviewer": (0, SONNET + "\n"), "code_reviewer": (0, "claude-opus-5-5\n")})
        # The repo contract alone: the value of the organization source is not read.
        self.assertEqual(self.gate("model", "--role", "planner", "--contract", str(repo), "--repo-only"), (0, OPUS + "\n"))
        self.assertEqual(self.gate("model", "--role", "developer", "--contract", str(repo), "--repo-only"), (0, "claude-opus-5-5[1m]\n"))
        code, out = self.gate("model", "--role", "author", "--contract", str(REPO), "--repo-only")
        self.assertEqual(code, 2, out)

    def test_a_value_that_is_no_model_name(self):
        """model-of-each-role, check 1: a value that is no model name ends the command with the code 2 and a line
        that names the field; the value is not printed. This holds with and without `--repo-only`."""
        repo = self.dir / "repo.toml"
        for value in BAD:
            with self.subTest(value=value):
                repo.write_text(with_models(REPO, developer=value))
                for flags in (["--repo-only"], ["--source", str(ORG)]):
                    code, out = self.gate("model", "--role", "developer", "--contract", str(repo), *flags)
                    self.assertEqual(code, 2, out)
                    self.assertEqual(len(out.splitlines()), 1, out)
                    self.assertIn("cannot run: ", out)
                    self.assertIn("field models.developer: expected a full model name of Claude Code", out)
                    if value.strip():
                        self.assertNotIn(value.strip(), out)


class Contract(Temp):
    def test_the_contract_check_refuses_a_bad_value(self):
        """model-of-each-role, check 2: the contract check refuses a value of a field of a model that is no model
        name, also a list, and names the field in its line; a full model name, with `[1m]` too, passes. The same
        holds for a value of the organization source."""
        fields = cc.load_schema(cc.DEFAULT_SCHEMA)
        for value in GOOD:
            with self.subTest(value=value):
                for role in ROLES:
                    found = cc.validate(tomllib.loads(with_models(REPO, **{role: value})), fields, "repo")
                    self.assertEqual(found.errors, [])
                    self.assertEqual(found.values[f"models.{role}"], value)
        for value in (*BAD, ["claude-opus-5-5"]):
            with self.subTest(value=value):
                for role in ROLES:
                    text = REPO.read_text() + f"\n[models]\n{role} = {json.dumps(value)}\n"
                    found = cc.validate(tomllib.loads(text), fields, "repo")
                    self.assertEqual(found.errors, [f"repo: field models.{role}: expected a full model name of Claude Code"])
        repo, org = self.dir / "repo.toml", self.dir / "organization.toml"
        repo.write_text(REPO.read_text())
        org.write_text(with_models(ORG, intent_reviewer="claude sonnet"))
        done = subprocess.run([sys.executable, str(SCRIPTS / "charter_check.py"), "check", str(repo), "--source", str(org)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("field models.intent_reviewer: expected a full model name of Claude Code", done.stdout)
        self.assertNotIn("claude sonnet", done.stdout)
        repo.write_text(with_models(REPO, code_reviewer=SONNET))
        done = subprocess.run([sys.executable, str(SCRIPTS / "charter_check.py"), "check", str(repo), "--source", str(ORG)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_the_schema_and_the_defaults_agree(self):
        """model-of-each-role, check 3: the schema has one text field for each role, the fields of the check, and its
        note names the default of the one constant of the gate. Each default is a full model name that the check
        takes, Opus for the planner and the developer and Sonnet for the reviewers, and no role uses Fable."""
        fields = cc.load_schema(cc.DEFAULT_SCHEMA)
        self.assertEqual(tuple(cg.DEFAULT_MODELS), ROLES)
        self.assertEqual(cc.MODEL_FIELDS, tuple(f"models.{role}" for role in ROLES))
        self.assertEqual(sorted(name for name in fields if name.startswith("models.")), sorted(cc.MODEL_FIELDS))
        for role, default in cg.DEFAULT_MODELS.items():
            with self.subTest(role=role):
                spec = fields[f"models.{role}"]
                self.assertEqual(spec["kind"], "text")
                self.assertTrue(spec["note"].endswith(f" Without a value: {default}."), spec["note"])
                self.assertTrue(cc.MODEL_NAME.fullmatch(default))
                self.assertNotIn("fable", default)
        self.assertEqual(cg.DEFAULT_MODELS, {"planner": OPUS, "developer": OPUS, "intent_reviewer": SONNET, "code_reviewer": SONNET})


class Run(Temp):
    def setUp(self):
        super().setUp()
        self.org = self.org_repo()

    def org_repo(self) -> Path:
        """A git repo of the organization source, with the sample file at the tag v1 and the model of the developer."""
        org = self.dir / "org-source"
        org.mkdir()
        (org / "organization.toml").write_text(with_models(ORG, developer="claude-sonnet-5-5"))
        subprocess.run(["git", "-C", str(org), *GIT_USER, "init", "-q", "-b", "main"], check=True)
        subprocess.run(["git", "-C", str(org), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(org), *GIT_USER, "commit", "-q", "-m", "rules"], check=True)
        subprocess.run(["git", "-C", str(org), "tag", "v1"], check=True)
        return org

    def settings(self, scripts: Path) -> tuple[int, str, dict[str, str], Path]:
        """Runs the step that writes the settings in a repo of the sample contract. A stand-in for `git` makes the
        clone of the organization source a copy of a local repo; each other call goes to git."""
        repo, runner, cache = self.dir / "repo", self.dir / "runner", self.dir / "cache"
        for folder in (repo, runner, cache):
            shutil.rmtree(folder, ignore_errors=True)
        (runner / "run").mkdir(parents=True)
        repo.mkdir()
        (repo / "charter.toml").write_text(REPO.read_text())
        self.fake("git", f'if [ "$1" = clone ]; then for a in "$@"; do last="$a"; done; mkdir -p "$(dirname "$last")"; cp -R "$ORG_REPO" "$last"; exit 0; fi\n'
                         f'exec {shutil.which("git")} "$@"\n')
        output = self.dir / "output"
        output.write_text("")
        code, out = self.bash(READARRAY + run_block(RUN_FILES["this workflow"], SETTINGS_STEP), repo, RUNNER_TEMP=str(runner),
                              CHARTER_SCRIPTS=str(scripts), CHARTER_ORG_TOKEN="org-secret-value", CHARTER_CACHE_DIR=str(cache),
                              GITHUB_OUTPUT=str(output), ORG_REPO=str(self.org))
        return code, out, outputs(output), cache

    def test_the_settings_step_writes_the_models(self):
        """model-of-each-role, check 4: the step that writes the settings reads the model of the planner and of the
        developer from the contract with its organization source and writes them as outputs; the clone of the
        source is gone at its end. A Charter without the command prints one line and writes empty outputs."""
        code, out, found, cache = self.settings(SCRIPTS)
        self.assertEqual(code, 0, out)
        self.assertEqual(found, {"planner_model": OPUS, "developer_model": "claude-sonnet-5-5"})
        self.assertNotIn(NO_COMMAND, out)
        self.assertTrue(json.loads((self.dir / "runner" / "run" / "settings.json").read_text()))
        self.assertFalse((cache / "example.com" / "org" / "rules").exists())
        code, out, found, cache = self.settings(self.old_charter() / "charter" / "scripts")
        self.assertEqual(code, 0, out)
        self.assertEqual(found, {"planner_model": "", "developer_model": ""})
        self.assertIn(NO_COMMAND + ", its error is above: each agent runs on the model of Claude Code", out)
        self.assertFalse((cache / "example.com" / "org" / "rules").exists())
        for name, text in RUN_FILES.items():
            with self.subTest(file=name):
                self.assertIn("        id: settings\n", step_text(text, SETTINGS_STEP))
                self.assertEqual(run_block(text, SETTINGS_STEP), run_block(RUN_FILES["this workflow"], SETTINGS_STEP))

    def test_each_call_of_an_agent_takes_its_model(self):
        """model-of-each-role, check 5: each call of `claude -p` takes the model of its step: the two runs of the
        planner take the model of the planner, and the run of the agent, which also answers the findings, and the agent
        of a correction of private material take the model of the developer. With a model the call passes `--model <name>`, with an empty one no `--model`. The
        steps are the same text in the workflow and in its template."""
        for name, text in RUN_FILES.items():
            with self.subTest(file=name):
                calls = re.findall(r"^ *claude -p .*$", text, re.M)
                self.assertEqual(len(calls), 4)
                for call in calls:
                    self.assertTrue(call.strip().startswith('claude -p ${MODEL:+--model "$MODEL"} --settings "$SETTINGS"'), call)
                for step, role in ((PLANNER_STEP, "planner"), (AGAIN_STEP, "planner"), (AGENT_STEP, "developer"),
                                   (CORRECTION_STEP, "developer")):
                    block = step_text(text, step)
                    self.assertIn(f"          MODEL: ${{{{ steps.settings.outputs.{role}_model }}}}\n", block)
                    self.assertEqual(block.count("claude -p"), 1)
                    self.assertEqual(block, step_text(RUN_FILES["this workflow"], step))
        repo, runner = self.dir / "repo", self.dir / "runner"
        (runner / "run").mkdir(parents=True)
        repo.mkdir()
        (runner / "run" / "settings.json").write_text('{"sandbox": {"enabled": true}}')
        (runner / "run" / "brief.md").write_text("the brief\n")
        self.fake("claude", 'for a in "$@"; do printf "%s\\0" "$a" >> "$CALLS"; done\necho \'{"type": "result"}\'\n')
        for model, expected in ((OPUS, ["-p", "--model", OPUS, "--settings"]), ("claude-opus-5-5[1m]", ["-p", "--model", "claude-opus-5-5[1m]", "--settings"]),
                                ("", ["-p", "--settings"])):
            with self.subTest(model=model):
                calls = self.dir / "calls"
                calls.unlink(missing_ok=True)
                code, out = self.bash(run_block(RUN_FILES["this workflow"], AGENT_STEP), repo, RUNNER_TEMP=str(runner), MAX_TURNS="5",
                                      CLAUDE_CODE_OAUTH_TOKEN="model", MODEL=model, CALLS=str(calls))
                self.assertEqual(code, 0, out)
                args = calls.read_text().split("\0")[:-1]
                self.assertEqual(args[:len(expected)], expected)
                self.assertEqual(args.count("--model"), 1 if model else 0)


class Reviewers(Temp):
    def repo(self, base: str, head: str) -> Path:
        """A git repo whose base branch has the contract `base`, and whose head commit changes it to `head` and
        adds a file of code."""
        repo = self.dir / "repo"
        shutil.rmtree(repo, ignore_errors=True)
        repo.mkdir()
        git = ["git", "-C", str(repo), *GIT_USER]
        subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
        (repo / "charter.toml").write_text(base)
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-q", "-m", "base"], check=True)
        subprocess.run([*git, "update-ref", "refs/remotes/origin/main", "HEAD"], check=True)
        (repo / "charter.toml").write_text(head)
        (repo / "src").mkdir()
        (repo / "src" / "a.py").write_text("pass\n")
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-q", "-m", "head"], check=True)
        return repo

    def step(self, name: str, text: str, repo: Path, charter: Path) -> tuple[int, str, dict[str, str]]:
        runner, output = self.dir / "runner", self.dir / "output"
        shutil.rmtree(runner, ignore_errors=True)
        runner.mkdir()
        (runner / "charter").symlink_to(charter)
        output.write_text("")
        step, _ = REVIEWERS[name]
        code, out = self.bash(run_block(text, step), repo, BASE_REF="main", RUNNER_TEMP=str(runner), GITHUB_OUTPUT=str(output))
        return code, out, outputs(output)

    def test_the_model_comes_from_the_base_contract(self):
        """model-of-each-role, check 6: the step of each reviewer workflow reads the model of its role from the
        contract of the base branch with `--repo-only`, and writes the whole flag as its output `model`: a change
        request that names another model in its own contract does not change it, and a base contract with no model
        gives Sonnet. A Charter without the command gives an empty output and one line. A base contract with a value
        that is no model name fails the step, and the log holds no such value. The step is the same in the workflow
        and in its template."""
        for name, (step, _) in REVIEWERS.items():
            role = "intent_reviewer" if name == "review-intents.yml" else "code_reviewer"
            files = {"this workflow": (WORKFLOWS / name).read_text(), "the template": (TEMPLATES / name).read_text()}
            self.assertEqual(run_block(files["this workflow"], step), run_block(files["the template"], step))
            for label, text in files.items():
                with self.subTest(file=f"{label} {name}"):
                    script = run_block(text, step)
                    self.assertIn('git show "origin/$BASE_REF:charter.toml" > "$RUNNER_TEMP/base-charter.toml"', script)
                    self.assertIn(f'model --role {role} \\\n    --contract "$RUNNER_TEMP/base-charter.toml" --repo-only) || {{ echo "$NAME"; exit 2; }}', script)
                    repo = self.repo(with_models(REPO, **{role: "claude-opus-5-5"}), with_models(REPO, **{role: "claude-haiku-4-5"}))
                    code, out, found = self.step(name, text, repo, ROOT)
                    self.assertEqual(code, 0, out)
                    self.assertEqual(found["model"], "--model claude-opus-5-5")
                    self.assertNotIn(NO_COMMAND, out)
                    repo = self.repo(REPO.read_text(), with_models(REPO, **{role: "claude-haiku-4-5"}))
                    code, out, found = self.step(name, text, repo, ROOT)
                    self.assertEqual((code, found["model"]), (0, "--model claude-sonnet-5-5"), out)
                    code, out, found = self.step(name, text, repo, self.old_charter())
                    self.assertEqual((code, found["model"]), (0, ""), out)
                    self.assertIn(NO_COMMAND + ", its error is above: the reviewer runs on the model of the action", out)
                    repo = self.repo(with_models(REPO, **{role: "x --dangerously-skip-permissions"}), REPO.read_text())
                    code, out, found = self.step(name, text, repo, ROOT)
                    self.assertNotEqual(code, 0, out)
                    self.assertIn(f"field models.{role}: expected a full model name of Claude Code", out)
                    self.assertNotIn("dangerously", out)
                    self.assertNotIn("model", found)

    def test_each_run_of_a_reviewer_takes_the_model(self):
        """model-of-each-role, check 7: in each reviewer workflow and its template, the first line of the flags of
        both runs of the reviewer is the output `model` of the step that reads it, that step stands before the first
        run, and the two runs keep equal flags. With an empty output the flags hold no `--model`."""
        for name, (step, id_) in REVIEWERS.items():
            for folder in (WORKFLOWS, TEMPLATES):
                text = (folder / name).read_text()
                with self.subTest(file=f"{folder.name}/{name}"):
                    runs = reviewer_runs(text)
                    self.assertEqual(len(runs), 2)
                    self.assertEqual(reviewer_args(runs[0]), reviewer_args(runs[1]))
                    for run in runs:
                        args = reviewer_args(run)
                        self.assertTrue(args.startswith(f"          claude_args: >-\n            ${{{{ steps.{id_}.outputs.model }}}}\n"
                                                        "            --max-turns "), args)
                        self.assertEqual(args.count("--model"), 0)
                    self.assertIn(f"        id: {id_}\n", step_text(text, step))
                    self.assertLess(text.index(f"      - name: {step}\n"), text.index("uses: anthropics/claude-code-action"))
                    # The folded text of the flags, as the action gets it, with each value of the output.
                    lines = reviewer_args(runs[0]).splitlines()[1:]
                    for model, first in (("--model claude-sonnet-5-5", ["--model", "claude-sonnet-5-5", "--max-turns"]), ("", ["--max-turns"])):
                        folded = " ".join(line.strip() for line in lines).replace(f"${{{{ steps.{id_}.outputs.model }}}}", model)
                        self.assertEqual(folded.split()[:len(first)], first)


class Comment(Temp):
    def agent(self, name: str, data: object) -> Path:
        path = self.dir / name
        path.write_text(json.dumps(data))
        return path

    def test_the_comment_names_the_models(self):
        """model-of-each-role, check 8: the comment of a run holds one line `Models:` with the keys of `modelUsage`
        of each agent file, each name one time, in sorted order, after the line of the cost. With no `modelUsage`
        in any file there is no such line, and the other lines and the block of the run do not change."""
        developer = self.agent("agent.json", {"type": "result", "num_turns": 4, "duration_ms": 2000, "total_cost_usd": 0.5,
                                              "modelUsage": {"claude-opus-5-5": {"costUSD": 0.4}, "claude-haiku-4-5": {"costUSD": 0.1}}})
        planner = self.agent("planner.json", [{"type": "system"}, {"type": "result", "num_turns": 2,
                                                                   "modelUsage": {"claude-opus-5-5": {"costUSD": 0.2}}}])
        plain = self.agent("plain.json", {"type": "result", "num_turns": 4, "duration_ms": 2000, "total_cost_usd": 0.5})
        missing = self.dir / "planner-again.json"
        text = cr.outcome("published", "", [developer, planner, missing], "https://example.invalid/pull/8")
        lines = text.splitlines()
        self.assertEqual(lines[-1], "Models: claude-haiku-4-5, claude-opus-5-5")
        self.assertTrue(lines[-2].startswith("Cost: "), lines)
        self.assertEqual(text.count("Models:"), 1)
        without = cr.outcome("published", "", [plain, missing], "https://example.invalid/pull/8")
        self.assertNotIn("Models:", without)
        self.assertEqual(cr.outcome("published", "", [plain], "https://example.invalid/pull/8"), without)
        self.assertEqual(text.replace("Models: claude-haiku-4-5, claude-opus-5-5\n", ""),
                         cr.outcome("published", "", [self.agent("a.json", {"type": "result", "num_turns": 4, "duration_ms": 2000,
                                                                            "total_cost_usd": 0.5}),
                                                      self.agent("b.json", {"type": "result", "num_turns": 2})],
                                    "https://example.invalid/pull/8"))
        self.assertEqual(cr.record([developer, planner], "a" * 40), cr.record([plain, self.agent("c.json", {"type": "result", "num_turns": 2})],
                                                                             "a" * 40))
        done = subprocess.run([sys.executable, str(SCRIPTS / "charter_run.py"), "outcome", "--state", "blocked", "--reason", "x",
                               "--agent", str(developer), "--agent", str(missing)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("\nModels: claude-haiku-4-5, claude-opus-5-5\n", done.stdout)


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """model-of-each-role, check 9: the contract document names the four fields and says the rule of the run and
        of the reviewers, the product document says it in one sentence, the row E30 of the decisions holds the
        defaults and their sources, and both manifests name one version, 0.3.58 or later."""
        contract = " ".join((ROOT / "docs" / "contract.md").read_text().split())
        for words in ("| `models.planner`, `models.developer` | text |", "| `models.intent_reviewer`, `models.code_reviewer` | text |",
                      "Each agent of a run works on the model of its role (version 0.3.58).",
                      "The model of each reviewer also comes from the contract of the base branch, so that a change request cannot "
                      "pick the model of its own reviewer (version 0.3.58).",
                      "`Models: <name>, <name>`"):
            self.assertIn(words, contract)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("Each agent role of the factory runs on a model that the contract can name, by default Opus for the planner "
                      "and the developer and Sonnet for the two reviewers.", product)
        rows = [line for line in (ROOT / "docs" / "decisions.md").read_text().splitlines() if line.startswith("| E30 |")]
        self.assertEqual(len(rows), 1)
        for words in ("`claude-opus-5-5`", "`claude-sonnet-5-5`", "No role uses Fable by default", "an alias moves to a newer model",
                      "`--fallback-model`", "| 2026-12-08 |"):
            self.assertIn(words, rows[0])
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 3, 58))


if __name__ == "__main__":
    unittest.main()
