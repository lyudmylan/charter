"""Tests of the kept work of a local run: with the flag `lines.on` of the contract of a person, before the program
removes a copy, it saves each local branch of the copy whose commit no ref of `refs/remotes/origin/` holds into one
bundle of git, `kept/<name of the copy>.bundle` of the folder of the person, with one line for each branch that names
the issue, the branch, the file, and the `git fetch` command that brings it into a clone; a list names the file in its
summary and in `queue.json`; a copy whose work could not be saved stays; a copy shares no file with the clone; and the
removal changes no mode outside the copy. The world of `tests/test_copies_of_a_local_run.py` (a clone with a bare
origin, a fake `gh`, and a fake `docker`) runs the commands alone; the list of `tests/test_lines_of_a_local_run.py`
runs with a fake step that commits on `run/<N>` in its copy and pushes it when a case says so. No container starts and
no network is used. Intent: work-item-301. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import contextlib
import io
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_container as ccont  # noqa: E402
import charter_local as cl  # noqa: E402
import test_copies_of_a_local_run as tc  # noqa: E402
import test_lines_of_a_local_run as tl  # noqa: E402

VERSION = (0, 5, 14)
KEPT_LINE = re.compile(r"^kept: (?:#(\d+): )?(\S+): (\S+): git fetch (\S+) (\S+)$", re.MULTILINE)
FAILED_RUN = {"lines": ["outcome: failed check", "reason: the check failed"], "code": 1, "commit": True}

# The fake step of a list: it records each call with its `--root`; a run commits on `run/<N>` in its root, as the
# program does after the agent, and pushes it, as a published run does; a case of the plan changes that.
FAKE_STEP = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
args = sys.argv[1:]
number = int(args[args.index("--issue") + 1])
root = args[args.index("--root") + 1]
step = "answer" if "--answer" in args else "verdict" if "--verdict" in args else "run"
with open(os.environ["FAKE_STEP_LOG"], "a") as log:
    log.write(json.dumps({"issue": number, "step": step, "root": root, "copy": os.environ.get("CHARTER_LOCAL_COPY"),
                          "label": os.environ.get("CHARTER_LOCAL_QUEUE")}) + "\n")
default = {"run": {"lines": ["outcome: published"], "commit": True, "push": True},
           "answer": {"lines": ["decision: closed"]}, "verdict": {"lines": ["ready", "merge: merged at abc"]}}[step]
case = json.loads(open(os.environ["FAKE_PLAN"]).read()).get(f"{number}:{step}", default)

def git(*more):
    done = subprocess.run(["git", "-C", root, *more], capture_output=True, text=True)
    if done.returncode != 0:
        print(f"fake step: git {more[0]} failed: {done.stderr.strip()}", flush=True)
        sys.exit(9)
    return done.stdout.strip()

if case.get("commit"):
    git("checkout", "-q", "-b", f"run/{number}")
    with open(os.path.join(root, f"work-{number}.txt"), "w") as out:
        out.write(f"the work of the agent on {number}\n")
    git("add", "--all")
    git("commit", "-q", "-m", f"The work of {number}")
    with open(os.path.join(os.environ["FAKE_MARKS"], f"commit-{number}"), "w") as out:
        out.write(git("rev-parse", "HEAD"))
    if case.get("push"):
        # The origin keeps the branch of an earlier subtest; the push replaces it.
        git("push", "-q", "--force", "origin", f"run/{number}")
    git("checkout", "-q", "main")
for line in case.get("lines", []):
    print(line, flush=True)
sys.exit(case.get("code", 0))
'''


def git(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)


def heads(bundle: Path) -> dict[str, str]:
    """The branches of a bundle of git and their commits, read by plain git."""
    out = git("bundle", "list-heads", str(bundle), cwd=bundle.parent).stdout
    return {ref: commit for commit, ref in (line.split(" ", 1) for line in out.splitlines())}


def fetched(test: unittest.TestCase, origin: Path, base: Path, command: str, branch: str) -> str:
    """The printed command, run in a new clone of the bare origin with no network: the commit of the branch."""
    clone = base / "new-clone"
    shutil.rmtree(clone, ignore_errors=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True)
    words = shlex.split(command)
    test.assertEqual(words[:2], ["git", "fetch"])
    result = subprocess.run(words, cwd=clone, capture_output=True, text=True,
                            env={**os.environ, "GIT_ALLOW_PROTOCOL": "file"})
    test.assertEqual(result.returncode, 0, result.stderr)
    return git("rev-parse", f"refs/heads/{branch}", cwd=clone).stdout.strip()


class Kept(tc.Temp):
    def test_the_branch_of_a_failed_run_is_kept_when_the_copy_goes(self):
        """work-item-301, check 1."""
        world = self.world
        result = world.local("--issue", "9", FAKE_AGENT_CODE="1")
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 1, out)
        self.assertIn("outcome: failed agent", out)
        made = self.made(out)
        self.assertEqual(len(made), 1, out)
        copy = Path(made[0][0])
        kept = world.folder.resolve() / cl.KEPT_DIR
        files = sorted(kept.iterdir())
        self.assertEqual(files, [kept / f"{copy.name}.bundle"])
        lines = KEPT_LINE.findall(out)
        self.assertEqual(lines, [("9", "run/9", str(files[0]), str(files[0]), "run/9:run/9")], out)
        line = next(each for each in out.splitlines() if each.startswith("kept: "))
        self.assertLess(out.index(line), out.index(f"copy: {copy}: removed"))
        self.assertFalse(copy.exists())
        self.assertEqual(world.copies(), [])
        record = json.loads(next((world.folder / "records").glob("*.json")).read_text())
        self.assertTrue(record["commit"])
        self.assertEqual(heads(files[0]), {"refs/heads/run/9": record["commit"]})
        command = "git fetch " + line.split(": git fetch ", 1)[1]
        self.assertEqual(fetched(self, world.origin, self.base, command, "run/9"), record["commit"])
        shown = git("show", f"{record['commit']}:app.py", cwd=self.base / "new-clone").stdout
        self.assertIn("print('hello ", shown, "the branch holds the work of the agent")
        self.assertEqual(world.git("branch", "--list", "run/*"), "", "the clone gets no branch")

    def test_the_branch_of_a_failed_answer_is_kept(self):
        """work-item-301, check 2."""
        world = self.world

        def failed_answer(contract, root, number, skill, by_person=False, word=None):
            # A stand-in of the answer: its copy, a commit of the agent, and the real keep of a failed answer.
            copy = cl.working_root(contract.resolve().parent, root)
            git("checkout", "-q", "--detach", cwd=copy)
            (copy / "app.py").write_text("print('the answer')\n")
            git("commit", "-q", "-a", "-m", "The answer", cwd=copy)
            commit = git("rev-parse", "HEAD", cwd=copy).stdout.strip()
            git("checkout", "-q", "main", cwd=copy)
            cl.keep(types.SimpleNamespace(root=copy, number=number), commit)
            failed_answer.commit = commit
            return 1

        out = io.StringIO()
        with mock.patch.dict(os.environ, world.env(), clear=True), mock.patch.object(cl, "answer", failed_answer), \
                contextlib.redirect_stdout(out):
            code = cl.main(world.args("--issue", "7", "--answer"))
        out = out.getvalue()
        self.assertEqual(code, 1, out)
        found = re.search(r"stay on the local branch (run/7-answer-\S+)$", out, re.MULTILINE)
        self.assertTrue(found, out)
        branch = found.group(1)
        files = sorted((world.folder / cl.KEPT_DIR).iterdir())
        self.assertEqual(len(files), 1)
        self.assertEqual(heads(files[0]), {f"refs/heads/{branch}": failed_answer.commit})
        self.assertEqual(KEPT_LINE.findall(out), [("7", branch, str(files[0]), str(files[0]), f"{branch}:{branch}")])
        self.assertEqual(world.copies(), [])
        self.assertEqual(cl.MADE, [])

    def test_a_copy_with_no_unsaved_branch_writes_no_file(self):
        """work-item-301, check 3."""
        world = self.world
        result = world.local("--issue", "7")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("outcome: published", result.stdout)
        self.assertIn("refs/heads/run/7", world.git("for-each-ref", "refs/heads", cwd=world.origin))
        self.assertNotIn("kept: ", result.stdout)
        self.assertIn(": removed", result.stdout)
        self.assertFalse((world.folder / cl.KEPT_DIR).exists())
        self.assertEqual(world.copies(), [])
        # A list whose issues are each merged, with one line and with two: each run pushed its branch.
        listed = ListTemp()
        listed.setUp()
        self.addCleanup(listed.doCleanups)
        for count in ("1", "2"):
            with self.subTest(lines=count):
                listed.reset()
                code, out = listed.queue(10, 11, more=("--lines", count))
                self.assertEqual(code, 0, out + listed.logs())
                self.assertEqual(tl.summary_lines(out)[-3:], ["#10: merged", "#11: merged", f"queue: {listed.state}"])
                self.assertTrue(listed.mark("commit-10").exists() and listed.mark("commit-11").exists())
                self.assertNotIn("kept: ", out)
                self.assertFalse(listed.kept().exists())
                self.assertFalse([each for each in listed.data()["issues"] if "kept" in each])
                self.assertEqual(listed.copies(), [])


class ListTemp(tl.Temp):
    """The list of `tests/test_lines_of_a_local_run.py` with the fake step of this file."""

    def setUp(self):
        super().setUp()
        (self.fake / "step").write_text(FAKE_STEP)
        (self.fake / "step").chmod(0o755)
        subprocess.run(["git", "push", "-q", "origin", "main"], cwd=self.clone, capture_output=True, check=True)

    def logs(self) -> str:
        """The files of the output of the steps, for the message of a failed check."""
        folder = self.folder / cl.OUTPUTS_DIR
        return "".join(f"\n== {p.name}\n{p.read_text()}" for p in sorted(folder.iterdir())) if folder.is_dir() else ""

    def kept(self) -> Path:
        return self.folder.resolve() / cl.KEPT_DIR

    def reset(self) -> None:
        super().reset()
        shutil.rmtree(self.kept(), ignore_errors=True)


class List(ListTemp):
    def test_the_summary_and_the_state_name_the_kept_file(self):
        """work-item-301, check 4."""
        for count in ("1", "2"):
            with self.subTest(lines=count):
                self.reset()
                self.set_plan({"11:run": FAILED_RUN})
                code, out = self.queue(10, 11, more=("--lines", count))
                self.assertEqual(code, 3, out)
                files = sorted(self.kept().iterdir())
                self.assertEqual(len(files), 1, out)
                commit = self.mark("commit-11").read_text()
                self.assertEqual(heads(files[0]), {"refs/heads/run/11": commit})
                self.assertEqual(KEPT_LINE.findall(out), [("11", "run/11", str(files[0]), str(files[0]),
                                                          "run/11:run/11")])
                self.assertEqual(tl.summary_lines(out)[-3:], [
                    "#10: merged", f"#11: waits for a person: run: reason: the check failed; kept: {files[0]}",
                    f"queue: {self.state}"])
                issues = {each["number"]: each for each in self.data()["issues"]}
                self.assertEqual(issues[11]["kept"], str(files[0]))
                self.assertNotIn("kept", issues[10])
                self.assertEqual(self.copies(), [])
                self.assertFalse((self.folder / cl.COPIES_DIR).exists())
                # The file is named by the copy of the line that held the issue.
                roots = {c["issue"]: c["root"] for c in self.records(self.step_log)}
                self.assertEqual(files[0].name, Path(roots[11]).name + ".bundle")
        # The continue of the finished list reads the field and names the file again.
        code, out = self.queue(10, 11)
        self.assertEqual(code, 3, out)
        self.assertIn(f"#11: waits for a person: run: reason: the check failed; kept: {files[0]}", out.splitlines())
        self.assertEqual({each["number"]: each.get("kept") for each in self.data()["issues"]}, {10: None, 11: str(files[0])})


def dead_pid() -> int:
    ended = subprocess.Popen(["true"])
    ended.wait()
    return ended.pid


def copy_with_work(world: tc.World, name: str, branch: str) -> tuple[Path, str]:
    """A copy as the program makes it, with a commit on a local branch that origin does not hold."""
    path = (world.folder / cl.COPIES_DIR).resolve() / name
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "clone", "-q", "--local", "--no-hardlinks", str(world.clone), str(path)], check=True,
                   capture_output=True)
    git("checkout", "-q", "-b", branch, cwd=path)
    (path / "app.py").write_text("print('left work')\n")
    done = git("-c", "user.name=bob", "-c", "user.email=bob@example.invalid", "commit", "-q", "-a", "-m", "Left work",
               cwd=path)
    assert done.returncode == 0, done.stderr
    commit = git("rev-parse", "HEAD", cwd=path).stdout.strip()
    git("checkout", "-q", "main", cwd=path)
    return path, commit


class Stale(tc.Temp):
    def test_a_stale_copy_is_saved_before_it_goes(self):
        """work-item-301, check 5."""
        world = self.world
        pid = dead_pid()
        path, commit = copy_with_work(world, f"20261217T000000000000Z-{pid}", "run/12")
        result = world.local("--issue", "7")
        out = result.stdout
        self.assertEqual(result.returncode, 0, out + result.stderr)
        file = world.folder.resolve() / cl.KEPT_DIR / f"{path.name}.bundle"
        self.assertEqual(KEPT_LINE.findall(out), [("12", "run/12", str(file), str(file), "run/12:run/12")], out)
        stale = f"copy: {path}: its program {pid} no longer lives: removed"
        self.assertIn(stale, out.splitlines())
        self.assertLess(out.index("kept: #12: run/12"), out.index(stale))
        self.assertFalse(path.exists())
        self.assertEqual(heads(file), {"refs/heads/run/12": commit})
        self.assertEqual(sorted((world.folder / cl.KEPT_DIR).iterdir()), [file], "the run of #7 was pushed")
        self.assertEqual(world.copies(), [])


class Quoted(tc.Temp):
    def test_the_command_of_a_branch_with_signs_of_the_shell_is_quoted(self):
        """work-item-301, check 1: the printed command is one git command for any name of a branch."""
        branch = "a;b$(c)"
        path, commit = copy_with_work(self.world, f"20261217T000000000000Z-{dead_pid()}", branch)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            saved = cl.save_copy(self.world.folder, path)
        file = self.world.folder.resolve() / cl.KEPT_DIR / f"{path.name}.bundle"
        self.assertEqual(saved, [(None, branch, file)])
        lines = [line for line in out.getvalue().splitlines() if line.startswith("kept: ")]
        self.assertEqual(len(lines), 1, out.getvalue())
        tail = lines[0].split(": git fetch ", 1)[1]
        shown = subprocess.run(["sh", "-c", "printf '%s\\n' " + tail], capture_output=True, text=True)
        self.assertEqual(shown.returncode, 0, shown.stderr)
        self.assertEqual(shown.stdout.splitlines(), [str(file), f"{branch}:{branch}"])
        self.assertEqual(heads(file), {f"refs/heads/{branch}": commit})


class Failed(tc.Temp):
    def test_a_copy_whose_work_could_not_be_saved_stays(self):
        """work-item-301, check 6."""
        world = self.world
        kept = world.folder.resolve() / cl.KEPT_DIR
        kept.write_text("a file where the folder would be\n")
        result = world.local("--issue", "9", FAKE_AGENT_CODE="1")
        out = result.stdout
        self.assertEqual(result.returncode, 1, out + result.stderr)
        self.assertIn("outcome: failed agent", out)
        copy = Path(self.made(out)[0][0])
        lines = [line for line in out.splitlines() if line.startswith(f"copy: {copy}: ")]
        self.assertEqual(len(lines), 2, out)
        self.assertTrue(lines[1].startswith(f"copy: {copy}: its work could not be saved, the copy stays: "), lines)
        self.assertNotIn("kept: ", out)
        self.assertNotIn(f"copy: {copy}: removed", out)
        self.assertEqual(world.copies(), [copy])
        self.assertIn("run/9", world.git("branch", "--list", "run/9", cwd=copy))
        # A fake git whose bundle fails: the copy still stays, and the exit code is the one of the work.
        kept.unlink()
        real = shutil.which("git")
        (world.fake / "git").write_text(f'#!/bin/sh\nfor a in "$@"; do [ "$a" = bundle ] && exit 7; done\n'
                                        f'exec {real} "$@"\n')
        (world.fake / "git").chmod(0o755)
        again = world.local("--issue", "7")
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertIn(f"copy: {copy}: its work could not be saved, the copy stays: ", again.stdout)
        self.assertIn(copy, world.copies())
        self.assertNotIn("kept: ", again.stdout)
        # A later command with a working save saves the copy as a stale copy and removes it.
        (world.fake / "git").unlink()
        later = world.local("--issue", "8")
        self.assertEqual(later.returncode, 0, later.stdout + later.stderr)
        file = kept / f"{copy.name}.bundle"
        self.assertIn(f"kept: #9: run/9: {file}: git fetch {file} run/9:run/9", later.stdout.splitlines())
        self.assertIn(f"copy: {copy}: its program", later.stdout)
        self.assertEqual(list(heads(file)), ["refs/heads/run/9"])
        self.assertEqual(world.copies(), [])


class Isolation(tl.Temp):
    def test_the_agent_reaches_no_kept_file(self):
        """work-item-301, check 7."""
        folder = self.folder.resolve()
        kept = folder / cl.KEPT_DIR
        copy = folder / cl.COPIES_DIR / "20261217T000000000000Z-1"
        (copy / ".git").mkdir(parents=True)
        kept.mkdir()
        (kept / "20261217T000000000000Z-2.bundle").write_text("a bundle\n")
        review = self.dir / "review"
        review.mkdir()

        def inside(path: str) -> bool:
            found = Path(path)
            return found == kept or kept in found.parents or found in kept.parents

        start = cl.Start(self.contract, copy, 7)
        start.isolation = ccont.Isolation(ccont.KIND_SANDBOX, ccont.RUNTIME, ("api.anthropic.com",), (), "App")
        start.image, start.hosts, start.tokens = "", ["api.anthropic.com"], []
        cases = ((["-p", "brief"], None), ([cl.CHECK_ARG, "true"], None), (["-p", "brief"], review))
        with mock.patch.object(ccont, "claude_folders", return_value=[]), mock.patch.object(ccont, "check_user"):
            for args, folder_of_review in cases:
                with self.subTest(kind="sandbox-runtime", step=args[0], review=folder_of_review is not None):
                    with cl.isolated(start, args, [], folder_of_review) as launch:
                        files = launch.settings["filesystem"]
                    self.assertIn(str(folder), files["denyRead"])
                    opened = files["allowRead"] + files["allowWrite"]
                    self.assertFalse([p for p in opened if inside(p)], opened)
        start.isolation = ccont.Isolation(ccont.KIND_CONTAINER, "docker", ("api.anthropic.com",), (), "App")
        start.image = "charter-run-app"
        for args, folder_of_review in cases:
            with self.subTest(kind="container", step=args[0], review=folder_of_review is not None):
                with cl.isolated(start, args, [], folder_of_review) as launch:
                    command = launch.command
                mounts = [command[i + 1] for i, a in enumerate(command) if a == "--mount"]
                self.assertTrue(mounts)
                sources = [dict(p.split("=", 1) for p in m.split(",") if "=" in p)["source"] for m in mounts]
                self.assertFalse([s for s in sources if inside(s)], sources)
                self.assertFalse([s for s in sources if s == str(folder)], sources)
        self.assertEqual(kept.parent, folder)
        self.assertNotEqual(kept.parent, copy.parent)


class Copy(tc.Temp):
    def test_a_copy_shares_no_file_with_the_clone(self):
        """work-item-301, check 8."""
        world = self.world
        (world.clone / "more.txt").write_text("more\n")
        world.git("add", "more.txt")
        world.git("commit", "-q", "-m", "more")
        world.git("gc", "-q")
        (world.clone / "loose.txt").write_text("loose\n")
        world.git("add", "loose.txt")
        world.git("commit", "-q", "-m", "loose")
        clone_files = {(p.lstat().st_dev, p.lstat().st_ino) for p in world.clone.rglob("*") if p.is_file()}
        with contextlib.redirect_stdout(io.StringIO()) as out:
            copy, seconds = cl.make_copy(world.folder, world.clone)
        self.addCleanup(tc.quiet, cl.remove_copy, world.folder, copy)
        self.assertIn(f"copy: {copy}: made in {seconds} seconds", out.getvalue())
        objects = [p for p in (copy / ".git" / "objects").rglob("*") if p.is_file() and not p.is_symlink()]
        self.assertTrue([p for p in objects if p.suffix == ".pack"], "the packed objects are in the copy")
        self.assertTrue([p for p in objects if p.parent.name != "pack" and len(p.parent.name) == 2])
        for path in objects:
            info = path.lstat()
            self.assertEqual(info.st_nlink, 1, path)
            self.assertNotIn((info.st_dev, info.st_ino), clone_files, path)
        self.assertFalse((copy / ".git" / "objects" / "info" / "alternates").exists())
        self.assertEqual(world.git("rev-parse", "HEAD", cwd=copy), world.git("rev-parse", "HEAD"))


def modes(paths: list[Path]) -> dict[str, int]:
    return {str(p): p.lstat().st_mode for p in paths}


class Removal(unittest.TestCase):
    def test_the_removal_changes_no_permission_outside_the_copy(self):
        """work-item-301, check 9."""
        base = Path(tempfile.mkdtemp()).resolve()
        clone, folder = base / "clone", base / "person"
        parent = folder / cl.COPIES_DIR
        copy = parent / f"20261217T000000000000Z-{os.getpid()}"
        other = parent / "other"

        def open_all():
            for path in [base, *base.rglob("*")]:
                if not path.is_symlink():
                    with contextlib.suppress(OSError):
                        path.chmod(0o700)
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        self.addCleanup(open_all)
        (clone / "inner").mkdir(parents=True)
        target, shared = clone / "target.txt", clone / "inner" / "shared.txt"
        target.write_text("the target\n")
        shared.write_text("a file with a hard link\n")
        (copy / "a" / "b").mkdir(parents=True)
        other.mkdir()
        (copy / "a" / "b" / "file.txt").write_text("in the copy\n")
        (copy / "a" / "b" / "link").symlink_to(target)
        (copy / "a" / "folder-link").symlink_to(clone / "inner")
        with contextlib.suppress(OSError):
            os.link(shared, copy / "a" / "b" / "hard.txt")
        for path in (target, shared, copy / "a" / "b" / "file.txt"):
            path.chmod(0o444)
        for path in (clone / "inner", copy / "a" / "b", copy / "a", copy):
            path.chmod(0o555)
        parent.chmod(0o751)
        watched = [clone, *clone.rglob("*"), parent, other]
        before = modes(watched)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            saved = cl.remove_copy(folder, copy)
        self.assertEqual(saved, [])
        self.assertFalse(copy.exists() or copy.is_symlink(), out.getvalue())
        self.assertIn(f"copy: {copy}: removed", out.getvalue())
        self.assertEqual(modes(watched), before)
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o444)
        self.assertEqual(stat.S_IMODE(parent.stat().st_mode), 0o751)
        self.assertEqual(sorted(parent.iterdir()), [other])
        self.assertFalse((folder / cl.KEPT_DIR).exists())


class Off(unittest.TestCase):
    def test_with_the_flag_off_nothing_is_kept_in_the_folder(self):
        """work-item-301, check 10."""
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        for name, flag in (("absent", ""), ("false", tc.FLAG_OFF)):
            with self.subTest(flag=name):
                world = tc.World(base / name, flag)
                result = world.local("--issue", "9", FAKE_AGENT_CODE="1")
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("outcome: failed agent", result.stdout)
                self.assertEqual(world.git("branch", "--list", "run/9").strip(), "run/9",
                                 "the failed run keeps its branch in the clone, as today")
                self.assertNotIn("kept: ", result.stdout)
                self.assertNotIn("copy: ", result.stdout)
                self.assertFalse((world.folder / cl.KEPT_DIR).exists())
                self.assertFalse((world.folder / cl.COPIES_DIR).exists())


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-301, check 11."""
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        version = tuple(int(part) for part in versions.pop().split("."))
        self.assertGreater(version, (0, 5, 13))
        self.assertGreaterEqual(version, VERSION)
        contract = (ROOT / "docs" / "contract.md").read_text()
        start = contract.index("\n### The list of a local run\n")
        end = contract.index("\n### ", start + 1)
        section = " ".join(contract[start:end].split())
        for part in ("`kept/", "`git fetch <file> <branch>:<branch>`", "A person removes the files of `kept/`",
                     "the program never does", "--no-hardlinks", "(version 0.5.14)"):
            self.assertIn(part, section)
        self.assertNotIn("is in the copy and goes with it", section)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        group_b = decisions[decisions.index("## B. Model"):decisions.index("## C. Control")]
        rows = [line for line in group_b.splitlines() if "`kept/" in line and "--no-hardlinks" in line]
        self.assertEqual(len(rows), 1)
        help_text = " ".join(subprocess.run([str(BIN / "charter-local"), "--help"], capture_output=True,
                                            text=True).stdout.split())
        self.assertIn("kept/", help_text)
        self.assertIn("git fetch", help_text)
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("the work of a run that did not reach the code host stays for a person", product)


if __name__ == "__main__":
    unittest.main()
