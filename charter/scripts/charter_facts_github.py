#!/usr/bin/env python3
"""Collect the facts of a change request from GitHub, into the facts file of the gates.

This script holds the reader of GitHub; `collect` of `charter_milestone.py` uses it. Python 3.11 or later, standard library only.

Commands:
  find    --repo owner/name (--pr N | --sha SHA)        Print "number=N" and "sha=SHA" of the change request.
  record  --repo owner/name --pr N --file record.json   Put the evidence record on the change request,
                                                        as one comment that each run updates.
  records --repo owner/name --last N                    Print the records of the last merged change requests.
  collect --repo owner/name --pr N --out facts.json     Write the facts file.
          [--sha SHA]                                   The commit that the facts describe.
          [--check name=result]...                      A check result given by the caller.
          [--check-run name]...                         A check read from the check runs of the head commit.
          [--review-workflow FILE]                      The repo has this reviewer workflow: read the severity line
                                                        of each report of the reviewer on the change request, and
                                                        the commit of the newest.
          [--code-review-workflow FILE]                 The repo has this reviewer of the code: read the severity
                                                        line of each of its reports, the commit of the newest, and
                                                        the line of the files that the newest did not read.
          [--comments FILE]                             With a reviewer workflow: write the comments of the change
                                                        request to FILE, as JSON, for the brief of an answer.

The token comes from the environment variable GITHUB_TOKEN. The workflow of GitHub sets it.

A read that GitHub answers with a server error, a status of 500 or above, is asked again: three tries, with
a pause of two seconds between them. When each try fails, the message says that the code host gave a server
error and that this is no verdict on the change request. An error of the request itself, a status of 400 to
499, is tried one time. So is a write: a second try could write two times.

Exit codes: 0 done, 2 the collection could not run. The message names the cause.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_setup as cs  # noqa: E402

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

CMD_FIND, CMD_COLLECT, CMD_RECORD, CMD_RECORDS = "find", "collect", "record", "records"
ENV_TOKEN = "GITHUB_TOKEN"
API = "https://api.github.com"
API_VERSION = "2022-11-28"
USER_AGENT = "charter-facts"
PAGE_SIZE = 100
RECORD_PAGES = 3   # closed change requests examined for the list of records
HTTP_NOT_FOUND = 404
# A server error of the code host: a read is asked again, with a pause between the tries.
HTTP_SERVER_ERROR = 500
TRIES, PAUSE_SECONDS = 3, 2.0
OUTPUT_NUMBER, OUTPUT_SHA = "number", "sha"

GRAPHQL_THREADS = """
query($owner: String!, $name: String!, $number: Int!, $after: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 100, after: $after) {
        nodes { isResolved }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""

# The text of a change request. A link to an issue is a closing keyword of the code host followed by `#N`
# (`Closes #N`, `Fixes #N`, `Resolves #N`; the case does not matter; a colon may follow the keyword), or
# `Part of #N`, which links without closing: the form of a change request of the Plan phase, the intent
# alone (#76). A bare `#N` in the text is a mention, not a link.
LINKED_ISSUE = re.compile(r"\b(?:clos(?:e|es|ed)|fix(?:es|ed)?|resolv(?:e|es|ed)|part of)\s*:?\s+#(\d+)\b", re.IGNORECASE)
REASON_LINE = re.compile(r"^No document change:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
FALSE_FAILURE_LINE = re.compile(r"^False failure:\s*([a-z0-9_-]+)\s*:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
DROPPED_FINDING_LINE = re.compile(r"^Dropped finding:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
FALSE_FINDING_LINE = re.compile(r"^False finding:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
# The block of an agent run: the marker line, then the line `Run:` right after it. Anyone who edits the text can
# write it, so it is read strictly; a wrong block gives no run and never fails the collection.
RUN_VALUE = re.compile(r"^(\w+)=(\S+)$")
RUN_COMMIT_FORM = re.compile(r"^[0-9a-fA-F]{7,64}$")
RUN_NUMBER_FORM = re.compile(r"^\d+(?:\.\d+)?$")

# The text of an issue: the line that names the intent of the work item, `Intent: intents/<part>.md`, or
# the older form, a heading `## Intent` with the path on the next line. The path keeps its case; a plan
# file at the old place, `intents/<part>.plan.md`, is not an intent.
INTENT_PATH = (re.escape(cg.INTENTS_DIR) + r"[A-Za-z0-9._/-]+(?<!" + re.escape(cg.OLD_PLAN_SUFFIX[:-len(cg.INTENT_SUFFIX)]) + r")"
               + re.escape(cg.INTENT_SUFFIX))
INTENT_LINE = re.compile(r"^(?:[Ii]ntent:|## Intent\s*\n+)\s*`?(" + INTENT_PATH + r")`?\s*$", re.MULTILINE)
ISSUE_BODY = "body"

# A report of the intent reviewer: a comment by the workflow account, with the marker of the skill. Each run
# posts a new comment, so each report stays on the change request.
REVIEW_MARKER = "<!-- charter-intent-review -->"
# A report of the reviewer of the code: the same form, with its own marker, so that the two reviews stay apart.
CODE_REVIEW_MARKER = "<!-- charter-code-review -->"
# The line of a report that names the commit it covers: directly under the first line with the marker, `Commit:`, one
# space, the commit, and only spaces or tabs after it. Each reader of the line calls `commit_of_report`: the facts of
# the code host, `has_commit` of `charter_review.py`, and the local run.
REPORT_COMMIT_LINE = re.compile(r"Commit: ([0-9a-fA-F]{7,64})[ \t]*")
# The comment of an answer of an agent on a change request names the head commit whose reports it answered.
ANSWERED_LINE = re.compile(r"^Answered commit:\s*([0-9a-fA-F]{7,64})\s*$", re.MULTILINE)
# A line of an answer that gives a finding to a person. The comment lists the lines of the answer after `- `.
PERSON_LINE = re.compile(r"^(?:[-*][ \t]+)?For a person:", re.MULTILINE)
SEVERITY_LINE = re.compile(r"^Highest open severity:\s*(" + "|".join(cg.SEVERITIES) + r")\b", re.IGNORECASE | re.MULTILINE)

# The record comment on a change request.
RECORD_MARKER = "<!-- charter-record -->"
RECORD_TITLE = "## Evidence record"
RECORD_FENCE_OPEN, RECORD_FENCE_CLOSE = "````json", "````"   # four backticks: a reason may contain three
RECORD_AUTHOR = "github-actions[bot]"   # the account that the token of a workflow uses
COMMENT_BODY, COMMENT_ID, COMMENT_USER, USER_LOGIN = "body", "id", "user", "login"
PR_MERGED_AT = "merged_at"

# Results of a job or a check run, mapped to the state of a check in the facts file.
CONCLUSION_SUCCESS = "success"
CHECK_FAIL, CHECK_PENDING = "fail", cg.CHECK_PENDING

# Keys of the API responses that this script reads.
PR_BODY, PR_TITLE, PR_NUMBER, PR_HEAD, HEAD_SHA = "body", "title", "number", "head", "sha"
PR_STATE, PR_OPEN, PR_BASE, BASE_REF, COMPARE_FILES = "state", "open", "base", "ref", "files"
REPO, FULL_NAME = "repo", "full_name"
FILE_NAME, FILE_STATUS, FILE_PREVIOUS = "filename", "status", "previous_filename"
FILE_ADDITIONS, FILE_DELETIONS, FILE_PATCH = "additions", "deletions", "patch"
STATUS_REMOVED, STATUS_RENAMED, STATUS_MODIFIED = cg.STATUS_REMOVED, cg.STATUS_RENAMED, cg.STATUS_MODIFIED
STATUS_ADDED = cg.STATUS_ADDED

# A move of Charter: each changed file is the contract or a workflow file that the setup step writes, and the change
# of the contract is the version line of the table [charter] alone. The list of the workflows is the one of the setup.
MOVE_WORKFLOWS = frozenset(path for path in cs.WRITTEN.values() if path.startswith(cs.WORKFLOWS + "/"))
MOVE_STATUSES = (STATUS_MODIFIED, STATUS_ADDED)     # a renamed or a removed workflow is no move
MOVE_TABLE = "charter"
VERSION_ROW = re.compile(r'[ \t]*version[ \t]*=[ \t]*"[0-9]+(?:\.[0-9]+)*"[ \t]*')
TABLE_ROW = re.compile(r"[ \t]*\[\[?([^\[\]]*)\]\]?[ \t]*(?:#.*)?")
# The added text of a change request, for the gate `private`. A part of a patch starts with a line `@@ -a,b +c,d @@`;
# its first line in the new file is c. The lines before the first part, such as `+++ b/<path>`, are no added lines.
HUNK_HEADER = re.compile(r"^@@ -[0-9]+(?:,[0-9]+)? \+([0-9]+)(?:,[0-9]+)? @@")
COMMIT_SHA, COMMIT_DATA, COMMIT_MESSAGE, COMPARE_COMMITS = "sha", "commit", "message", "commits"
# The count of the commits: `commits` in the data of a change request, `total_commits` in a comparison. The code host
# lists at most 250 commits of a change request or of a comparison.
PR_COMMITS, COMPARE_TOTAL = "commits", "total_commits"
ISSUE_STATE, ISSUE_IS_PR, ISSUE_LABELS, LABEL_NAME = "state", "pull_request", "labels", "name"
RUNS, RUN_NAME, RUN_CONCLUSION, RUN_STATUS, RUN_COMPLETED = "check_runs", "name", "conclusion", "status", "completed"

MSG = {
    "no_token": f"no token: set the environment variable {ENV_TOKEN}",
    "bad_repo": "the repo must be owner/name: {repo}",
    "bad_check": "a check must be name=result: {check}",
    "no_pr_for_sha": "no open change request has the head commit {sha}",
    "http": "GitHub answered {code} for {url}: {detail}",
    "http_server": ("the code host gave a server error: GitHub answered {code} for {url} in each of {tries} tries. "
                    "This is no verdict on the change request; start the workflow again. {detail}"),
    "network": "GitHub is not reachable: {url}: {error}",
    "graphql": "GitHub answered errors for the review threads: {errors}",
    "graphql_query": "GitHub answered errors for a query of the GraphQL API: {errors}",
    "record_done": "record {action} on change request {number}",
    "record_left": ("record not written on change request {number}: the record is of the commit {commit}, and the "
                    "head commit is {head}. The record of the head commit stays"),
    "record_line": "#{number}\t{verdict}\ttier {tier}\t{time}\tscripts {scripts}\tfalse failures {false}",
    "written": "facts written: {path} ({files} files, {issues} issues, {threads} unresolved threads, checks {checks})",
}


def msg(message_id: str, **values: object) -> str:
    return MSG[message_id].format(**values)


# ---------------------------------------------------------------------------
# Pure functions: from API data to facts. Tested without a network.
# ---------------------------------------------------------------------------


def issue_numbers(text: str) -> list[int]:
    """The issues that a text links with a closing keyword or with `Part of`, in order, each once. A bare `#N`
    is a mention and links nothing: a sentence that names a later issue must not make the verdict demand its plan."""
    seen: list[int] = []
    for match in LINKED_ISSUE.finditer(text or ""):
        number = int(match.group(1))
        if number not in seen:
            seen.append(number)
    return seen


def recorded_reason(text: str) -> str | None:
    match = REASON_LINE.search(text or "")
    return match.group(1) if match else None


def false_failures(text: str) -> list[dict]:
    """The false failures that a person recorded in the text: one line each."""
    return [{cg.JSON_KEY_GATE: gate.lower(), "reason": reason} for gate, reason in FALSE_FAILURE_LINE.findall(text or "")]


def finding_lines(text: str) -> tuple[list[str], list[str]]:
    """The findings that the author dropped, and the findings that the leader marked as false."""
    return DROPPED_FINDING_LINE.findall(text or ""), FALSE_FINDING_LINE.findall(text or "")


def run_blocks(text: str) -> list[dict | None]:
    """Each block of an agent run in the text, in order: the marker line, then the line `Run:`. The four values
    may come in any order, each once; `none` gives no value. A marker whose next line is no line `Run:`, or
    whose line has a missing or unknown name, a value that is no number, or a commit that is no identifier,
    gives None for its place."""
    lines = [line.strip() for line in (text or "").splitlines()]
    blocks: list[dict | None] = []
    for i, marker in enumerate(lines):
        if marker == cg.RUN_MARKER:
            blocks.append(one_run(lines[i + 1]) if i + 1 < len(lines) else None)
    return blocks


def one_run(line: str) -> dict | None:
    """The values of one line `Run:`, or None when the line has not the right form."""
    if not line.startswith(cg.RUN_LINE):
        return None
    values: dict[str, str] = {}
    for item in line[len(cg.RUN_LINE):].split():
        match = RUN_VALUE.match(item)
        if not match or match.group(1) in values:
            return None
        values[match.group(1)] = match.group(2)
    if set(values) != {cg.RUN_COMMIT, *cg.RUN_NUMBERS} or not RUN_COMMIT_FORM.match(values[cg.RUN_COMMIT]):
        return None
    run: dict = {cg.RUN_COMMIT: values[cg.RUN_COMMIT].lower()}
    for key in cg.RUN_NUMBERS:
        value = values[key]
        if value == cg.RUN_NONE:
            run[key] = None
        elif RUN_NUMBER_FORM.match(value):
            run[key] = float(value) if "." in value else int(value)
        else:
            return None
    return run


def run_block(text: str) -> dict | None:
    """The fact `run`, or None when the text holds no block of an agent run or its last block has not the right
    form. The first block is the run that built the change request, and each later one is an answer of an
    agent to the reviewers. The commit is the one of the last block. Each number is the sum of the blocks in
    the right form that hold it, or no value when none holds it. With more than one such block, `agent_runs`
    is their number."""
    blocks = run_blocks(text)
    if not blocks or blocks[-1] is None:
        return None
    good = [block for block in blocks if block is not None]
    run: dict = {cg.RUN_COMMIT: good[-1][cg.RUN_COMMIT]}
    for key in cg.RUN_NUMBERS:
        held = [block[key] for block in good if block[key] is not None]
        run[key] = (sum(held) if len(held) > 1 else held[0]) if held else None
    if len(good) > 1:
        run[cg.RUN_COUNT] = len(good)
    return run


def removed_paths(files: list[dict]) -> set[str]:
    """The paths that the change request removes: the files with the status removed, and the previous name of
    the files with the status renamed. An intent among them needs no plan (#71)."""
    gone = {f[FILE_NAME] for f in files if f.get(FILE_STATUS) == STATUS_REMOVED}
    gone |= {f[FILE_PREVIOUS] for f in files if f.get(FILE_STATUS) == STATUS_RENAMED and f.get(FILE_PREVIOUS)}
    return gone


def changed_details(files: list[dict]) -> list[dict]:
    """The fact `changed_details`: for each changed file its path, its status as the code host names it, its earlier
    path when the code host gives one, and its count of deleted lines. The count is null when the code host gives
    none, and for a modified file with no added and no deleted line, such as a binary file: its lines are not known."""
    out = []
    for f in files:
        status, deleted, added = f.get(FILE_STATUS), f.get(FILE_DELETIONS), f.get(FILE_ADDITIONS)
        count = deleted if isinstance(deleted, int) and not isinstance(deleted, bool) and deleted >= 0 else None
        if status == STATUS_MODIFIED and count == 0 and not added:
            count = None
        previous = f.get(FILE_PREVIOUS)
        out.append({cg.DETAIL_PATH: f[FILE_NAME], cg.DETAIL_STATUS: status if isinstance(status, str) else "",
                    cg.DETAIL_PREVIOUS: previous if isinstance(previous, str) and previous else None, cg.DETAIL_DELETED: count})
    return out


def charter_move(files: list[dict]) -> bool | None:
    """The fact `charter_move`: whether the change request moves the repo to another version of Charter and holds
    nothing else. True when at least one file changed, each changed file is the contract, modified, or a workflow
    file that the setup step writes, modified or added, and the patch of the contract holds one removed line and one
    added line, each a version line `version = "<numbers with points>"` of the table [charter]. The table of a line is
    the last table header above it in its part of the patch. False for each other change, also for a change with no
    change of the contract. None when the code host gives no patch of the contract, or the patch shows no table
    header above the changed line: the collector writes no fact then, and the change request is no move."""
    if not files:
        return False
    contract = None
    for f in files:
        name, status = f.get(FILE_NAME), f.get(FILE_STATUS)
        if name == cs.CONTRACT_FILE and status == STATUS_MODIFIED:
            contract = f
        elif name not in MOVE_WORKFLOWS or status not in MOVE_STATUSES:
            return False
    if contract is None:
        return False
    patch = contract.get(FILE_PATCH)
    if not isinstance(patch, str) or not patch:
        return None
    changed: list[tuple[str, str, str | None]] = []    # the mark, the text, and the table of each changed line
    table = None
    for line in patch.splitlines():
        if line.startswith("@@"):
            table = None    # a new part of the patch: the table above it is not shown
        elif line.startswith(("-", "+")):
            changed.append((line[:1], line[1:], table))
        elif not line.startswith("\\"):
            header = TABLE_ROW.fullmatch(line[1:])
            if header:
                table = header.group(1).strip()
    if [mark for mark, _, _ in changed] != ["-", "+"] or not all(VERSION_ROW.fullmatch(text) for _, text, _ in changed):
        return False
    if any(found is None for _, _, found in changed):
        return None
    return all(found == MOVE_TABLE for _, _, found in changed)


def patch_lines(patch: str) -> list[tuple[int, str]] | None:
    """The added lines of the patch of one file, each with its number in the new file, in order. A removed line and
    a line of context add nothing; a line before the first part of the patch is a header. None when a part has a
    first line that does not have the form of a part: the collector cannot number its lines."""
    out: list[tuple[int, str]] = []
    number = None
    for line in patch.splitlines():
        if line.startswith("@@"):
            match = HUNK_HEADER.match(line)
            if not match:
                return None
            number = int(match.group(1))
        elif number is None or line.startswith(("-", "\\")):
            continue
        elif line.startswith("+"):
            out.append((number, line[1:]))
            number += 1
        else:
            number += 1
    return out


def added_text(pr: dict, files: list[dict], commits: list[dict], total: object = None) -> dict:
    """The fact `added_text`: the added lines of each changed file from its patch, with the line numbers of the new
    file; the changed files whose patch the code host does not give, or gives in a form that the collector cannot
    number; the title and the text of the change request; the message of each commit; and `total`, the count of the
    commits that the code host names, when it is a whole number. A removed file adds no text, and neither does a file
    with no patch and no added and no deleted line: a renamed file, an empty new file, or a change of the mode only.
    A commit with no identifier or no message is left out."""
    lines: list[dict] = []
    not_read: list[str] = []
    for f in files:
        name, status, patch = f.get(FILE_NAME), f.get(FILE_STATUS), f.get(FILE_PATCH)
        if not isinstance(name, str) or status == STATUS_REMOVED:
            continue
        found = patch_lines(patch) if isinstance(patch, str) else None
        if found is None:
            if not (patch is None and f.get(FILE_ADDITIONS) == 0 and f.get(FILE_DELETIONS) == 0):
                not_read.append(name)
            continue
        lines += [{cg.ADDED_PATH: name, cg.ADDED_LINE: number, cg.ADDED_LINE_TEXT: text} for number, text in found]
    kept = []
    for c in commits:
        data = c.get(COMMIT_DATA) if isinstance(c, dict) else None
        sha, message = c.get(COMMIT_SHA) if isinstance(c, dict) else None, data.get(COMMIT_MESSAGE) if isinstance(data, dict) else None
        if isinstance(sha, str) and sha and isinstance(message, str):
            kept.append({cg.ADDED_COMMIT: sha, cg.ADDED_MESSAGE: message})
    whole = isinstance(total, int) and not isinstance(total, bool) and total >= 0
    return {cg.ADDED_LINES: lines, cg.ADDED_NOT_READ: not_read, cg.ADDED_TITLE: pr.get(PR_TITLE) or "",
            cg.ADDED_TEXT: pr.get(PR_BODY) or "", cg.ADDED_COMMITS: kept, **({cg.ADDED_COMMIT_COUNT: total} if whole else {})}


def label_names(issue: dict) -> list[str]:
    """The names of the labels of an issue of the code host."""
    return [str(label.get(LABEL_NAME) or "") if isinstance(label, dict) else str(label) for label in issue.get(ISSUE_LABELS) or []]


def linked_issue(number: int, issue: dict, approval: dict | None) -> dict:
    """One item of `linked_issues`: the number, the state, the labels when the API data holds them, and, with the
    approval facts of the issue, whether it holds an approval and the line `Tier:` of the newest one."""
    item = {cg.ISSUE_NUMBER: number, cg.ISSUE_STATE: issue[ISSUE_STATE]}
    if isinstance(issue.get(ISSUE_LABELS), list):
        item[cg.ISSUE_LABELS] = label_names(issue)
    if approval is not None:
        item[cg.ISSUE_APPROVED] = approval[cg.ISSUE_APPROVED]
        item[cg.ISSUE_APPROVED_TIER] = approval[cg.ISSUE_APPROVED_TIER]
    return item


def intent_paths(issues: dict[int, dict | None]) -> list[str]:
    """The intents that the linked issues name, in order, each once."""
    seen: list[str] = []
    for issue in issues.values():
        if issue is None or ISSUE_IS_PR in issue:
            continue
        for path in INTENT_LINE.findall(issue.get(ISSUE_BODY) or ""):
            if path not in seen:
                seen.append(path)
    return seen


def is_report(comment: dict, author: str, marker: str) -> bool:
    """Whether the comment is a report of the reviewer of the marker: a comment of the account of the workflow whose
    body starts with the marker. The `--jq` filters of the workflows of the reviewers select the comments with the
    same two conditions, so a comment that only quotes a marker in its text is no report on either side. A posted
    report starts with its marker, because the step that posts cuts the final answer of the reviewer at its marker."""
    body = comment.get(COMMENT_BODY) or ""
    return (comment.get(COMMENT_USER) or {}).get(USER_LOGIN) == author and body.startswith(marker)


def highest_severity(comments: list[dict], author: str) -> str | None:
    """The severity line of the newest report of the reviewer; None before the first report or when the
    newest report has no such line. The API lists the comments oldest first; a reviewer that posts a new
    comment instead of an update must not leave an old severity in force."""
    for comment in reversed(comments):
        body = comment.get(COMMENT_BODY) or ""
        if is_report(comment, author, REVIEW_MARKER):
            match = SEVERITY_LINE.search(body)
            return match.group(1).lower() if match else None
    return None


def review_reports(comments: list[dict], author: str, marker: str = REVIEW_MARKER) -> list[str | None]:
    """The severity line of each report with the marker, oldest first, as the API lists the comments. A report
    without the line gives None for its place. A comment of another author, and one that does not start with the
    marker, is no report (`is_report`)."""
    out: list[str | None] = []
    for comment in comments:
        body = comment.get(COMMENT_BODY) or ""
        if is_report(comment, author, marker):
            match = SEVERITY_LINE.search(body)
            out.append(match.group(1).lower() if match else None)
    return out


def answered_commits(comments: list[dict], author: str) -> list[str]:
    """The head commits that an answer of an agent handled: the line `Answered commit:` of each comment of
    the author that holds the marker of a run, oldest first, each commit once."""
    out: list[str] = []
    for comment in comments:
        body = comment.get(COMMENT_BODY) or ""
        if (comment.get(COMMENT_USER) or {}).get(USER_LOGIN) == author and cg.RUN_MARKER in body:
            for commit in ANSWERED_LINE.findall(body):
                if commit.lower() not in out:
                    out.append(commit.lower())
    return out


def answer_reports(comments: list[dict], author: str) -> list[dict]:
    """The fact `answer_reports`: one item for each comment of an answer of an agent (a comment of the author with the
    marker of a run and the line `Answered commit:`), oldest first, as the API lists the comments. An item holds, for
    each reviewer with a report before that comment, the severity line of its newest such report, or None for a report
    with no such line; the key of a reviewer with no report before it is absent. A comment of another account is no
    answer and no report (`is_report`)."""
    out: list[dict] = []
    newest: dict[str, str | None] = {}
    markers = ((REVIEW_MARKER, cg.ANSWER_INTENT_REVIEW), (CODE_REVIEW_MARKER, cg.ANSWER_CODE_REVIEW))
    for comment in comments:
        body = comment.get(COMMENT_BODY) or ""
        for marker, key in markers:
            if is_report(comment, author, marker):
                match = SEVERITY_LINE.search(body)
                newest[key] = match.group(1).lower() if match else None
        if (comment.get(COMMENT_USER) or {}).get(USER_LOGIN) == author and cg.RUN_MARKER in body and ANSWERED_LINE.search(body):
            out.append(dict(newest))
    return out


def person_points(comments: list[dict], author: str) -> int | None:
    """The count of the lines `For a person:` in the newest comment of an answer: a comment of the author with the
    marker of a run and the line `Answered commit:`. None when no such comment exists. A comment of another
    account is no fact."""
    newest = None
    for comment in comments:
        body = comment.get(COMMENT_BODY) or ""
        if (comment.get(COMMENT_USER) or {}).get(USER_LOGIN) == author and cg.RUN_MARKER in body and ANSWERED_LINE.search(body):
            newest = body
    return None if newest is None else len(PERSON_LINE.findall(newest))


def newest_report(comments: list[dict], author: str, marker: str) -> str | None:
    """The text of the newest report with the marker, or None before the first report. A report starts with the
    marker (`is_report`)."""
    for comment in reversed(comments):
        body = comment.get(COMMENT_BODY) or ""
        if is_report(comment, author, marker):
            return body
    return None


def commit_of_report(report: str, marker: str = CODE_REVIEW_MARKER) -> str | None:
    """The commit of the line `Commit:` directly under the first line of the report that holds the marker, as the
    report writes it; None when that line is no such line."""
    lines = report.splitlines()
    at = next((i for i, line in enumerate(lines) if marker in line), None)
    if at is None or at + 1 >= len(lines):
        return None
    found = REPORT_COMMIT_LINE.fullmatch(lines[at + 1])
    return found.group(1) if found else None


def report_commit(comments: list[dict], author: str, marker: str) -> str | None:
    """The line `Commit:` of the newest report with the marker, in small letters; None before the first report, or
    when the newest report has no such line. A report starts with the marker (`is_report`)."""
    for comment in reversed(comments):
        body = comment.get(COMMENT_BODY) or ""
        if is_report(comment, author, marker):
            found = commit_of_report(body, marker)
            return found.lower() if found else None
    return None


def code_review_unread(comments: list[dict], author: str) -> list[str] | None:
    """The files that the newest report of the reviewer of the code did not read: an empty list for `none`, and
    None before the first report or for a report with no such line. A comment of another account is no report."""
    report = newest_report(comments, author, CODE_REVIEW_MARKER)
    return None if report is None else cg.unread_files(report)


def code_review_judgments(comments: list[dict], author: str) -> tuple[dict[str, str] | None, list[int] | None]:
    """What the newest report of the reviewer of the code says on the changed tests and on the findings that an
    agent of a run dropped: each path of a line `Test change:` with its answer, and the two counts of the line of
    the dropped findings. Each is None before the first report; the counts are None for a report with no such
    line. A comment of another account is no report."""
    report = newest_report(comments, author, CODE_REVIEW_MARKER)
    return (None, None) if report is None else (cg.test_judgments(report), cg.drop_judgment(report))


def comment_body(record: dict) -> str:
    """The comment that carries the record: a marker, a short table, and the JSON."""
    checks = ", ".join(f"{name} {state}" for name, state in record.get(cg.FACT_CHECKS, {}).items())
    rows = [
        ("Verdict", record.get(cg.JSON_KEY_VERDICT)),
        ("Tier", f"{record.get(cg.JSON_KEY_TIER)}, the {record.get(cg.JSON_KEY_APPROVER)} merges"),
        ("Checks", checks or "none"),
        ("Source", record.get(cg.JSON_KEY_SOURCE)),
        ("Scripts", record.get(cg.RECORD_KEYS[3]) or "unknown"),
        ("Time", record.get(cg.RECORD_KEYS[2])),
    ]
    if record.get(cg.FACT_HEAD_COMMIT):
        rows.insert(1, ("Commit", record[cg.FACT_HEAD_COMMIT]))
    table = "\n".join(f"| {k} | {v} |" for k, v in rows)
    return (f"{RECORD_MARKER}\n{RECORD_TITLE}\n\n| | |\n|---|---|\n{table}\n\n"
            f"{RECORD_FENCE_OPEN}\n{json.dumps(record, indent=2)}\n{RECORD_FENCE_CLOSE}\n")


def record_from_comment(body: str) -> dict | None:
    """The record inside a comment, or None when the comment is not a record."""
    if not body or RECORD_MARKER not in body or RECORD_FENCE_OPEN not in body:
        return None
    start = body.index(RECORD_FENCE_OPEN) + len(RECORD_FENCE_OPEN)
    end = body.rfind(RECORD_FENCE_CLOSE)
    if end <= start:
        return None
    try:
        return json.loads(body[start:end])
    except json.JSONDecodeError:
        return None


def is_record_comment(comment: dict, author: str) -> bool:
    """Only a comment by the workflow account counts; a person cannot forge or hijack the record."""
    return ((comment.get(COMMENT_USER) or {}).get(USER_LOGIN) == author
            and RECORD_MARKER in (comment.get(COMMENT_BODY) or ""))


def check_state(conclusion: str | None) -> str:
    """The state of a check from a job result or a check-run conclusion."""
    if conclusion == CONCLUSION_SUCCESS:
        return cg.CHECK_PASS
    return CHECK_PENDING if conclusion is None else CHECK_FAIL


def conclusions(runs: list[dict], names: list[str]) -> dict[str, str | None]:
    """The conclusion of the newest completed check run of each name; None when none completed."""
    out: dict[str, str | None] = {name: None for name in names}
    for run in runs:                                   # the API lists the newest first
        name = run.get(RUN_NAME)
        if name in out and out[name] is None and run.get(RUN_STATUS) == RUN_COMPLETED:
            out[name] = run.get(RUN_CONCLUSION)
    return out


def branch_facts(pr: dict) -> dict:
    """The branch of the change request, its state, and whether it comes from a fork. A value that the API
    data does not hold is left out."""
    head, base = pr.get(PR_HEAD) or {}, pr.get(PR_BASE) or {}
    out: dict = {}
    if isinstance(head.get(BASE_REF), str):
        out[cg.FACT_HEAD_BRANCH] = head[BASE_REF]
    if isinstance(pr.get(PR_STATE), str):
        out[cg.FACT_STATE] = pr[PR_STATE]
    names = [(side.get(REPO) or {}).get(FULL_NAME) for side in (head, base)]
    if all(isinstance(name, str) for name in names):
        out[cg.FACT_FROM_FORK] = names[0] != names[1]
    return out


def build_facts(pr: dict, files: list[dict], issues: dict[int, dict | None], unresolved: int,
                checks: dict[str, str | None], review: list[str | None] | None = None,
                plans: dict[str, bool | str | None] | None = None, removed: set[str] | None = None,
                code_review: list[str | None] | None = None, code_commit: str | None = None,
                head: str | None = None, review_commit: str | None = None,
                answered: list[str] | None = None, answers: list[dict] | None = None, unread: list[str] | None = None,
                approvals: dict[int, dict] | None = None, tests: dict[str, str] | None = None,
                drops: list[int] | None = None, person: int | None = None, commits: list[dict] | None = None,
                commit_count: object = None) -> dict:
    """The facts file, from the API data. Numbers that are not issues are left out. The review loop
    facts are written only when the caller named a reviewer workflow: `review` holds the severity line of each
    report, oldest first; the round count and the newest severity come from it; `review_commit` is the line
    `Commit:` of the newest report. `plans` says, for each intent that
    a linked issue names, the path of its plan at the commit (a string), or whether it exists (a boolean); `removed` holds the paths that the change
    request removes or renames away, and an intent among them is marked, so that the gate asks no plan for it.
    The facts of the code review are written only when the caller named the reviewer of the code: `code_review`
    holds the severity line of each of its reports, oldest first, and `code_commit` the commit of the newest;
    `unread` holds the files that the newest did not read, and its fact is written only when that report has the line.
    `head` is the commit that the facts describe. The fact `run` is written only when the text of the change
    request holds a block of an agent run in the right form. `answered` holds the head commits that an answer
    of an agent handled, and `answers` the reports before each answer of an agent (`answer_reports`); both are
    written when the caller read the comments. `person` is the count of the lines `For a person:` of the newest
    answer, written only when such an answer exists. `approvals` holds, for each linked issue, whether it holds an approval
    of a milestone and the line `Tier:` of the newest one; each linked issue carries them when the caller gives them.
    `changed_details` is written for each file of the list, and `charter_move` when `charter_move` gives a value. `tests` and `drops` hold what the newest report of the
    code review says on the changed tests and on the dropped findings of an agent; each fact is written only when
    the caller gives it. `commits` holds the commits of the change request as the code host lists them; with them, the
    fact `added_text` is written, from the files, the title, the text, and the commits, with `commit_count`, the count
    of the commits that the code host names. The record never holds it."""
    linked = [linked_issue(number, issue, (approvals or {}).get(number))
              for number, issue in issues.items()
              if issue is not None and ISSUE_IS_PR not in issue]
    text = f"{pr.get(PR_TITLE) or ''}\n{pr.get(PR_BODY) or ''}"
    loop = {} if review is None else {cg.FACT_REVIEW_REPORTS: review, cg.FACT_REVIEW_ROUNDS: len(review),
                                      cg.FACT_REVIEW_SEVERITY: review[-1] if review else None,
                                      cg.FACT_REVIEW_COMMIT: review_commit}
    code = {} if code_review is None else {cg.FACT_CODE_REVIEW_REPORTS: code_review, cg.FACT_CODE_REVIEW_COMMIT: code_commit}
    run = run_block(pr.get(PR_BODY) or "")
    move = charter_move(files)
    return {
        cg.FACT_CHANGE_REQUEST: pr[PR_NUMBER],
        cg.FACT_LINKED_ISSUES: linked,
        cg.FACT_CHANGED_FILES: [f[FILE_NAME] for f in files],
        cg.FACT_CHANGED_DETAILS: changed_details(files),
        **({} if move is None else {cg.FACT_CHARTER_MOVE: move}),
        **({} if commits is None else {cg.FACT_ADDED_TEXT: added_text(pr, files, commits, commit_count)}),
        cg.FACT_REASON: recorded_reason(text),
        cg.FACT_UNRESOLVED_THREADS: unresolved,
        cg.FACT_CHECKS: {name: check_state(result) for name, result in checks.items()},
        cg.FACT_FALSE_FAILURES: false_failures(text),
        cg.FACT_DROPPED_FINDINGS: finding_lines(text)[0],
        cg.FACT_FALSE_FINDINGS: finding_lines(text)[1],
        cg.FACT_INTENTS: [{cg.INTENT_PATH: path, cg.INTENT_PLAN: bool(found), cg.INTENT_REMOVED: path in (removed or set()),
                           **({cg.INTENT_PLAN_PATH: found} if isinstance(found, str) and found else {})}
                          for path, found in (plans or {}).items()],
        cg.FACT_HEAD_COMMIT: head,
        **loop,
        **code,
        **({} if run is None else {cg.FACT_RUN: run}),
        **({} if answered is None else {cg.FACT_ANSWERED: answered}),
        **({} if answers is None else {cg.FACT_ANSWER_REPORTS: answers}),
        **({} if person is None else {cg.FACT_PERSON_POINTS: person}),
        **({} if unread is None else {cg.FACT_CODE_REVIEW_UNREAD: unread}),
        **({} if tests is None else {cg.FACT_CODE_REVIEW_TESTS: tests}),
        **({} if drops is None else {cg.FACT_CODE_REVIEW_DROPS: drops}),
        **branch_facts(pr),
    }


# ---------------------------------------------------------------------------
# GitHub
# ---------------------------------------------------------------------------


class GitHub:
    def __init__(self, token: str):
        self.token = token

    def _request(self, url: str, data: dict | None = None, optional: bool = False, method: str | None = None,
                 again: bool = True) -> object:
        """One request. A read that the code host answers with a server error is asked again, TRIES times in all;
        a write, `again=False`, is tried one time, because a second try could write two times."""
        body = json.dumps(data).encode() if data is not None else None
        request = urllib.request.Request(url, data=body, method=method, headers={
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": USER_AGENT,
            "Content-Type": "application/json",
        })
        tries = TRIES if again else 1
        for attempt in range(1, tries + 1):
            try:
                with urllib.request.urlopen(request) as response:
                    return json.load(response)
            except urllib.error.HTTPError as e:
                if optional and e.code == HTTP_NOT_FOUND:
                    return None
                detail = e.read().decode(errors="replace")[:200]
                e.close()
                if e.code < HTTP_SERVER_ERROR or not again:
                    raise cc.CannotRun(msg("http", code=e.code, url=url, detail=detail))
                if attempt == tries:
                    # One line: the workflow gives the first line of the message to the title of the check.
                    raise cc.CannotRun(msg("http_server", code=e.code, url=url, tries=tries, detail=" ".join(detail.split())))
                time.sleep(PAUSE_SECONDS)
            except urllib.error.URLError as e:
                raise cc.CannotRun(msg("network", url=url, error=e.reason))

    def get(self, path: str, optional: bool = False) -> object:
        return self._request(f"{API}{path}", optional=optional)

    def send(self, path: str, data: dict, method: str) -> object:
        return self._request(f"{API}{path}", data=data, method=method, again=False)

    def pages(self, path: str) -> list:
        items: list = []
        page = 1
        while True:
            batch = self.get(f"{path}?per_page={PAGE_SIZE}&page={page}")
            items.extend(batch)
            if len(batch) < PAGE_SIZE:
                return items
            page += 1

    def graphql(self, query: str, variables: dict) -> dict:
        """The data of one query of the GraphQL API. An answer with errors cannot run."""
        data = self._request(f"{API}/graphql", {"query": query, "variables": variables})
        if not isinstance(data, dict) or data.get("errors") or not isinstance(data.get("data"), dict):
            raise cc.CannotRun(msg("graphql_query", errors=data.get("errors") if isinstance(data, dict) else data))
        return data["data"]

    def unresolved_threads(self, owner: str, name: str, number: int) -> int:
        unresolved = 0
        after = None
        while True:
            data = self._request(f"{API}/graphql", {"query": GRAPHQL_THREADS,
                                                    "variables": {"owner": owner, "name": name, "number": number, "after": after}})
            if data.get("errors"):
                raise cc.CannotRun(msg("graphql", errors=data["errors"]))
            threads = data["data"]["repository"]["pullRequest"]["reviewThreads"]
            unresolved += sum(1 for t in threads["nodes"] if not t["isResolved"])
            if not threads["pageInfo"]["hasNextPage"]:
                return unresolved
            after = threads["pageInfo"]["endCursor"]


def open_change_request(prs: list[dict]) -> dict | None:
    """The first open change request of a list; a closed one never counts."""
    return next((pr for pr in prs if pr.get(PR_STATE) == PR_OPEN), None)


def find(repo: str, github: GitHub, number: int | None, sha: str | None) -> tuple[int, str]:
    """The number and the head commit of a change request, from its number or its head commit."""
    if number is not None:
        pr = github.get(f"/repos/{repo}/pulls/{number}")
        return pr[PR_NUMBER], pr[PR_HEAD][HEAD_SHA]
    pr = open_change_request(github.get(f"/repos/{repo}/commits/{sha}/pulls"))
    if pr is None:
        raise cc.CannotRun(msg("no_pr_for_sha", sha=sha))
    return pr[PR_NUMBER], sha


def collect(repo: str, number: int, given: dict[str, str], run_names: list[str], github: GitHub,
            sha: str | None = None, review_workflow: str | None = None, author: str = RECORD_AUTHOR,
            code_review_workflow: str | None = None, comments_out: Path | None = None) -> dict:
    """The facts of a change request. With a commit, the files and the check runs are those of that commit,
    so that they agree with the check that is published on it. With `comments_out`, the comments of the change
    request go to that file as JSON, for the brief of an answer."""
    owner, name = repo.split("/", 1)
    pr = github.get(f"/repos/{repo}/pulls/{number}")
    commit = sha or pr[PR_HEAD][HEAD_SHA]
    if sha and sha != pr[PR_HEAD][HEAD_SHA]:
        compared = github.get(f"/repos/{repo}/compare/{pr[PR_BASE][BASE_REF]}...{sha}")
        files, commits = compared.get(COMPARE_FILES, []), compared.get(COMPARE_COMMITS) or []
        commit_count = compared.get(COMPARE_TOTAL)
    else:
        files = github.pages(f"/repos/{repo}/pulls/{number}/files")
        commits = github.pages(f"/repos/{repo}/pulls/{number}/commits")
        commit_count = pr.get(PR_COMMITS)
    text = f"{pr.get(PR_TITLE) or ''}\n{pr.get(PR_BODY) or ''}"
    issues = {k: github.get(f"/repos/{repo}/issues/{k}", optional=True) for k in issue_numbers(text) if k != number}
    unresolved = github.unresolved_threads(owner, name, number)
    checks: dict[str, str | None] = dict(given)
    if run_names:
        runs = github.get(f"/repos/{repo}/commits/{commit}/check-runs?per_page={PAGE_SIZE}")
        checks.update(conclusions(runs.get(RUNS, []), run_names))
    review, review_commit, code_review, code_commit, answered, answers, unread = None, None, None, None, None, None, None
    tests, drops, person = None, None, None
    if review_workflow or code_review_workflow:
        comments = github.pages(f"/repos/{repo}/issues/{number}/comments")
        answered = answered_commits(comments, author)
        answers = answer_reports(comments, author)
        person = person_points(comments, author)
        if comments_out is not None:
            comments_out.write_text(json.dumps(comments), encoding="utf-8")
        if review_workflow:
            review = review_reports(comments, author)
            review_commit = report_commit(comments, author, REVIEW_MARKER)
        if code_review_workflow:
            code_review = review_reports(comments, author, CODE_REVIEW_MARKER)
            code_commit = report_commit(comments, author, CODE_REVIEW_MARKER)
            unread = code_review_unread(comments, author)
            tests, drops = code_review_judgments(comments, author)
    approvals = {k: issue_approval(github, repo, k) for k, issue in issues.items() if issue is not None and ISSUE_IS_PR not in issue}
    # The plan exists at `plans/<part>.md`, or at the old place `intents/<part>.plan.md`; the first place found is recorded.
    plans = {intent: next((found for found in (place(intent) for place in (cg.plan_of, cg.old_plan_of))
                           if github.get(f"/repos/{repo}/contents/{found}?ref={commit}", optional=True) is not None), None)
             for intent in intent_paths(issues)}
    return build_facts(pr, files, issues, unresolved, checks, review, plans, removed_paths(files),
                       code_review, code_commit, commit, review_commit, answered, answers, unread, approvals, tests, drops,
                       person, commits, commit_count)


def issue_approval(github: GitHub, repo: str, number: int) -> dict:
    """Whether the issue holds an approval of a milestone and the line `Tier:` of the newest one. The reader of the
    start of a milestone decides: only a comment of the account of the workflow that begins with its marker counts."""
    import charter_milestone as cm   # here, not at the top: that script reads this one
    comments = cm.as_comments(github.pages(f"/repos/{repo}/issues/{number}/comments"))
    return {cg.ISSUE_APPROVED: cm.newest_approval(comments) is not None, cg.ISSUE_APPROVED_TIER: cm.approved_tier(comments)}


def other_head(repo: str, number: int, record: dict, github: GitHub) -> str | None:
    """The head commit of the change request when the record is of another commit, else None. A run of the
    verdict for an earlier commit can end after the run for the head commit: its record must not take the place
    of the record of the head. A record that names no commit, from an older gate, is of no other commit."""
    commit = record.get(cg.FACT_HEAD_COMMIT)
    if not isinstance(commit, str) or not commit:
        return None
    head = ((github.get(f"/repos/{repo}/pulls/{number}") or {}).get(PR_HEAD) or {}).get(HEAD_SHA)
    return head if isinstance(head, str) and head and head.lower() != commit.lower() else None


def put_record(repo: str, number: int, record: dict, github: GitHub, author: str) -> str:
    """Create or update the one record comment of a change request. Returns 'created' or 'updated'."""
    body = comment_body(record)
    for comment in github.pages(f"/repos/{repo}/issues/{number}/comments"):
        if is_record_comment(comment, author):
            github.send(f"/repos/{repo}/issues/comments/{comment[COMMENT_ID]}", {COMMENT_BODY: body}, "PATCH")
            return "updated"
    github.send(f"/repos/{repo}/issues/{number}/comments", {COMMENT_BODY: body}, "POST")
    return "created"


def merged_records(repo: str, last: int, github: GitHub, author: str) -> list[dict]:
    """The records of the last merged change requests, by the time of the merge, newest first."""
    merged: list[dict] = []
    for page in range(1, RECORD_PAGES + 1):
        prs = github.get(f"/repos/{repo}/pulls?state=closed&sort=updated&direction=desc&per_page={PAGE_SIZE}&page={page}")
        merged += [pr for pr in prs if pr.get(PR_MERGED_AT)]
        if len(prs) < PAGE_SIZE:
            break
    merged.sort(key=lambda pr: pr[PR_MERGED_AT], reverse=True)
    out: list[dict] = []
    for pr in merged[:last]:
        for comment in github.pages(f"/repos/{repo}/issues/{pr[PR_NUMBER]}/comments"):
            if is_record_comment(comment, author):
                record = record_from_comment(comment.get(COMMENT_BODY))
                if record:
                    out.append(record)
                break
    return out


# ---------------------------------------------------------------------------
# Command
# ---------------------------------------------------------------------------


def parse_checks(items: list[str]) -> dict[str, str]:
    checks: dict[str, str] = {}
    for item in items:
        if "=" not in item:
            raise cc.CannotRun(msg("bad_check", check=item))
        name, result = item.split("=", 1)
        checks[name.strip()] = result.strip()
    return checks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="charter_facts_github", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser(CMD_FIND)
    p.add_argument("--repo", required=True, help="owner/name")
    p.add_argument("--pr", type=int)
    p.add_argument("--sha")
    p = sub.add_parser(CMD_RECORD)
    p.add_argument("--repo", required=True, help="owner/name")
    p.add_argument("--pr", type=int, required=True)
    p.add_argument("--file", type=Path, required=True, help="the record, as JSON")
    p.add_argument("--author", default=RECORD_AUTHOR, help="the account whose comments carry the record")
    p = sub.add_parser(CMD_RECORDS)
    p.add_argument("--repo", required=True, help="owner/name")
    p.add_argument("--last", type=int, default=10)
    p.add_argument("--author", default=RECORD_AUTHOR, help="the account whose comments carry the record")
    p = sub.add_parser(CMD_COLLECT)
    p.add_argument("--repo", required=True, help="owner/name")
    p.add_argument("--pr", type=int, required=True)
    p.add_argument("--check", action="append", default=[], help="name=result, given by the caller")
    p.add_argument("--check-run", action="append", default=[], help="name of a check run to read")
    p.add_argument("--sha", help="the commit that the facts describe; default: the current head")
    p.add_argument("--review-workflow", help="the file name of the reviewer workflow: the repo has a reviewer")
    p.add_argument("--code-review-workflow", help="the file name of the workflow of the reviewer of the code")
    p.add_argument("--author", default=RECORD_AUTHOR, help="the account whose comment carries the review")
    p.add_argument("--comments", type=Path, help="write the comments of the change request to this file, as JSON")
    p.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if "/" not in args.repo:
            raise cc.CannotRun(msg("bad_repo", repo=args.repo))
        token = os.environ.get(ENV_TOKEN)
        if not token:
            raise cc.CannotRun(msg("no_token"))
        github = GitHub(token)
        if args.command == CMD_FIND:
            if args.pr is None and not args.sha:
                parser.error("find needs --pr or --sha")
            number, sha = find(args.repo, github, args.pr, args.sha)
            print(f"{OUTPUT_NUMBER}={number}\n{OUTPUT_SHA}={sha}")
            return cc.PASS
        if args.command == CMD_RECORD:
            record = json.loads(cc.read_text(args.file))
            head = other_head(args.repo, args.pr, record, github)
            if head is not None:
                print(msg("record_left", number=args.pr, commit=record[cg.FACT_HEAD_COMMIT], head=head))
                return cc.PASS
            print(msg("record_done", action=put_record(args.repo, args.pr, record, github, args.author), number=args.pr))
            return cc.PASS
        if args.command == CMD_RECORDS:
            for record in merged_records(args.repo, args.last, github, args.author):
                print(msg("record_line", number=record.get(cg.FACT_CHANGE_REQUEST), verdict=record.get(cg.JSON_KEY_VERDICT),
                          tier=record.get(cg.JSON_KEY_TIER), time=record.get(cg.RECORD_KEYS[2]),
                          scripts=(record.get(cg.RECORD_KEYS[3]) or "unknown")[:12],
                          false=len(record.get(cg.RECORD_KEYS[4]) or [])))
            return cc.PASS
        facts = collect(args.repo, args.pr, parse_checks(args.check), args.check_run, github, args.sha,
                        args.review_workflow, args.author, args.code_review_workflow, args.comments)
        args.out.write_text(json.dumps(facts, indent=2))
        print(msg("written", path=args.out, files=len(facts[cg.FACT_CHANGED_FILES]),
                  issues=len(facts[cg.FACT_LINKED_ISSUES]), threads=facts[cg.FACT_UNRESOLVED_THREADS],
                  checks=facts[cg.FACT_CHECKS]))
        return cc.PASS
    except cc.CannotRun as e:
        cc.emit(cc.OUT_CANNOT_RUN, str(e))
        return cc.CANNOT_RUN


if __name__ == "__main__":
    sys.exit(main())
