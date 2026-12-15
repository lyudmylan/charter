"""Tests of the setup of a local run with the sandbox runtime: the subcommand `charter-container checks`, which runs only
the check commands of the contract of a person in its isolation, and the part of the contract document on the setup.
No test starts a real runtime, a real container tool, or `claude`: the stand-in `srt` and the stand-in `claude` of the
tests of the isolation of a local run, and the fakes of `gh` and `docker` of the tests of the local run, stand on the
search path and log each call. Intent: work-item-255. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import hashlib
import json
import os
import re
import shlex
import signal
import shutil
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_container as ccont  # noqa: E402
import charter_local as cl  # noqa: E402
import test_isolation_of_a_local_run as il  # noqa: E402
import test_local_run as lr  # noqa: E402

GH_VALUE = "fake-gh-" + "value-7"
API_VALUE = "fake-api-" + "value-5"
TOKENS = ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "GH_TOKEN")
PASSES = "echo one-out && echo one-err >&2"
FAILS = "echo two-out; exit 3"
# The SHA-256 of the lines of `charter/templates/container/entry.sh` that are not comments, on the base commit of this
# change: a change of the comment changes no line that runs.
ENTRY_CODE_SHA256 = "96a41f01a81e33410c98af5fe7e324d3b9b78963005185952f2a9707868410b6"


def set_checks(contract: Path, *commands: str) -> None:
    """The line `quality` of the table [checks] of the contract with these commands; with none, an empty list."""
    line = "quality = [" + ", ".join(json.dumps(command) for command in commands) + "]"
    text, count = re.subn(r"(?m)^quality = \[.*\]$", lambda _: line, contract.read_text())
    assert count == 1
    contract.write_text(text)


def step_of(command: list[str]) -> str:
    """The folder of the step of the command of `srt`: the folder of its settings file."""
    return str(Path(command[command.index("--settings") + 1]).parent)


def without(value: object, step: str) -> str:
    """A value as JSON, with the folder of its step replaced by one name."""
    return json.dumps(value, sort_keys=True, default=str).replace(step, "STEP")


class Fixture(il.Stand, lr.Temp):
    """A clone with a bare origin, the folder of a person beside it with a contract of the kind sandbox-runtime, the
    stand-ins of `srt` and `claude`, and the fakes of `gh` and `docker`."""

    def setUp(self):
        super().setUp()
        self.dir = self.dir.resolve()
        self.clone, self.folder, self.home = self.clone.resolve(), self.folder.resolve(), self.home.resolve()
        self.stand_ins(self.dir, self.fake)
        self.sandbox(self.contract)
        set_checks(self.contract, PASSES, FAILS)

    def checks_command(self, *more: str, contract: Path | None = None, env: dict | None = None):
        return self.command("charter-container", "--contract", str(contract or self.contract), "--root",
                            str(self.clone), "checks", *more, env=env)

    def run_command(self, *more: str, env: dict | None = None):
        return self.command("charter-container", "--contract", str(self.contract), "--root", str(self.clone), "run",
                            *more, "--", "-p", "hello", env=env)

    def clear_logs(self) -> None:
        for log in (self.srt_log, self.claude_log, self.gh_log, self.docker_log):
            log.unlink(missing_ok=True)

    def assert_no_step(self) -> None:
        self.assertFalse((self.folder / "steps").exists(), "no folder of a step stays")


class Checks(Fixture):
    def test_each_check_runs_in_its_step_and_the_first_failure_gives_the_exit_code(self):
        """work-item-255, check 1."""
        result = self.checks_command()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        steps = il.entries(self.srt_log)
        self.assertEqual(len(steps), 2, "one srt for each command")
        for entry, command in zip(steps, (PASSES, FAILS)):
            with self.subTest(command=command):
                self.assertTrue(il.inner(entry).endswith("exec sh -c " + shlex.quote(command)), il.inner(entry))
                self.assertIn(f"cd {self.clone} && ", il.inner(entry))
                self.assertEqual(entry["cwd"], str(self.clone))
                self.assertEqual(Path(entry["step"]).parent, self.folder / "steps")
                self.assertEqual(entry["settings"]["network"]["allowedDomains"], [])
                self.assertIn(str(self.clone / ".git"), entry["settings"]["filesystem"]["denyWrite"])
        self.assertNotEqual(steps[0]["step"], steps[1]["step"], "each command has a folder of its own")
        self.assertEqual(result.stdout.splitlines(), [
            f"check: {PASSES}", "one-out", "one-err", f"check: {PASSES}: pass",
            f"check: {FAILS}", "two-out", f"check: {FAILS}: fail (exit code 3)"])
        # The order swapped: both run, and the exit code is still that of the failed one.
        set_checks(self.contract, FAILS, PASSES)
        self.clear_logs()
        result = self.checks_command()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual([il.inner(e).rsplit("exec sh -c ", 1)[1] for e in il.entries(self.srt_log)],
                         [shlex.quote(FAILS), shlex.quote(PASSES)])
        self.assertIn(f"check: {PASSES}: pass", result.stdout)
        # Two failures: the first in the order of the contract gives the exit code.
        set_checks(self.contract, "exit 5", FAILS)
        self.assertEqual(self.checks_command().returncode, 5)
        # Two that pass: 0.
        set_checks(self.contract, PASSES, "true")
        result = self.checks_command()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("check: true: pass", result.stdout)

    def test_the_checks_need_no_token_no_agent_and_no_code_host(self):
        """work-item-255, check 2."""
        values = {"CLAUDE_CODE_OAUTH_TOKEN": lr.CLAUDE_VALUE, "ANTHROPIC_API_KEY": API_VALUE, "GH_TOKEN": GH_VALUE}
        result = self.checks_command(env=self.env(**values))
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        steps = il.entries(self.srt_log)
        self.assertEqual(len(steps), 2)
        for entry in steps:
            self.assertFalse(set(TOKENS) & set(entry["env"]), sorted(entry["env"]))
            self.assertEqual(il.names(entry), il.STEP_NAMES | ({"LANG"} & set(entry["env"])))
        for value in values.values():
            self.assertNotIn(value, json.dumps(steps))
            self.assertNotIn(value, result.stdout + result.stderr)
        self.assertFalse(self.gh_log.exists(), "no gh is called")
        self.assertFalse(self.claude_log.exists(), "no claude is called")
        # No token of Claude in the environment: no refusal, and each command runs.
        self.clear_logs()
        env = {key: value for key, value in self.env().items() if key not in TOKENS}
        result = self.checks_command(env=env)
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertNotIn("refused", result.stdout)
        self.assertEqual(len(il.entries(self.srt_log)), 2)
        self.assertFalse(self.gh_log.exists())
        self.assertFalse(self.claude_log.exists())
        # `run` refuses with no token; `checks` is the one that needs none.
        self.assertIn("refused: no token of Claude", self.run_command(env=env).stdout)

    def test_the_checks_change_no_branch_and_no_file_of_the_person(self):
        """work-item-255, check 3."""
        self.git("checkout", "-q", "-b", "feature")
        (self.clone / "notes.txt").write_text("a note of the person\n")
        (self.clone / "app.py").write_text("print('changed by the person')\n")

        def state() -> tuple[str, str, str]:
            return (self.git("rev-parse", "--abbrev-ref", "HEAD"), self.git("rev-parse", "HEAD"),
                    self.git("status", "--porcelain"))

        before = state()
        self.assertEqual(before[2], " M app.py\n?? notes.txt\n")
        result = self.checks_command()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual(state(), before)
        self.assertEqual((self.clone / "notes.txt").read_text(), "a note of the person\n")
        self.assertEqual((self.clone / "app.py").read_text(), "print('changed by the person')\n")
        self.assertEqual(self.git("branch", "--list", "run/*"), "", "no branch of a run")

    def test_the_checks_refuse_as_a_run_refuses(self):
        """work-item-255, check 4."""
        text = self.contract.read_text()
        # No command in checks.quality: one line that names the field, exit code 1, and no step.
        for case, changed in {"an empty list": text.replace(f"quality = [{json.dumps(PASSES)}, {json.dumps(FAILS)}]",
                                                            "quality = []"),
                              "no field": re.sub(r"(?m)^quality = \[.*\]\n", "", text)}.items():
            with self.subTest(case=case):
                self.assertNotEqual(changed, text)
                self.contract.write_text(changed)
                result = self.checks_command()
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertEqual(len(result.stdout.splitlines()), 1, result.stdout)
                self.assertIn("checks.quality", result.stdout)
                self.assertFalse(self.srt_log.exists(), "no step starts")
                self.assert_no_step()
        # The refusals of run: the same line and the same exit code.
        tools = self.dir / "tools"
        tools.mkdir()
        for tool in ("python3", "git", "sh", "dirname"):
            (tools / tool).symlink_to(shutil.which(tool))
        cases = {
            "no [person]": (re.sub(r"(?ms)^\[person\]\n.*?(?=^\[)", "", text), None, 1),
            "a tool with the sandbox runtime": (text.replace('kind = "sandbox-runtime"\n',
                                                             'kind = "sandbox-runtime"\ntool = "podman"\n'), None, 1),
            "no srt": (text, self.env(PATH=f"{self.dir / 'nosrt'}:{tools}"), 2),
        }
        for case, (changed, env, code) in cases.items():
            with self.subTest(case=case):
                self.contract.write_text(changed)
                self.clear_logs()
                checked, ran = self.checks_command(env=env), self.run_command(env=env)
                self.assertEqual(checked.returncode, code, checked.stdout + checked.stderr)
                self.assertEqual((checked.returncode, checked.stdout, checked.stderr),
                                 (ran.returncode, ran.stdout, ran.stderr))
                self.assertFalse(self.srt_log.exists())
                self.assert_no_step()
        # The kind container with no record of a build: the line of `run`, and no tool is called.
        il.set_isolation(self.contract, f'kind = "container"\nhosts = ["{il.MODEL_HOST}"]\n')
        (self.folder / "image.json").unlink()
        self.clear_logs()
        result = self.checks_command()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(result.stdout, self.run_command().stdout)
        self.assertIn("charter-container build", result.stdout)
        self.assertEqual(len(result.stdout.splitlines()), 1)
        self.assertFalse(self.docker_log.exists(), "no tool is called")

    def test_print_shows_each_step_and_runs_nothing(self):
        """work-item-255, check 5."""
        env = self.env(ANTHROPIC_API_KEY=API_VALUE, GH_TOKEN=GH_VALUE)
        result = self.checks_command("--print", env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        out = result.stdout
        self.assertEqual(out.count("srt\n--settings\n"), 2)
        for command in (PASSES, FAILS):
            self.assertIn(f"check: {command}\nsrt\n--settings\n", out)
            self.assertIn("exec sh -c " + shlex.quote(command) + "\n", out)
        self.assertEqual(out.count('"allowedDomains": []'), 2)
        self.assertEqual(out.count("environment: CLAUDE_CODE_TMPDIR CLAUDE_CONFIG_DIR HOME"), 2)
        for name in TOKENS:
            self.assertNotIn(name, out)
        for value in (lr.CLAUDE_VALUE, API_VALUE, GH_VALUE):
            self.assertNotIn(value, out)
        self.assertFalse(self.srt_log.exists(), "--print calls no tool")
        self.assert_no_step()
        # The kind container: the command of the tool with --check COMMAND for each command, with no record needed.
        il.set_isolation(self.contract, f'kind = "container"\nhosts = ["{il.MODEL_HOST}"]\n')
        (self.folder / "image.json").unlink()
        result = self.checks_command("--print", env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for command in (PASSES, FAILS):
            self.assertIn(f"check: {command}\ndocker\nrun\n--rm\n", result.stdout)
            self.assertIn(f"\n--check\n{command}\n", result.stdout)
        self.assertIn(f"target=/workspace/.git,readonly\n", result.stdout)
        for value in (lr.CLAUDE_VALUE, API_VALUE, GH_VALUE, "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"):
            self.assertNotIn(value, result.stdout)
        self.assertFalse(self.docker_log.exists())

    def test_the_step_of_a_check_is_the_step_of_a_local_run(self):
        """work-item-255, check 6."""
        for kind, lines in (("sandbox-runtime", f'kind = "sandbox-runtime"\nhosts = ["{il.MODEL_HOST}"]\n'
                                                'read = ["~/tools"]\n'),
                            ("container", f'kind = "container"\nhosts = ["{il.MODEL_HOST}"]\n')):
            with self.subTest(kind=kind):
                il.set_isolation(self.contract, lines)
                start = cl.Start(self.contract, self.clone, 7)
                start.isolation = ccont.isolation_of(self.contract)
                start.image, start.hosts = ccont.image_of(start.isolation.repo), list(start.isolation.hosts)
                with cl.isolated(start, [cl.CHECK_ARG, PASSES], []) as local:
                    with ccont.check_step(start.isolation, self.clone, self.folder, PASSES) as alone:
                        launches = (local, alone)
                if kind == "container":
                    self.assertEqual(local, alone)
                    self.assertIn("--check", local.command)
                    continue
                steps = [step_of(launch.command) for launch in launches]
                self.assertNotEqual(steps[0], steps[1])
                for part in ("command", "settings", "cwd", "group"):
                    self.assertEqual(*(without(getattr(launch, part), step) for launch, step in zip(launches, steps)),
                                     part)
                self.assertEqual(*(sorted(launch.env) for launch in launches))
        # The logged steps: the checks of charter-local and of charter-container checks, for both kinds.
        il.set_isolation(self.contract, f'kind = "sandbox-runtime"\nhosts = ["{il.MODEL_HOST}"]\n')
        self.set_claude(files={"app.py": lr.CHANGED})
        set_checks(self.contract, PASSES)
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        local = [entry for entry in il.entries(self.srt_log) if il.is_check(entry)]
        self.srt_log.unlink()
        self.assertEqual(self.checks_command().returncode, 0)
        alone = il.entries(self.srt_log)
        self.assertEqual((len(local), len(alone)), (1, 1))
        for part in ("args", "settings", "cwd"):
            self.assertEqual(without(local[0][part], local[0]["step"]), without(alone[0][part], alone[0]["step"]), part)
        self.assertEqual(il.names(local[0]), il.names(alone[0]))
        # The kind container: the same command of the tool.
        il.set_isolation(self.contract, f'kind = "container"\nhosts = ["{il.MODEL_HOST}"]\n')
        self.docker_log.unlink(missing_ok=True)
        self.assertEqual(self.checks_command().returncode, 0)
        alone = [call for call in self.calls(self.docker_log) if "--check" in call]
        self.docker_log.unlink()
        self.git("push", "-q", "origin", "--delete", "run/7")
        self.git("branch", "-D", "run/7")
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        local = [call for call in self.calls(self.docker_log) if "--check" in call]
        self.assertEqual(len(alone), 1)
        self.assertEqual(local, alone)

    def test_each_step_of_the_checks_ends_with_its_folder_and_its_processes(self):
        """work-item-255, check 7."""
        self.left.write_text("")
        result = self.checks_command()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        steps = [Path(entry["step"]) for entry in il.entries(self.srt_log)]
        self.assertEqual(len(steps), 2)
        for step in steps:
            self.assertFalse(step.exists(), step)
        self.assert_no_step()
        self.assertEqual(len(self.left_pids()), 2, "each step left a process")
        self.assert_ended(self.left_pids())
        # A signal ends the command with 130, the step with its folder, and each process of the step.
        set_checks(self.contract, "sleep 120")
        for sig in (signal.SIGTERM, signal.SIGINT):
            with self.subTest(signal=sig.name):
                self.pids.unlink(missing_ok=True)
                process = subprocess.Popen([str(BIN / "charter-container"), "--contract", str(self.contract), "--root",
                                            str(self.clone), "checks"], stdout=subprocess.PIPE,
                                           stderr=subprocess.STDOUT, text=True, stdin=subprocess.DEVNULL,
                                           env=self.env())
                for _ in range(200):
                    if self.left_pids():
                        break
                    time.sleep(0.05)
                self.assertEqual(len(self.left_pids()), 1, "the step started")
                process.send_signal(sig)
                out, _ = process.communicate(timeout=30)
                self.assertEqual(process.returncode, 130, out)
                self.assert_ended(self.left_pids())
                self.assert_no_step()


def entry_code(text: str) -> str:
    """The SHA-256 of the lines of a script that are not comments."""
    lines = [line for line in text.splitlines(keepends=True) if not line.lstrip().startswith("#")]
    return hashlib.sha256("".join(lines).encode()).hexdigest()


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """work-item-255, check 8."""
        contract = (ROOT / "docs" / "contract.md").read_text()
        isolation = contract.index("### The isolation of a local run\n")
        setup = contract.index("### The setup of a local run with the sandbox runtime\n")
        after = contract.index("\n### ", isolation + 1)
        self.assertEqual(after + 1, setup, "the part of the setup comes right after the part of the isolation")
        self.assertIn("charter-container --contract FILE --root CLONE checks [--print]\n", contract[isolation:setup])
        flat = " ".join(contract[setup:contract.index("\n### ", setup + 1)].split())
        for part in ("export NAME=VALUE && <command>", "G6", "A tool folder", "`isolation.read`", "`$TMPDIR`", "G1",
                     "`~` in a check line", "`~/`", "G3", "ignores `TMPDIR`", "G2", "git clean -fdX", "G7",
                     "charter-container --contract COPY --root CLONE checks",
                     "a folder for a step to write and a field for ignored paths that a run removes do not exist"):
            self.assertIn(part, flat)
        self.assertGreaterEqual(flat.count(" G"), 5)
        doc = " ".join(contract[isolation:setup].split())
        self.assertIn("a person with the kind `container` builds the image again", doc)
        self.assertIn("`checks`", ccont.__doc__)
        self.assertIn("checks [--print]", ccont.__doc__)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("`charter-container checks`", product)
        self.assertIn("the setup of a local run with the sandbox runtime", product)
        rows = [row for row in (ROOT / "docs" / "decisions.md").read_text().splitlines() if row.startswith("| B18 |")]
        self.assertEqual(len(rows), 1)
        for part in ("`charter-container checks`", "wrapper", "| 2026-12-15 |"):
            self.assertIn(part, rows[0])
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreater(tuple(int(part) for part in versions[0].split(".")), (0, 5, 0))
        self.assertIn(f"(version {versions[0]})", doc)

    def test_the_entry_script_says_what_holds_on_linux_and_on_a_mac(self):
        """work-item-255, check 9."""
        entry = (ROOT / "charter" / "templates" / "container" / "entry.sh").read_text()
        self.assertEqual(entry_code(entry), ENTRY_CODE_SHA256, "only comment lines change")
        comment = " ".join(line.lstrip("# ").strip() for line in entry.splitlines() if line.startswith("#"))
        for part in ("Linux with a rootful engine", "rootless Docker or Podman", "A Mac", "Docker Desktop",
                     "the container tool of Apple", "belongs to the person"):
            self.assertIn(part, comment)
        contract = " ".join((ROOT / "docs" / "contract.md").read_text().split())
        self.assertIn("a person with the kind `container` builds the image again", contract)


if __name__ == "__main__":
    unittest.main()
