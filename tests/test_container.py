"""Tests of the container of a local run: the list of hosts in the contract of a person, the recipe of the image, and
the command `charter-container`. No test starts a container: a run of an agent has no container tool, so each test
reads the recipe or the command that `--print` gives. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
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
BIN = ROOT / "charter" / "bin"
RECIPE = ROOT / "charter" / "templates" / "container"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import built_record  # noqa: E402
import charter_check as cc  # noqa: E402
import charter_run as cr  # noqa: E402

GIT_USER = ["-c", "user.name=test", "-c", "user.email=test@example.invalid"]
START, END = "# charter:toolchain:start", "# charter:toolchain:end"
MODEL_HOST = "api.anthropic.com"
# Fake values of tokens: built from parts, so no file of the repo holds a value that looks like a token.
CLAUDE_VALUE = "fake-claude-" + "value-1"
GH_VALUE = "fake-gh-" + "value-2"
GITHUB_VALUE = "fake-github-" + "value-3"
TOKENS_OF_THE_CODE_HOST = ("GH_TOKEN", "GITHUB_TOKEN", "CHARTER_RUN_TOKEN", "CHARTER_MERGE_TOKEN", "CHARTER_ORG_TOKEN")
TOOLCHAIN = "RUN apt-get update && apt-get install --yes python3\nRUN echo 100%{done}\n"


class Temp(unittest.TestCase):
    """A git clone with one commit, the folder of a person beside it, and a home folder of its own."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()  # the program prints resolved paths; on macOS TMPDIR is a link
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.clone, self.folder, self.home = self.dir / "clone", self.dir / "person", self.dir / "home"
        self.clone.mkdir()
        self.home.mkdir()
        (self.clone / "app.py").write_text("print('app')\n")
        subprocess.run(["git", "init", "-q", str(self.clone)], check=True)
        subprocess.run(["git", "-C", str(self.clone), "add", "."], check=True)
        subprocess.run(["git", *GIT_USER, "-C", str(self.clone), "commit", "-q", "-m", "one"], check=True)
        result = self.command("charter-person", "--folder", str(self.folder), "--target", str(self.clone),
                              "--repo", "App", "--person", "bob", "--quality", "true", "--isolation", "container")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.contract = self.folder / "charter.toml"
        built_record.write(self.contract)

    def env(self, **extra: str) -> dict:
        """The environment of the person: its own home folder, and no token unless the test sets one."""
        env = {key: value for key, value in os.environ.items()
               if key not in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", *TOKENS_OF_THE_CODE_HOST)}
        return {**env, "HOME": str(self.home), **extra}

    def command(self, name: str, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([str(BIN / name), *args], capture_output=True, text=True, check=False,
                              stdin=subprocess.DEVNULL, env=env if env is not None else self.env())

    def container(self, *args: str, contract: Path | None = None, root: Path | None = None,
                  env: dict | None = None) -> subprocess.CompletedProcess:
        return self.command("charter-container", "--contract", str(contract or self.contract),
                            "--root", str(root or self.clone), *args, env=env)

    def status(self) -> str:
        return subprocess.run(["git", "-C", str(self.clone), "status", "--porcelain", "--ignored"],
                              capture_output=True, text=True, check=True).stdout

    def set_hosts(self, hosts: list[str] | None, contract: Path | None = None) -> None:
        """Write the contract with other hosts in the table [isolation]; None removes the field isolation.hosts."""
        path = contract or self.contract
        text = re.sub(r"(?m)^hosts = \[.*\]\n", "" if hosts is None else "hosts = " + json.dumps(hosts) + "\n",
                      path.read_text())
        path.write_text(text)


class Contract(Temp):
    def test_the_contract_of_a_person_holds_the_list_of_hosts(self):
        """work-item-234, check 1."""
        data = tomllib.loads(self.contract.read_text())
        self.assertEqual(data["isolation"]["hosts"], [MODEL_HOST])
        result = self.command("charter-check", "all", str(self.contract), "--root", str(self.clone))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("pass: all contract checks", result.stdout)
        for host in ("https://api.anthropic.com", "api.anthropic.com:443", "api.anthropic.com/v1", "*.npmjs.org",
                     "registry .npmjs.org", ""):
            with self.subTest(host=host):
                self.set_hosts([MODEL_HOST, host])
                result = self.command("charter-check", "all", str(self.contract), "--root", str(self.clone))
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("isolation.hosts", result.stdout)
                self.assertIn(repr(host), result.stdout)
                self.assertNotIn(repr(MODEL_HOST), result.stdout)
        self.set_hosts([MODEL_HOST, "registry.npmjs.org", "localhost"])
        result = self.command("charter-check", "all", str(self.contract), "--root", str(self.clone))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class Recipe(unittest.TestCase):
    def test_the_image_holds_claude_code_a_user_that_is_not_root_and_the_block_of_the_toolchain(self):
        """work-item-234, check 2."""
        dockerfile = (RECIPE / "Dockerfile").read_text()
        entry = (RECIPE / "entry.sh").read_text()
        uids = re.findall(r"useradd\b.*--uid (\d+)", dockerfile)
        self.assertEqual(len(uids), 1, dockerfile)
        self.assertNotEqual(int(uids[0]), 0)
        self.assertRegex(dockerfile, r"npm install --global @anthropic-ai/claude-code")
        lines = [line.strip() for line in dockerfile.splitlines()]
        self.assertEqual(lines.count(START), 1)
        self.assertEqual(dockerfile.count(START), 1)
        self.assertEqual(dockerfile.count(END), 1)
        # The end marker follows the steps of the toolchain, so in the written recipe it is a line of its own.
        self.assertEqual(lines.count("%{toolchain}" + END), 1)
        self.assertEqual(lines.index("%{toolchain}" + END), lines.index(START) + 1)
        copied = []
        for line in dockerfile.splitlines():
            words = line.split()
            if words and words[0].upper() in ("COPY", "ADD"):
                copied += [word for word in words[1:-1] if not word.startswith("--")]
        self.assertEqual(sorted(copied), ["entry.sh", "init-firewall.sh"])
        self.assertNotRegex(dockerfile, r"(?m)^USER\b", "the entry script starts as root for the firewall")
        # The entry script: the firewall first, the end when it fails, then claude as the user that is not root.
        firewall = entry.index('if ! "$FIREWALL"; then')
        self.assertIn("FIREWALL=/usr/local/lib/charter/init-firewall.sh", entry)
        self.assertRegex(entry[firewall:], r'if ! "\$FIREWALL"; then\n[^\n]*\n\s+exit 1\n')
        start = entry.index("claude \"$@\"")
        self.assertLess(firewall, start)
        self.assertIn("AGENT_USER=agent", entry)
        self.assertIn('setpriv --reuid="$AGENT_UID" --regid="$AGENT_GID"', entry)
        # The agent takes the owner of the clone, and the user agent when that owner is root: never uid 0.
        self.assertIn('AGENT_UID=$(stat -c %u "$WORKSPACE")', entry)
        self.assertIn("WORKSPACE=/workspace", entry)
        self.assertRegex(entry, r'if \[ "\$AGENT_UID" -eq 0 \] \|\| \[ "\$AGENT_GID" -eq 0 \]; then\n'
                                r'\s+AGENT_UID=\$\(id -u "\$AGENT_USER"\)\n\s+AGENT_GID=\$\(id -g "\$AGENT_USER"\)\n')
        self.assertLess(entry.index("AGENT_UID=$(id -u"), entry.index("exec setpriv"))
        self.assertIn("--bounding-set=-all", entry)
        self.assertIn("--user-group --shell /bin/bash agent", dockerfile)
        # One home folder in the two files: the recipe makes it, and the entry script gives it to the agent.
        self.assertIn("useradd --create-home --home-dir /agent ", dockerfile)
        self.assertIn("AGENT_HOME=/agent\n", entry)
        self.assertIn('export HOME="$AGENT_HOME" ', entry)
        for path in RECIPE.iterdir():
            with self.subTest(path=path.name):
                text = path.read_text()
                self.assertNotRegex(text, r"(?i)\bsudo|NOPASSWD")
        for name in ("entry.sh", "init-firewall.sh"):
            self.assertTrue((RECIPE / name).stat().st_mode & 0o111, f"{name} is not executable")
        # The entry script runs with fake tools on the path: an owner of uid 0 or gid 0 never reaches setpriv.
        work = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        fake, log = work / "bin", work / "log"
        fake.mkdir()
        (work / "workspace").mkdir()
        (fake / "firewall").write_text('#!/bin/sh\necho "firewall" >> "$LOG"\nexit "$FIREWALL_CODE"\n')
        (fake / "stat").write_text('#!/bin/sh\ncase "$2" in %u) echo "$OWNER_UID";; %g) echo "$OWNER_GID";; esac\n')
        (fake / "id").write_text('#!/bin/sh\necho 1001\n')
        for tool in ("chown", "setpriv"):
            (fake / tool).write_text(f'#!/bin/sh\necho "{tool} $*" >> "$LOG"\n')
        for path in fake.iterdir():
            path.chmod(0o755)
        script = work / "entry.sh"
        script.write_text(entry.replace("FIREWALL=/usr/local/lib/charter/init-firewall.sh", f"FIREWALL={fake / 'firewall'}")
                          .replace("WORKSPACE=/workspace", f"WORKSPACE={work / 'workspace'}"))

        def start(owner: tuple[int, int], firewall_code: int = 0) -> list[str]:
            log.write_text("")
            env = {"PATH": f"{fake}:{os.environ['PATH']}", "LOG": str(log), "FIREWALL_CODE": str(firewall_code),
                   "OWNER_UID": str(owner[0]), "OWNER_GID": str(owner[1])}
            result = subprocess.run(["bash", str(script), "-p", "hello"], env=env, capture_output=True, text=True,
                                    check=False)
            self.assertEqual(result.returncode, 1 if firewall_code else 0, result.stdout + result.stderr)
            return log.read_text().splitlines()

        # The command of the agent starts through the proof line of the script (intent 269, check 2).
        proof = re.search(r"(?m)^PROVE='(.*)'$", entry).group(1)
        drop = ("--clear-groups --inh-caps=-all --bounding-set=-all --no-new-privs -- "
                f"sh -c {proof}; exec \"$@\" sh claude -p hello")
        for owner, agent in (((1000, 1000), "1000"), ((0, 0), "1001"), ((1000, 0), "1001"), ((0, 1000), "1001")):
            with self.subTest(owner=owner):
                calls = start(owner)
                self.assertEqual(calls[0], "firewall")
                self.assertEqual(calls[-1], f"setpriv --reuid={agent} --regid={agent} {drop}")
                self.assertIn(f"chown -R {agent}:{agent} /agent", calls)
        self.assertEqual(start((1000, 1000), firewall_code=1), ["firewall"], "a failed firewall starts no agent")

    def test_the_firewall_refuses_each_connection_except_to_the_hosts_of_the_list(self):
        """work-item-234, check 3."""
        script = (RECIPE / "init-firewall.sh").read_text()
        for chain in ("INPUT", "OUTPUT", "FORWARD"):
            self.assertIn(f"iptables -P {chain} DROP", script)
        for rule in ("iptables -A INPUT -i lo -j ACCEPT", "iptables -A OUTPUT -o lo -j ACCEPT",
                     "iptables -A OUTPUT -p udp --dport 53 -j ACCEPT", "iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT",
                     "iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT",
                     'iptables -A OUTPUT -m set --match-set "$SET_NAME" dst -j ACCEPT'):
            self.assertIn(rule, script)
        self.assertEqual(script.count("ipset create"), 1)
        self.assertEqual(len(re.findall(r"--match-set", script)), 1)
        # The script runs with fake tools on the path: the log shows each rule, in its order.
        work = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        fake, log = work / "bin", work / "log"
        fake.mkdir()
        for tool in ("iptables", "ip6tables", "ipset"):
            (fake / tool).write_text(f'#!/bin/sh\necho "{tool} $*" >> "$LOG"\n')
        (fake / "dig").write_text('#!/bin/sh\necho "dig $*" >> "$LOG"\necho 192.0.2.7\necho alias.example.net.\n')
        (fake / "curl").write_text('#!/bin/sh\necho "curl $*" >> "$LOG"\nexit "$CURL_CODE"\n')
        for path in fake.iterdir():
            path.chmod(0o755)

        def firewall(hosts: str, curl_code: int = 7) -> subprocess.CompletedProcess:
            log.write_text("")
            env = {"PATH": f"{fake}:{os.environ['PATH']}", "LOG": str(log), "CURL_CODE": str(curl_code),
                   "CHARTER_HOSTS": hosts}
            return subprocess.run(["bash", str(RECIPE / "init-firewall.sh")], env=env, capture_output=True,
                                  text=True, check=False)

        for value in ("https://api.anthropic.com", "api.anthropic.com:443", "api.anthropic.com/v1", "*.example.com",
                      "", "   ", "a.example.com\nb.example.com", "a;b"):
            with self.subTest(value=value):
                result = firewall(value)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("refused", result.stderr)
                self.assertEqual(log.read_text(), "", "a refused value sets no rule")
        result = firewall("bad:1 api.anthropic.com")
        self.assertIn("not a bare host name: bad:1", result.stderr)

        result = firewall(f"{MODEL_HOST} registry.npmjs.org")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = log.read_text().splitlines()
        policies = [calls.index(f"iptables -P {chain} DROP") for chain in ("INPUT", "OUTPUT", "FORWARD")]
        allowed = calls.index("iptables -A OUTPUT -m set --match-set charter-hosts dst -j ACCEPT")
        self.assertLess(max(policies), calls.index("iptables -A OUTPUT -o lo -j ACCEPT"))
        self.assertLess(calls.index("ipset create charter-hosts hash:ip"), allowed)
        self.assertIn(f"dig +short A {MODEL_HOST}", calls)
        self.assertIn("dig +short A registry.npmjs.org", calls)
        self.assertIn("ipset add -exist charter-hosts 192.0.2.7", calls)
        self.assertNotIn("alias.example.net.", "\n".join(calls), "a name that dig gives is no address")
        self.assertEqual([c for c in calls if c.startswith("iptables -A OUTPUT") and "ACCEPT" in c
                          and "--dport 53" not in c and "-o lo" not in c and "ESTABLISHED" not in c],
                         ["iptables -A OUTPUT -m set --match-set charter-hosts dst -j ACCEPT"])
        self.assertTrue(calls[-1].startswith("curl ") and "https://example.com" in calls[-1])
        self.assertIn("ip6tables -P OUTPUT DROP", calls)

        # A rule of IPv6 that fails ends the script with an error: the IPv4 rules alone do not bound the network.
        ip6tables = (fake / "ip6tables").read_text()
        (fake / "ip6tables").write_text(f'#!/bin/sh\necho "ip6tables $*" >> "$LOG"\nexit 1\n')
        result = firewall(MODEL_HOST)
        (fake / "ip6tables").write_text(ip6tables)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("failed: ip6tables", result.stderr)
        self.assertNotIn("curl ", log.read_text())

        result = firewall(MODEL_HOST, curl_code=0)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("example.com is reached", result.stderr)

    @staticmethod
    def firewall_tools(work: Path) -> Path:
        """Fake tools of the firewall in a folder: each writes its call into the file of LOG, and nothing on the
        standard output but the address that `dig` gives."""
        fake = work / "bin"
        fake.mkdir()
        for tool in ("iptables", "ip6tables", "ipset"):
            (fake / tool).write_text(f'#!/bin/sh\necho "{tool} $*" >> "$LOG"\n')
        (fake / "dig").write_text('#!/bin/sh\necho "dig $*" >> "$LOG"\necho 192.0.2.7\n')
        (fake / "curl").write_text('#!/bin/sh\necho "curl $*" >> "$LOG"\nexit 7\n')
        for path in fake.iterdir():
            path.chmod(0o755)
        return fake

    def test_the_firewall_writes_nothing_on_the_standard_output(self):
        """local-run-on-a-real-computer, check 1."""
        work = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        fake = self.firewall_tools(work)
        env = {"PATH": f"{fake}:{os.environ['PATH']}", "LOG": str(work / "log"),
               "CHARTER_HOSTS": f"{MODEL_HOST} registry.npmjs.org"}
        result = subprocess.run(["bash", str(RECIPE / "init-firewall.sh")], env=env, capture_output=True, text=True,
                                check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn(f"firewall: set; the container reaches only: {MODEL_HOST} registry.npmjs.org\n", result.stderr)

    def test_the_standard_output_of_the_container_is_the_output_of_claude_alone(self):
        """local-run-on-a-real-computer, check 2."""
        work = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        fake = self.firewall_tools(work)
        (work / "workspace").mkdir()
        (fake / "stat").write_text('#!/bin/sh\necho 1000\n')
        (fake / "chown").write_text('#!/bin/sh\necho "chown $*" >> "$LOG"\n')
        # setpriv runs the command after `--`; claude prints its result as JSON, as `--output-format json` does.
        (fake / "setpriv").write_text('#!/bin/sh\nwhile [ "$1" != "--" ]; do shift; done\nshift\nexec "$@"\n')
        answer = {"type": "result", "subtype": "success", "is_error": False, "result": "done"}
        (fake / "claude").write_text(f"#!/bin/sh\necho '{json.dumps(answer)}'\n")
        for path in fake.iterdir():
            path.chmod(0o755)
        # The entry script with the firewall script of the recipe, not a fake of it.
        entry = (RECIPE / "entry.sh").read_text()
        script = work / "entry.sh"
        # The fake setpriv sets no limit and the computer may have no /proc: the proof line has its own test, so here
        # it is a no-op, and this test reads the standard output of the command only.
        script.write_text(re.sub(r"(?m)^PROVE='.*'$", "PROVE=:", entry)
                          .replace("FIREWALL=/usr/local/lib/charter/init-firewall.sh",
                                   f"FIREWALL={RECIPE / 'init-firewall.sh'}")
                          .replace("WORKSPACE=/workspace", f"WORKSPACE={work / 'workspace'}"))
        env = {"PATH": f"{fake}:{os.environ['PATH']}", "LOG": str(work / "log"), "CHARTER_HOSTS": MODEL_HOST}
        result = subprocess.run(["bash", str(script), "-p", "hello", "--output-format", "json"], env=env,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout, json.dumps(answer) + "\n")
        self.assertIn("firewall: set;", result.stderr)
        # The program of a local run reads this output as the result of the agent.
        out = work / "agent.json"
        out.write_text(result.stdout)
        self.assertEqual(cr.agent_result(out), answer)


class Command(Temp):
    def test_build_writes_the_recipe_into_the_folder_of_the_person(self):
        """work-item-234, check 4."""
        toolchain = self.dir / "toolchain.docker"
        toolchain.write_text(TOOLCHAIN)
        result = self.container("build", "--toolchain", str(toolchain), "--print")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        recipe = self.folder / "container"
        self.assertEqual(sorted(p.name for p in recipe.iterdir()), ["Dockerfile", "entry.sh", "init-firewall.sh"])
        dockerfile = (recipe / "Dockerfile").read_text()
        self.assertIn(f"{START}\n{TOOLCHAIN}{END}\n", dockerfile)
        self.assertNotIn("%{toolchain}", dockerfile)
        for name in ("entry.sh", "init-firewall.sh"):
            self.assertEqual((recipe / name).read_text(), (RECIPE / name).read_text())
            self.assertTrue((recipe / name).stat().st_mode & 0o111)
        self.assertEqual(self.status(), "")
        self.assertEqual(result.stdout.splitlines(), ["docker", "build", "--tag", "charter-run-app", str(recipe)])
        # No toolchain file: an empty block.
        self.assertEqual(self.container("build", "--print").returncode, 0)
        self.assertIn(f"{START}\n{END}\n", (recipe / "Dockerfile").read_text())
        # A toolchain file with a marker line is refused, and the recipe stays as it was.
        before = (recipe / "Dockerfile").read_text()
        toolchain.write_text(f"RUN true\n  {END}\n")
        result = self.container("build", "--toolchain", str(toolchain), "--print")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("marker line", result.stdout)
        self.assertNotIn("docker", result.stdout.splitlines())
        self.assertEqual((recipe / "Dockerfile").read_text(), before)
        self.assertEqual(self.status(), "")

    def run_print(self, **env: str) -> subprocess.CompletedProcess:
        return self.container("run", "--print", "--", "-p", "hello", env=self.env(**env))

    def test_run_mounts_the_clone_and_no_folder_of_the_person(self):
        """work-item-234, check 5."""
        self.set_hosts([MODEL_HOST, "registry.npmjs.org"])
        result = self.run_print(CLAUDE_CODE_OAUTH_TOKEN=CLAUDE_VALUE,
                                SSH_AUTH_SOCK=str(self.home / ".ssh" / "agent.sock"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        args = result.stdout.splitlines()
        self.assertEqual(args[:3], ["docker", "run", "--rm"])
        self.assertEqual(args[-3:], ["charter-run-app", "-p", "hello"])
        mounts = [args[i + 1] for i, a in enumerate(args) if a in ("--mount", "--volume", "-v")]
        self.assertEqual(mounts, [f"type=bind,source={self.clone.resolve()},target=/workspace"])
        self.assertFalse(any(a.startswith(("--mount=", "--volume=", "-v=", "--volumes-from")) for a in args))
        self.assertEqual(args[args.index("--workdir") + 1], "/workspace")
        added = [args[i + 1] for i, a in enumerate(args) if a == "--cap-add"]
        self.assertEqual(sorted(added), ["NET_ADMIN", "NET_RAW"])
        self.assertFalse(any(a.startswith(("--cap-add=", "--privileged", "--device", "--pid", "--network=host"))
                             for a in args))
        self.assertNotIn("--privileged", args)
        envs = [args[i + 1] for i, a in enumerate(args) if a in ("--env", "-e")]
        self.assertIn(f"CHARTER_HOSTS={MODEL_HOST} registry.npmjs.org", envs)
        self.assertFalse(any(a.startswith("--env-file") for a in args))
        text = "\n".join(args)
        for name in (str(self.folder), str(self.folder.resolve()), str(self.home), ".claude", ".ssh", ".gitconfig",
                     "SSH_AUTH_SOCK", "docker.sock"):
            with self.subTest(name=name):
                self.assertNotIn(name, text)

    def test_the_token_of_claude_comes_from_the_environment_by_name(self):
        """work-item-234, check 6."""
        result = self.run_print(CLAUDE_CODE_OAUTH_TOKEN=CLAUDE_VALUE, GH_TOKEN=GH_VALUE, GITHUB_TOKEN=GITHUB_VALUE)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        args = result.stdout.splitlines()
        envs = [args[i + 1] for i, a in enumerate(args) if a in ("--env", "-e")]
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", envs)
        self.assertNotIn("ANTHROPIC_API_KEY", envs)
        output = result.stdout + result.stderr
        for value in (CLAUDE_VALUE, GH_VALUE, GITHUB_VALUE):
            self.assertNotIn(value, output)
        for name in TOKENS_OF_THE_CODE_HOST:
            self.assertNotIn(name, output)
        for path in self.folder.rglob("*"):
            if path.is_file():
                text = path.read_text()
                for value in (CLAUDE_VALUE, GH_VALUE, GITHUB_VALUE):
                    self.assertNotIn(value, text, path)
        # Both tokens of Claude, by name.
        both = self.run_print(CLAUDE_CODE_OAUTH_TOKEN=CLAUDE_VALUE, ANTHROPIC_API_KEY=GH_VALUE)
        envs = [a for a in both.stdout.splitlines() if a in ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY")]
        self.assertEqual(sorted(envs), ["ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"])
        self.assertNotIn(GH_VALUE, both.stdout + both.stderr)
        # No token of Claude.
        result = self.run_print(GH_TOKEN=GH_VALUE)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("ANTHROPIC_API_KEY", result.stdout)
        self.assertIn("CLAUDE_CODE_OAUTH_TOKEN", result.stdout)
        self.assertNotIn("docker", result.stdout.splitlines())

    def test_the_command_refuses_and_starts_nothing(self):
        """work-item-234, check 7."""
        token = {"CLAUDE_CODE_OAUTH_TOKEN": CLAUDE_VALUE}
        source = self.dir / "repo.toml"
        source.write_text('schema = 1\n[repo]\nname = "app"\n[source]\naddress = "https://example.com/o/r"\n'
                          'file = "organization.toml"\nversion = "v1"\n[isolation]\nkind = "container"\n'
                          'hosts = ["api.anthropic.com"]\n')
        cases = {"no [person]": (source, self.clone, "not the contract of a person")}
        no_hosts = self.dir / "no-hosts" / "charter.toml"
        no_hosts.parent.mkdir()
        no_hosts.write_text(self.contract.read_text())
        self.set_hosts(None, no_hosts)
        cases["no isolation.hosts"] = (no_hosts, self.clone, "no hosts in isolation.hosts")
        empty = self.dir / "empty" / "charter.toml"
        empty.parent.mkdir()
        empty.write_text(self.contract.read_text())
        self.set_hosts([], empty)
        cases["an empty isolation.hosts"] = (empty, self.clone, "no hosts in isolation.hosts")
        bad = self.dir / "bad" / "charter.toml"
        bad.parent.mkdir()
        bad.write_text(self.contract.read_text())
        self.set_hosts([MODEL_HOST, "https://evil.example"], bad)
        cases["a host that is no bare name"] = (bad, self.clone, "'https://evil.example'")
        inside = self.clone / "person" / "charter.toml"
        inside.parent.mkdir()
        inside.write_text(self.contract.read_text())
        cases["a folder of the person inside the clone"] = (inside, self.clone, "inside the work tree")
        cases["a root that is no folder"] = (self.contract, self.dir / "absent", "the clone is not a folder")
        for name, (contract, root, expected) in cases.items():
            for args in (["run", "--print", "--", "-p", "hello"], ["build", "--print"]):
                with self.subTest(case=name, command=args[0]):
                    result = self.container(*args, contract=contract, root=root, env=self.env(**token))
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn(expected, result.stdout)
                    self.assertNotIn("docker", result.stdout.splitlines())
                    self.assertFalse((contract.parent / "container").exists())
        # With no container tool on the path, a run that must start cannot run.
        path = self.dir / "path"
        path.mkdir()
        for tool in ("python3", "dirname", "git"):
            (path / tool).symlink_to(shutil.which(tool))
        for args in (["run", "--", "-p", "hello"], ["build"]):
            with self.subTest(command=args[0]):
                result = self.container(*args, env=self.env(PATH=str(path), **token))
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("docker", result.stdout + result.stderr)
                self.assertIn("cannot run", result.stdout + result.stderr)
        self.assertFalse((self.folder / "container").exists())
        self.assertEqual(self.status(), "?? person/\n")


class Texts(unittest.TestCase):
    def test_the_command_the_version_and_the_documents(self):
        """work-item-234, check 8."""
        path = BIN / "charter-container"
        self.assertTrue(path.is_file())
        self.assertTrue(path.stat().st_mode & 0o111, "charter-container is not executable")
        self.assertIn("scripts/charter_container.py", path.read_text())
        core = json.loads((ROOT / "charter" / ".claude-plugin" / "plugin.json").read_text())["version"]
        practices = json.loads((ROOT / "charter-practices" / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertEqual(core, practices)
        self.assertGreater(tuple(int(part) for part in core.split(".")), (0, 3, 62))
        product = (ROOT / "docs" / "product.md").read_text()
        self.assertIn("`charter-container`", product)
        self.assertRegex(product, r"local run of an agent works in the isolation that the contract of the person names")
        contract = (ROOT / "docs" / "contract.md").read_text()
        self.assertIn("`isolation.hosts`", contract)
        self.assertIn("`charter-container`", contract)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertRegex(decisions, r"(?m)^\| [A-Z]\d+ \|[^\n]*the kind that the person chose is the boundary of a local run")


if __name__ == "__main__":
    unittest.main()
