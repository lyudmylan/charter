"""Tests of the isolation of a local run: the table `[isolation]` of the contract of a person, the kind `container`
with the tool of the contract, and the kind `sandbox-runtime`, the command `srt`. No test starts the real runtime or a
container tool. A stand-in `srt` on the search path writes its arguments, its environment, and its settings file to a
log, with the files of the folder of the step, and then runs its command string with `sh -c`, as the runtime does
inside its sandbox: a stand-in `claude` on the same path changes the clone and prints a result, and a check command
runs as it is. The fakes of `gh` and `docker` are those of the tests of the local run, and a stand-in `podman` logs
its arguments. Intent: isolation-of-a-local-run. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import io
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import built_record  # noqa: E402
import charter_container as ccont  # noqa: E402
import charter_local as cl  # noqa: E402
import test_local_queue as lq  # noqa: E402
import test_local_review as lrv  # noqa: E402
import test_local_run as lr  # noqa: E402

MODEL_HOST = "api.anthropic.com"
VERSION = "0.0.83"
GH_VALUE = "fake-gh-" + "value-9"
PACKAGE = "@anthropic-ai/sandbox-runtime"
# The names of the environment of a step of the sandbox runtime, point 1 of the intent; LANG when the person has it.
STEP_NAMES = {"PATH", "HOME", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_TMPDIR"}
# The names that the Python of the stand-in adds to its own environment as it starts, before it logs it: macOS gives
# each process __CF_USER_TEXT_ENCODING, and Python sets LC_CTYPE when no language is set (PEP 538). The program does
# not pass them: the test of `environment_of` below compares the names that the program passes.
STARTER_NAMES = {"__CF_USER_TEXT_ENCODING", "LC_CTYPE"}

# The stand-in of `srt`: `--version` prints the version; else it logs its arguments, its environment, its current
# folder, its settings file, and the files of the folder of the step, and runs the command string with sh -c. When the
# file LEFT exists, it first starts a `sleep` in the background, with its output, that it leaves running, and adds its
# process id to the file PIDS.
FAKE_SRT = r'''#!/usr/bin/env python3
import json, os, subprocess, sys, time
LOG = "%LOG%"
args = sys.argv[1:]
if args == ["--version"]:
    print("%VERSION%")
    sys.exit(0)
if os.path.exists("%LEFT%"):
    left = subprocess.Popen(["sleep", "300"])
    with open("%PIDS%", "a") as out:
        out.write(f"{left.pid}\n")
settings = args[args.index("--settings") + 1]
step = os.path.dirname(settings)
entry = {"args": args, "env": dict(os.environ), "cwd": os.getcwd(), "settings": json.load(open(settings)),
         "step": step, "files": sorted(os.listdir(step)), "pid": os.getpid()}
with open(LOG, "a") as log:
    log.write(json.dumps(entry) + "\n")
sys.exit(subprocess.run(["sh", "-c", args[args.index("-c") + 1]]).returncode)
'''

# The stand-in of `claude`, found on the search path through a link: its settings come from a file, since the step
# has a new environment. An agent writes the files of `files` into its current folder and prints a result; a reviewer
# (with --allowedTools) copies the folder that its brief names into `snapshot/<n>` and prints the n-th fixture.
FAKE_CLAUDE = r'''#!/usr/bin/env python3
import json, os, re, shutil, subprocess, sys, time
config = json.load(open("%CONFIG%"))
args = sys.argv[1:]
with open(config["log"], "a") as log:
    log.write(json.dumps({"args": args, "cwd": os.getcwd(), "tmpdir": os.environ.get("TMPDIR"),
                          "names": sorted(os.environ)}) + "\n")
if "--allowedTools" in args:
    calls = config.setdefault("reviews", 0)
    config["reviews"] = calls + 1
    json.dump(config, open("%CONFIG%", "w"))
    folder = re.search(r"Follow (/\S+)/SKILL\.md exactly", args[args.index("-p") + 1]).group(1)
    shutil.copytree(folder, os.path.join(config["snapshot"], str(calls)))
    names = config["results"]
    text = open(os.path.join(config["samples"], names[min(calls, len(names) - 1)])).read()
    print(text.replace("HEAD_COMMIT", config["commit"]))
else:
    if config.get("wait"):
        left = subprocess.Popen(["sleep", "300"])
        with open(config["pids"], "a") as out:
            out.write(f"{os.getpid()}\n{left.pid}\n")
        time.sleep(120)
    for path, text in config.get("files", {}).items():
        open(os.path.join(os.getcwd(), path), "w").write(text)
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "Added the greeting.",
                      "num_turns": 4, "duration_ms": 12500, "total_cost_usd": 0.42}))
sys.exit(config.get("code", 0))
'''


def entries(log: Path) -> list[dict]:
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def inner(entry: dict) -> str:
    return entry["args"][entry["args"].index("-c") + 1]


def names(entry: dict) -> set[str]:
    """The names of the environment that the stand-in got, without the names that its own Python adds."""
    return set(entry["env"]) - STARTER_NAMES


def is_check(entry: dict) -> bool:
    return " exec sh -c " in inner(entry)


def set_isolation(contract: Path, lines: str) -> None:
    """The table [isolation] of the contract with these lines and nothing else; a table [container] goes too."""
    text = re.sub(r"(?ms)^\[(isolation|container)\]\n.*?(?=^\[|\Z)", "", contract.read_text())
    contract.write_text(text + "\n[isolation]\n" + lines)
    built_record.write(contract)       # the record of a build, for the tool of these lines


class Stand(unittest.TestCase):
    """The stand-ins of `srt` and `claude` in a folder of their own; `claude` is a link in it to a second folder."""

    def stand_ins(self, base: Path, fake: Path) -> None:
        self.srt_log, self.claude_log, self.config = base / "srt.log", base / "claude.log", base / "claude.json"
        self.left, self.pids = base / "left", base / "pids"
        self.package = base / "claude-package"
        self.package.mkdir()
        (fake / "srt").write_text(FAKE_SRT.replace("%LOG%", str(self.srt_log)).replace("%VERSION%", VERSION)
                                  .replace("%LEFT%", str(self.left)).replace("%PIDS%", str(self.pids)))
        (self.package / "cli.py").write_text(FAKE_CLAUDE.replace("%CONFIG%", str(self.config)))
        for path in (fake / "srt", self.package / "cli.py"):
            path.chmod(0o755)
        (fake / "claude").symlink_to(self.package / "cli.py")
        self.set_claude()

    def set_claude(self, **values) -> None:
        self.config.write_text(json.dumps({"log": str(self.claude_log), **values}))

    def sandbox(self, contract: Path, *more: str) -> None:
        set_isolation(contract, f'kind = "sandbox-runtime"\nhosts = ["{MODEL_HOST}", "registry.npmjs.org"]\n' + "".join(more))

    def left_pids(self) -> list[int]:
        return [int(line) for line in self.pids.read_text().split()] if self.pids.exists() else []

    def assert_ended(self, pids: list[int]) -> None:
        """Each process is gone, or a zombie that waits for its parent, within a few seconds."""
        self.assertTrue(pids)
        for pid in pids:
            for _ in range(100):
                if lq.dead(pid):
                    break
                time.sleep(0.05)
            self.assertTrue(lq.dead(pid), f"the process {pid} of the step still runs")

    def agents(self) -> list[dict]:
        return [entry for entry in entries(self.srt_log) if not is_check(entry)]

    def checks(self) -> list[dict]:
        return [entry for entry in entries(self.srt_log) if is_check(entry)]


# ---------------------------------------------------------------------------
# Check 1: the fields and the refusals
# ---------------------------------------------------------------------------


class Tools(Stand, lr.Temp):
    """The stand-ins, and a stand-in `podman` that logs its arguments."""

    def setUp(self):
        super().setUp()
        self.stand_ins(self.dir, self.fake)
        self.podman_log = self.dir / "podman.log"
        (self.fake / "podman").write_text(lr.FAKE_DOCKER.replace("FAKE_DOCKER_LOG", "FAKE_PODMAN_LOG"))
        (self.fake / "podman").chmod(0o755)

    def env(self, **extra: str) -> dict:
        podman = getattr(self, "podman_log", None)      # setUp of the base class asks for the environment first
        return super().env(**({"FAKE_PODMAN_LOG": str(podman)} if podman else {}), **extra)


class Fields(Tools):
    def test_a_contract_with_no_kind_runs_in_the_sandbox_runtime(self):
        """isolation-of-a-local-run, check 1."""
        set_isolation(self.contract, f'hosts = ["{MODEL_HOST}"]\n')
        result = self.command("charter-check", "all", str(self.contract), "--root", str(self.clone))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        printed = self.command("charter-container", "--contract", str(self.contract), "--root", str(self.clone), "run",
                               "--print", "--", "-p", "hello")
        self.assertEqual(printed.returncode, 0, printed.stdout + printed.stderr)
        command, rest = printed.stdout.split("\n\n", 1)
        self.assertEqual(command.splitlines()[0], "srt")
        settings = json.loads(rest.rsplit("\n\n", 1)[0])
        self.assertEqual(settings["network"]["allowedDomains"], [MODEL_HOST])

    def test_the_checker_takes_each_field_and_each_command_refuses_with_the_line_of_its_field(self):
        """isolation-of-a-local-run, check 1."""
        for lines in (f'kind = "sandbox-runtime"\nhosts = ["{MODEL_HOST}"]\nread = ["~/tools", "/opt/tools"]\n',
                      f'kind = "container"\ntool = "podman"\nhosts = ["{MODEL_HOST}"]\n'):
            with self.subTest(lines=lines):
                set_isolation(self.contract, lines)
                result = self.command("charter-check", "all", str(self.contract), "--root", str(self.clone))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        good = f'hosts = ["{MODEL_HOST}"]\n'
        cases = {
            "a tool with the default kind": ('tool = "podman"\n' + good, "isolation.tool"),
            "another kind": ('kind = "vm"\n' + good, "isolation.kind"),
            "the field of today": ('kind = "container"\n' + good + f'\n[container]\nhosts = ["{MODEL_HOST}"]\n',
                                   "isolation.hosts"),
            "a tool with a space": ('kind = "container"\ntool = "my tool"\n' + good, "isolation.tool"),
            "a tool that starts with -": ('kind = "container"\ntool = "-v"\n' + good, "isolation.tool"),
            "a tool with the sandbox runtime": ('kind = "sandbox-runtime"\ntool = "podman"\n' + good, "isolation.tool"),
            "read with a container": ('kind = "container"\nread = ["/opt/tools"]\n' + good, "isolation.read"),
            "a read that is not absolute": ('kind = "sandbox-runtime"\nread = ["tools"]\n' + good, "isolation.read"),
            "no hosts": ('kind = "sandbox-runtime"\nhosts = []\n', "isolation.hosts"),
            "a host that is no bare name": ('kind = "sandbox-runtime"\nhosts = ["https://evil.example"]\n',
                                            "isolation.hosts"),
        }
        commands = {
            "charter-container run": ["charter-container", "--contract", str(self.contract), "--root", str(self.clone),
                                      "run", "--print", "--", "-p", "hello"],
            "charter-container build": ["charter-container", "--contract", str(self.contract), "--root",
                                        str(self.clone), "build", "--print"],
            **{f"charter-local {flag}": ["charter-local", "--contract", str(self.contract), "--root", str(self.clone),
                                         *(["--queue", "7"] if flag == "--queue" else ["--issue", "7"]),
                                         *([flag] if flag not in ("--issue", "--queue") else [])]
               for flag in ("--issue", "--review", "--answer", "--verdict", "--queue")},
        }
        for case, (lines, field) in cases.items():
            set_isolation(self.contract, lines)
            for name, command in commands.items():
                with self.subTest(case=case, command=name):
                    for log in (self.docker_log, self.podman_log, self.srt_log, self.gh_log):
                        log.unlink(missing_ok=True)
                    result = self.command(*command)
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    refused = [line for line in result.stdout.splitlines() if line.startswith("refused:")]
                    self.assertEqual(len(refused), 1, result.stdout)
                    self.assertIn(field, refused[0])
                    self.assertEqual(result.stdout.strip(), refused[0], "one line and no command")
                    for log in (self.docker_log, self.podman_log, self.srt_log, self.gh_log):
                        self.assertFalse(log.exists(), f"{log.name}: a refused command starts nothing")
                    self.assertFalse((self.folder / "container").exists())
                    self.assertFalse((self.folder / "steps").exists())
        # The line of the field of today names the new field.
        set_isolation(self.contract, cases["the field of today"][0])
        result = self.command(*commands["charter-local --issue"])
        self.assertIn("container.hosts: the field is now isolation.hosts", result.stdout)


# ---------------------------------------------------------------------------
# Check 2: charter-person writes the table [isolation]
# ---------------------------------------------------------------------------


class Person(unittest.TestCase):
    def test_charter_person_writes_the_kind_and_the_host_of_the_model(self):
        """isolation-of-a-local-run, check 2."""
        work = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        (work / "clone").mkdir()
        subprocess.run(["git", "init", "-q", str(work / "clone")], check=True)
        for name, more, kind in (("default", [], "sandbox-runtime"), ("container", ["--isolation", "container"],
                                                                      "container")):
            with self.subTest(case=name):
                folder = work / name
                result = subprocess.run([str(BIN / "charter-person"), "--folder", str(folder), "--target",
                                         str(work / "clone"), "--repo", "App", "--person", "bob", "--quality", "true",
                                         *more], capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                data = tomllib.loads((folder / "charter.toml").read_text())
                self.assertEqual(data["isolation"], {"kind": kind, "hosts": [MODEL_HOST]})
                self.assertNotIn("container", data)
                result = subprocess.run([str(BIN / "charter-check"), "all", str(folder / "charter.toml"), "--root",
                                         str(work / "clone")], capture_output=True, text=True, check=False)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(ccont.isolation_of(folder / "charter.toml").kind, kind)
        result = subprocess.run([str(BIN / "charter-person"), "--folder", str(work / "other"), "--target",
                                 str(work / "clone"), "--repo", "App", "--person", "bob", "--quality", "true",
                                 "--isolation", "vm"], capture_output=True, text=True, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((work / "other").exists())
        template = (ROOT / "charter" / "templates" / "person.toml").read_text()
        for field in ("kind = ", "hosts = ", "# tool = ", "# read = "):
            self.assertIn(field, template)


# ---------------------------------------------------------------------------
# Check 3: the kind container with the tool of the contract
# ---------------------------------------------------------------------------


class ContainerTool(Tools):
    def printed(self, *args: str) -> list[str]:
        result = self.command("charter-container", "--contract", str(self.contract), "--root", str(self.clone), *args,
                              "--print", *(["--", "-p", "hello"] if args == ("run",) else []))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout.splitlines()

    def test_each_command_starts_with_the_tool_of_the_contract(self):
        """isolation-of-a-local-run, check 3."""
        set_isolation(self.contract, f'kind = "container"\nhosts = ["{MODEL_HOST}"]\n')
        docker = {name: self.printed(name) for name in ("build", "run")}
        set_isolation(self.contract, f'kind = "container"\ntool = "podman"\nhosts = ["{MODEL_HOST}"]\n')
        for name in ("build", "run"):
            with self.subTest(command=name):
                podman = self.printed(name)
                self.assertEqual(docker[name][0], "docker")
                self.assertEqual(podman[0], "podman")
                self.assertEqual(podman[1:], docker[name][1:])
        # A local run: the agent and each check in a container of the tool podman, with the command of today.
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        podman = self.calls(self.podman_log)
        self.assertEqual(self.calls(self.docker_log), [])
        self.assertEqual(len(podman), 3, podman)
        self.assertEqual([call[:2] for call in podman], [["run", "--rm"]] * 3)
        self.assertEqual([call[-2] for call in podman[1:]], ["--check", "--check"])
        # The same run with no tool: the same arguments, after the word docker.
        self.git("branch", "-D", "run/7")
        self.git("push", "-q", "origin", "--delete", "run/7")
        set_isolation(self.contract, f'kind = "container"\nhosts = ["{MODEL_HOST}"]\n')
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.calls(self.docker_log), podman)

    def test_the_stop_of_a_list_calls_the_tool_of_the_contract(self):
        """isolation-of-a-local-run, check 3."""
        set_isolation(self.contract, f'kind = "container"\ntool = "podman"\nhosts = ["{MODEL_HOST}"]\n')
        (self.fake / "podman").write_text(lq.FAKE_DOCKER.replace("FAKE_DOCKER_LOG", "FAKE_PODMAN_LOG"))
        (self.folder / "queue.json").write_text(json.dumps({"numbers": [7], "issues": [{"number": 7, "state": "at run",
                                                            "reason": None}], "pid": None, "label": "the-label"}))
        result = self.command("charter-local", "--contract", str(self.contract), "--stop")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.calls(self.podman_log), [["ps", "--quiet", "--filter", "label=charter-local-queue=the-label"],
                                                       ["kill", lq.CONTAINER_ID]])
        self.assertIn(f"stop: podman kill: {lq.CONTAINER_ID}", result.stdout)
        self.assertEqual(self.calls(self.docker_log), [])


class ReviewTool(lrv.Temp):
    def test_the_review_starts_the_tool_of_the_contract(self):
        """isolation-of-a-local-run, check 3."""
        log = self.dir / "podman.log"
        (self.fake / "podman").write_text(lrv.FAKE_DOCKER.replace('os.environ["FAKE_DOCKER_LOG"]', repr(str(log))))
        (self.fake / "podman").chmod(0o755)
        set_isolation(self.contract, f'kind = "container"\ntool = "podman"\nhosts = ["{MODEL_HOST}"]\n')
        result = self.review()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = self.calls(log)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][:2], ["run", "--rm"])
        self.assertTrue(any(arg.endswith("target=/review,readonly") for arg in calls[0]), calls[0])
        self.assertIn("Read(//workspace/**)", calls[0][calls[0].index("--allowedTools") + 1])
        self.assertEqual(self.docker_calls(), [])


# ---------------------------------------------------------------------------
# Checks 4 to 8: the kind sandbox-runtime
# ---------------------------------------------------------------------------


class Sandbox(Stand, lr.Temp):
    def setUp(self):
        super().setUp()
        self.dir = self.dir.resolve()
        self.clone, self.folder, self.home = self.clone.resolve(), self.folder.resolve(), self.home.resolve()
        self.stand_ins(self.dir, self.fake)
        self.sandbox(self.contract, 'read = ["~/tools", "/opt/example-tools"]\n')
        text = re.sub(r"(?m)^quality = \[.*\]$", lambda _: 'quality = ["true", "test -n \\"$TMPDIR\\""]',
                      self.contract.read_text())
        self.contract.write_text(text)
        self.set_claude(files={"app.py": lr.CHANGED})

    def env(self, **extra: str) -> dict:
        return super().env(GH_TOKEN=GH_VALUE, **extra)

    def test_the_settings_of_an_agent_hold_each_limit_of_the_contract(self):
        """isolation-of-a-local-run, check 4."""
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.calls(self.docker_log), [], "the kind sandbox-runtime starts no container")
        agents = self.agents()
        self.assertEqual(len(agents), 1)
        entry = agents[0]
        settings, step = entry["settings"], Path(entry["step"])
        self.assertEqual(entry["args"][:3], ["--settings", str(step / "settings.json"), "-c"])
        self.assertEqual(step.parent, self.folder / "steps")
        self.assertEqual(settings["network"]["allowedDomains"], [MODEL_HOST, "registry.npmjs.org"])
        files = settings["filesystem"]
        for closed in ("/Users", "/home", "/Volumes", "/tmp", "/private/tmp", "/var/folders", "/private/var/folders",
                       str(self.folder)):
            self.assertIn(closed, files["denyRead"])
        self.assertEqual(files["allowRead"], [str(self.clone), str(step), str(self.fake.resolve()), str(self.package),
                                              str(self.home / "tools"), "/opt/example-tools"])
        self.assertEqual(files["allowWrite"], [str(self.clone), str(step)])
        self.assertEqual(files["denyWrite"], [str(self.clone / ".git"), "/tmp/claude", "/private/tmp/claude",
                                              str(step / "settings.json")])
        # The change of the agent is the commit of the program.
        self.assertEqual(self.git("show", "run/7:app.py", cwd=self.origin), lr.CHANGED)
        self.assert_back()

    def test_the_environment_of_an_agent_holds_the_names_of_the_intent_and_no_other(self):
        """isolation-of-a-local-run, check 5."""
        result = self.local(LANG="en_US.UTF-8")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        entry = self.agents()[0]
        step = Path(entry["step"])
        env = entry["env"]
        self.assertEqual(names(entry), STEP_NAMES | {"LANG", "CLAUDE_CODE_OAUTH_TOKEN"})
        self.assertNotIn("GH_TOKEN", env)
        self.assertNotIn(GH_VALUE, json.dumps(entries(self.srt_log)))
        self.assertEqual(env["CLAUDE_CODE_OAUTH_TOKEN"], lr.CLAUDE_VALUE)
        self.assertEqual(env["PATH"], self.env()["PATH"])
        self.assertEqual(env["HOME"], str(step / "home"))
        self.assertEqual(env["CLAUDE_CONFIG_DIR"], str(step / "home" / ".claude"))
        self.assertEqual(env["CLAUDE_CODE_TMPDIR"], str(step / "home" / ".claude-tmp"))
        self.assertEqual(env["LANG"], "en_US.UTF-8")
        self.assertEqual(entry["files"], ["home", "settings.json", "tmp"])
        # The command inside the sandbox goes into the clone and sets TMPDIR to the temporary folder of the step.
        self.assertIn(f"cd {self.clone} && export TMPDIR={step / 'tmp'} && exec claude -p ", inner(entry))
        claude = entries(self.claude_log)[0]
        self.assertEqual((claude["cwd"], claude["tmpdir"]), (str(self.clone), str(step / "tmp")))
        self.assertIn("--dangerously-skip-permissions", claude["args"])
        # The names that the program passes, exactly: the environment of the person holds more.
        person = {**self.env(LANG="en_US.UTF-8", ANTHROPIC_API_KEY=lr.CLAUDE_VALUE), "SSH_AUTH_SOCK": "x", "EDITOR": "vi"}
        with mock.patch.dict(os.environ, person, clear=True):
            agent = ccont.environment_of(step, ["CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"])
            check = ccont.environment_of(step, [])
        self.assertEqual(set(agent), STEP_NAMES | {"LANG", "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY"})
        self.assertEqual(set(check), STEP_NAMES | {"LANG"})

    def test_a_check_has_no_host_no_token_and_no_write_of_git(self):
        """isolation-of-a-local-run, check 6."""
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        checks = self.checks()
        self.assertEqual(len(checks), 2)
        for entry, command in zip(checks, ("true", 'test -n "$TMPDIR"')):
            with self.subTest(command=command):
                step = Path(entry["step"])
                self.assertEqual(entry["settings"]["network"]["allowedDomains"], [])
                self.assertEqual(names(entry), STEP_NAMES | ({"LANG"} & set(entry["env"])))
                self.assertFalse({"ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"} & set(entry["env"]))
                self.assertIn(str(self.clone / ".git"), entry["settings"]["filesystem"]["denyWrite"])
                self.assertEqual(entry["settings"]["filesystem"]["allowWrite"], [str(self.clone), str(step)])
                self.assertTrue(inner(entry).endswith("exec sh -c " + shlex.quote(command)))
                self.assertNotEqual(step, Path(self.agents()[0]["step"]), "each step has a folder of its own")

    def test_the_folder_of_a_step_goes_at_its_end_and_a_missing_runtime_cannot_run(self):
        """isolation-of-a-local-run, check 8."""
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        steps = [Path(entry["step"]) for entry in entries(self.srt_log)]
        self.assertEqual(len(steps), 3)
        for step in steps:
            self.assertFalse(step.exists(), step)
        self.assertFalse((self.folder / "steps").exists())
        # A failed agent: the folder of its step goes too.
        self.git("branch", "-D", "run/7")
        self.git("push", "-q", "origin", "--delete", "run/7")
        self.srt_log.unlink()
        self.set_claude(files={"app.py": lr.CHANGED}, code=3)
        result = self.local()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("the agent ended with the exit code 3", result.stdout)
        entry = entries(self.srt_log)
        self.assertEqual(len(entry), 1)
        self.assertFalse(Path(entry[0]["step"]).exists())
        self.assertFalse((self.folder / "steps").exists())
        # No srt on the search path: cannot run, the name of the package, and nothing starts. The search path holds
        # the fakes and the few tools of the program, and no runtime of the computer.
        self.git("branch", "-D", "run/7")
        (self.fake / "srt").unlink()
        self.srt_log.unlink()
        tools = self.dir / "tools"
        tools.mkdir()
        for tool in ("python3", "git", "sh", "dirname"):
            (tools / tool).symlink_to(shutil.which(tool))
        env = self.env(PATH=f"{self.fake}:{tools}")
        for command in (["charter-local", "--contract", str(self.contract), "--root", str(self.clone), "--issue", "7"],
                        ["charter-container", "--contract", str(self.contract), "--root", str(self.clone), "run",
                         "--", "-p", "hello"]):
            with self.subTest(command=command[0]):
                result = self.command(*command, env=env)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("cannot run", result.stdout + result.stderr)
                self.assertIn(PACKAGE, result.stdout + result.stderr)
                self.assertFalse(self.srt_log.exists())
        # build: one line, and no tool.
        result = self.command("charter-container", "--contract", str(self.contract), "--root", str(self.clone), "build")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "the kind sandbox-runtime has no image: nothing to build\n")
        self.assertEqual(self.calls(self.docker_log), [])
        self.assertFalse((self.folder / "container").exists())

    def test_a_process_that_a_step_leaves_running_ends_with_the_step(self):
        """isolation-of-a-local-run, check 8."""
        self.left.write_text("")
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(self.left_pids()), 3, "the agent and the two checks each left a process")
        self.assert_ended(self.left_pids())
        # A failed agent: its left process ends too.
        self.git("branch", "-D", "run/7")
        self.git("push", "-q", "origin", "--delete", "run/7")
        self.pids.unlink()
        self.set_claude(files={"app.py": lr.CHANGED}, code=3)
        result = self.local()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("the agent ended with the exit code 3", result.stdout)
        self.assertEqual(len(self.left_pids()), 1)
        self.assert_ended(self.left_pids())
        # charter-container run: the same end.
        self.pids.unlink()
        self.set_claude()
        result = self.command("charter-container", "--contract", str(self.contract), "--root", str(self.clone), "run",
                              "--", "-p", "hello")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assert_ended(self.left_pids())
        self.git("checkout", "--", ".")

    def test_a_signal_to_charter_local_ends_each_process_of_its_step(self):
        """isolation-of-a-local-run, check 9: SIGTERM, as from the program of a list, and SIGINT, as from Ctrl-C."""
        for sig in (signal.SIGTERM, signal.SIGINT):
            with self.subTest(signal=sig.name):
                self.pids.unlink(missing_ok=True)
                self.set_claude(files={"app.py": lr.CHANGED}, wait=True, pids=str(self.pids))
                process = subprocess.Popen([str(BIN / "charter-local"), "--contract", str(self.contract), "--root",
                                            str(self.clone), "--issue", "7"], stdout=subprocess.PIPE,
                                           stderr=subprocess.STDOUT, text=True, stdin=subprocess.DEVNULL, env=self.env())
                for _ in range(200):
                    if len(self.left_pids()) == 2:
                        break
                    time.sleep(0.05)
                self.assertEqual(len(self.left_pids()), 2, "the agent started")
                process.send_signal(sig)
                out, _ = process.communicate(timeout=30)
                self.assertEqual(process.returncode, 130, out)
                self.assert_ended(self.left_pids())
                self.assertFalse((self.folder / "steps").exists(), out)
                self.git("checkout", "-q", "main")
                self.git("branch", "-D", "run/7")

    def test_charter_container_run_starts_the_agent_in_the_sandbox_and_prints_its_settings(self):
        """isolation-of-a-local-run, checks 4 and 8."""
        base = ["charter-container", "--contract", str(self.contract), "--root", str(self.clone), "run"]
        printed = self.command(*base, "--print", "--", "-p", "hello")
        self.assertEqual(printed.returncode, 0, printed.stdout + printed.stderr)
        command, rest = printed.stdout.split("\n\n", 1)
        lines = command.splitlines()
        self.assertEqual(lines[0], "srt")
        self.assertEqual(lines[1], "--settings")
        self.assertTrue(lines[4].endswith("exec claude -p hello"))
        settings = json.loads(rest.rsplit("\n\n", 1)[0])
        self.assertEqual(settings["network"]["allowedDomains"], [MODEL_HOST, "registry.npmjs.org"])
        self.assertIn("environment: CLAUDE_CODE_OAUTH_TOKEN CLAUDE_CODE_TMPDIR CLAUDE_CONFIG_DIR HOME", printed.stdout)
        self.assertNotIn(lr.CLAUDE_VALUE, printed.stdout)
        self.assertFalse(self.srt_log.exists(), "--print runs nothing")
        self.assertFalse((self.folder / "steps").exists())
        result = self.command(*base, "--", "-p", "hello")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        entry = entries(self.srt_log)
        self.assertEqual(len(entry), 1)
        self.assertEqual(entry[0]["settings"]["filesystem"]["allowWrite"][0], str(self.clone))
        self.assertFalse(Path(entry[0]["step"]).exists())
        self.assertEqual(self.git("status", "--porcelain"), " M app.py\n")
        self.git("checkout", "--", "app.py")

    def test_the_record_of_a_run_names_the_kind_and_the_version(self):
        """isolation-of-a-local-run, check 9."""
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        records = self.records()
        self.assertEqual(len(records), 1)
        self.assertEqual((records[0]["isolation"], records[0]["isolation_version"]), ("sandbox-runtime", VERSION))

    def test_the_user_root_is_refused(self):
        """isolation-of-a-local-run, check 8."""
        out = io.StringIO()
        with mock.patch.object(ccont.os, "geteuid", return_value=0), mock.patch.dict(os.environ, self.env()), \
                contextlib.redirect_stdout(out):
            code = ccont.main(["--contract", str(self.contract), "--root", str(self.clone), "run", "--print", "--",
                               "-p", "hello"])
        self.assertEqual(code, 1)
        self.assertIn("root", out.getvalue())
        self.assertNotIn("srt", out.getvalue().splitlines())
        with mock.patch.object(ccont.os, "geteuid", return_value=0), mock.patch.dict(os.environ, self.env()), \
                contextlib.redirect_stdout(io.StringIO()), self.assertRaises(cl.Refused):
            cl.check_start(self.contract, self.clone, 7)
        self.assertFalse(self.srt_log.exists())


class SandboxReview(Stand, lrv.Temp):
    def setUp(self):
        super().setUp()
        self.stand_ins(self.dir, self.fake)
        self.sandbox(self.contract)
        self.set_review(["one-report.json"])

    def set_review(self, results: list[str]) -> None:
        self.set_claude(snapshot=str(self.snapshot), samples=str(lrv.SAMPLES), results=results, commit=self.head)

    def test_the_reviewer_reads_the_real_places_and_writes_nothing(self):
        """isolation-of-a-local-run, check 7."""
        result = self.review()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.docker_calls(), [])
        entry = entries(self.srt_log)
        self.assertEqual(len(entry), 1)
        clone = str(self.clone.resolve())
        brief = entries(self.claude_log)[0]["args"]
        text = brief[brief.index("-p") + 1]
        review = re.search(r"Follow (/\S+)/SKILL\.md exactly", text).group(1)
        files = entry[0]["settings"]["filesystem"]
        self.assertNotIn(clone, files["allowWrite"])
        self.assertEqual(files["allowWrite"], [entry[0]["step"]])
        self.assertIn(review, files["allowRead"])
        self.assertIn(clone, files["allowRead"])
        self.assertNotIn(review, files["allowWrite"])
        self.assertIn(f"The clone is at {clone}, at the head commit", text)
        for word in ("/workspace", "/review/", "/review ", "container"):
            self.assertNotIn(word, text)
        rules = [rule for flag in ("--allowedTools", "--disallowedTools") for rule in brief[brief.index(flag) + 1].split(",")]
        for rule in rules:
            with self.subTest(rule=rule):
                self.assertNotRegex(rule, r"//(workspace|review)\b")
                if rule.startswith(("Read(", "Glob(", "Grep(")) and rule != "Read(//proc/**)":
                    self.assertTrue(rule.split("(", 1)[1].startswith(("/" + clone, "/" + review)), rule)
        self.assertIn(f"Read(/{clone}/.git/**)", rules)
        self.assertIn(f"Read(/{review}/**)", rules)
        self.assertTrue((self.snapshot / "0" / "SKILL.md").is_file())
        self.assertFalse(Path(review).exists(), "the review folder goes after the review")
        self.assertFalse(Path(entry[0]["step"]).exists())
        self.assert_back()

    def test_the_second_read_names_the_real_place_of_the_diff_files(self):
        """isolation-of-a-local-run, check 7."""
        self.set_review(["not-read.json", "one-report.json"])
        result = self.review()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = entries(self.claude_log)
        self.assertEqual(len(calls), 2)
        text = calls[1]["args"][calls[1]["args"].index("-p") + 1]
        review = re.search(r"Follow (/\S+)/SKILL\.md exactly", text).group(1)
        self.assertIn(f"names the files of {review}/not-read.md as not read", text)
        self.assertEqual((self.snapshot / "1" / "not-read.md").read_text(),
                         f"- lib.py: the diff file {review}/diff/002.diff\n")

    def test_the_record_of_a_review_names_the_kind_and_the_version(self):
        """isolation-of-a-local-run, check 9."""
        result = self.review()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        records = [json.loads(p.read_text()) for p in (self.folder / "records").glob("*-review.json")]
        self.assertEqual(len(records), 1)
        self.assertEqual((records[0]["isolation"], records[0]["isolation_version"]), ("sandbox-runtime", VERSION))


# ---------------------------------------------------------------------------
# Check 9: the record and the stop of a list
# ---------------------------------------------------------------------------


class SandboxList(Stand, lr.Temp):
    """A list of one issue with the steps of `charter-local` itself, the kind sandbox-runtime, and an agent that waits
    with a process that it left in the background."""

    def setUp(self):
        super().setUp()
        self.dir = self.dir.resolve()
        self.stand_ins(self.dir, self.fake)
        self.sandbox(self.contract)
        self.set_claude(files={"app.py": lr.CHANGED}, wait=True, pids=str(self.pids))
        for name, value in (("POLL_SECONDS", 0.1), ("END_SECONDS", 5.0)):
            patch = mock.patch.object(cl, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_the_stop_of_a_list_ends_the_runtime_of_the_running_step(self):
        """isolation-of-a-local-run, check 9."""
        done: dict = {}

        def stop_when_started():
            for _ in range(400):
                if len(self.left_pids()) == 2:
                    break
                time.sleep(0.05)
            done["stop"] = subprocess.run([str(BIN / "charter-local"), "--contract", str(self.contract), "--stop"],
                                          capture_output=True, text=True, check=False, env=self.env())

        thread = threading.Thread(target=stop_when_started)
        thread.start()
        out = io.StringIO()
        with mock.patch.dict(os.environ, self.env(), clear=True), contextlib.redirect_stdout(out):
            code = cl.main(["--contract", str(self.contract), "--root", str(self.clone), "--queue", "7"])
        thread.join()
        self.assertEqual(code, 1, out.getvalue())
        self.assertEqual(done["stop"].returncode, 0, done["stop"].stdout + done["stop"].stderr)
        self.assertIn("stop: no container of a list is running", done["stop"].stdout)
        self.assertIn("queue: the step run of #7 is ended", out.getvalue())
        self.assertEqual(len(self.left_pids()), 2, "the agent and the process that it left")
        self.assert_ended(self.left_pids())
        self.assertFalse((self.folder / "steps").exists())
        self.assertEqual(self.calls(self.docker_log), [], "the kind sandbox-runtime kills no container")


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """isolation-of-a-local-run, the documents of the in scope: the two kinds, the fields, and the row B9."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreater(tuple(int(part) for part in versions[0].split(".")), (0, 3, 79))
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        for part in ("The sandbox runtime of Anthropic, the kind of a new contract", "a check can pass there and fail on "
                     "the code host", "the agent runs on the kernel of that computer", "ignores `TMPDIR`",
                     "beta research preview, tested at version 0.0.83 on macOS", "A container tool that the person names"):
            self.assertIn(part, product)
        contract = (ROOT / "docs" / "contract.md").read_text()
        for field in ("isolation.kind", "isolation.tool", "isolation.hosts", "isolation.read"):
            self.assertIn(f"| `{field}` |", contract)
        self.assertIn("### The isolation of a local run\n", contract)
        self.assertNotIn("| `container.hosts` |", contract)
        rows = [row for row in (ROOT / "docs" / "decisions.md").read_text().splitlines() if row.startswith("| B9 |")]
        self.assertEqual(len(rows), 1)
        for part in ("`isolation.kind`", "Sandbox environments", "Securely deploying AI agents", "beta research preview",
                     "| 2026-12-14 |"):
            self.assertIn(part, rows[0])
        schema = tomllib.loads((ROOT / "charter" / "schema" / "contract.toml").read_text())["fields"]
        self.assertNotIn("container.hosts", schema)
        for field in ("isolation.kind", "isolation.tool", "isolation.hosts", "isolation.read"):
            self.assertIn(field, schema)


if __name__ == "__main__":
    unittest.main()
