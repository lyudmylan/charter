#!/usr/bin/env python3
"""Charter contract checker. Python 3.11 or later, standard library only.

Commands:
  validate FILE                      Validate one file: an organization file or a repo contract.
  check CONTRACT                     Check a repo contract against its organization source.
  instructions FILE --contract C     Check an instruction file against the effective contract.
  text FILE --contract C             Check any text file against the pattern sets of the contract.
  source CONTRACT                    Print the address, the file, the version, and the cache path of the source.
                                     A contract of a person has no source: it fails with a message.
  all CONTRACT [--root DIR]          Run check, then instructions on the declared instruction file, then text
                                     on each declared text-checked file, then look for a file under a path
                                     that the contract forbids, then look for each instruction file of
                                     instructions.read and each architecture document of
                                     documents.architecture, then, for a contract that declares code paths, ask
                                     for a product test or a reason for none. The files are relative to the
                                     root of the code: DIR, by default the folder of the contract.
  boundary CONTRACT [--root DIR]     Print the settings of Claude Code for a run without a person, as JSON,
                                     from the boundary of the effective contract. The paths are absolute,
                                     from the root of the code (DIR, by default the folder of the contract):
                                     the settings are for this checkout.

A contract of a person, with the table [person] and no [source], is its own effective contract: it has no
organization source. A contract with both [person] and [source] is refused.

Options:
  --schema PATH      The schema. Default: schema/contract.toml next to this script.
  --source PATH      The organization file. Default: resolved from the cache.
  --cache-dir DIR    The cache of organization sources. Default: ~/.charter/cache
  --json             Print the effective contract as JSON (check only).

Exit codes: 0 pass, 1 fail, 2 the check could not run. The message names the cause.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

# ---------------------------------------------------------------------------
# Configuration. Every name, key, message, and pattern lives here, once.
# ---------------------------------------------------------------------------

SCHEMA_VERSION = 1

# Exit codes.
PASS, FAIL, CANNOT_RUN = 0, 1, 2

# Commands.
CMD_VALIDATE, CMD_CHECK, CMD_INSTRUCTIONS, CMD_TEXT, CMD_SOURCE, CMD_ALL = "validate", "check", "instructions", "text", "source", "all"
CMD_BOUNDARY = "boundary"

# Reserved tables and keys of a contract file.
TABLE_SCHEMA = "schema"
TABLE_ORGANIZATION = "organization"
TABLE_REPO = "repo"
TABLE_SOURCE = "source"
TABLE_LOCKS = "locks"
# The contract of a person, for a repo that Charter does not control: it lives in a folder of the person beside the
# clone, and it has no organization source.
TABLE_PERSON = "person"
KEY_NAME = "name"
KEY_FIELDS = "fields"
SOURCE_KEYS = ("address", "file", "version")
RESERVED_TABLES = {TABLE_SCHEMA, TABLE_ORGANIZATION, TABLE_REPO, TABLE_SOURCE, TABLE_LOCKS, TABLE_PERSON}

# Roles of a file.
ROLE_ORGANIZATION, ROLE_REPO, ROLE_UNKNOWN = TABLE_ORGANIZATION, TABLE_REPO, "unknown"

# Attributes of a field in the schema.
ATTR_KIND = "kind"
ATTR_ORDER = "order"
ATTR_TEXT_CHECK = "text_check"          # a set of patterns that text must not contain
TEXT_CHECK_EXACT = "exact"
TEXT_CHECK_IGNORE_CASE = "ignore_case"
TEXT_CHECKS = {TEXT_CHECK_EXACT, TEXT_CHECK_IGNORE_CASE}

WILDCARD = "*"
PATH_SEPARATOR = "."

# The cache of organization sources.
ENV_CACHE_DIR = "CHARTER_CACHE_DIR"
DEFAULT_CACHE_DIR = Path.home() / ".charter" / "cache"
DEFAULT_SCHEMA = Path(__file__).resolve().parent.parent / "schema" / "contract.toml"
GIT = "git"
GIT_OPTION_DIR = "-C"
GIT_SHOW = "show"

# Command line arguments and JSON keys.
ARG_FILE, ARG_CONTRACT, ARG_SOURCE, ARG_CACHE_DIR, ARG_JSON, ARG_SCHEMA = "file", "contract", "source", "cache_dir", "json", "schema"
ARG_ROOT = "root"
JSON_KEY_EFFECTIVE, JSON_KEY_FAILURES = "effective", "failures"

# Fields that the "all" command reads.
FIELD_INSTRUCTIONS_FILE = "instructions.file"
FIELD_INSTRUCTIONS_READ = "instructions.read"
FIELD_ARCHITECTURE = "documents.architecture"
FIELD_TEXT_CHECKED = "documents.text_checked"
FIELD_ABSENT = "documents.absent"
FIELD_CODE_PATHS = "documents.code_paths"
FIELD_PRODUCT = "checks.product"
# The patterns of private material: the start of a home folder, of a token, or of a mail address. A check that searches
# for such material on purpose, a `grep` alternation, a regular expression, or a quoted list of the patterns, has a sign
# of a search next to the pattern: after it, or before it for a pattern that starts with `@`. Such a place is no hit.
# Each other character there, and the end or the start of the line, is a hit. A quote or a closing bracket is a sign of
# a search only next to a part of a value: a pattern that ends with a separator, `/`, `_`, or `-`, or that starts with
# `@`. After each other pattern, a full value such as a home folder with a user name, it ends a real value, so it is a
# hit. The other fields match as they are.
FIELD_PRIVATE_MATERIAL = "text.private_material_patterns"
MAIL_START = "@"
SEARCH_SIGNS = frozenset("|[({*+?^$\\")
END_SIGNS = frozenset(")]}'\"`")
PART_ENDS = ("/", "_", "-")
FIELD_NO_PRODUCT_REASON = "checks.no_product_reason"

# The model of each agent role of the factory: a full model name of Claude Code, with `[1m]` for the long context.
# The value goes into a command line of a workflow, so the check takes one form of a name and nothing else.
MODEL_FIELDS = ("models.planner", "models.developer", "models.intent_reviewer", "models.code_reviewer")
MODEL_NAME = re.compile(r"^[a-z0-9][a-z0-9.-]*(\[1m\])?$")

# The hosts that the network of an agent of a local run reaches: each a bare host name, labels of letters, digits,
# and hyphens between dots. A scheme, a port, a path, a wildcard, or a space is no bare name. The value goes into the
# firewall of the container or into the settings of the sandbox runtime, so the check takes one form of a name and
# nothing else.
HOST_FIELDS = ("isolation.hosts", "isolation.check_hosts")
# The variables of the environment of the person that go into a check step of a local run, `isolation.check_variables`
# (work-item-343): each a name only, of upper case letters, digits, and `_`, not a digit first. A token of Claude, a
# name that starts with a prefix of Claude, and a name that the program sets in a step itself are refused: the first
# two would give a check the login of the model, the last would undo the home folder or the temporary folder of the
# step. `charter_container.py` reads the token names and the names of a step from here.
VARIABLE_FIELDS = ("isolation.check_variables",)
VARIABLE_NAME = re.compile(r"^[A-Z_][A-Z0-9_]*$")
CLAUDE_TOKENS = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN")
CLAUDE_PREFIXES = ("ANTHROPIC_", "CLAUDE_")
STEP_VARIABLES = ("HOME", "TMPDIR", "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_TMPDIR")
# The two fields of a check step, for the kind sandbox-runtime only: the kind container takes them later.
CHECK_FIELDS = ("isolation.check_hosts", "isolation.check_variables")
FIELD_ISOLATION_KIND = "isolation.kind"
KIND_OF_CONTAINER = "container"
# The kinds of `isolation.kind` of the contract of a person: the sandbox runtime of Anthropic, the kind of a new
# contract, and a container tool. `charter_person.py` writes one, and `charter_container.py` reads it.
ISOLATION_KINDS = ("sandbox-runtime", KIND_OF_CONTAINER)
BARE_HOST = re.compile(r"^(?=.{1,253}$)[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
                       r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*$")

# The fields whose whole number is 1 or more: the kind `count` takes 0 too.
POSITIVE_FIELDS = ("lines.count",)

# The form of the change request of a local run, in the contract of a person: each field one text, whose places in
# braces are only the three of REQUEST_PLACES. The program puts the values in; another place would stay as it is.
REQUEST_FIELDS = ("request.title", "request.body", "request.commit")
REQUEST_PLACES = ("number", "title", "summary")
PLACE = re.compile(r"\{([^{}\n]*)\}")

# The headings of a ready issue of a local run, in the contract of a person: each field one whole heading line with
# its level, because the run compares whole lines. A field with no value keeps the heading of today.
ISSUE_HEADINGS = {"issue.goal": "## Goal", "issue.checks": "## Acceptance checks",
                  "issue.out_of_scope": "## Out of scope"}
ISSUE_FIELDS = tuple(ISSUE_HEADINGS)
HEADING_LINE = re.compile(r"(#{1,6}) \S(?:[^\r\n]*\S)?")


def issue_headings(values: dict) -> dict[str, str]:
    """The three headings of a ready issue of a contract, field -> heading line, with the headings of today for the
    fields with no value."""
    return {field: str(values.get(field) or default) for field, default in ISSUE_HEADINGS.items()}

# Path patterns: `*` and `?` stay inside one segment; `**` crosses segments.
PATH_WILDCARDS = "*?"
SEGMENT_SEPARATOR = "/"
GIT_DIR = ".git"
FOLDER_PATTERN_END = "/**"            # `dir/**`: all that is under one folder

# The boundary of a run without a person.
FIELD_NO_WRITE = "boundary.no_write"
FIELD_NO_READ = "boundary.no_read"

# An intent, `intents/<part>.md`, and its plan, `plans/<part>.md`. The plan lives outside `intents/`, so a
# change with its plan takes the tier of its code. A plan at the old place, `intents/<part>.plan.md`, counts too.
INTENTS_DIR, PLANS_DIR = "intents/", "plans/"
INTENT_SUFFIX, OLD_PLAN_SUFFIX = ".md", ".plan.md"

# The settings of Claude Code for a run. The key names are the ones of its documentation: the pages on the
# sandbox, the permissions, and the settings reference, read on 2026-11-20.
SET_PERMISSIONS, SET_DENY, SET_DENY_INSTEAD_OF_PROMPTING = "permissions", "deny", "denyInsteadOfPrompting"
# The file tools stay inside the folder of the repo. The mode lets them change a file of that folder with no
# question, and a call on a path outside it would need a question, which is refused. The block of writes
# holds in every mode. A run passes no list of allowed tools: such a list opens a tool for every path.
SET_DEFAULT_MODE, SET_MODE_ACCEPT_EDITS = "defaultMode", "acceptEdits"
SET_BLOCK_WRITES_OUTSIDE = "blockWritesOutsideWorkingDirectories"
# No shell command reads the environment of another process: the process of the agent holds the token of the model.
PROCESS_ENVIRONMENTS = "/proc/*/environ"
SET_SANDBOX, SET_ENABLED, SET_FAIL_IF_UNAVAILABLE = "sandbox", "enabled", "failIfUnavailable"
SET_ALLOW_UNSANDBOXED = "allowUnsandboxedCommands"
# A command that runs inside the sandbox needs no approval. Without this key the sandbox is on in the mode
# in which each command still asks, and a run refuses each question: no test of the repo could run. The
# limits of the sandbox hold for such a command, and no command runs outside the sandbox.
SET_AUTO_ALLOW_IN_SANDBOX = "autoAllowBashIfSandboxed"
SET_FILESYSTEM, SET_DENY_WRITE, SET_DENY_READ = "filesystem", "denyWrite", "denyRead"
# Claude Code tells the agent to end the text of a commit and of a change request with a line that names
# the tool. An empty text takes that line out of what the agent reads. The block of the run in the change
# request says that an agent built the change.
SET_ATTRIBUTION, SET_ATTRIBUTION_COMMIT, SET_ATTRIBUTION_PR, NO_ATTRIBUTION = "attribution", "commit", "pr", ""
SET_NETWORK, SET_ALLOWED_DOMAINS, SET_STRICT_ALLOWLIST = "network", "allowedDomains", "strictAllowlist"
SET_CREDENTIALS, SET_ENV_VARS, SET_NAME, SET_MODE, SET_MODE_DENY = "credentials", "envVars", "name", "mode", "deny"
RULE_EDIT, RULE_READ = "Edit(/{path})", "Read(/{path})"     # `//` and the path: absolute, from the root of the disk
# The tokens that no shell command of a run sees: the tokens of the model, then the tokens of the code host.
RUN_TOKENS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN",
              "GITHUB_TOKEN", "GH_TOKEN", "ACTIONS_RUNTIME_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_TOKEN", "CHARTER_ORG_TOKEN")

# Identifiers in an instruction file: [a.b] or [a.b.c]. Only a mark whose first segment is a
# field group of the schema counts; other bracketed text, such as a file name, is ignored.
ID_PATTERN = re.compile(r"\[([a-z][a-z0-9_]*(?:\.[a-z0-9_]+)+)\]")
FILE_SUFFIXES = (".toml", ".md", ".yml", ".yaml", ".json", ".py", ".txt")   # [charter.toml] is a file, not a rule

# Output prefixes.
OUT_PASS, OUT_FAIL, OUT_CANNOT_RUN, OUT_VALID, OUT_SOURCE = "pass", "fail", "cannot run", "valid", "source"

# Messages. Each one is used in one place.
MSG = {
    "no_file": "no file: {path}",
    "access_denied": "access denied: {path}",
    "not_toml": "not TOML: {name}, {error}",
    "schema_no_fields": "schema has no fields: {path}",
    "schema_bad_kind": "schema field {field} has an unknown kind",
    "schema_no_order": "schema field {field} is a choice without order",
    "schema_bad_text_check": "schema field {field} has an unknown text_check",
    "bad_schema_version": "{name}: schema must be {version}",
    "one_role": "{name}: the file must have exactly one of [{org}] or [{repo}]",
    "missing_name": "{name}: {table}.{key} is missing or not text",
    "org_has_source": "{name}: an organization file has no [{table}]",
    "missing_source": "{name}: [{table}] is missing",
    "missing_source_key": "{name}: {table}.{key} is missing or not text",
    "repo_has_locks": "{name}: a repo contract has no [{table}]",
    "person_and_source": "{name}: the contract of a person has no [{source}]: the rules of an organization for a "
                         "person are not built",
    "person_origin": "no source: the contract of the person {person}",
    "person_no_source": "{name}: the contract of a person has no [{table}]",
    "read_missing": "{path}: an instruction file of {field} is missing under the root of the code",
    "read_outside": "{path}: an instruction file of {field} is not a path under the root of the code",
    "architecture_missing": "{path}: an architecture document of {field} is missing under the root of the code",
    "architecture_outside": "{path}: an architecture document of {field} is not a path under the root of the code",
    "architecture_space": "{path!r}: an architecture document of {field} holds a space or a line break",
    "bad_locks": "{name}: {table}.{key} must be a list of text",
    "unknown_field": "{name}: unknown field {field}",
    "bad_value": "{name}: field {field}: {problem}",
    "bad_model": "expected a full model name of Claude Code",
    "bad_positive": "expected a whole number of 1 or more",
    "bad_host": "expected bare host names, with no scheme, port, path, wildcard, or space: {hosts}",
    "bad_variable": "expected names of variables only: {names}",
    "variable_value": "a value in place of a name",
    "variable_token": "a token of Claude, which a check never gets",
    "variable_step": "a name that the program sets in a step itself",
    "check_container": "{name}: field {field}: has no effect with the kind container: the kind container takes it "
                       "later, when a repo needs it; remove it",
    "bad_request": "expected one text",
    "bad_place": "a place in braces that is not {{number}}, {{title}}, or {{summary}}: {places}",
    "bad_heading": "expected one heading line: one to six #, one space, and a name, on one line, such as "
                   "\"### Done when\": {value!r}",
    "same_heading": "{name}: fields {field} and {other} name the same heading {heading!r}",
    "lock_unknown": "{name}: lock names an unknown field {field}",
    "lock_no_value": "{name}: locked field without value: {field}",
    "not_repo": "{name}: not a repo contract",
    "not_org": "{name}: not an organization file",
    "changes_lock": "changes locked rule {field}: organization {org!r}, repo {repo!r}",
    "source_not_found": "source not found: {address}. Populate the cache: {git} clone {address} {dir}",
    "bad_address": "the source address cannot be a cache path: {address}",
    "git_not_found": "{git} not found on this computer",
    "version_not_found": "version not found: {version} of {file} in {address}. {detail}",
    "source_origin": "{address} version {version}",
    "check_pass": "{contract} obeys its organization source",
    "no_ids": "{path}: no rule identifiers found, expected [a.b] marks",
    "unknown_id": "{path}: identifier [{id}] has no value in the contract or its source",
    "pattern_hit": "{path}:{line}: matches a pattern of {field}",
    "absent_hit": "{path}: the contract forbids this path, a pattern of {field}. Move its content into a "
                  "necessary document, at the part it concerns, and remove the file.",
    "instructions_pass": "{path} agrees with the contract ({count} identifiers, source: {origin})",
    "text_pass": "{path} contains none of the patterns (source: {origin})",
    "all_pass": "all contract checks of {contract} passed",
    "product_none": "the contract declares code paths and names no product test: add the commands to "
                    "`{product}`, or the reason to `{reason}`",
    "product_and_reason": "the contract names a product test and a reason for none: remove `{reason}`",
    "redacted": "redacted: {count} patterns",
    "not_a_file": "not a file: {path}",
    "not_utf8": "not UTF-8 text: {path}",
    "schema_not_table": "schema field {field} is not a table",
}

# ---------------------------------------------------------------------------
# Kinds. Each kind has its type check and its comparison, in one place.
# ---------------------------------------------------------------------------


def _is_text_or_list(value: object) -> bool:
    return isinstance(value, str) or (isinstance(value, list) and all(isinstance(v, str) for v in value))


def _is_whole_number(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


@dataclass(frozen=True)
class Kind:
    name: str
    expected: str                                   # message when a value does not fit
    accepts: Callable[[object, dict], bool]         # (value, field spec) -> fits the kind
    stricter: Callable[[object, object, dict], bool]  # (org value, repo value, spec) -> equal or stricter
    needs_order: bool = False


KINDS: dict[str, Kind] = {
    k.name: k for k in (
        Kind("flag", "expected true or false",
             lambda v, s: isinstance(v, bool),
             lambda org, repo, s: repo is True or org is False),
        Kind("limit", "expected a whole number of 0 or more",
             lambda v, s: _is_whole_number(v),
             lambda org, repo, s: repo == org),      # a locked limit is a policy: exact, not a bound
        Kind("count", "expected a whole number of 0 or more",
             lambda v, s: _is_whole_number(v),
             lambda org, repo, s: repo >= org),
        Kind("set", "expected a list of text",
             lambda v, s: isinstance(v, list) and all(isinstance(i, str) for i in v),
             lambda org, repo, s: set(org).issubset(set(repo))),
        Kind("choice", "expected one of the values in order",
             lambda v, s: v in s[ATTR_ORDER],
             lambda org, repo, s: s[ATTR_ORDER].index(repo) >= s[ATTR_ORDER].index(org),
             needs_order=True),
        Kind("text", "expected text or a list of text",
             lambda v, s: _is_text_or_list(v),
             lambda org, repo, s: repo == org),
    )
}


class CannotRun(Exception):
    """The check could not run. The message names the cause."""


def msg(message_id: str, **values: object) -> str:
    return MSG[message_id].format(**values)


def variable_problem(name: object) -> str | None:
    """The one rule of a name of `isolation.check_variables`, for the contract checks and for the reading of the
    isolation of a command of the local run: None for a good name, else the reason."""
    if not (isinstance(name, str) and VARIABLE_NAME.fullmatch(name)):
        return msg("variable_value")
    if name in CLAUDE_TOKENS or name.startswith(CLAUDE_PREFIXES):
        return msg("variable_token")
    if name in STEP_VARIABLES:
        return msg("variable_step")
    return None


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


def load_toml(path: Path) -> dict:
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except FileNotFoundError:
        raise CannotRun(msg("no_file", path=path))
    except IsADirectoryError:
        raise CannotRun(msg("not_a_file", path=path))
    except PermissionError:
        raise CannotRun(msg("access_denied", path=path))
    except UnicodeDecodeError:
        raise CannotRun(msg("not_utf8", path=path))
    except tomllib.TOMLDecodeError as e:
        raise CannotRun(msg("not_toml", name=path, error=e))


def parse_toml_text(text: str, name: str) -> dict:
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as e:
        raise CannotRun(msg("not_toml", name=name, error=e))


def load_schema(path: Path) -> dict:
    data = load_toml(path)
    fields = data.get(KEY_FIELDS)
    if not isinstance(fields, dict) or not fields:
        raise CannotRun(msg("schema_no_fields", path=path))
    for name, spec in fields.items():
        if not isinstance(spec, dict):
            raise CannotRun(msg("schema_not_table", field=name))
        kind = KINDS.get(spec.get(ATTR_KIND))
        if kind is None:
            raise CannotRun(msg("schema_bad_kind", field=name))
        if kind.needs_order and not spec.get(ATTR_ORDER):
            raise CannotRun(msg("schema_no_order", field=name))
        if ATTR_TEXT_CHECK in spec and spec[ATTR_TEXT_CHECK] not in TEXT_CHECKS:
            raise CannotRun(msg("schema_bad_text_check", field=name))
    return fields


# ---------------------------------------------------------------------------
# Field paths
# ---------------------------------------------------------------------------


def flatten(table: dict, prefix: str = "") -> dict[str, object]:
    """Turn nested tables into {"a.b.c": value}."""
    out: dict[str, object] = {}
    for key, value in table.items():
        path = f"{prefix}{PATH_SEPARATOR}{key}" if prefix else key
        if isinstance(value, dict):
            out.update(flatten(value, path))
        else:
            out[path] = value
    return out


def match_field(path: str, fields: dict) -> str | None:
    """Return the schema pattern that matches a concrete field path, else None."""
    if path in fields:
        return path
    parts = path.split(PATH_SEPARATOR)
    for pattern in fields:
        pp = pattern.split(PATH_SEPARATOR)
        if len(pp) == len(parts) and all(a == b or a == WILDCARD for a, b in zip(pp, parts)):
            return pattern
    return None


def spec_of(path: str, fields: dict) -> dict:
    return fields[match_field(path, fields)]


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


@dataclass
class Validated:
    role: str
    values: dict[str, object]
    locks: list[str]
    errors: list[str]


def _text_table(data: dict, table: str, name: str, errors: list[str]) -> None:
    """The table must exist and have a text name."""
    if not isinstance(data[table].get(KEY_NAME), str):
        errors.append(msg("missing_name", name=name, table=table, key=KEY_NAME))


def validate(data: dict, fields: dict, name: str) -> Validated:
    errors: list[str] = []
    if data.get(TABLE_SCHEMA) != SCHEMA_VERSION:
        errors.append(msg("bad_schema_version", name=name, version=SCHEMA_VERSION))

    has_org = isinstance(data.get(TABLE_ORGANIZATION), dict)
    has_repo = isinstance(data.get(TABLE_REPO), dict)
    if has_org == has_repo:
        errors.append(msg("one_role", name=name, org=TABLE_ORGANIZATION, repo=TABLE_REPO))
        role = ROLE_UNKNOWN
    else:
        role = ROLE_ORGANIZATION if has_org else ROLE_REPO

    if role == ROLE_ORGANIZATION:
        _text_table(data, TABLE_ORGANIZATION, name, errors)
        if TABLE_SOURCE in data:
            errors.append(msg("org_has_source", name=name, table=TABLE_SOURCE))
    if role == ROLE_REPO:
        _text_table(data, TABLE_REPO, name, errors)
        source = data.get(TABLE_SOURCE)
        if TABLE_PERSON in data:
            if not isinstance(data[TABLE_PERSON], dict):
                errors.append(msg("missing_name", name=name, table=TABLE_PERSON, key=KEY_NAME))
            else:
                _text_table(data, TABLE_PERSON, name, errors)
            if TABLE_SOURCE in data:
                errors.append(msg("person_and_source", name=name, source=TABLE_SOURCE))
        elif not isinstance(source, dict):
            errors.append(msg("missing_source", name=name, table=TABLE_SOURCE))
        else:
            for key in SOURCE_KEYS:
                if not isinstance(source.get(key), str) or not source[key]:
                    errors.append(msg("missing_source_key", name=name, table=TABLE_SOURCE, key=key))
        if TABLE_LOCKS in data:
            errors.append(msg("repo_has_locks", name=name, table=TABLE_LOCKS))

    locks: list[str] = []
    if role == ROLE_ORGANIZATION and TABLE_LOCKS in data:
        raw = data[TABLE_LOCKS].get(KEY_FIELDS) if isinstance(data[TABLE_LOCKS], dict) else None
        if not isinstance(raw, list) or not all(isinstance(v, str) for v in raw):
            errors.append(msg("bad_locks", name=name, table=TABLE_LOCKS, key=KEY_FIELDS))
        else:
            locks = raw

    values: dict[str, object] = {}
    body = {k: v for k, v in data.items() if k not in RESERVED_TABLES}
    for path, value in flatten(body).items():
        pattern = match_field(path, fields)
        if pattern is None:
            errors.append(msg("unknown_field", name=name, field=path))
            continue
        spec = fields[pattern]
        kind = KINDS[spec[ATTR_KIND]]
        if path in POSITIVE_FIELDS and not (_is_whole_number(value) and value >= 1):
            errors.append(msg("bad_value", name=name, field=path, problem=msg("bad_positive")))
            continue
        if not kind.accepts(value, spec):
            errors.append(msg("bad_value", name=name, field=path, problem=kind.expected))
            continue
        if path in MODEL_FIELDS and not (isinstance(value, str) and MODEL_NAME.fullmatch(value)):
            errors.append(msg("bad_value", name=name, field=path, problem=msg("bad_model")))
            continue
        if path in HOST_FIELDS:
            bad = [host for host in value if not BARE_HOST.fullmatch(host)]
            if bad:
                errors.append(msg("bad_value", name=name, field=path,
                                  problem=msg("bad_host", hosts=", ".join(repr(host) for host in bad))))
                continue
        if path in VARIABLE_FIELDS:
            bad = [f"{each!r}: {variable_problem(each)}" for each in value if variable_problem(each)]
            if bad:
                errors.append(msg("bad_value", name=name, field=path, problem=msg("bad_variable", names="; ".join(bad))))
                continue
        if path in REQUEST_FIELDS:
            if not isinstance(value, str):
                errors.append(msg("bad_value", name=name, field=path, problem=msg("bad_request")))
                continue
            places = [place for place in PLACE.findall(value) if place not in REQUEST_PLACES]
            if places:
                errors.append(msg("bad_value", name=name, field=path, problem=msg(
                    "bad_place", places=", ".join("{" + place + "}" for place in dict.fromkeys(places)))))
                continue
        if path in ISSUE_FIELDS:
            if not isinstance(value, str):
                errors.append(msg("bad_value", name=name, field=path, problem=msg("bad_request")))
                continue
            if not HEADING_LINE.fullmatch(value):
                errors.append(msg("bad_value", name=name, field=path, problem=msg("bad_heading", value=value)))
                continue
        values[path] = value

    if any(field in values for field in ISSUE_FIELDS):
        seen: dict[str, str] = {}
        for field, heading in issue_headings(values).items():
            if heading in seen:
                errors.append(msg("same_heading", name=name, field=seen[heading], other=field, heading=heading))
            seen.setdefault(heading, field)

    if values.get(FIELD_ISOLATION_KIND) == KIND_OF_CONTAINER:
        for field in CHECK_FIELDS:
            if field in values:
                errors.append(msg("check_container", name=name, field=field))

    for lock in locks:
        if match_field(lock, fields) is None:
            errors.append(msg("lock_unknown", name=name, field=lock))
        elif lock not in values:
            errors.append(msg("lock_no_value", name=name, field=lock))
    return Validated(role, values, locks, errors)


# ---------------------------------------------------------------------------
# The organization source
# ---------------------------------------------------------------------------


def cache_path(address: str, cache_dir: Path) -> Path:
    """The clone of a source inside the cache: <cache>/<host>/<owner>/<repo>."""
    stripped = re.sub(r"^[a-z]+://", "", address).rstrip("/")
    stripped = re.sub(r"\.git$", "", stripped)
    parts = [p for p in stripped.split("/") if p]
    if not parts or any(p in ("..", ".") for p in parts):
        raise CannotRun(msg("bad_address", address=address))
    return cache_dir.joinpath(*parts)


def resolve_source(source: dict, explicit: Path | None, cache_dir: Path) -> tuple[dict, str]:
    """Return the organization data and a description of where it came from."""
    if explicit is not None:
        return load_toml(explicit), str(explicit)
    address, file, version = (source[k] for k in SOURCE_KEYS)
    repo_dir = cache_path(address, cache_dir)
    if not repo_dir.is_dir():
        raise CannotRun(msg("source_not_found", address=address, git=GIT, dir=repo_dir))
    try:
        result = subprocess.run(
            [GIT, GIT_OPTION_DIR, str(repo_dir), GIT_SHOW, f"{version}:{file}"],
            capture_output=True, text=True, check=False,
        )
    except FileNotFoundError:
        raise CannotRun(msg("git_not_found", git=GIT))
    except PermissionError:
        raise CannotRun(msg("access_denied", path=repo_dir))
    if result.returncode != 0:
        detail = result.stderr.strip().splitlines()[-1] if result.stderr.strip() else ""
        raise CannotRun(msg("version_not_found", version=version, file=file, address=address, detail=detail))
    origin = msg("source_origin", address=address, version=version)
    return parse_toml_text(result.stdout, origin), origin


# ---------------------------------------------------------------------------
# The effective contract
# ---------------------------------------------------------------------------


@dataclass
class Effective:
    values: dict[str, object]       # the organization values, overridden by the repo values
    fields: dict
    failures: list[str]
    origin: str
    repo_values: dict[str, object] = None   # the repo values alone, in declaration order
    repo_name: str = ""                     # the name of the repo: its own name is never a foreign pattern


def is_person(data: dict) -> bool:
    """A repo contract with the table [person]: the contract of a person, with no organization source."""
    return isinstance(data.get(TABLE_PERSON), dict)


def code_root(args) -> Path:
    """The root of the code: --root when it is given, else the folder of the contract."""
    root = getattr(args, ARG_ROOT, None)
    return root.resolve() if root is not None else args.contract.resolve().parent


def effective_contract(contract: Path, schema: Path, source: Path | None, cache_dir: Path) -> Effective:
    fields = load_schema(schema)
    repo_data = load_toml(contract)
    repo = validate(repo_data, fields, str(contract))
    if repo.role != ROLE_REPO:
        repo.errors.append(msg("not_repo", name=contract))
    if repo.errors:
        return Effective({}, fields, repo.errors, "", {})
    if is_person(repo_data):
        return Effective(dict(repo.values), fields, [], msg("person_origin", person=repo_data[TABLE_PERSON][KEY_NAME]),
                         dict(repo.values), repo_data[TABLE_REPO][KEY_NAME])
    org_data, origin = resolve_source(repo_data[TABLE_SOURCE], source, cache_dir)
    org = validate(org_data, fields, origin)
    if org.role != ROLE_ORGANIZATION:
        org.errors.append(msg("not_org", name=origin))
    if org.errors:
        return Effective({}, fields, org.errors, origin, {})
    failures = [
        msg("changes_lock", field=path, org=org.values[path], repo=value)
        for path, value in repo.values.items()
        if path in org.locks and not KINDS[spec_of(path, fields)[ATTR_KIND]].stricter(org.values[path], value, spec_of(path, fields))
    ]
    return Effective({**org.values, **repo.values}, fields, failures, origin, dict(repo.values),
                     repo_data[TABLE_REPO][KEY_NAME])


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def emit(prefix: str, text: str) -> None:
    print(f"{prefix}: {text}")


def report_failures(failures: list[str]) -> int:
    for f in failures:
        emit(OUT_FAIL, f)
    return FAIL if failures else PASS


def cmd_validate(args) -> int:
    result = validate(load_toml(args.file), load_schema(args.schema), str(args.file))
    if report_failures(result.errors) == FAIL:
        return FAIL
    emit(OUT_VALID, f"{args.file} ({result.role})")
    return PASS


def redacted(e: Effective) -> dict[str, object]:
    """The effective values, with the text-checked sets replaced: they can be private."""
    out: dict[str, object] = {}
    for path, value in e.values.items():
        if ATTR_TEXT_CHECK in spec_of(path, e.fields) and isinstance(value, list):
            out[path] = msg("redacted", count=len(value))
        else:
            out[path] = value
    return out


def cmd_check(args) -> int:
    e = effective_contract(args.contract, args.schema, args.source, args.cache_dir)
    if args.json:
        print(json.dumps({OUT_SOURCE: e.origin, JSON_KEY_FAILURES: e.failures, JSON_KEY_EFFECTIVE: redacted(e)},
                         indent=2, sort_keys=True))
        return FAIL if e.failures else PASS
    if e.origin:
        emit(OUT_SOURCE, e.origin)
    if report_failures(e.failures) == FAIL:
        return FAIL
    emit(OUT_PASS, msg("check_pass", contract=args.contract))
    return PASS


def text_patterns(e: Effective) -> list[tuple[str, list[str], bool]]:
    """The pattern sets that text must not contain: (field, patterns, ignore case)."""
    out = []
    for path, value in e.values.items():
        spec = spec_of(path, e.fields)
        if ATTR_TEXT_CHECK in spec and isinstance(value, list):
            out.append((path, value, spec[ATTR_TEXT_CHECK] == TEXT_CHECK_IGNORE_CASE))
    return out


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise CannotRun(msg("no_file", path=path))
    except IsADirectoryError:
        raise CannotRun(msg("not_a_file", path=path))
    except PermissionError:
        raise CannotRun(msg("access_denied", path=path))
    except UnicodeDecodeError:
        raise CannotRun(msg("not_utf8", path=path))


def checked_patterns(e: Effective) -> list[tuple[str, str, bool]]:
    """Each pattern that a text must not contain: (field, pattern, ignore case), in the order of the contract. A
    pattern of a field that ignores the case is in lower case. An empty pattern, and a pattern that is the name of
    the repo itself, are left out: the organization lists the names of all its projects, and a repo may name itself."""
    out = []
    for field, patterns, ignore_case in text_patterns(e):
        for pattern in patterns:
            if pattern and pattern.lower() != e.repo_name.lower():
                out.append((field, pattern.lower() if ignore_case else pattern, ignore_case))
    return out


def holds_pattern(line: str, pattern: str, ignore_case: bool, field: str = "") -> bool:
    """Whether one line holds one pattern of `checked_patterns`, of the field. A place of a pattern of private material
    is no hit only when a sign of a search stands next to it, see FIELD_PRIVATE_MATERIAL; each place of the pattern in
    the line is tried, so a line with one search and one real value holds it. Each other field counts each place."""
    text = line.lower() if ignore_case else line
    if field != FIELD_PRIVATE_MATERIAL:
        return pattern in text
    part = pattern.startswith(MAIL_START) or pattern.endswith(PART_ENDS)
    signs = SEARCH_SIGNS | END_SIGNS if part else SEARCH_SIGNS
    start = text.find(pattern)
    while start != -1:
        end = start + len(pattern)
        if pattern.startswith(MAIL_START):
            next_to = text[start - 1] if start > 0 else ""
        else:
            next_to = text[end] if end < len(text) else ""
        if next_to not in signs:
            return True
        start = text.find(pattern, start + 1)
    return False


def fields_hit(e: Effective, line: str) -> list[str]:
    """The fields of the contract whose patterns one line holds, each field once, in the order of the contract. The
    gate `private` of the verdict reads the added text of a change request with it: the rules of the command `text`."""
    return list(dict.fromkeys(field for field, pattern, ignore_case in checked_patterns(e)
                              if holds_pattern(line, pattern, ignore_case, field)))


def pattern_hits(e: Effective, path: Path, text: str) -> list[str]:
    """Lines of the text that contain a pattern of a text-checked set."""
    problems: list[str] = []
    lines = text.splitlines()
    for field, pattern, ignore_case in checked_patterns(e):
        for number, line in enumerate(lines, start=1):
            if holds_pattern(line, pattern, ignore_case, field):
                problems.append(msg("pattern_hit", path=path, line=number, field=field))
    return problems


def glob_to_regex(pattern: str) -> str:
    """A path pattern: `*` and `?` stay inside one segment; `**` crosses segments."""
    out = ""
    i = 0
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pattern.startswith("**", i):
            out += ".*"
            i += 2
        elif c == "*":
            out += "[^/]*"
            i += 1
        elif c == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(c)
            i += 1
    return f"^{out}$"


def matches(file: str, patterns: list[str]) -> bool:
    """A file name can hold a line break, so `**` crosses it too."""
    return any(re.match(glob_to_regex(p), file, re.DOTALL) for p in patterns)


def has_wildcard(text: str) -> bool:
    return any(c in text for c in PATH_WILDCARDS)


def fixed_start(pattern: str) -> str:
    """The folders of a pattern before its first wildcard: `docs/adr/**` gives `docs/adr`."""
    folders: list[str] = []
    for segment in pattern.split(SEGMENT_SEPARATOR)[:-1]:
        if has_wildcard(segment):
            break
        folders.append(segment)
    return SEGMENT_SEPARATOR.join(folders)


def files_under(root: Path, pattern: str) -> list[str]:
    """The files of the repo that match one pattern, as paths from the root. The folder is read, not the
    index of git: a file that is not committed counts, and a repo without git is read too."""
    if not has_wildcard(pattern):
        return [pattern] if (root / pattern).is_file() else []
    found: set[str] = set()
    for folder, folders, files in os.walk(root / fixed_start(pattern)):
        folders[:] = [name for name in folders if name != GIT_DIR]
        for name in files:
            relative = (Path(folder) / name).relative_to(root).as_posix()
            if matches(relative, [pattern]):
                found.add(relative)
    return sorted(found)


def absent_hits(e: Effective, root: Path) -> list[str]:
    """The files of the repo that are under a pattern of documents.absent."""
    found = {path for pattern in e.values.get(FIELD_ABSENT, []) or [] for path in files_under(root, pattern)}
    return [msg("absent_hit", path=path, field=FIELD_ABSENT) for path in sorted(found)]


def product_reason(e: Effective) -> str:
    """The reason of the contract for no product test, without blanks. A reason of blanks only is no reason."""
    reason = e.values.get(FIELD_NO_PRODUCT_REASON) or ""
    return (" ".join(reason) if isinstance(reason, list) else reason).strip()


def product_problems(e: Effective) -> list[str]:
    """A contract that declares code paths names a product test or a reason for none, not both.
    A contract without code paths is not asked."""
    if not e.values.get(FIELD_CODE_PATHS):
        return []
    commands, reason = e.values.get(FIELD_PRODUCT) or [], product_reason(e)
    if not commands and not reason:
        return [msg("product_none", product=FIELD_PRODUCT, reason=FIELD_NO_PRODUCT_REASON)]
    if commands and reason:
        return [msg("product_and_reason", reason=FIELD_NO_PRODUCT_REASON)]
    return []


def is_folder_pattern(pattern: str) -> bool:
    """`dir/**` with no other wildcard: the one form that the write lists of the sandbox honour on Linux."""
    return pattern.endswith(FOLDER_PATTERN_END) and not has_wildcard(pattern[:-len(FOLDER_PATTERN_END)])


def closed_paths(pattern: str, root: Path, for_sandbox: bool) -> list[str]:
    """One pattern of boundary.no_write as the entries of the settings, from the root of the repo.
    For the sandbox, a pattern with a wildcard that is not a trailing `/**` becomes the files that match
    it now. Each other pattern stays as it is."""
    if for_sandbox and has_wildcard(pattern) and not is_folder_pattern(pattern):
        return files_under(root, pattern)
    return [pattern]


def boundary_settings(e: Effective, root: Path) -> dict:
    """The settings of Claude Code for a run without a person. Each path is absolute: a relative path in
    settings from the command line has no stated base."""
    base = root.resolve().as_posix()

    def absolute(paths: list[str]) -> list[str]:
        return [f"{base}{SEGMENT_SEPARATOR}{path}" for path in dict.fromkeys(paths)]

    no_write = e.values.get(FIELD_NO_WRITE, []) or []
    no_read = absolute(e.values.get(FIELD_NO_READ, []) or [])
    edit = absolute([path for pattern in no_write for path in closed_paths(pattern, root, for_sandbox=False)])
    shell = absolute([path for pattern in no_write for path in closed_paths(pattern, root, for_sandbox=True)])
    return {
        SET_PERMISSIONS: {
            SET_DENY_INSTEAD_OF_PROMPTING: True,
            SET_DEFAULT_MODE: SET_MODE_ACCEPT_EDITS,
            SET_BLOCK_WRITES_OUTSIDE: True,
            SET_DENY: [RULE_EDIT.format(path=path) for path in edit] + [RULE_READ.format(path=path) for path in no_read],
        },
        SET_SANDBOX: {
            SET_ENABLED: True,
            SET_FAIL_IF_UNAVAILABLE: True,
            SET_ALLOW_UNSANDBOXED: False,
            SET_AUTO_ALLOW_IN_SANDBOX: True,
            SET_FILESYSTEM: {SET_DENY_WRITE: shell, SET_DENY_READ: no_read + [PROCESS_ENVIRONMENTS]},
            SET_NETWORK: {SET_ALLOWED_DOMAINS: [], SET_STRICT_ALLOWLIST: True},
            SET_CREDENTIALS: {SET_ENV_VARS: [{SET_NAME: name, SET_MODE: SET_MODE_DENY} for name in RUN_TOKENS]},
        },
        SET_ATTRIBUTION: {SET_ATTRIBUTION_COMMIT: NO_ATTRIBUTION, SET_ATTRIBUTION_PR: NO_ATTRIBUTION},
    }


def cmd_boundary(args) -> int:
    e = effective_contract(args.contract, args.schema, args.source, args.cache_dir)
    if report_failures(e.failures) == FAIL:
        return FAIL
    print(json.dumps(boundary_settings(e, code_root(args)), indent=2))
    return PASS


def cmd_instructions(args) -> int:
    e = effective_contract(args.contract, args.schema, args.source, args.cache_dir)
    if report_failures(e.failures) == FAIL:
        return FAIL
    text = read_text(args.file)
    ids = identifiers(text, e)
    if report_failures(instructions_problems(e, args.file)) == FAIL:
        return FAIL
    emit(OUT_PASS, msg("instructions_pass", path=args.file, count=len(ids), origin=e.origin))
    return PASS


def cmd_text(args) -> int:
    e = effective_contract(args.contract, args.schema, args.source, args.cache_dir)
    if report_failures(e.failures) == FAIL:
        return FAIL
    if report_failures(pattern_hits(e, args.file, read_text(args.file))) == FAIL:
        return FAIL
    emit(OUT_PASS, msg("text_pass", path=args.file, origin=e.origin))
    return PASS


def identifiers(text: str, e: Effective) -> set[str]:
    """The rule identifiers of a text: a bracketed path whose first segment is a group of the schema.
    A bracketed file name is not an identifier."""
    groups = {pattern.split(PATH_SEPARATOR)[0] for pattern in e.fields}
    return {i for i in ID_PATTERN.findall(text)
            if i.split(PATH_SEPARATOR)[0] in groups and not i.endswith(FILE_SUFFIXES)}


def instructions_problems(e: Effective, path: Path) -> list[str]:
    """The faults of an instruction file: unknown identifiers, no identifiers, pattern hits."""
    text = read_text(path)
    problems: list[str] = []
    ids = identifiers(text, e)
    if not ids:
        problems.append(msg("no_ids", path=path))
    problems += [msg("unknown_id", path=path, id=i) for i in sorted(ids) if i not in e.values]
    return problems + pattern_hits(e, path, text)


def relative_to_root(name: str) -> bool:
    """A name that is relative to a root: not empty, not absolute, and with no parent segment."""
    return bool(name) and not Path(name).is_absolute() and not PurePosixPath(name).is_absolute() \
        and ".." not in PurePosixPath(name).parts


def has_space(name: str) -> bool:
    """A path with a space or a line break: it cannot stand in one line of a brief as one word."""
    return any(character.isspace() for character in name)


def file_problems(e: Effective, root: Path, field: str, outside: str, missing: str, space: str | None = None) -> list[str]:
    """Each path of the set field that is not a file under the root of the code, by the messages given; with `space`,
    also each path that holds a space or a line break."""
    problems: list[str] = []
    for name in e.values.get(field, []) or []:
        path = root / name
        if space is not None and has_space(name):
            problems.append(msg(space, path=name, field=field))
        elif not relative_to_root(name) or not path.resolve().is_relative_to(root.resolve()):
            problems.append(msg(outside, path=name, field=field))
        elif not path.is_file():
            problems.append(msg(missing, path=name, field=field))
    return problems


def read_problems(e: Effective, root: Path) -> list[str]:
    """Each instruction file of instructions.read that is not a file under the root of the code."""
    return file_problems(e, root, FIELD_INSTRUCTIONS_READ, "read_outside", "read_missing")


def architecture_problems(e: Effective, root: Path) -> list[str]:
    """Each architecture document of documents.architecture that is not a file under the root of the code, or whose
    path holds a space or a line break."""
    return file_problems(e, root, FIELD_ARCHITECTURE, "architecture_outside", "architecture_missing",
                         "architecture_space")


def cmd_all(args) -> int:
    e = effective_contract(args.contract, args.schema, args.source, args.cache_dir)
    if e.origin:
        emit(OUT_SOURCE, e.origin)
    problems = list(e.failures)
    if not problems:
        root = code_root(args)
        instructions = e.values.get(FIELD_INSTRUCTIONS_FILE)
        if instructions:
            problems += instructions_problems(e, root / instructions)
        for name in e.values.get(FIELD_TEXT_CHECKED, []) or []:
            path = root / name
            problems += pattern_hits(e, path, read_text(path))
        problems += absent_hits(e, root)
        problems += read_problems(e, root)
        problems += architecture_problems(e, root)
        problems += product_problems(e)
    if report_failures(problems) == FAIL:
        return FAIL
    emit(OUT_PASS, msg("all_pass", contract=args.contract))
    return PASS


def cmd_source(args) -> int:
    """For a step that populates the cache: address, file, version, and the cache path, one per line."""
    fields = load_schema(args.schema)
    data = load_toml(args.contract)
    repo = validate(data, fields, str(args.contract))
    if repo.role != ROLE_REPO:
        repo.errors.append(msg("not_repo", name=args.contract))
    if not repo.errors and is_person(data):
        repo.errors.append(msg("person_no_source", name=args.contract, table=TABLE_SOURCE))
    if report_failures(repo.errors) == FAIL:
        return FAIL
    source = data[TABLE_SOURCE]
    for key in SOURCE_KEYS:
        print(source[key])
    print(cache_path(source[SOURCE_KEYS[0]], args.cache_dir))
    return PASS


def main(argv: list[str] | None = None) -> int:
    default_cache = Path(os.environ.get(ENV_CACHE_DIR, DEFAULT_CACHE_DIR))
    parser = argparse.ArgumentParser(prog="charter_check", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(f"--{ARG_SCHEMA}", type=Path, default=DEFAULT_SCHEMA)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser(CMD_VALIDATE, help="validate one file")
    p.add_argument(ARG_FILE, type=Path)

    p = sub.add_parser(CMD_CHECK, help="check a repo contract against its organization source")
    p.add_argument(ARG_CONTRACT, type=Path)
    p.add_argument(f"--{ARG_SOURCE}", type=Path, default=None)
    p.add_argument(f"--{ARG_CACHE_DIR.replace('_', '-')}", dest=ARG_CACHE_DIR, type=Path, default=default_cache)
    p.add_argument(f"--{ARG_JSON}", action="store_true")

    for command, help_text in ((CMD_INSTRUCTIONS, "check an instruction file against the contract"),
                               (CMD_TEXT, "check any text file against the pattern sets of the contract")):
        p = sub.add_parser(command, help=help_text)
        p.add_argument(ARG_FILE, type=Path)
        p.add_argument(f"--{ARG_CONTRACT}", type=Path, required=True)
        p.add_argument(f"--{ARG_SOURCE}", type=Path, default=None)
        p.add_argument(f"--{ARG_CACHE_DIR.replace('_', '-')}", dest=ARG_CACHE_DIR, type=Path, default=default_cache)

    for command, help_text in ((CMD_ALL, "run all contract checks on the declared files"),
                               (CMD_BOUNDARY, "print the settings of Claude Code for a run without a person")):
        p = sub.add_parser(command, help=help_text)
        p.add_argument(ARG_CONTRACT, type=Path)
        p.add_argument(f"--{ARG_SOURCE}", type=Path, default=None)
        p.add_argument(f"--{ARG_CACHE_DIR.replace('_', '-')}", dest=ARG_CACHE_DIR, type=Path, default=default_cache)
        p.add_argument(f"--{ARG_ROOT}", type=Path, default=None,
                       help="the root of the code; default: the folder of the contract")

    p = sub.add_parser(CMD_SOURCE, help="print the source of a repo contract and its cache path")
    p.add_argument(ARG_CONTRACT, type=Path)
    p.add_argument(f"--{ARG_CACHE_DIR.replace('_', '-')}", dest=ARG_CACHE_DIR, type=Path, default=default_cache)

    args = parser.parse_args(argv)
    commands = {CMD_VALIDATE: cmd_validate, CMD_CHECK: cmd_check, CMD_INSTRUCTIONS: cmd_instructions,
                CMD_TEXT: cmd_text, CMD_SOURCE: cmd_source, CMD_ALL: cmd_all, CMD_BOUNDARY: cmd_boundary}
    try:
        return commands[args.command](args)
    except CannotRun as e:
        emit(OUT_CANNOT_RUN, str(e))
        return CANNOT_RUN


if __name__ == "__main__":
    sys.exit(main())
