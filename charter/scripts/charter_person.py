#!/usr/bin/env python3
"""Set the factory up for a repo that Charter does not control: one command writes the folder of a person beside
the local clone of the repo. Python 3.11 or later, standard library only.

  charter-person --folder DIR --repo NAME --person LOGIN --quality COMMAND [--quality COMMAND]...
                 [--target CLONE] [--branch NAME] [--instructions FILE]... [--isolation KIND]
                 [--goal-heading LINE] [--checks-heading LINE] [--out-of-scope-heading LINE]

The folder gets the contract of the person, `charter.toml`, and an empty folder `records/` for the records of the
runs. The clone gets no file: its work tree and its index stay as they are. Each value comes from a flag; when a
required flag is missing and the terminal is interactive, the command asks.

The table `[isolation]` of the contract names the isolation of a local run, with the host of the model in
`isolation.hosts`: the kind `sandbox-runtime`, the sandbox runtime of Anthropic, or with `--isolation container` the
kind `container`, a container tool.

The table `[issue]` of the contract names the heading lines of a ready issue of a local run: `--goal-heading`,
`--checks-heading`, and `--out-of-scope-heading`, each a whole heading line with its level, such as `### Done when`;
without an option, `## Goal`, `## Acceptance checks`, and `## Out of scope`. The command asks no question for them.

It refuses, and writes nothing, when the folder is the work tree of the clone or is inside it, when the folder
holds the contract of another repo, when an instruction file is not a path relative to the clone, or when a heading
is not of the form of a heading line: one to six `#`, one space, and a name, on one line. When the
folder holds the contract of the same repo, it writes nothing and says that the folder is set up already, and that
the options, the headings among them, change nothing in that contract.

Exit codes: 0 done or set up already, 1 refused, 2 the command could not run.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402
import charter_setup as cs  # noqa: E402

# ---------------------------------------------------------------------------
# Configuration. Every name, path, and message lives here, once.
# ---------------------------------------------------------------------------

TEMPLATE = "person.toml"
CONTRACT_FILE = cs.CONTRACT_FILE
RECORDS_DIR = "records"
DEFAULT_BRANCH = "main"
# The kinds of the isolation of a local run, and the kind of a new contract: the sandbox runtime.
ISOLATION_KINDS = cc.ISOLATION_KINDS
DEFAULT_ISOLATION = ISOLATION_KINDS[0]
GIT_TOP_LEVEL = [cc.GIT, "-c", "core.hooksPath=/dev/null", "rev-parse", "--show-toplevel"]   # no hook of the clone

# flag -> the question for the interactive mode. The order is the order of the questions.
# flag -> the field of `[issue]` that it gives; no question asks for it.
HEADING_FLAGS = {"goal_heading": "issue.goal", "checks_heading": "issue.checks",
                 "out_of_scope_heading": "issue.out_of_scope"}

ASKED = {
    "folder": "The folder of the person, beside the clone of the repo",
    "repo": "The name of the repo",
    "person": "Your login",
    "quality": "A check command of the repo",
}

MSG = {
    "missing": "refused: no value for --{flag}; give it as a flag, or run the command in a terminal",
    "no_target": "the clone is not a folder: {path}",
    "folder_not_dir": "the folder of the person is not a folder: {path}",
    "inside": "refused: the folder of the person is inside the work tree of the repo: {folder} is under {top}. "
              "Choose a folder beside the clone.",
    "other_repo": "refused: the folder holds the contract of another repo: {name}. One folder serves one repo.",
    "no_repo_name": "refused: the folder holds a contract that names no repo: {path}",
    "bad_instructions": "refused: an instruction file is not a path relative to the clone: {path}",
    "bad_heading": "refused: --{flag} is not a heading line: one to six #, one space, and a name, on one line, such "
                   "as \"### Done when\": {value!r}",
    "same_heading": "refused: --{flag} and --{other} name the same heading: {value!r}",
    "set_up": "set up already: the folder holds the contract of {name}; nothing written, and the options change "
              "nothing in it: edit the contract to change a value, such as the table [issue]",
    "written": "written: {path}",
    "next": "\nThe checks, from the folder of the person:\n"
            "  charter-check all {contract} --root {target}\n"
            "  charter-gate quality --contract {contract} --root {target}",
}


def msg(message_id: str, **values: object) -> str:
    return MSG[message_id].format(**values)


# ---------------------------------------------------------------------------
# The folder of a person
# ---------------------------------------------------------------------------


def work_tree(target: Path) -> Path:
    """The top level of the work tree of the clone that git gives, or the clone itself when it is no git work tree."""
    try:
        result = subprocess.run([*GIT_TOP_LEVEL], cwd=target, capture_output=True, text=True, check=False)
    except OSError:
        return target.resolve()
    top = result.stdout.strip()
    return Path(top).resolve() if result.returncode == 0 and top else target.resolve()


def is_inside(folder: Path, top: Path) -> bool:
    folder = folder.resolve()
    return folder == top or top in folder.parents


def relative_to_clone(name: str) -> bool:
    return cc.relative_to_root(name)


def repo_of(contract: Path) -> str | None:
    """The name of the repo that a contract in the folder names, or None."""
    data = cc.load_toml(contract)
    repo = data.get(cc.TABLE_REPO)
    name = repo.get(cc.KEY_NAME) if isinstance(repo, dict) else None
    return name if isinstance(name, str) and name else None


def values_of(args: argparse.Namespace) -> dict[str, str]:
    return {
        "repo": cs.toml_text(args.repo),
        "branch": cs.toml_text(args.branch),
        "person": cs.toml_text(args.person),
        "instructions": cs.toml_list(list(args.instructions)),
        "quality": cs.toml_list(list(args.quality)),
        "isolation": cs.toml_text(args.isolation),
        **{flag: cs.toml_text(heading_of(args, flag)) for flag in HEADING_FLAGS},
    }


def heading_of(args: argparse.Namespace, flag: str) -> str:
    """The heading line of a flag, or the heading of today of its field."""
    value = getattr(args, flag, None)
    return cc.ISSUE_HEADINGS[HEADING_FLAGS[flag]] if value is None else value


def bad_heading(args: argparse.Namespace) -> str | None:
    """The message of the first heading that is not of the form of a heading line or equals another, or None."""
    seen: dict[str, str] = {}
    for flag in HEADING_FLAGS:
        value = heading_of(args, flag)
        if not cc.HEADING_LINE.fullmatch(value):
            return msg("bad_heading", flag=flag.replace("_", "-"), value=value)
        if value in seen:
            return msg("same_heading", flag=seen[value].replace("_", "-"), other=flag.replace("_", "-"), value=value)
        seen[value] = flag
    return None


def set_up(args: argparse.Namespace, out) -> int:
    target, folder = args.target, args.folder
    if not target.is_dir():
        raise cc.CannotRun(msg("no_target", path=target))
    if folder.exists() and not folder.is_dir():
        raise cc.CannotRun(msg("folder_not_dir", path=folder))
    top = work_tree(target)
    if is_inside(folder, top):
        print(msg("inside", folder=folder.resolve(), top=top), file=out)
        return cc.FAIL
    bad = bad_heading(args)
    if bad:
        print(bad, file=out)
        return cc.FAIL
    contract = folder / CONTRACT_FILE
    if contract.exists():
        name = repo_of(contract)
        if name is None:
            print(msg("no_repo_name", path=contract), file=out)
            return cc.FAIL
        if name != args.repo:
            print(msg("other_repo", name=name), file=out)
            return cc.FAIL
        print(msg("set_up", name=name), file=out)
        return cc.PASS
    for name in args.instructions:
        if not relative_to_clone(name):
            print(msg("bad_instructions", path=name), file=out)
            return cc.FAIL
    text = cs.PercentTemplate(template_text()).substitute(values_of(args))
    cc.parse_toml_text(text, TEMPLATE)     # the written contract is TOML: a value cannot break it
    folder.mkdir(parents=True, exist_ok=True)
    contract.write_text(text)
    print(msg("written", path=contract), file=out)
    (folder / RECORDS_DIR).mkdir(exist_ok=True)
    print(msg("written", path=folder / RECORDS_DIR), file=out)
    print(msg("next", contract=contract, target=target), file=out)
    return cc.PASS


def template_text() -> str:
    path = cs.TEMPLATES / TEMPLATE
    if not path.is_file():
        raise cc.CannotRun(cs.msg("template", path=path))
    return path.read_text()


def ask_missing(args: argparse.Namespace, interactive: bool) -> str | None:
    """Fill the required values from the terminal; return the first flag that stays empty."""
    for flag, question in ASKED.items():
        if getattr(args, flag):
            continue
        if interactive:
            try:
                answer = input(f"{question}: ").strip()
            except EOFError:        # the end of the input is an empty answer, not a crash
                answer = ""
            if answer:
                setattr(args, flag, [answer] if flag == "quality" else Path(answer) if flag == "folder" else answer)
        if not getattr(args, flag):
            return flag
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="charter_person", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--folder", type=Path, help=ASKED["folder"])
    parser.add_argument("--target", type=Path, default=Path("."), help="the local clone of the repo; default: here")
    parser.add_argument("--repo", help=ASKED["repo"])
    parser.add_argument("--branch", default=DEFAULT_BRANCH, help="the main branch of the repo; default: main")
    parser.add_argument("--person", help=ASKED["person"])
    parser.add_argument("--quality", action="append", default=[], help="a check command of the repo; repeatable")
    parser.add_argument("--instructions", action="append", default=[],
                        help="an instruction file of the repo that an agent reads, relative to the clone; repeatable")
    parser.add_argument("--isolation", choices=ISOLATION_KINDS, default=DEFAULT_ISOLATION, metavar="KIND",
                        help=f"the isolation of a local run, {' or '.join(ISOLATION_KINDS)}; default: {DEFAULT_ISOLATION}")
    for flag, field in HEADING_FLAGS.items():
        parser.add_argument("--" + flag.replace("_", "-"), dest=flag,
                            help=f"the heading line of {field} of a ready issue, with its level; "
                                 f"default: {cc.ISSUE_HEADINGS[field]}")
    args = parser.parse_args(argv)
    try:
        missing = ask_missing(args, sys.stdin.isatty())
        if missing:
            print(msg("missing", flag=missing))
            return cc.FAIL
        return set_up(args, sys.stdout)
    except cc.CannotRun as e:
        cc.emit(cc.OUT_CANNOT_RUN, str(e))
        return cc.CANNOT_RUN


if __name__ == "__main__":
    sys.exit(main())
