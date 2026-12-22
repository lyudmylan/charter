"""Tests of the output of a check of a local run and of the model of its agent: each line of a check shows while the
check runs, with the standard output and the error output in one stream, in the order of the events, in
`charter-local` and in `charter-container checks`; and the agent of a local run starts with `--model` and the value
of `models.developer` of the contract of the person, or with no `--model` when the contract gives none. The stand-ins
`srt` and `claude` are those of the tests of the isolation of a local run, and the fakes `docker` and `gh` those of
the tests of the local run, of the private material before the push, and of the answers. No test starts a real
runtime, a real container tool, `claude`, or the code host. Intent: work-item-273.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import re
import shlex
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_container as ccont  # noqa: E402
import charter_gate as cg  # noqa: E402
import test_isolation_of_a_local_run as ti  # noqa: E402
import test_local_answer as la  # noqa: E402
import test_local_run as lr  # noqa: E402
import test_private_material_before_publish as pm  # noqa: E402
import test_setup_of_a_sandbox_run as tss  # noqa: E402

MODEL = "claude-sonnet-5-5"
REVIEWER_MODEL = "claude-opus-5-5"
WAIT_LIMIT = 60.0          # the seconds that a test waits for a line of a running check
# A check command that writes `one` to its standard output, `two` to its error output, and `three` to its standard
# output, each a write of its own, in that order.
ORDER = "printf 'one\\n'; printf 'two\\n' >&2; printf 'three\\n'\n"
# A check command that writes `started`, waits until the file of its first argument exists (at most about 30 seconds,
# then exit code 9), writes `last` with no line break, and ends with the exit code of its second argument.
WAIT = ('echo started\nn=0\nwhile [ ! -f "$1" ]; do n=$((n+1)); [ "$n" -gt 600 ] && exit 9; sleep 0.05; done\n'
        'printf last\nexit "$2"\n')
# A check command that leaves a `sleep` in the background with the stream as its output, and writes its process id
# into the file of its first argument.
LEFT = 'echo before\nsleep 300 &\necho $! > "$1"\necho after\n'
FAIL = "echo bad\nexit 3\n"
# The fake docker of the local run, with a check that runs its command with sh -c, as the entry script of the image does.
CHECK_DOCKER = lr.FAKE_DOCKER.replace("import json, os, sys", "import json, os, subprocess, sys").replace(
    '    sys.exit(int(os.environ.get("FAKE_CHECK_CODE", "0")))',
    '    sys.exit(subprocess.run(["sh", "-c", args[args.index("--check") + 1]]).returncode)')


def set_quality(contract: Path, commands: list[str]) -> None:
    text = re.sub(r"(?m)^quality = \[.*\]$", lambda _: "quality = " + json.dumps(commands), contract.read_text())
    contract.write_text(text)


def set_models(contract: Path, lines: str) -> None:
    contract.write_text(contract.read_text() + "\n[models]\n" + lines)


def between(lines: list[str], first: str, last: str) -> list[str]:
    return lines[lines.index(first) + 1:lines.index(last)]


def fixture(test: unittest.TestCase, cls: type, name: str) -> unittest.TestCase:
    """A fixture of another test class, set up for this test and cleaned up at its end."""
    other = cls(name)
    other.setUp()
    test.addCleanup(other.doCleanups)
    return other


def flag(args: list[str], name: str) -> str | None:
    return args[args.index(name) + 1] if name in args else None


class Live:
    """A command run with its standard output read line by line while it runs: when the line `trigger` shows, the test
    notes whether the file `go` exists, then makes it."""

    def __init__(self, test: unittest.TestCase, command: list[str], env: dict, trigger: str, go: Path):
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                   stdin=subprocess.DEVNULL, env=env)
        self.lines: list[str] = []
        seen = threading.Event()
        err: list[str] = []

        def read() -> None:
            for line in process.stdout:
                self.lines.append(line.rstrip("\n"))
                if line.rstrip("\n") == trigger:
                    seen.set()

        readers = [threading.Thread(target=read), threading.Thread(target=lambda: err.append(process.stderr.read()))]
        for reader in readers:
            reader.start()
        try:
            self.seen = seen.wait(WAIT_LIMIT)
            self.go_before = go.exists()
            go.write_text("")
            process.wait(timeout=120)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            for reader in readers:
                reader.join()
            process.stdout.close()
            process.stderr.close()
        self.code, self.stdout, self.stderr = process.returncode, "\n".join(self.lines) + "\n", "".join(err)
        test.assertTrue(self.seen, f"the line {trigger!r} did not show while the check ran:\n{self.stdout}{self.stderr}")
        test.assertFalse(self.go_before, "the test made the file only after the line showed")


class SandboxRun(ti.Stand, lr.Temp):
    """A local run with the kind sandbox-runtime, the stand-ins `srt` and `claude`, and the check scripts beside the
    clone."""

    def setUp(self):
        super().setUp()
        self.dir = self.dir.resolve()
        self.clone, self.folder, self.home = self.clone.resolve(), self.folder.resolve(), self.home.resolve()
        self.outside = self.outside.resolve()
        self.stand_ins(self.dir, self.fake)
        self.sandbox(self.contract)
        self.set_claude(files={"app.py": lr.CHANGED})
        set_quality(self.contract, ["true"])
        self.go = self.outside / "go"
        for name, text in (("order.sh", ORDER), ("wait.sh", WAIT), ("left.sh", LEFT), ("fail.sh", FAIL)):
            (self.outside / name).write_text(text)
        self.order = f"sh {self.outside / 'order.sh'}"
        self.left_pid = self.outside / "left.pid"

    def wait_command(self, code: int) -> str:
        return f"sh {self.outside / 'wait.sh'} {self.go} {code}"

    def checks_command(self) -> list[str]:
        return [str(BIN / "charter-container"), "--contract", str(self.contract), "--root", str(self.clone), "checks"]

    def local_command(self) -> list[str]:
        return [str(BIN / "charter-local"), "--contract", str(self.contract), "--root", str(self.clone), "--issue", "7"]


# ---------------------------------------------------------------------------
# Checks 1 to 4: the output of a check
# ---------------------------------------------------------------------------


class Checks(SandboxRun):
    def test_the_output_of_a_check_is_one_stream_in_the_order_of_the_events(self):
        """work-item-273, check 1: the kind sandbox-runtime, then the kind container with the fake docker."""
        set_quality(self.contract, [self.order])
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        lines = result.stdout.splitlines()
        start = lines.index(f"local run: check: {self.order}")
        self.assertEqual(lines[start + 1:start + 4], ["one", "two", "three"], result.stdout)
        for word in ("one", "two", "three"):
            self.assertNotIn(word, result.stderr.split())
        # The kind container: the fake docker runs the command of `--check` with sh -c.
        container = fixture(self, lr.Run, "test_a_ready_issue_ends_as_a_change_request")
        (container.fake / "docker").write_text(CHECK_DOCKER)
        command = f"sh {self.outside / 'order.sh'}"
        set_quality(container.contract, [command])
        result = container.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len([call for call in container.calls(container.docker_log) if "--check" in call]), 1)
        lines = result.stdout.splitlines()
        start = lines.index(f"local run: check: {command}")
        self.assertEqual(lines[start + 1:start + 4], ["one", "two", "three"], result.stdout)
        for word in ("one", "two", "three"):
            self.assertNotIn(word, result.stderr.split())

    def test_each_line_of_a_check_shows_while_the_check_runs(self):
        """work-item-273, check 2: the line `started` shows before the test makes the file; the exit code 3 gives the
        outcome and the reason of today, and the last line with no line break is printed."""
        command = self.wait_command(3)
        set_quality(self.contract, [command])
        run = Live(self, self.local_command(), self.env(), "started", self.go)
        self.assertEqual(run.code, 1, run.stdout + run.stderr)
        lines = run.lines
        start = lines.index(f"local run: check: {command}")
        self.assertEqual(lines[start + 1:start + 3], ["started", "last"], run.stdout)
        self.assertIn("outcome: failed check", lines)
        self.assertIn(f"reason: the check command failed with the exit code 3: {command}", lines)
        record = self.records()[0]
        self.assertEqual((record["outcome"], record["reason"]),
                         ("failed check", f"the check command failed with the exit code 3: {command}"))
        self.assertFalse((self.folder / "steps").exists())
        self.git("checkout", "-q", "main")
        # A check that passes: the run goes on to its end.
        self.git("branch", "-D", "run/7")
        self.go.unlink()
        command = self.wait_command(0)
        set_quality(self.contract, [command])
        run = Live(self, self.local_command(), self.env(), "started", self.go)
        self.assertEqual(run.code, 0, run.stdout + run.stderr)
        self.assertIn("outcome: published", run.lines)
        self.assert_back()

    def test_the_command_of_the_checks_prints_each_line_while_it_runs(self):
        """work-item-273, check 3."""
        wait, fail = self.wait_command(0), f"sh {self.outside / 'fail.sh'}"
        set_quality(self.contract, [self.order, wait, fail])
        run = Live(self, self.checks_command(), self.env(), "started", self.go)
        self.assertEqual(run.code, 3, run.stdout + run.stderr)
        lines = run.lines
        self.assertEqual(between(lines, f"check: {self.order}", f"check: {self.order}: pass"), ["one", "two", "three"])
        self.assertEqual(between(lines, f"check: {wait}", f"check: {wait}: pass"), ["started", "last"])
        self.assertEqual(between(lines, f"check: {fail}", f"check: {fail}: fail (exit code 3)"), ["bad"])
        self.assertEqual(run.stderr, "")
        # --print as today: the line of each check and its launch, and nothing runs.
        self.srt_log.unlink(missing_ok=True)
        printed = self.command("charter-container", "--contract", str(self.contract), "--root", str(self.clone),
                               "checks", "--print")
        self.assertEqual(printed.returncode, 0, printed.stdout + printed.stderr)
        self.assertIn(f"check: {self.order}\nsrt\n", printed.stdout)
        self.assertFalse(self.srt_log.exists())

    def test_a_process_left_by_a_check_holds_no_stream_open(self):
        """work-item-273, check 4: in charter-local and in charter-container checks."""
        command = f"sh {self.outside / 'left.sh'} {self.left_pid}"
        set_quality(self.contract, [command])
        for name, args in (("charter-local", self.local_command()), ("charter-container", self.checks_command())):
            with self.subTest(command=name):
                self.left_pid.unlink(missing_ok=True)
                began = time.monotonic()
                result = subprocess.run(args, capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL,
                                        env=self.env(), timeout=120)
                self.assertLess(time.monotonic() - began, 100, "the left process held the stream open")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                lines = result.stdout.splitlines()
                first = f"local run: check: {command}" if name == "charter-local" else f"check: {command}"
                start = lines.index(first)
                self.assertEqual(lines[start + 1:start + 3], ["before", "after"], result.stdout)
                self.assert_ended([int(self.left_pid.read_text())])
                self.assertFalse((self.folder / "steps").exists())
        self.assertEqual(self.records()[0]["outcome"], "published")

    def test_run_streamed_returns_the_whole_output(self):
        """work-item-273, check 2: the function keeps the whole output of the step for the decision."""
        out = _Collect()
        result = ccont.run_streamed(ccont.Launch(["sh", "-c", "printf 'a\\n'; printf 'b\\n' >&2; printf c; exit 5"]),
                                    out)
        self.assertEqual((result.returncode, result.stdout), (5, "a\nb\nc"))
        self.assertEqual(out.parts, ["a\n", "b\n", "c"])
        self.assertTrue(out.flushed)

    def test_a_failed_write_keeps_the_stream_drained(self):
        """work-item-273, check 2: a closed output of the program stops the showing of the lines, not the reading of
        the stream, so a step that writes more than a pipe holds still ends, with its whole output."""
        class Closed:
            def write(self, text: str) -> None:
                raise BrokenPipeError

            def flush(self) -> None:
                pass

        command = "i=0; while [ $i -lt 20000 ]; do echo line-$i; i=$((i+1)); done; exit 4"
        result = ccont.run_streamed(ccont.Launch(["sh", "-c", command]), Closed())
        self.assertEqual(result.returncode, 4)
        self.assertEqual(len(result.stdout.splitlines()), 20000)


class _Collect:
    def __init__(self):
        self.parts: list[str] = []
        self.flushed = False

    def write(self, text: str) -> None:
        self.parts.append(text)
        self.flushed = False

    def flush(self) -> None:
        self.flushed = True


# ---------------------------------------------------------------------------
# Checks 5 and 6: the model of the agent
# ---------------------------------------------------------------------------


class Model(SandboxRun):
    def test_the_agent_runs_on_the_model_of_the_contract(self):
        """work-item-273, check 5."""
        # The kind sandbox-runtime: the stand-in claude gets the model; the steps of the checks get no --model.
        set_models(self.contract, f'developer = "{MODEL}"\n')
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        agents = ti.entries(self.claude_log)
        self.assertEqual(len(agents), 1)
        self.assertEqual(flag(agents[0]["args"], "--model"), MODEL)
        self.assertEqual(agents[0]["args"].count("--model"), 1)
        self.assertTrue(self.checks())
        for entry in self.checks():
            self.assertNotIn("--model", ti.inner(entry))
        self.assertEqual(self.records()[0]["model"], MODEL)
        # The kind container: the fake docker gets the model for the agent, not for a check.
        container = fixture(self, lr.Run, "test_a_ready_issue_ends_as_a_change_request")
        set_models(container.contract, f'developer = "{MODEL}"\n')
        result = container.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        agents = container.agent_calls()
        self.assertEqual(len(agents), 1)
        tail = agents[0][agents[0].index("charter-run-app") + 1:]
        self.assertEqual([tail[0], *tail[2:]], ["-p", "--model", MODEL, "--output-format", "stream-json",
                                                "--verbose", "--dangerously-skip-permissions"])
        checks = [call for call in container.calls(container.docker_log) if "--check" in call]
        self.assertTrue(checks)
        for call in checks:
            self.assertNotIn("--model", call)
        self.assertEqual(container.records()[0]["model"], MODEL)
        # The turn of a correction of private material gets the same model.
        private = fixture(self, pm.Local, "test_the_agent_corrects_a_hit_before_the_push")
        set_models(private.contract, f'developer = "{MODEL}"\n')
        result = private.turns({"app.py": f"print('hello')\nowner = '{pm.MAIL}'\n"},
                               {"app.py": "print('hello')\nowner = 'the team'\n"})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("local run: the agent corrects the hits of private material: 1", result.stdout)
        agents = private.agent_calls()
        self.assertEqual(len(agents), 2)
        self.assertEqual([flag(args, "--model") for args in agents], [MODEL, MODEL])
        self.assertEqual(private.records()[0]["model"], MODEL)
        # The agent of an answer gets the same model, and its record names it; the reviewer keeps its own.
        answer = fixture(self, la.Container, "test_the_answer_runs_in_a_fresh_container_with_the_report_as_data")
        set_models(answer.contract, f'developer = "{MODEL}"\n')
        result = answer.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=la.CORRECTED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        developers = answer.containers("developer")
        self.assertEqual(len(developers), 1)
        self.assertEqual(flag(developers[0], "--model"), MODEL)
        for call in answer.containers("check"):
            self.assertNotIn("--model", call)
        records = answer.records()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["model"], MODEL)

    def test_no_model_in_the_contract_starts_the_agent_as_today(self):
        """work-item-273, check 6."""
        # The one function of the value of the contract: None with no value; the default of Charter only in model_of.
        self.assertIsNone(cg.model_given({}, "developer"))
        self.assertEqual(cg.model_given({"models.developer": MODEL}, "developer"), MODEL)
        self.assertEqual(cg.model_of({}, "developer"), "claude-opus-5-5")
        # The kind sandbox-runtime: no --model.
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        agents = ti.entries(self.claude_log)
        self.assertEqual(len(agents), 1)
        self.assertNotIn("--model", agents[0]["args"])
        self.assertEqual(self.records()[0]["model"], None)
        # The kind container: the arguments of today, and the record holds null.
        container = fixture(self, lr.Run, "test_a_ready_issue_ends_as_a_change_request")
        self.assertNotIn("[models]", container.contract.read_text())
        result = container.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        tail = container.agent_calls()[0]
        tail = tail[tail.index("charter-run-app") + 1:]
        self.assertEqual([tail[0], *tail[2:]], ["-p", "--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions"])
        record = container.records()[0]
        self.assertIn("model", record)
        self.assertIsNone(record["model"])
        # With models.code_reviewer only: the agent of an answer gets no --model, and the reviewer keeps its model.
        answer = fixture(self, la.Container, "test_the_answer_runs_in_a_fresh_container_with_the_report_as_data")
        set_models(answer.contract, f'code_reviewer = "{REVIEWER_MODEL}"\n')
        result = answer.answer(FAKE_SEVERITIES='["medium", "none"]', FAKE_ANSWERS=la.CORRECTED)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        developers = answer.containers("developer")
        self.assertEqual(len(developers), 1)
        tail = developers[0][developers[0].index("charter-run-app") + 1:]
        self.assertEqual([tail[0], *tail[2:]], ["-p", "--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions"])
        reviewers = answer.containers("reviewer")
        self.assertTrue(reviewers)
        for call in reviewers:
            self.assertEqual(flag(call, "--model"), REVIEWER_MODEL)
        self.assertIsNone(answer.records()[0]["model"])


# ---------------------------------------------------------------------------
# Check 7: the documents and the version
# ---------------------------------------------------------------------------


def section(text: str, heading: str) -> str:
    start = text.index(heading + "\n")
    rest = text[start + len(heading) + 1:]
    found = re.search(r"(?m)^#{2,3} ", rest)
    return " ".join((rest[:found.start()] if found else rest).split())


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """work-item-273, check 7. small-points-of-iteration-7, check 2."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 5, 3))
        version = "(version 0.5.3)"
        contract = (ROOT / "docs" / "contract.md").read_text()
        local = section(contract, "### The local run")
        for part in ("`--model` with the value of `models.developer`", "no `--model` and runs on the default model of "
                     "Claude Code of the person", "one stream, the error output joined into the standard output, "
                     "printed line by line while the check runs, in the order of the events", "holds `model`", version):
            self.assertIn(part, local)
        answers = section(contract, "### The answers of a local run")
        self.assertIn("Each answer runs on the same model as the agent of the run", answers)
        self.assertIn(version, answers)
        isolation = section(contract, "### The isolation of a local run")
        self.assertIn("one stream with the error output joined into the standard output, each line printed while the "
                      "command runs", isolation)
        self.assertIn(version, isolation)
        rows = [row for row in contract.splitlines() if row.startswith("| `models.planner`, `models.developer` |")]
        self.assertEqual(len(rows), 1)
        for part in ("A local run reads `models.developer`", "default model of Claude Code of the person, not on "
                     "`claude-opus-5-5`", version):
            self.assertIn(part, rows[0])
        product = " ".join((ROOT / "docs" / "product.md").read_text().split())
        self.assertIn("The output of each check of a local run is shown while the check runs, in the order of the "
                      "events", product)
        self.assertIn("the agent of a local run runs on the model of `models.developer` of the contract of the person, "
                      "else on the default model of the person", product)
        decisions = [row for row in (ROOT / "docs" / "decisions.md").read_text().splitlines()
                     if "one stream, the error output joined" in row and "`models.developer`" in row]
        self.assertEqual(len(decisions), 1)
        for part in ("no time limit", "16 minutes", "not the default of Charter", "| 2026-12-15 |"):
            self.assertIn(part, decisions[0])
        self.assertEqual(ccont.recipe_hash(), tss.RECIPE_SHA256, "no file of the recipe changes")


if __name__ == "__main__":
    unittest.main()
