#!/usr/bin/env python3
"""The isolation of a local run: an agent with no person present works in the isolation that the contract of the
person names, `isolation.kind`, with the clone of the repo and no file of Charter, and its network reaches only the
hosts of `isolation.hosts`. Python 3.11 or later, standard library only.

  charter-container --contract FILE --root CLONE build [--toolchain FILE] [--print]
  charter-container --contract FILE --root CLONE run [--print] [-- ARGS...]
  charter-container --contract FILE --root CLONE checks [--print]

The kind `container`: a container tool, `isolation.tool`, `docker` without a value; `docker` and `container` (the
container tool of Apple) are the tested values. `build` writes the recipe of the image into the folder of the person,
under `container/`, with the steps of the toolchain file between the two marker lines, and builds the image with the
tool. After a build that ends with exit code 0, it writes `image.json` into the folder of the person: the tool, the
image, and a hash of the three templates of the recipe. It writes no file into the clone. `run` starts one agent,
`claude ARGS...`, in a fresh container of that image: the container is removed at its end, the clone is its one mount,
at /workspace, and the firewall of the image refuses each connection except to the hosts of `isolation.hosts`. The
limit "no new privileges" comes from the entry script of the image, which sets it when it drops root and proves it; the
program gives the tool no option for it. `run` starts nothing, and refuses with exit code 1, when `image.json` is
absent or names another tool, another image, or another hash: run `charter-container build`. `--print` needs no file.

The kind `sandbox-runtime`: the sandbox runtime of Anthropic, the command `srt` of the package
`@anthropic-ai/sandbox-runtime`, on the computer itself. `build` prints that this kind has no image. `run` makes a new
folder of the step under `steps/` of the folder of the person, with its home folder and its temporary folder, writes
the settings file of the step there, and starts `srt` with a new environment: the search path of the person, the
home folder of the step, the settings folder of Claude and the temporary folder of Claude Code inside it, the
language, and the token of Claude. The settings close the home folders, the other volumes, the temporary folders of
the computer, and the folder of the person for reads, and open again the clone, the folder of the step, the folders
of `claude`, and `isolation.read`; writes go only into the clone and the folder of the step, and never into `.git`
of the clone, into the shared temporary folder of the runtime, or into the settings file. `srt` runs in a process
group of its own: at the end of the step, also when it fails or a signal ends the program, each process of that group
that still runs ends, and the folder of the step goes. It refuses to start as the user root.

`checks` runs only the commands of `checks.quality` of the contract of the person, read as `charter-local` reads it
(the effective contract), in the order of the contract, each in a fresh step of the isolation of the contract, the
step of a check of a local run (`check_step`): no agent, no token of Claude, `.git` closed for writes. For the sandbox
runtime, a check reaches only the hosts of `isolation.check_hosts`, none without a value, and gets the variables of the
person that `isolation.check_variables` names, by name; with hosts for checks it can write the parts of `.git` that a
fetch writes, while the settings file, the hooks, `info`, `HEAD`, and the local branches stay closed, and a change of
one of them after a command prints one line that names it, runs no other command, and ends with exit code 1. It calls
no `gh` and no git command, and runs on the work tree of the clone as it is: no commit, no
change of a branch, no reset. Before each command one line `check: <command>`, then its output, one stream with the
error output joined into the standard output, each line printed when the command writes it, then the line
`check: <command>: pass` or `check: <command>: fail (exit code N)`. Each command runs; the exit code is that of the
first command that fails, else 0. A contract with no command in `checks.quality` is refused. A person proves a tool
folder and each new check line with it, also with a copy of the contract outside the clone.

The token of Claude comes from the environment of the person, by its name only: ANTHROPIC_API_KEY or
CLAUDE_CODE_OAUTH_TOKEN. No token of the code host goes in, but into a check a variable that isolation.check_variables
names, by its name; a named variable that is not set is named once in a line at the start.

With --print, a subcommand prints the command, one argument per line, and for the sandbox runtime the settings and the
names of the environment too, and runs nothing.

It refuses, and starts nothing: a contract with no [person]; a contract that still has container.hosts; an
isolation.kind that is not one of the two (no kind is sandbox-runtime); an isolation.tool that is not one word, or one
with the kind sandbox-runtime, also when the kind comes from the default; an isolation.read with the kind container,
or a path of it that is not absolute; isolation.check_hosts or isolation.check_variables with the kind container, a host
of them that is not a bare name, or a name that is a value, a token of Claude, or a name that a step sets; no or an
empty isolation.hosts, or a host that is not a bare name; a folder of
the person that is the clone or inside it; a root that is no folder; a toolchain file with a marker line; a run
with no token of Claude; and `checks` with no command in checks.quality.

Exit codes: 0 done, 1 refused, 2 the command could not run; else the exit code of the tool.
"""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import datetime
import hashlib
import json
import os
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
import typing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402
import charter_person as cp  # noqa: E402
import charter_setup as cs  # noqa: E402

# ---------------------------------------------------------------------------
# Configuration. Every name, path, and message lives here, once.
# ---------------------------------------------------------------------------

RECIPE_TEMPLATES = cs.TEMPLATES / "container"
RECIPE_DIR = "container"
DOCKERFILE = "Dockerfile"
# The files of the recipe: the Dockerfile, with the block of the toolchain, and the two scripts that the image copies.
SCRIPTS = ("init-firewall.sh", "entry.sh")
# The record of a build, in the folder of the person, beside the folder of the recipe: the tool, the image, and the hash
# of the three templates of the recipe. A step of the kind container starts only when the record holds today's values.
BUILT_FILE = "image.json"
BUILT_KEYS = ("tool", "image", "recipe")
TOOLCHAIN_VALUE = cs.TOOLCHAIN_VALUE
TOOLCHAIN_MARKERS = (cs.TOOLCHAIN_START, cs.TOOLCHAIN_END)
IMAGE_PREFIX = "charter-run-"
WORKSPACE = "/workspace"
READ_ONLY = ",readonly"
GIT_DIR = ".git"
HOSTS_VARIABLE = "CHARTER_HOSTS"
# The capabilities that the firewall needs. The container gets no other added capability.
CAPABILITIES = ("NET_ADMIN", "NET_RAW")
# The token of Claude, from the environment of the person, passed by its name only.
CLAUDE_TOKENS = cc.CLAUDE_TOKENS
CMD_BUILD, CMD_RUN, CMD_CHECKS = "build", "run", "checks"
FIELD_CHECKS = "checks.quality"
ARGS_SEPARATOR = "--"
# The second form of a step, a check command of the repo: `--check COMMAND` runs the one command with sh -c in place
# of claude. The entry script of the image reads the same word.
CHECK_ARG = "--check"
SHELL = "sh"
CLAUDE = "claude"

# The table [isolation] of the contract of a person, and the field of today that it replaces.
TABLE_ISOLATION = "isolation"
FIELD_KIND, FIELD_TOOL, FIELD_HOSTS, FIELD_READ = "isolation.kind", "isolation.tool", "isolation.hosts", "isolation.read"
KEY_KIND, KEY_TOOL, KEY_HOSTS, KEY_READ = (field.split(".")[1] for field in (FIELD_KIND, FIELD_TOOL, FIELD_HOSTS,
                                                                                FIELD_READ))
# The two fields of a check step, for the kind sandbox-runtime only (work-item-343): its hosts, and the names of the
# variables of the person that it gets.
FIELD_CHECK_HOSTS, FIELD_CHECK_VARIABLES = cc.CHECK_FIELDS
KEY_CHECK_HOSTS, KEY_CHECK_VARIABLES = (field.split(".")[1] for field in cc.CHECK_FIELDS)
OLD_HOSTS = "container.hosts"
TABLE_OLD, KEY_OLD = OLD_HOSTS.split(".")
KINDS = cc.ISOLATION_KINDS
KIND_SANDBOX, KIND_CONTAINER = KINDS
DEFAULT_KIND = KIND_SANDBOX      # a contract with no isolation.kind gets the sandbox runtime
DEFAULT_TOOL = "docker"
# A tool is one word: a name on the search path or a path, with no space, that does not start with a hyphen.
ONE_WORD = re.compile(r"[^\s-]\S*")
HOME_PREFIX = "~/"

# The sandbox runtime: its command, its package, and the folder of each step under the folder of the person.
RUNTIME = "srt"
RUNTIME_PACKAGE = "@anthropic-ai/sandbox-runtime"
RUNTIME_VERSION = (RUNTIME, "--version")
STEPS_DIR = "steps"
STEP_HOME, STEP_TMP = "home", "tmp"
SETTINGS_FILE = "settings.json"
# Inside the home folder of the step: the settings folder of Claude and the temporary folder of Claude Code.
CLAUDE_CONFIG, CLAUDE_TMP = ".claude", ".claude-tmp"
# The reads that the settings close: the home folders of the computer, the other volumes, and the temporary folders of
# the computer, in both spellings of macOS. The folder of the person is closed too.
CLOSED_READS = ("/Users", "/home", "/root", "/Volumes", "/tmp", "/private/tmp", "/var/tmp", "/private/var/tmp",
                "/var/folders", "/private/var/folders")
# The one temporary folder that the runtime gives each sandbox of the computer, in `TMPDIR`: closed for writes.
SHARED_TMP = ("/tmp/claude", "/private/tmp/claude")
# The variables of the person that go into the environment of a step, and the names that the program sets.
PERSON_VARIABLES = ("PATH", "LANG")
ENV_HOME, ENV_CONFIG, ENV_CLAUDE_TMP, ENV_TMPDIR = "HOME", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_TMPDIR", "TMPDIR"
# The parts of the `.git` folder of the clone that stay closed for writes in a check step with hosts for checks: the
# settings file, the hooks, the folder `info`, `HEAD`, and the local branches. Each other part is open, so a fetch can
# write its objects, the remote branches, `FETCH_HEAD`, `packed-refs`, the logs, and the shallow file.
GIT_CLOSED = ("config", "hooks", "info", "HEAD", "refs/heads")
# The proof after such a step reads, as files only: these files, by which git takes its settings, its branch, or its
# objects (also from another place); each entry under these folders; and the lines of the local branches of the file
# of the packed references.
GIT_PROOF_FILES = ("config", "config.worktree", "commondir", "HEAD", "objects/info/alternates")
GIT_PROOF_TREES = ("hooks", "info", "refs/heads")
PACKED_REFS, LOCAL_BRANCHES = "packed-refs", "refs/heads/"
# The most changed parts that the reason of a stop names.
CHANGED_NAMED = 5
LINK_LIMIT = 40         # the most links that the search for the folders of `claude` follows
# The end of a step of the sandbox runtime: `srt` runs in a process group of its own, and at the end of the step each
# process of that group that still runs gets SIGTERM, then SIGKILL after this many seconds.
GROUP_END_SECONDS = 1.0
GROUP_POLL_SECONDS = 0.05
# The exit code of a command that a signal of the person or of the program of a list ended, as a shell gives it.
INTERRUPTED = 130

MSG = {
    "not_person": "refused: {path} is not the contract of a person: it has no [{table}]",
    "old_hosts": "refused: {path} holds {old}: the field is now {field}; move the hosts there",
    "bad_kind": "refused: {path}: {field}: not {kinds}: {value!r}",
    "bad_tool": "refused: {path}: {field}: not one word, a name or a path with no space that does not start with -: "
                "{value!r}",
    "tool_unused": "refused: {path}: {field} has no effect with the kind {kind}: remove it",
    "read_unused": "refused: {path}: {field} has no effect with the kind {kind}: remove it",
    "bad_read": "refused: {path}: {field}: not an absolute path or a path that starts with ~/: {value!r}",
    "root": "refused: the program runs as the user root: Claude Code refuses to skip its permission prompts as root; "
            "start it as your own user",
    "no_hosts": "refused: {path} has no hosts in {field}: the network of the agent would reach no host. "
                "Add the host of the model, api.anthropic.com, and the hosts of the tools of the repo.",
    "bad_hosts": "refused: {path}: {field}: not a bare host name: {hosts}",
    "check_unused": "refused: {path}: {field} has no effect with the kind {kind}: the kind {kind} takes it later, "
                    "when a repo needs it; remove it",
    "bad_variable": "refused: {path}: {field}: {value!r}: {problem}",
    "check_unset": "note: not set in the environment, so each check runs without them: {names}",
    "git_changed": "a check changed a closed part of the git folder of the clone: {parts}; no git command of the "
                   "program runs on the clone after it, and a person looks at it",
    "no_root": "refused: the clone is not a folder: {path}",
    "inside": "refused: the folder of the person is inside the work tree of the repo: {folder} is under {top}. "
              "Choose a folder beside the clone.",
    "toolchain_missing": cs.MSG["toolchain_missing"],
    "toolchain_marker": cs.MSG["toolchain_marker"],
    "no_token": "refused: no token of Claude in the environment: set ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN",
    "no_docker": "the tool is not on the path: {tool}",
    "no_runtime": "the sandbox runtime is not on the path: {tool}, of the package {package}",
    "no_claude": "the program claude is not on the search path of the person: the sandbox runtime starts it there",
    "built": "refused: no image {image} of the tool {tool} was built from this recipe of Charter: run "
             "charter-container build",
    "no_image": "the kind sandbox-runtime has no image: nothing to build",
    "bad_contract": "refused: the contract does not pass its checks: {errors}",
    "no_checks": "refused: {path} has no command in {field}: nothing to check",
    "check": "check: {command}",
    "check_pass": "check: {command}: pass",
    "check_fail": "check: {command}: fail (exit code {code})",
    "settings": "settings: {path}",
    "environment": "environment: {names}",
    "template": cs.MSG["template"],
    "written": "written: {path}",
}


def msg(message_id: str, **values: object) -> str:
    return MSG[message_id].format(**values)


class Refused(Exception):
    """A refusal: exit code 1, and nothing starts."""


# ---------------------------------------------------------------------------
# The contract and the folders
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Isolation:
    """The isolation of the contract of a person: its kind, its tool (the container tool, or `srt`), the hosts of the
    network of an agent, the more folders to read of the sandbox runtime, real paths, the name of the repo, and for
    a check step its hosts and the names of the variables of the person that it gets."""
    kind: str
    tool: str
    hosts: tuple[str, ...]
    read: tuple[str, ...]
    repo: str
    check_hosts: tuple[str, ...] = ()
    check_variables: tuple[str, ...] = ()


def kinds_text() -> str:
    return " or ".join(f'"{kind}"' for kind in KINDS)


def isolation_of(contract: Path) -> Isolation:
    """The isolation of the contract of a person, or a refusal with one line that names its field."""
    data = cc.load_toml(contract)
    if not cc.is_person(data):
        raise Refused(msg("not_person", path=contract, table=cc.TABLE_PERSON))
    old = data.get(TABLE_OLD)
    if isinstance(old, dict) and KEY_OLD in old:
        raise Refused(msg("old_hosts", path=contract, old=OLD_HOSTS, field=FIELD_HOSTS))
    table = data.get(TABLE_ISOLATION)
    table = table if isinstance(table, dict) else {}
    kind = table.get(KEY_KIND, DEFAULT_KIND)
    if kind not in KINDS:
        raise Refused(msg("bad_kind", path=contract, field=FIELD_KIND, kinds=kinds_text(), value=kind))
    if KEY_TOOL in table:
        tool = table[KEY_TOOL]
        if kind == KIND_SANDBOX:
            raise Refused(msg("tool_unused", path=contract, field=FIELD_TOOL, kind=kind))
        if not (isinstance(tool, str) and ONE_WORD.fullmatch(tool)):
            raise Refused(msg("bad_tool", path=contract, field=FIELD_TOOL, value=tool))
    read: list[str] = []
    if KEY_READ in table:
        if kind == KIND_CONTAINER:
            raise Refused(msg("read_unused", path=contract, field=FIELD_READ, kind=kind))
        values = table[KEY_READ]
        for value in values if isinstance(values, list) else [values]:
            if not (isinstance(value, str) and (value.startswith(HOME_PREFIX) or os.path.isabs(value))):
                raise Refused(msg("bad_read", path=contract, field=FIELD_READ, value=value))
            given = Path.home() / value[len(HOME_PREFIX):] if value.startswith(HOME_PREFIX) else Path(value)
            read.append(os.path.realpath(given))
    hosts = table.get(KEY_HOSTS)
    if not isinstance(hosts, list) or not hosts:
        raise Refused(msg("no_hosts", path=contract, field=FIELD_HOSTS))
    bad = [host for host in hosts if not (isinstance(host, str) and cc.BARE_HOST.fullmatch(host))]
    if bad:
        raise Refused(msg("bad_hosts", path=contract, field=FIELD_HOSTS, hosts=", ".join(repr(h) for h in bad)))
    check_hosts, check_variables = check_fields(contract, table, kind)
    repo = data.get(cc.TABLE_REPO)
    name = repo.get(cc.KEY_NAME) if isinstance(repo, dict) else None
    tool = RUNTIME if kind == KIND_SANDBOX else str(table.get(KEY_TOOL) or DEFAULT_TOOL)
    return Isolation(kind, tool, tuple(hosts), tuple(dict.fromkeys(read)), name if isinstance(name, str) else "",
                     check_hosts, check_variables)


def check_fields(contract: Path, table: dict, kind: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The hosts and the names of the variables of a check step, `isolation.check_hosts` and
    `isolation.check_variables`, or a refusal with one line that names the field: either with the kind container, a
    host that is not a bare name, or a name that the rule of the checker refuses (`cc.variable_problem`)."""
    found: list[tuple[str, ...]] = []
    for field, key in ((FIELD_CHECK_HOSTS, KEY_CHECK_HOSTS), (FIELD_CHECK_VARIABLES, KEY_CHECK_VARIABLES)):
        if key not in table:
            found.append(())
            continue
        if kind == KIND_CONTAINER:
            raise Refused(msg("check_unused", path=contract, field=field, kind=kind))
        values = table[key]
        values = values if isinstance(values, list) else [values]
        if key == KEY_CHECK_HOSTS:
            bad = [host for host in values if not (isinstance(host, str) and cc.BARE_HOST.fullmatch(host))]
            if bad:
                raise Refused(msg("bad_hosts", path=contract, field=field, hosts=", ".join(repr(h) for h in bad)))
        else:
            for value in values:
                problem = cc.variable_problem(value)
                if problem:
                    raise Refused(msg("bad_variable", path=contract, field=field, value=value, problem=problem))
        found.append(tuple(dict.fromkeys(values)))
    return found[0], found[1]


def unset_variables(isolation: Isolation) -> list[str]:
    """The names of `isolation.check_variables` that are not set in the environment of the person."""
    return [name for name in isolation.check_variables if name not in os.environ]


def say_unset(isolation: Isolation, out) -> None:
    """One line at the start of a command, when a named variable of a check is not set; the command goes on."""
    unset = unset_variables(isolation)
    if unset:
        print(msg("check_unset", names=", ".join(unset)), file=out, flush=True)


def check_user(isolation: Isolation) -> None:
    """The sandbox runtime runs the agent as the user that starts it: never as root, where Claude Code refuses to skip
    its permission prompts. The entry script of a container drops root itself."""
    if isolation.kind == KIND_SANDBOX and os.geteuid() == 0:
        raise Refused(msg("root"))


def check_folders(folder: Path, root: Path) -> None:
    """The clone is a folder, and the folder of the person is not the clone and is not inside it."""
    if not root.is_dir():
        raise Refused(msg("no_root", path=root))
    top = cp.work_tree(root)
    if cp.is_inside(folder, top) or cp.is_inside(folder, root.resolve()):
        raise Refused(msg("inside", folder=folder.resolve(), top=top))


def image_of(repo: str) -> str:
    """The name of the image of a repo: lower case letters, digits, dots, hyphens, and underscores."""
    name = re.sub(r"[^a-z0-9._-]+", "-", repo.lower()).strip("-._")
    return IMAGE_PREFIX + (name or "repo")


def tool_of(isolation: Isolation) -> str:
    """The tool of the kind, the container tool or `srt`, when it is on the search path; else the command cannot run."""
    if shutil.which(isolation.tool) is None:
        if isolation.kind == KIND_SANDBOX:
            raise cc.CannotRun(msg("no_runtime", tool=isolation.tool, package=RUNTIME_PACKAGE))
        raise cc.CannotRun(msg("no_docker", tool=isolation.tool))
    return isolation.tool


def runtime_version() -> str:
    """The version that `srt --version` gives, its first line, for the record of a run."""
    try:
        result = subprocess.run(list(RUNTIME_VERSION), capture_output=True, text=True, check=False,
                                stdin=subprocess.DEVNULL)
    except OSError as e:
        raise cc.CannotRun(msg("no_runtime", tool=f"{RUNTIME}: {e}", package=RUNTIME_PACKAGE))
    lines = result.stdout.strip().splitlines()
    return lines[0].strip() if result.returncode == 0 and lines else ""


# ---------------------------------------------------------------------------
# The recipe and the commands
# ---------------------------------------------------------------------------


def toolchain_steps(path: Path | None) -> str:
    """The steps of the toolchain file as they are, or a refusal. No file gives no step."""
    if path is None:
        return ""
    if not path.is_file():
        raise Refused(msg("toolchain_missing", path=path))
    lines = path.read_text().splitlines()
    for line in lines:
        if line.strip() in TOOLCHAIN_MARKERS:
            raise Refused(msg("toolchain_marker", path=path, line=line.strip()))
    return "".join(f"{line}\n" for line in lines)


def template(name: str) -> str:
    path = RECIPE_TEMPLATES / name
    if not path.is_file():
        raise cc.CannotRun(msg("template", path=path))
    return path.read_text()


def write_recipe(folder: Path, toolchain: str, out) -> Path:
    """Write the recipe into container/ of the folder of the person. The text of the toolchain is data."""
    texts = {DOCKERFILE: cs.PercentTemplate(template(DOCKERFILE)).substitute({TOOLCHAIN_VALUE: toolchain})}
    texts.update({name: template(name) for name in SCRIPTS})
    recipe = folder / RECIPE_DIR
    recipe.mkdir(parents=True, exist_ok=True)
    for name, text in texts.items():
        path = recipe / name
        path.write_text(text)
        if name in SCRIPTS:
            path.chmod(0o755)
        print(msg("written", path=path), file=out)
    return recipe


def recipe_hash() -> str:
    """The SHA-256 of the three templates of the recipe: the Dockerfile as the template has it, before the steps of the
    toolchain go in, and the two scripts, each with its name. The steps of the toolchain are not in it."""
    digest = hashlib.sha256()
    for name in (DOCKERFILE, *SCRIPTS):
        for part in (name, template(name)):
            digest.update(part.encode())
            digest.update(b"\0")
    return digest.hexdigest()


def built_values(isolation: Isolation) -> dict[str, str]:
    return dict(zip(BUILT_KEYS, (isolation.tool, image_of(isolation.repo), recipe_hash())))


def record_build(folder: Path, isolation: Isolation) -> Path:
    """Write the record of a build into the folder of the person, after a build that ended with exit code 0."""
    path = folder / BUILT_FILE
    path.write_text(json.dumps(built_values(isolation), indent=2) + "\n")
    return path


def check_built(folder: Path, isolation: Isolation) -> None:
    """The kind container: the record of the build names the tool of the contract, the image of the repo, and the hash
    of the templates of this version of Charter, or a refusal with one line. The kind sandbox-runtime has no image."""
    if isolation.kind != KIND_CONTAINER:
        return
    values = built_values(isolation)
    try:
        data = json.loads((folder / BUILT_FILE).read_text())
    except (OSError, ValueError):
        data = None
    if not isinstance(data, dict) or any(data.get(key) != value for key, value in values.items()):
        raise Refused(msg("built", image=values["image"], tool=isolation.tool))


def build_command(tool: str, image: str, recipe: Path) -> list[str]:
    return [tool, "build", "--tag", image, str(recipe)]


def run_command(tool: str, image: str, root: Path, hosts: list[str], tokens: list[str], claude_args: list[str],
                tty: bool, git_read_only: bool = False, clone_read_only: bool = False,
                mounts: tuple[tuple[Path, str], ...] = ()) -> list[str]:
    """The command of one agent in a fresh container: the clone is the one mount, the firewall gets its two
    capabilities and the hosts, and each token of Claude goes in by its name only. With `git_read_only`, the option
    of a local run, the `.git` folder of the clone is mounted a second time, read only, over its place in the clone.
    With `clone_read_only`, the option of the review of a local run, the clone is mounted read only, and each of
    `mounts`, a folder and its place in the container, is one more mount, read only."""
    command = [tool, "run", "--rm", "--interactive"]
    if tty:
        command.append("--tty")
    command += ["--mount", f"type=bind,source={root.resolve()},target={WORKSPACE}" + (READ_ONLY if clone_read_only else "")]
    if git_read_only:
        command += ["--mount", f"type=bind,source={root.resolve() / GIT_DIR},target={WORKSPACE}/{GIT_DIR}{READ_ONLY}"]
    for source, target in mounts:
        command += ["--mount", f"type=bind,source={Path(source).resolve()},target={target}{READ_ONLY}"]
    command += ["--workdir", WORKSPACE]
    for capability in CAPABILITIES:
        command += ["--cap-add", capability]
    command += ["--env", f"{HOSTS_VARIABLE}={' '.join(hosts)}"]
    for name in tokens:
        command += ["--env", name]
    return [*command, image, *claude_args]


class Launch(typing.NamedTuple):
    """One step, ready to start: its command, its environment (None: the environment of the program), its current
    folder (None: the current folder of the program), and, for the sandbox runtime, its settings and a process group
    of its own, which ends with the step."""
    command: list[str]
    env: dict[str, str] | None = None
    cwd: Path | None = None
    settings: dict | None = None
    group: bool = False


def group_alive(group: int) -> bool:
    try:
        os.killpg(group, 0)
    except ProcessLookupError:
        return False
    except PermissionError:          # the group id is no longer one of the processes of this user
        return False
    return True


def end_group(process: subprocess.Popen) -> None:
    """The end of each process of the group of a step that still runs: SIGTERM, then SIGKILL after a short wait. A
    process that made a session of its own is in no group of the step, and stays."""
    group = process.pid
    for sig in (signal.SIGTERM, signal.SIGKILL):
        if not group_alive(group):
            break
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(group, sig)
        deadline = time.monotonic() + GROUP_END_SECONDS
        while time.monotonic() < deadline:
            process.poll()
            if not group_alive(group):
                break
            time.sleep(GROUP_POLL_SECONDS)
    process.wait()


def run_launch(launch: Launch, stdin=subprocess.DEVNULL, stdout=None, stderr=None, capture_output: bool = False,
               text: bool = False) -> subprocess.CompletedProcess:
    """One step run to its end. With `group`, the step gets a process group of its own, and its end, normal, failed,
    or by an exception such as the signal that ends the program, ends each process of that group, also one that the
    step left in the background; the output is read until that end, so such a process cannot hold it open."""
    if capture_output:
        stdout = stderr = subprocess.PIPE
    process = subprocess.Popen(launch.command, env=launch.env, cwd=launch.cwd, stdin=stdin, stdout=stdout,
                               stderr=stderr, text=text, start_new_session=launch.group)
    read: dict[str, object] = {}
    readers = [threading.Thread(target=lambda name, stream: read.__setitem__(name, stream.read()), args=(name, stream),
                                daemon=True)
               for name, stream in (("out", process.stdout), ("err", process.stderr)) if stream is not None]
    for reader in readers:
        reader.start()
    wait_step(launch, process)
    for reader in readers:
        reader.join()
    return subprocess.CompletedProcess(launch.command, process.returncode, read.get("out"), read.get("err"))


def wait_step(launch: Launch, process: subprocess.Popen) -> None:
    """The end of a started step: its wait, and with `group` the end of each process of its group, also on an exception
    such as the signal that ends the program. Without a group, an exception kills the one process."""
    try:
        process.wait()
    except BaseException:
        if not launch.group:
            process.kill()
            process.wait()
        raise
    finally:
        if launch.group:
            end_group(process)


def run_streamed(launch: Launch, out) -> subprocess.CompletedProcess:
    """One step of a check run to its end, with its error output joined into its standard output: one stream, in the
    order of the events. Each line goes to `out`, flushed, when the command writes it; a last line with no line break
    too. The end is that of `run_launch`: with `group`, each process of the group ends before the reader stops, so a
    process that the step left in the background cannot hold the stream open. Returns the exit code and the whole
    output, in `stdout`. The one function of the check of `charter-local` and of `checks`."""
    process = subprocess.Popen(launch.command, env=launch.env, cwd=launch.cwd, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=launch.group)
    lines: list[str] = []
    shown = [True]

    def read() -> None:
        # A failed write, such as a closed standard output, stops the showing, not the reading: the pipe stays
        # drained to its end, so the step cannot block on a full pipe.
        for raw in iter(process.stdout.readline, b""):
            line = raw.decode(errors="replace")
            lines.append(line)
            if shown[0]:
                try:
                    out.write(line)
                    out.flush()
                except (OSError, ValueError):
                    shown[0] = False
        process.stdout.close()

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    wait_step(launch, process)
    reader.join()
    return subprocess.CompletedProcess(launch.command, process.returncode, "".join(lines), None)


def interrupted(signum: int, frame: object) -> None:
    """SIGTERM ends the program as a Ctrl-C does, so the end of each step runs first."""
    raise KeyboardInterrupt


def claude_folders(search_path: str) -> list[str]:
    """The folders of the program `claude` that the sandbox opens for reads: the folder where the search path finds
    it, and the folder of each link on the way to the program itself, as real paths."""
    found = shutil.which(CLAUDE, path=search_path)
    if found is None:
        raise cc.CannotRun(msg("no_claude"))
    path, folders = os.path.abspath(found), []
    for _ in range(LINK_LIMIT):
        folders.append(os.path.realpath(os.path.dirname(path)))
        if not os.path.islink(path):
            break
        path = os.path.normpath(os.path.join(os.path.dirname(path), os.readlink(path)))
    folders.append(os.path.dirname(os.path.realpath(found)))
    return list(dict.fromkeys(folders))


def settings_of(isolation: Isolation, root: Path, folder: Path, step: Path, claude: list[str], check: bool,
                review: Path | None) -> dict:
    """The settings of the sandbox runtime for one step. Reads: closed for the home folders, the other volumes, the
    temporary folders, and the folder of the person; open again for the clone, the folder of the step, the folders of
    `claude`, `isolation.read`, and the review folder of a reviewer. Writes: the clone and the folder of the step, the
    folder of the step only for a reviewer; never `.git` of the clone, the shared temporary folder of the runtime, or
    the settings file of the step. A check with hosts for checks can write the parts of `.git` that a fetch writes;
    the parts of `GIT_CLOSED` stay closed (`git_open`).
    The network: the hosts of the contract; for a check, the hosts for checks, none without them."""
    clone = root.resolve()
    reads = [str(clone), str(step), *claude, *isolation.read, *([str(review.resolve())] if review else [])]
    writes = [str(step)] if review else [str(clone), str(step)]
    git = ([str(clone / GIT_DIR / part) for part in GIT_CLOSED] if check and git_open(isolation, root)
           else [str(clone / GIT_DIR)])
    return {
        "network": {"allowedDomains": list(isolation.check_hosts) if check else list(isolation.hosts),
                    "deniedDomains": []},
        "filesystem": {
            "denyRead": [*CLOSED_READS, str(folder.resolve())],
            "allowRead": list(dict.fromkeys(reads)),
            "allowWrite": writes,
            "denyWrite": [*git, *SHARED_TMP, str(step / SETTINGS_FILE)],
        },
    }


def git_open(isolation: Isolation, root: Path) -> bool:
    """A check step can write the parts of `.git` that a fetch writes: the kind sandbox-runtime, hosts for checks, and
    a `.git` of the clone that is a folder, not a link or a file that names another place."""
    path = root.resolve() / GIT_DIR
    return (isolation.kind == KIND_SANDBOX and bool(isolation.check_hosts) and path.is_dir()
            and not path.is_symlink())


class GitChanged(Exception):
    """A check changed a closed part of the `.git` folder of the clone; the reason names the parts."""


def entry_of(path: Path) -> tuple | None:
    """The state of one entry, read as a file only, with no git command: None when absent; the target of a link; the
    mode of a folder; the mode and the hash of a regular file; the mode of another kind of entry, which is not read."""
    try:
        status = os.lstat(path)
    except FileNotFoundError:
        return None
    except OSError as e:
        return ("error", e.errno)
    if stat.S_ISLNK(status.st_mode):
        return ("link", os.readlink(path))
    if stat.S_ISDIR(status.st_mode):
        return ("dir", status.st_mode)
    if not stat.S_ISREG(status.st_mode):
        return ("other", status.st_mode)
    digest = hashlib.sha256()
    try:
        with open(path, "rb") as each:
            for chunk in iter(lambda: each.read(1 << 16), b""):
                digest.update(chunk)
    except OSError as e:
        return ("error", e.errno)
    return ("file", status.st_mode, digest.hexdigest())


def git_state(root: Path) -> dict[str, object]:
    """The state of the closed parts of the `.git` folder of the clone, by part, read as files only: the files of
    `GIT_PROOF_FILES`, each entry under the folders of `GIT_PROOF_TREES` (no link is followed), and each local branch
    with its value (`branches_of`)."""
    git = root.resolve() / GIT_DIR
    state: dict[str, object] = {name: entry_of(git / name) for name in GIT_PROOF_FILES}
    for tree in GIT_PROOF_TREES:
        top_entry = state[tree] = entry_of(git / tree)
        if tree == LOCAL_BRANCHES.rstrip("/") or not (isinstance(top_entry, tuple) and top_entry[0] == "dir"):
            continue
        for top, folders, files in os.walk(git / tree):
            for name in [*folders, *files]:
                path = Path(top) / name
                state[path.relative_to(git).as_posix()] = entry_of(path)
    state.update(branches_of(git))
    return state


def branches_of(git: Path) -> dict[str, object]:
    """Each local branch of the `.git` folder and its value, read as files only: the lines of `refs/heads/` of
    `packed-refs`, then each file under `refs/heads/`, which wins over its line. A branch that moves from its file into
    `packed-refs` with the same commit, as the upkeep of git after a fetch does, keeps its value; a link, or an entry
    that is not a file, is a value of its own."""
    branches: dict[str, object] = {}
    try:
        text = (git / PACKED_REFS).read_bytes().decode(errors="replace")
    except FileNotFoundError:
        text = ""
    except OSError as e:
        branches[PACKED_REFS] = ("error", e.errno)
        text = ""
    for line in text.splitlines():
        value, _, name = line.partition(" ")
        if name.startswith(LOCAL_BRANCHES) and not line.startswith(("#", "^")):
            branches[name] = ("ref", value.strip())
    heads = git / LOCAL_BRANCHES
    if heads.is_dir() and not heads.is_symlink():
        for top, folders, files in os.walk(heads):
            for name in [*folders, *files]:
                path = Path(top) / name
                entry = entry_of(path)
                if isinstance(entry, tuple) and entry[0] == "dir":
                    continue
                if isinstance(entry, tuple) and entry[0] == "file":
                    try:
                        entry = ("ref", path.read_bytes().decode(errors="replace").strip())
                    except OSError as e:
                        entry = ("error", e.errno)
                branches[path.relative_to(git).as_posix()] = entry
    return branches


def git_changed(before: dict[str, object], after: dict[str, object]) -> str | None:
    """The reason of a stop, which names the changed parts, or None when no closed part changed."""
    changed = [key for key in sorted(set(before) | set(after)) if before.get(key) != after.get(key)]
    if not changed:
        return None
    parts = [f".git/{key}" for key in changed]
    more = len(parts) - CHANGED_NAMED
    named = ", ".join(parts[:CHANGED_NAMED]) + (f", and {more} more" if more > 0 else "")
    return msg("git_changed", parts=named)


def environment_of(step: Path, tokens: list[str], variables: tuple[str, ...] = ()) -> dict[str, str]:
    """The new environment of a step: the search path and the language of the person, the home folder of the step,
    the settings folder of Claude and the temporary folder of Claude Code inside it, each token of Claude of
    `tokens`, and for a check each variable of `variables`, `isolation.check_variables`, that the person has set. No
    other variable of the person goes in."""
    env = {name: os.environ[name] for name in PERSON_VARIABLES if os.environ.get(name)}
    env.setdefault(PERSON_VARIABLES[0], os.defpath)
    home = step / STEP_HOME
    env.update({ENV_HOME: str(home), ENV_CONFIG: str(home / CLAUDE_CONFIG), ENV_CLAUDE_TMP: str(home / CLAUDE_TMP)})
    env.update({name: os.environ[name] for name in tokens if os.environ.get(name)})
    env.update({name: os.environ[name] for name in variables if name in os.environ})
    return env


def inner_command(root: Path, step: Path, args: list[str]) -> str:
    """The command string inside the sandbox: into the clone, `TMPDIR` to the temporary folder of the step, then
    `claude ARGS`, or `sh -c COMMAND` for a check. The runtime sets `TMPDIR` to its shared folder; the string sets it
    again, so no file of the repo stays there."""
    program = [SHELL, "-c", args[1]] if args[:1] == [CHECK_ARG] else [CLAUDE, *args]
    return (f"cd {shlex.quote(str(root.resolve()))} && export {ENV_TMPDIR}={shlex.quote(str(step / STEP_TMP))} && "
            f"exec {shlex.join(program)}")


def new_step(folder: Path) -> Path:
    """The path of a new folder of a step under `steps/` of the folder of the person."""
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    return folder.resolve() / STEPS_DIR / f"{stamp}-{os.getpid()}"


@contextlib.contextmanager
def sandbox(isolation: Isolation, root: Path, folder: Path, args: list[str], tokens: list[str],
            review: Path | None = None, create: bool = True) -> typing.Iterator[Launch]:
    """One step in the sandbox runtime: an agent, `claude ARGS`; a check, `--check COMMAND`, with no token, and only
    the hosts and the variables of a check; or a reviewer, with `review`, its folder open for reads only and the clone closed for writes. The folder of
    the step, with its home folder, its temporary folder, and its settings file, is made, and at the end removed, also
    when the step fails. With no `create`, for --print, no folder is made."""
    check_user(isolation)
    check = args[:1] == [CHECK_ARG]
    claude = [] if check else claude_folders(os.environ.get(PERSON_VARIABLES[0]) or os.defpath)
    step = new_step(folder)
    settings = settings_of(isolation, root, folder, step, claude, check, review)
    path = step / SETTINGS_FILE
    command = [isolation.tool, "--settings", str(path), "-c", inner_command(root, step, args)]
    env = environment_of(step, [] if check else tokens, isolation.check_variables if check else ())
    if not create:
        yield Launch(command, env, root.resolve(), settings, group=True)
        return
    try:
        for each in (step / STEP_HOME / CLAUDE_CONFIG, step / STEP_HOME / CLAUDE_TMP, step / STEP_TMP):
            each.mkdir(parents=True)
        path.write_text(json.dumps(settings, indent=2) + "\n")
        yield Launch(command, env, root.resolve(), settings, group=True)
    finally:
        shutil.rmtree(step, ignore_errors=True)
        with contextlib.suppress(OSError):
            step.parent.rmdir()          # `steps/` goes when no other step is in it


@contextlib.contextmanager
def check_step(isolation: Isolation, root: Path, folder: Path, command: str,
               create: bool = True) -> typing.Iterator[Launch]:
    """The step of one check command, the one function of `charter-local` and of `checks`: no token of Claude, and the
    `.git` folder of the clone closed for writes. The kind `container`: a fresh container of the image of the repo,
    `--check COMMAND`. The kind `sandbox-runtime`: `srt` with a folder of a step of its own, the hosts for checks and
    no other host, the named variables, and `sh -c COMMAND` in the clone; with no `create`, for --print, no folder is
    made. With hosts for checks, the parts of `.git` that a fetch writes are open, and after the step, also when it
    fails, the program compares the closed parts with their state before it, by reading files only: a change raises
    `GitChanged` with the reason, before any git command of the program."""
    args = [CHECK_ARG, command]
    if isolation.kind == KIND_CONTAINER:
        yield Launch(run_command(isolation.tool, image_of(isolation.repo), root, list(isolation.hosts), [], args,
                                 tty=False, git_read_only=True))
        return
    before = git_state(root) if create and git_open(isolation, root) else None
    try:
        with sandbox(isolation, root, folder, args, [], create=create) as launch:
            yield launch
    except BaseException as first:
        # The change of a closed part stops the run, and its reason names the first error of the step, chained to it.
        reason = git_changed(before, git_state(root)) if before is not None else None
        if reason:
            raise GitChanged(f"{reason}; first: {type(first).__name__}: {first}") from first
        raise
    reason = git_changed(before, git_state(root)) if before is not None else None
    if reason:
        raise GitChanged(reason)


def emit_command(command: list[str], out) -> None:
    print("\n".join(command), file=out)


def emit_launch(launch: Launch, out) -> None:
    """The command, one argument per line; for the sandbox runtime, then the settings and the names of the
    environment, never a value."""
    emit_command(launch.command, out)
    if launch.settings is not None:
        print(f"\n{json.dumps(launch.settings, indent=2)}\n", file=out)
        print(msg("environment", names=" ".join(sorted(launch.env or {}))), file=out)


def execute(launch: Launch, tool: str) -> int:
    try:
        return run_launch(launch, stdin=None).returncode
    except OSError as e:
        raise cc.CannotRun(msg("no_docker", tool=f"{tool}: {e}"))


def build(args: argparse.Namespace, out) -> int:
    isolation = isolation_of(args.contract)
    folder = args.contract.resolve().parent
    check_folders(folder, args.root)
    if isolation.kind == KIND_SANDBOX:
        print(msg("no_image"), file=out)
        return cc.PASS
    toolchain = toolchain_steps(args.toolchain)
    tool = isolation.tool if args.print else tool_of(isolation)
    recipe = write_recipe(folder, toolchain, sys.stderr if args.print else out)
    command = build_command(tool, image_of(isolation.repo), recipe)
    if args.print:
        emit_command(command, out)
        return cc.PASS
    code = execute(Launch(command), tool)
    if code == cc.PASS:
        record_build(folder, isolation)
    return code


def run(args: argparse.Namespace, claude_args: list[str], out) -> int:
    isolation = isolation_of(args.contract)
    folder = args.contract.resolve().parent
    check_folders(folder, args.root)
    check_user(isolation)
    tokens = [name for name in CLAUDE_TOKENS if os.environ.get(name)]
    if not tokens:
        raise Refused(msg("no_token"))
    tool = isolation.tool if args.print else tool_of(isolation)
    if not args.print:
        check_built(folder, isolation)
    if isolation.kind == KIND_SANDBOX:
        with sandbox(isolation, args.root, folder, claude_args, tokens, create=not args.print) as launch:
            if args.print:
                emit_launch(launch, out)
                return cc.PASS
            return execute(launch, tool)
    command = run_command(tool, image_of(isolation.repo), args.root, list(isolation.hosts), tokens, claude_args,
                          tty=not args.print and sys.stdin.isatty() and sys.stdout.isatty())
    if args.print:
        emit_command(command, out)
        return cc.PASS
    return execute(Launch(command), tool)


def check_commands(contract: Path) -> list[str]:
    """The commands of `checks.quality` of the effective contract, as `charter-local` reads it at its start, or a
    refusal: a contract that fails its checks, or one with no command."""
    effective = cc.effective_contract(contract, cc.DEFAULT_SCHEMA, None, cc.DEFAULT_CACHE_DIR)
    if effective.failures:
        raise Refused(msg("bad_contract", errors="; ".join(effective.failures)))
    commands = [str(c) for c in effective.values.get(FIELD_CHECKS, []) or []]
    if not commands:
        raise Refused(msg("no_checks", path=contract, field=FIELD_CHECKS))
    return commands


def checks(args: argparse.Namespace, out) -> int:
    """Each command of `checks.quality` in a fresh step of the isolation of a check, one after the other; a failed
    command does not stop the others. No token, no code host, no git command: the clone stays as it is, but for the
    files that a command writes. The exit code of the first failed command, else 0."""
    isolation = isolation_of(args.contract)
    commands = check_commands(args.contract)
    folder = args.contract.resolve().parent
    check_folders(folder, args.root)
    check_user(isolation)
    tool = isolation.tool if args.print else tool_of(isolation)
    if not args.print:
        check_built(folder, isolation)
    say_unset(isolation, out)
    first = cc.PASS
    for command in commands:
        print(msg("check", command=command), file=out, flush=True)
        try:
            with check_step(isolation, args.root, folder, command, create=not args.print) as launch:
                if args.print:
                    emit_launch(launch, out)
                    continue
                try:
                    result = run_streamed(launch, out)
                except OSError as e:
                    raise cc.CannotRun(msg("no_docker", tool=f"{tool}: {e}"))
        except GitChanged as e:
            print(f"\ncheck: {command}: {e}", file=out, flush=True)
            return cc.FAIL
        if result.stdout and not result.stdout.endswith("\n"):
            out.write("\n")          # the line of the result starts on a line of its own
        if result.returncode == 0:
            print(msg("check_pass", command=command), file=out, flush=True)
        else:
            print(msg("check_fail", command=command, code=result.returncode), file=out, flush=True)
            first = first or result.returncode
    return first


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    claude_args: list[str] = []
    if ARGS_SEPARATOR in argv:
        at = argv.index(ARGS_SEPARATOR)
        argv, claude_args = argv[:at], argv[at + 1:]
    parser = argparse.ArgumentParser(prog="charter_container", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--contract", type=Path, default=Path(cs.CONTRACT_FILE),
                        help="the contract of the person; default: charter.toml")
    parser.add_argument("--root", type=Path, required=True, help="the local clone of the repo")
    sub = parser.add_subparsers(dest="command", required=True)
    build_parser = sub.add_parser(CMD_BUILD, help="the kind container: write the recipe into the folder of the person "
                                                  "and build the image; the kind sandbox-runtime has no image")
    build_parser.add_argument("--toolchain", type=Path, metavar="FILE",
                              help="the steps of the Dockerfile that install the tools of the repo")
    build_parser.add_argument("--print", action="store_true", help="print the command and run nothing")
    run_parser = sub.add_parser(CMD_RUN, help="start one agent in the isolation of the contract; the arguments after "
                                              "-- go to claude")
    run_parser.add_argument("--print", action="store_true", help="print the command and run nothing")
    checks_parser = sub.add_parser(CMD_CHECKS, help="run only the commands of checks.quality, each in a fresh step of "
                                                    "the isolation of a check: no agent, no token, no code host, and "
                                                    "no change of a branch")
    checks_parser.add_argument("--print", action="store_true", help="print the step of each command and run nothing")
    args = parser.parse_args(argv)
    if args.command in (CMD_BUILD, CMD_CHECKS) and claude_args:
        parser.error(f"{args.command} takes no arguments after --")
    previous = None
    if threading.current_thread() is threading.main_thread():
        previous = signal.signal(signal.SIGTERM, interrupted)
    try:
        if args.command == CMD_BUILD:
            return build(args, sys.stdout)
        if args.command == CMD_CHECKS:
            return checks(args, sys.stdout)
        return run(args, claude_args, sys.stdout)
    except KeyboardInterrupt:
        return INTERRUPTED
    except Refused as e:
        print(str(e))
        return cc.FAIL
    except cc.CannotRun as e:
        cc.emit(cc.OUT_CANNOT_RUN, str(e))
        return cc.CANNOT_RUN
    finally:
        if previous is not None:
            signal.signal(signal.SIGTERM, previous)


if __name__ == "__main__":
    sys.exit(main())
