#!/usr/bin/env python3
"""Charter gates. Python 3.11 or later, standard library only. No model call.

A gate checks one change of a repo. The facts of the change request come from one JSON file
that a collecting step writes on the code host. The gates know no code host.

Commands:
  link      --facts F --contract C     The change request links an open issue (`Closes #N`).
  documents --facts F --contract C     A change under a code path changes a necessary document,
                                       or the change request records a reason.
  private   --facts F --contract C     No added line of a changed file, no title, no text of the change request,
                                       and no commit message holds a text pattern of the contract. Each line
                                       names the place and the field, never the text.
  quality   --contract C [--repo-only] [--root DIR]   The quality checks of the contract run and pass, in
                                       the root of the code: DIR, by default the folder of the contract. With
                                       --repo-only the repo contract is read alone, without its organization source.
  product   --contract C [--repo-only] [--root DIR]   The product test of the contract, checks.product, runs and
                                       passes, as quality does. With no command and a reason for none, it passes
                                       and prints the reason.
  boundary  --contract C --changed F   No path that a run without a person changed is under a pattern of
                                       boundary.no_write. F lists the changed paths: each added, changed,
                                       or deleted path, and both names of a rename. With a NUL character
                                       between the paths (`-z` of git) any name is read; else one path
                                       on each line, and a line in the quotes of git fails.
            [--planned PATH --planned-copy FILE [--root DIR]]   A planned run: the intent at PATH passes
                                       when the file at PATH under DIR (the folder of the contract by
                                       default) is a regular file with the bytes of FILE, the intent that the
                                       script of the run put there. Else it fails.
  verdict   --facts F --contract C     One verdict: ready, not ready, or waits, with the reasons.
            [--record FILE] [--scripts-version V]   Also write the evidence record, as JSON.
  tier      --contract C --changed F   The tier of the changed paths in F, and the depth of its review, one on
            [--repo-only]              each line. F is read as for boundary.
  model     --role R --contract C      The model of the agent role R, one line: the value of the contract, else
            [--repo-only]              the default of Charter. R is planner, developer, intent_reviewer, or
                                       code_reviewer. A value that is no model name ends with the code 2.
  answer    --facts F --contract C     Whether an agent answers the findings of the reviewers on the change
            [--by factory|person]      request of a run now. Prints `start=true` or `start=false`, the reason,
                                       and for a start the issue, the branch, the head commit, the round, and
                                       the threshold, one `name=value` on each line. The factory starts an
                                       answer only when the contract says so, `run.answer_start`. A start
                                       also prints `small=false`, as no decision is the answer on the small
                                       points, and `documents=true` when the gate of the documents fails.

Options:
  --schema PATH, --source PATH, --cache-dir DIR   As in charter_check.
  --json                                          Print the result as one JSON object.

Exit codes: 0 pass, 1 fail, 2 the check could not run. The message names the cause. The command
`verdict` has one more: 3, the verdict waits for a check with no result yet.
"""

from __future__ import annotations

import argparse
import datetime
import json
import posixpath
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import charter_check as cc  # noqa: E402

# ---------------------------------------------------------------------------
# Configuration. Every name, key, and message lives here, once.
# ---------------------------------------------------------------------------

CMD_LINK, CMD_DOCUMENTS, CMD_QUALITY, CMD_VERDICT = "link", "documents", "quality", "verdict"
CMD_PLAN = "plan"      # a part of the verdict, not a command of its own
CMD_PRODUCT = "product"
CMD_PRIVATE = "private"
CMD_BOUNDARY = cc.CMD_BOUNDARY
CMD_TIER = "tier"
CMD_ANSWER = "answer"
CMD_MODEL = "model"
ARG_ROLE = "role"
ARG_FACTS = "facts"
ARG_CHANGED = "changed"
ARG_PLANNED, ARG_PLANNED_COPY, ARG_ROOT = "planned", "planned_copy", "root"
PARENT_SEGMENT = ".."
NUL = "\0"                 # between the paths of a list that git wrote with `-z`: no quotes, no escapes
GIT_QUOTE = '"'            # git starts a path that holds a special character with it, in a list of lines
ARG_REPO_ONLY = "repo_only"
ARG_BY = "by"   # who starts the answer: the factory, after a report, or a person

# Keys of the facts file.
FACT_CHANGE_REQUEST = "change_request"
FACT_LINKED_ISSUES = "linked_issues"        # [{"number": 22, "state": "open", "labels": [...], "approved": true, "approved_tier": null}]
FACT_CHANGED_FILES = "changed_files"        # ["docs/product.md"]
FACT_REASON = "reason_for_no_document_change"   # text or null
FACT_UNRESOLVED_THREADS = "unresolved_review_threads"   # whole number
FACT_APPROVALS = "approvals"                # ["login"]
FACT_CHECKS = "checks"                      # {"tests": "pass"}
FACT_FALSE_FAILURES = "false_failures"    # optional: [{"gate": "documents", "reason": "..."}], recorded by a person
FACT_DROPPED_FINDINGS = "dropped_findings"   # optional: ["reason"], the findings of the reviewer that the author dropped
FACT_FALSE_FINDINGS = "false_findings"       # optional: ["reason"], the findings of the reviewer that the leader marked as false
FACT_REVIEW_ROUNDS = "review_rounds"         # optional: whole number, the number of the reports of the reviewer; an older collector counted its runs
FACT_REVIEW_REPORTS = "review_reports"       # optional: [severity or null], the severity line of each report, oldest first
FACT_REVIEW_SEVERITY = "review_highest_severity"   # optional: the last reported severity, or null before the first report
FACT_INTENTS = "intents"                     # optional: [{"path": "intents/x.md", "plan": true, "plan_path": "plans/x.md", "removed": false}], from the linked issues; plan_path is optional
FACT_CODE_REVIEW_REPORTS = "code_review_reports"   # optional: [severity or null], each report of the reviewer of the code, oldest first
FACT_CODE_REVIEW_COMMIT = "code_review_commit"     # optional: the line `Commit:` of the newest report of the code review, or null
FACT_HEAD_COMMIT = "head_commit"                   # optional: the commit that the facts describe
FACT_REVIEW_COMMIT = "review_commit"               # optional: the line `Commit:` of the newest report of the intent reviewer, or null
FACT_RUN = "run"                                   # optional: {"commit": "...", "turns": n or null, "duration_seconds": n or null, "cost_usd": n or null}
FACT_CODE_REVIEW_UNREAD = "code_review_unread"     # optional: [path], the changed files that the newest report of the code review did not read
# optional: [{"path": "tests/x.py", "status": "modified", "previous_path": null, "deleted_lines": 0}], one for each changed file
FACT_CHANGED_DETAILS = "changed_details"
# optional: true when the change request moves the repo to another version of Charter and holds nothing else: only
# the workflows of Charter and the version line of the contract change. The collector writes it only when it could
# read the change of the contract; with no fact, the change request is no move.
FACT_CHARTER_MOVE = "charter_move"
# optional: the text that the change request adds, for the gate `private`. The added lines of each changed file with
# their line numbers in the new file, the changed files whose patch the code host does not give, the title, the text
# of the change request, and the message of each commit. The gate reads it; the record never holds it.
# {"lines": [{"path": "src/app.py", "line": 12, "text": "..."}], "not_read": ["logo.png"], "title": "...",
#  "text": "...", "commits": [{"commit": "<sha>", "message": "..."}], "commit_count": 1}
# `commit_count` is optional: the count of the commits that the code host names for the change request.
FACT_ADDED_TEXT = "added_text"
ADDED_COMMIT_COUNT = "commit_count"
COMMITS_LIMIT = 250   # the code host lists at most this many commits of a change request or of a comparison
ADDED_LINES, ADDED_NOT_READ, ADDED_TITLE, ADDED_TEXT, ADDED_COMMITS = "lines", "not_read", "title", "text", "commits"
ADDED_PATH, ADDED_LINE, ADDED_LINE_TEXT, ADDED_COMMIT, ADDED_MESSAGE = "path", "line", "text", "commit", "message"
SHORT_COMMIT = 7     # the characters of a commit that a line of the gate `private` names
# FACT_APPROVALS is optional and not checked in this version: the merge by the approver is the approval.
ISSUE_NUMBER, ISSUE_STATE = "number", "state"
# Optional keys of a linked issue: the names of its labels, whether it holds an approval of a milestone by the account
# of the workflow, and the line `Tier:` of its newest approval, or null.
ISSUE_LABELS, ISSUE_APPROVED, ISSUE_APPROVED_TIER = "labels", "approved", "approved_tier"
# The keys of a changed file in `changed_details`. The status is the one of the code host.
DETAIL_PATH, DETAIL_STATUS, DETAIL_PREVIOUS, DETAIL_DELETED = "path", "status", "previous_path", "deleted_lines"
STATUS_ADDED, STATUS_MODIFIED, STATUS_REMOVED, STATUS_RENAMED = "added", "modified", "removed", "renamed"
INTENT_PATH, INTENT_PLAN, INTENT_REMOVED = "path", "plan", "removed"   # removed: the change request removes or renames the intent away
INTENT_PLAN_PATH = "plan_path"               # optional: the path of the plan that the collector found, at the new or the old place
STATE_OPEN = "open"
CHECK_PASS = "pass"
CHECK_PENDING = "pending"   # no run of the check has a result yet
CHECK_PRODUCT = "product"                   # the check of the job `product` of the workflow `tests`

# The plan of a work item: `plans/<part>.md` for the intent `intents/<part>.md`, accepted before the code.
FIELD_PLAN_BEFORE_CODE = "build.plan_before_code"
INTENTS_DIR, PLANS_DIR = cc.INTENTS_DIR, cc.PLANS_DIR
INTENT_SUFFIX, OLD_PLAN_SUFFIX = cc.INTENT_SUFFIX, cc.OLD_PLAN_SUFFIX

# The review loop. A finding at the threshold or above keeps the loop open; the loop ends below it,
# or when the rounds reach the limit. Then a person decides. Shadow mode: the loop blocks nothing yet.
# A round is a report in the current loop. A loop starts with the first report, and again with the first
# report after one whose severity is below the threshold. A report without a severity line counts as open.
SEVERITIES = ("none", "low", "medium", "high", "blocker")   # from the lowest
FIELD_REVIEW_LOOP = "limits.review_loop"
FIELD_REVIEW_THRESHOLD = "review.threshold"
DEFAULT_REVIEW_THRESHOLD = "medium"

# The reviewer of the code. It reviews a change of a file outside intents/ and plans/. Without the flag, or with
# false, it is in its shadow period: the verdict prints its state and blocks nothing.
FIELD_CODE_BLOCKS = "review.code_blocks"
# The line of the files that the reviewer of the code did not read. A report holds it before the severity line:
# `Files not read: none`, or `Files not read: <path>, <path>`. The review script checks the line before the
# report is posted, and the collector reads it back. When a report holds the line more than one time, the
# last one counts. A report of an older version has no line, and it gives no fact.
UNREAD_LINE = re.compile(r"^Files not read:[ \t]*(\S.*?)[ \t]*$", re.MULTILINE)
UNREAD_NONE = "none"
UNREAD_FORM = "Files not read: {paths}"
UNREAD_MARKS = "`"   # marks of code around a path
UNREAD_HERE = "./"   # a path with this start names the same file as the path without it
REPORT_SEVERITY = re.compile(r"^Highest open severity:", re.IGNORECASE | re.MULTILINE)
# The two judgments of the reviewer of the code, on lines of a report before the severity line. One line for each
# test file that loses a line, has a new name, or is removed: `Test change: <path>: <answer>`, with one of three
# answers, and for a removed file a fourth one that names the test file where its checks moved. One
# line with the counts of the findings that an agent of a run dropped: `Dropped findings of the agent: <n>
# accepted, <n> not accepted`. The collector reads them from the newest report, and the merge by the verdict
# counts them only when that report names the head commit. A report of an older version holds no such line.
TEST_KEEPS, TEST_FOLLOWS, TEST_WEAKENS = "keeps its checks", "follows check", "weakens a test"
TEST_MOVED = "removed, its checks moved to"   # the answer for a removed test file, with the path of a test file after it
TEST_CHANGE_LINE = re.compile(
    r"^(?:[-*][ \t]+)?Test change:[ \t]*(\S.*?)[ \t]*:[ \t]*"
    r"(keeps[ \t]+its[ \t]+checks|follows[ \t]+checks?[ \t]+[0-9]+(?:[ \t]*,[ \t]*[0-9]+)*|weakens[ \t]+a[ \t]+test"
    r"|removed[ \t]*,?[ \t]*its[ \t]+checks[ \t]+moved[ \t]+to[ \t]+(\S+?))[ \t]*\.?[ \t]*$",
    re.IGNORECASE | re.MULTILINE)
DROPS_LINE = re.compile(
    r"^(?:[-*][ \t]+)?Dropped findings of the agent:[ \t]*([0-9]+)[ \t]+accepted,[ \t]*([0-9]+)[ \t]+not accepted[ \t]*\.?[ \t]*$",
    re.IGNORECASE | re.MULTILINE)
FACT_CODE_REVIEW_TESTS = "code_review_test_changes"   # optional: {path: answer}, the lines `Test change:` of the newest report of the code review
FACT_CODE_REVIEW_DROPS = "code_review_drops"          # optional: [accepted, not accepted], the line of the dropped findings of that report
# The answer to the findings of the reviewers on the change request of a run. The factory starts it only when
# the contract says so; without a value a person starts each answer.
FIELD_ANSWER_START = "run.answer_start"
ANSWER_BY_FACTORY, ANSWER_BY_PERSON = "factory", "person"
# A dropped finding of an agent of a run starts with these words, after `Dropped finding:`. The script that
# writes the text of the change request puts them there, so a person tells such a line from the line of a
# person, and the verdict merges no change request that holds one. The command `body` of the run script is
# the one writer of such a line.
AGENT_DROP = "by the agent of a run: "
FACT_ANSWERED = "answered_commits"   # optional: [commit], the head commits that an answer of an agent already handled
# The reports before each answer of an agent: one item for each comment of an answer (the marker of a run and the
# line `Answered commit:`), oldest first. An item holds, for each reviewer with a report before that comment, the
# severity line of its newest such report, or null for a report with no such line. An item whose reviewers that take
# part were each below the threshold is an answer of the documents. A facts file with no such fact holds none.
# The key `small_points_answered` of an older collector is read with no error and changes nothing.
FACT_ANSWER_REPORTS = "answer_reports"   # optional: [{"intent_review": "low", "code_review": "low"}]
ANSWER_INTENT_REVIEW, ANSWER_CODE_REVIEW = "intent_review", "code_review"
# The lines `For a person:` of the newest comment of an answer of an agent. Such a line gives a finding to a person,
# so the factory starts no more answers while a reviewer is open. A facts file with no comment of an answer lacks it.
FACT_PERSON_POINTS = "person_points"   # optional: whole number, the count of those lines
# Facts on the branch of the change request, for the answer of an agent: all optional.
FACT_HEAD_BRANCH, FACT_STATE, FACT_FROM_FORK = "head_branch", "state", "from_fork"
# The branch of a run, `run/<number of the issue>`, and the lines that the command `answer` prints.
RUN_BRANCH_FORM = "run/{number}"
RUN_BRANCH = re.compile(r"^run/([1-9][0-9]*)$")
OUT_START, OUT_REASON, OUT_ISSUE, OUT_BRANCH, OUT_COMMIT, OUT_ROUND, OUT_THRESHOLD, OUT_SMALL = (
    "start", "reason", "issue", "branch", "commit", "round", "threshold", "small")
# Whether the gate of the documents fails for the change request: the brief of the answer then names the fault.
OUT_DOCUMENTS = "documents"

# The merge by the verdict. Only a tier whose approver is this role is merged by the verdict; a person merges
# every other tier, and also this one when a condition of the merge does not hold or a fact is missing.
APPROVER_AGENT = "agent"
# The mark of the leader: a label `tier:<name>` on a linked open issue, read without the case of the letters and
# with the blanks around the name removed. The name is a tier of the contract. The approval of a milestone keeps
# it in a line `Tier: <name>`; with more than one such label, the names stand in that line with a comma between them.
TIER_LABEL = "tier:"
TIER_NAMES_SEPARATOR = ","
# The intent of a planned run: the path that code fixes from the number of the issue.
PLANNED_INTENT = INTENTS_DIR + "work-item-{number}" + INTENT_SUFFIX
# The test that exists. A change that removes or renames a file of these paths, or deletes a line of one, goes to a
# person. Without a value in the contract, the default list holds the common forms.
FIELD_TEST_PATHS = "checks.test_paths"
DEFAULT_TEST_PATHS = ["tests/**", "test/**", "**/tests/**", "**/test/**", "**/__tests__/**", "**/test_*", "**/*_test.*",
                      "**/*.test.*", "**/*.spec.*", "**/tests.py", "**/test.py"]

# The record of an agent run. The publishing step of the workflow `run` writes a block at the end of the text of
# the change request: the marker line, then one line `Run:` with the four values `name=value`. A value that
# Claude Code did not report is `none`. The collector reads the block into the fact `run`. The outcome is
# information only: it changes no readiness and no merge.
RUN_MARKER = "<!-- charter-run -->"
RUN_LINE = "Run:"
RUN_COMMIT, RUN_TURNS, RUN_DURATION, RUN_COST = "commit", "turns", "duration_seconds", "cost_usd"
RUN_NUMBERS = (RUN_TURNS, RUN_DURATION, RUN_COST)
RUN_COUNT = "agent_runs"   # in the fact `run` with more than one block: the number of the blocks; the three numbers are their sums
RUN_NONE = "none"
RUN_SUCCESS, RUN_FLAWED, RUN_MANUAL = "success", "flawed", "manual"
RUN_WAITS = "waits"       # the verdict waits for a check with no result yet, so the outcome is not known
RUN_OUTCOME = "outcome"

# The model of each agent role of the factory, when the contract names none: Opus for the agents that write, and
# Sonnet for the reviewers. A full model name, not an alias: an alias points to a newer model after an update of
# Claude Code. The schema note of each field names the same default.
DEFAULT_MODELS = {"planner": "claude-opus-5-5", "developer": "claude-opus-5-5",
                  "intent_reviewer": "claude-sonnet-5-5", "code_reviewer": "claude-sonnet-5-5"}
FIELD_MODEL = "models.{role}"

# Fields of the contract that the gates read.
FIELD_CODE_PATHS = "documents.code_paths"
FIELD_NECESSARY = "documents.necessary"
FIELD_QUALITY = "checks.quality"
FIELD_PRODUCT = cc.FIELD_PRODUCT
FIELD_NO_PRODUCT_REASON = cc.FIELD_NO_PRODUCT_REASON
FIELD_ROLE = "roles.{role}"
TIERS_PREFIX = "tiers."
TIER_PATHS, TIER_APPROVER, TIER_REVIEW = "paths", "approver", "review"

# A quality command runs without a shell. Unquoted operators would need one.
SHELL_OPERATOR_CHARS = "();<>|&"
OUTPUT_TAIL_LINES = 20

# Output.
VERDICT_READY, VERDICT_NOT_READY = "ready", "not ready"
# The third state: each reason that blocks is a check with no result yet. The command `verdict` ends with
# the code WAITS, which is no code of the checker: 0 passes, 1 fails, 2 cannot run.
VERDICT_WAITS = "waits"
WAITS = 3
WAIT_CODE_REVIEW = "code review"   # in the list of the names: the report of the reviewer of the code on the head commit
OUT_GATE_PASS, OUT_GATE_FAIL = cc.OUT_PASS, cc.OUT_FAIL
JSON_KEY_GATE, JSON_KEY_RESULT, JSON_KEY_REASONS, JSON_KEY_VERDICT = "gate", "result", "reasons", "verdict"
JSON_KEY_TIER, JSON_KEY_APPROVER, JSON_KEY_MERGES, JSON_KEY_GATES, JSON_KEY_SOURCE = "tier", "approver", "merges", "gates", cc.OUT_SOURCE
ARG_RECORD, ARG_SCRIPTS_VERSION = "record", "scripts_version"

# The evidence record: the verdict, plus these fields.
RECORD_FORM = 1
CODE_REVIEW_ROUND, CODE_REVIEW_SEVERITY = "code_review_round", "code_review_highest_severity"   # the round of the current loop
RECORD_MERGE_BY_VERDICT = "merge_by_verdict"   # true when the verdict merges the change request, else a person merges
RECORD_WAITS_FOR = "waits_for"   # the names that the verdict waits for; empty when it is ready or not ready
RECORD_KEYS = ("record_form", "change_request", "time", "scripts_version", "false_failures", "dropped_findings", "false_findings",
               FACT_REVIEW_ROUNDS, FACT_REVIEW_SEVERITY, FACT_INTENTS, FACT_REVIEW_REPORTS, "review_round",
               FACT_CODE_REVIEW_REPORTS, CODE_REVIEW_ROUND, CODE_REVIEW_SEVERITY, RECORD_MERGE_BY_VERDICT, FACT_RUN,
               RECORD_WAITS_FOR)
RECORD_REVIEW_ROUND = RECORD_KEYS[11]        # the round of the current loop; `review_rounds` is the number of all reports

MSG = {
    "facts_not_json": "not JSON: {path}, {error}",
    "facts_not_object": "the facts file is not a JSON object: {path}",
    "facts_bad_value": "the facts file has a wrong value for {key}: {path}",
    "facts_missing_key": "the facts file has no key {key}: {path}",
    "no_linked_issue": "the change request links no issue (a closing keyword and the number: `Closes #N`)",
    "no_open_issue": "the change request links no open issue: {issues}",
    "link_ok": "the change request links the open issue {issues}",
    "no_code_paths": "the contract declares no code paths, so this gate checks nothing",
    "no_code_change": "no file under a code path changed",
    "document_changed": "a necessary document changed: {documents}",
    "reason_recorded": "no document changed; the recorded reason: {reason}",
    "no_document_no_reason": "a file under a code path changed ({files}), but no necessary document changed and no reason is recorded",
    "quality_none": "the contract declares no quality checks",
    "quality_ok": "passed: {command}",
    "quality_failed": "failed with exit code {code}: {command}\n{output}",
    "quality_shell": "shell syntax is not supported, put the command in a script: {command}",
    "quality_cannot_run": "cannot run: {command}: {error}",
    "product_reason": "no product test, the contract says: {reason}",
    "product_passed": "product test: passed: {commands} (contract of the main branch)",
    "product_not_passed": "product test: not passed (contract of the main branch)",
    "product_waiting": "product test: no result yet (contract of the main branch)",
    "product_line_none": "product test: none, the contract says: {reason} (contract of the main branch)",
    "product_not_reported": "product test: not reported (contract of the main branch)",
    "product_not_named": "product test: none, the contract names no product test (contract of the main branch)",
    "checks_pending": "checks not passed: {names}",
    "checks_waiting": "checks with no result yet: {names}",
    "waits_for": "waits for: {names}",
    "checks_ok": "all checks passed: {names}",
    "no_checks": "no checks reported",
    "threads_open": "{count} unresolved review threads",
    "threads_ok": "no unresolved review thread",
    "tier": "tier {tier}: review {review}, the {approver} merges ({who})",
    "tier_label": "tier {tier} from the label `{label}` of the issue #{number}; the changed paths give the tier {paths}",
    "tier_approval": "tier {tier} from the approval of the issue #{number}, the line `Tier: {names}`; the changed paths give the tier {paths}",
    "no_tier": "no tier matches the changed files",
    "approvals_not_checked": "approvals are not checked in this version: the merge by the {approver} is the approval",
    "review_none": "review loop: no review yet",
    "review_round": "round {rounds} of {limit}",
    "review_round_no_limit": "round {rounds}, no limit in the contract",
    "review_reports": "{where}, {total} reports in all",
    "review_no_line": "review loop: {where}, no severity line in the report",
    "review_open": "review loop: {where}, highest open severity {severity}: a finding at {threshold} or above keeps the loop open, the author answers",
    "review_limit": "review loop: {where}, highest open severity {severity}: the limit is reached, a person decides",
    "review_closed": "review loop: {where}, highest open severity {severity}: the loop is closed",
    "code_review_not_needed": "code review: not needed, no file outside {intents} and {plans} changed",
    "code_review_no_facts": "code review: the facts hold no code review, the collecting step names no reviewer of the code",
    "code_review_none": "code review: no review yet",
    "code_review_no_line": "code review: {where}, no severity line in the report",
    "code_review_open": "code review: {where}, highest open severity {severity}: a finding at {threshold} or above keeps the loop open, the author answers",
    "code_review_limit": "code review: {where}, highest open severity {severity}: the limit is reached, a person decides",
    "code_review_closed": "code review: {where}, highest open severity {severity}: the loop is closed",
    "code_review_stale": "{line}; the newest report names the commit {commit}, not the head commit {head}: a push after the last report is not reviewed yet",
    "code_review_shadow": "{line} (shadow period: {field} is not true, so the code review blocks nothing)",
    "code_review_unread": "code review: {where}, {count} changed files not read: the review is open, a person decides",
    "code_review_unread_one": "code review: {where}, 1 changed file not read: the review is open, a person decides",
    "merge_verdict": "merge: the verdict merges: the approver of the tier is {approver}, and the reviews by agents closed on the head commit {head}",
    "merge_person": "merge: a person merges: {reason}",
    "merge_not_ready": "the verdict is not ready",
    "merge_waits": "merge: no decision yet: the verdict waits",
    "merge_approver": "the approver of the tier is {approver}, not {agent}",
    "merge_shadow": "{field} is not true, so the code review is in its shadow period",
    "merge_no_head": "the facts name no head commit",
    "merge_run_issue": "the change request of the branch {branch} does not link the open issue #{number} of its run",
    "merge_intent": "a file under {intents} changed, and a person approves an intent",
    "merge_path_approver": "the approver of the tier of the changed paths, {tier}, is {approver}, not {agent}",
    "merge_planned_none": "the intent of the planned run {path} changed, and the facts hold no report of the intent reviewer",
    "merge_planned_no_line": "the intent of the planned run {path} changed, and the newest report of the intent reviewer has no severity line",
    "merge_planned_open": "the intent of the planned run {path} changed, and the newest report of the intent reviewer is open at {severity}, at {threshold} or above",
    "merge_planned_commit": "the intent of the planned run {path} changed, and the newest report of the intent reviewer names the commit {commit}, not the head commit {head}",
    "merge_test_removed": "the test file {path} is removed, and a person reads a change of a test that exists",
    "merge_test_renamed": "the test file {previous} is renamed to {path}, and a person reads a change of a test that exists",
    "merge_test_deleted": "{count} lines of the test file {path} are deleted, and a person reads a change of a test that exists",
    "merge_test_status": "the test file {path} has the status {status}, and a person reads a change of a test that exists",
    "merge_test_unknown": "the test file {path} changed, and the facts hold no status or no count of deleted lines for it",
    "merge_test_moved": "the reviewer of the code says that the checks of the removed test file {path} moved to {target}, and {target} is no test file that this change request adds, changes, or renames",
    "merge_test_weakens": "the reviewer of the code says that the change of the test file {path} weakens a test",
    "merge_code_review": "the newest report of the code review is missing, is not closed, or names another commit than the head commit",
    "merge_unread": "the newest report of the code review names {count} changed files that the reviewer did not read",
    "merge_plan_none": "a file under {plans} changed, and the facts hold no report of the intent reviewer",
    "merge_plan_no_line": "a file under {plans} changed, and the newest report of the intent reviewer has no severity line",
    "merge_plan_open": "a file under {plans} changed, and the newest report of the intent reviewer is open at {severity}, at {threshold} or above",
    "merge_plan_commit": "a file under {plans} changed, and the newest report of the intent reviewer names the commit {commit}, not the head commit {head}",
    "run": "run: {outcome}, {turns} turns, {duration}, cost {cost} (an estimate of Claude Code)",
    "run_many": "run: {outcome}, {count} runs of an agent, {turns} turns, {duration}, cost {cost} (an estimate of Claude Code)",
    "answer_not_factory": "no answer: the contract says that a person starts an answer ({field} is {value})",
    "answer_no_run": "no answer: no agent run built this change request",
    "answer_no_head": "no answer: the facts name no head commit",
    "answer_wait": "no answer yet: the newest report of {reviewer} is not for the head commit {head}",
    "answer_closed": "no answer: no reviewer has an open finding at {threshold} or above",
    "answer_limit": "no answer: {reviewer} is at round {rounds} of {limit}: a person decides",
    "answer_done": "no answer: an agent answered the reports for the head commit {head} already",
    "answer_start": "answer: round {rounds} of {limit}, open at {threshold} or above: {reviewers}",
    "answer_start_no_limit": "answer: round {rounds}, no limit in the contract, open at {threshold} or above: {reviewers}",
    "answer_start_limit": "answer: round {rounds} of {limit}, at the limit, by the start of a person, open at {threshold} or above: {reviewers}",
    "answer_person_limit": "answer: {reviewer} is at round {rounds} of {limit}, and the factory starts no answer: a person can start one more answer of the agent, with a start of the workflow `run` by hand for this change request",
    "answer_person_points": "no answer: the newest answer of the agent gave findings to a person, {count} in all: a person decides",
    "answer_person_stop": "answer: the newest answer of the agent gave findings to a person, {count} in all, and the factory starts no answer: a person decides, and can start one more answer of the agent, with a start of the workflow `run` by hand for this change request",
    "answer_no_limit": "no answer: the contract holds no limit of rounds, {field}, so only a person starts an answer",
    "answer_documents_done": "no answer: the gate of the documents fails, and the answer of the documents ran on this change request already: a person decides",
    "answer_unread": "no answer: the newest report of the reviewer of the code names {count} changed files that it did not read: a person decides",
    "answer_documents": "answer: round {rounds} of {limit}, closed below {threshold}: {gate} fails",
    "answer_documents_no_limit": "answer: round {rounds}, no limit in the contract, closed below {threshold}: {gate} fails",
    "merge_agent_drop": "an agent of a run dropped a finding, and a person reads the reason",
    "merge_drop_refused": "the reviewer of the code does not accept {count} of the reasons of the findings that an agent of a run dropped",
    "merge_drop_count": "the count of the reasons that the reviewer of the code accepted, {judged}, is not the count of the findings that an agent of a run dropped, {count}",
    "answer_not_open": "no answer: the change request is not open, its state is {state}",
    "answer_fork": "no answer: the change request is not known to come from a branch of this repo",
    "answer_no_branch": "no answer: the branch {branch} is not the branch of a run, {form}",
    "answer_no_issue": "no answer: the change request does not link the open issue {number} of its branch",
    "reviewer_intents": "the reviewer of intents",
    "reviewer_code": "the reviewer of the code",
    "gate_documents_name": "the gate of the documents",
    "run_none": "run: none, no agent run built this change request",
    "run_seconds": "{value:.0f} s",
    "run_dollars": "{value:.2f} USD",
    "private_hit": "{place}: matches a pattern of {field}",
    "private_place_title": "the title",
    "private_place_text": "the text of the change request",
    "private_place_commit": "the message of the commit {commit}",
    "private_not_read": "{path}: not read, the code host gives no patch of this file",
    "private_commits_not_read": ("{count} commits of the change request not read: the code host names {total} commits "
                                 "and lists at most {limit}"),
    "private_ok": ("no added text matches a text pattern of the contract: {lines} added lines, the title, the text of "
                   "the change request, and {commits} commit messages"),
    "private_no_patterns": "the contract holds no text pattern, so this gate checks nothing",
    "private_no_fact": ("the facts hold no added text, from an older collector, so this gate read nothing; in a tier "
                        "whose approver is agent, a person merges"),
    "private_false_failure": ("a line `False failure: private: <reason>` of the change request closes the {count} hits "
                              "above; a person merges"),
    "merge_private_no_fact": "the facts hold no added text, so the gate of private material read nothing",
    "merge_private_not_read": "the gate of private material did not read {count} changed files: the code host gives no patch of them",
    "merge_private_commits": "the gate of private material did not read {count} commits of the change request",
    "merge_private_closed": "a line `False failure: private` closes {count} hits of the gate of private material, and a person reads them",
    "plan_intents_only": "not needed, the change is the Plan phase (only files under {dir})",
    "plan_move": ("not needed, the change request moves the repo to another version of Charter: only the workflows of "
                  "Charter and the version line of the contract change"),
    "plan_no_intent": "no linked issue names an intent (a line `Intent: {dir}<part>{suffix}` in the issue)",
    "plan_missing": "`{plan}` is missing. A plan at the old place, `{old}`, counts too.",
    "plan_ok": "{plan} exists",
    "plan_removed": "{intent} is removed by the change request, no plan needed",
    "boundary_closed": "{path}: a run without a person cannot change this path, a pattern of {field}. "
                       "A person makes this change, in its own change request.",
    "boundary_outside": "{path}: the path leaves the repo",
    "boundary_quoted": "{line}: git wrote this path in quotes, and the gate cannot read it. Write the list with "
                       "a NUL character between the paths: the option `-z` of git.",
    "boundary_ok": "no changed path is under a pattern of {field} ({count} paths)",
    "boundary_planned_ok": "{path}: the planned intent holds the text that the script of the run put there",
    "boundary_planned_changed": "{path}: the planned intent is no regular file with the text that the script of "
                                "the run put there. Only the planner writes the intent of a planned run.",
    "boundary_planned_path": "{path}: the planned intent is no path under {dir}",
    "boundary_planned_args": "--planned and --planned-copy go together",
}


class GateFailure(Exception):
    """A gate found a fault in the change."""


@dataclass
class GateResult:
    gate: str
    passed: bool
    reasons: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {JSON_KEY_GATE: self.gate, JSON_KEY_RESULT: OUT_GATE_PASS if self.passed else OUT_GATE_FAIL,
                JSON_KEY_REASONS: self.reasons}


def msg(message_id: str, **values: object) -> str:
    return MSG[message_id].format(**values)


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------


def _is_issue(value: object) -> bool:
    """A linked issue: its number and its state, and, when the facts hold them, the names of its labels, whether it
    holds an approval, and the line `Tier:` of its newest approval or null."""
    return (isinstance(value, dict) and isinstance(value.get(ISSUE_NUMBER), int)
            and isinstance(value.get(ISSUE_STATE), str)
            and (ISSUE_LABELS not in value or (isinstance(value[ISSUE_LABELS], list)
                                               and all(isinstance(label, str) for label in value[ISSUE_LABELS])))
            and (ISSUE_APPROVED not in value or isinstance(value[ISSUE_APPROVED], bool))
            and (value.get(ISSUE_APPROVED_TIER) is None or isinstance(value[ISSUE_APPROVED_TIER], str)))


def _is_detail(value: object) -> bool:
    """A changed file in `changed_details`: its path and its status as text, its earlier path as text or null, and
    its count of deleted lines as a whole number or null when the code host gives none."""
    deleted = value.get(DETAIL_DELETED) if isinstance(value, dict) else None
    return (isinstance(value, dict) and isinstance(value.get(DETAIL_PATH), str) and isinstance(value.get(DETAIL_STATUS), str)
            and (value.get(DETAIL_PREVIOUS) is None or isinstance(value[DETAIL_PREVIOUS], str))
            and DETAIL_DELETED in value
            and (deleted is None or (isinstance(deleted, int) and not isinstance(deleted, bool) and deleted >= 0)))


FACT_SHAPES = {
    FACT_CHANGE_REQUEST: lambda v: isinstance(v, int),
    FACT_LINKED_ISSUES: lambda v: isinstance(v, list) and all(_is_issue(i) for i in v),
    FACT_CHANGED_FILES: lambda v: isinstance(v, list) and all(isinstance(f, str) for f in v),
    FACT_REASON: lambda v: v is None or isinstance(v, str),
    FACT_UNRESOLVED_THREADS: lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 0,
    FACT_CHECKS: lambda v: isinstance(v, dict) and all(isinstance(k, str) and isinstance(s, str) for k, s in v.items()),
}


def _is_false_failure(value: object) -> bool:
    return isinstance(value, dict) and isinstance(value.get(JSON_KEY_GATE), str) and isinstance(value.get("reason"), str)


def load_facts(path: Path) -> dict:
    text = cc.read_text(path)
    try:
        facts = json.loads(text)
    except json.JSONDecodeError as e:
        raise cc.CannotRun(msg("facts_not_json", path=path, error=e))
    if not isinstance(facts, dict):
        raise cc.CannotRun(msg("facts_not_object", path=path))
    for key, fits in FACT_SHAPES.items():
        if key not in facts:
            raise cc.CannotRun(msg("facts_missing_key", key=key, path=path))
        if not fits(facts[key]):
            raise cc.CannotRun(msg("facts_bad_value", key=key, path=path))
    optional = facts.get(FACT_FALSE_FAILURES, [])
    if not (isinstance(optional, list) and all(_is_false_failure(f) for f in optional)):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_FALSE_FAILURES, path=path))
    for key in (FACT_DROPPED_FINDINGS, FACT_FALSE_FINDINGS):
        value = facts.get(key, [])
        if not (isinstance(value, list) and all(isinstance(v, str) for v in value)):
            raise cc.CannotRun(msg("facts_bad_value", key=key, path=path))
    rounds = facts.get(FACT_REVIEW_ROUNDS, 0)
    if not (isinstance(rounds, int) and not isinstance(rounds, bool) and rounds >= 0):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_REVIEW_ROUNDS, path=path))
    if facts.get(FACT_REVIEW_SEVERITY) not in (None, *SEVERITIES):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_REVIEW_SEVERITY, path=path))
    reports = facts.get(FACT_REVIEW_REPORTS, [])
    if not (isinstance(reports, list) and all(r in (None, *SEVERITIES) for r in reports)):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_REVIEW_REPORTS, path=path))
    intents = facts.get(FACT_INTENTS, [])
    if not (isinstance(intents, list) and all(_is_intent(i) for i in intents)):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_INTENTS, path=path))
    code_reports = facts.get(FACT_CODE_REVIEW_REPORTS, [])
    if not (isinstance(code_reports, list) and all(r in (None, *SEVERITIES) for r in code_reports)):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_CODE_REVIEW_REPORTS, path=path))
    for key in (FACT_CODE_REVIEW_COMMIT, FACT_HEAD_COMMIT, FACT_REVIEW_COMMIT):
        if not (facts.get(key) is None or isinstance(facts.get(key), str)):
            raise cc.CannotRun(msg("facts_bad_value", key=key, path=path))
    if FACT_RUN in facts and not _is_run(facts[FACT_RUN]):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_RUN, path=path))
    answered = facts.get(FACT_ANSWERED, [])
    if not (isinstance(answered, list) and all(isinstance(c, str) for c in answered)):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_ANSWERED, path=path))
    if FACT_ADDED_TEXT in facts and not _is_added_text(facts[FACT_ADDED_TEXT]):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_ADDED_TEXT, path=path))
    if not isinstance(facts.get(FACT_CHARTER_MOVE, False), bool):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_CHARTER_MOVE, path=path))
    answers = facts.get(FACT_ANSWER_REPORTS, [])
    if not (isinstance(answers, list) and all(_is_answer_reports(a) for a in answers)):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_ANSWER_REPORTS, path=path))
    points = facts.get(FACT_PERSON_POINTS, 0)
    if not (isinstance(points, int) and not isinstance(points, bool) and points >= 0):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_PERSON_POINTS, path=path))
    unread = facts.get(FACT_CODE_REVIEW_UNREAD, [])
    if not (isinstance(unread, list) and all(isinstance(p, str) for p in unread)):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_CODE_REVIEW_UNREAD, path=path))
    details = facts.get(FACT_CHANGED_DETAILS, [])
    if not (isinstance(details, list) and all(_is_detail(d) for d in details)):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_CHANGED_DETAILS, path=path))
    tests = facts.get(FACT_CODE_REVIEW_TESTS, {})
    if not (isinstance(tests, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in tests.items())):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_CODE_REVIEW_TESTS, path=path))
    drops = facts.get(FACT_CODE_REVIEW_DROPS, [0, 0])
    if not (isinstance(drops, list) and len(drops) == 2
            and all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in drops)):
        raise cc.CannotRun(msg("facts_bad_value", key=FACT_CODE_REVIEW_DROPS, path=path))
    return facts


def _is_answer_reports(value: object) -> bool:
    """One item of the fact `answer_reports`: a table whose keys are among the two reviewers, each with a severity
    or null."""
    return (isinstance(value, dict) and all(key in (ANSWER_INTENT_REVIEW, ANSWER_CODE_REVIEW) for key in value)
            and all(v in (None, *SEVERITIES) for v in value.values()))


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_run(value: object) -> bool:
    """The fact `run`: a table with the commit as text and the three numbers, each a number or null, and
    optionally the number of the runs of an agent that the numbers sum."""
    return (isinstance(value, dict) and isinstance(value.get(RUN_COMMIT), str) and bool(value.get(RUN_COMMIT))
            and all(key in value and (value[key] is None or _is_number(value[key])) for key in RUN_NUMBERS)
            and (RUN_COUNT not in value or (_is_number(value[RUN_COUNT]) and value[RUN_COUNT] >= 1)))


def _is_added_text(value: object) -> bool:
    """The fact `added_text`: the added lines, each with its path, its line number, and its text; the paths not
    read; the title and the text of the change request; and the commits, each with its commit and its message."""
    def table(item: object, keys: dict) -> bool:
        return isinstance(item, dict) and all(fits(item.get(key)) for key, fits in keys.items())
    text = lambda v: isinstance(v, str)    # noqa: E731
    whole = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 1    # noqa: E731
    return (isinstance(value, dict)
            and isinstance(value.get(ADDED_LINES), list)
            and all(table(i, {ADDED_PATH: text, ADDED_LINE: whole, ADDED_LINE_TEXT: text}) for i in value[ADDED_LINES])
            and isinstance(value.get(ADDED_NOT_READ), list) and all(text(p) for p in value[ADDED_NOT_READ])
            and text(value.get(ADDED_TITLE)) and text(value.get(ADDED_TEXT))
            and isinstance(value.get(ADDED_COMMITS), list)
            and all(table(c, {ADDED_COMMIT: text, ADDED_MESSAGE: text}) for c in value[ADDED_COMMITS])
            and (ADDED_COMMIT_COUNT not in value or (isinstance(value[ADDED_COMMIT_COUNT], int)
                                                     and not isinstance(value[ADDED_COMMIT_COUNT], bool)
                                                     and value[ADDED_COMMIT_COUNT] >= 0)))


def _is_intent(value: object) -> bool:
    return (isinstance(value, dict) and isinstance(value.get(INTENT_PATH), str)
            and isinstance(value.get(INTENT_PLAN), bool) and isinstance(value.get(INTENT_REMOVED, False), bool)
            and (value.get(INTENT_PLAN_PATH) is None or isinstance(value.get(INTENT_PLAN_PATH), str)))


def plan_of(intent: str) -> str:
    """The plan of an intent: `plans/<part>.md` for `intents/<part>.md`, also for a part with folders in it."""
    part = intent[len(INTENTS_DIR):] if intent.startswith(INTENTS_DIR) else intent
    return PLANS_DIR + (part if part.endswith(INTENT_SUFFIX) else part + INTENT_SUFFIX)


def old_plan_of(intent: str) -> str:
    """The old place of the plan of an intent: `intents/<part>.plan.md` next to `intents/<part>.md`."""
    stem = intent[:-len(INTENT_SUFFIX)] if intent.endswith(INTENT_SUFFIX) else intent
    return stem + OLD_PLAN_SUFFIX


def effective(args) -> cc.Effective:
    e = cc.effective_contract(args.contract, args.schema, args.source, args.cache_dir)
    if e.failures:
        raise cc.CannotRun("; ".join(e.failures))
    return e


# ---------------------------------------------------------------------------
# The gates
# ---------------------------------------------------------------------------


def gate_link(facts: dict) -> GateResult:
    issues = facts[FACT_LINKED_ISSUES]
    if not issues:
        return GateResult(CMD_LINK, False, [msg("no_linked_issue")])
    open_issues = [i[ISSUE_NUMBER] for i in issues if i.get(ISSUE_STATE) == STATE_OPEN]
    if not open_issues:
        return GateResult(CMD_LINK, False, [msg("no_open_issue", issues=[i[ISSUE_NUMBER] for i in issues])])
    return GateResult(CMD_LINK, True, [msg("link_ok", issues=open_issues)])


def unread_line(report: str) -> re.Match | None:
    """The last line of the files not read that stands before the severity line, or None when the report
    holds none."""
    severity = REPORT_SEVERITY.search(report)
    found = list(UNREAD_LINE.finditer(report, 0, severity.start() if severity else len(report)))
    return found[-1] if found else None


def unread_paths(value: str) -> list[str]:
    """The paths of the value of the line: an empty list for `none`. The paths are split at commas, and the
    blanks and the marks of code around a path are removed. A `./` at the start of a path is removed, and a
    path that the line names two times counts one time. The word `none` is read before that, so `./none` is
    the path of a file."""
    paths = [part.strip().strip(UNREAD_MARKS).strip() for part in value.split(",")]
    paths = [path for path in paths if path]
    if len(paths) == 1 and paths[0].lower() == UNREAD_NONE:
        return []
    paths = [path[len(UNREAD_HERE):] if path.startswith(UNREAD_HERE) else path for path in paths]
    return list(dict.fromkeys(path for path in paths if path))


def unread_files(report: str) -> list[str] | None:
    """The files that a report of the reviewer of the code did not read, or None when it holds no such line."""
    line = unread_line(report)
    return None if line is None else unread_paths(line.group(1))


def test_judgments(report: str) -> dict[str, str]:
    """The lines `Test change:` of a report of the reviewer of the code that stand before the severity line: each
    path with its answer, in small letters and with one blank between two words. The marks of code around a path
    and a `./` at its start are removed. A path with two lines that differ has the answer that weakens. The
    answer of a removed file keeps the path of the file where the checks moved as the line holds it, without the
    marks and the `./`."""
    severity = REPORT_SEVERITY.search(report)
    out: dict[str, str] = {}

    def plain(path: str) -> str:
        path = path.strip().strip(UNREAD_MARKS).strip()
        return path[len(UNREAD_HERE):] if path.startswith(UNREAD_HERE) else path

    for match in TEST_CHANGE_LINE.finditer(report, 0, severity.start() if severity else len(report)):
        path = plain(match.group(1))
        answer = " ".join(match.group(2).lower().split())
        if match.group(3) is not None:
            answer = f"{TEST_MOVED} {plain(match.group(3))}"
        if path and out.get(path) != TEST_WEAKENS:
            out[path] = answer
    return out


def drop_judgment(report: str) -> list[int] | None:
    """The line of the dropped findings of a report of the reviewer of the code, as the two counts, accepted and
    not accepted, or None when no such line stands before the severity line. The last such line counts."""
    severity = REPORT_SEVERITY.search(report)
    found = list(DROPS_LINE.finditer(report, 0, severity.start() if severity else len(report)))
    return [int(found[-1].group(1)), int(found[-1].group(2))] if found else None


def test_accepted(answer: str | None) -> bool:
    """The reviewer of the code accepts the change of a test file: it keeps what the test checked, or it follows
    an acceptance check of the intent."""
    return answer == TEST_KEEPS or (isinstance(answer, str) and answer.startswith(TEST_FOLLOWS))


def test_moved_to(answer: str | None) -> str | None:
    """The path of the test file where the checks of a removed test file moved, by the answer of the reviewer of
    the code, or None for each other answer."""
    if not isinstance(answer, str) or not answer.startswith(TEST_MOVED + " "):
        return None
    return answer[len(TEST_MOVED) + 1:].strip() or None


def judged_on_head(facts: dict) -> bool:
    """The newest report of the reviewer of the code names the head commit, so its judgments count."""
    head = facts.get(FACT_HEAD_COMMIT)
    return bool(head) and facts.get(FACT_CODE_REVIEW_COMMIT) == head


def changed_paths(text: str) -> tuple[list[str], bool]:
    """The paths of a list, and whether it is a list of lines. A list with a NUL character holds each
    name as it is. A list of lines is read without the blanks around a line."""
    if NUL in text:
        return [path for path in text.split(NUL) if path], False
    return [line.strip() for line in text.splitlines() if line.strip()], True


def planned_holds(root: Path, path: str, copy: bytes) -> bool:
    """The file at the path under the root is a regular file with the bytes of the copy. No link is followed,
    also not a link to a folder on the way."""
    place = root
    for part in path.split(cc.SEGMENT_SEPARATOR):
        place = place / part
        if place.is_symlink():
            return False
    try:
        return place.is_file() and place.read_bytes() == copy
    except OSError:
        return False


def gate_boundary(changed: list[str], e: cc.Effective, lines: bool = True,
                  planned: tuple[str, Path, bytes] | None = None) -> GateResult:
    """The paths that a run changed, against boundary.no_write. A path is read without its dot segments.
    In a list of lines, a line in the quotes of git fails: its path cannot be read. With the planned intent of
    a planned run, (its path, the root of the folder, the bytes of its copy), that one path passes under a
    pattern when its file holds the bytes of the copy, and the gate fails when it does not."""
    closed = e.values.get(cc.FIELD_NO_WRITE, []) or []
    reasons: list[str] = []
    intent = posixpath.normpath(planned[0]) if planned else None
    for line in changed:
        path = posixpath.normpath(line)
        if lines and line.startswith(GIT_QUOTE):
            reasons.append(msg("boundary_quoted", line=line))
        elif line.startswith(cc.SEGMENT_SEPARATOR) or path == PARENT_SEGMENT or path.startswith(PARENT_SEGMENT + cc.SEGMENT_SEPARATOR):
            reasons.append(msg("boundary_outside", path=line))
        elif path == intent:
            continue
        elif cc.matches(path, closed):
            reasons.append(msg("boundary_closed", path=path, field=cc.FIELD_NO_WRITE))
    notes: list[str] = []
    if planned:
        if intent != planned[0] or not intent.startswith(INTENTS_DIR) or not intent.endswith(INTENT_SUFFIX):
            reasons.append(msg("boundary_planned_path", path=planned[0], dir=INTENTS_DIR))
        elif not planned_holds(planned[1], intent, planned[2]):
            reasons.append(msg("boundary_planned_changed", path=intent))
        else:
            notes.append(msg("boundary_planned_ok", path=intent))
    if reasons:
        return GateResult(CMD_BOUNDARY, False, reasons)
    return GateResult(CMD_BOUNDARY, True, [msg("boundary_ok", field=cc.FIELD_NO_WRITE, count=len(changed)), *notes])


def gate_documents(facts: dict, e: cc.Effective) -> GateResult:
    code_paths = e.values.get(FIELD_CODE_PATHS, [])
    necessary = e.values.get(FIELD_NECESSARY, [])
    changed = facts[FACT_CHANGED_FILES]
    if not code_paths:
        return GateResult(CMD_DOCUMENTS, True, [msg("no_code_paths")])
    code_changes = [f for f in changed if cc.matches(f, code_paths)]
    if not code_changes:
        return GateResult(CMD_DOCUMENTS, True, [msg("no_code_change")])
    documents = [f for f in changed if f in necessary]
    if documents:
        return GateResult(CMD_DOCUMENTS, True, [msg("document_changed", documents=documents)])
    reason = facts[FACT_REASON]
    if isinstance(reason, str) and reason.strip():
        return GateResult(CMD_DOCUMENTS, True, [msg("reason_recorded", reason=reason.strip())])
    return GateResult(CMD_DOCUMENTS, False, [msg("no_document_no_reason", files=code_changes)])


def private_hits(facts: dict, e: cc.Effective) -> tuple[list[str], list[str]] | None:
    """The hits of the gate `private`, one line for each place and field, and the changed files that the gate could
    not read. None when the facts hold no added text. A place is `<path>:<line>` of an added line, the title, the
    text of the change request, or the message of a commit. A line names the place and the field, never the text."""
    added = facts.get(FACT_ADDED_TEXT)
    if added is None:
        return None
    hits: list[str] = []

    def check(place: str, text: str) -> None:
        fields: list[str] = []
        for line in text.splitlines():
            fields += [f for f in cc.fields_hit(e, line) if f not in fields]
        hits.extend(msg("private_hit", place=place, field=f) for f in fields)

    for item in added[ADDED_LINES]:
        check(f"{item[ADDED_PATH]}:{item[ADDED_LINE]}", item[ADDED_LINE_TEXT])
    check(msg("private_place_title"), added[ADDED_TITLE])
    check(msg("private_place_text"), added[ADDED_TEXT])
    for commit in added[ADDED_COMMITS]:
        check(msg("private_place_commit", commit=commit[ADDED_COMMIT][:SHORT_COMMIT]), commit[ADDED_MESSAGE])
    return hits, list(dict.fromkeys(added[ADDED_NOT_READ]))


def commits_not_read(facts: dict) -> int:
    """The count of the commits of the change request that the collector did not read: the count that the code host
    names, less the commits in the facts. 0 with no such count, or with no fact of the added text."""
    added = facts.get(FACT_ADDED_TEXT) or {}
    total = added.get(ADDED_COMMIT_COUNT)
    return max(0, total - len(added.get(ADDED_COMMITS) or [])) if isinstance(total, int) else 0


def private_closed(facts: dict) -> bool:
    """Whether a line `False failure: private: <reason>` of the change request closes the hits of the gate `private`."""
    return any(f.get(JSON_KEY_GATE, "").lower() == CMD_PRIVATE for f in facts.get(FACT_FALSE_FAILURES, []))


def gate_private(facts: dict, e: cc.Effective) -> GateResult:
    """No added text of the change request holds a text pattern of the contract: the added lines of the changed files,
    the title, the text, and the commit messages, by the rules of the command `text`. A hit fails the gate, and a line
    `False failure: private: <reason>` closes it. A file whose patch the code host does not give is named as not
    read and fails nothing. With no fact of the added text, from an older collector, the gate passes and says so."""
    if not cc.checked_patterns(e):
        return GateResult(CMD_PRIVATE, True, [msg("private_no_patterns")])
    found = private_hits(facts, e)
    if found is None:
        return GateResult(CMD_PRIVATE, True, [msg("private_no_fact")])
    hits, not_read = found
    notes = [msg("private_not_read", path=path) for path in not_read]
    missing = commits_not_read(facts)
    if missing:
        notes.append(msg("private_commits_not_read", count=missing, total=facts[FACT_ADDED_TEXT][ADDED_COMMIT_COUNT],
                         limit=COMMITS_LIMIT))
    if not hits:
        added = facts[FACT_ADDED_TEXT]
        return GateResult(CMD_PRIVATE, True, [msg("private_ok", lines=len(added[ADDED_LINES]),
                                                  commits=len(added[ADDED_COMMITS])), *notes])
    if private_closed(facts):
        return GateResult(CMD_PRIVATE, True, [*hits, msg("private_false_failure", count=len(hits)), *notes])
    return GateResult(CMD_PRIVATE, False, [*hits, *notes])


def needs_a_shell(command: str) -> bool:
    """True when the command has an unquoted shell operator, a variable, or a substitution."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return True
    return any(all(ch in SHELL_OPERATOR_CHARS for ch in tok) or tok.startswith("$") or "`" in tok
               for tok in tokens if tok)


def gate_quality(e: cc.Effective, cwd: Path, field: str = FIELD_QUALITY, gate: str = CMD_QUALITY) -> GateResult:
    """The commands of one field of the contract run without a shell, and each exits with 0."""
    commands = e.values.get(field, [])
    if not commands:
        return GateResult(gate, False, [msg("quality_none")])
    reasons: list[str] = []
    passed = True
    for command in commands:
        if needs_a_shell(command):
            reasons.append(msg("quality_shell", command=command))
            passed = False
            continue
        try:
            result = subprocess.run(shlex.split(command), cwd=cwd, capture_output=True, text=True, check=False)
        except (FileNotFoundError, PermissionError) as error:
            reasons.append(msg("quality_cannot_run", command=command, error=error))
            passed = False
            continue
        if result.returncode == 0:
            reasons.append(msg("quality_ok", command=command))
        else:
            tail = "\n".join((result.stdout + result.stderr).strip().splitlines()[-OUTPUT_TAIL_LINES:])
            reasons.append(msg("quality_failed", command=command, code=result.returncode, output=tail))
            passed = False
    return GateResult(gate, passed, reasons)


def gate_product(e: cc.Effective, cwd: Path) -> GateResult:
    """The commands of checks.product run as the quality commands do. With no command, a reason for none
    passes and is printed; with neither, the gate fails with the message of the checker."""
    if not e.values.get(FIELD_PRODUCT):
        reason = cc.product_reason(e)
        if reason:
            return GateResult(CMD_PRODUCT, True, [msg("product_reason", reason=reason)])
        return GateResult(CMD_PRODUCT, False, [cc.msg("product_none", product=FIELD_PRODUCT, reason=FIELD_NO_PRODUCT_REASON)])
    return gate_quality(e, cwd, FIELD_PRODUCT, CMD_PRODUCT)


def product_line(facts: dict, e: cc.Effective) -> tuple[str, bool]:
    """One line on the product test, for the verdict, and whether it blocks. A check `product` that did not
    pass makes the verdict not ready through the rule for checks. The line itself blocks in one case: the
    contract names commands, and the facts hold no check `product`, so nothing ran the product test."""
    commands = e.values.get(FIELD_PRODUCT) or []
    state = facts[FACT_CHECKS].get(CHECK_PRODUCT)
    if commands:
        if state is None:
            return msg("product_not_reported"), True
        if state == CHECK_PASS:
            return msg("product_passed", commands=commands), False
        return msg("product_waiting" if state == CHECK_PENDING else "product_not_passed"), False
    reason = cc.product_reason(e)
    if reason:
        return msg("product_line_none", reason=reason), False
    return msg("product_not_named"), False


def tiers_in_order(e: cc.Effective) -> dict[str, dict]:
    """The tiers, in the declaration order of the repo contract, with the inherited values."""
    order: list[str] = []
    for path in e.repo_values:
        if path.startswith(TIERS_PREFIX):
            name = path.split(cc.PATH_SEPARATOR)[1]
            if name not in order:
                order.append(name)
    tiers: dict[str, dict] = {name: {} for name in order}
    for path, value in e.values.items():
        if path.startswith(TIERS_PREFIX):
            _, name, key = path.split(cc.PATH_SEPARATOR, 2)
            if name in tiers:
                tiers[name][key] = value
    return tiers


def tier_of(changed: list[str], e: cc.Effective) -> tuple[str | None, dict]:
    """The tier of the change: the first tier of the repo contract that matches any changed file."""
    for name, spec in tiers_in_order(e).items():
        if any(cc.matches(f, spec.get(TIER_PATHS, [])) for f in changed):
            return name, spec
    return None, {}


def planned_path_of(number: object) -> str | None:
    """The path of the planned intent of an issue with this number, or None for no number."""
    if not isinstance(number, int) or isinstance(number, bool) or number < 1:
        return None
    return PLANNED_INTENT.format(number=number)


def is_open(issue: dict) -> bool:
    return str(issue.get(ISSUE_STATE)).lower() == STATE_OPEN


def is_planned_intent(path: str, facts: dict) -> bool:
    """Whether the path is the intent of the planned run of this change request: the facts hold the fact `run`, the
    head commit is the commit of that run, the change request comes from a branch of this repo, its branch is
    `run/<number>`, it links the open issue of that number, the issue holds an approval of a milestone, the path
    is `intents/work-item-<number>.md`, the change adds that file, and the change holds a file outside intents/
    and plans/. After a push that is no commit of a run, the gate `boundary` did not read the head commit, so the
    path is an intent as each other one. An intent that the change removes, renames, or changes on the main
    branch is no intent of a planned run: the planner adds its file. A change with no file outside the two
    folders built nothing, and a person reads it."""
    run, head = facts.get(FACT_RUN), facts.get(FACT_HEAD_COMMIT)
    if run is None or facts.get(FACT_FROM_FORK) is not False:
        return False
    if not isinstance(head, str) or not head or head.lower() != str(run.get(RUN_COMMIT) or "").lower():
        return False
    branch = facts.get(FACT_HEAD_BRANCH)
    match = RUN_BRANCH.match(branch) if isinstance(branch, str) else None
    if not match:
        return False
    number = int(match.group(1))
    if not any(i.get(ISSUE_NUMBER) == number and is_open(i) and i.get(ISSUE_APPROVED) is True
               for i in facts[FACT_LINKED_ISSUES]):
        return False
    if path != planned_path_of(number):
        return False
    added = any(d.get(DETAIL_PATH) == path and d.get(DETAIL_STATUS) == STATUS_ADDED for d in facts.get(FACT_CHANGED_DETAILS) or [])
    return added and any(is_code(f) for f in facts[FACT_CHANGED_FILES])


def label_tier(label: object) -> str | None:
    """The name of the tier of a label `tier:<name>`, in small letters and without the blanks around it, or None."""
    if not isinstance(label, str):
        return None
    text = label.strip().lower()
    if not text.startswith(TIER_LABEL):
        return None
    return text[len(TIER_LABEL):].strip() or None


def tier_of_change(facts: dict, e: cc.Effective) -> tuple[str | None, dict, str | None, tuple[str, dict] | None]:
    """The tier of a change request, its values, the line that names the label or the approval that raised it (None
    when the paths give it), and the name and the values of the tier of the paths (None when the paths give none).
    First the tier of the changed paths, without the intent of the planned run; a change of that intent alone keeps
    the tier of its path. A renamed file counts with its earlier path too, so a rename takes no file out of a
    tier. Then the tiers of the labels `tier:<name>` and of the line `Tier:` of the newest approval
    of each linked open issue, with a name of a tier of the contract. Of these, the one that stands first in the
    order of the contract wins, so a label raises a tier and never lowers one. When the paths give no tier, no label
    gives one."""
    moved = [d[DETAIL_PREVIOUS] for d in facts.get(FACT_CHANGED_DETAILS) or [] if d.get(DETAIL_PREVIOUS)]
    changed = list(dict.fromkeys([*facts[FACT_CHANGED_FILES], *moved]))
    paths = [f for f in changed if not is_planned_intent(f, facts)] or changed
    path_tier, path_spec = tier_of(paths, e)
    if path_tier is None:
        return None, {}, None, None
    tiers = tiers_in_order(e)
    order = list(tiers)
    names = {name.lower(): name for name in order}
    tier, line = path_tier, None
    for issue in facts[FACT_LINKED_ISSUES]:
        if not is_open(issue):
            continue
        marks = [(names.get(label_tier(label) or ""), "tier_label", dict(label=str(label).strip()))
                 for label in issue.get(ISSUE_LABELS) or []]
        approved = issue.get(ISSUE_APPROVED_TIER)
        if isinstance(approved, str):
            marks += [(names.get(part.strip().lower()), "tier_approval", dict(names=approved.strip()))
                      for part in approved.split(TIER_NAMES_SEPARATOR)]
        for name, message_id, values in marks:
            if name is not None and order.index(name) < order.index(tier):
                tier = name
                line = msg(message_id, tier=name, number=issue[ISSUE_NUMBER], paths=path_tier, **values)
    return tier, tiers[tier], line, (path_tier, path_spec)


def current_round(reports: list[str | None], threshold: str) -> int:
    """The round of the current loop: the number of the reports after the last report, before the newest one,
    whose severity is below the threshold. A report without a severity line counts as open."""
    start = 0
    for i, severity in enumerate(reports[:-1]):
        if severity is not None and SEVERITIES.index(severity) < SEVERITIES.index(threshold):
            start = i + 1
    return len(reports) - start


def round_where(rounds: int, limit: int | None, total: int) -> str:
    """The words on the round of a loop. A loop starts again after a report below the threshold, so when the reviewer
    gave more reports than the loop holds, the line names the count of all reports too."""
    where = msg("review_round", rounds=rounds, limit=limit) if limit is not None else msg("review_round_no_limit", rounds=rounds)
    return msg("review_reports", where=where, total=total) if total > rounds else where


def review_round(facts: dict, e: cc.Effective) -> int:
    """The round from the reports, or, in a facts file of an older collector, the count `review_rounds`."""
    if FACT_REVIEW_REPORTS not in facts:
        return facts.get(FACT_REVIEW_ROUNDS, 0)
    return current_round(facts[FACT_REVIEW_REPORTS], e.values.get(FIELD_REVIEW_THRESHOLD, DEFAULT_REVIEW_THRESHOLD))


def review_loop_state(facts: dict, e: cc.Effective) -> str:
    """One line on the author-reviewer loop. It blocks nothing in this version: shadow mode."""
    rounds = review_round(facts, e)
    severity = facts.get(FACT_REVIEW_SEVERITY)
    if not rounds:
        return msg("review_none")
    limit = e.values.get(FIELD_REVIEW_LOOP)
    where = round_where(rounds, limit, len(facts.get(FACT_REVIEW_REPORTS) or []))
    if severity is None:
        return msg("review_no_line", where=where)
    threshold = e.values.get(FIELD_REVIEW_THRESHOLD, DEFAULT_REVIEW_THRESHOLD)
    values = dict(where=where, severity=severity, threshold=threshold)
    if SEVERITIES.index(severity) < SEVERITIES.index(threshold):
        return msg("review_closed", **values)
    if limit is not None and rounds >= limit:
        return msg("review_limit", **values)
    return msg("review_open", **values)


def taking_reviewers(facts: dict) -> list[tuple[str, str, str, str]]:
    """The reviewers that take part in the change request: the name, the key of its reports, the key of the commit of
    its newest report, and its key in an item of `answer_reports`. A reviewer takes part when the change request
    changes a file that it reviews."""
    changed = facts[FACT_CHANGED_FILES]
    reviewers = []
    if any(not is_code(f) for f in changed):
        reviewers.append((msg("reviewer_intents"), FACT_REVIEW_REPORTS, FACT_REVIEW_COMMIT, ANSWER_INTENT_REVIEW))
    if any(is_code(f) for f in changed):
        reviewers.append((msg("reviewer_code"), FACT_CODE_REVIEW_REPORTS, FACT_CODE_REVIEW_COMMIT, ANSWER_CODE_REVIEW))
    return reviewers


def below(severity: str | None, threshold: str) -> bool:
    """A severity line below the threshold; a report with no such line counts as open."""
    return severity is not None and SEVERITIES.index(severity) < SEVERITIES.index(threshold)


def closed_below(facts: dict, e: cc.Effective) -> bool:
    """Each reviewer that takes part has a newest report below the threshold: no finding at the threshold is open."""
    threshold = e.values.get(FIELD_REVIEW_THRESHOLD, DEFAULT_REVIEW_THRESHOLD)
    taking = taking_reviewers(facts)
    return bool(taking) and all(bool(facts.get(key)) and below(facts[key][-1], threshold) for _, key, _, _ in taking)


def documents_answered(facts: dict, e: cc.Effective) -> bool:
    """The answer of the documents ran on this change request: an item of `answer_reports` holds, for each reviewer
    that takes part, a severity below the threshold. An answer of an open loop, and one before the first report of a
    reviewer that takes part, is no answer of the documents."""
    threshold = e.values.get(FIELD_REVIEW_THRESHOLD, DEFAULT_REVIEW_THRESHOLD)
    keys = [key for _, _, _, key in taking_reviewers(facts)]
    return bool(keys) and any(all(key in item and below(item[key], threshold) for key in keys)
                              for item in facts.get(FACT_ANSWER_REPORTS) or [])


def answer_state(facts: dict, e: cc.Effective, by_person: bool) -> tuple[bool, str, int]:
    """Whether an agent answers the findings of the reviewers on the change request of a run now, the reason, and
    the round of the answer. A reviewer takes part when the change request changes a file that it reviews. Each
    reviewer that takes part has its newest report on the head commit; else the answer waits. An answer starts when
    a report is open at the threshold or has no severity line, no open loop is at the limit of the contract for a
    start by the factory, and no answer handled this head commit before.
    The factory starts an answer only when the contract says so, and only under a limit of rounds: without one
    nothing ends the loop. A person can start an answer in each of these cases, also a second one for the same
    commit, and also one more answer of an open loop at the limit: that start is the decision of the person, and
    the commit of the answer stays a commit of a run.
    When each newest report is below the threshold, the change request needs no further answer: no answer starts,
    for the factory and for a person. Only a failed gate of the documents then starts one answer of the developer,
    the answer of the documents: each reviewer that takes part is below the limit, no changed file is unread, the
    factory did not answer the head commit before, and no answer of the documents ran on this change request
    before, also for a person. When the newest report of the reviewer of the code names a changed file that it did
    not read, the factory starts no answer and no answer of the documents starts; a person can still start an
    answer of an open loop. When the newest answer of an agent gave a finding to a person, with a line
    `For a person:`, and a loop is open, the factory starts no answer; a person can start one."""
    start = e.values.get(FIELD_ANSWER_START, ANSWER_BY_PERSON)
    if not by_person and start != ANSWER_BY_FACTORY:
        return False, msg("answer_not_factory", field=FIELD_ANSWER_START, value=start), 0
    if facts.get(FACT_RUN) is None:
        return False, msg("answer_no_run"), 0
    head = facts.get(FACT_HEAD_COMMIT)
    if not head:
        return False, msg("answer_no_head"), 0
    threshold = e.values.get(FIELD_REVIEW_THRESHOLD, DEFAULT_REVIEW_THRESHOLD)
    limit = e.values.get(FIELD_REVIEW_LOOP)
    reviewers = taking_reviewers(facts)
    if limit is None and not by_person:
        return False, msg("answer_no_limit", field=FIELD_REVIEW_LOOP), 0
    open_loops: list[tuple[str, int]] = []
    taking: list[tuple[str, list]] = []
    for name, reports_key, commit_key, _ in reviewers:
        reports = facts.get(reports_key) or []
        if not reports or (facts.get(commit_key) or "").lower() != head.lower():
            return False, msg("answer_wait", reviewer=name, head=head), 0
        taking.append((name, reports))
        if not below(reports[-1], threshold):
            open_loops.append((name, current_round(reports, threshold)))
    unread = facts.get(FACT_CODE_REVIEW_UNREAD) or []
    if unread and any(key == FACT_CODE_REVIEW_REPORTS for _, key, _, _ in reviewers) and (not by_person or not open_loops):
        return False, msg("answer_unread", count=len(unread)), 0
    documents = not open_loops
    if documents:
        # Each newest report is below the threshold: ready with no further answer, unless the gate of the documents
        # fails. Then one answer of the developer, one time for each change request.
        if not documents_fault(facts, e):
            return False, msg("answer_closed", threshold=threshold), 0
        if documents_answered(facts, e):
            return False, msg("answer_documents_done"), 0
        open_loops = [(name, current_round(reports, threshold)) for name, reports in taking]
    at_limit = [(name, rounds) for name, rounds in open_loops if limit is not None and rounds >= limit]
    if at_limit and (documents or not by_person):
        name, rounds = at_limit[0]
        return False, msg("answer_limit", reviewer=name, rounds=rounds, limit=limit), 0
    # A line `For a person:` of the newest answer gives a finding to a person: no later answer of an agent can close
    # it, so the factory starts none while a loop is open. A start by a person still starts one.
    points = facts.get(FACT_PERSON_POINTS) or 0
    if not documents and not by_person and points > 0:
        return False, msg("answer_person_points", count=points), 0
    if not by_person and head.lower() in [str(c).lower() for c in facts.get(FACT_ANSWERED) or []]:
        return False, msg("answer_done", head=head), 0
    rounds = max(r for _, r in open_loops)
    if documents:
        gate = msg("gate_documents_name")
        if limit is None:
            return True, msg("answer_documents_no_limit", rounds=rounds, threshold=threshold, gate=gate), rounds
        return True, msg("answer_documents", rounds=rounds, limit=limit, threshold=threshold, gate=gate), rounds
    names = ", ".join(name for name, _ in open_loops)
    if limit is None:
        return True, msg("answer_start_no_limit", rounds=rounds, threshold=threshold, reviewers=names), rounds
    if at_limit:
        return True, msg("answer_start_limit", rounds=rounds, limit=limit, threshold=threshold, reviewers=names), rounds
    return True, msg("answer_start", rounds=rounds, limit=limit, threshold=threshold, reviewers=names), rounds


def documents_fault(facts: dict, e: cc.Effective) -> bool:
    """The gate of the documents fails for the change request: a file under a code path changed, no necessary
    document changed, and the text holds no reason."""
    return not gate_documents(facts, e).passed


def is_code(path: str) -> bool:
    """A changed path that the reviewer of the code reviews: a path outside intents/ and plans/."""
    return not (path.startswith(INTENTS_DIR) or path.startswith(PLANS_DIR))


def answer_at_limit(facts: dict, e: cc.Effective) -> tuple[str, int, int] | None:
    """The reviewer, the round and the limit, when a start by a person runs one more answer of an agent on the
    change request of a run and the factory starts none: a reviewer that takes part is open at the limit of
    rounds, and each other condition of an answer by a person holds. Else None. The facts of a verdict that hold
    no state of the change request give None. The name comes from the reviewers that take part only."""
    limit = e.values.get(FIELD_REVIEW_LOOP)
    if limit is None or facts.get(FACT_RUN) is None:
        return None
    start, _, values = answer_of(facts, e, True)
    if not start or values.get(OUT_ROUND, 0) < limit:
        return None
    threshold = e.values.get(FIELD_REVIEW_THRESHOLD, DEFAULT_REVIEW_THRESHOLD)
    changed = facts[FACT_CHANGED_FILES]
    # Only a reviewer that takes part: the reports of the other reviewer do not count.
    taking = [(name, key) for name, key, takes in ((msg("reviewer_intents"), FACT_REVIEW_REPORTS, any(not is_code(f) for f in changed)),
                                                   (msg("reviewer_code"), FACT_CODE_REVIEW_REPORTS, any(is_code(f) for f in changed)))
              if takes]
    for name, key in taking:
        reports = facts.get(key) or []
        if reports and (reports[-1] is None or SEVERITIES.index(reports[-1]) >= SEVERITIES.index(threshold)):
            rounds = current_round(reports, threshold)
            if rounds >= limit:
                return name, rounds, limit
    return None


def answer_person_stop(facts: dict, e: cc.Effective) -> int | None:
    """The count of the lines `For a person:` of the newest answer of an agent, when the factory starts no answer
    for that reason alone: the decision of the factory gives that reason, and a start by a person runs one more
    answer. Else None. The facts of a verdict that hold no state of the change request give None."""
    points = facts.get(FACT_PERSON_POINTS) or 0
    if not points or facts.get(FACT_RUN) is None:
        return None
    start, reason, _ = answer_of(facts, e, False)
    if start or reason != msg("answer_person_points", count=points):
        return None
    start, _, _ = answer_of(facts, e, True)
    if not start:
        return None
    return points


def code_review_round(facts: dict, e: cc.Effective) -> int:
    """The round of the current loop of the code review, from its reports."""
    return current_round(facts.get(FACT_CODE_REVIEW_REPORTS, []), e.values.get(FIELD_REVIEW_THRESHOLD, DEFAULT_REVIEW_THRESHOLD))


def code_review_state(facts: dict, e: cc.Effective) -> tuple[str, bool]:
    """One line on the review of the code, and whether it blocks. It blocks only when the contract sets
    review.code_blocks, and then in five cases: the facts hold no code review, no report exists, the newest
    report is open at the threshold or has no severity line, the newest report names a changed file that the
    reviewer did not read, or the newest report names another commit than the head commit. The limit of the
    rounds changes the words of the line, not the readiness."""
    if not any(is_code(f) for f in facts[FACT_CHANGED_FILES]):
        return msg("code_review_not_needed", intents=INTENTS_DIR, plans=PLANS_DIR), False
    threshold = e.values.get(FIELD_REVIEW_THRESHOLD, DEFAULT_REVIEW_THRESHOLD)
    if FACT_CODE_REVIEW_REPORTS not in facts:
        line, blocks = msg("code_review_no_facts"), True
    elif not facts[FACT_CODE_REVIEW_REPORTS]:
        line, blocks = msg("code_review_none"), True
    else:
        reports = facts[FACT_CODE_REVIEW_REPORTS]
        rounds, severity = code_review_round(facts, e), reports[-1]
        limit = e.values.get(FIELD_REVIEW_LOOP)
        where = round_where(rounds, limit, len(reports))
        values = dict(where=where, severity=severity, threshold=threshold)
        if severity is None:
            line, blocks = msg("code_review_no_line", where=where), True
        elif SEVERITIES.index(severity) < SEVERITIES.index(threshold):
            line, blocks = msg("code_review_closed", **values), False
        elif limit is not None and rounds >= limit:
            line, blocks = msg("code_review_limit", **values), True
        else:
            line, blocks = msg("code_review_open", **values), True
        unread = facts.get(FACT_CODE_REVIEW_UNREAD) or []
        if unread:
            message_id = "code_review_unread_one" if len(unread) == 1 else "code_review_unread"
            line, blocks = msg(message_id, where=where, count=len(unread)), True
        commit, head = facts.get(FACT_CODE_REVIEW_COMMIT), facts.get(FACT_HEAD_COMMIT)
        if commit != head:
            line, blocks = msg("code_review_stale", line=line, commit=commit, head=head), True
    if not e.values.get(FIELD_CODE_BLOCKS):
        return msg("code_review_shadow", line=line, field=FIELD_CODE_BLOCKS), False
    return line, blocks


def code_review_waits(facts: dict, e: cc.Effective) -> bool:
    """Whether the review of the code blocks only because no report on the head commit is there yet: the contract
    sets review.code_blocks, a file outside the two folders changed, the facts hold a code review, and no report
    exists, or the newest report names a commit that is not the head commit of the facts. What an older report
    says does not count: the reviewer reads the head commit again. A report on the head commit that blocks is no
    wait."""
    if not e.values.get(FIELD_CODE_BLOCKS) or not any(is_code(f) for f in facts[FACT_CHANGED_FILES]):
        return False
    if FACT_CODE_REVIEW_REPORTS not in facts:
        return False
    if not facts[FACT_CODE_REVIEW_REPORTS]:
        return True
    # A report with no line `Commit:` is a fault of the report, and no later report is sure to come.
    head, commit = facts.get(FACT_HEAD_COMMIT), facts.get(FACT_CODE_REVIEW_COMMIT)
    return bool(head) and bool(commit) and commit != head


def test_change(facts: dict, e: cc.Effective) -> tuple[str, dict] | None:
    """The first change of a test that exists and that a person reads, as the message and its values, or None. A
    file of `checks.test_paths`, by its path or by its earlier path, counts when it is removed or renamed, when it
    has another status than added or modified, or when a line of it is deleted. A renamed file and a file with a
    deleted line do not count when the newest report of the reviewer of the code names the head commit and accepts
    the change of that file; with the answer that weakens, the message says so. A removed file does not count when
    that report says that its checks moved to a file, and that file is another file of the test paths that this
    change request adds, changes, or renames; each other answer for a removed file goes to a person. Without the
    fact `changed_details`,
    from an older collector, and for a changed path of the test paths that the fact does not name, the decision
    cannot know that no line was deleted."""
    patterns = e.values.get(FIELD_TEST_PATHS)
    patterns = DEFAULT_TEST_PATHS if patterns is None else patterns
    details = facts.get(FACT_CHANGED_DETAILS)
    answers = (facts.get(FACT_CODE_REVIEW_TESTS) or {}) if judged_on_head(facts) else {}
    kept = {detail[DETAIL_PATH] for detail in details or []
            if detail[DETAIL_STATUS] in (STATUS_ADDED, STATUS_MODIFIED, STATUS_RENAMED) and cc.matches(detail[DETAIL_PATH], patterns)}
    named: set[str] = set()
    for detail in details or []:
        path, previous = detail[DETAIL_PATH], detail.get(DETAIL_PREVIOUS)
        named.add(path)
        if not (cc.matches(path, patterns) or (previous and cc.matches(previous, patterns))):
            continue
        status, deleted = detail[DETAIL_STATUS], detail[DETAIL_DELETED]
        if status == STATUS_REMOVED:
            target = test_moved_to(answers.get(path))
            if target is not None and target != path and target in kept:
                continue
            if target is not None:
                return "merge_test_moved", dict(path=path, target=target)
            if answers.get(path) == TEST_WEAKENS:
                return "merge_test_weakens", dict(path=path)
            return "merge_test_removed", dict(path=path)
        answer = answers.get(path) or (answers.get(previous) if previous else None)
        if status == STATUS_RENAMED:
            if test_accepted(answer):
                continue
            if answer == TEST_WEAKENS:
                return "merge_test_weakens", dict(path=path)
            return "merge_test_renamed", dict(path=path, previous=previous)
        if status not in (STATUS_ADDED, STATUS_MODIFIED):
            return "merge_test_status", dict(path=path, status=status)
        if deleted is None:
            return "merge_test_unknown", dict(path=path)
        if deleted > 0:
            if test_accepted(answer):
                continue
            if answer == TEST_WEAKENS:
                return "merge_test_weakens", dict(path=path)
            return "merge_test_deleted", dict(path=path, count=deleted)
    for path in facts[FACT_CHANGED_FILES]:
        if path not in named and cc.matches(path, patterns):
            return "merge_test_unknown", dict(path=path)
    return None


def merge_decision(facts: dict, e: cc.Effective, ready: bool, spec: dict,
                   path_tier: tuple[str, dict] | None = None) -> tuple[bool, str]:
    """Whether the verdict merges the change request, and the line that says so. It checks the conditions in
    their order and names the first one that does not hold. A missing fact means that a person merges: a
    missing commit agrees with no other commit, also with no other missing commit. The readiness stays as it is.
    `spec` holds the values of the tier of the change request; `path_tier`, when given, is the name and the values of
    the tier of its changed paths, whose approver must be `agent` too, so that a label or an approval never gives the
    merge to the verdict."""
    def person(message_id: str, **values: object) -> tuple[bool, str]:
        return False, msg("merge_person", reason=msg(message_id, **values))

    if not ready:
        return person("merge_not_ready")
    approver = spec.get(TIER_APPROVER)
    if approver != APPROVER_AGENT:
        return person("merge_approver", approver=approver, agent=APPROVER_AGENT)
    if path_tier is not None and path_tier[1].get(TIER_APPROVER) != APPROVER_AGENT:
        return person("merge_path_approver", tier=path_tier[0], approver=path_tier[1].get(TIER_APPROVER), agent=APPROVER_AGENT)
    if e.values.get(FIELD_CODE_BLOCKS) is not True:
        return person("merge_shadow", field=FIELD_CODE_BLOCKS)
    head = facts.get(FACT_HEAD_COMMIT)
    if not head:
        return person("merge_no_head")
    # A finding that an agent of a run dropped: the reviewer of the code reads the reason. The merge stays with
    # the verdict when its newest report names the head commit, accepts as many reasons as the text of the change
    # request holds, and accepts each one. With no such line, a person reads the reason, as before.
    by_agent = [r for r in facts.get(FACT_DROPPED_FINDINGS) or [] if str(r).lower().startswith(AGENT_DROP.strip().lower())]
    if by_agent:
        drops = facts.get(FACT_CODE_REVIEW_DROPS) if judged_on_head(facts) else None
        if drops is None:
            return person("merge_agent_drop")
        if drops[1] > 0:
            return person("merge_drop_refused", count=drops[1])
        if drops[0] != len(by_agent):
            return person("merge_drop_count", judged=drops[0], count=len(by_agent))
    # The change request of a run links the open issue of its branch: the labels and the approval of that issue
    # give the tier, so a text that links another issue must not hide them. The rule holds for each branch
    # `run/<number>`, also when the text of the change request holds no block of a run.
    branch = facts.get(FACT_HEAD_BRANCH)
    of_run = RUN_BRANCH.match(branch) if isinstance(branch, str) else None
    number = int(of_run.group(1)) if of_run else None
    if of_run and not any(i.get(ISSUE_NUMBER) == number and is_open(i) for i in facts[FACT_LINKED_ISSUES]):
        return person("merge_run_issue", branch=branch, number=number)
    threshold = e.values.get(FIELD_REVIEW_THRESHOLD, DEFAULT_REVIEW_THRESHOLD)
    changed = facts[FACT_CHANGED_FILES]
    test = test_change(facts, e)
    if test is not None:
        return person(test[0], **test[1])
    # The earlier path of a renamed file counts too: a rename takes a file away from its folder.
    moved = [d[DETAIL_PREVIOUS] for d in facts.get(FACT_CHANGED_DETAILS) or [] if d.get(DETAIL_PREVIOUS)]
    intents = list(dict.fromkeys(f for f in [*changed, *moved] if f.startswith(INTENTS_DIR)))
    if any(not is_planned_intent(f, facts) for f in intents):
        return person("merge_intent", intents=INTENTS_DIR)
    for path in intents:
        # The intent of a planned run: the newest report of the intent reviewer is below the threshold on the head commit.
        reports = facts.get(FACT_REVIEW_REPORTS) or []
        if not reports:
            return person("merge_planned_none", path=path)
        severity = reports[-1]
        if severity is None:
            return person("merge_planned_no_line", path=path)
        if SEVERITIES.index(severity) >= SEVERITIES.index(threshold):
            return person("merge_planned_open", path=path, severity=severity, threshold=threshold)
        commit = facts.get(FACT_REVIEW_COMMIT)
        if commit != head:
            return person("merge_planned_commit", path=path, commit=commit, head=head)
    if any(is_code(f) for f in changed):
        if facts.get(FACT_CODE_REVIEW_UNREAD):
            return person("merge_unread", count=len(facts[FACT_CODE_REVIEW_UNREAD]))
        reports = facts.get(FACT_CODE_REVIEW_REPORTS) or []
        severity = reports[-1] if reports else None
        if (severity is None or SEVERITIES.index(severity) >= SEVERITIES.index(threshold)
                or facts.get(FACT_CODE_REVIEW_COMMIT) != head):
            return person("merge_code_review")
    if any(f.startswith(PLANS_DIR) for f in changed):
        folders = dict(plans=PLANS_DIR)
        reports = facts.get(FACT_REVIEW_REPORTS) or []
        if not reports:
            return person("merge_plan_none", **folders)
        severity = reports[-1]
        if severity is None:
            return person("merge_plan_no_line", **folders)
        if SEVERITIES.index(severity) >= SEVERITIES.index(threshold):
            return person("merge_plan_open", severity=severity, threshold=threshold, **folders)
        commit = facts.get(FACT_REVIEW_COMMIT)
        if commit != head:
            return person("merge_plan_commit", commit=commit, head=head, **folders)
    # The gate of private material: a person merges when it read nothing, when it could not read a changed file,
    # and when a line `False failure: private` closes its hits, because any writer of the text can write that line.
    if cc.checked_patterns(e):
        found = private_hits(facts, e)
        if found is None:
            return person("merge_private_no_fact")
        if found[1]:
            return person("merge_private_not_read", count=len(found[1]))
        if commits_not_read(facts):
            return person("merge_private_commits", count=commits_not_read(facts))
        if found[0] and private_closed(facts):
            return person("merge_private_closed", count=len(found[0]))
    return True, msg("merge_verdict", approver=approver, head=head)


def run_outcome(facts: dict, e: cc.Effective, ready: bool, waits: bool = False) -> str | None:
    """The outcome of the agent run that built the change request, or None without the fact `run`. `manual`:
    the head commit is missing or is not the commit of the run, so a later push changed what the run built.
    `flawed`: the verdict is not ready, or the newest report of the intent review or of the code review is
    open at the threshold or has no severity line, also in the shadow period. `waits`: no report is open, and
    the verdict waits for a check with no result yet. Else `success`. Information only."""
    run = facts.get(FACT_RUN)
    if run is None:
        return None
    head = facts.get(FACT_HEAD_COMMIT)
    if not head or head.lower() != run[RUN_COMMIT].lower():
        return RUN_MANUAL
    threshold = e.values.get(FIELD_REVIEW_THRESHOLD, DEFAULT_REVIEW_THRESHOLD)
    for key in (FACT_REVIEW_REPORTS, FACT_CODE_REVIEW_REPORTS):
        reports = facts.get(key) or []
        if reports and (reports[-1] is None or SEVERITIES.index(reports[-1]) >= SEVERITIES.index(threshold)):
            return RUN_FLAWED
    if waits:
        return RUN_WAITS
    return RUN_SUCCESS if ready else RUN_FLAWED


def run_line(facts: dict, outcome: str | None) -> str:
    """The line of the verdict on the run, with `none` for a value that the block does not hold."""
    if outcome is None:
        return msg("run_none")
    run = facts[FACT_RUN]
    turns, duration, cost = (run.get(key) for key in RUN_NUMBERS)
    count = run.get(RUN_COUNT) or 1
    return msg("run_many" if count > 1 else "run", outcome=outcome, count=count,
               turns=RUN_NONE if turns is None else f"{turns:.0f}",
               duration=RUN_NONE if duration is None else msg("run_seconds", value=duration),
               cost=RUN_NONE if cost is None else msg("run_dollars", value=cost))


def run_record(facts: dict, outcome: str | None) -> dict | None:
    """The run in the evidence record: the outcome and the three numbers, or None."""
    if outcome is None:
        return None
    run = facts[FACT_RUN]
    return {RUN_OUTCOME: outcome, **{key: run.get(key) for key in RUN_NUMBERS},
            **({RUN_COUNT: run[RUN_COUNT]} if run.get(RUN_COUNT) else {})}


def gate_plan(facts: dict, e: cc.Effective) -> GateResult | None:
    """The plan of the work item exists before the code. None when the contract does not set the flag. A
    change of intents alone is the Plan phase and needs no plan. An intent that the change request removes or
    renames away needs no plan (#71); an intent that it does not touch still does, so a wrong path in an issue
    still fails. A move of Charter, the fact `charter_move`, is a change of the tool and no work item: it needs no
    intent and no plan. It checks the result, not the order of commits."""
    if not e.values.get(FIELD_PLAN_BEFORE_CODE):
        return None
    if facts.get(FACT_CHARTER_MOVE) is True:
        return GateResult(CMD_PLAN, True, [msg("plan_move")])
    changed = facts[FACT_CHANGED_FILES]
    if changed and all(f.startswith(INTENTS_DIR) for f in changed):
        return GateResult(CMD_PLAN, True, [msg("plan_intents_only", dir=INTENTS_DIR)])
    intents = facts.get(FACT_INTENTS, [])
    if not intents:
        return GateResult(CMD_PLAN, False, [msg("plan_no_intent", dir=INTENTS_DIR, suffix=INTENT_SUFFIX)])
    removed = [i[INTENT_PATH] for i in intents if i.get(INTENT_REMOVED)]
    kept = [i for i in intents if not i.get(INTENT_REMOVED)]
    missing = [i[INTENT_PATH] for i in kept if not i[INTENT_PLAN]]
    present = [i.get(INTENT_PLAN_PATH) or plan_of(i[INTENT_PATH]) for i in kept if i[INTENT_PLAN]]
    return GateResult(CMD_PLAN, not missing,
                      [msg("plan_missing", plan=plan_of(i), old=old_plan_of(i)) for i in missing]
                      + [msg("plan_ok", plan=p) for p in present]
                      + [msg("plan_removed", intent=i) for i in removed])


def gate_verdict(facts: dict, e: cc.Effective) -> tuple[bool, list[str], dict]:
    """Whether the change request is ready, the reasons, and the values of the record. The value `waits_for` of
    the record holds the names that the verdict waits for: it is not ready, and each reason that blocks is a
    check with no result yet, or the report of the reviewer of the code on the head commit. With one other
    reason that blocks, the list is empty: the verdict is not ready."""
    gates = [gate_link(facts), gate_documents(facts, e)]
    plan = gate_plan(facts, e)
    if plan is not None:
        gates.append(plan)
    gates.append(gate_private(facts, e))
    reasons: list[str] = []
    # `blocked`: a reason that no later result of a check takes away. `waiting`: the names with no result yet.
    blocked = not all(g.passed for g in gates)
    waiting: list[str] = []
    for g in gates:
        reasons += [f"{g.gate}: {r}" for r in g.reasons]

    checks: dict[str, str] = facts[FACT_CHECKS]
    pending = sorted(name for name, state in checks.items() if state == CHECK_PENDING)
    not_passed = sorted(name for name, state in checks.items() if state not in (CHECK_PASS, CHECK_PENDING))
    if not checks:
        blocked = True
        reasons.append(msg("no_checks"))
    elif not_passed or pending:
        if not_passed:
            blocked = True
            reasons.append(msg("checks_pending", names=not_passed))
        if pending:
            waiting += pending
            reasons.append(msg("checks_waiting", names=pending))
    else:
        reasons.append(msg("checks_ok", names=sorted(checks)))
    product, product_blocks = product_line(facts, e)
    reasons.append(product)
    if product_blocks:
        blocked = True

    threads = facts[FACT_UNRESOLVED_THREADS]
    if threads:
        blocked = True
        reasons.append(msg("threads_open", count=threads))
    else:
        reasons.append(msg("threads_ok"))
    reasons.append(review_loop_state(facts, e))
    code_line, code_blocks = code_review_state(facts, e)
    reasons.append(code_line)
    if code_blocks and code_review_waits(facts, e):
        waiting.append(WAIT_CODE_REVIEW)
    elif code_blocks:
        blocked = True
    open_at_limit = answer_at_limit(facts, e)
    if open_at_limit is not None:
        reasons.append(msg("answer_person_limit", reviewer=open_at_limit[0], rounds=open_at_limit[1], limit=open_at_limit[2]))
    person_points = answer_person_stop(facts, e)
    if person_points is not None:
        reasons.append(msg("answer_person_stop", count=person_points))

    tier, spec, raised, path_tier = tier_of_change(facts, e)
    detail: dict = {JSON_KEY_TIER: tier, JSON_KEY_APPROVER: spec.get(TIER_APPROVER), JSON_KEY_MERGES: [],
                    RECORD_REVIEW_ROUND: review_round(facts, e), CODE_REVIEW_ROUND: code_review_round(facts, e)}
    if tier is None:
        blocked = True
        reasons.append(msg("no_tier"))
    else:
        who = e.values.get(FIELD_ROLE.format(role=spec.get(TIER_APPROVER)), [])
        detail[JSON_KEY_MERGES] = who
        if raised is not None:
            reasons.append(raised)
        reasons.append(msg("tier", tier=tier, review=spec.get(TIER_REVIEW), approver=spec.get(TIER_APPROVER), who=who))
    passed = not blocked and not waiting
    waits_for = [] if blocked else waiting
    merges, merge_line = merge_decision(facts, e, passed, spec, path_tier)
    reasons.append(msg("merge_waits") if waits_for else merge_line)
    detail[RECORD_MERGE_BY_VERDICT] = merges
    detail[RECORD_WAITS_FOR] = waits_for
    outcome = run_outcome(facts, e, passed, bool(waits_for))
    reasons.append(run_line(facts, outcome))
    detail[FACT_RUN] = run_record(facts, outcome)
    if tier is not None:
        reasons.append(msg("approvals_not_checked", approver=spec.get(TIER_APPROVER)))
    detail[JSON_KEY_GATES] = [g.as_dict() for g in gates]
    return passed, reasons, detail


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def report(result: GateResult, as_json: bool) -> int:
    if as_json:
        print(json.dumps(result.as_dict(), indent=2))
    else:
        for r in result.reasons:
            cc.emit(OUT_GATE_PASS if result.passed else OUT_GATE_FAIL, f"{result.gate}: {r}")
    return cc.PASS if result.passed else cc.FAIL


def cmd_link(args) -> int:
    return report(gate_link(load_facts(args.facts)), args.json)


def cmd_private(args) -> int:
    return report(gate_private(load_facts(args.facts), effective(args)), args.json)


def cmd_documents(args) -> int:
    return report(gate_documents(load_facts(args.facts), effective(args)), args.json)


def repo_only(args) -> cc.Effective:
    """The repo contract alone, without its organization source: for a run that has no access to it."""
    fields = cc.load_schema(args.schema)
    repo = cc.validate(cc.load_toml(args.contract), fields, str(args.contract))
    if repo.role != cc.ROLE_REPO:
        repo.errors.append(cc.msg("not_repo", name=args.contract))
    if repo.errors:
        raise cc.CannotRun("; ".join(repo.errors))
    return cc.Effective(dict(repo.values), fields, [], "", dict(repo.values))


def cmd_boundary(args) -> int:
    try:
        text = args.changed.read_text()
    except OSError as error:
        raise cc.CannotRun(cc.msg("no_file", path=args.changed)) from error
    changed, lines = changed_paths(text)
    planned = None
    if (args.planned is None) != (args.planned_copy is None):
        raise cc.CannotRun(msg("boundary_planned_args"))
    if args.planned is not None:
        try:
            copy = args.planned_copy.read_bytes()
        except OSError as error:
            raise cc.CannotRun(cc.msg("no_file", path=args.planned_copy)) from error
        planned = (args.planned, args.root if args.root is not None else args.contract.parent, copy)
    return report(gate_boundary(changed, effective(args), lines, planned), args.json)


def cmd_tier(args) -> int:
    """The tier of the changed paths and the depth of its review, one on each line, for the reviewer of the code."""
    try:
        text = args.changed.read_text()
    except OSError as error:
        raise cc.CannotRun(cc.msg("no_file", path=args.changed)) from error
    changed, _ = changed_paths(text)
    tier, spec = tier_of(changed, repo_only(args) if args.repo_only else effective(args))
    if tier is None:
        return report(GateResult(CMD_TIER, False, [msg("no_tier")]), args.json)
    if args.json:
        print(json.dumps({JSON_KEY_TIER: tier, TIER_REVIEW: spec.get(TIER_REVIEW)}, indent=2))
    else:
        print(tier)
        print(spec.get(TIER_REVIEW))
    return cc.PASS


def model_given(values: dict, role: str) -> str | None:
    """The model of one agent role that the contract gives, or None when it gives none. The agent of a local run calls
    it: with no value, it keeps the default model of the person, not the default of Charter."""
    value = values.get(FIELD_MODEL.format(role=role))
    return str(value) if value else None


def model_of(values: dict, role: str) -> str:
    """The model of one agent role: the value of the contract, else the default of Charter. The command `model` and
    the review of a local run call it."""
    return model_given(values, role) or DEFAULT_MODELS[role]


def cmd_model(args) -> int:
    """The model of one agent role: the value of the contract, else the default of Charter. The contract check
    refuses a value that is no model name, so the command never prints such a value."""
    e = repo_only(args) if args.repo_only else effective(args)
    print(model_of(e.values, args.role))
    return cc.PASS


def cmd_quality(args) -> int:
    e = repo_only(args) if args.repo_only else effective(args)
    return report(gate_quality(e, cc.code_root(args)), args.json)


def cmd_product(args) -> int:
    e = repo_only(args) if args.repo_only else effective(args)
    return report(gate_product(e, cc.code_root(args)), args.json)


def build_record(facts: dict, verdict: str, origin: str, reasons: list[str], detail: dict,
                 scripts_version: str, time: str) -> dict:
    """The evidence record of one change: the verdict and its facts, in the documented form."""
    return {
        RECORD_KEYS[0]: RECORD_FORM,
        RECORD_KEYS[1]: facts[FACT_CHANGE_REQUEST],
        RECORD_KEYS[2]: time,
        RECORD_KEYS[3]: scripts_version,
        JSON_KEY_VERDICT: verdict,
        JSON_KEY_SOURCE: origin,
        JSON_KEY_REASONS: reasons,
        **detail,
        FACT_CHECKS: facts[FACT_CHECKS],
        RECORD_KEYS[4]: facts.get(FACT_FALSE_FAILURES, []),
        RECORD_KEYS[5]: facts.get(FACT_DROPPED_FINDINGS, []),
        RECORD_KEYS[6]: facts.get(FACT_FALSE_FINDINGS, []),
        RECORD_KEYS[7]: facts.get(FACT_REVIEW_ROUNDS, 0),
        RECORD_KEYS[8]: facts.get(FACT_REVIEW_SEVERITY),
        RECORD_KEYS[9]: facts.get(FACT_INTENTS, []),
        RECORD_KEYS[10]: facts.get(FACT_REVIEW_REPORTS, []),
        RECORD_REVIEW_ROUND: detail.get(RECORD_REVIEW_ROUND, 0),
        FACT_CODE_REVIEW_REPORTS: facts.get(FACT_CODE_REVIEW_REPORTS, []),
        CODE_REVIEW_ROUND: detail.get(CODE_REVIEW_ROUND, 0),
        CODE_REVIEW_SEVERITY: (facts.get(FACT_CODE_REVIEW_REPORTS) or [None])[-1],
        RECORD_MERGE_BY_VERDICT: detail.get(RECORD_MERGE_BY_VERDICT) is True,
        RECORD_WAITS_FOR: detail.get(RECORD_WAITS_FOR) or [],
        FACT_RUN: detail.get(FACT_RUN),
        # The commit that the record describes. The step that writes the record reads it: a run of the verdict
        # for an earlier commit must not write over the record of the head commit.
        FACT_HEAD_COMMIT: facts.get(FACT_HEAD_COMMIT),
        **({FACT_CODE_REVIEW_UNREAD: facts[FACT_CODE_REVIEW_UNREAD]} if FACT_CODE_REVIEW_UNREAD in facts else {}),
        # What the reviewer of the code said on the changed tests and on the findings that an agent of a run dropped.
        **({key: facts[key] for key in (FACT_CODE_REVIEW_TESTS, FACT_CODE_REVIEW_DROPS) if key in facts}),
    }


def cmd_verdict(args) -> int:
    e = effective(args)
    facts = load_facts(args.facts)
    passed, reasons, detail = gate_verdict(facts, e)
    waits_for = detail.get(RECORD_WAITS_FOR) or []
    verdict = VERDICT_READY if passed else VERDICT_WAITS if waits_for else VERDICT_NOT_READY
    record = build_record(facts, verdict, e.origin, reasons, detail, args.scripts_version,
                          datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
    if args.record:
        args.record.write_text(json.dumps(record, indent=2))
    if args.json:
        print(json.dumps(record, indent=2))
    else:
        # The first line of a verdict that waits names what it waits for: it is the title of the check.
        print(msg("waits_for", names=", ".join(waits_for)) if waits_for else verdict)
        for r in reasons:
            print(f"  {r}")
    return cc.PASS if passed else WAITS if waits_for else cc.FAIL


def answer_of(facts: dict, e: cc.Effective, by_person: bool) -> tuple[bool, str, dict]:
    """The decision on an answer of an agent, for a change request as the facts describe it: whether it starts,
    the reason, and the values of the answer. Before the state of the review loops, the change request is
    open, comes from a branch of this repo, its branch is the branch of a run, and it links the open issue
    that the branch names."""
    state = facts.get(FACT_STATE)
    if state != STATE_OPEN:
        return False, msg("answer_not_open", state=state), {}
    if facts.get(FACT_FROM_FORK) is not False:
        return False, msg("answer_fork"), {}
    branch = facts.get(FACT_HEAD_BRANCH)
    match = RUN_BRANCH.match(branch) if isinstance(branch, str) else None
    if not match:
        return False, msg("answer_no_branch", branch=branch, form=RUN_BRANCH_FORM.format(number="<number>")), {}
    number = int(match.group(1))
    if not any(i.get(ISSUE_NUMBER) == number and str(i.get(ISSUE_STATE)).lower() == STATE_OPEN
               for i in facts[FACT_LINKED_ISSUES]):
        return False, msg("answer_no_issue", number=number), {}
    start, reason, rounds = answer_state(facts, e, by_person)
    # No decision is the answer on the small points: `small=false` on each start, for the workflows that read it.
    values = {OUT_ISSUE: number, OUT_BRANCH: branch, OUT_COMMIT: facts.get(FACT_HEAD_COMMIT), OUT_ROUND: rounds,
              OUT_THRESHOLD: e.values.get(FIELD_REVIEW_THRESHOLD, DEFAULT_REVIEW_THRESHOLD),
              OUT_SMALL: "false",
              OUT_DOCUMENTS: "true" if documents_fault(facts, e) else "false"}
    return start, reason, values if start else {}


def cmd_answer(args) -> int:
    """Print the decision as lines `name=value`, for the outputs of a step: `start`, `reason`, and, when the
    answer starts, the issue, the branch, the head commit, the round, the threshold, `small=false`, and whether the
    gate of the documents fails. A decision ends with
    0 in both cases; only a command that could not run ends with another code."""
    start, reason, values = answer_of(load_facts(args.facts), effective(args), args.by == ANSWER_BY_PERSON)
    out = {OUT_START: "true" if start else "false", OUT_REASON: reason, **values}
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        for name, value in out.items():
            print(f"{name}={value}")
    return cc.PASS


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="charter_gate", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(f"--{cc.ARG_SCHEMA}", type=Path, default=cc.DEFAULT_SCHEMA)
    sub = parser.add_subparsers(dest="command", required=True)
    specs = {
        CMD_LINK: (cmd_link, True, False),
        CMD_DOCUMENTS: (cmd_documents, True, True),
        CMD_PRIVATE: (cmd_private, True, True),
        CMD_QUALITY: (cmd_quality, False, True),
        CMD_PRODUCT: (cmd_product, False, True),
        CMD_BOUNDARY: (cmd_boundary, False, True),
        CMD_VERDICT: (cmd_verdict, True, True),
        CMD_TIER: (cmd_tier, False, True),
        CMD_ANSWER: (cmd_answer, True, True),
        CMD_MODEL: (cmd_model, False, True),
    }
    for name, (_, needs_facts, needs_contract) in specs.items():
        p = sub.add_parser(name)
        if needs_facts:
            p.add_argument(f"--{ARG_FACTS}", type=Path, required=True)
        if needs_contract:
            p.add_argument(f"--{cc.ARG_CONTRACT}", type=Path, required=True)
            p.add_argument(f"--{cc.ARG_SOURCE}", type=Path, default=None)
            p.add_argument(f"--{cc.ARG_CACHE_DIR.replace('_', '-')}", dest=cc.ARG_CACHE_DIR, type=Path,
                           default=Path(cc.os.environ.get(cc.ENV_CACHE_DIR, cc.DEFAULT_CACHE_DIR)))
        p.add_argument(f"--{cc.ARG_JSON}", action="store_true")
        if name == CMD_VERDICT:
            p.add_argument(f"--{ARG_RECORD}", type=Path, default=None, help="write the evidence record to this file")
            p.add_argument(f"--{ARG_SCRIPTS_VERSION.replace('_', '-')}", dest=ARG_SCRIPTS_VERSION, default="",
                           help="the version of the scripts that make the record, for example a commit")
        if name == CMD_ANSWER:
            p.add_argument(f"--{ARG_BY}", choices=(ANSWER_BY_FACTORY, ANSWER_BY_PERSON), default=ANSWER_BY_FACTORY,
                           help="who starts the answer; the factory starts one only when the contract says so")
        if name in (CMD_BOUNDARY, CMD_TIER):
            p.add_argument(f"--{ARG_CHANGED}", type=Path, required=True,
                           help="a file with the paths that the run changed: with NUL between them, or one on each line")
        if name == CMD_BOUNDARY:
            p.add_argument(f"--{ARG_PLANNED}", default=None, help="a planned run: the path of the planned intent")
            p.add_argument(f"--{ARG_PLANNED_COPY.replace('_', '-')}", dest=ARG_PLANNED_COPY, type=Path, default=None,
                           help="the copy of the planned intent that the script of the run wrote")
            p.add_argument(f"--{ARG_ROOT}", type=Path, default=None,
                           help="the folder of the run; the folder of the contract by default")
        if name == CMD_MODEL:
            p.add_argument(f"--{ARG_ROLE}", choices=tuple(DEFAULT_MODELS), required=True, help="the agent role")
        if name in (CMD_QUALITY, CMD_PRODUCT, CMD_TIER, CMD_MODEL):
            p.add_argument(f"--{ARG_REPO_ONLY.replace('_', '-')}", dest=ARG_REPO_ONLY, action="store_true",
                           help="read the repo contract alone, without its organization source")
        if name in (CMD_QUALITY, CMD_PRODUCT):
            p.add_argument(f"--{ARG_ROOT}", type=Path, default=None,
                           help="the root of the code, where the commands run; the folder of the contract by default")
    args = parser.parse_args(argv)
    try:
        return specs[args.command][0](args)
    except cc.CannotRun as e:
        cc.emit(cc.OUT_CANNOT_RUN, str(e))
        return cc.CANNOT_RUN


if __name__ == "__main__":
    sys.exit(main())
