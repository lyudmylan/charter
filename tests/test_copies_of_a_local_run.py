"""Tests of the copies of a local run: with the flag `lines.on` of the contract of a person, each command of
`charter-local` works in a copy of the repo that the program makes under `copies/` of the folder of the person, from the
clone of `--root`, and removes at its end; a list makes one copy for all its issues. With the flag off or absent, each
command works in the clone as before. A clone with a bare origin, the folder of a person written by `charter-person`,
a fake `gh` that serves the issues, the change request of `run/<N>` from the origin, and the merge, and a fake `docker`
that changes the mount of /workspace and prints a complete report for a reviewer stand in a temporary folder. No
container starts and no network is used. Intent: work-item-292. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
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
import charter_check as cc  # noqa: E402
import charter_container as ccont  # noqa: E402
import charter_local as cl  # noqa: E402

CLAUDE_VALUE = "fake-claude-" + "value-292"
TOKENS = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
# One line: the list of these tests runs in one copy (work-item-293 sets the number of lines, 3 without a value).
FLAG_ON = "\n[lines]\non = true\ncount = 1\n"
FLAG_OFF = "\n[lines]\non = false\n"
COPY_LINE = re.compile(r"^copy: (\S+): made in (\d+(?:\.\d+)?) seconds$", re.MULTILINE)
NOTE, NOTE_TEXT = "note.txt", "an uncommitted note of the person\n"
RULES_CHANGE = "# A change of the rules that is in no commit\n"

# The fake gh: each issue by its number; the change request of `run/<N>` with the tip of that branch in the origin, or
# no change request when the origin has no such branch; the merge, logged. Each call is logged with its folder.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
args = sys.argv[1:]
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(json.dumps({"args": args, "cwd": os.getcwd()}) + "\n")
if args[:2] == ["api", "user"]:
    print(os.environ.get("FAKE_LOGIN", "bob"))
elif args[:2] == ["issue", "view"]:
    print(json.dumps({"number": int(args[2]), "title": "The app greets " + args[2], "state": "OPEN",
                      "body": "## Goal\n\nA greeting.\n\n## Acceptance checks\n\n1. It greets.\n\n## Out of scope\n\nNone.\n"}))
elif args[:2] == ["pr", "create"]:
    print("https://github.com/bob/app/pull/" + args[args.index("--head") + 1].split("/")[1])
elif args[:2] == ["pr", "view"]:
    number = int(args[2].split("/")[-1])
    head = subprocess.run(["git", "-C", os.environ["FAKE_ORIGIN"], "rev-parse", "--verify", "--quiet",
                           f"refs/heads/run/{number}"], capture_output=True, text=True).stdout.strip()
    if not head:
        print("no pull requests found for branch", file=sys.stderr)
        sys.exit(1)
    fields = args[args.index("--json") + 1]
    if "mergeable" in fields:
        print(json.dumps({"headRefOid": head, "mergeable": "MERGEABLE"}))
    else:
        print(json.dumps({"number": number, "state": os.environ.get("FAKE_PR_STATE", "OPEN"), "headRefOid": head,
                          "baseRefName": "main", "url": f"https://github.com/bob/app/pull/{number}",
                          "title": "The app greets", "body": "Closes #%d" % number}))
elif args[:2] == ["pr", "merge"]:
    pass
else:
    sys.exit(3)
'''

# The fake docker: each call logged with the files of the mount of /workspace and the text of RULES.md there. A check
# exits with 0; a reviewer (a mount at /review) prints a complete report of the head commit of the mount, and holds
# first when FAKE_HOLD_REVIEW names a file; an agent holds first when FAKE_HOLD names a file, then changes `app.py`.
FAKE_DOCKER = r'''#!/usr/bin/env python3
import json, os, subprocess, sys, time
args = sys.argv[1:]
mounts = [a for i, a in enumerate(args) if i and args[i - 1] == "--mount"]
source = next((m.split(",")[1].split("=", 1)[1] for m in mounts if ",target=/workspace" in m + ","), None)
entry = {"args": args, "files": sorted(os.listdir(source)) if source else [],
         "rules": open(os.path.join(source, "RULES.md")).read() if source else ""}
with open(os.environ["FAKE_DOCKER_LOG"], "a") as log:
    log.write(json.dumps(entry) + "\n")
if args[:1] in (["ps"], ["kill"]):
    sys.exit(0)

def hold(name):
    flag = os.environ.get(name)
    if flag:
        open(flag, "w").write(str(os.getpid()))
        time.sleep(60)

if "--check" in args:
    sys.exit(0)
if any(m.endswith(",target=/review,readonly") for m in mounts):
    hold("FAKE_HOLD_REVIEW")
    head = subprocess.run(["git", "-C", source, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    report = ("<!-- charter-code-review -->\nCommit: " + head + "\n\nNo finding.\n\nFiles not read: none\n\n"
              "Highest open severity: none")
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": report,
                      "num_turns": 5, "duration_ms": 20000, "total_cost_usd": 0.08}))
    sys.exit(0)
hold("FAKE_HOLD")
with open(os.path.join(source, "app.py"), "a") as app:
    app.write("print('hello %d')\n" % time.time_ns())
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "The app greets.",
                  "num_turns": 3, "duration_ms": 9000, "total_cost_usd": 0.25}))
sys.exit(int(os.environ.get("FAKE_AGENT_CODE", "0")))
'''


class World:
    """A clone with a bare origin, the folder of a person beside it, and the fake tools, in a folder of its own."""

    def __init__(self, base: Path, flag: str = ""):
        self.dir = base
        self.clone, self.folder, self.origin = base / "clone", base / "person", base / "origin.git"
        self.fake, self.home = base / "fake", base / "home"
        for path in (self.clone, self.fake, self.home):
            path.mkdir(parents=True)
        self.gh_log, self.docker_log = base / "gh.log", base / "docker.log"
        (self.clone / "app.py").write_text("print('app')\n")
        (self.clone / "RULES.md").write_text("# The rules of the app\n")
        for args in (["init", "-q", "-b", "main"], ["config", "user.name", "bob"],
                     ["config", "user.email", "bob@example.invalid"], ["add", "."], ["commit", "-q", "-m", "one"],
                     ["init", "-q", "--bare", str(self.origin)], ["remote", "add", "origin", str(self.origin)],
                     ["push", "-q", "origin", "main"]):
            subprocess.run(["git", *args], cwd=self.clone, capture_output=True, check=True)
        result = self.command("charter-person", "--folder", str(self.folder), "--target", str(self.clone),
                              "--repo", "App", "--person", "bob", "--instructions", "RULES.md",
                              "--quality", "true", "--isolation", "container")
        assert result.returncode == 0, result.stdout + result.stderr
        self.contract = self.folder / "charter.toml"
        self.contract.write_text(self.contract.read_text() + flag)
        built_record.write(self.contract)
        for name, text in (("gh", FAKE_GH), ("docker", FAKE_DOCKER)):
            (self.fake / name).write_text(text)
            (self.fake / name).chmod(0o755)

    def env(self, **extra: str) -> dict:
        env = {key: value for key, value in os.environ.items() if key not in TOKENS and not key.startswith("GIT_")
               and key != cl.COPY_VARIABLE}
        return {**env, "HOME": str(self.home), "PATH": f"{self.fake}:{os.environ['PATH']}",
                "CLAUDE_CODE_OAUTH_TOKEN": CLAUDE_VALUE, "FAKE_GH_LOG": str(self.gh_log),
                "FAKE_DOCKER_LOG": str(self.docker_log), "FAKE_ORIGIN": str(self.origin), **extra}

    def command(self, name: str, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([str(BIN / name), *args], capture_output=True, text=True, check=False,
                              stdin=subprocess.DEVNULL, env=env if env is not None else self.env())

    def args(self, *more: str) -> list[str]:
        return ["--contract", str(self.contract), "--root", str(self.clone), *more]

    def local(self, *more: str, **extra: str) -> subprocess.CompletedProcess:
        return self.command("charter-local", *self.args(*more), env=self.env(**extra))

    def start(self, *more: str, **extra: str) -> subprocess.Popen:
        return subprocess.Popen([str(BIN / "charter-local"), *self.args(*more)], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=self.env(**extra))

    def copies(self) -> list[Path]:
        folder = self.folder / cl.COPIES_DIR
        return sorted(folder.iterdir()) if folder.is_dir() else []

    def calls(self, log: Path) -> list[dict]:
        return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []

    def workspaces(self) -> set[str]:
        """The source of the mount of /workspace of each container."""
        found = set()
        for call in self.calls(self.docker_log):
            for i, arg in enumerate(call["args"]):
                if i and call["args"][i - 1] == "--mount" and ",target=/workspace," in arg + ",":
                    found.add(arg.split(",")[1].split("=", 1)[1])
        return found

    def git(self, *args: str, cwd: Path | None = None) -> str:
        return subprocess.run(["git", *args], cwd=cwd or self.clone, capture_output=True, text=True,
                              check=True).stdout

    def state(self) -> dict:
        """HEAD, the local branches, the index, and the work tree of the clone, byte for byte."""
        files = {}
        for path in sorted(self.clone.rglob("*")):
            if cl.cc.GIT_DIR not in path.relative_to(self.clone).parts and path.is_file():
                files[str(path.relative_to(self.clone))] = hashlib.sha256(path.read_bytes()).hexdigest()
        git = self.clone / ".git"
        return {"HEAD": (git / "HEAD").read_text(),
                "branches": self.git("for-each-ref", "--format=%(refname) %(objectname)", "refs/heads"),
                "index": hashlib.sha256((git / "index").read_bytes()).hexdigest(),
                "files": files}


class Temp(unittest.TestCase):
    flag = FLAG_ON

    def setUp(self):
        self.base = Path(tempfile.mkdtemp()).resolve()  # the program prints resolved paths; on macOS TMPDIR is a link
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        self.world = World(self.base / "w", self.flag)

    def made(self, out: str) -> list[tuple[str, float]]:
        return [(path, float(seconds)) for path, seconds in COPY_LINE.findall(out)]

    def wait_for(self, path: Path, process: subprocess.Popen, seconds: float = 60.0) -> None:
        deadline = time.monotonic() + seconds
        while not path.exists():
            if process.poll() is not None:
                self.fail(f"the program ended first: {process.stdout.read()}")
            if time.monotonic() > deadline:
                process.kill()
                self.fail("the step did not start")
            time.sleep(0.05)

    def queue_state(self) -> dict:
        return json.loads((self.world.folder / cl.QUEUE_FILE).read_text())


class Field(unittest.TestCase):
    def test_the_flag_is_a_field_of_the_contract_of_a_person(self):
        """work-item-292, check 1."""
        schema = tomllib.loads((ROOT / "charter" / "schema" / "contract.toml").read_text())
        self.assertEqual(schema["fields"]["lines.on"]["kind"], "flag")
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        world = World(base / "w")
        written = world.contract.read_text()
        self.assertNotIn("[lines]", written, "charter-person writes the contract as before")

        def effective(text: str):
            world.contract.write_text(written + text)
            return cc.effective_contract(world.contract, cc.DEFAULT_SCHEMA, None, cc.DEFAULT_CACHE_DIR)

        on = effective(FLAG_ON)
        self.assertEqual(on.failures, [])
        self.assertIs(on.values["lines.on"], True)
        self.assertTrue(cl.lines_on(world.contract))
        check = world.command("charter-check", "all", str(world.contract), "--root", str(world.clone))
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        for value in ('"yes"', "1", '["true"]'):
            with self.subTest(value=value):
                bad = effective(f"\n[lines]\non = {value}\n")
                self.assertTrue(bad.failures)
                self.assertIn("lines.on", "; ".join(bad.failures))
                with self.assertRaises(cl.Refused) as refused:
                    cl.lines_on(world.contract)
                self.assertIn("lines.on", str(refused.exception))
                check = world.command("charter-check", "all", str(world.contract), "--root", str(world.clone))
                self.assertNotEqual(check.returncode, 0)
                self.assertIn("lines.on", check.stdout + check.stderr)
        none = effective("")
        self.assertEqual(none.failures, [])
        self.assertNotIn("lines.on", none.values)
        self.assertFalse(cl.lines_on(world.contract))
        self.assertFalse(effective(FLAG_OFF).values["lines.on"])


def normalized(world: World, text: str) -> str:
    """A log with no part that differs from one world to the next: the folder of the world, a temporary folder, a
    commit, a stamp."""
    text = text.replace(str(world.dir), "<dir>").replace(tempfile.gettempdir(), "<tmp>")
    text = re.sub(r"<tmp>/[\w.-]+", "<tmp>/<name>", text)
    text = re.sub(r"\b[0-9a-f]{40}\b", "<commit>", text)
    return re.sub(r"\d{8}T\d{6}\d*Z(-\d+)?", "<stamp>", text)


class Off(unittest.TestCase):
    def test_with_the_flag_off_each_command_works_in_the_clone(self):
        """work-item-292, check 2."""
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        logs = {}
        for name, flag in (("absent", ""), ("false", FLAG_OFF)):
            with self.subTest(flag=name):
                world = World(base / name, flag)
                git_log = world.dir / "git.log"
                real = shutil.which("git")
                (world.fake / "git").write_text(f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{git_log}"\nexec {real} "$@"\n')
                (world.fake / "git").chmod(0o755)
                run = world.local("--issue", "7")
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                self.assertIn("outcome: published", run.stdout)
                review = world.local("--issue", "7", "--review")
                self.assertEqual(review.returncode, 0, review.stdout + review.stderr)
                queue = world.local("--queue", "8")
                self.assertEqual(queue.returncode, 3, queue.stdout + queue.stderr)
                self.assertIn("#8: waits for a person", queue.stdout)
                for out in (run.stdout, review.stdout, queue.stdout):
                    self.assertNotIn("copy: ", out)
                self.assertFalse((world.folder / cl.COPIES_DIR).exists())
                self.assertEqual(world.workspaces(), {str(world.clone)})
                self.assertTrue(all(call["cwd"] == str(world.clone) for call in world.calls(world.gh_log)))
                self.assertNotIn("copy", json.loads((world.folder / cl.QUEUE_FILE).read_text()))
                self.assertEqual(world.git("branch", "--list", "run/7").strip(), "run/7",
                                 "the run keeps its local branch in the clone, as today")
                logs[name] = {log: normalized(world, path.read_text())
                              for log, path in (("git", git_log), ("gh", world.gh_log), ("docker", world.docker_log))}
        for log in ("git", "gh", "docker"):
            # A test of the main branch makes a folder of its own: its name differs, its calls do not.
            self.assertEqual(logs["absent"][log], logs["false"][log], log)
        self.assertNotIn(" clone --quiet --local", logs["absent"]["git"])


class Queue(Temp):
    def test_the_list_makes_one_copy_and_removes_it_at_its_end(self):
        """work-item-292, check 3."""
        world = self.world
        result = world.local("--queue", "8", "9")
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 3, out)
        self.assertIn("#8: waits for a person", out)
        self.assertIn("#9: waits for a person", out)
        made = self.made(out)
        self.assertEqual(len(made), 1, out)
        path, seconds = made[0]
        self.assertEqual(Path(path).parent, (world.folder / cl.COPIES_DIR).resolve())
        self.assertRegex(Path(path).name, rf"^\d{{8}}T\d{{12}}Z-\d+$")
        state = self.queue_state()
        self.assertEqual(state["copy"], path)
        self.assertEqual(state["copy_seconds"], seconds)
        self.assertIsNone(state["pid"])
        self.assertEqual(world.workspaces(), {path})
        cwds = {call["cwd"] for call in world.calls(world.gh_log)}
        self.assertEqual(cwds, {path})
        self.assertIn(f"copy: {path}: removed", out)
        self.assertFalse(Path(path).exists())
        self.assertEqual(world.copies(), [])
        for number in ("8", "9"):
            self.assertIn(f"refs/heads/run/{number}", world.git("for-each-ref", "refs/heads", cwd=world.origin))

    def test_the_copy_goes_at_a_stop_a_ctrl_c_and_a_sigterm(self):
        """work-item-292, check 4."""
        world = self.world
        hold = self.base / "hold"
        for case in ("stop", "ctrl-c", "sigterm"):
            with self.subTest(case=case):
                hold.unlink(missing_ok=True)
                (world.folder / cl.QUEUE_FILE).unlink(missing_ok=True)
                process = world.start("--queue", "8", FAKE_HOLD=str(hold))
                self.wait_for(hold, process)
                path = self.queue_state()["copy"]
                self.assertTrue(Path(path).is_dir())
                if case == "stop":
                    (world.folder / cl.STOP_FILE).write_text("stop\n")
                else:
                    process.send_signal(signal.SIGINT if case == "ctrl-c" else signal.SIGTERM)
                out, _ = process.communicate(timeout=60)
                self.assertEqual(process.returncode, 1, out)
                self.assertIn(f"copy: {path}: removed", out)
                self.assertFalse(Path(path).exists())
                self.assertEqual(world.copies(), [])
                self.assertEqual(self.queue_state()["issues"][0]["state"], "at run")
        # A refused start of an issue: the login of gh is another person.
        (world.folder / cl.QUEUE_FILE).unlink()
        refused = world.local("--queue", "8", FAKE_LOGIN="alice")
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertIn("the start of #8 was refused", refused.stdout)
        self.assertEqual(len(self.made(refused.stdout)), 1, refused.stdout)
        self.assertEqual(world.copies(), [])
        # A step that cannot run: the list runs in this process, with a step that ends with the exit code 2.
        (world.folder / cl.QUEUE_FILE).unlink()
        step = self.base / "step"
        step.write_text("#!/bin/sh\necho 'cannot run: the tool is not on the path'\nexit 2\n")
        step.chmod(0o755)
        out = io.StringIO()
        with mock.patch.dict(os.environ, world.env(), clear=True), \
                mock.patch.object(cl, "STEP_PROGRAM", [str(step)]), contextlib.redirect_stdout(out):
            code = cl.main(world.args("--queue", "8"))
        self.assertEqual(code, 2, out.getvalue())
        self.assertIn("could not run: the list stops", out.getvalue())
        self.assertEqual(len(self.made(out.getvalue())), 1, out.getvalue())
        self.assertEqual(world.copies(), [])
        self.assertEqual(cl.MADE, [])

    def test_the_continue_works_in_a_new_copy(self):
        """work-item-292, check 7."""
        world = self.world
        hold = self.base / "hold"
        process = world.start("--queue", "8", FAKE_HOLD_REVIEW=str(hold))
        self.wait_for(hold, process)
        first = self.queue_state()["copy"]
        (world.folder / cl.STOP_FILE).write_text("stop\n")
        out, _ = process.communicate(timeout=60)
        self.assertEqual(process.returncode, 1, out)
        self.assertIn("#8: at answer", out)
        self.assertFalse(Path(first).exists())
        world.gh_log.unlink()
        again = world.local("--queue", "8")
        self.assertEqual(again.returncode, 3, again.stdout)
        made = self.made(again.stdout)
        self.assertEqual(len(made), 1, again.stdout)
        second = made[0][0]
        self.assertNotEqual(second, first)
        self.assertFalse(Path(first).exists())
        self.assertIn("#8: waits for a person", again.stdout)
        self.assertNotIn("#8: the step run starts", again.stdout)
        views = [call for call in world.calls(world.gh_log) if call["args"][:3] == ["pr", "view", "run/8"]]
        self.assertTrue(views)
        self.assertEqual({call["cwd"] for call in views}, {second})
        self.assertEqual(world.git("branch", "--list", "run/8"), "", "the clone gets no branch run/8")
        self.assertEqual(world.copies(), [])


class Alone(Temp):
    def test_each_command_alone_makes_and_removes_a_temporary_copy(self):
        """work-item-292, check 5."""
        world = self.world
        paths = []
        for more, code in ((("--issue", "7"), 0), (("--issue", "7", "--review"), 0), (("--issue", "7", "--answer"), 0),
                           (("--issue", "7", "--verdict"), 3)):
            with self.subTest(command=" ".join(more)):
                world.gh_log.unlink(missing_ok=True)
                world.docker_log.unlink(missing_ok=True)
                result = world.local(*more)
                out = result.stdout + result.stderr
                self.assertEqual(result.returncode, code, out)
                made = self.made(out)
                self.assertEqual(len(made), 1, out)
                path = made[0][0]
                paths.append(path)
                self.assertIn(f"copy: {path}: removed", out)
                self.assertEqual(world.copies(), [])
                # The answer finds the report of the head commit of the review before it, and starts no container.
                self.assertLessEqual(world.workspaces(), {path})
                self.assertEqual({call["cwd"] for call in world.calls(world.gh_log)}, {path})
                self.assertEqual(world.git("branch", "--list", "run/*"), "", "the clone has no branch run/7")
        self.assertEqual(len(set(paths)), 4, "each command makes a copy of its own")
        self.assertIn("refs/heads/run/7", world.git("for-each-ref", "refs/heads", cwd=world.origin))
        self.assertEqual(len(list((world.folder / "reviews").glob("*-issue-7-*.md"))), 1)
        self.assertEqual(len(list((world.folder / "evidence").glob("*-issue-7.json"))), 1)
        # A refusal after the copy: the change request is closed.
        refused = world.local("--issue", "7", "--review", FAKE_PR_STATE="CLOSED")
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertIn("is not open", refused.stdout)
        self.assertEqual(len(self.made(refused.stdout)), 1)
        self.assertEqual(world.copies(), [])
        # A failed step: the agent ends with an error.
        failed = world.local("--issue", "9", FAKE_AGENT_CODE="1")
        self.assertEqual(failed.returncode, 1, failed.stdout)
        self.assertIn("outcome: failed agent", failed.stdout)
        self.assertEqual(len(self.made(failed.stdout)), 1)
        self.assertEqual(world.copies(), [])
        # A Ctrl-C and a SIGTERM of a command alone.
        hold = self.base / "hold"
        for sig in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(signal=sig):
                hold.unlink(missing_ok=True)
                process = world.start("--issue", "10", FAKE_HOLD=str(hold))
                self.wait_for(hold, process)
                self.assertEqual(len(world.copies()), 1)
                process.send_signal(sig)
                out, _ = process.communicate(timeout=60)
                self.assertNotEqual(process.returncode, 0, out)
                self.assertEqual(world.copies(), [], out)


class Clone(Temp):
    def test_no_command_changes_the_clone(self):
        """work-item-292, check 6."""
        world = self.world
        (world.clone / NOTE).write_text(NOTE_TEXT)
        (world.clone / "RULES.md").write_text(RULES_CHANGE)
        world.git("branch", "keep")
        before = world.state()
        for more, code in ((("--issue", "7"), 0), (("--issue", "7", "--review"), 0), (("--issue", "7", "--answer"), 0),
                           (("--issue", "7", "--verdict"), 3), (("--queue", "8"), 3)):
            with self.subTest(command=" ".join(more)):
                result = world.local(*more)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                self.assertNotIn("refused", result.stdout)
                self.assertEqual(world.state(), before)
        calls = world.calls(world.docker_log)
        self.assertTrue(calls)
        for call in calls:
            if call["files"]:
                self.assertNotIn(NOTE, call["files"])
                self.assertNotEqual(call["rules"], RULES_CHANGE)
        self.assertEqual(world.copies(), [])


class Stale(Temp):
    def test_a_copy_of_a_program_that_no_longer_lives_is_removed(self):
        """work-item-292, check 8."""
        world = self.world
        ended = subprocess.Popen(["true"])
        ended.wait()
        living = subprocess.Popen(["sleep", "120"])
        self.addCleanup(living.wait)
        self.addCleanup(living.kill)
        folder = (world.folder / cl.COPIES_DIR).resolve()
        dead_copy = folder / f"20261216T000000000000Z-{ended.pid}"
        live_copy = folder / f"20261216T000001000000Z-{living.pid}"
        for path in (dead_copy, live_copy):
            (path / ".git").mkdir(parents=True)
            (path / "app.py").write_text("print('left')\n")
            (path / "app.py").chmod(0o444)
        result = world.local("--issue", "7")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        lines = [line for line in result.stdout.splitlines() if str(dead_copy) in line]
        self.assertEqual(lines, [f"copy: {dead_copy}: its program {ended.pid} no longer lives: removed"])
        made = self.made(result.stdout)
        self.assertEqual(len(made), 1)
        self.assertLess(result.stdout.index(lines[0]), result.stdout.index(f"copy: {made[0][0]}: made in"))
        self.assertFalse(dead_copy.exists())
        self.assertTrue(live_copy.is_dir())
        self.assertNotIn(str(live_copy), result.stdout)
        self.assertEqual(world.copies(), [live_copy])


def quiet(function, *args) -> None:
    with contextlib.redirect_stdout(io.StringIO()):
        function(*args)


class Copy(Temp):
    def test_a_copy_is_a_whole_repo_of_its_own(self):
        """work-item-292, check 9."""
        world = self.world
        # A second clone that borrows the objects of the first one: the copy gets them into a pack of its own.
        shared = self.base / "shared"
        subprocess.run(["git", "clone", "-q", "--shared", str(world.clone), str(shared)], check=True)
        subprocess.run(["git", "-C", str(shared), "remote", "set-url", "origin", str(world.origin)], check=True)
        self.assertTrue((shared / ".git" / "objects" / "info" / "alternates").exists())
        for name, clone in (("clone", world.clone), ("shared", shared)):
            with self.subTest(clone=name):
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    copy, seconds = cl.make_copy(world.folder, clone)
                self.addCleanup(quiet, cl.remove_copy, world.folder, copy)
                self.assertIn(f"copy: {copy}: made in {seconds} seconds", out.getvalue())
                self.assertTrue((copy / ".git").is_dir())
                self.assertFalse((copy / ".git").is_symlink())
                self.assertFalse((copy / ".git" / "objects" / "info" / "alternates").exists())
                url = world.git("remote", "get-url", "origin", cwd=copy).strip()
                self.assertEqual(url, world.git("remote", "get-url", "origin").strip())
                for key in ("user.name", "user.email"):
                    given = subprocess.run(["git", "config", key], cwd=clone, capture_output=True, text=True).stdout
                    got = subprocess.run(["git", "config", key], cwd=copy, capture_output=True, text=True).stdout
                    self.assertEqual(got, given, key)
                if name == "clone":
                    self.assertEqual(world.git("config", "user.name", cwd=copy).strip(), "bob")
                self.assertEqual(world.git("rev-parse", "HEAD", cwd=copy), world.git("rev-parse", "HEAD"))
        moved = self.base / "moved"
        world.clone.rename(moved)
        shared.rename(self.base / "shared-moved")
        for copy in world.copies():
            for args in (["status", "--porcelain"], ["log", "--oneline"], ["fsck", "--connectivity-only"]):
                result = subprocess.run(["git", *args], cwd=copy, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, f"{copy}: {args}: {result.stderr}")
                if args[0] == "status":
                    self.assertEqual(result.stdout, "")


class Isolation(Temp):
    def test_the_agent_reaches_its_copy_and_no_record(self):
        """work-item-292, check 10."""
        world = self.world
        result = world.local("--issue", "7")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        review = world.local("--issue", "7", "--review")
        self.assertEqual(review.returncode, 0, review.stdout + review.stderr)
        copies = [path for path, _ in self.made(result.stdout + review.stdout)]
        folder = str(world.folder.resolve())
        runs = [call["args"] for call in world.calls(world.docker_log) if call["args"][:1] == ["run"]]
        self.assertTrue(runs)
        for args in runs:
            mounts = [args[i + 1] for i, a in enumerate(args) if a == "--mount"]
            sources = [dict(p.split("=", 1) for p in m.split(",") if "=" in p)["source"] for m in mounts]
            workspace = [m for m in mounts if ",target=/workspace," in m + ","]
            self.assertEqual(len(workspace), 1)
            copy = workspace[0].split(",")[1].split("=", 1)[1]
            self.assertIn(copy, copies)
            git_mounts = [m for m in mounts if ",target=/workspace/.git" in m]
            if "/review" not in " ".join(mounts):
                self.assertEqual(git_mounts, [f"type=bind,source={copy}/.git,target=/workspace/.git,readonly"])
            else:
                self.assertTrue(workspace[0].endswith(",readonly"))
            inside = [s for s in sources if s == folder or s.startswith(folder + os.sep)]
            self.assertEqual(sorted(set(inside)), sorted({copy, f"{copy}/.git"} & set(inside)))
            self.assertTrue(set(inside) <= {copy, f"{copy}/.git"}, inside)
        # The kind sandbox-runtime: the settings of a step of the agent and of a check, with the copy as the root.
        copy = world.folder.resolve() / cl.COPIES_DIR / "20261216T000000000000Z-1"
        (copy / ".git").mkdir(parents=True)
        start = cl.Start(world.contract, copy, 7)
        start.isolation = ccont.Isolation(ccont.KIND_SANDBOX, ccont.RUNTIME, ("api.anthropic.com",), (), "App")
        start.image, start.hosts, start.tokens = "", ["api.anthropic.com"], []
        closed = [world.folder.resolve() / name for name in ("records", "reviews", "evidence", "queue.json",
                                                             "charter.toml")]
        with mock.patch.object(ccont, "claude_folders", return_value=[]), mock.patch.object(ccont, "check_user"):
            for args in (["-p", "brief"], [cl.CHECK_ARG, "true"]):
                with self.subTest(step=args[0]):
                    with cl.isolated(start, args, []) as launch:
                        files = launch.settings["filesystem"]
                    self.assertIn(folder, files["denyRead"])
                    self.assertIn(str(copy), files["allowRead"])
                    self.assertIn(str(copy), files["allowWrite"])
                    self.assertIn(str(copy / ".git"), files["denyWrite"])
                    self.assertEqual(launch.cwd, copy)
                    opened = [Path(p) for p in files["allowRead"] + files["allowWrite"]]
                    for path in closed:
                        self.assertFalse([p for p in opened if p == path or p in path.parents], path)
                    steps = [p for p in opened if p.parent == world.folder.resolve() / ccont.STEPS_DIR]
                    self.assertTrue(all(p.parent.parent == world.folder.resolve() for p in steps))


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-292, check 11."""
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 5, 10))
        contract = (ROOT / "docs" / "contract.md").read_text()
        rows = [line for line in contract.splitlines() if line.startswith("| `lines.on` |")]
        self.assertEqual(len(rows), 1)
        self.assertIn("| flag |", rows[0])
        self.assertIn("version 0.5.10", rows[0])
        for title in ("The setup of a local run with the sandbox runtime", "The list of a local run"):
            with self.subTest(section=title):
                start = contract.index(f"\n### {title}\n")
                end = contract.index("\n### ", start + 1)
                text = " ".join(contract[start:end].split())
                self.assertIn("`[lines] on = true`", text)
                self.assertIn("`copies/`", text)
                self.assertIn("removes", text)
                self.assertIn("program that made it", text)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        group_b = decisions[decisions.index("## B. Model"):decisions.index("## C. Control")]
        rows = [line for line in group_b.splitlines() if "`lines.on`" in line and "`copies/`" in line]
        self.assertEqual(len(rows), 1)
        help_text = subprocess.run([str(BIN / "charter-local"), "--help"], capture_output=True, text=True).stdout
        self.assertIn("lines.on", " ".join(help_text.split()))
        self.assertIn("copies/", help_text)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("a copy of the repo that the program makes and removes", product)


if __name__ == "__main__":
    unittest.main()
