"""Tests of a local run with the container tool of Apple: the tool `container` gets no option for the limit "no new
privileges", the entry script of the image sets and proves that limit, and a record of the build, `image.json`, guards
each step of the kind `container`. The record of a run names the tool. No test starts a real container tool, and none uses the network or a token: a
stand-in `container` on the search path writes its arguments to a log, and `--print` starts nothing.
Intent: local-run-with-the-container-tool-of-apple. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
ENTRY = ROOT / "charter" / "templates" / "container" / "entry.sh"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_container as ccont  # noqa: E402
import test_isolation_of_a_local_run as iso  # noqa: E402
import test_local_review as lrv  # noqa: E402
import test_local_run as lr  # noqa: E402

MODEL_HOST = "api.anthropic.com"
TOOL = "container"
CONTAINER_LOG = "FAKE_CONTAINER_LOG"
NO_LIMIT_OPTION = "--security-opt"
PROOF_LINE = re.compile(r"(?m)^PROVE='(.*)'$")

# The stand-in of the container tool for a build and a run of a person: it logs its arguments and ends with the
# exit code of FAKE_BUILD_CODE for a build, else 0.
FAKE_TOOL = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_CONTAINER_LOG"], "a") as log:
    log.write(json.dumps(args) + "\n")
sys.exit(int(os.environ.get("FAKE_BUILD_CODE", "0")) if args[:1] == ["build"] else 0)
'''


def contract_lines(tool: str = TOOL) -> str:
    return f'kind = "container"\ntool = "{tool}"\nhosts = ["{MODEL_HOST}"]\n'


def proof_line() -> str:
    """The proof line of the entry script, as its variable holds it."""
    found = PROOF_LINE.findall(ENTRY.read_text())
    assert len(found) == 1, found
    return found[0]


def one_line(result: subprocess.CompletedProcess) -> str:
    """The one line of a refusal on the output; a refusal prints nothing else."""
    lines = result.stdout.strip().splitlines()
    assert len(lines) == 1, result.stdout + result.stderr
    return lines[0]


# ---------------------------------------------------------------------------
# Check 1: no command holds an option for the limit
# ---------------------------------------------------------------------------


class Commands(lr.Temp):
    def setUp(self):
        super().setUp()
        self.log = self.dir / "container.log"
        (self.fake / TOOL).write_text(lr.FAKE_DOCKER.replace("FAKE_DOCKER_LOG", CONTAINER_LOG))
        (self.fake / TOOL).chmod(0o755)
        iso.set_isolation(self.contract, contract_lines())

    def env(self, **extra: str) -> dict:
        log = getattr(self, "log", None)        # setUp of the base class asks for the environment first
        return super().env(**({CONTAINER_LOG: str(log)} if log else {}), **extra)

    def printed(self, *args: str) -> list[str]:
        result = self.command("charter-container", "--contract", str(self.contract), "--root", str(self.clone), *args,
                              "--print", *(["--", "-p", "hello"] if args == ("run",) else []))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout.splitlines()

    def test_no_command_holds_an_option_for_the_limit(self):
        """local-run-with-the-container-tool-of-apple, check 1."""
        clone = self.clone.resolve()
        build, run = self.printed("build"), self.printed("run")
        self.assertEqual(build[:2], [TOOL, "build"])
        self.assertEqual(run, [TOOL, "run", "--rm", "--interactive", "--mount",
                               f"type=bind,source={clone},target=/workspace", "--workdir", "/workspace",
                               "--cap-add", "NET_ADMIN", "--cap-add", "NET_RAW", "--env",
                               f"CHARTER_HOSTS={MODEL_HOST}", "--env", "CLAUDE_CODE_OAUTH_TOKEN",
                               "charter-run-app", "-p", "hello"])
        for command in (build, run):
            self.assertNotIn(NO_LIMIT_OPTION, command)
            self.assertNotIn("no-new-privileges", "\n".join(command))

    def test_each_step_of_a_local_run_starts_the_tool(self):
        """local-run-with-the-container-tool-of-apple, check 1."""
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = self.calls(self.log)
        self.assertEqual(self.calls(self.docker_log), [], "no step starts the tool docker")
        self.assertEqual(len(calls), 3, calls)
        agent, checks = calls[0], calls[1:]
        self.assertEqual([call[-2] for call in checks], ["--check", "--check"])
        for call in calls:
            self.assertEqual(call[:2], ["run", "--rm"])
            self.assertNotIn(NO_LIMIT_OPTION, call)
            self.assertNotIn("no-new-privileges", "\n".join(call))
        self.assertEqual(agent[:3], ["run", "--rm", "--interactive"])
        self.assertIn("--cap-add", agent)

    def test_the_record_of_a_run_names_the_tool(self):
        """local-run-with-the-container-tool-of-apple, check 1."""
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        records = self.records()
        self.assertEqual(len(records), 1)
        self.assertEqual((records[0]["isolation"], records[0]["isolation_tool"], records[0]["isolation_version"]),
                         ("container", TOOL, None))


class ReviewCommand(lrv.Temp):
    def test_the_review_starts_the_tool(self):
        """local-run-with-the-container-tool-of-apple, check 1."""
        log = self.dir / "container.log"
        (self.fake / TOOL).write_text(lrv.FAKE_DOCKER.replace('os.environ["FAKE_DOCKER_LOG"]', repr(str(log))))
        (self.fake / TOOL).chmod(0o755)
        iso.set_isolation(self.contract, contract_lines())
        result = self.review()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = self.calls(log)
        self.assertEqual(len(calls), 1, calls)
        self.assertEqual(calls[0][:2], ["run", "--rm"])
        self.assertNotIn(NO_LIMIT_OPTION, calls[0])
        self.assertNotIn("no-new-privileges", "\n".join(calls[0]))
        self.assertEqual(self.docker_calls(), [], "the review starts no tool docker")
        records = [json.loads(p.read_text()) for p in (self.folder / "records").glob("*-review.json")]
        self.assertEqual([record["isolation_tool"] for record in records], [TOOL])


# ---------------------------------------------------------------------------
# Checks 2 and 3: the entry script
# ---------------------------------------------------------------------------


class Entry(unittest.TestCase):
    def test_each_drop_of_root_sets_the_limit_and_proves_it(self):
        """local-run-with-the-container-tool-of-apple, check 2."""
        text = ENTRY.read_text()
        proof = proof_line()
        self.assertIn("NoNewPrivs", proof)
        self.assertIn("/proc/self/status", proof)
        self.assertIn("exit 1", proof)
        self.assertNotIn("'", proof, "the proof line sits in single quotes")
        calls = re.findall(r"exec setpriv((?:[^\n]*\\\n)*[^\n]*)", text)
        self.assertEqual(len(calls), 2, calls)
        by_form = {"check": calls[0], "agent": calls[1]}
        self.assertIn('sh sh -c "$2"', by_form["check"])
        self.assertIn('sh claude "$@"', by_form["agent"])
        for form, call in by_form.items():
            with self.subTest(form=form):
                self.assertEqual(call.count("--no-new-privs"), 1)
                self.assertLess(call.index("--no-new-privs"), call.index(" -- "))
                self.assertIn("""sh -c "$PROVE"'; exec "$@"'""", call)
                self.assertNotIn("setpriv", call.split(" -- ", 1)[1])
        self.assertIn("--bounding-set=-all", text)
        self.assertNotIn("no-new-privileges", text.split("set -euo pipefail")[1])

    @unittest.skipUnless(shutil.which("setpriv") and Path("/proc/self/status").exists(),
                         "setpriv or /proc/self/status is not on this computer; the runner of the host has both")
    def test_the_proof_line_ends_a_process_without_the_limit(self):
        """local-run-with-the-container-tool-of-apple, check 3."""
        script = proof_line() + '; exec "$@"'
        command = ["sh", "-c", script, "sh", "echo", "ran"]
        done = subprocess.run(["setpriv", "--no-new-privs", "--", *command], capture_output=True, text=True,
                              check=False, stdin=subprocess.DEVNULL)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "ran\n", ""))
        if re.search(r"(?m)^NoNewPrivs:\s*1$", Path("/proc/self/status").read_text()):
            self.skipTest("the process of the tests has the limit already: the half without the limit cannot run here")
        done = subprocess.run(command, capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL)
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout, "", "the command after the proof line does not run")
        self.assertEqual(len(done.stderr.strip().splitlines()), 1, done.stderr)
        self.assertIn("no new privileges", done.stderr)


# ---------------------------------------------------------------------------
# Checks 4 and 5: the record of the build
# ---------------------------------------------------------------------------


class Built(iso.Stand, lr.Temp):
    def setUp(self):
        super().setUp()
        self.log = self.dir / "container.log"
        (self.fake / TOOL).write_text(FAKE_TOOL)
        (self.fake / TOOL).chmod(0o755)
        self.stand_ins(self.dir, self.fake)
        iso.set_isolation(self.contract, contract_lines())
        self.record = self.folder / ccont.BUILT_FILE

    def env(self, **extra: str) -> dict:
        log = getattr(self, "log", None)        # setUp of the base class asks for the environment first
        return super().env(**({CONTAINER_LOG: str(log)} if log else {}), **extra)

    def container(self, *args: str, **extra: str) -> subprocess.CompletedProcess:
        return self.command("charter-container", "--contract", str(self.contract), "--root", str(self.clone), *args,
                            env=self.env(**extra))

    def tool_calls(self) -> list[list[str]]:
        return self.calls(self.log)

    def test_a_build_that_passes_writes_the_record(self):
        """local-run-with-the-container-tool-of-apple, check 4."""
        self.record.unlink()
        result = self.container("build")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        values = json.loads(self.record.read_text())
        self.assertEqual(values, {"tool": TOOL, "image": "charter-run-app", "recipe": ccont.recipe_hash()})
        self.assertRegex(values["recipe"], r"^[0-9a-f]{64}$")
        self.assertEqual(sorted(path.name for path in (self.folder / "container").iterdir()),
                         ["Dockerfile", "entry.sh", "init-firewall.sh"])
        self.assertEqual(self.tool_calls()[0][:3], ["build", "--tag", "charter-run-app"])
        # The hash follows the templates of the recipe, and not the steps of the toolchain.
        toolchain = self.dir / "toolchain.docker"
        toolchain.write_text("RUN true\n")
        self.record.unlink()
        self.assertEqual(self.container("build", "--toolchain", str(toolchain)).returncode, 0)
        self.assertEqual(json.loads(self.record.read_text())["recipe"], values["recipe"])
        self.assertEqual(ccont.check_built(self.folder, ccont.isolation_of(self.contract)), None)

    def test_a_build_that_fails_or_prints_writes_no_record(self):
        """local-run-with-the-container-tool-of-apple, check 4."""
        self.record.unlink()
        result = self.container("build", FAKE_BUILD_CODE="3")
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertFalse(self.record.exists())
        result = self.container("build", "--print")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse(self.record.exists())
        self.assertEqual(len(self.tool_calls()), 1, "the print starts no tool")

    def refused(self, case: str, change) -> None:
        change()
        self.log.unlink(missing_ok=True)
        commands = {"charter-container run": ["charter-container", "--contract", str(self.contract), "--root",
                                              str(self.clone), "run", "--", "-p", "hello"],
                    "charter-local --issue": ["charter-local", "--contract", str(self.contract), "--root",
                                              str(self.clone), "--issue", "7"],
                    "charter-local --queue": ["charter-local", "--contract", str(self.contract), "--root",
                                              str(self.clone), "--queue", "7"]}
        for name, command in commands.items():
            with self.subTest(case=case, command=name):
                result = self.command(*command)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("charter-container build", one_line(result))
                self.assertFalse(self.log.exists(), "a refused step starts no tool")

    def test_no_step_starts_an_image_without_the_record(self):
        """local-run-with-the-container-tool-of-apple, check 5."""
        values = json.loads(self.record.read_text())

        def write(**changed: str) -> None:
            self.record.write_text(json.dumps({**values, **changed}))

        # A record of today lets the step start.
        result = self.container("run", "--", "-p", "hello")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(self.tool_calls()), 1)
        self.refused("no file", self.record.unlink)
        self.refused("another tool", lambda: write(tool="docker"))
        self.refused("another image", lambda: write(image="charter-run-other"))
        self.refused("another hash", lambda: write(recipe="0" * 64))
        self.refused("not JSON", lambda: self.record.write_text("{not json"))
        self.refused("not an object", lambda: self.record.write_text("[1, 2]"))

    def test_the_print_and_the_sandbox_runtime_need_no_record(self):
        """local-run-with-the-container-tool-of-apple, check 5."""
        self.record.unlink()
        result = self.container("run", "--print", "--", "-p", "hello")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.splitlines()[:2], [TOOL, "run"])
        self.assertFalse(self.log.exists())
        self.sandbox(self.contract)
        self.assertFalse(self.record.exists())
        result = self.container("run", "--", "-p", "hello")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(iso.entries(self.srt_log)), 1)
        self.assertFalse(self.log.exists(), "the kind sandbox-runtime starts no container tool")
        self.assertFalse(self.record.exists())


if __name__ == "__main__":
    unittest.main()
