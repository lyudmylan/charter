#!/usr/bin/env python3
"""The container of a local run: an agent with no person present works in a fresh container that holds the clone of
the repo and no file of Charter, and its network reaches only the hosts of the contract of the person. Python 3.11
or later, standard library only.

  charter-container --contract FILE --root CLONE build [--toolchain FILE] [--print]
  charter-container --contract FILE --root CLONE run [--print] [-- ARGS...]

`build` writes the recipe of the image into the folder of the person, under `container/`, with the steps of the
toolchain file between the two marker lines, and builds the image with `docker`. It writes no file into the clone.

`run` starts one agent, `claude ARGS...`, in a fresh container of that image: the container is removed at its end,
the clone is its one mount, at /workspace, and the firewall of the image refuses each connection except to the
hosts of `container.hosts`. The token of Claude comes from the environment of the person, by its name only:
ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN. No token of the code host goes in.

With --print, a subcommand prints the command of the container tool, one argument per line, and runs nothing.

It refuses, and starts nothing: a contract with no [person], a contract with no or an empty container.hosts or a
host that is not a bare name, a folder of the person that is the clone or inside it, a root that is no folder, a
toolchain file with a marker line, and a run with no token of Claude.

Exit codes: 0 done, 1 refused, 2 the command could not run; else the exit code of the container tool.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402
import charter_person as cp  # noqa: E402
import charter_setup as cs  # noqa: E402

# ---------------------------------------------------------------------------
# Configuration. Every name, path, and message lives here, once.
# ---------------------------------------------------------------------------

DOCKER = "docker"
RECIPE_TEMPLATES = cs.TEMPLATES / "container"
RECIPE_DIR = "container"
DOCKERFILE = "Dockerfile"
# The files of the recipe: the Dockerfile, with the block of the toolchain, and the two scripts that the image copies.
SCRIPTS = ("init-firewall.sh", "entry.sh")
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
CLAUDE_TOKENS = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN")
FIELD_HOSTS = "container.hosts"
TABLE_CONTAINER, KEY_HOSTS = FIELD_HOSTS.split(".")
CMD_BUILD, CMD_RUN = "build", "run"
ARGS_SEPARATOR = "--"

MSG = {
    "not_person": "refused: {path} is not the contract of a person: it has no [{table}]",
    "no_hosts": "refused: {path} has no hosts in {field}: the network of the container would reach no host. "
                "Add the host of the model, api.anthropic.com, and the hosts of the tools of the repo.",
    "bad_hosts": "refused: {path}: {field}: not a bare host name: {hosts}",
    "no_root": "refused: the clone is not a folder: {path}",
    "inside": "refused: the folder of the person is inside the work tree of the repo: {folder} is under {top}. "
              "Choose a folder beside the clone.",
    "toolchain_missing": cs.MSG["toolchain_missing"],
    "toolchain_marker": cs.MSG["toolchain_marker"],
    "no_token": "refused: no token of Claude in the environment: set ANTHROPIC_API_KEY or CLAUDE_CODE_OAUTH_TOKEN",
    "no_docker": "the container tool is not on the path: {tool}",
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


def hosts_of(contract: Path) -> tuple[str, list[str]]:
    """The name of the repo and the hosts of the contract of a person, or a refusal."""
    data = cc.load_toml(contract)
    if not cc.is_person(data):
        raise Refused(msg("not_person", path=contract, table=cc.TABLE_PERSON))
    table = data.get(TABLE_CONTAINER)
    hosts = table.get(KEY_HOSTS) if isinstance(table, dict) else None
    if not isinstance(hosts, list) or not hosts:
        raise Refused(msg("no_hosts", path=contract, field=FIELD_HOSTS))
    bad = [host for host in hosts if not (isinstance(host, str) and cc.BARE_HOST.fullmatch(host))]
    if bad:
        raise Refused(msg("bad_hosts", path=contract, field=FIELD_HOSTS, hosts=", ".join(repr(h) for h in bad)))
    repo = data.get(cc.TABLE_REPO)
    name = repo.get(cc.KEY_NAME) if isinstance(repo, dict) else None
    return (name if isinstance(name, str) else ""), hosts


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


def docker() -> str:
    path = shutil.which(DOCKER)
    if path is None:
        raise cc.CannotRun(msg("no_docker", tool=DOCKER))
    return DOCKER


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
    command += ["--security-opt", "no-new-privileges", "--env", f"{HOSTS_VARIABLE}={' '.join(hosts)}"]
    for name in tokens:
        command += ["--env", name]
    return [*command, image, *claude_args]


def emit_command(command: list[str], out) -> None:
    print("\n".join(command), file=out)


def execute(command: list[str]) -> int:
    try:
        return subprocess.run(command, check=False).returncode
    except OSError as e:
        raise cc.CannotRun(msg("no_docker", tool=f"{DOCKER}: {e}"))


def build(args: argparse.Namespace, out) -> int:
    repo, _ = hosts_of(args.contract)
    folder = args.contract.resolve().parent
    check_folders(folder, args.root)
    toolchain = toolchain_steps(args.toolchain)
    tool = DOCKER if args.print else docker()
    recipe = write_recipe(folder, toolchain, sys.stderr if args.print else out)
    command = build_command(tool, image_of(repo), recipe)
    if args.print:
        emit_command(command, out)
        return cc.PASS
    return execute(command)


def run(args: argparse.Namespace, claude_args: list[str], out) -> int:
    repo, hosts = hosts_of(args.contract)
    check_folders(args.contract.resolve().parent, args.root)
    tokens = [name for name in CLAUDE_TOKENS if os.environ.get(name)]
    if not tokens:
        raise Refused(msg("no_token"))
    tool = DOCKER if args.print else docker()
    command = run_command(tool, image_of(repo), args.root, hosts, tokens, claude_args,
                          tty=not args.print and sys.stdin.isatty() and sys.stdout.isatty())
    if args.print:
        emit_command(command, out)
        return cc.PASS
    return execute(command)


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
    build_parser = sub.add_parser(CMD_BUILD, help="write the recipe into the folder of the person and build the image")
    build_parser.add_argument("--toolchain", type=Path, metavar="FILE",
                              help="the steps of the Dockerfile that install the tools of the repo")
    build_parser.add_argument("--print", action="store_true", help="print the command and run nothing")
    run_parser = sub.add_parser(CMD_RUN, help="start one agent in a fresh container; the arguments after -- go to claude")
    run_parser.add_argument("--print", action="store_true", help="print the command and run nothing")
    args = parser.parse_args(argv)
    if args.command == CMD_BUILD and claude_args:
        parser.error("build takes no arguments after --")
    try:
        if args.command == CMD_BUILD:
            return build(args, sys.stdout)
        return run(args, claude_args, sys.stdout)
    except Refused as e:
        print(str(e))
        return cc.FAIL
    except cc.CannotRun as e:
        cc.emit(cc.OUT_CANNOT_RUN, str(e))
        return cc.CANNOT_RUN


if __name__ == "__main__":
    sys.exit(main())
