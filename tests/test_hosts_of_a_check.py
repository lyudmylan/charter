"""Tests of the hosts and the login of a check of a local run: the fields `isolation.check_hosts` and
`isolation.check_variables` of the contract of a person, the settings and the environment of a check step, the parts of
the `.git` folder that a check can write, and the proof after each check step. No test starts the real sandbox runtime
or reaches a host: the stand-in `srt` of the tests of the isolation logs its settings and its environment and runs the
command string with `sh -c`, so a write that the real runtime would refuse goes through, and the proof after the step
must find it. Intent: work-item-343. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import json
import os
import re
import shutil
import sys
import tomllib
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402
import charter_container as ccont  # noqa: E402
import test_isolation_of_a_local_run as tio  # noqa: E402

MODEL_HOST = tio.MODEL_HOST
HOSTS = ["github.com", "api.github.com"]
GH_VALUE = tio.GH_VALUE
FIELD_HOSTS, FIELD_VARIABLES = "isolation.check_hosts", "isolation.check_variables"
# The stand-in `git` of the search path: it logs each call with the home folder of its caller, then runs the real git.
# The program runs git with the home folder of the person; a check runs it with the home folder of its step.
FAKE_GIT = r'''#!/bin/sh
printf 'git %s %s\n' "$HOME" "$*" >> "%LOG%"
exec "%GIT%" "$@"
'''


def printed_settings(text: str) -> list[dict]:
    """The settings of each step that `--print` prints: each JSON object that starts on a line of its own."""
    decoder, found, at = json.JSONDecoder(), [], 0
    while True:
        at = text.find("\n{\n", at)
        if at < 0:
            return found
        value, end = decoder.raw_decode(text, at + 1)
        found.append(value)
        at = end


def printed_names(text: str) -> list[set[str]]:
    return [set(line.split()[1:]) for line in text.splitlines() if line.startswith("environment:")]


class Base(tio.Stand, tio.lr.Temp):
    """A clone, the folder of a person with the kind sandbox-runtime, and the stand-ins of `srt` and `claude`."""

    def setUp(self):
        super().setUp()
        self.dir = self.dir.resolve()
        self.clone, self.folder, self.home = self.clone.resolve(), self.folder.resolve(), self.home.resolve()
        self.stand_ins(self.dir, self.fake)
        self.set_claude(files={"app.py": tio.lr.CHANGED})
        self.isolation()
        self.quality("true")

    def env(self, **extra: str) -> dict:
        return super().env(GH_TOKEN=GH_VALUE, **extra)

    def isolation(self, *lines: str, kind: str = "sandbox-runtime") -> None:
        tio.set_isolation(self.contract, f'kind = "{kind}"\nhosts = ["{MODEL_HOST}", "registry.npmjs.org"]\n'
                          + "".join(f"{line}\n" for line in lines))

    def quality(self, *commands: str) -> None:
        listed = ", ".join(json.dumps(command) for command in commands)
        self.contract.write_text(re.sub(r"(?m)^quality = \[.*\]$", lambda _: f"quality = [{listed}]",
                                        self.contract.read_text()))

    def container(self, *args: str, **extra: str):
        return self.command("charter-container", "--contract", str(self.contract), "--root", str(self.clone), *args,
                            env=self.env(**extra))


# ---------------------------------------------------------------------------
# Check 2: the hosts of a check step
# ---------------------------------------------------------------------------


class Settings(Base):
    def test_a_check_reaches_only_the_hosts_for_checks(self):
        """work-item-343, check 2."""
        for lines, hosts in (([f"check_hosts = {json.dumps(HOSTS)}"], HOSTS), ([], []), (["check_hosts = []"], [])):
            with self.subTest(lines=lines):
                self.isolation(*lines)
                printed = self.container("checks", "--print")
                self.assertEqual(printed.returncode, 0, printed.stdout + printed.stderr)
                settings = printed_settings(printed.stdout)
                self.assertEqual(len(settings), 1)
                self.assertEqual(settings[0]["network"]["allowedDomains"], hosts)
                self.srt_log.unlink(missing_ok=True)
                with self.subTest(command="charter-local"):
                    result = self.local()
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    checks = self.checks()
                    self.assertEqual(len(checks), 1)
                    self.assertEqual(checks[0]["settings"]["network"]["allowedDomains"], hosts)
                    self.assertEqual(self.agents()[0]["settings"]["network"]["allowedDomains"],
                                     [MODEL_HOST, "registry.npmjs.org"], "the agent keeps the hosts of today")
                self.git("branch", "-D", "run/7")
                self.git("push", "-q", "origin", "--delete", "run/7")

    def test_an_agent_and_a_reviewer_keep_the_settings_of_today(self):
        """work-item-343, check 2."""
        today = ccont.Isolation(ccont.KIND_SANDBOX, ccont.RUNTIME, (MODEL_HOST,), ("/opt/tools",), "App")
        both = ccont.Isolation(ccont.KIND_SANDBOX, ccont.RUNTIME, (MODEL_HOST,), ("/opt/tools",), "App",
                               tuple(HOSTS), ("GH_TOKEN",))
        step, review = self.folder / "steps" / "one", self.dir / "review"
        for name, check, folder in (("agent", False, None), ("reviewer", False, review)):
            with self.subTest(step=name):
                self.assertEqual(ccont.settings_of(both, self.clone, self.folder, step, ["/opt/claude"], check, folder),
                                 ccont.settings_of(today, self.clone, self.folder, step, ["/opt/claude"], check, folder))
        # The step of an agent and of a reviewer, as the program starts it: the same command, settings, and names.
        with mock.patch.dict(os.environ, {"GH_TOKEN": GH_VALUE, "PATH": self.env()["PATH"]}):
            for name, folder in (("agent", None), ("reviewer", review)):
                with self.subTest(launch=name):
                    launches = []
                    for isolation in (today, both):
                        with mock.patch.object(ccont, "new_step", return_value=step), \
                                ccont.sandbox(isolation, self.clone, self.folder, ["-p", "hi"],
                                              ["CLAUDE_CODE_OAUTH_TOKEN"], review=folder, create=False) as launch:
                            launches.append(launch)
                    self.assertEqual(launches[0], launches[1])
                    self.assertNotIn("GH_TOKEN", launches[1].env)
        # The settings of an agent in a whole local run, with the two fields set.
        self.isolation(f"check_hosts = {json.dumps(HOSTS)}", 'check_variables = ["GH_TOKEN"]')
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        agent = self.agents()[0]
        files = agent["settings"]["filesystem"]
        self.assertEqual(agent["settings"]["network"]["allowedDomains"], [MODEL_HOST, "registry.npmjs.org"])
        self.assertEqual(files["denyWrite"], [str(self.clone / ".git"), *ccont.SHARED_TMP,
                                              str(Path(agent["step"]) / "settings.json")])
        self.assertNotIn("GH_TOKEN", agent["env"])


# ---------------------------------------------------------------------------
# Check 3: the named variables of a check step
# ---------------------------------------------------------------------------


class Environment(Base):
    def test_a_named_variable_goes_into_a_check_and_into_no_record(self):
        """work-item-343, check 3."""
        self.isolation(f"check_hosts = {json.dumps(HOSTS)}", 'check_variables = ["GH_TOKEN", "UNSET_ONE"]')
        env = self.env()
        env.pop("UNSET_ONE", None)
        result = self.local(env=env)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        check = self.checks()[0]
        self.assertEqual(check["env"]["GH_TOKEN"], GH_VALUE)
        self.assertNotIn("UNSET_ONE", check["env"])
        self.assertEqual(tio.names(check) - {"LANG"}, tio.STEP_NAMES | {"GH_TOKEN"})
        for agent in self.agents():
            self.assertNotIn("GH_TOKEN", agent["env"])
        notes = [line for line in result.stdout.splitlines() if line.startswith("note: not set")]
        self.assertEqual(len(notes), 1, result.stdout)
        self.assertIn("UNSET_ONE", notes[0])
        self.assertNotIn("GH_TOKEN", notes[0])
        self.assertNotIn(GH_VALUE, result.stdout + result.stderr)
        records = list((self.folder / "records").rglob("*"))
        self.assertTrue(records)
        for path in records:
            if path.is_file():
                self.assertNotIn(GH_VALUE, path.read_text(errors="replace"), path)
        # --print names the variable, never its value; the line of the unset name comes once, at the start.
        printed = self.container("checks", "--print")
        self.assertEqual(printed.returncode, 0, printed.stdout + printed.stderr)
        self.assertNotIn(GH_VALUE, printed.stdout + printed.stderr)
        self.assertEqual(printed_names(printed.stdout), [tio.STEP_NAMES | {"GH_TOKEN"} | ({"LANG"} & set(env))])
        self.assertTrue(printed.stdout.startswith("note: not set"), printed.stdout)
        # A reviewer gets no named variable.
        with mock.patch.dict(os.environ, {"GH_TOKEN": GH_VALUE, "PATH": self.env()["PATH"]}):
            isolation = ccont.isolation_of(self.contract)
            with ccont.sandbox(isolation, self.clone, self.folder, ["-p", "hi"], [], review=self.dir,
                               create=False) as launch:
                self.assertNotIn("GH_TOKEN", launch.env)
            with ccont.check_step(isolation, self.clone, self.folder, "true", create=False) as launch:
                self.assertEqual(launch.env["GH_TOKEN"], GH_VALUE)


# ---------------------------------------------------------------------------
# Checks 4 and 6: the refusals of the checker and of the reading of the isolation
# ---------------------------------------------------------------------------


class Contract(Base):
    def assert_refused(self, lines: list[str], field: str, kind: str = "sandbox-runtime", words: str = "") -> None:
        self.isolation(*lines, kind=kind)
        checked = self.command("charter-check", "all", str(self.contract), "--root", str(self.clone))
        self.assertNotEqual(checked.returncode, 0, checked.stdout)
        failed = [line for line in checked.stdout.splitlines() if field in line]
        self.assertTrue(failed, checked.stdout)
        self.assertIn(words, failed[0])
        with self.assertRaises(ccont.Refused) as refused:
            ccont.isolation_of(self.contract)
        self.assertIn(field, str(refused.exception))
        for name, args in (("checks", ["checks", "--print"]), ("run", ["run", "--print", "--", "-p", "hi"])):
            with self.subTest(command=name):
                result = self.container(*args)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertEqual(len(result.stdout.strip().splitlines()), 1, result.stdout)
                self.assertTrue(result.stdout.startswith("refused:") and field in result.stdout, result.stdout)
        self.srt_log.unlink(missing_ok=True)
        result = self.local()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertTrue(result.stdout.startswith("refused:") and field in result.stdout, result.stdout)
        self.assertFalse(self.srt_log.exists(), "a refused command starts nothing")

    def test_the_checker_refuses_a_token_of_claude_and_a_value(self):
        """work-item-343, check 4."""
        self.isolation('check_variables = ["GH_TOKEN", "NPM_TOKEN_2", "_X"]')
        checked = self.command("charter-check", "all", str(self.contract), "--root", str(self.clone))
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        cases = {
            "ANTHROPIC_API_KEY": "token of Claude", "CLAUDE_CODE_OAUTH_TOKEN": "token of Claude",
            "ANTHROPIC_BASE_URL": "token of Claude", "CLAUDE_ANY": "token of Claude",
            "HOME": "program sets", "TMPDIR": "program sets", "CLAUDE_CONFIG_DIR": "token of Claude",
            "CLAUDE_CODE_TMPDIR": "token of Claude",
            "sample_value_1": "value in place of a name", "GH_TOKEN=abc": "value in place of a name",
            "1TOKEN": "value in place of a name", "GH TOKEN": "value in place of a name",
        }
        for name, words in cases.items():
            with self.subTest(name=name):
                self.assert_refused([f"check_variables = [{json.dumps(name)}]"], FIELD_VARIABLES, words=words)
        self.assertEqual(cc.variable_problem("GH_TOKEN"), None)
        for name in cc.STEP_VARIABLES:
            self.assertIsNotNone(cc.variable_problem(name))
        self.assertEqual(ccont.CLAUDE_TOKENS, cc.CLAUDE_TOKENS)

    def test_the_checker_refuses_a_host_that_is_not_bare(self):
        """work-item-343, check 4."""
        for host in ("https://github.com", "github.com:443", "github.com/owner", "*.github.com", "git hub.com"):
            with self.subTest(host=host):
                self.assert_refused([f"check_hosts = [{json.dumps(host)}]"], FIELD_HOSTS, words=host)

    def test_the_two_fields_are_refused_with_the_kind_container(self):
        """work-item-343, check 6."""
        for line, field in ((f"check_hosts = {json.dumps(HOSTS)}", FIELD_HOSTS),
                            ('check_variables = ["GH_TOKEN"]', FIELD_VARIABLES)):
            with self.subTest(field=field):
                self.assert_refused([line], field, kind="container", words="no effect with the kind container")
                with self.assertRaises(ccont.Refused) as refused:
                    ccont.isolation_of(self.contract)
                self.assertIn("the kind container takes it later", str(refused.exception))


# ---------------------------------------------------------------------------
# Check 5: the git folder of a check step
# ---------------------------------------------------------------------------


class Git(Base):
    def setUp(self):
        super().setUp()
        self.git_log = self.dir / "git.log"
        real = shutil.which("git")
        (self.fake / "git").write_text(FAKE_GIT.replace("%LOG%", str(self.git_log)).replace("%GIT%", real))
        (self.fake / "git").chmod(0o755)
        self.isolation(f"check_hosts = {json.dumps(HOSTS)}")

    def test_a_check_can_write_what_a_fetch_writes(self):
        """work-item-343, check 5."""
        git = self.clone / ".git"
        printed = self.container("checks", "--print")
        deny = printed_settings(printed.stdout)[0]["filesystem"]["denyWrite"]
        for part in ("config", "hooks", "info", "HEAD", "refs/heads"):
            self.assertIn(str(git / part), deny)
        self.assertNotIn(str(git), deny)
        for part in ("objects", "refs/remotes", "FETCH_HEAD", "packed-refs", "logs", "shallow"):
            self.assertFalse(any(Path(path) == git / part or (git / part).is_relative_to(path) for path in deny), part)
        # With no hosts for checks, `.git` is closed as today.
        self.isolation()
        printed = self.container("checks", "--print")
        self.assertIn(str(git), printed_settings(printed.stdout)[0]["filesystem"]["denyWrite"])
        # A check that writes FETCH_HEAD, an object, a remote branch, and the packed references passes.
        self.isolation(f"check_hosts = {json.dumps(HOSTS)}")
        self.quality("git fetch -q origin main && echo blob | git hash-object -w --stdin "
                     "&& git update-ref refs/remotes/origin/extra HEAD && git pack-refs --all "
                     "&& test -f .git/FETCH_HEAD")
        result = self.container("checks")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(": pass", result.stdout)
        result = self.local()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.records()[-1]["outcome"], "published")

    def test_a_change_of_a_closed_part_stops_the_run_with_its_reason(self):
        """work-item-343, check 5."""
        cases = {
            "git config user.name x": ".git/config",
            "echo 'exit 0' > .git/hooks/pre-commit": ".git/hooks/pre-commit",
            "chmod a-x .git/hooks/pre-commit.sample": ".git/hooks/pre-commit.sample",
            "echo '*.py' >> .git/info/exclude": ".git/info/exclude",
            "echo 'ref: refs/heads/other' > .git/HEAD": ".git/HEAD",
            "git update-ref refs/heads/evil HEAD": ".git/refs/heads/evil",
            'echo "$(git rev-parse HEAD) refs/heads/packed" >> .git/packed-refs': ".git/refs/heads/packed",
            "git pack-refs --all && sed -i.old 's/^[0-9a-f]* refs.heads.main$/0000 refs\\/heads\\/main/' "
            ".git/packed-refs": ".git/refs/heads/main",
            "echo /elsewhere > .git/commondir": ".git/commondir",
            "echo /elsewhere > .git/objects/info/alternates": ".git/objects/info/alternates",
            "echo '[core]' > .git/config.worktree": ".git/config.worktree",
        }
        saved = self.dir / "saved"
        shutil.copytree(self.clone, saved, symlinks=True)
        marker, event = self.dir / "second-ran", "CHECK-STARTED"
        for command, part in cases.items():
            with self.subTest(command=command):
                shutil.rmtree(self.clone)
                shutil.copytree(saved, self.clone, symlinks=True)
                marker.unlink(missing_ok=True)
                self.quality(f"echo {event} >> {self.git_log} && {command}", f"touch {marker}")
                # charter-container checks: one line with the reason, no other command, the exit code 1.
                result = self.container("checks")
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                lines = [line for line in result.stdout.splitlines() if "closed part of the git folder" in line]
                self.assertEqual(len(lines), 1, result.stdout)
                self.assertIn(part, lines[0])
                self.assertFalse(marker.exists(), "no other command runs")
                shutil.rmtree(self.clone)
                shutil.copytree(saved, self.clone, symlinks=True)
                # charter-local: the run stops as a failed check with the reason, before any git command of the program.
                self.git_log.unlink(missing_ok=True)
                result = self.local()
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                record = self.records()[-1]
                self.assertEqual(record["outcome"], "failed check")
                self.assertIn(part, record["reason"])
                self.assertIn("closed part of the git folder", record["reason"])
                self.assertIn(part, result.stdout)
                self.assertFalse(marker.exists())
                log = self.git_log.read_text().splitlines()
                after = log[log.index(event) + 1:]
                program = [line for line in after if line.startswith(f"git {self.home} ")]
                self.assertEqual(program, [], "no git command of the program after the check")

    def test_a_stop_holds_only_the_copy_whose_check_changed_it(self):
        """work-item-343, check 5: the lines of one queue each work in a copy; a check that changes a closed part of
        the `.git` of one copy stops git in that copy only, and the other line goes on."""
        cl = tio.cl
        other = self.dir / "other"
        shutil.copytree(self.clone, other, symlinks=True)
        start = mock.Mock(root=self.clone)

        @tio.contextlib.contextmanager
        def changed(*_args, **_kwargs):
            raise ccont.GitChanged("a closed part of the git folder changed: .git/config")
            yield

        with mock.patch.dict(cl.GIT_STOPPED, clear=True), mock.patch.object(cl, "isolated", changed):
            with self.assertRaises(cl.Ended) as stop:
                cl.step_run(start, [ccont.CHECK_ARG, "make test"], [])
            self.assertEqual(stop.exception.outcome, cl.FAILED_CHECK)
            with self.assertRaises(cl.Ended):
                cl.git(self.clone, "status")
            self.assertNotEqual(cl.git(self.clone, "status", check=False).returncode, 0)
            self.assertEqual(cl.git(other, "status", check=False).returncode, 0)
            self.assertEqual(cl.copy_git(other, "rev-parse", "HEAD").returncode, 0)

    def test_a_change_after_a_first_error_keeps_the_first_error(self):
        """work-item-343, check 5: a check that changed a closed part and then failed with an error stops the run, and
        the reason names the first error, chained to it."""
        isolation = ccont.isolation_of(self.contract)
        with self.assertRaises(ccont.GitChanged) as caught:
            with ccont.check_step(isolation, self.clone, self.dir, "true"):
                (self.clone / ".git" / "config").write_text("[core]\n")
                raise OSError("first error")
        self.assertIsInstance(caught.exception.__cause__, OSError)
        self.assertIn("first error", str(caught.exception))
        self.assertIn(".git/config", str(caught.exception))


# ---------------------------------------------------------------------------
# Check 7: the schema, the template, the documents, and the version
# ---------------------------------------------------------------------------


class Documents(unittest.TestCase):
    def test_the_schema_the_template_the_documents_and_the_version(self):
        """work-item-343, check 7."""
        schema = tomllib.loads((ROOT / "charter" / "schema" / "contract.toml").read_text())
        for field in (FIELD_HOSTS, FIELD_VARIABLES):
            self.assertEqual(schema["fields"][field]["kind"], "set")
        template = (ROOT / "charter" / "templates" / "person.toml").read_text()
        self.assertIn('# check_hosts = ["github.com", "api.github.com"]', template)
        self.assertIn('# check_variables = ["CHECK_READ_TOKEN"]', template)
        self.assertFalse(re.search(r"(?m)^check_(hosts|variables)\s*=", template))
        contract = (ROOT / "docs" / "contract.md").read_text()
        for field in (FIELD_HOSTS, FIELD_VARIABLES):
            self.assertIn(f"| `{field}` | set |", contract)
        flat = " ".join(contract.split())
        for words in ("can send what it reads", "can only read the one repo", "gh auth setup-git"):
            self.assertIn(words, flat)
        product = (ROOT / "docs" / "product.md").read_text()
        self.assertIn("hosts for checks", product)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        rows = [line for line in decisions.splitlines() if line.startswith("| B")]
        ids = [row.split("|")[1].strip() for row in rows]
        self.assertEqual(ids[ids.index("B39") + 1], "B40")
        self.assertTrue(rows[ids.index("B40")].rstrip().endswith("| 2026-12-31 |"))
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 5, 31))


if __name__ == "__main__":
    unittest.main()
