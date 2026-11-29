#!/usr/bin/env python3
"""The start of a milestone: the leader approves its work items, and the factory starts them one at a time.
Python 3.11 or later, standard library only. No model call.

The plan of a milestone is the milestone of the tracker. The title of each issue is its "done" line. An
issue with the label `epic` is no work item. The workflow `milestone` calls these commands.

Commands:
  collect --repo owner/name --milestone NAME --out FILE [--closed N]
                                       Read the milestone from the code host: each open issue of it, with its
                                       number, its title, its labels, its comments with their accounts, and the
                                       issues that block it with their state. Write them to FILE as JSON. With
                                       --closed, the file also says whether the closed issue N holds an approval.
  approve --issues FILE --by ACCOUNT --date YYYY-MM-DD --out DIR
                                       For each open work item whose newest approval does not hold its title of
                                       today, write the text of the approval comment to DIR/<number>.md. Print
                                       one line for each work item.
  next    --issues FILE --out DIR [--failed FILE]
                                       Decide. Print one line for each open work item with its state, then the
                                       line `start=<number>`, or `start=` when none starts. Write the start
                                       comment of the work item that starts, and the notice of a title that
                                       changed after the approval, to DIR/<number>.md. With --failed, write
                                       there the comment for a start of the run that failed.

FILE of --issues is the JSON that `collect` wrote. A comment counts only when the account of the workflow
wrote it and it begins with the marker line.

The token of `collect` comes from the environment variable GITHUB_TOKEN. The workflow of GitHub sets it.

Exit codes: 0 done, 2 the command could not run. The message names the cause.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402

# ---------------------------------------------------------------------------
# Configuration. Every name, key, and message lives here, once.
# ---------------------------------------------------------------------------

CMD_COLLECT, CMD_APPROVE, CMD_NEXT = "collect", "approve", "next"
ARG_REPO, ARG_MILESTONE, ARG_OUT, ARG_CLOSED = "repo", "milestone", "out", "closed"
ARG_ISSUES, ARG_BY, ARG_DATE, ARG_FAILED = "issues", "by", "date", "failed"

# The file of `collect`.
KEY_MILESTONE, KEY_ISSUES, KEY_CLOSED = "milestone", "issues", "closed"
KEY_NUMBER, KEY_TITLE, KEY_LABELS, KEY_COMMENTS, KEY_BLOCKED_BY = "number", "title", "labels", "comments", "blocked_by"
KEY_AUTHOR, KEY_BODY, KEY_STATE, KEY_APPROVED = "author", "body", "state", "approved"
STATE_OPEN = "open"

# The code host. The "blocked by" links of an issue are its dependencies.
API_MILESTONES = "/repos/{repo}/milestones"
API_ISSUES = "/repos/{repo}/issues"
API_COMMENTS = "/repos/{repo}/issues/{number}/comments"
API_BLOCKED_BY = "/repos/{repo}/issues/{number}/dependencies/blocked_by"
MILESTONE_TITLE, MILESTONE_NUMBER, LABEL_NAME = "title", "number", "name"

# The comments of the workflow. Only the account of the workflow writes them, and each begins with the marker.
AUTHOR = cf.RECORD_AUTHOR
MARKER = "<!-- charter-milestone -->"
EPIC_LABEL = "epic"
APPROVAL = MARKER + "\nApproved by: {account}\nDate: {date}\nDone: {title}\n"
DONE_LINE = re.compile(r"^Done: (.*)$", re.MULTILINE)
STARTED_LINE = "Started: the run of this work item"
START = f"{MARKER}\n{STARTED_LINE}\n"
# The workflow posts this comment when the start of the run failed: the work item is not started then.
NOT_STARTED_LINE = "Not started: the start of the run failed"
FAILED = f"{MARKER}\n{NOT_STARTED_LINE}\nThe next decision on the milestone can start this work item again.\n"
CHANGED = (MARKER + "\nThe title changed after the approval, so this work item does not start.\n"
           "Approved title: {approved}\nTitle of today: {title}\n"
           "A new start of the milestone approves the title of today.\n")
DATE_FORM = re.compile(r"^\d{4}-\d{2}-\d{2}$")
COMMENT_FILE = "{number}.md"

# The states of a work item, in the output of `next`.
STARTED, STARTS_NOW, NOT_APPROVED, TITLE_CHANGED = "started", "starts now", "not approved", "title changed after the approval"
WAITS_FOR = "waits for {numbers}"
START_LINE = "start={number}"

MSG = {
    "no_token": f"no token: set the environment variable {cf.ENV_TOKEN}",
    "bad_repo": "the repo must be owner/name: {repo}",
    "no_milestone": "the repo {repo} has no milestone with the name {name}",
    "not_issues": "the file is not a list of the issues of a milestone: {path}",
    "bad_date": "the date must be YYYY-MM-DD: {date}",
    "collected": "collected: {count} open issues of the milestone {name}",
    "approved": "#{number} approved: {title}",
    "has_approval": "#{number} has its approval: {title}",
    "keeps_approval": "#{number} is started and keeps the approval of its start: {title}",
    "state": "#{number} {state}: {title}",
    "closed_no_approval": "#{number} closed and holds no approval of a milestone: nothing starts",
}


def msg(message_id: str, **values: object) -> str:
    return MSG[message_id].format(**values)


# ---------------------------------------------------------------------------
# Pure functions: from the issues to the comments and the decision. Tested without a network.
# ---------------------------------------------------------------------------


def own(comments: list[dict]) -> list[str]:
    """The bodies of the comments that count, oldest first: the account of the workflow wrote them, and each
    begins with the marker. A comment of another account, or one with the marker later in its text, is none."""
    return [c.get(KEY_BODY) or "" for c in comments
            if c.get(KEY_AUTHOR) == AUTHOR and (c.get(KEY_BODY) or "").startswith(MARKER)]


def newest_approval(comments: list[dict]) -> tuple[int, str] | None:
    """The place among the comments that count and the approved title of the newest approval, or None."""
    found = None
    for place, body in enumerate(own(comments)):
        match = DONE_LINE.search(body)
        if match:
            found = (place, match.group(1).strip())
    return found


def is_started(comments: list[dict]) -> bool:
    """A start comment comes after the newest approval, and no comment of a failed start comes after it. A new
    approval after a start makes it not started."""
    approval = newest_approval(comments)
    if approval is None:
        return False
    started = False
    for body in own(comments)[approval[0] + 1:]:
        lines = body.splitlines()
        if STARTED_LINE in lines:
            started = True
        elif NOT_STARTED_LINE in lines:
            started = False
    return started


def is_epic(issue: dict) -> bool:
    return EPIC_LABEL in [str(label).lower() for label in issue.get(KEY_LABELS) or []]


def work_items(data: dict) -> list[dict]:
    """The open work items of the milestone, by number: each issue without the label `epic`."""
    return sorted((i for i in data[KEY_ISSUES] if not is_epic(i)), key=lambda i: i[KEY_NUMBER])


def title_of(issue: dict) -> str:
    return (issue.get(KEY_TITLE) or "").strip()


def approvals(data: dict, account: str, date: str) -> tuple[dict[int, str], list[str]]:
    """The approval comment of each work item whose newest approval does not hold its title of today, and one
    line for each work item. A started work item gets none: its run works on the line of its approval."""
    written: dict[int, str] = {}
    lines: list[str] = []
    for issue in work_items(data):
        number, title = issue[KEY_NUMBER], title_of(issue)
        approval = newest_approval(issue.get(KEY_COMMENTS) or [])
        if is_started(issue.get(KEY_COMMENTS) or []):
            lines.append(msg("keeps_approval", number=number, title=title))
            continue
        if approval is not None and approval[1] == title:
            lines.append(msg("has_approval", number=number, title=title))
            continue
        written[number] = APPROVAL.format(account=account, date=date, title=title)
        lines.append(msg("approved", number=number, title=title))
    return written, lines


def changed_notice(issue: dict, approved: str) -> str:
    return CHANGED.format(approved=approved, title=title_of(issue))


def next_work_item(data: dict) -> tuple[int | None, dict[int, str], list[str]]:
    """The work item that starts, or None; the comments to write; one line for each work item, and the line
    `start=`. Of the work items that are approved with their title of today, not started, and blocked by no
    open issue, the lowest number starts; while one is started, none starts."""
    closed = data.get(KEY_CLOSED)
    if closed is not None and not closed.get(KEY_APPROVED):
        return None, {}, [msg("closed_no_approval", number=closed.get(KEY_NUMBER)), START_LINE.format(number="")]
    items = work_items(data)
    started = [i[KEY_NUMBER] for i in items if is_started(i.get(KEY_COMMENTS) or [])]
    states: dict[int, str] = {}
    comments: dict[int, str] = {}
    ready: list[int] = []
    for issue in items:
        number, issue_comments = issue[KEY_NUMBER], issue.get(KEY_COMMENTS) or []
        approval = newest_approval(issue_comments)
        blocking = [b[KEY_NUMBER] for b in issue.get(KEY_BLOCKED_BY) or []
                    if str(b.get(KEY_STATE) or "").lower() == STATE_OPEN]
        if approval is None:
            states[number] = NOT_APPROVED
        elif number in started:
            states[number] = STARTED
        elif approval[1] != title_of(issue):
            states[number] = TITLE_CHANGED
            notice = changed_notice(issue, approval[1])
            bodies = own(issue_comments)
            if not bodies or bodies[-1] != notice:
                comments[number] = notice
        elif blocking:
            states[number] = WAITS_FOR.format(numbers=", ".join(f"#{n}" for n in blocking))
        else:
            ready.append(number)
    start = None if started or not ready else ready[0]
    holder = started[0] if started else start
    for number in ready:
        states[number] = STARTS_NOW if number == start else WAITS_FOR.format(numbers=f"#{holder}")
    if start is not None:
        comments[start] = START
    lines = [msg("state", number=i[KEY_NUMBER], state=states[i[KEY_NUMBER]], title=title_of(i)) for i in items]
    return start, comments, lines + [START_LINE.format(number="" if start is None else start)]


# ---------------------------------------------------------------------------
# The code host
# ---------------------------------------------------------------------------


def listed(github: cf.GitHub, path: str, query: str = "", optional: bool = False) -> list:
    """Each page of a list of the code host. With optional, a list that the code host does not have is empty."""
    items: list = []
    page = 1
    while True:
        batch = github.get(f"{path}?{query}per_page={cf.PAGE_SIZE}&page={page}", optional=optional)
        if batch is None:
            return items
        items.extend(batch)
        if len(batch) < cf.PAGE_SIZE:
            return items
        page += 1


def comments_of(github: cf.GitHub, repo: str, number: int) -> list[dict]:
    return [{KEY_AUTHOR: (c.get(cf.COMMENT_USER) or {}).get(cf.USER_LOGIN), KEY_BODY: c.get(cf.COMMENT_BODY) or ""}
            for c in listed(github, API_COMMENTS.format(repo=repo, number=number))]


def collect(repo: str, name: str, github: cf.GitHub, closed: int | None = None) -> dict:
    """The open issues of the milestone with the name, not the change requests. An unknown name cannot run."""
    milestone = next((m for m in listed(github, API_MILESTONES.format(repo=repo), "state=all&")
                      if m.get(MILESTONE_TITLE) == name), None)
    if milestone is None:
        raise cc.CannotRun(msg("no_milestone", repo=repo, name=name))
    found = listed(github, API_ISSUES.format(repo=repo), f"milestone={milestone[MILESTONE_NUMBER]}&state=open&")
    issues = []
    for issue in found:
        if cf.ISSUE_IS_PR in issue:
            continue
        number = issue[cf.PR_NUMBER]
        blocked = listed(github, API_BLOCKED_BY.format(repo=repo, number=number), optional=True)
        issues.append({
            KEY_NUMBER: number,
            KEY_TITLE: issue.get(cf.PR_TITLE) or "",
            KEY_LABELS: [label.get(LABEL_NAME) if isinstance(label, dict) else label for label in issue.get("labels") or []],
            KEY_COMMENTS: comments_of(github, repo, number),
            KEY_BLOCKED_BY: [{KEY_NUMBER: b[cf.PR_NUMBER], KEY_STATE: b.get(cf.ISSUE_STATE)} for b in blocked],
        })
    data: dict = {KEY_MILESTONE: name, KEY_ISSUES: issues}
    if closed is not None:
        data[KEY_CLOSED] = {KEY_NUMBER: closed,
                            KEY_APPROVED: newest_approval(comments_of(github, repo, closed)) is not None}
    return data


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def load_issues(path: Path) -> dict:
    try:
        data = json.loads(cc.read_text(path))
    except json.JSONDecodeError:
        raise cc.CannotRun(msg("not_issues", path=path))
    if not isinstance(data, dict) or not isinstance(data.get(KEY_ISSUES), list):
        raise cc.CannotRun(msg("not_issues", path=path))
    return data


def write_comments(folder: Path, comments: dict[int, str]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for number, text in comments.items():
        (folder / COMMENT_FILE.format(number=number)).write_text(text, encoding="utf-8")


def cmd_collect(args) -> int:
    if "/" not in args.repo:
        raise cc.CannotRun(msg("bad_repo", repo=args.repo))
    token = os.environ.get(cf.ENV_TOKEN)
    if not token:
        raise cc.CannotRun(msg("no_token"))
    data = collect(args.repo, args.milestone, cf.GitHub(token), args.closed)
    args.out.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(msg("collected", count=len(data[KEY_ISSUES]), name=args.milestone))
    return cc.PASS


def cmd_approve(args) -> int:
    if not DATE_FORM.match(args.date):
        raise cc.CannotRun(msg("bad_date", date=args.date))
    written, lines = approvals(load_issues(args.issues), args.by, args.date)
    write_comments(args.out, written)
    for line in lines:
        print(line)
    return cc.PASS


def cmd_next(args) -> int:
    start, comments, lines = next_work_item(load_issues(args.issues))
    write_comments(args.out, comments)
    if start is not None and args.failed is not None:
        args.failed.write_text(FAILED, encoding="utf-8")
    for line in lines:
        print(line)
    return cc.PASS


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="charter_milestone", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser(CMD_COLLECT)
    p.add_argument(f"--{ARG_REPO}", required=True, help="owner/name")
    p.add_argument(f"--{ARG_MILESTONE}", required=True, help="the name of the milestone")
    p.add_argument(f"--{ARG_OUT}", type=Path, required=True)
    p.add_argument(f"--{ARG_CLOSED}", type=int, default=None, help="the issue that closed: say whether it holds an approval")
    p = sub.add_parser(CMD_APPROVE)
    p.add_argument(f"--{ARG_ISSUES}", type=Path, required=True)
    p.add_argument(f"--{ARG_BY}", required=True, help="the account of the person who started the milestone")
    p.add_argument(f"--{ARG_DATE}", required=True, help="the day of the start, YYYY-MM-DD")
    p.add_argument(f"--{ARG_OUT}", type=Path, required=True, help="the folder of the comments")
    p = sub.add_parser(CMD_NEXT)
    p.add_argument(f"--{ARG_ISSUES}", type=Path, required=True)
    p.add_argument(f"--{ARG_OUT}", type=Path, required=True, help="the folder of the comments")
    p.add_argument(f"--{ARG_FAILED}", type=Path, default=None, help="the file of the comment for a start that failed")
    commands = {CMD_COLLECT: cmd_collect, CMD_APPROVE: cmd_approve, CMD_NEXT: cmd_next}
    args = parser.parse_args(argv)
    try:
        return commands[args.command](args)
    except cc.CannotRun as e:
        cc.emit(cc.OUT_CANNOT_RUN, str(e))
        return cc.CANNOT_RUN


if __name__ == "__main__":
    sys.exit(main())
