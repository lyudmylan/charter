#!/usr/bin/env python3
"""The product test of Charter. Run it from the root of the repo: python3 tests/product.py

It uses Charter as a user of the installed plugin does: through the commands of charter/bin, in a new repo
of a temporary folder. It needs no network and no secret: the organization source is the sample file of
tests/samples. It prints one line for each step and ends with 1 at the first step that does not behave as
expected, else with 0. It removes its temporary folder.
"""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
ORG = ROOT / "tests" / "samples" / "organization.toml"
CONTRACT = "charter.toml"


def record_of_a_build(folder: Path) -> None:
    """The record of a build, `image.json`, in the folder of a person: a step of the kind container starts only with it,
    and these scenarios have no container tool to build with."""
    sys.path.insert(0, str(ROOT / "tests"))
    import built_record
    built_record.write(folder / CONTRACT)


APP = "src/app.py"
APP_TEXT = 'print("the sample product works")\n'
PRODUCT_COMMAND = f"python3 {APP}"
OPEN_PATH = APP
CLOSED_PATH = ".github/workflows/tests.yml"
INTENT_TEMPLATE = "intents/_template.md"
SETUP_FLAGS = ["--repo", "sample", "--source", "https://example.com/org/rules", "--source-version", "v1",
               "--leader", "alice", "--code-path", "src/**", "--quality", PRODUCT_COMMAND,
               "--product", PRODUCT_COMMAND]
FACTS = {
    "change_request": 1,
    "linked_issues": [{"number": 1, "state": "open"}],
    "changed_files": [APP, "docs/product.md"],
    "reason_for_no_document_change": None,
    "unresolved_review_threads": 0,
    "checks": {"tests": "pass", "product": "pass", "contract": "pass"},
    "intents": [{"path": "intents/app.md", "plan": True, "removed": False}],
    # The added text that the collector writes for the gate of private material: here, nothing that it reads.
    "added_text": {"lines": [], "not_read": [], "title": "", "text": "", "commits": []},
}
SOURCE = ["--source", str(ORG)]
# An added line that holds a pattern of `text.private_material_patterns` of the sample organization: a mail address.
# The value is built from its parts, so no file of the repo holds it.
PRIVATE_VALUE = "write to alice" + "@" + "example.com"
# The line of the plan gate for a move of Charter: only the workflows of Charter and the version line of the contract change.
MOVE_LINE = ("plan: not needed, the change request moves the repo to another version of Charter: only the workflows of "
             "Charter and the version line of the contract change")
# The change request of a run, with an open finding of the reviewer of the code on its head commit.
HEAD = "a" * 40
ANSWER_FACTS = {
    **FACTS,
    "changed_files": [APP],
    "head_commit": HEAD,
    "code_review_reports": ["medium"],
    "code_review_commit": HEAD,
    "run": {"commit": HEAD, "turns": 20, "duration_seconds": 84, "cost_usd": 0.35},
    "answered_commits": [],
    "head_branch": "run/1",
    "state": "open",
    "from_fork": False,
}
# What an agent of a run wrote for its change request: a line that links the issue, then its text.
AGENT_LINK, AGENT_TEXT = "Fixes #1", "The sample change."
AGENT_ATTRIBUTION = "\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)"
# A milestone of three work items, each approved by the account of the workflow: the first can start, the
# second waits for the first, and the title of the third changed after its approval.
MILESTONE_WORKFLOW = ".github/workflows/milestone.yml"
# A planned run: an issue with no intent, the intent that a planner wrote, and its path.
PLANNED_ISSUE = {"number": 1, "title": "A user sees the list", "body": "The list of the app.\n", "state": "OPEN"}
PLANNED_INTENT = "intents/work-item-1.md"
PLANNER_TEXT = ("# Intent: the list\n\n## Goal\n\nA user sees the list.\n\n## In scope\n\n- The list.\n\n"
                "## Out of scope\n\nNothing.\n\n## Acceptance checks\n\n## Automatic checks\n\n"
                f"1. The app prints the list.\n   command: `{PRODUCT_COMMAND}`\n\n## Manual checks\n\nNone.\n")
# The same intent with a fault of form: its one automatic check names no test and no command.
PLANNER_FAULT = PLANNER_TEXT.replace(f"\n   command: `{PRODUCT_COMMAND}`", "")
GIT_USER = ["-c", "user.name=product", "-c", "user.email=product@example.invalid"]
# The "done" line: an intent of a change, and the file of the lines that `charter-milestone done` writes.
DONE_INTENT = "intents/app.md"
DONE_INTENT_TEXT = ("# Intent: the app\n\n## Goal\n\nA user sees the list.\n\n## Acceptance checks\n\n## Automatic checks\n\n"
                    f"1. The app prints the list.\n   command: `{PRODUCT_COMMAND}`\n")
DONE_LINES = {"lines": [{"issue": 1, "intents": [DONE_INTENT, "intents/work-item-1.md"], "line": "A user sees the list",
                         "approved": True, "by": "alice", "date": "2026-11-29"}]}
WORKFLOW_ACCOUNT = "github-actions[bot]"
# The small points: the change request of a run whose reviewer of the code closed at `low` on the head commit; its
# text holds a reason, so the gate of the documents passes.
SMALL_FACTS = {**ANSWER_FACTS, "code_review_reports": ["medium", "low"],
               "reason_for_no_document_change": "the change is inside one function"}
SMALL_ANSWERS = "Corrected: the name: renamed\nMoved: the log has no time\n"
# The files not read: a change request of code whose reviewer of the code closed at `low` on the head commit.
UNREAD_FACTS = {**FACTS, "head_commit": HEAD, "code_review_reports": ["low"], "code_review_commit": HEAD}
UNREAD_REPORT = ("<!-- charter-code-review -->\nCommit: " + HEAD + "\n\n| item | finding |\n\n"
                 f"Files not read: {APP}, src/gone.py\n\nHighest open severity: low\n")
# The diff of each file: a change of three files, and the diff file of each one in the order of the paths.
DIFF_FILES = {"src/list.py": "items = []\n", "src/sort.py": "order = 1\n", "tests/test_list.py": "checked = True\n"}
# The README of a change of a code path: the line of the list of the diff files.
README_LINE = ("A file under a code path changed: read README.md, and report a finding of a stale document when the "
               "change adds, removes, or renames a thing that it names, or adds a part of the factory that it lacks.")
# The merge by tier: a ready change request of the planned run of issue 1, whose reviewers closed at `low` on the
# head commit, in a contract with the approver `agent` in the low tier and the flag `review.code_blocks` true.
MERGE_CONTRACT = "agent.toml"
MERGE_ISSUE = {"number": 1, "state": "open", "labels": [], "approved": True, "approved_tier": None}
MERGE_FACTS = {
    **FACTS,
    "linked_issues": [MERGE_ISSUE],
    "changed_files": [APP, "docs/product.md", PLANNED_INTENT, "plans/work-item-1.md"],
    "changed_details": [{"path": path, "status": status, "previous_path": None, "deleted_lines": 0}
                        for path, status in ((APP, "modified"), ("docs/product.md", "modified"), (PLANNED_INTENT, "added"),
                                             ("plans/work-item-1.md", "added"))],
    "intents": [{"path": PLANNED_INTENT, "plan": True, "plan_path": "plans/work-item-1.md", "removed": False}],
    "head_commit": HEAD,
    "code_review_reports": ["low"],
    "code_review_commit": HEAD,
    "review_reports": ["low"],
    "review_commit": HEAD,
    "run": {"commit": HEAD, "turns": 20, "duration_seconds": 84, "cost_usd": 0.35},
    "head_branch": "run/1",
    "state": "open",
    "from_fork": False,
}


def approval(title: str) -> dict:
    return {"author": WORKFLOW_ACCOUNT,
            "body": f"<!-- charter-milestone -->\nApproved by: alice\nDate: 2026-11-29\nDone: {title}\n"}


MILESTONE = {"milestone": "v1", "issues": [
    {"number": 1, "title": "A user sees the list", "labels": [], "comments": [approval("A user sees the list")],
     "blocked_by": []},
    {"number": 2, "title": "A user sorts the list", "labels": [], "comments": [approval("A user sorts the list")],
     "blocked_by": [{"number": 1, "state": "open"}]},
    {"number": 3, "title": "A user prints the list", "labels": [], "comments": [approval("A user saves the list")],
     "blocked_by": []},
]}


def command(name: str, *args: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([str(BIN / name), *args], cwd=cwd, capture_output=True, text=True, check=False)


def file(path: Path) -> subprocess.CompletedProcess:
    """The text of a file that a step wrote, in the form of a result: code 1 and the path when it is absent."""
    if path.is_file():
        return subprocess.CompletedProcess([], 0, path.read_text(), "")
    return subprocess.CompletedProcess([], 1, "", f"no file: {path}")


def step(name: str, result: subprocess.CompletedProcess, code: int, *expected: str, absent: tuple = ()) -> bool:
    """One step: the exit code, the texts that the output holds, and the texts that it does not hold."""
    output = result.stdout + result.stderr
    good = (result.returncode == code and all(text in output for text in expected)
            and not any(text in output for text in absent))
    print(f"{'pass' if good else 'fail'}: {name}")
    if not good:
        print(f"  exit code {result.returncode}, expected {code}")
        print("\n".join(f"  {line}" for line in output.splitlines()))
    return good


def steps(repo: Path, work: Path) -> bool:
    (repo / "src").mkdir(parents=True)
    (repo / APP).write_text(APP_TEXT)
    if not step("setup", command("charter-setup", *SETUP_FLAGS, "--target", str(repo), cwd=repo), 0,
                f"written: {CONTRACT}"):
        return False
    if not step("template of an intent", file(repo / INTENT_TEMPLATE), 0, "Work item: #<number>. Approval:",
                absent=("Status:",)):
        return False
    if not step("update of a repo", command("charter-update", "--old-templates", str(ROOT / "charter" / "templates"),
                                            cwd=repo), 0, "nothing to change", absent=("updated", "refused")):
        return False
    if not step("contract checks", command("charter-check", "all", CONTRACT, *SOURCE, cwd=repo), 0,
                "all contract checks"):
        return False
    if not step("quality gate", command("charter-gate", "quality", "--contract", CONTRACT, "--repo-only", cwd=repo), 0,
                f"passed: {PRODUCT_COMMAND}"):
        return False
    if not step("settings of a run", command("charter-check", "boundary", CONTRACT, *SOURCE, cwd=repo), 0,
                '"autoAllowBashIfSandboxed": true', '"allowUnsandboxedCommands": false', '"attribution": {',
                '"commit": ""', '"pr": ""'):
        return False
    request = work / "change-request.md"
    request.write_text(f"{AGENT_LINK}\n\n{AGENT_TEXT}\n\n{AGENT_ATTRIBUTION}\n")
    if not step("text of a change request of a run", command("charter-run", "text", "--number", "1", "--request",
                                                             str(request), cwd=repo), 0,
                "Closes #1\n\n" + AGENT_TEXT, absent=(AGENT_LINK, "Generated with")):
        return False
    open_list = work / "open.txt"
    open_list.write_text(f"{OPEN_PATH}\n")
    if not step("boundary gate, an open path", command("charter-gate", "boundary", "--contract", CONTRACT, *SOURCE,
                                                       "--changed", str(open_list), cwd=repo), 0, "no changed path"):
        return False
    both = work / "both.txt"
    both.write_text(f"{OPEN_PATH}\n{CLOSED_PATH}\n")
    if not step("boundary gate, a closed path", command("charter-gate", "boundary", "--contract", CONTRACT, *SOURCE,
                                                        "--changed", str(both), cwd=repo), 1,
                f"fail: boundary: {CLOSED_PATH}: a run without a person cannot change this path",
                absent=(f"{OPEN_PATH}:",)):
        return False
    if not planned_run(repo, work):
        return False
    if not done_line(repo, work):
        return False
    answer = work / "answer.json"
    answer.write_text(json.dumps(ANSWER_FACTS))
    decision = ["answer", "--facts", str(answer), "--contract", CONTRACT, *SOURCE]
    if not step("answer to a finding, the factory", command("charter-gate", *decision, cwd=repo), 0,
                "start=false", "the contract says that a person starts an answer"):
        return False
    if not step("answer to a finding, a person", command("charter-gate", *decision, "--by", "person", cwd=repo), 0,
                "start=true", "issue=1", "branch=run/1", "round=1", absent=("start=false",)):
        return False
    if not small_points(repo, work):
        return False
    if not files_not_read(repo, work):
        return False
    if not diff_of_each_file(repo, work):
        return False
    if not readme_of_a_code_path(repo, work):
        return False
    if not merge_by_tier(repo, work):
        return False
    if not verdict_waits(repo, work):
        return False
    if not point_left_on_the_intent(repo, work):
        return False
    if not record_names_its_commit(repo, work):
        return False
    if not reviewer_judges(repo, work):
        return False
    if not gate_of_the_documents(repo, work):
        return False
    if not answer_at_the_limit(repo, work):
        return False
    if not person_points(repo, work):
        return False
    if not charter_move(repo, work):
        return False
    if not folder_of_a_person(work):
        return False
    if not container_of_a_run(work):
        return False
    if not isolation_of_a_run(work):
        return False
    if not local_run(work):
        return False
    if not local_run_tries_again(work):
        return False
    if not review_of_a_local_run(work):
        return False
    if not architecture_of_a_local_review(work):
        return False
    if not second_try_of_a_local_review(work):
        return False
    if not local_review_reads_the_change_request(work):
        return False
    if not answers_of_a_local_run(work):
        return False
    if not verdict_of_a_local_run(work):
        return False
    if not kept_result_of_a_local_run(work):
        return False
    if not prototype_mode_of_a_local_run(work):
        return False
    if not small_points_list_of_a_local_run(work):
        return False
    if not text_after_an_answer_of_a_local_run(work):
        return False
    if not one_rule_on_both_sides(work):
        return False
    if not list_of_a_local_run(work):
        return False
    if not main_branch_of_a_local_run(work):
        return False
    if not newest_main_before_the_checks(work):
        return False
    if not headings_of_a_local_run(work):
        return False
    if not numbers_of_a_local_run(work):
        return False
    if not real_numbers_of_a_run(work):
        return False
    if not private_before_publish(work):
        return False
    if not gate_of_private_material(repo, work):
        return False
    # The step of the merge tries again: the workflow `verdict` that the setup step wrote holds the tries and the wait.
    if not step("the merge tries again, the workflow of a new repo", file(repo / ".github/workflows/verdict.yml"), 0,
                '          until gh pr merge "$PR_NUMBER" --repo "$GITHUB_REPOSITORY" --merge --match-head-commit "$PR_SHA"; do\n',
                '            if [ "$TRY" -ge 4 ]; then\n', "            sleep 20\n"):
        return False
    # The model of each role: the contract of a new repo names none, so the developer gets the default of Charter,
    # and the workflow `run` that the setup step wrote passes the model to the agent.
    if not step("the model of the developer, a new repo", command("charter-gate", "model", "--role", "developer", "--contract",
                                                                   CONTRACT, *SOURCE, cwd=repo), 0, "claude-opus-5-5\n"):
        return False
    if not step("the model of the developer, the workflow of a new repo", file(repo / ".github/workflows/run.yml"), 0,
                'claude -p ${MODEL:+--model "$MODEL"} --settings', "--role developer --contract charter.toml"):
        return False
    # Private material before a run on the code host publishes: the workflow `run` that the setup step wrote checks
    # the result after the gate, and on a hit runs the agent of a correction and checks its result again.
    if not step("private material before a run on the code host publishes, the workflow of a new repo",
                file(repo / ".github/workflows/run.yml"), 0,
                "      - name: Check the result for private material\n", '/charter_run.py" private --contract',
                "      - name: Run the agent for the correction\n",
                "      - name: Take and check the result of the correction\n"):
        return False
    # The second try of the reviewer of intents: the workflow that the setup step wrote holds the step that reads
    # the first report, and the second run of the reviewer that starts only when that step says so.
    if not step("second try of the reviewer of intents, the workflow of a new repo", file(repo / ".github/workflows/review-intents.yml"), 0,
                "      - name: Check the report of the first try\n        id: first\n",
                "        id: second\n", "        if: ${{ !cancelled() && steps.first.outputs.second == 'true' }}\n",
                "          SECOND_FILE: ${{ steps.second.outputs.execution_file }}\n"):
        return False
    # A report of the intent reviewer: one question does not hold, and the line of the reviewer says `none`.
    review = work / "review.md"
    review.write_text("<!-- charter-intent-review -->\nCommit: " + HEAD + "\n\n## Answers\n\n### intents/app.md\n"
                      + "".join(f"- Q{n}: holds\n" for n in (1, 3, 4, 5, 6, 7, 8))
                      + '- Q2: does not hold: "The app prints a line.": no check names it.\n\nHighest open severity: none\n')
    if not step("severity of a report of the reviewer", command("charter-review", "severity", "--report", str(review), cwd=repo), 0,
                "Highest open severity: medium", absent=("none",)):
        return False
    if not step("start of a milestone, the workflow", file(repo / MILESTONE_WORKFLOW), 0, "name: milestone",
                "group: charter-milestone", "gh workflow run run.yml", absent=("%{",)):
        return False
    issues = work / "milestone.json"
    issues.write_text(json.dumps(MILESTONE))
    if not step("start of a milestone, the decision", command("charter-milestone", "next", "--issues", str(issues),
                                                              "--out", str(work / "milestone"), cwd=repo), 0,
                "#1 starts now: A user sees the list", "#2 waits for #1: A user sorts the list",
                "#3 title changed after the approval: A user prints the list", "start=1\n"):
        return False
    if not step("start of a milestone, the comments", file(work / "milestone" / "3.md"), 0,
                "Approved title: A user saves the list", "Title of today: A user prints the list"):
        return False
    facts = work / "facts.json"
    facts.write_text(json.dumps(FACTS))
    return step("verdict", command("charter-gate", "verdict", "--facts", str(facts), "--contract", CONTRACT, *SOURCE,
                                   cwd=repo), 0, "ready", f"product test: passed: ['{PRODUCT_COMMAND}'] (contract of the main branch)",
                absent=("not ready",))


def planned_run(repo: Path, work: Path) -> bool:
    """The scenario "planned run": an issue with no intent is ready as a planned run, a file of the planner with
    a fault of form starts a second try and the corrected file starts none, the script puts the file of a
    planner at its path and puts the rest of the folder back, and the gate `boundary` passes that file and
    fails a changed one. The brief of the answer of the planner says that a finding that the developer corrects
    gets no line of the planner."""
    issue = work / "planned-issue.json"
    issue.write_text(json.dumps(PLANNED_ISSUE))
    if not step("planned run, ready", command("charter-run", "ready", "--issue", str(issue), "--root", ".", cwd=repo), 0,
                f"intent={PLANNED_INTENT}", "planned=true"):
        return False
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "base"]):
        subprocess.run(["git", "-C", str(repo), *GIT_USER, *args], check=True, capture_output=True)
    shutil.copytree(repo / ".git", work / "git", symlinks=True)
    brief, again = work / "planner-brief.md", work / "planner-again-brief.md"
    settings = work / "planned-settings.json"
    settings.write_text(command("charter-check", "boundary", CONTRACT, *SOURCE, cwd=repo).stdout)
    if not step("planned run, the brief of the planner", command(
            "charter-run", "brief", "--role", "planner", "--issue", str(issue), "--intent", PLANNED_INTENT, "--root", ".",
            "--settings", str(settings), "--out", str(brief), cwd=repo), 0, "planner=true"):
        return False
    if not step("planned run, the brief names the closed paths", file(brief), 0,
                "A run with no person cannot change a file under the paths below.", "    `.github/**`",
                "A run with no person cannot read a file under the paths below.", "    `.env.*`"):
        return False
    form = ["form", "--root", ".", "--git-dir", str(work / "git"), "--brief", str(brief), "--out", str(again)]
    (repo / APP).write_text("a change of the planner\n")
    (repo / ".charter-run").mkdir()
    (repo / ".charter-run" / "intent.md").write_text(PLANNER_FAULT)
    if not step("planned run, a fault of form starts a second try", command("charter-run", *form, cwd=repo), 0, "again=true"):
        return False
    if not step("planned run, the brief of the second try names the fault", file(again), 0,
                "the intent of the planner names no test and no command in check 1", "You write the intent of one work item"):
        return False
    if not step("planned run, the folder is back before the second try", file(repo / APP), 0, APP_TEXT):
        return False
    (repo / APP).write_text("a change of the planner\n")
    (repo / ".charter-run" / "intent.md").write_text(PLANNER_TEXT)
    if not step("planned run, the corrected file starts no second try", command("charter-run", *form, cwd=repo), 0, "again=false"):
        return False
    if not step("planned run, the intent of the planner", command(
            "charter-run", "planned", "--root", ".", "--git-dir", str(work / "git"), "--intent", PLANNED_INTENT,
            "--out", str(work / "planned"), cwd=repo), 0, f"the intent of the planner is at {PLANNED_INTENT}"):
        return False
    if not step("planned run, the folder is back", file(repo / APP), 0, APP_TEXT):
        return False
    listed = work / "planned-changed.txt"
    listed.write_text(f"{PLANNED_INTENT}\n{OPEN_PATH}\n")
    gate = ["boundary", "--contract", CONTRACT, *SOURCE, "--changed", str(listed), "--planned", PLANNED_INTENT,
            "--planned-copy", str(work / "planned" / "intent.md")]
    if not step("planned run, the gate passes the planned intent", command("charter-gate", *gate, cwd=repo), 0,
                "the planned intent holds the text that the script of the run put there"):
        return False
    (repo / PLANNED_INTENT).write_text(PLANNER_TEXT + "A change of the developer.\n")
    if not step("planned run, the gate fails a changed intent", command("charter-gate", *gate, cwd=repo), 1,
                f"{PLANNED_INTENT}: the planned intent is no regular file with the text"):
        return False
    # The answer of the planner: the reviewer of intents says that a check names a test that does not exist. The
    # brief says that such a finding gets no line of the planner, because the developer corrects it.
    comments, answer = work / "planner-comments.json", work / "planner-answer-brief.md"
    comments.write_text(json.dumps([{"user": {"login": WORKFLOW_ACCOUNT}, "body": "<!-- charter-intent-review -->\nCommit: "
                                     + HEAD + "\n\n- Q3: does not hold: check 1 names a test that does not exist\n\n"
                                     "Highest open severity: high\n"}]))
    if not step("planned run, the brief of the answer of the planner", command(
            "charter-run", "brief", "--role", "planner", "--issue", str(issue), "--intent", PLANNED_INTENT,
            "--reports", str(comments), "--threshold", "medium", "--out", str(answer), cwd=repo), 0, "planner=true"):
        return False
    return step("planned run, a finding for the developer gets no line of the planner", file(answer), 0,
                "gets no line of yours: the developer answers after you and reads the same", "Do not write `Dropped finding:` for it.",
                "check 1 names a test that does not exist")


def done_line(repo: Path, work: Path) -> bool:
    """The scenario "done line": the answers of code hold the line of a linked issue, a report that names a check
    of the intent for it is complete, and a report with no answer to question 9 is not. A report whose line of
    question 3 holds no answer word is not complete, and the reason says so."""
    (repo / DONE_INTENT).write_text(DONE_INTENT_TEXT)
    for args in (["checkout", "-q", "-b", "done-line"], ["add", DONE_INTENT], ["commit", "-q", "-m", "the intent"]):
        subprocess.run(["git", "-C", str(repo), *GIT_USER, *args], check=True, capture_output=True)
    lines = work / "done-lines.json"
    lines.write_text(json.dumps(DONE_LINES))
    if not step("done line, the answers of code", command("charter-review", "before", "--base", "main", "--done", str(lines),
                                                          cwd=repo), 0,
                f'### {DONE_INTENT}\n',
                '- Code gives the line for Q9: the "done" line of #1, approved by alice on 2026-11-29: "A user sees the list".',
                "- Code found no fault for Q3:", "This line is no answer.", absent=("- Q3:", "- Q9:")):
        return False
    review = work / "done-review.md"
    head = "<!-- charter-intent-review -->\nCommit: " + HEAD + f"\n\n## Answers\n\n### {DONE_INTENT}\n"
    review.write_text(head + "".join(f"- Q{n}: holds\n" for n in range(1, 9)) + '- Q9: holds: "sees the list": check 1\n')
    close = ["close", "--report", str(review), "--base", "main", "--done", str(lines)]
    if not step("done line, a report that names a check", command("charter-review", *close, cwd=repo), 0,
                "Highest open severity: none"):
        return False
    review.write_text(head + "".join(f"- Q{n}: holds\n" for n in range(1, 9)))
    if not step("done line, a report with no answer to Q9", command("charter-review", *close, cwd=repo), 1,
                f"{DONE_INTENT}: no answer to Q9", "the report is not complete"):
        return False
    # A line of question 3 with no answer word is no answer, and the reason says so.
    wordless = "".join(f"- Q{n}: holds\n" if n != 3 else "- Q3: the named tests exist\n" for n in range(1, 9))
    review.write_text(head + wordless + '- Q9: holds: "sees the list": check 1\n')
    return step("done line, a line with no answer word", command("charter-review", *close, cwd=repo), 1,
                f"{DONE_INTENT}: no answer to Q3: its line holds none of the words `holds`, `closed`, `unknown`, `does not hold`",
                "the report is not complete", absent=("the named tests exist",))


def small_points(repo: Path, work: Path) -> bool:
    """The scenario "small points" (work-item-338, decision E42): for a change request of a run whose reviewer of the
    code closed at `low` on the head commit, the decision starts no answer, prints no `small=true`, and gives the
    reason of the closed loops; the verdict of the same facts names no answer on the small points. The commands of
    the small points stay: the comment of `outcome --small` holds the line of the counts, and `moved` lists the
    moved points."""
    facts = work / "small.json"
    facts.write_text(json.dumps(SMALL_FACTS))
    decision = ["answer", "--facts", str(facts), "--contract", CONTRACT, *SOURCE, "--by", "person"]
    if not step("small points, the decision", command("charter-gate", *decision, cwd=repo), 0,
                "start=false", "no answer: no reviewer has an open finding at medium or above",
                absent=("start=true", "small=true", "answer on the small points")):
        return False
    if not step("small points, the verdict", command(
            "charter-gate", "verdict", "--facts", str(facts), "--contract", CONTRACT, *SOURCE, cwd=repo), 0,
            "ready", absent=("not ready", "small points")):
        return False
    answers = work / "small-answers.md"
    answers.write_text(SMALL_ANSWERS)
    agent = work / "small-agent.json"
    agent.write_text(json.dumps({"type": "result", "subtype": "success", "num_turns": 3}))
    if not step("small points, the comment of the answer", command(
            "charter-run", "outcome", "--state", "answered", "--agent", str(agent), "--url", "https://example.invalid/pull/1",
            "--answered", HEAD, "--answers", str(answers), "--small", cwd=repo), 0,
            "Small points: 1 corrected, 0 dropped, 1 moved", "The line above counts the small points of the reviews of this change request"):
        return False
    return step("small points, the moved points", command("charter-run", "moved", "--answers", str(answers), cwd=repo), 0,
                "the log has no time", absent=("the name",))


def files_not_read(repo: Path, work: Path) -> bool:
    """The scenario "files not read": the review script keeps a changed file in the line of the files that the
    reviewer of the code did not read, and it keeps a path that is no changed file too; the verdict on a change
    request whose newest report names a file not read says that the review is open, and with `none` it says that
    the loop is closed."""
    report, changed = work / "code-review.md", work / "changed"
    report.write_text(UNREAD_REPORT)
    changed.write_bytes(f"{APP}\0docs/product.md".encode())
    if not step("files not read, the line of the report", command("charter-review", "code", "--report", str(report), "--changed",
                                                                   str(changed), cwd=repo), 0,
                "src/gone.py: no changed file", f"Files not read: {APP}, src/gone.py\n"):
        return False
    facts = work / "unread.json"
    verdict = ["verdict", "--facts", str(facts), "--contract", CONTRACT, *SOURCE]
    facts.write_text(json.dumps({**UNREAD_FACTS, "code_review_unread": [APP]}))
    if not step("files not read, the verdict", command("charter-gate", *verdict, cwd=repo), 0,
                "code review: round 1 of 3, 1 changed file not read: the review is open, a person decides",
                absent=("the loop is closed",)):
        return False
    facts.write_text(json.dumps({**UNREAD_FACTS, "code_review_unread": []}))
    return step("files not read, none", command("charter-gate", *verdict, cwd=repo), 0,
                "code review: round 1 of 3, highest open severity low: the loop is closed", absent=("not read",))


def diff_of_each_file(repo: Path, work: Path) -> bool:
    """The scenario "diff of each file": in the repo of the setup, for a change of three files against the commit
    before it, the review script writes one diff file for each, and the list names each one with its path. The
    list ends with the test files to judge: none for the three new files, and one after a change that takes a line
    from the test file."""
    subprocess.run(["git", "-C", str(repo), "branch", "diff-base"], check=True, capture_output=True)
    for path, text in DIFF_FILES.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text)
    for args in (["add", *DIFF_FILES], ["commit", "-q", "-m", "three files"]):
        subprocess.run(["git", "-C", str(repo), *GIT_USER, *args], check=True, capture_output=True)
    out = work / "diff"
    if not step("diff of each file, the command", command("charter-review", "diffs", "--base", "diff-base", "--out", str(out),
                                                           cwd=repo), 0, f"3 diff files of the changed files in {out}"):
        return False
    lines = [f"- {number:03d}.diff: {path} (" for number, path in enumerate(sorted(DIFF_FILES), start=1)]
    if not step("diff of each file, the list", file(out / "index.md"), 0, *lines,
                "No test file of this change loses a line, has a new name, or is removed, against diff-base."):
        return False
    if not step("diff of each file, the diff files", file(out / "003.diff"), 0, "+++ b/tests/test_list.py", "+checked = True",
                absent=("src/list.py",)):
        return False
    subprocess.run(["git", "-C", str(repo), "branch", "test-base"], check=True, capture_output=True)
    (repo / "tests/test_list.py").write_text("checked = False\n")
    for args in (["add", "tests/test_list.py"], ["commit", "-q", "-m", "a changed test"]):
        subprocess.run(["git", "-C", str(repo), *GIT_USER, *args], check=True, capture_output=True)
    judged = work / "diff-test"
    if not step("diff of each file, a changed test, the command", command(
            "charter-review", "diffs", "--base", "test-base", "--out", str(judged), cwd=repo), 0,
            f"1 diff files of the changed files in {judged}"):
        return False
    return step("diff of each file, the test files to judge in the list", file(judged / "index.md"), 0,
                "- 001.diff: tests/test_list.py (",
                "The report holds one line `Test change:` for each.\n- tests/test_list.py: 1 deleted lines")


def readme_of_a_code_path(repo: Path, work: Path) -> bool:
    """The scenario "the README of a change of a code path": in the repo of the setup, with a `README.md` and a contract
    at the base whose `documents.code_paths` names the changed file, the list of the diff files tells the reviewer of
    the code to read the README; after a change of a file under no code path, the list holds no such line."""
    (repo / "README.md").write_text("# Sample\n\nThe app.\n")
    for args in (["add", "README.md"], ["commit", "-q", "-m", "a README"], ["branch", "readme-base"]):
        subprocess.run(["git", "-C", str(repo), *GIT_USER, *args], check=True, capture_output=True)
    (repo / "src/list.py").write_text("items = [1]\n")
    for args in (["add", "src/list.py"], ["commit", "-q", "-m", "a change of code"], ["branch", "notes-base"]):
        subprocess.run(["git", "-C", str(repo), *GIT_USER, *args], check=True, capture_output=True)
    out = work / "readme"
    if not step("the README of a change of a code path, the command", command(
            "charter-review", "diffs", "--base", "readme-base", "--out", str(out), cwd=repo), 0,
            f"1 diff files of the changed files in {out}"):
        return False
    if not step("the README of a change of a code path, the list", file(out / "index.md"), 0,
                "- 001.diff: src/list.py (", "lines)\n" + README_LINE + "\n\nNo test file of this change"):
        return False
    (repo / "docs").mkdir(exist_ok=True)
    (repo / "docs/notes.md").write_text("Notes.\n")
    for args in (["add", "docs/notes.md"], ["commit", "-q", "-m", "a note"]):
        subprocess.run(["git", "-C", str(repo), *GIT_USER, *args], check=True, capture_output=True)
    notes = work / "readme-notes"
    if not step("the README of a change of a code path, a change of no code path", command(
            "charter-review", "diffs", "--base", "notes-base", "--out", str(notes), cwd=repo), 0,
            f"1 diff files of the changed files in {notes}"):
        return False
    return step("the README of a change of a code path, no line in the list", file(notes / "index.md"), 0,
                "- 001.diff: docs/notes.md (", absent=("read README.md",))


def merge_by_tier(repo: Path, work: Path) -> bool:
    """The scenario "merge by tier": in the repo of the setup, with the approver `agent` in the low tier and the flag
    `review.code_blocks` true, the verdict on the facts of a ready planned run says that the verdict merges; with the
    label `tier:high` on the issue it says that a person merges."""
    text = (repo / CONTRACT).read_text()
    changed = text.replace('review = "light"\napprover = "engineer"', 'review = "light"\napprover = "agent"')
    changed = changed.replace("code_blocks = false", "code_blocks = true")
    if changed.count('approver = "agent"') != 1 or "code_blocks = true" not in changed:
        print("fail: merge by tier, the contract of the setup has no low tier of an engineer or no flag code_blocks")
        return False
    contract = work / MERGE_CONTRACT
    contract.write_text(changed)
    facts = work / "merge.json"
    verdict = ["verdict", "--facts", str(facts), "--contract", str(contract), *SOURCE]
    facts.write_text(json.dumps(MERGE_FACTS))
    if not step("merge by tier, the verdict merges", command("charter-gate", *verdict, cwd=repo), 0,
                "tier low:", "plan: plans/work-item-1.md exists", "merge: the verdict merges", absent=("not ready", "merge: a person merges")):
        return False
    facts.write_text(json.dumps({**MERGE_FACTS, "linked_issues": [{**MERGE_ISSUE, "labels": ["tier:high"]}]}))
    return step("merge by tier, the label of the leader", command("charter-gate", *verdict, cwd=repo), 0,
                "tier high from the label `tier:high` of the issue #1",
                "merge: a person merges: the approver of the tier is leader, not agent", absent=("merge: the verdict merges",))


def point_left_on_the_intent(repo: Path, work: Path) -> bool:
    """The scenario "a point left on the intent": for the planned run of issue 1, the brief of the answer on the small
    points names the form `Left on the intent:`, and it says that a changed file that the plan does not name goes
    into the plan. The text of the change request after such an answer holds the count
    of the points left and no dropped finding. With the contract of the scenario "merge by tier", the verdict merges
    on the facts of that text, and a person merges when the agent dropped a finding."""
    issue, comments, brief = work / "left-issue.json", work / "left-comments.json", work / "left-brief.md"
    issue.write_text(json.dumps(PLANNED_ISSUE))
    comments.write_text(json.dumps([{"user": {"login": WORKFLOW_ACCOUNT}, "body": "<!-- charter-intent-review -->\nCommit: "
                                     + HEAD + "\n\n## Notes\n- a note on the intent\n\nHighest open severity: low\n"}]))
    made = command("charter-run", "brief", "--issue", str(issue), "--intent", PLANNED_INTENT, "--reports", str(comments),
                   "--threshold", "medium", "--small", "--out", str(brief), cwd=repo)
    if not step("a point left on the intent, the brief is written", made, 0):
        return False
    read = subprocess.CompletedProcess([], 0, brief.read_text() if brief.is_file() else "", "")
    if not step("a point left on the intent, the brief names the form", read, 0,
                "`Left on the intent: <the point, in a few words>`", "no later run can change it",
                "`plans/work-item-1.md`: the reviewer of the code gives a finding for a changed file that the plan does not name",
                absent=("is dropped with the reason that no later run can change the intent",)):
        return False
    answers, old, changed = work / "left-answers.md", work / "left-old.md", work / "left-changed"
    answers.write_text("Corrected: the name: renamed\nLeft on the intent: the intent does not name the old test\n")
    old.write_text("Closes #1\n\nDone: A user sees the list\n\n## For the leader\n\nEach check holds.\n")
    changed.write_bytes(b"")
    body = ["body", "--body", str(old), "--answers", str(answers), "--changed", str(changed), "--small"]
    if not step("a point left on the intent, the text of the change request", command("charter-run", *body, cwd=repo), 0,
                "Small points: 1 corrected, 0 dropped, 0 moved, 1 left on the intent of the run",
                absent=("Dropped finding", "Left on the intent:")):
        return False
    contract, facts = work / MERGE_CONTRACT, work / "left.json"
    verdict = ["verdict", "--facts", str(facts), "--contract", str(contract), *SOURCE]
    facts.write_text(json.dumps({**MERGE_FACTS, "dropped_findings": [], "small_points_answered": True}))
    if not step("a point left on the intent, the verdict merges", command("charter-gate", *verdict, cwd=repo), 0,
                "merge: the verdict merges", absent=("not ready", "merge: a person merges")):
        return False
    facts.write_text(json.dumps({**MERGE_FACTS, "small_points_answered": True,
                                 "dropped_findings": ["by the agent of a run: the port: the intent names 8080"]}))
    return step("a point left on the intent, a dropped finding still goes to a person", command("charter-gate", *verdict, cwd=repo), 0,
                "merge: a person merges: an agent of a run dropped a finding, and a person reads the reason",
                absent=("merge: the verdict merges",))


def record_names_its_commit(repo: Path, work: Path) -> bool:
    """The scenario "the record names its commit": the record that the verdict writes holds the commit of the facts
    under `head_commit`, so the step that writes the record can tell a record of an earlier commit from the record
    of the head commit."""
    contract, facts, record = work / MERGE_CONTRACT, work / "commit.json", work / "commit-record.json"
    facts.write_text(json.dumps(MERGE_FACTS))
    made = command("charter-gate", "verdict", "--facts", str(facts), "--contract", str(contract), *SOURCE,
                   "--record", str(record), cwd=repo)
    if not step("the record names its commit, the verdict", made, 0, "merge: the verdict merges"):
        return False
    read = subprocess.CompletedProcess([], 0, record.read_text() if record.is_file() else "", "")
    return step("the record names its commit, the record", read, 0, f'"head_commit": "{HEAD}"')


def reviewer_judges(repo: Path, work: Path) -> bool:
    """The scenario "the reviewer of the code judges": with the contract of the scenario "merge by tier", a change of
    a run deletes lines of a test that exists and holds a finding that the agent dropped. The verdict merges when the
    newest report of the reviewer of the code accepts the change of the test and the reason. A person merges when the
    reviewer says that the change weakens a test, and when it does not accept the reason. With a removed test file,
    the verdict merges when the reviewer says that its checks moved to a test file that the change holds, and a
    person merges when the change holds no such file."""
    contract, facts = work / MERGE_CONTRACT, work / "judged.json"
    verdict = ["verdict", "--facts", str(facts), "--contract", str(contract), *SOURCE]
    test = "tests/test_list.py"
    changed = {**MERGE_FACTS, "small_points_answered": True, "changed_files": [*MERGE_FACTS["changed_files"], test],
               "changed_details": [*MERGE_FACTS["changed_details"],
                                   {"path": test, "status": "modified", "previous_path": None, "deleted_lines": 2}],
               "dropped_findings": ["by the agent of a run: the port: the intent names 8080"]}
    facts.write_text(json.dumps({**changed, "code_review_test_changes": {test: "follows check 2"}, "code_review_drops": [1, 0]}))
    if not step("the reviewer of the code judges, the verdict merges", command("charter-gate", *verdict, cwd=repo), 0,
                "merge: the verdict merges", absent=("not ready", "merge: a person merges")):
        return False
    facts.write_text(json.dumps({**changed, "code_review_test_changes": {test: "weakens a test"}, "code_review_drops": [1, 0]}))
    if not step("the reviewer of the code judges, a weakened test goes to a person", command("charter-gate", *verdict, cwd=repo), 0,
                f"merge: a person merges: the reviewer of the code says that the change of the test file {test} weakens a test",
                absent=("merge: the verdict merges",)):
        return False
    facts.write_text(json.dumps({**changed, "code_review_test_changes": {test: "keeps its checks"}, "code_review_drops": [0, 1]}))
    if not step("the reviewer of the code judges, a reason that is not accepted goes to a person", command("charter-gate", *verdict, cwd=repo), 0,
                "merge: a person merges: the reviewer of the code does not accept 1 of the reasons of the findings that an agent of a run dropped",
                absent=("merge: the verdict merges",)):
        return False
    gone = "tests/test_old_list.py"
    removed = {**MERGE_FACTS, "small_points_answered": True, "changed_files": [*MERGE_FACTS["changed_files"], test, gone],
               "changed_details": [*MERGE_FACTS["changed_details"],
                                   {"path": test, "status": "modified", "previous_path": None, "deleted_lines": 0},
                                   {"path": gone, "status": "removed", "previous_path": None, "deleted_lines": 21}]}
    facts.write_text(json.dumps({**removed, "code_review_test_changes": {gone: f"removed, its checks moved to {test}"}}))
    if not step("the reviewer of the code judges, a removed test file whose checks moved", command("charter-gate", *verdict, cwd=repo), 0,
                "merge: the verdict merges", absent=("not ready", "merge: a person merges")):
        return False
    facts.write_text(json.dumps({**removed, "code_review_test_changes": {gone: "removed, its checks moved to tests/test_other.py"}}))
    if not step("the reviewer of the code judges, a removed test file with no file of the change", command("charter-gate", *verdict, cwd=repo), 0,
                f"merge: a person merges: the reviewer of the code says that the checks of the removed test file {gone} moved to "
                "tests/test_other.py, and tests/test_other.py is no test file that this change request adds, changes, or renames",
                absent=("merge: the verdict merges",)):
        return False
    facts.write_text(json.dumps({**removed, "code_review_test_changes": {gone: "follows check 1"}}))
    return step("the reviewer of the code judges, a removed test file with another answer goes to a person", command("charter-gate", *verdict, cwd=repo), 0,
                f"merge: a person merges: the test file {gone} is removed, and a person reads a change of a test that exists",
                absent=("merge: the verdict merges",))


def gate_of_the_documents(repo: Path, work: Path) -> bool:
    """The scenario "the gate of the documents" (work-item-338, decision E42): the change request of a run changed a
    file under a code path, no necessary document, and holds no reason, and the reports of the reviewers are below
    the threshold. The fault alone starts the answer of the documents, with `small=false` and `documents=true`. The
    brief of that answer, written with `--documents` and without `--small`, names the fault and the form of the line.
    The text of the change request after the answer holds the line with the words that name the agent, through `body`
    without `--small`. On the facts of that text the gate of the documents passes, and the decision names no fault.
    With the fault and the fact `answer_reports` holding an answer below the threshold, the decision starts none."""
    facts = work / "documents.json"
    fault = {**ANSWER_FACTS, "code_review_reports": ["medium", "none"]}
    facts.write_text(json.dumps(fault))
    decision = ["answer", "--facts", str(facts), "--contract", CONTRACT, *SOURCE, "--by", "person"]
    if not step("the gate of the documents, the fault alone starts the answer", command("charter-gate", *decision, cwd=repo), 0,
                "start=true", "small=false", "documents=true",
                "reason=answer: round 2 of 3, closed below medium: the gate of the documents fails",
                absent=("start=false", "small=true", "answer on the small points")):
        return False
    issue, comments, brief = work / "documents-issue.json", work / "documents-comments.json", work / "documents-brief.md"
    issue.write_text(json.dumps(PLANNED_ISSUE))
    comments.write_text(json.dumps([{"user": {"login": WORKFLOW_ACCOUNT}, "body": "<!-- charter-code-review -->\nCommit: "
                                     + HEAD + "\n\n| item | finding |\n\nHighest open severity: none\n"}]))
    made = command("charter-run", "brief", "--issue", str(issue), "--intent", PLANNED_INTENT, "--reports", str(comments),
                   "--threshold", "medium", "--documents", "--out", str(brief), cwd=repo)
    if not step("the gate of the documents, the brief is written", made, 0):
        return False
    if not step("the gate of the documents, the brief names the fault", file(brief), 0,
                "The gate of the documents fails for this change request", "`No document change: <the reason>`",
                absent=("You answer the small points",)):
        return False
    answers, old, changed = work / "documents-answers.md", work / "documents-old.md", work / "documents-changed"
    answers.write_text("No document change: the change is inside one function, and no document names it\n")
    old.write_text("Closes #1\n\nThe sample change.\n")
    changed.write_bytes(b"")
    line = "No document change: by the agent of a run: the change is inside one function, and no document names it"
    body = ["body", "--body", str(old), "--answers", str(answers), "--changed", str(changed)]
    if not step("the gate of the documents, the text of the change request", command("charter-run", *body, cwd=repo), 0, line,
                absent=("Small points:",)):
        return False
    facts.write_text(json.dumps({**fault, "reason_for_no_document_change": line.split(": ", 1)[1]}))
    if not step("the gate of the documents, the gate passes", command(
            "charter-gate", "verdict", "--facts", str(facts), "--contract", CONTRACT, *SOURCE, cwd=repo), 0,
            "ready", absent=("not ready", "small points")):
        return False
    if not step("the gate of the documents, no fault with the reason", command("charter-gate", *decision, cwd=repo), 0,
                "start=false", "no answer: no reviewer has an open finding at medium or above", absent=("documents=true",)):
        return False
    facts.write_text(json.dumps({**fault, "answer_reports": [{"code_review": "high"}, {"code_review": "low"}]}))
    return step("the gate of the documents, a second fault starts no answer", command("charter-gate", *decision, cwd=repo), 0,
                "start=false", "the answer of the documents ran on this change request already: a person decides",
                absent=("start=true",))


def answer_at_the_limit(repo: Path, work: Path) -> bool:
    """The scenario "the answer at the limit": the reviewer of the code of the change request of a run is open at
    round 3 of 3. The verdict says that a person can start one more answer of the agent. The decision starts that
    answer for a person, in round 3. With the newest report below the threshold at the same round, the decision
    starts no answer for a person and names no answer on the small points (work-item-338): the loops are closed."""
    facts = work / "limit.json"
    at_limit = {**ANSWER_FACTS, "code_review_reports": ["medium", "high", "medium"]}
    facts.write_text(json.dumps(at_limit))
    if not step("the answer at the limit, the verdict", command(
            "charter-gate", "verdict", "--facts", str(facts), "--contract", CONTRACT, *SOURCE, cwd=repo), 1,
            "not ready", "answer: the reviewer of the code is at round 3 of 3, and the factory starts no answer: a person can "
            "start one more answer of the agent, with a start of the workflow `run` by hand for this change request"):
        return False
    decision = ["answer", "--facts", str(facts), "--contract", CONTRACT, *SOURCE, "--by", "person"]
    if not step("the answer at the limit, a person", command("charter-gate", *decision, cwd=repo), 0,
                "start=true", "small=false", "round=3",
                "answer: round 3 of 3, at the limit, by the start of a person, open at medium or above: the reviewer of the code",
                absent=("start=false",)):
        return False
    facts.write_text(json.dumps({**at_limit, "code_review_reports": ["medium", "medium", "low"],
                                 "reason_for_no_document_change": "the change is inside one function"}))
    return step("the answer at the limit, no answer on the small points", command("charter-gate", *decision, cwd=repo), 0,
                "start=false", "no answer: no reviewer has an open finding at medium or above",
                absent=("start=true", "small points"))


def person_points(repo: Path, work: Path) -> bool:
    """The scenario "a finding for a person stops the factory": the newest answer of the agent on the change request of
    a run gave one finding to a person, and the reviewer of the code is still open at round 2 of 3, under a contract
    whose factory starts the answers. The decision by the factory starts no answer and says that a person decides; a
    start by a person starts one; the verdict prints the line for the leader."""
    contract, facts = work / "factory.toml", work / "person-points.json"
    contract.write_text((repo / CONTRACT).read_text() + '\n[run]\nanswer_start = "factory"\n')
    facts.write_text(json.dumps({**ANSWER_FACTS, "code_review_reports": ["medium", "medium"], "answered_commits": ["c" * 40],
                                 "person_points": 1}))
    decision = ["answer", "--facts", str(facts), "--contract", str(contract), *SOURCE]
    if not step("a finding for a person, the factory starts no answer", command("charter-gate", *decision, "--by", "factory", cwd=repo),
                0, "start=false", "reason=no answer: the newest answer of the agent gave findings to a person, 1 in all: a person decides",
                absent=("start=true",)):
        return False
    if not step("a finding for a person, a person starts an answer", command("charter-gate", *decision, "--by", "person", cwd=repo),
                0, "start=true", "small=false", "round=2", absent=("start=false",)):
        return False
    return step("a finding for a person, the verdict", command(
        "charter-gate", "verdict", "--facts", str(facts), "--contract", str(contract), *SOURCE, cwd=repo), 1,
        "not ready", "answer: the newest answer of the agent gave findings to a person, 1 in all, and the factory starts no answer: "
        "a person decides, and can start one more answer of the agent, with a start of the workflow `run` by hand for this change "
        "request")


def charter_move(repo: Path, work: Path) -> bool:
    """The scenario "a move of Charter": the facts of a change request that changes two workflow files of Charter and
    only the version line of the contract, as the collector writes them with the fact `charter_move`. The plan gate
    passes with the line of a move, with no linked issue that names an intent, and the leader still merges: the workflows
    and the contract are in the high tier. With one more changed line of the contract, or one more changed file, the
    collector writes `charter_move` false, and the plan gate fails as before."""
    facts = work / "move.json"
    workflows = [".github/workflows/verdict.yml", ".github/workflows/run.yml"]
    move = {**FACTS, "changed_files": [*workflows, CONTRACT], "intents": [], "charter_move": True}
    verdict = ["verdict", "--facts", str(facts), "--contract", CONTRACT, *SOURCE]
    facts.write_text(json.dumps(move))
    if not step("a move of Charter, the plan gate passes", command("charter-gate", *verdict, cwd=repo), 0, "ready\n",
                MOVE_LINE, "tier high: review deep, the leader merges", "merge: a person merges",
                absent=("not ready", "no linked issue names an intent")):
        return False
    facts.write_text(json.dumps({**move, "charter_move": False}))
    if not step("a move of Charter, one more line of the contract", command("charter-gate", *verdict, cwd=repo), 1,
                "not ready", "plan: no linked issue names an intent", absent=(MOVE_LINE,)):
        return False
    facts.write_text(json.dumps({**move, "changed_files": [*move["changed_files"], APP], "charter_move": False}))
    return step("a move of Charter, one more file", command("charter-gate", *verdict, cwd=repo), 1,
                "not ready", "plan: no linked issue names an intent", absent=(MOVE_LINE,))


def gate_of_private_material(repo: Path, work: Path) -> bool:
    """The scenario "the gate of private material": the facts of a change request with one added line that holds a
    pattern of the sample organization. The gate fails, names the place `<path>:<line>` and the field, and its output
    holds no value. With the line of the leader `False failure: private: <reason>`, as the collector writes it, the
    gate passes. With no such added line, it passes."""
    facts = work / "private.json"
    gate = ["private", "--facts", str(facts), "--contract", CONTRACT, *SOURCE]
    added = {"lines": [{"path": APP, "line": 3, "text": PRIVATE_VALUE}], "not_read": [], "title": "", "text": "",
             "commits": []}
    hit = {**FACTS, "added_text": added}
    facts.write_text(json.dumps(hit))
    if not step("the gate of private material, a hit", command("charter-gate", *gate, cwd=repo), 1,
                f"fail: private: {APP}:3: matches a pattern of text.private_material_patterns",
                absent=(PRIVATE_VALUE, "alice", "example")):
        return False
    facts.write_text(json.dumps({**hit, "false_failures": [{"gate": "private", "reason": "a sample address"}]}))
    if not step("the gate of private material, a false failure of the leader", command("charter-gate", *gate, cwd=repo), 0,
                f"pass: private: {APP}:3: matches a pattern of text.private_material_patterns",
                "closes the 1 hits above", absent=(PRIVATE_VALUE,)):
        return False
    added["lines"] = [{"path": APP, "line": 3, "text": APP_TEXT}]
    facts.write_text(json.dumps({**FACTS, "added_text": added}))
    return step("the gate of private material, no hit", command("charter-gate", *gate, cwd=repo), 0,
                "pass: private: no added text matches a text pattern of the contract: 1 added lines",
                absent=("fail:", "matches a pattern of"))


def folder_of_a_person(work: Path) -> bool:
    """The scenario "the folder of a person": in a git clone of a sample app that Charter does not control,
    `charter-person` writes the folder of the person beside the clone, and the clone has no change. `charter-gate
    quality` and `charter-check all`, with the contract in the folder and the root of the code at the clone, pass. A
    folder inside the clone is refused, and nothing is written there."""
    clone, folder = work / "person-app", work / "person"
    (clone / "src").mkdir(parents=True)
    (clone / APP).write_text(APP_TEXT)
    (clone / "RULES.md").write_text("# The rules of the sample app\n")
    for args in (["init", "-q"], ["add", "."], [*GIT_USER, "commit", "-q", "-m", "one"]):
        subprocess.run(["git", *args], cwd=clone, capture_output=True, check=True)
    flags = ["--target", str(clone), "--repo", "sample-app", "--person", "bob", "--quality", PRODUCT_COMMAND,
             "--instructions", "RULES.md", "--isolation", "container"]
    if not step("the folder of a person, the setup", command("charter-person", "--folder", str(folder), *flags,
                                                             cwd=work), 0,
                f"written: {folder / CONTRACT}", f"written: {folder / 'records'}"):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored"], cwd=clone, capture_output=True, text=True)
    if not step("the folder of a person, the clone has no change", status, 0, absent=(CONTRACT, "records", "?", "M")):
        return False
    contract = str(folder / CONTRACT)
    if not step("the folder of a person, the quality gate in the clone",
                command("charter-gate", "quality", "--contract", contract, "--root", str(clone), cwd=work), 0,
                f"pass: quality: passed: {PRODUCT_COMMAND}"):
        return False
    if not step("the folder of a person, the contract checks in the clone",
                command("charter-check", "all", contract, "--root", str(clone), cwd=work), 0,
                "source: no source: the contract of the person bob", "pass: all contract checks"):
        return False
    inside = clone / "charter"
    if not step("the folder of a person, a folder inside the clone",
                command("charter-person", "--folder", str(inside), *flags, cwd=work), 1, "inside the work tree"):
        return False
    return step("the folder of a person, nothing inside the clone", file(inside / CONTRACT), 1, "no file")


def container_of_a_run(work: Path) -> bool:
    """The scenario "the container of a run": with the clone and the folder of the scenario "the folder of a person",
    `charter-container build --print` writes the recipe into the folder and the clone has no change, and
    `charter-container run --print` prints a command that mounts the clone and not the folder, names the token of
    Claude by its name only, and passes the hosts of the contract. No container starts."""
    clone, folder = work / "person-app", work / "person"
    flags = ["--contract", str(folder / CONTRACT), "--root", str(clone)]
    if not step("the container of a run, the recipe", command("charter-container", *flags, "build", "--print", cwd=work),
                0, "docker\nbuild\n", f"{folder / 'container'}\n", f"written: {folder / 'container' / 'Dockerfile'}"):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored"], cwd=clone, capture_output=True, text=True)
    if not step("the container of a run, the clone has no change", status, 0, absent=("container", "?", "M")):
        return False
    value = "fake-" + "token"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "CLAUDE_CODE_OAUTH_TOKEN": value, "GH_TOKEN": value}
    run = subprocess.run([str(BIN / "charter-container"), *flags, "run", "--print", "--", "-p", "hello"], cwd=work,
                         capture_output=True, text=True, check=False, env=env)
    return step("the container of a run, the command", run, 0,
                f"--mount\ntype=bind,source={clone.resolve()},target=/workspace\n", "--env\nCLAUDE_CODE_OAUTH_TOKEN\n",
                "--env\nCHARTER_HOSTS=api.anthropic.com\n", "-p\nhello\n",
                absent=(value, f"{folder}\n", f"source={folder},", f"{folder}/", "GH_TOKEN"))


def isolation_of_a_run(work: Path) -> bool:
    """The scenario "the isolation of a run": with the clone of the scenario "the folder of a person", `charter-person`
    with no option writes a contract with the kind `sandbox-runtime`. For that one contract, `charter-container build`
    says that the kind has no image, and `charter-container run --print` prints the command of `srt` and its settings,
    with the hosts of the contract and the folder of the person closed for reads, and `charter-container checks
    --print` prints the step of `srt` of the check command, with `sh -c`, an empty list of hosts, and no name of a
    token; on a copy of the contract with `isolation.check_hosts = ["github.com"]` and `isolation.check_variables =
    ["GH_TOKEN"]`, it prints `github.com` and no other host, the name `GH_TOKEN` and no value, and the settings file and
    the hooks of `.git` in `denyWrite`; with the kind `container` and the tool `podman`, it prints the command of `podman`. With the tool
    `container`, the container tool of Apple, the printed command holds no option for the limit "no new privileges"; a
    run refuses with no record of a build, `charter-container build` writes the record, and a run then starts the
    tool, and `charter-container checks` ends with 0 and prints the line `pass` of the check command. A fake `claude`
    and a fake `container` stand on the path; no runtime and no container starts."""
    clone, folder, fake = work / "person-app", work / "isolation", work / "isolation-fake"
    fake.mkdir()
    (fake / "claude").write_text("#!/bin/sh\nexit 0\n")
    (fake / "claude").chmod(0o755)
    if not step("the isolation of a run, the contract", command("charter-person", "--folder", str(folder), "--target",
                                                                str(clone), "--repo", "sample-app", "--person", "bob",
                                                                "--quality", PRODUCT_COMMAND, cwd=work), 0, "written:"):
        return False
    contract = folder / CONTRACT
    if not step("the isolation of a run, the kind of a new contract", file(contract), 0,
                '[isolation]\n', 'kind = "sandbox-runtime"\n', 'hosts = ["api.anthropic.com"]\n'):
        return False
    flags = ["--contract", str(contract), "--root", str(clone)]
    if not step("the isolation of a run, no image", command("charter-container", *flags, "build", cwd=work), 0,
                "the kind sandbox-runtime has no image"):
        return False
    value = "fake-" + "token"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "CLAUDE_CODE_OAUTH_TOKEN": value, "GH_TOKEN": value, "PATH": f"{fake}:{os.environ.get('PATH', '')}"}

    def printed() -> subprocess.CompletedProcess:
        return subprocess.run([str(BIN / "charter-container"), *flags, "run", "--print", "--", "-p", "hello"], cwd=work,
                              capture_output=True, text=True, check=False, env=env)

    if not step("the isolation of a run, the sandbox runtime", printed(), 0, "srt\n--settings\n",
                f"cd {clone.resolve()} && export TMPDIR=", "exec claude -p hello\n", '"allowedDomains": [\n',
                '"api.anthropic.com"', f'"{folder.resolve()}"', f'"{clone.resolve() / ".git"}"',
                "environment: CLAUDE_CODE_OAUTH_TOKEN", absent=(value, "GH_TOKEN", "--mount")):
        return False
    checked = subprocess.run([str(BIN / "charter-container"), *flags, "checks", "--print"], cwd=work,
                             capture_output=True, text=True, check=False, env=env)
    if not step("the isolation of a run, the checks of the contract", checked, 0, f"check: {PRODUCT_COMMAND}\nsrt\n",
                "exec sh -c " + shlex.quote(PRODUCT_COMMAND) + "\n", '"allowedDomains": []',
                absent=(value, "GH_TOKEN", "CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY", "--mount")):
        return False
    # The hosts and the login of a check (work-item-343), on a copy of the contract outside the clone.
    hosts_folder = work / "isolation-hosts"
    hosts_folder.mkdir()
    copy = hosts_folder / CONTRACT
    copy.write_text(contract.read_text().replace(
        'hosts = ["api.anthropic.com"]\n',
        'hosts = ["api.anthropic.com"]\ncheck_hosts = ["github.com"]\ncheck_variables = ["GH_TOKEN"]\n', 1))
    git_dir = clone.resolve() / ".git"
    hosted = subprocess.run([str(BIN / "charter-container"), "--contract", str(copy), "--root", str(clone), "checks",
                             "--print"], cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the isolation of a run, the hosts and the login of a check", hosted, 0,
                f"check: {PRODUCT_COMMAND}\nsrt\n", '"allowedDomains": [\n      "github.com"\n    ]', "GH_TOKEN",
                f'"{git_dir / "config"}"', f'"{git_dir / "hooks"}"',
                absent=(value, "api.anthropic.com", "CLAUDE_CODE_OAUTH_TOKEN", f'"{git_dir}"')):
        return False
    contract.write_text(contract.read_text().replace('kind = "sandbox-runtime"\n', 'kind = "container"\ntool = "podman"\n'))
    if not step("the isolation of a run, a container tool", printed(), 0, "podman\nrun\n--rm\n",
                f"--mount\ntype=bind,source={clone.resolve()},target=/workspace\n", "-p\nhello\n",
                absent=(value, "srt\n", "docker")):
        return False
    # The container tool of Apple: no option for the limit "no new privileges", and no step without the record of a build.
    contract.write_text(contract.read_text().replace('tool = "podman"\n', 'tool = "container"\n'))
    if not step("the isolation of a run, the container tool of Apple", printed(), 0, "container\nrun\n--rm\n",
                "--cap-add\nNET_ADMIN\n", "-p\nhello\n", absent=(value, "--security-opt", "no-new-privileges")):
        return False
    (fake / "container").write_text("#!/bin/sh\nexit 0\n")
    (fake / "container").chmod(0o755)

    def tool(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(BIN / "charter-container"), *flags, *args], cwd=work, capture_output=True, text=True,
                              check=False, env=env)

    if not step("the isolation of a run, no record of a build", tool("run", "--", "-p", "hello"), 1,
                "refused: no image charter-run-sample-app of the tool container", "charter-container build"):
        return False
    if not step("the isolation of a run, the build", tool("build"), 0, "written:"):
        return False
    if not step("the isolation of a run, the record of a build", file(folder / "image.json"), 0,
                '"tool": "container"', '"image": "charter-run-sample-app"', '"recipe": "'):
        return False
    if not step("the isolation of a run, a step with the record", tool("run", "--", "-p", "hello"), 0,
                absent=("refused",)):
        return False
    return step("the isolation of a run, the checks with the record", tool("checks"), 0,
                f"check: {PRODUCT_COMMAND}: pass\n", absent=("refused",))


LOCAL_GH = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(["gh", *args]) + "\n")
if args[:2] == ["api", "user"]:
    print("bob")
elif args[:2] == ["issue", "view"]:
    print(json.dumps({"number": 7, "title": "The app greets", "state": "OPEN",
                      "body": os.environ.get("FAKE_ISSUE_BODY") or
                      "## Goal\n\nA greeting.\n\n## Acceptance checks\n\n1. It greets.\n\n## Out of scope\n\nNone.\n"}))
elif args[:2] == ["pr", "create"]:
    print("https://github.com/bob/sample-app/pull/1")
elif args[:2] == ["pr", "view"]:
    print(json.dumps({"number": 1, "state": "OPEN", "headRefOid": os.environ.get("FAKE_HEAD", ""), "baseRefName": "main",
                      "title": os.environ.get("FAKE_PR_TITLE", "The app greets"), "body": os.environ.get("FAKE_PR_BODY", "")}))
'''
# The fake docker: an agent changes the app; a check passes; the reviewer of a review, with the /review mount, prints
# a report of the head commit of the clone as its final answer, at the severity FAKE_SEVERITY, `low` by default. An
# agent of an answer, with FAKE_ANSWERS, ends with those lines. With FAKE_NO_SEVERITY the report has no line of the
# highest open severity, and FAKE_SUBTYPE is the subtype of the result of an agent, `success` by default. With
# FAKE_CHANGE_REQUEST, the reviewer copies the file `change-request.md` of its review folder to that path. With
# FAKE_ISSUE_BODY, the fake `gh` gives that text of the issue. With FAKE_NOTES, the report holds that text after its
# table of findings.
LOCAL_DOCKER = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
args = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(["docker", *args]) + "\n")
mount = next(args[i + 1] for i, a in enumerate(args) if a == "--mount" and ",target=/workspace" in args[i + 1])
source = mount.split(",")[1].split("=", 1)[1]
if any(a.endswith(",target=/review,readonly") for a in args):
    head = subprocess.run(["git", "-C", source, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    severity = os.environ.get("FAKE_SEVERITY", "low")
    if os.environ.get("FAKE_CHANGE_REQUEST"):
        review = next(args[i + 1] for i, a in enumerate(args) if a == "--mount" and ",target=/review," in args[i + 1] + ",")
        folder = review.split(",")[1].split("=", 1)[1]
        with open(os.path.join(folder, "change-request.md")) as given, open(os.environ["FAKE_CHANGE_REQUEST"], "w") as out:
            out.write(given.read())
    # With FAKE_FIRST_INCOMPLETE, a file that does not exist yet: the first reviewer writes it, and its report has no
    # line `Files not read`.
    flag = os.environ.get("FAKE_FIRST_INCOMPLETE")
    incomplete = bool(flag) and not os.path.exists(flag)
    if incomplete:
        open(flag, "w").close()
    # With FAKE_QUESTIONS, the report holds the five answers of the prototype review, each `yes`.
    questions = "".join("\nQ%d: yes" % n for n in range(1, 6)) if os.environ.get("FAKE_QUESTIONS") else ""
    report = ("The review is done.\n<!-- charter-code-review -->\nCommit: " + head + questions +
              "\n\n| # | where | finding | severity |\n|---|---|---|---|\n| 1 | src/app.py:1 | The greeting has no test. | "
              + severity + " |" + ("\n\n" + os.environ["FAKE_NOTES"] if os.environ.get("FAKE_NOTES") else "") +
              ("" if incomplete else "\n\nFiles not read: none") +
              ("" if os.environ.get("FAKE_NO_SEVERITY") else "\n\nHighest open severity: " + severity))
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": report,
                      "num_turns": 5, "duration_ms": 20000, "total_cost_usd": 0.08}))
elif "--check" in args and os.environ.get("FAKE_RUN_CHECKS"):
    # With FAKE_RUN_CHECKS, a check runs its command with sh -c in the folder of the mount.
    sys.exit(subprocess.run(["sh", "-c", args[args.index("--check") + 1]], cwd=source).returncode)
elif "--check" not in args:
    with open(os.path.join(source, "src", "app.py"), "w") as app:
        if os.environ.get("FAKE_HEADING"):
            # A line of equal signs alone, as under a heading of a document: it is no mark of a conflict.
            app.write('"""The sample product\n=======\n"""\n')
        app.write('print("hello from the sample product")\n')
        if os.environ.get("FAKE_ANSWERS"):
            # Each answer changes a path: an answer with no change makes no commit.
            app.write("# answer %d\n" % len(open(os.environ["FAKE_LOG"]).read().splitlines()))
    print(json.dumps({"type": "result", "subtype": os.environ.get("FAKE_SUBTYPE", "success"), "is_error": False,
                      "result": "The app greets.\n" + os.environ.get("FAKE_ANSWERS", ""),
                      "num_turns": 3, "duration_ms": 9000, "total_cost_usd": 0.25}))
    # With FAKE_FAIL_AT, the agent on the branch run/<FAKE_FAIL_AT> fails after its change.
    branch = subprocess.run(["git", "-C", source, "symbolic-ref", "--quiet", "--short", "HEAD"], capture_output=True,
                            text=True).stdout.strip()
    if os.environ.get("FAKE_FAIL_AT") and branch == "run/" + os.environ["FAKE_FAIL_AT"]:
        sys.exit(1)
'''

# The scenario "the real numbers of a run of an agent" (work-item-315): the output of an agent whose work has two
# parts, as the lines of `stream-json`: a message of type `system`, the result of the first part, and the result of the
# second part, which is the result of the agent of the scenario "a local run".
FIRST_PART = {"type": "result", "subtype": "success", "is_error": False, "result": "The first part.", "num_turns": 2,
              "duration_ms": 100, "total_cost_usd": 0.05}
# The cost of a result is the running total of the whole call (work-item-322): 0.30 after 0.05.
SECOND_PART = {"type": "result", "subtype": "success", "is_error": False, "result": "The app greets.\n",
               "num_turns": 3, "duration_ms": 9000, "total_cost_usd": 0.30}
TWO_PARTS = [{"type": "system", "subtype": "init"}, FIRST_PART, SECOND_PART]
TWO_PARTS_WAIT = 0.5   # the seconds that the agent waits before its end
# The fake docker of that scenario: the one of the local run, whose agent waits and prints the two parts.
TWO_PARTS_DOCKER = LOCAL_DOCKER.replace(
    '    print(json.dumps({"type": "result", "subtype": os.environ.get("FAKE_SUBTYPE", "success"), "is_error": False,\n'
    '                      "result": "The app greets.\\n" + os.environ.get("FAKE_ANSWERS", ""),\n'
    '                      "num_turns": 3, "duration_ms": 9000, "total_cost_usd": 0.25}))\n',
    "    import time\n"
    f"    time.sleep({TWO_PARTS_WAIT})\n"
    f"    for message in {TWO_PARTS!r}:\n"
    "        print(json.dumps(message))\n", 1)


def real_numbers_of_a_run(work: Path) -> bool:
    """The scenario "the real numbers of a run of an agent" (work-item-315): on a clone with a bare origin and a folder
    of a person of its own, with the fake `gh` and the fake `docker` of the scenario "a local run" on the path, whose
    agent waits a known time and prints an output with two results, `charter-local --issue` writes a record whose turns
    and duration are the sums of both results, whose cost is the last total of the output (work-item-322), and that holds
    the measured time of the step, at least the wait; and `charter-run record` on the same output prints the line
    `Run:` with the same numbers."""
    clone, folder, origin = work / "parts-app", work / "parts-person", work / "parts-origin.git"
    fake = work / "fake-parts"
    (clone / "src").mkdir(parents=True)
    fake.mkdir()
    (clone / APP).write_text(APP_TEXT)
    for args in (["init", "-q", "-b", "main"], ["config", "user.name", "bob"],
                 ["config", "user.email", "bob@example.invalid"], ["add", "."], ["commit", "-q", "-m", "one"],
                 ["init", "-q", "--bare", str(origin)], ["remote", "add", "origin", str(origin)],
                 ["push", "-q", "origin", "main"]):
        subprocess.run(["git", *args], cwd=clone, capture_output=True, check=True)
    shown = subprocess.CompletedProcess([], 0 if TWO_PARTS_DOCKER != LOCAL_DOCKER else 1, "", "the fake did not change")
    if not step("the real numbers of a run of an agent, the fake agent", shown, 0):
        return False
    if not step("the real numbers of a run of an agent, the folder", command(
            "charter-person", "--folder", str(folder), "--target", str(clone), "--repo", "sample-app", "--person",
            "bob", "--quality", PRODUCT_COMMAND, "--isolation", "container", cwd=work), 0, "written:"):
        return False
    record_of_a_build(folder)
    for name, text in (("gh", LOCAL_GH), ("docker", TWO_PARTS_DOCKER)):
        (fake / name).write_text(text)
        (fake / name).chmod(0o755)
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(work / "parts.log")}
    run = subprocess.run([str(BIN / "charter-local"), "--contract", str(folder / CONTRACT), "--root", str(clone),
                          "--issue", "7"], cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the real numbers of a run of an agent, the run", run, 0, "outcome: published"):
        return False
    records = sorted((folder / "records").glob("*.json"))
    data = json.loads(records[0].read_text()) if len(records) == 1 else {}
    measured = data.get("measured_seconds")
    good = (data.get("turns") == 5 and data.get("duration_seconds") == 9.1 and data.get("cost_usd") == 0.30
            and isinstance(measured, (int, float)) and measured >= TWO_PARTS_WAIT)
    shown = subprocess.CompletedProcess([], 0 if good else 1, json.dumps(data), "")
    if not step("the real numbers of a run of an agent, the record", shown, 0, '"turns": 5', '"measured_seconds": '):
        return False
    # The same output through `charter-run record`, as the run on the code host calls it.
    output = work / "parts-agent.json"
    output.write_text("".join(json.dumps(message) + "\n" for message in TWO_PARTS))
    return step("the real numbers of a run of an agent, the line Run:",
                command("charter-run", "record", "--agent", str(output), "--commit", "a" * 40, cwd=work), 0,
                f"Run: commit={'a' * 40} turns=5 duration_seconds=9 cost_usd=0.30")


def local_run(work: Path) -> bool:
    """The scenario "a local run": in a git clone of a sample app with a bare origin and the folder of a person beside
    it, with a fake `gh` and a fake `docker` on the path, `charter-local --issue` pushes the branch of the run to the
    origin, calls `gh pr create` with a text that holds no word `Charter`, writes the record in `records/` of the
    folder, and leaves the clone with no change."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    (clone / "src").mkdir(parents=True)
    fake.mkdir()
    (clone / APP).write_text(APP_TEXT)
    for args in (["init", "-q", "-b", "main"], ["config", "user.name", "bob"],
                 ["config", "user.email", "bob@example.invalid"], ["add", "."], ["commit", "-q", "-m", "one"],
                 ["init", "-q", "--bare", str(origin)], ["remote", "add", "origin", str(origin)],
                 ["push", "-q", "origin", "main"]):
        subprocess.run(["git", *args], cwd=clone, capture_output=True, check=True)
    if not step("a local run, the folder", command("charter-person", "--folder", str(folder), "--target", str(clone),
                                                   "--repo", "sample-app", "--person", "bob", "--quality",
                                                   PRODUCT_COMMAND, "--isolation", "container", cwd=work), 0,
                   "written:"):
        return False
    record_of_a_build(folder)
    for name, text in (("gh", LOCAL_GH), ("docker", LOCAL_DOCKER)):
        (fake / name).write_text(text)
        (fake / name).chmod(0o755)
    log = work / "local.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log)}
    run = subprocess.run([str(BIN / "charter-local"), "--contract", str(folder / CONTRACT), "--root", str(clone),
                          "--issue", "7"], cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("a local run, the change request", run, 0, "outcome: published",
                "https://github.com/bob/sample-app/pull/1", f"record: {folder / 'records'}"):
        return False
    pushed = subprocess.run(["git", "-C", str(origin), "show", "run/7:" + APP], capture_output=True, text=True)
    if not step("a local run, the branch in the origin", pushed, 0, "hello from the sample product"):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    created = [c for c in calls if c[:3] == ["gh", "pr", "create"]]
    text = json.dumps(created)
    shown = subprocess.CompletedProcess([], 0 if len(created) == 1 else 1, text, "")
    if not step("a local run, gh pr create", shown, 0, '"--head", "run/7"', "Closes #7", absent=("Charter", "charter")):
        return False
    records = sorted((folder / "records").glob("*.json"))
    record = subprocess.CompletedProcess([], 0 if len(records) == 1 else 1,
                                         records[0].read_text() if records else "", "")
    if not step("a local run, the record", record, 0, '"outcome": "published"', '"cost_usd": 0.25', '"turns": 3',
                '"model": null'):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    if not step("a local run, the clone has no change", status, 0, "## main", absent=("?", " M", "records")):
        return False
    return model_and_order_of_a_local_run(work)


# The fake gh of the scenario "a local run tries the change request again" (work-item-318): the one of the local run,
# with a first `pr create` that fails, through a count in a file, and a `pr list` that gives no change request.
TRIES_GH = LOCAL_GH.replace('''elif args[:2] == ["pr", "create"]:
    print("https://github.com/bob/sample-app/pull/1")
''', '''elif args[:2] == ["pr", "create"]:
    count = os.environ["FAKE_CREATE_COUNT"]
    n = int(open(count).read()) + 1 if os.path.exists(count) else 1
    open(count, "w").write(str(n))
    if n == 1:
        sys.stderr.write("HTTP 502: server error\\n")
        sys.exit(1)
    print("https://github.com/bob/sample-app/pull/1")
elif args[:2] == ["pr", "list"]:
    print("[]")
''', 1)
# The program of `charter-local`, with the pause between two tries of the creation set to no wait: the scenario does
# not wait one minute. The pause is a constant of the program and no field of the contract.
NO_PAUSE = ("import sys; sys.path.insert(0, sys.argv.pop(1)); import charter_local as cl; "
            "cl.CREATE_PAUSE_SECONDS = 0; sys.exit(cl.main(sys.argv[1:]))")


def local_run_tries_again(work: Path) -> bool:
    """The scenario "a local run tries the change request again" (work-item-318): with the clone, the bare origin, and
    the folder of the scenario "a local run", a fake `gh` whose first `pr create` fails and a fake `docker` on the
    path, `charter-local` on a ready issue ends with `outcome: published`; the fake `gh` gets two calls of `pr create`
    and one look for a change request of the branch; the record holds the summary of the agent; and the clone stays on
    `main` with no change."""
    clone, folder, fake = work / "local-app", work / "local-person", work / "fake-tries"
    fake.mkdir()
    (fake / "gh").write_text(TRIES_GH)
    (fake / "gh").chmod(0o755)
    (fake / "docker").symlink_to(work / "fake" / "docker")
    log = work / "tries.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_CREATE_COUNT": str(work / "tries.count")}
    before = set((folder / "records").glob("*.json"))
    run = subprocess.run([sys.executable, "-c", NO_PAUSE, str(ROOT / "charter" / "scripts"), "--contract",
                          str(folder / CONTRACT), "--root", str(clone), "--issue", "41"], cwd=work,
                         capture_output=True, text=True, check=False, env=env)
    if not step("a local run tries the change request again, the run", run, 0, "outcome: published",
                "local run: the code host refused the change request: try 2 of 3 in 0 seconds",
                "change request: https://github.com/bob/sample-app/pull/1", absent=("for the person:",)):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    created = [c for c in calls if c[:3] == ["gh", "pr", "create"]]
    looks = [c for c in calls if c[:3] == ["gh", "pr", "list"]]
    shown = subprocess.CompletedProcess([], 0 if len(created) == 2 and created[0] == created[1] and len(looks) == 1
                                        else 1, json.dumps(looks), "")
    if not step("a local run tries the change request again, two tries and one look", shown, 0,
                '"--head", "run/41"', '"--state", "open"'):
        return False
    records = sorted(set((folder / "records").glob("*.json")) - before)
    record = subprocess.CompletedProcess([], 0 if len(records) == 1 else 1,
                                         records[0].read_text() if records else "", "")
    if not step("a local run tries the change request again, the record", record, 0, '"outcome": "published"',
                '"summary": "The app greets."', '"request_title": "The app greets"'):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    return step("a local run tries the change request again, the clone has no change", status, 0, "## main",
                absent=("?", " M", "records"))


# The fake docker of the steps "a local run, the model" and "a local run, the order of a check": the one of the local
# run, and a check that runs its command with sh -c in the folder of the mount, as the entry script of the image does.
ORDER_DOCKER = LOCAL_DOCKER.replace(
    'if any(a.endswith(",target=/review,readonly") for a in args):',
    'if "--check" in args:\n    sys.exit(subprocess.run(["sh", "-c", args[args.index("--check") + 1]], cwd=source).returncode)\n'
    'elif any(a.endswith(",target=/review,readonly") for a in args):', 1)
# A check command that writes to both streams, one line each, in this order.
ORDER_SCRIPT = "printf 'one\\n'; printf 'two\\n' >&2; printf 'three\\n'\n"


def model_and_order_of_a_local_run(work: Path) -> bool:
    """The steps "a local run, the model" and "a local run, the order of a check", on a second clone, origin, and folder
    of a person: with `models.developer` in the contract of the person, the agent gets `--model` with that value and
    the record names it; the lines of a check that writes to both streams stand in the order of the events."""
    clone, folder, origin = work / "model-app", work / "model-person", work / "model-origin.git"
    fake = work / "fake-order"
    (clone / "src").mkdir(parents=True)
    fake.mkdir()
    (clone / APP).write_text(APP_TEXT)
    for args in (["init", "-q", "-b", "main"], ["config", "user.name", "bob"],
                 ["config", "user.email", "bob@example.invalid"], ["add", "."], ["commit", "-q", "-m", "one"],
                 ["init", "-q", "--bare", str(origin)], ["remote", "add", "origin", str(origin)],
                 ["push", "-q", "origin", "main"]):
        subprocess.run(["git", *args], cwd=clone, capture_output=True, check=True)
    script = work / "order.sh"
    script.write_text(ORDER_SCRIPT)
    check = f"sh {script}"
    if not step("a local run, the folder of the model", command("charter-person", "--folder", str(folder), "--target",
                                                                str(clone), "--repo", "sample-app", "--person", "bob",
                                                                "--quality", check, "--isolation", "container",
                                                                cwd=work), 0, "written:"):
        return False
    record_of_a_build(folder)
    contract = folder / CONTRACT
    contract.write_text(contract.read_text() + '\n[models]\ndeveloper = "claude-sonnet-5-5"\n')
    for name, text in (("gh", LOCAL_GH), ("docker", ORDER_DOCKER)):
        (fake / name).write_text(text)
        (fake / name).chmod(0o755)
    log = work / "model.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token", "FAKE_LOG": str(log)}
    run = subprocess.run([str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--issue", "7"],
                         cwd=work, capture_output=True, text=True, check=False, env=env)
    calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    agents = [c for c in calls if c[:1] == ["docker"] and "--check" not in c]
    records = sorted((folder / "records").glob("*.json"))
    shown = subprocess.CompletedProcess([], 0 if run.returncode == 0 and len(agents) == 1 and len(records) == 1 else 1,
                                        json.dumps(agents) + (records[0].read_text() if records else ""), "")
    if not step("a local run, the model", shown, 0, '"--model", "claude-sonnet-5-5"', '"model": "claude-sonnet-5-5"'):
        return False
    return step("a local run, the order of a check", run, 0, f"local run: check: {check}\none\ntwo\nthree\n",
                "outcome: published")


def review_of_a_local_run(work: Path) -> bool:
    """The scenario "the review of a local run": with the clone, the bare origin, and the folder of the scenario "a local
    run", a fake `gh` and a fake `docker` on the path, `charter-local --review --issue` writes a report in `reviews/` of
    the folder that names the head commit and a record of the kind `review` in `records/` with the cost of the reviewer,
    calls no `gh pr comment`, and leaves the clone with no change."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    head = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/7"], capture_output=True, text=True).stdout.strip()
    log = work / "review.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_HEAD": head}
    run = subprocess.run([str(BIN / "charter-local"), "--contract", str(folder / CONTRACT), "--root", str(clone),
                          "--issue", "7", "--review"], cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the review of a local run, the report", run, 0, f"review: {folder / 'reviews'}",
                "Highest open severity: low", absent=("not written", "refused")):
        return False
    reports = sorted((folder / "reviews").glob(f"*-issue-7-{head}.md"))
    report = subprocess.CompletedProcess([], 0 if len(reports) == 1 and head else 1,
                                         reports[0].read_text() if reports else "", "")
    if not step("the review of a local run, the report names the head commit", report, 0,
                f"<!-- charter-code-review -->\nCommit: {head}\n", "Files not read: none"):
        return False
    records = sorted((folder / "records").glob("*-issue-7-review.json"))
    record = subprocess.CompletedProcess([], 0 if len(records) == 1 else 1,
                                         records[0].read_text() if records else "", "")
    if not step("the review of a local run, the record", record, 0, '"kind": "review"', f'"commit": "{head}"',
                '"cost_usd": 0.08', '"outcome": "reviewed"'):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    written = [c for c in calls if c[:3] == ["gh", "pr", "comment"] or (c[:2] == ["gh", "api"] and c[2:3] != ["user"])]
    containers = [c for c in calls if c[:1] == ["docker"]]
    shown = subprocess.CompletedProcess([], 0 if not written and len(containers) == 1 else 1, json.dumps(containers), "")
    if not step("the review of a local run, no comment and one container", shown, 0, "target=/workspace,readonly",
                "target=/review,readonly", "dontAsk", absent=("--dangerously-skip-permissions", str(folder))):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    return step("the review of a local run, the clone has no change", status, 0, "## main",
                absent=("?", " M", "reviews", "HEAD (no branch)"))


def architecture_of_a_local_review(work: Path) -> bool:
    """The scenario "the architecture documents of a local review" (work-item-333): a copy of the clone of the scenario
    "a local run" holds `docs/architecture.md` in a commit of its own, and a copy of the folder of the person names it
    in `documents.architecture`. `charter-local --review --issue 7` with the fake `gh` and the fake `docker` writes a
    report, and the brief in the logged command of the container of the reviewer names
    `/workspace/docs/architecture.md`."""
    clone, folder = work / "architecture-app", work / "architecture-person"
    origin, fake = work / "local-origin.git", work / "fake"
    shutil.copytree(work / "local-app", clone, symlinks=True)
    shutil.copytree(work / "local-person", folder, symlinks=True,
                    ignore=shutil.ignore_patterns("reviews", "records"))
    (folder / "records").mkdir()
    (clone / "docs").mkdir()
    (clone / "docs" / "architecture.md").write_text("# The architecture of the sample app\n\nThe app calls no network.\n")
    for args in (["add", "docs/architecture.md"], ["commit", "-q", "-m", "the architecture"]):
        subprocess.run(["git", *args], cwd=clone, capture_output=True, check=True)
    contract = folder / CONTRACT
    contract.write_text(contract.read_text() + '\n[documents]\narchitecture = ["docs/architecture.md"]\n')
    if not step("the architecture documents of a local review, the contract checks",
                command("charter-check", "all", str(contract), "--root", str(clone), cwd=work), 0,
                "pass: all contract checks"):
        return False
    head = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/7"], capture_output=True, text=True).stdout.strip()
    log = work / "architecture.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_HEAD": head}
    run = subprocess.run([str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone),
                          "--issue", "7", "--review"], cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the architecture documents of a local review, the report", run, 0, f"review: {folder / 'reviews'}",
                "Highest open severity: low", absent=("not written", "refused")):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    containers = [c for c in calls if c[:1] == ["docker"] and any(a.endswith(",target=/review,readonly") for a in c)]
    shown = subprocess.CompletedProcess([], 0 if len(containers) == 1 else 1, json.dumps(containers), "")
    return step("the architecture documents of a local review, the brief", shown, 0,
                "The architecture documents of the repo: `/workspace/docs/architecture.md`.",
                "check the change against them")


def second_try_of_a_local_review(work: Path) -> bool:
    """The scenario "the second try of the reviewer of a local run" (work-item-283): with the clone, the bare origin,
    and the folder of the scenario "a local run", and its fake `gh` and fake `docker` on the path, `charter-local
    --review --issue` with a fake reviewer whose first report has no line `Files not read` and whose second report is
    complete starts two containers of the reviewer, prints the line of the second try, writes a report in `reviews/`
    that names the head commit, writes a record with `"tries": 2` and the sum of the cost of both tries, and ends with
    the exit code 0."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    head = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/7"], capture_output=True, text=True).stdout.strip()
    shutil.rmtree(folder / "reviews", ignore_errors=True)
    before = set((folder / "records").glob("*-issue-7-review.json"))
    log = work / "second-try.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_HEAD": head, "FAKE_FIRST_INCOMPLETE": str(work / "second-try.flag")}
    run = subprocess.run([str(BIN / "charter-local"), "--contract", str(folder / CONTRACT), "--root", str(clone),
                          "--issue", "7", "--review"], cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the second try of the reviewer of a local run, the line", run, 0,
                "review: the first report is not complete: the report holds no line `Files not read: none`",
                f"the reviewer starts a second time on {head}", "Highest open severity: low",
                absent=("not written", "refused", "two tries")):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    containers = [c for c in calls if c[:1] == ["docker"] and any(a.endswith(",target=/review,readonly") for a in c)]
    reports = sorted((folder / "reviews").glob(f"*-issue-7-{head}.md"))
    shown = subprocess.CompletedProcess([], 0 if len(containers) == 2 and len(reports) == 1 and head else 1,
                                        reports[0].read_text() if reports else json.dumps(containers), "")
    if not step("the second try of the reviewer of a local run, two containers and the report", shown, 0,
                f"<!-- charter-code-review -->\nCommit: {head}\n", "Files not read: none"):
        return False
    records = sorted(set((folder / "records").glob("*-issue-7-review.json")) - before)
    record = subprocess.CompletedProcess([], 0 if len(records) == 1 else 1,
                                         records[0].read_text() if records else "", "")
    return step("the second try of the reviewer of a local run, the record", record, 0, '"tries": 2',
                '"cost_usd": 0.16', '"turns": 10', '"first_try": {', '"outcome": "reviewed"')


# The title and the text of the change request of the scenario "the reviewer of a local run reads the change request".
LOCAL_PR_TITLE = "The app greets the person"
LOCAL_PR_BODY = "Closes #7\n\nThe app prints a greeting.\nNo document change: the greeting is in no document.\n"


def local_review_reads_the_change_request(work: Path) -> bool:
    """The scenario "the reviewer of a local run reads the change request" (work-item-284): with the clone, the bare
    origin, and the folder of the scenario "a local run", and its fake `gh` and fake `docker` on the path, `charter-local
    --review --issue` with a change request that holds a title and a text gives the fake reviewer a brief that names
    `/review/change-request.md` and a review folder whose `change-request.md` holds that title and that text, writes a
    report in `reviews/`, calls no `gh pr comment`, and ends with the exit code 0."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    head = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/7"], capture_output=True, text=True).stdout.strip()
    shutil.rmtree(folder / "reviews", ignore_errors=True)
    log, given = work / "change-request.log", work / "change-request.md"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_HEAD": head, "FAKE_PR_TITLE": LOCAL_PR_TITLE, "FAKE_PR_BODY": LOCAL_PR_BODY,
           "FAKE_CHANGE_REQUEST": str(given)}
    run = subprocess.run([str(BIN / "charter-local"), "--contract", str(folder / CONTRACT), "--root", str(clone),
                          "--issue", "7", "--review"], cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the reviewer of a local run reads the change request, the report", run, 0,
                f"review: {folder / 'reviews'}", "Highest open severity: low", absent=("not written", "refused")):
        return False
    text = given.read_text() if given.exists() else ""
    shown = subprocess.CompletedProcess([], 0 if text == f"# Change request #1: {LOCAL_PR_TITLE}\n\n{LOCAL_PR_BODY}" else 1,
                                        text, "")
    if not step("the reviewer of a local run reads the change request, the file", shown, 0,
                f"# Change request #1: {LOCAL_PR_TITLE}", "No document change: the greeting is in no document."):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    written = [c for c in calls if c[:3] == ["gh", "pr", "comment"] or (c[:2] == ["gh", "api"] and c[2:3] != ["user"])]
    reviewers = [c for c in calls if c[:1] == ["docker"] and any(a.endswith(",target=/review,readonly") for a in c)]
    briefs = [c[c.index("-p") + 1] for c in reviewers if "-p" in c]
    reports = sorted((folder / "reviews").glob(f"*-issue-7-{head}.md"))
    shown = subprocess.CompletedProcess([], 0 if not written and len(briefs) == 1 and len(reports) == 1 else 1,
                                        "\n".join(briefs), "")
    return step("the reviewer of a local run reads the change request, the brief", shown, 0,
                "The title and the whole text of the change request are in the file /review/change-request.md.",
                "the text of the change request", absent=(LOCAL_PR_TITLE, "No document change"))


def answers_of_a_local_run(work: Path) -> bool:
    """The scenario "the answers of a local run": with the clone, the bare origin, and the folder of the scenario "a
    local run", a fake `gh` and a fake `docker` on the path, and a fake reviewer that stays open at `high`,
    `charter-local --answer --issue` pushes the commits of the answers, each with a message of its own and not the
    message of the first commit, to the origin up to the limit of rounds of the
    contract of the person, 3, writes a report in `reviews/` for each head commit and a record for each answer, prints
    the line for the person, exits with code 3, and leaves the clone with no change. Then `--answer --by person --word`
    starts one more answer at the limit, pushes one more commit, and ends with code 3 at round 4 of 3; with the reviewer
    at `low` at the limit, `--answer` names the verdict as the next step and ends with code 0."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    shutil.rmtree(folder / "reviews", ignore_errors=True)
    head = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/7"], capture_output=True, text=True).stdout.strip()
    log = work / "answer.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_HEAD": head, "FAKE_SEVERITY": "high",
           "FAKE_ANSWERS": "Corrected: the greeting has no test: a test"}
    run = subprocess.run([str(BIN / "charter-local"), "--contract", str(folder / CONTRACT), "--root", str(clone),
                          "--issue", "7", "--answer"], cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the answers of a local run, the line for the person", run, 3,
                "decision: answer: round 1 of 3", "decision: answer: round 2 of 3",
                "for the person: no answer: the reviewer of the code is at round 3 of 3: a person decides",
                absent=("refused", "not written", "round 3 of 3, open")):
        return False
    commits = subprocess.run(["git", "-C", str(origin), "rev-list", f"{head}..run/7"], capture_output=True, text=True)
    pushed = commits.stdout.split()
    shown = subprocess.CompletedProcess([], 0 if len(pushed) == 2 else 1, commits.stdout, commits.stderr)
    if not step("the answers of a local run, two commits pushed to the origin", shown, 0):
        return False
    first = subprocess.run(["git", "-C", str(origin), "log", "-1", "--format=%s", head], capture_output=True,
                           text=True).stdout.strip()
    messages = [subprocess.run(["git", "-C", str(origin), "log", "-1", "--format=%s", commit], capture_output=True,
                               text=True).stdout.strip() for commit in pushed]
    shown = subprocess.CompletedProcess([], 0 if first and first not in messages else 1, "\n".join(messages), "")
    if not step("the answers of a local run, the message of each answer", shown, 0, "Answer round 1 of the review: ",
                "Answer round 2 of the review: "):
        return False
    reports = sorted((folder / "reviews").glob("*-issue-7-*.md"))
    named = sorted(path.name.rsplit("-", 1)[1][:-3] for path in reports)
    shown = subprocess.CompletedProcess([], 0 if named == sorted([head, *pushed]) else 1, "\n".join(named), "")
    if not step("the answers of a local run, a report for each head commit", shown, 0):
        return False
    records = sorted((folder / "records").glob("*-issue-7-answer.json"))
    texts = [path.read_text() for path in records]
    shown = subprocess.CompletedProcess([], 0 if len(records) == 2 else 1, "\n".join(texts), "")
    if not step("the answers of a local run, a record for each answer", shown, 0, '"kind": "answer"',
                '"outcome": "answered"', "Corrected: the greeting has no test: a test"):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    # The one write beside the push is the text of the change request, `gh pr edit run/7 --body <text>`
    # (work-item-317); each other write is refused.
    written = [c for c in calls if (c[:3] in (["gh", "pr", "comment"], ["gh", "pr", "edit"], ["gh", "pr", "create"])
                                    and not (len(c) == 6 and c[:5] == ["gh", "pr", "edit", "run/7", "--body"]))
               or (c[:2] == ["gh", "api"] and c[2:3] != ["user"])]
    shown = subprocess.CompletedProcess([], 0 if not written else 1, json.dumps(written), "")
    if not step("the answers of a local run, no write to the code host but the push and the text", shown, 0):
        return False
    # The brief of each answer holds the rule for a finding below the threshold (work-item-337), in the logged
    # command of the fake `docker`.
    briefs = [c[c.index("-p") + 1] for c in calls if c[:1] == ["docker"] and "-p" in c
              and c[c.index("-p") + 1].startswith("You answer the findings of the reviewer of the code")]
    rule = ("A finding below the threshold: correct it in the same answer when the correction is cheap, a few lines, "
            "and lies in the files that the change touches; else drop it with one line `Dropped finding: <the finding, "
            "in a few words>: <the reason>`")
    flat = [" ".join(brief.split()) for brief in briefs]
    shown = subprocess.CompletedProcess([], 0 if len(flat) == 2 and all(rule in brief for brief in flat) else 1,
                                        "\n".join(flat), "")
    if not step("the answers of a local run, the rule for a finding below the threshold in the brief", shown, 0,
                "No point goes to an issue of the small points",
                absent=("when it is one line of work", "leave it for the answer on the small points")):
        return False
    # A person starts one more answer at the limit, with a short text for the agent (work-item-280).
    before = pushed[0] if pushed else head
    answer = [str(BIN / "charter-local"), "--contract", str(folder / CONTRACT), "--root", str(clone), "--issue", "7",
              "--answer"]
    run = subprocess.run([*answer, "--by", "person", "--word", "Correct the finding of the test, not the code"],
                         cwd=work, capture_output=True, text=True, check=False, env={**env, "FAKE_HEAD": before})
    after = subprocess.run(["git", "-C", str(origin), "rev-list", f"{before}..run/7"], capture_output=True,
                           text=True).stdout.split()
    records = sorted((folder / "records").glob("*-issue-7-answer.json"))
    newest = records[-1].read_text() if records else ""
    shown = subprocess.CompletedProcess([], run.returncode if len(after) == 1 and len(records) == 3 else 1,
                                        run.stdout + newest, run.stderr)
    if not step("the answers of a local run, a person starts one more answer", shown, 3,
                "at the limit, by the start of a person", "(started by a person)",
                "for the person: no answer: the reviewer of the code is at round 4 of 3: a person decides",
                '"started_by": "person"', '"word": "Correct the finding of the test, not the code"',
                absent=("refused", "not written")):
        return False
    # The small points at the limit: the newest report of the head set aside, the reviewer reads it again at `low`.
    reports = sorted((folder / "reviews").glob("*-issue-7-*.md"))
    reports[-1].unlink()
    run = subprocess.run(answer, cwd=work, capture_output=True, text=True, check=False,
                         env={**env, "FAKE_HEAD": after[0] if after else before, "FAKE_SEVERITY": "low"})
    # work-item-338: the loops are closed, no agent starts, and no answer on the small points is named.
    if not step("the answers of a local run, the small points at the limit", run, 0,
                "for the person: no answer: no reviewer has an open finding at medium or above",
                absent=("a person decides", "refused", "small points", "starts on")):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    return step("the answers of a local run, the clone has no change", status, 0, "## main",
                absent=("?", " M", "reviews", "records", "HEAD (no branch)"))


def verdict_of_a_local_run(work: Path) -> bool:
    """The scenario "the verdict of a local run": with the clone, the bare origin, and the folder of the scenario "a
    local run", a fake `gh` and a fake `docker` on the path, a closed report of the reviewer of the code on the head
    commit, and a contract of the person whose tier has the approver `agent` and `review.code_blocks` true,
    `charter-local --verdict --issue` writes the evidence record of the head commit in `evidence/`, calls `gh pr merge`
    at the head commit, posts no comment, exits with code 0, and leaves the clone with no change; with the contract
    that `charter-person` wrote, it merges nothing and exits with code 3."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    head = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/7"], capture_output=True, text=True).stdout.strip()
    shutil.rmtree(folder / "reviews", ignore_errors=True)
    (folder / "reviews").mkdir()
    (folder / "reviews" / f"20261210T000000000000Z-issue-7-{head}.md").write_text(
        f"<!-- charter-code-review -->\nCommit: {head}\n\nNo finding.\n\nFiles not read: none\n\nHighest open severity: none\n")
    contract = folder / CONTRACT
    written = contract.read_text()
    log = work / "verdict.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "GH_TOKEN",
                                                                "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "FAKE_LOG": str(log), "FAKE_HEAD": head}
    verdict = [str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--issue", "7", "--verdict"]
    run = subprocess.run(verdict, cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the verdict of a local run, a person merges with the contract of the template", run, 3, "ready\n",
                "merge: a person merges: the approver of the tier is leader", f"evidence record: {folder / 'evidence'}"):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    shown = subprocess.CompletedProcess([], 0 if not [c for c in calls if c[:3] == ["gh", "pr", "merge"]] else 1,
                                        json.dumps(calls), "")
    if not step("the verdict of a local run, no merge for a tier of a person", shown, 0):
        return False
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true"))
    log.unlink()
    shutil.rmtree(folder / "evidence")
    run = subprocess.run(verdict, cwd=work, capture_output=True, text=True, check=False, env=env)
    contract.write_text(written)
    if not step("the verdict of a local run, the merge in an agent tier", run, 0, "ready\n", f"merge: merged at {head}",
                absent=("a person merges",)):
        return False
    records = sorted((folder / "evidence").glob("*-issue-7.json"))
    record = subprocess.CompletedProcess([], 0 if len(records) == 1 else 1, records[0].read_text() if records else "", "")
    if not step("the verdict of a local run, the evidence record", record, 0, f'"head_commit": "{head}"',
                '"merge_by_verdict": true', '"merge_outcome": "merged"'):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    merged = [c for c in calls if c[:3] == ["gh", "pr", "merge"]]
    written_calls = [c for c in calls if c[:3] in (["gh", "pr", "comment"], ["gh", "pr", "edit"], ["gh", "pr", "review"])
                     or (c[:2] == ["gh", "api"] and c[2:3] != ["user"])]
    shown = subprocess.CompletedProcess([], 0 if len(merged) == 1 and not written_calls else 1, json.dumps(calls), "")
    if not step("the verdict of a local run, gh pr merge at the head commit and no comment", shown, 0,
                f'"--match-head-commit", "{head}"'):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    return step("the verdict of a local run, the clone has no change", status, 0, "## main",
                absent=("?", " M", "evidence", "HEAD (no branch)"))


def kept_result_of_a_local_run(work: Path) -> bool:
    """The scenario "the kept result of the check commands of a local run" (work-item-307): with the clone, the bare
    origin, and the folder of the scenario "a local run", and its fake `gh` and fake `docker` on the path, a run of
    issue 47, an answer that changes no path, and the verdict of that issue: the check commands run one time, in the run;
    the answer and the verdict print the line of the kept result; the evidence record says that each command came from
    a kept result; and the clone stays on `main` with no change."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    contract = folder / CONTRACT
    log = work / "kept.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token", "FAKE_LOG": str(log)}
    local = [str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--issue", "47"]
    run = subprocess.run(local, cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the kept result of the check commands of a local run, the run", run, 0, "outcome: published",
                f"local run: check: {PRODUCT_COMMAND}\n"):
        return False
    head = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/47"], capture_output=True, text=True).stdout.strip()
    kept = folder / "check-results" / f"{head}.json"
    if not step("the kept result of the check commands of a local run, the file of the folder of the person", file(kept),
                0, f'"commit": "{head}"', '"result": "pass"', '"step": "run"'):
        return False
    line = f"check: {PRODUCT_COMMAND}: pass on {head}, kept from the step run; not run again"
    # The fake agent of an answer with no FAKE_ANSWERS writes the text of the run again: the answer changes no path.
    answer = subprocess.run([*local, "--answer"], cwd=work, capture_output=True, text=True, check=False,
                            env={**env, "FAKE_HEAD": head, "FAKE_SEVERITY": "medium"})
    if not step("the kept result of the check commands of a local run, the answer with no commit", answer, 3,
                "answer: the answer changed no path", f"answer: {line}\n",
                absent=(f"local run: check: {PRODUCT_COMMAND}", "refused")):
        return False
    verdict = subprocess.run([*local, "--verdict"], cwd=work, capture_output=True, text=True, check=False,
                             env={**env, "FAKE_HEAD": head})
    if not step("the kept result of the check commands of a local run, the verdict", verdict, 3, f"verdict: {line}\n",
                f"evidence record: {folder / 'evidence'}", absent=(f"verdict: check: {PRODUCT_COMMAND}: pass\n",)):
        return False
    calls = [json.loads(each) for each in log.read_text().splitlines()]
    runs = [c for c in calls if c[:1] == ["docker"] and "--check" in c]
    shown = subprocess.CompletedProcess([], 0 if len(runs) == 1 else 1, json.dumps(runs), "")
    if not step("the kept result of the check commands of a local run, one run of the check commands", shown, 0):
        return False
    records = sorted((folder / "evidence").glob("*-issue-47.json"))
    sources = json.loads(records[0].read_text()).get("check_sources") if len(records) == 1 else None
    shown = subprocess.CompletedProcess([], 0 if sources == {PRODUCT_COMMAND: "kept"} else 1, json.dumps(sources), "")
    if not step("the kept result of the check commands of a local run, the evidence record", shown, 0):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    return step("the kept result of the check commands of a local run, the clone has no change", status, 0, "## main",
                absent=("?", " M", "check-results", "HEAD (no branch)"))


PROTOTYPE_COMMAND = "python3 src/app.py | grep hello"
PROTOTYPE_BODY = ("## Goal\n\nA greeting.\n\nCommand: `" + PROTOTYPE_COMMAND + "`\n\n## Acceptance checks\n\n1. It "
                  "greets.\n\n## Out of scope\n\nNone.\n")


def prototype_mode_of_a_local_run(work: Path) -> bool:
    """The scenario "the prototype mode of a local run" (work-item-314): with the clone, the bare origin, and the folder
    of the scenario "a local run", its fake `gh` and fake `docker` on the path, and the contract of the person with
    `run.mode = "prototype"`: an issue with no line `Command:` is refused before an agent; an issue with the line
    `Command: <command>` gets a run in which the command of the issue runs and passes, a change request whose text holds
    the line of the prototype mode, a review whose report with only a low finding adds it to the list of known faults
    and starts no answer, and a verdict whose evidence record names the mode `prototype`; the clone stays on `main` with
    no change. The contract of the scenario "a local run" is written back at the end."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('answer_start = "factory"\n', 'answer_start = "factory"\nmode = "prototype"\n', 1))
    try:
        return prototype_steps(work, clone, folder, origin, fake, contract)
    finally:
        contract.write_text(written)


def prototype_steps(work: Path, clone: Path, folder: Path, origin: Path, fake: Path, contract: Path) -> bool:
    log = work / "prototype.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token", "FAKE_LOG": str(log),
           "FAKE_RUN_CHECKS": "1", "FAKE_QUESTIONS": "1"}
    local = [str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--issue", "48"]
    refused = subprocess.run(local, cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the prototype mode of a local run, an issue with no command", refused, 1, "outcome: not ready",
                "reason: the issue names no command"):
        return False
    calls = [json.loads(each) for each in log.read_text().splitlines()] if log.exists() else []
    shown = subprocess.CompletedProcess([], 0 if not [c for c in calls if c[:1] == ["docker"]] else 1, json.dumps(calls), "")
    if not step("the prototype mode of a local run, no agent for an issue with no command", shown, 0):
        return False
    env["FAKE_ISSUE_BODY"] = PROTOTYPE_BODY
    run = subprocess.run(local, cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the prototype mode of a local run, the run", run, 0, "outcome: published",
                f"local run: check: the command of the issue: {PROTOTYPE_COMMAND}\nhello from the sample product\n"):
        return False
    calls = [json.loads(each) for each in log.read_text().splitlines()]
    created = json.dumps([c for c in calls if c[:3] == ["gh", "pr", "create"]])
    shown = subprocess.CompletedProcess([], 0, created, "")
    if not step("the prototype mode of a local run, the line of the mode in the change request", shown, 0,
                "Prototype mode: this change was made in the prototype mode of a local run, and its review looked for "
                "cheating only."):
        return False
    head = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/48"], capture_output=True, text=True).stdout.strip()
    before = len(log.read_text().splitlines())
    answer = subprocess.run([*local, "--answer"], cwd=work, capture_output=True, text=True, check=False,
                            env={**env, "FAKE_HEAD": head, "FAKE_SEVERITY": "low"})
    if not step("the prototype mode of a local run, a review with a low finding and no answer", answer, 0,
                "decision: no answer: the prototype review has no open high finding: the loop closed",
                f"review: known faults: {folder / 'known-faults.md'}: 1 added", absent=("answer: the answer",)):
        return False
    # The review is one call of the stand-in docker, with the clone and the review folder read only, apart from the
    # call of the agent of the run, which mounts no review folder.
    calls = [json.loads(each) for each in log.read_text().splitlines()]
    def agent(c: list) -> bool:
        return c[:1] == ["docker"] and "--check" not in c and not any(",target=/review" in a for a in c)
    review = [c for c in calls[before:] if c[:1] == ["docker"] and any(a.endswith(",target=/review,readonly") for a in c)]
    started = [c for c in calls[:before] if agent(c)]
    agents = [c for c in calls[before:] if agent(c)]
    alone = (len(review) == 1 and any(a.endswith(",target=/workspace,readonly") for a in review[0])
             and len(started) >= 1 and not agents and review[0] not in started)
    shown = subprocess.CompletedProcess([], 0 if alone else 1,
                                        json.dumps({"review": review, "started": started, "agents": agents}), "")
    if not step("the prototype mode of a local run, the reviewer in a step of its own", shown, 0):
        return False
    if not step("the prototype mode of a local run, the list of known faults", file(folder / "known-faults.md"), 0,
                "- #48: low: src/app.py:1: The greeting has no test."):
        return False
    verdict = subprocess.run([*local, "--verdict"], cwd=work, capture_output=True, text=True, check=False,
                             env={**env, "FAKE_HEAD": head})
    if not step("the prototype mode of a local run, the verdict", verdict, 3, "ready\n",
                f"verdict: check: {PROTOTYPE_COMMAND}: pass on {head}, kept from the step run; not run again",
                f"evidence record: {folder / 'evidence'}"):
        return False
    records = sorted((folder / "evidence").glob("*-issue-48.json"))
    mode = json.loads(records[-1].read_text()).get("mode") if records else None
    shown = subprocess.CompletedProcess([], 0 if mode == "prototype" else 1, json.dumps(mode), "")
    if not step("the prototype mode of a local run, the evidence record names the mode", shown, 0):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    return step("the prototype mode of a local run, the clone has no change", status, 0, "## main",
                absent=("?", " M", "known-faults", "HEAD (no branch)"))


SMALL_NOTE = "The name of the greeting is short."


def small_points_list_of_a_local_run(work: Path) -> bool:
    """The scenario "the list of the small points of a local run" (work-item-316): with the clone, the bare origin, and
    the folder of the scenario "a local run", its fake `gh` and fake `docker` on the path, and a contract of the person
    with `review.small_points = "list"`: a run of issue 49, a review whose report holds only a low finding and a note,
    and `charter-local --answer` that starts no agent and writes both points into `small-points.md` with the number of
    the issue and the severity; a record that names the round off and the count 2; a verdict with no reason on the small
    points; and the clone on `main` with no change. The contract of the scenario "a local run" is written back at the
    end."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace("code_blocks = false\n", 'code_blocks = false\nsmall_points = "list"\n', 1))
    try:
        return small_points_steps(work, clone, folder, origin, fake, contract)
    finally:
        contract.write_text(written)


def small_points_steps(work: Path, clone: Path, folder: Path, origin: Path, fake: Path, contract: Path) -> bool:
    name = "the list of the small points of a local run"
    log = work / "small-points.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token", "FAKE_LOG": str(log)}
    local = [str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--issue", "49"]
    run = subprocess.run(local, cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step(f"{name}, the run", run, 0, "outcome: published"):
        return False
    head = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/49"], capture_output=True, text=True).stdout.strip()
    log.unlink()
    listed = folder / "small-points.md"
    answer = subprocess.run([*local, "--answer"], cwd=work, capture_output=True, text=True, check=False,
                            env={**env, "FAKE_HEAD": head, "FAKE_SEVERITY": "low",
                                 "FAKE_NOTES": f"## Notes\n\n- {SMALL_NOTE}",
                                 "FAKE_ANSWERS": "Corrected: the greeting has no test: a test"})
    if not step(f"{name}, the answer starts no agent", answer, 0,
                f"answer: the round for the small points is off (review.small_points = list): {listed}: 2 added",
                "the next step is the verdict, charter-local --verdict", absent=("answer: the small points", "refused")):
        return False
    calls = [json.loads(each) for each in log.read_text().splitlines()]
    agents = [c for c in calls if c[:1] == ["docker"] and "--check" not in c
              and not any(a.endswith(",target=/review,readonly") for a in c)]
    pushed = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/49"], capture_output=True, text=True).stdout.strip()
    shown = subprocess.CompletedProcess([], 0 if not agents and pushed == head else 1, json.dumps(agents), "")
    if not step(f"{name}, no agent, no commit, and no push", shown, 0):
        return False
    if not step(f"{name}, the list", file(listed), 0, f"- #49: low: src/app.py:1: The greeting has no test. (review "
                f"of {head})", f"- #49: note: {SMALL_NOTE} (review of {head})"):
        return False
    records = sorted((folder / "records").glob("*-issue-49-small-points.json"))
    record = subprocess.CompletedProcess([], 0 if len(records) == 1 else 1, records[0].read_text() if records else "", "")
    if not step(f"{name}, the record", record, 0, '"kind": "small points list"', '"small_points": "list"',
                '"listed": 2', '"cost_usd": null', '"turns": null'):
        return False
    tier = contract.read_text()
    contract.write_text(tier.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true"))
    try:
        verdict = subprocess.run([*local, "--verdict"], cwd=work, capture_output=True, text=True, check=False,
                                 env={**env, "FAKE_HEAD": head})
    finally:
        contract.write_text(tier)
    if not step(f"{name}, the verdict", verdict, 0, "ready\n", f"merge: merged at {head}",
                absent=("small points", "a person merges")):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    return step(f"{name}, the clone has no change", status, 0, "## main",
                absent=("?", " M", "small-points", "HEAD (no branch)"))


TEXT_SUMMARY = "The app greets, and a test checks the greeting."


def text_after_an_answer_of_a_local_run(work: Path) -> bool:
    """The scenario "the text of the change request after an answer of a local run" (work-item-317): with the clone,
    the bare origin, and the folder of the scenario "a local run", its fake `gh` and fake `docker` on the path, and a
    contract of the person with a limit of 2 rounds: a run of issue 50, a review with an open finding at `high`, and
    `charter-local --answer` whose stand-in agent ends with a corrected finding and a new summary. The fake `gh` gets
    one call that writes the text of the change request, with the new summary and the line that closes the issue, and
    no call that changes the title; the record of the answer says that the text changed; the clone stays on `main` with
    no change. The contract of the scenario "a local run" is written back at the end."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace("review_loop = 3", "review_loop = 2", 1))
    try:
        return text_after_an_answer_steps(work, clone, folder, origin, fake, contract)
    finally:
        contract.write_text(written)


def text_after_an_answer_steps(work: Path, clone: Path, folder: Path, origin: Path, fake: Path, contract: Path) -> bool:
    name = "the text of the change request after an answer of a local run"
    log = work / "text-after-an-answer.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token", "FAKE_LOG": str(log)}
    local = [str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--issue", "50"]
    run = subprocess.run(local, cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step(f"{name}, the run", run, 0, "outcome: published"):
        return False
    head = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/50"], capture_output=True, text=True).stdout.strip()
    log.unlink()
    answer = subprocess.run([*local, "--answer"], cwd=work, capture_output=True, text=True, check=False,
                            env={**env, "FAKE_HEAD": head, "FAKE_SEVERITY": "high",
                                 "FAKE_ANSWERS": f"Corrected: the greeting has no test: a test\nSummary:\n{TEXT_SUMMARY}"})
    if not step(f"{name}, the answer", answer, 3, "decision: answer: round 1 of 2",
                "answer: the text of the change request is written again from the form and the new summary: ",
                absent=("refused", "not written", "no new summary")):
        return False
    calls = [json.loads(each) for each in log.read_text().splitlines()]
    edits = [c for c in calls if c[:3] == ["gh", "pr", "edit"]]
    titles = [c for c in calls if c[:1] == ["gh"] and "--title" in c]
    body = edits[0][5] if len(edits) == 1 and len(edits[0]) == 6 and edits[0][3:5] == ["run/50", "--body"] else ""
    shown = subprocess.CompletedProcess([], 0 if body and not titles else 1, body + json.dumps(edits + titles), "")
    if not step(f"{name}, one write of the text and no title", shown, 0, "Closes #50\n", TEXT_SUMMARY,
                absent=("The app greets.\n",)):
        return False
    records = sorted((folder / "records").glob("*-issue-50-answer.json"))
    record = subprocess.CompletedProcess([], 0 if len(records) == 1 else 1, records[0].read_text() if records else "", "")
    if not step(f"{name}, the record", record, 0, '"request_text": "written"', '"outcome": "answered"'):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    return step(f"{name}, the clone has no change", status, 0, "## main", absent=("?", " M", "HEAD (no branch)"))


def one_rule_on_both_sides(work: Path) -> bool:
    """The scenario "one rule on both sides": with the clone, the bare origin, and the folder of the scenario "a local
    run", the fake `gh` and the fake `docker` of that scenario on the path, the rules that the local run and a run on
    the code host share give the same result through the commands of charter/bin. A local run whose agent ends with
    the subtype `error_max_turns` and `is_error` false prints `outcome: failed agent`, pushes nothing, and opens no
    change request. The review of a local run and `charter-review code` both refuse a report with no line of the
    highest open severity. A report whose line `Commit:` is not directly under its marker names no commit: the verdict
    of a local run in an agent tier is not ready, names no commit of the report, and merges nothing."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    head = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/7"], capture_output=True, text=True).stdout.strip()
    log = work / "rules.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_HEAD": head}
    local = [str(BIN / "charter-local"), "--contract", str(folder / CONTRACT), "--root", str(clone)]
    # A failed subtype: the local run blocks the result, as a run on the code host does.
    run = subprocess.run([*local, "--issue", "12"], cwd=work, capture_output=True, text=True, check=False,
                         env={**env, "FAKE_SUBTYPE": "error_max_turns"})
    if not step("one rule on both sides, a failed subtype ends a local run", run, 1, "outcome: failed agent",
                "the result of the agent is an error: error_max_turns", absent=("outcome: published",)):
        return False
    pushed = subprocess.run(["git", "-C", str(origin), "rev-parse", "--verify", "--quiet", "run/12"], capture_output=True,
                            text=True)
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    created = [c for c in calls if c[:3] == ["gh", "pr", "create"]]
    shown = subprocess.CompletedProcess([], 0 if pushed.returncode != 0 and not created else 1, pushed.stdout, "")
    if not step("one rule on both sides, a failed subtype pushes nothing and opens no change request", shown, 0):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    if not step("one rule on both sides, the clone is back on its branch", status, 0, "## main", absent=("?", " M")):
        return False
    # The line of the highest open severity: the review of a local run and the command of the code host refuse the
    # same report.
    before = sorted((folder / "reviews").glob("*-issue-7-*.md"))
    run = subprocess.run([*local, "--issue", "7", "--review"], cwd=work, capture_output=True, text=True, check=False,
                         env={**env, "FAKE_NO_SEVERITY": "1"})
    if not step("one rule on both sides, the review of a local run refuses a report with no severity line", run, 1,
                "the report holds no line of the highest open severity", absent=("Highest open severity:",)):
        return False
    shown = subprocess.CompletedProcess([], 0 if sorted((folder / "reviews").glob("*-issue-7-*.md")) == before else 1,
                                        "", "")
    if not step("one rule on both sides, no report is written", shown, 0):
        return False
    report, changed = work / "no-severity.md", work / "no-severity.changed"
    report.write_text(f"<!-- charter-code-review -->\nCommit: {head}\n\n| item | finding |\n\nFiles not read: none\n")
    changed.write_bytes(f"{APP}\0".encode())
    if not step("one rule on both sides, charter-review code refuses a report with no severity line",
                command("charter-review", "code", "--report", str(report), "--changed", str(changed), cwd=work), 1,
                "the report holds no line of the highest open severity", "the report is not complete"):
        return False
    # The line `Commit:` directly under the marker: a report with a blank line between names no commit, so the verdict
    # of a local run in an agent tier gives the merge to a person.
    shutil.rmtree(folder / "reviews", ignore_errors=True)
    shutil.rmtree(folder / "evidence", ignore_errors=True)
    (folder / "reviews").mkdir()
    (folder / "reviews" / f"20261213T000000000000Z-issue-7-{head}.md").write_text(
        f"<!-- charter-code-review -->\n\nCommit: {head}\n\nNo finding.\n\nFiles not read: none\n\nHighest open severity: none\n")
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true"))
    log.unlink()
    try:
        run = subprocess.run([*local, "--issue", "7", "--verdict"], cwd=work, capture_output=True, text=True,
                             check=False, env=env)
    finally:
        contract.write_text(written)
        shutil.rmtree(folder / "reviews", ignore_errors=True)
    if not step("one rule on both sides, a line Commit: not under the marker names no commit", run, 1, "not ready\n",
                f"the newest report names the commit None, not the head commit {head}",
                "merge: a person merges: the verdict is not ready", absent=("merge: merged",)):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    shown = subprocess.CompletedProcess([], 0 if not [c for c in calls if c[:3] == ["gh", "pr", "merge"]] else 1,
                                        json.dumps(calls), "")
    return step("one rule on both sides, no merge for a report that names no commit", shown, 0)


# The fake gh of a list: each issue by its number, the change request of `run/<N>` with the tip of that branch in the
# origin, and a merge that, for the number of FAKE_STOP_AT, writes the stop file of the list.
QUEUE_GH = r'''#!/usr/bin/env python3
import json, os, subprocess, sys, time
args = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(["gh", *args]) + "\n")
if args[:2] == ["api", "user"]:
    print("bob")
elif args[:2] == ["issue", "view"]:
    if args[2] == os.environ.get("FAKE_HOLD_AT"):
        # The first step of this issue holds here until the scenario releases it.
        hold = os.environ["FAKE_HOLD_DIR"]
        open(os.path.join(hold, "started"), "w").write("")
        while not os.path.exists(os.path.join(hold, "release")):
            time.sleep(0.05)
    print(json.dumps({"number": int(args[2]), "title": "The app greets " + args[2], "state": "OPEN",
                      "body": "## Goal\n\nA greeting.\n\n## Acceptance checks\n\n1. It greets.\n\n## Out of scope\n\nNone.\n"}))
elif args[:2] == ["pr", "create"]:
    print("https://github.com/bob/sample-app/pull/" + args[args.index("--head") + 1].split("/")[1])
elif args[:2] == ["pr", "view"] and args[2].isdigit():
    # The wait before a merge (B15): the head commit of `run/<N>` of the origin, and a state the code host can merge.
    head = subprocess.run(["git", "-C", os.environ["FAKE_ORIGIN"], "rev-parse", "run/" + args[2]], capture_output=True,
                          text=True).stdout.strip()
    print(json.dumps({"headRefOid": head, "mergeable": "MERGEABLE"}))
elif args[:2] == ["pr", "view"]:
    number = int(args[2].split("/")[1])
    head = subprocess.run(["git", "-C", os.environ["FAKE_ORIGIN"], "rev-parse", args[2]], capture_output=True,
                          text=True).stdout.strip()
    print(json.dumps({"number": number, "state": "OPEN", "headRefOid": head, "baseRefName": "main",
                      "url": f"https://github.com/bob/sample-app/pull/{number}"}))
elif args[:2] == ["pr", "merge"]:
    wait = os.environ.get("FAKE_WAIT_READY")
    if wait and not os.path.exists(os.environ["FAKE_WAIT_DONE"]):
        # The scenario of the group: the first merge holds until FAKE_WAIT_READY other issues of the list are ready.
        open(os.environ["FAKE_WAIT_DONE"], "w").write("")
        for _ in range(6000):
            try:
                issues = json.load(open(os.environ["FAKE_QUEUE"]))["issues"]
            except (OSError, ValueError, KeyError):
                issues = []
            states = [each.get("state") for each in issues]
            building = [s for s in states if s == "not started" or (s.startswith("at ") and s != "at merge")]
            if states and (states.count("ready") >= int(wait) or not building):
                break
            time.sleep(0.05)
    if os.environ.get("FAKE_MERGES"):
        # The scenario of the merge line: each merge with its start, its end, and the copy of the step that asked it.
        def event(name):
            with open(os.environ["FAKE_MERGES"], "a") as log:
                log.write(json.dumps({"event": name, "number": args[2], "time": time.time(),
                                      "copy": os.environ.get("CHARTER_LOCAL_COPY")}) + "\n")
        event("start")
        time.sleep(0.2)
        event("end")
    move = os.environ.get("FAKE_MOVE_MAIN")
    if move and not os.path.exists(move):
        # The scenario of the way back: at the first merge, once another issue of the list is ready, the main branch
        # of the origin moves with a change of the app that conflicts with the change of each run.
        for _ in range(1200):
            try:
                issues = json.load(open(os.environ["FAKE_QUEUE"]))["issues"]
            except (OSError, ValueError, KeyError):
                issues = []
            if any(each.get("state") == "ready" for each in issues):
                break
            time.sleep(0.05)
        git = ["git", "-c", "user.name=ann", "-c", "user.email=ann@example.invalid"]
        subprocess.run(git + ["clone", "-q", "-b", "main", os.environ["FAKE_ORIGIN"], move], check=True)
        with open(os.path.join(move, "src", "app.py"), "w") as app:
            app.write('print("the main branch moved under the list")\n')
        subprocess.run(git + ["-C", move, "commit", "-q", "-am", "The main branch moves"], check=True)
        subprocess.run(git + ["-C", move, "push", "-q", "origin", "main"], check=True)
    if args[2] == os.environ.get("FAKE_STOP_AT"):
        open(os.environ["FAKE_STOP_FILE"], "w").write("")
else:
    sys.exit(3)
'''


def list_of_a_local_run(work: Path) -> bool:
    """The scenario "a list of issues of a local run": with the clone, the bare origin, and the folder of the scenario "a
    local run", a fake `gh` and a fake `docker` on the path, and a contract of the person whose tier has the approver
    `agent` and `review.code_blocks` true, `charter-local --queue` with two issues runs them in order, prints one line
    for each, writes `queue.json` in the folder of the person, and leaves the clone with no change; with a `queue.stop`
    in the folder before the second issue, it prints `not started` for the second, and the same command continues it."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    queue_fake = work / "queue-fake"
    queue_fake.mkdir()
    (queue_fake / "gh").write_text(QUEUE_GH)
    (queue_fake / "gh").chmod(0o755)
    shutil.copy(fake / "docker", queue_fake / "docker")
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true"))
    log = work / "queue.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{queue_fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_ORIGIN": str(origin), "FAKE_STOP_AT": "8",
           "FAKE_STOP_FILE": str(folder / "queue.stop")}
    queue = [str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--queue", "8", "9"]
    try:
        run = subprocess.run(queue, cwd=work, capture_output=True, text=True, check=False, env=env)
        if not step("a list of issues of a local run, a stop before the second issue", run, 1,
                    "#8: merged\n#9: not started\n", f"queue: {folder / 'queue.json'}\n", "the list stops",
                    absent=("#9: the step",)):
            return False
        state = file(folder / "queue.json")
        if not step("a list of issues of a local run, queue.json in the folder of the person", state, 0,
                    '"numbers": [\n    8,\n    9\n  ]', '"state": "merged"', '"state": "not started"'):
            return False
        env.pop("FAKE_STOP_AT")
        run = subprocess.run(queue, cwd=work, capture_output=True, text=True, check=False, env=env)
        if not step("a list of issues of a local run, the same command continues it", run, 0,
                    "is the stop of an earlier list: removed", "#8: merged\n#9: merged\n",
                    f"queue: {folder / 'queue.json'}\n", absent=("#8: the step",)):
            return False
        calls = [json.loads(line) for line in log.read_text().splitlines()]
        merged = [c[3] for c in calls if c[:3] == ["gh", "pr", "merge"]]
        labelled = [c for c in calls if c[:2] == ["docker", "run"] and c[2:3] == ["--label"]]
        containers = [c for c in calls if c[:1] == ["docker"]]
        written_calls = [c for c in calls if c[1:3] in (["issue", "edit"], ["issue", "comment"], ["pr", "comment"],
                                                       ["pr", "edit"]) or (c[1:2] == ["api"] and c[2:3] != ["user"])]
        shown = subprocess.CompletedProcess([], 0 if merged == ["8", "9"] and containers and len(labelled) == len(containers)
                                            and not written_calls else 1, json.dumps(calls), "")
        if not step("a list of issues of a local run, in order, each container labelled, no write to the tracker",
                    shown, 0):
            return False
    finally:
        contract.write_text(written)
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    if not step("a list of issues of a local run, the clone has no change", status, 0, "## main",
                absent=("?", " M", "queue", "HEAD (no branch)")):
        return False
    return copies_of_a_local_run(work)


def copies_of_a_local_run(work: Path) -> bool:
    """The scenario "the copies of a local run" (work-item-292): with the clone, the bare origin, and the folder of the
    scenario "a local run", a contract of the person with `[lines] on = true` and the tier of the scenario "a list of
    issues of a local run", and its fake `gh` and fake `docker`, `charter-local --queue` with two issues prints the line
    of the copy with its time, merges both, leaves no folder under `copies/`, and leaves the clone on `main` with no
    change and no branch `run/<N>`; then `charter-local --review --issue <n>` on an open change request makes and
    removes its own copy."""
    clone, folder, origin = work / "local-app", work / "local-person", work / "local-origin.git"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true") + "\n[lines]\non = true\ncount = 1\n")
    log = work / "copies.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{work / 'queue-fake'}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_ORIGIN": str(origin)}
    local = [str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone)]
    copies = folder / "copies"
    try:
        run = subprocess.run([*local, "--queue", "10", "11"], cwd=work, capture_output=True, text=True, check=False,
                             env=env)
        made = re.findall(r"^copy: (\S+): made in \d+(?:\.\d+)? seconds$", run.stdout, re.MULTILINE)
        if not step("the copies of a local run, a list in one copy", run, 0, "#10: merged\n#11: merged\n",
                    f"copy: {copies}/", " seconds\n", ": removed\n") or len(made) != 1:
            return False
        left = subprocess.CompletedProcess([], 0 if not copies.exists() or not list(copies.iterdir()) else 1,
                                           str(sorted(copies.iterdir()) if copies.exists() else []), "")
        if not step("the copies of a local run, no folder under copies/ after the list", left, 0):
            return False
        status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone,
                                capture_output=True, text=True)
        if not step("the copies of a local run, the clone has no change", status, 0, "## main",
                    absent=("?", " M", "HEAD (no branch)")):
            return False
        branches = subprocess.run(["git", "branch", "--list", "run/10", "run/11"], cwd=clone, capture_output=True,
                                  text=True)
        if not step("the copies of a local run, the clone has no branch of the list", branches, 0,
                    absent=("run/10", "run/11")):
            return False
        review = subprocess.run([*local, "--issue", "10", "--review"], cwd=work, capture_output=True, text=True,
                                check=False, env=env)
        if not step("the copies of a local run, a review in a copy of its own", review, 0, f"copy: {copies}/",
                    " seconds\n", ": removed\n", "review: ") or (copies.exists() and list(copies.iterdir())):
            return False
    finally:
        contract.write_text(written)
    return lines_of_a_local_run(work)


def lines_of_a_local_run(work: Path) -> bool:
    """The scenario "the lines of a local run" (work-item-293): with the clone, the bare origin, and the folder of the
    scenario "a local run", a contract of the person with `[lines] on = true` and the tier of the scenario "a list of
    issues of a local run", and its fake `gh` and fake `docker`, `charter-local --queue` with three issues and
    `--lines 2` makes two copies, prints the line of the start and of the end of each step with its line and its file,
    merges the three issues, leaves one file of output for each step, leaves no folder under `copies/`, and leaves the
    clone on `main` with no change."""
    clone, folder, origin = work / "local-app", work / "local-person", work / "local-origin.git"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true") + "\n[lines]\non = true\n")
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{work / 'queue-fake'}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(work / "lines.log"), "FAKE_ORIGIN": str(origin)}
    copies, outputs = folder / "copies", folder / "outputs"
    try:
        run = subprocess.run([str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--queue",
                              "12", "13", "14", "--lines", "2"], cwd=work, capture_output=True, text=True, check=False,
                             env=env)
        made = re.findall(r"^copy: (\S+): made in \d+(?:\.\d+)? seconds$", run.stdout, re.MULTILINE)
        starts = re.findall(r"^#(\d+): line ([12]): the step (\w+) starts: (\S+)$", run.stdout, re.MULTILINE)
        ends = re.findall(r"^#(\d+): line ([12]): the step (\w+) ends with the exit code 0: (\S+)$", run.stdout,
                          re.MULTILINE)
        if not step("the lines of a local run, a list of three issues on two lines", run, 0,
                    "#12: merged\n#13: merged\n#14: merged\n", f"copy: {copies}/", ": removed\n",
                    f": line 1: the step run starts: {outputs}/", f": line 2: the step run starts: {outputs}/",
                    absent=("outcome: published\n", "queue: #12: the step")) or len(made) != 2:
            return False
        files = sorted(str(path) for path in outputs.iterdir()) if outputs.is_dir() else []
        steps = sorted((n, s) for n in ("12", "13", "14") for s in ("run", "answer", "verdict"))
        shown = subprocess.CompletedProcess([], 0 if sorted((n, s) for n, _, s, _ in starts) == steps
                                            and sorted((n, s) for n, _, s, _ in ends) == steps
                                            and sorted(path for *_, path in starts) == files
                                            and sorted(path for *_, path in ends) == files else 1,
                                            json.dumps({"starts": starts, "ends": ends, "files": files}), "")
        if not step("the lines of a local run, one file of output for each step", shown, 0):
            return False
        left = subprocess.CompletedProcess([], 0 if not copies.exists() or not list(copies.iterdir()) else 1,
                                           str(sorted(copies.iterdir()) if copies.exists() else []), "")
        if not step("the lines of a local run, no folder under copies/ after the list", left, 0):
            return False
        status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone,
                                capture_output=True, text=True)
        if not step("the lines of a local run, the clone has no change", status, 0, "## main",
                    absent=("?", " M", "HEAD (no branch)")):
            return False
    finally:
        contract.write_text(written)
        shutil.rmtree(outputs, ignore_errors=True)
    return add_to_a_local_run(work)


def add_to_a_local_run(work: Path) -> bool:
    """The scenario "an add to a local run" (work-item-294): with the clone, the bare origin, and the folder of the
    scenario "a local run", a contract of the person with `[lines] on = true` and the tier of the scenario "a list of
    issues of a local run", and its fake `gh` and fake `docker`, `charter-local --queue` with one issue and `--lines 2`
    runs; while its first step runs, `charter-local --add` with two issues exits with 0; the list merges the three
    issues, its summary names them in the order of the list, no folder under `copies/` stays, and the clone stays on
    `main` with no change."""
    clone, folder, origin = work / "local-app", work / "local-person", work / "local-origin.git"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true") + "\n[lines]\non = true\n")
    hold = work / "add-hold"
    hold.mkdir()
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{work / 'queue-fake'}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(work / "add.log"), "FAKE_ORIGIN": str(origin), "FAKE_HOLD_AT": "15",
           "FAKE_HOLD_DIR": str(hold)}
    copies, outputs = folder / "copies", folder / "outputs"
    local = [str(BIN / "charter-local"), "--contract", str(contract)]
    listed = subprocess.Popen([*local, "--root", str(clone), "--queue", "15", "--lines", "2"], cwd=work,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    try:
        for _ in range(2400):
            if (hold / "started").exists() or listed.poll() is not None:
                break
            time.sleep(0.05)
        add = subprocess.run([*local, "--add", "16", "17"], cwd=work, capture_output=True, text=True, check=False,
                             env=env, timeout=300)
        (hold / "release").write_text("")
        out, _ = listed.communicate(timeout=600)
        if not step("an add to a local run, the add while the first step runs", add, 0,
                    "add: #16 #17: taken by the list of the program"):
            return False
        run = subprocess.CompletedProcess(listed.args, listed.returncode, out, "")
        if not step("an add to a local run, the list merges the three issues in the order of the list", run, 0,
                    "queue: #16 #17: added to the list\n", "#15: merged\n#16: merged\n#17: merged\n",
                    f"queue: {folder / 'queue.json'}\n", ": removed\n"):
            return False
        left = subprocess.CompletedProcess([], 0 if not copies.exists() or not list(copies.iterdir()) else 1,
                                           str(sorted(copies.iterdir()) if copies.exists() else []), "")
        if not step("an add to a local run, no folder under copies/ after the list", left, 0):
            return False
        status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone,
                                capture_output=True, text=True)
        if not step("an add to a local run, the clone has no change", status, 0, "## main",
                    absent=("?", " M", "HEAD (no branch)")):
            return False
    finally:
        (hold / "release").write_text("")
        if listed.poll() is None:
            listed.kill()
            listed.wait()
        contract.write_text(written)
        shutil.rmtree(outputs, ignore_errors=True)
    return needs_of_a_local_run(work)


def needs_of_a_local_run(work: Path) -> bool:
    """The scenario "the needs of a local run" (work-item-295): with the clone, the bare origin, and the folder of the
    scenario "a local run", a contract of the person with `[lines] on = true` and the tier of the scenario "a list of
    issues of a local run", and its fake `gh` and fake `docker`, `charter-local --queue 18 19:18 --lines 2`, where issue
    19 needs issue 18 of the list, runs 18 first and 19 after its merge, merges both, prints a summary in the order of
    the list, leaves no folder under `copies/`, and leaves the clone on `main` with no change."""
    clone, folder, origin = work / "local-app", work / "local-person", work / "local-origin.git"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true") + "\n[lines]\non = true\n")
    log = work / "needs.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{work / 'queue-fake'}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_ORIGIN": str(origin)}
    copies, outputs = folder / "copies", folder / "outputs"
    try:
        run = subprocess.run([str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--queue",
                              "18", "19:18", "--lines", "2"], cwd=work, capture_output=True, text=True, check=False,
                             env=env)
        if not step("the needs of a local run, the needed issue first and the other after its merge", run, 0,
                    "#18: merged\n#19: merged\n", f"queue: {folder / 'queue.json'}\n", ": removed\n",
                    absent=("waits for #",)):
            return False
        calls = [json.loads(line) for line in log.read_text().splitlines()]
        merges = [i for i, c in enumerate(calls) if c[:3] == ["gh", "pr", "merge"] and c[3:4] == ["18"]]
        views = [i for i, c in enumerate(calls) if c[:4] == ["gh", "issue", "view", "19"]]
        asked = [c for c in calls if c[:4] == ["gh", "issue", "view", "18"] and "state" == c[-1]]
        shown = subprocess.CompletedProcess([], 0 if merges and views and merges[0] < views[0] and not asked else 1,
                                            json.dumps(calls), "")
        if not step("the needs of a local run, issue 19 starts after the merge of 18, with no question on 18", shown, 0):
            return False
        left = subprocess.CompletedProcess([], 0 if not copies.exists() or not list(copies.iterdir()) else 1,
                                           str(sorted(copies.iterdir()) if copies.exists() else []), "")
        if not step("the needs of a local run, no folder under copies/ after the list", left, 0):
            return False
        status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone,
                                capture_output=True, text=True)
        if not step("the needs of a local run, the clone has no change", status, 0, "## main",
                    absent=("?", " M", "HEAD (no branch)")):
            return False
    finally:
        contract.write_text(written)
        shutil.rmtree(outputs, ignore_errors=True)
    return kept_work_of_a_local_run(work)


def kept_work_of_a_local_run(work: Path) -> bool:
    """The scenario "the kept work of a local run" (work-item-301): with the clone, the bare origin, and the folder of
    the scenario "a local run", a contract of the person with `[lines] on = true` and the tier of the scenario "a list
    of issues of a local run", and its fake `gh` and fake `docker`, `charter-local --queue 20 21`, where the agent of 21
    fails after its change: 20 is merged, the summary names the file of `kept/` on the line of 21, no folder under
    `copies/` stays, the clone stays on `main` with no change, and the printed `git fetch` command brings the branch
    `run/21` with the work of the agent into a new clone of the origin."""
    clone, folder, origin = work / "local-app", work / "local-person", work / "local-origin.git"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true") + "\n[lines]\non = true\n")
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{work / 'queue-fake'}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(work / "kept.log"), "FAKE_ORIGIN": str(origin), "FAKE_FAIL_AT": "21"}
    copies, outputs, kept, fresh = folder / "copies", folder / "outputs", folder / "kept", work / "kept-clone"
    try:
        run = subprocess.run([str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--queue",
                              "20", "21"], cwd=work, capture_output=True, text=True, check=False, env=env)
        summary = re.findall(r"^#21: waits for a person: .*; kept: (\S+)$", run.stdout, re.MULTILINE)
        lines = re.findall(r"^kept: #21: run/21: (\S+): (git fetch \S+ run/21:run/21)$", run.stdout, re.MULTILINE)
        files = sorted(str(path) for path in kept.iterdir()) if kept.is_dir() else []
        if not step("the kept work of a local run, a list with one failed run", run, 3, "#20: merged\n",
                    f"; kept: {kept}/", ": removed\n") or len(files) != 1 or summary != files \
                or [file for file, _ in lines] != files:
            print(f"  the files of kept/: {files}; the summary: {summary}; the lines: {lines}")
            return False
        left = subprocess.CompletedProcess([], 0 if not copies.exists() or not list(copies.iterdir()) else 1,
                                           str(sorted(copies.iterdir()) if copies.exists() else []), "")
        if not step("the kept work of a local run, no folder under copies/ after the list", left, 0):
            return False
        status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone,
                                capture_output=True, text=True)
        if not step("the kept work of a local run, the clone has no change", status, 0, "## main",
                    absent=("?", " M", "HEAD (no branch)")):
            return False
        branches = subprocess.run(["git", "branch", "--list", "run/*"], cwd=clone, capture_output=True, text=True)
        if not step("the kept work of a local run, the clone has no branch of the list", branches, 0,
                    absent=("run/20", "run/21")):
            return False
        subprocess.run(["git", "clone", "-q", str(origin), str(fresh)], capture_output=True, check=True)
        fetch = subprocess.run(shlex.split(lines[0][1]), cwd=fresh, capture_output=True, text=True)
        if not step("the kept work of a local run, the printed git fetch brings the branch into a new clone", fetch,
                    0):
            return False
        shown = subprocess.run(["git", "show", "run/21:" + APP], cwd=fresh, capture_output=True, text=True)
        if not step("the kept work of a local run, the branch holds the work of the agent", shown, 0,
                    "hello from the sample product"):
            return False
    finally:
        contract.write_text(written)
        shutil.rmtree(outputs, ignore_errors=True)
        shutil.rmtree(kept, ignore_errors=True)
        shutil.rmtree(fresh, ignore_errors=True)
    return measure_of_a_list_of_a_local_run(work)


def measure_of_a_list_of_a_local_run(work: Path) -> bool:
    """The scenario "the measure of a list of a local run" (work-item-303): with the clone, the bare origin, and the
    folder of the scenario "a local run", a contract of the person with `[lines] on = true` and the tier of the scenario
    "a list of issues of a local run", and its fake `gh` and fake `docker`, `charter-local --queue 22 23 --lines 2`
    merges both issues; after the summary the output holds a line `measure: ` for each issue and one of the list; one
    new file under `measures/` holds each step of both issues with its times and its exit code, and a `ready` and a
    `merged` for each issue; and the clone stays on `main` with no change."""
    clone, folder, origin = work / "local-app", work / "local-person", work / "local-origin.git"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true") + "\n[lines]\non = true\n")
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{work / 'queue-fake'}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(work / "measure.log"), "FAKE_ORIGIN": str(origin)}
    measures, outputs = folder / "measures", folder / "outputs"
    before = set(measures.glob("*.json")) if measures.is_dir() else set()
    try:
        run = subprocess.run([str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--queue",
                              "22", "23", "--lines", "2"], cwd=work, capture_output=True, text=True, check=False,
                             env=env)
        if not step("the measure of a list of a local run, a list of two issues on two lines", run, 0,
                    "#22: merged\n#23: merged\n", f"queue: {folder / 'queue.json'}\n"):
            return False
        lines = run.stdout.splitlines()
        at = lines.index(f"queue: {folder / 'queue.json'}")
        shown = lines[at + 1:]
        made = sorted(set(measures.glob("*.json")) - before) if measures.is_dir() else []
        printed = (len(shown) == 4 and shown[0].startswith("measure: #22: start to ready ")
                   and shown[1].startswith("measure: #23: start to ready ")
                   and shown[2].startswith("measure: the list: work ") and " lines 2; merged 2; " in shown[2]
                   and len(made) == 1 and shown[3] == f"measure: {made[0]}")
        if not step("the measure of a list of a local run, the lines of the measure after the summary",
                    subprocess.CompletedProcess([], 0 if printed else 1, json.dumps({"shown": shown,
                                                                                     "made": [str(p) for p in made]}),
                                                ""), 0):
            return False
        data = json.loads(made[0].read_text())
        issues = {each["number"]: each for each in data.get("issues", [])}
        whole = sorted(issues) == [22, 23] and all(
            [each["step"] for each in issues[n]["steps"]] == ["run", "answer", "verdict"]
            and all(each["code"] == 0 and each["start"] <= each["end"] and each["line"] in (1, 2)
                    and each["start"].endswith("+00:00") for each in issues[n]["steps"])
            and issues[n]["ready"] and issues[n]["merged"] and issues[n]["ready"] <= issues[n]["merged"]
            # Since work-item-307 the answer with no commit and the verdict take the kept result of the head commit:
            # the runs and the kept results count apart.
            and issues[n]["checks"] >= 1 and issues[n]["checks"] + issues[n]["kept_checks"] >= 2
            and issues[n]["agent_starts"] >= 2
            for n in (22, 23))
        if not step("the measure of a list of a local run, the file holds each step with its times and its code",
                    subprocess.CompletedProcess([], 0 if whole and data.get("lines") == 2 else 1,
                                                json.dumps(data)[:4000], ""), 0):
            return False
        status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone,
                                capture_output=True, text=True)
        if not step("the measure of a list of a local run, the clone has no change", status, 0, "## main",
                    absent=("?", " M", "HEAD (no branch)")):
            return False
    finally:
        contract.write_text(written)
        shutil.rmtree(outputs, ignore_errors=True)
        shutil.rmtree(measures, ignore_errors=True)
    return merge_line_of_a_local_run(work)


def merge_line_of_a_local_run(work: Path) -> bool:
    """The scenario "the merge line of a local run" (work-item-304): with the clone, the bare origin, and the folder of
    the scenario "a local run", a contract of the person with `[lines] on = true` and `merge_line = true` and the tier of
    the scenario "a list of issues of a local run", and its fake `gh` and fake `docker`, `charter-local --queue 24 25 26
    --lines 2` merges the three issues: the merges of the fake `gh` came one at a time from the copy of the merge line,
    in the order of `ready`; the output holds the line of the start and of the end of each merge; no folder under
    `copies/` stays; and the clone stays on `main` with no change."""
    clone, folder, origin = work / "local-app", work / "local-person", work / "local-origin.git"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true")
                        + "\n[lines]\non = true\nmerge_line = true\n")
    merges = work / "merge-line-merges.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{work / 'queue-fake'}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(work / "merge-line.log"), "FAKE_ORIGIN": str(origin), "FAKE_MERGES": str(merges)}
    copies, outputs, measures = folder / "copies", folder / "outputs", folder / "measures"
    try:
        run = subprocess.run([str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--queue",
                              "24", "25", "26", "--lines", "2"], cwd=work, capture_output=True, text=True, check=False,
                             env=env)
        if not step("the merge line of a local run, a list of three issues on two build lines", run, 0,
                    "#24: merged\n#25: merged\n#26: merged\n", f"queue: {folder / 'queue.json'}\n",
                    absent=("#24: line 1: the step merge", "#24: line 2: the step merge")):
            return False
        data = json.loads((folder / "queue.json").read_text())
        merge_copy = (data.get("merge_copy") or {}).get("path")
        events = [json.loads(line) for line in merges.read_text().splitlines()] if merges.exists() else []
        pairs = list(zip(events[0::2], events[1::2]))
        one_at_a_time = len(events) == 6 and all(
            first["event"] == "start" and second["event"] == "end" and first["number"] == second["number"]
            for first, second in pairs)
        measure = json.loads(Path(data["measure"]).read_text())
        ready = [str(each["number"]) for each in sorted(measure["issues"], key=lambda each: each["ready"] or "")]
        order = [first["number"] for first, _ in pairs]
        from_merge_line = bool(merge_copy) and {each["copy"] for each in events} == {merge_copy}
        shown = subprocess.CompletedProcess([], 0 if one_at_a_time and order == ready and from_merge_line else 1,
                                            json.dumps({"events": events, "ready": ready, "copy": merge_copy}), "")
        if not step("the merge line of a local run, the merges one at a time from the merge line in the order of ready",
                    shown, 0):
            return False
        starts = re.findall(r"^#(\d+): merge line: the merge starts: (\S+)$", run.stdout, re.MULTILINE)
        ends = re.findall(r"^#(\d+): merge line: the merge ends with the exit code 0: (\S+)$", run.stdout, re.MULTILINE)
        # work-item-306: two issues that become ready at the same moment are one group, with its two lines.
        starts += re.findall(r"^merge line: the group ((?:#\d+ ?)+): the test starts: (\S+)$", run.stdout, re.MULTILINE)
        ends += re.findall(r"^merge line: the group ((?:#\d+ ?)+): the test ends with the exit code 0: (\S+)$",
                           run.stdout, re.MULTILINE)
        covered = sorted(n for names, _ in starts for n in re.findall(r"\d+", names))
        lines = subprocess.CompletedProcess([], 0 if covered == ["24", "25", "26"]
                                            and sorted(starts) == sorted(ends) else 1,
                                            json.dumps({"starts": starts, "ends": ends}), "")
        if not step("the merge line of a local run, the start and the end of each merge", lines, 0):
            return False
        left = subprocess.CompletedProcess([], 0 if not copies.exists() or not list(copies.iterdir()) else 1,
                                           str(sorted(copies.iterdir()) if copies.exists() else []), "")
        if not step("the merge line of a local run, no folder under copies/ after the list", left, 0):
            return False
        status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone,
                                capture_output=True, text=True)
        if not step("the merge line of a local run, the clone has no change", status, 0, "## main",
                    absent=("?", " M", "HEAD (no branch)")):
            return False
    finally:
        contract.write_text(written)
        shutil.rmtree(outputs, ignore_errors=True)
        shutil.rmtree(measures, ignore_errors=True)
    return way_back_of_the_merge_line_of_a_local_run(work)


def way_back_of_the_merge_line_of_a_local_run(work: Path) -> bool:
    """The scenario "the way back of the merge line of a local run" (work-item-305): with the clone, the bare origin,
    and the folder of the scenario "a local run", a contract of the person with `[lines] on = true` and `merge_line =
    true` and the tier of the scenario "a list of issues of a local run", and the fake `gh` and fake `docker` of the
    scenario "the merge line of a local run", `charter-local --queue 27 28 29 --lines 2`, where the fake `gh` moves the
    main branch of the origin with a conflicting change at the first merge, once another issue is ready: that issue
    goes `back to build`, an agent on a build line takes the main branch in, and the issue comes back `ready` and is
    `merged`; each issue is `merged`; the merges of the fake `gh` came one at a time from the copy of the merge line; no
    folder under `copies/` stays; and the clone stays on `main` with no change."""
    clone, folder, origin = work / "local-app", work / "local-person", work / "local-origin.git"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true")
                        + "\n[lines]\non = true\nmerge_line = true\n")
    merges = work / "way-back-merges.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{work / 'queue-fake'}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(work / "way-back.log"), "FAKE_ORIGIN": str(origin), "FAKE_MERGES": str(merges),
           "FAKE_MOVE_MAIN": str(work / "way-back-main"), "FAKE_QUEUE": str(folder / "queue.json")}
    copies, outputs, measures = folder / "copies", folder / "outputs", folder / "measures"
    try:
        run = subprocess.run([str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--queue",
                              "27", "28", "29", "--lines", "2"], cwd=work, capture_output=True, text=True, check=False,
                             env=env)
        if not step("the way back of the merge line of a local run, a list of three issues on two build lines", run, 0,
                    "#27: merged\n#28: merged\n#29: merged\n", f"queue: {folder / 'queue.json'}\n",
                    f": back to build: verdict: merge: back to build: the main branch main conflicts with the head "
                    f"commit ", absent=(": waits for a person:",)):
            return False
        data = json.loads((folder / "queue.json").read_text())
        back = [each["number"] for each in data["issues"] if each.get("times_back")]
        steps = {number: re.findall(rf"^#{number}: line \d: the step (\w+) starts: ", run.stdout, re.MULTILINE)
                 for number in back}
        # Each issue that went back: its build steps, then the way back on a build line, review, answer, and decision.
        way_back = bool(back) and all(found[:6] == ["run", "answer", "verdict", "review", "answer", "verdict"]
                                      for found in steps.values())
        shown = subprocess.CompletedProcess([], 0 if way_back else 1, json.dumps({"back": back, "steps": steps}), "")
        if not step("the way back of the merge line of a local run, the issue went back and came back ready", shown, 0):
            return False
        merge_copy = (data.get("merge_copy") or {}).get("path")
        events = [json.loads(line) for line in merges.read_text().splitlines()] if merges.exists() else []
        pairs = list(zip(events[0::2], events[1::2]))
        one_at_a_time = len(events) == 6 and all(
            first["event"] == "start" and second["event"] == "end" and first["number"] == second["number"]
            for first, second in pairs)
        from_merge_line = bool(merge_copy) and {each["copy"] for each in events} == {merge_copy}
        shown = subprocess.CompletedProcess([], 0 if one_at_a_time and from_merge_line else 1,
                                            json.dumps({"events": events, "copy": merge_copy}), "")
        if not step("the way back of the merge line of a local run, the merges one at a time from the merge line",
                    shown, 0):
            return False
        left = subprocess.CompletedProcess([], 0 if not copies.exists() or not list(copies.iterdir()) else 1,
                                           str(sorted(copies.iterdir()) if copies.exists() else []), "")
        if not step("the way back of the merge line of a local run, no folder under copies/ after the list", left, 0):
            return False
        status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone,
                                capture_output=True, text=True)
        if not step("the way back of the merge line of a local run, the clone has no change", status, 0, "## main",
                    absent=("?", " M", "HEAD (no branch)")):
            return False
    finally:
        contract.write_text(written)
        shutil.rmtree(outputs, ignore_errors=True)
        shutil.rmtree(measures, ignore_errors=True)
    return group_of_the_merge_line_of_a_local_run(work)


def group_of_the_merge_line_of_a_local_run(work: Path) -> bool:
    """The scenario "the group of the merge line of a local run" (work-item-306): with the clone, the bare origin, and
    the folder of the scenario "a local run", a contract of the person with `[lines] on = true` and `merge_line = true`
    and the tier of the scenario "a list of issues of a local run", and the fake `gh` and fake `docker` of the scenario
    "the merge line of a local run", `charter-local --queue 30 31 32 --lines 3`, where the first merge of the fake `gh`
    holds until two other issues are ready: the two are tested as one group with one run of the check commands, each
    issue is `merged`, the merges of the fake `gh` came one at a time from the merge line in the order of `ready`, one
    file of `outputs/` names both issues of the group, the measure names a group of size 2, no folder under `copies/`
    stays, and the clone stays on `main` with no change."""
    clone, folder, origin = work / "local-app", work / "local-person", work / "local-origin.git"
    contract = folder / CONTRACT
    written = contract.read_text()
    contract.write_text(written.replace('approver = "leader"', 'approver = "agent"')
                        .replace("code_blocks = false", "code_blocks = true")
                        + "\n[lines]\non = true\nmerge_line = true\n")
    merges = work / "group-merges.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{work / 'queue-fake'}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(work / "group.log"), "FAKE_ORIGIN": str(origin), "FAKE_MERGES": str(merges),
           "FAKE_WAIT_READY": "2", "FAKE_WAIT_DONE": str(work / "group-wait"), "FAKE_QUEUE": str(folder / "queue.json")}
    copies, outputs, measures = folder / "copies", folder / "outputs", folder / "measures"
    try:
        run = subprocess.run([str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--queue",
                              "30", "31", "32", "--lines", "3"], cwd=work, capture_output=True, text=True, check=False,
                             env=env)
        if not step("the group of the merge line of a local run, a list of three issues on three build lines", run, 0,
                    "#30: merged\n#31: merged\n#32: merged\n", f"queue: {folder / 'queue.json'}\n",
                    "merge line: the group #", "measure: groups: #", absent=(": waits for a person:",)):
            return False
        data = json.loads((folder / "queue.json").read_text())
        measure = json.loads(Path(data["measure"]).read_text())
        groups = measure.get("groups") or []
        quality = tomllib.loads(contract.read_text()).get("checks", {}).get("quality", [])
        files = sorted(outputs.glob("*-group-*-merge.log")) if outputs.is_dir() else []
        named = [re.search(r"-group-(\d+)-(\d+)-merge\.log$", path.name) for path in files]
        one_group = (len(groups) == 1 and groups[0]["size"] == 2 and groups[0]["checks"] == len(quality)
                     and len(files) == 1 and named[0] is not None
                     and [int(n) for n in named[0].groups()] == groups[0]["issues"]
                     and f"measure: groups: #{groups[0]['issues'][0]} #{groups[0]['issues'][1]} (size 2)" in run.stdout)
        shown = subprocess.CompletedProcess([], 0 if one_group else 1, json.dumps({"groups": groups, "files": [
            str(path) for path in files], "quality": quality}), "")
        if not step("the group of the merge line of a local run, one group of two with one run of the check commands",
                    shown, 0):
            return False
        merge_copy = (data.get("merge_copy") or {}).get("path")
        events = [json.loads(line) for line in merges.read_text().splitlines()] if merges.exists() else []
        pairs = list(zip(events[0::2], events[1::2]))
        one_at_a_time = len(events) == 6 and all(
            first["event"] == "start" and second["event"] == "end" and first["number"] == second["number"]
            for first, second in pairs)
        ready = [str(each["number"]) for each in sorted(measure["issues"], key=lambda each: each["ready"] or "")]
        order = [first["number"] for first, _ in pairs]
        from_merge_line = bool(merge_copy) and {each["copy"] for each in events} == {merge_copy}
        shown = subprocess.CompletedProcess([], 0 if one_at_a_time and order == ready and from_merge_line else 1,
                                            json.dumps({"events": events, "ready": ready, "copy": merge_copy}), "")
        if not step("the group of the merge line of a local run, the merges one at a time from the merge line in the "
                    "order of ready", shown, 0):
            return False
        left = subprocess.CompletedProcess([], 0 if not copies.exists() or not list(copies.iterdir()) else 1,
                                           str(sorted(copies.iterdir()) if copies.exists() else []), "")
        if not step("the group of the merge line of a local run, no folder under copies/ after the list", left, 0):
            return False
        status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone,
                                capture_output=True, text=True)
        if not step("the group of the merge line of a local run, the clone has no change", status, 0, "## main",
                    absent=("?", " M", "HEAD (no branch)")):
            return False
    finally:
        contract.write_text(written)
        shutil.rmtree(outputs, ignore_errors=True)
        shutil.rmtree(measures, ignore_errors=True)
    return True


def main_branch_of_a_local_run(work: Path) -> bool:
    """The scenario "the main branch of a local run" (work-item-281): with the clone, the bare origin, and the folder of
    the scenario "a local run", a fake `gh` and a fake `docker` on the path, a commit on the main branch of the origin
    that conflicts with `run/7`: `charter-local --review` prints the line of the conflict, the agent of the fake
    `docker` writes the file again with no mark, one merge commit is pushed to `run/7` of the origin, the report names
    it, and a record of the kind `main branch` is written. The file that the agent writes holds a line `=======`
    alone, as under a heading: it is no mark of a conflict (small-points-of-iteration-7). Then a commit with no conflict
    and a check command that writes `git remote get-url origin` of its work tree: in the copy of the test it is the
    address of the bare origin, not the path of the clone (work-item-349). A second commit that conflicts, with an agent that fails:
    the exit code 3 and the line `merge: a person merges:`. The clone is on `main` with no change."""
    clone, folder, origin, fake = work / "local-app", work / "local-person", work / "local-origin.git", work / "fake"
    other = work / "main-other"

    def move_main(text: str) -> str:
        if not other.exists():
            subprocess.run(["git", "clone", "-q", "-b", "main", str(origin), str(other)], capture_output=True, check=True)
        subprocess.run(["git", "-C", str(other), "pull", "-q", "origin", "main"], capture_output=True, check=True)
        (other / APP).write_text(text)
        for args in (["-c", "user.name=ann", "-c", "user.email=ann@example.invalid", "commit", "-q", "-am",
                      "The main branch moves"], ["push", "-q", "origin", "main"]):
            subprocess.run(["git", "-C", str(other), *args], capture_output=True, check=True)
        return subprocess.run(["git", "-C", str(other), "rev-parse", "HEAD"], capture_output=True, text=True,
                              check=True).stdout.strip()

    def tip_of_run() -> str:
        return subprocess.run(["git", "-C", str(origin), "rev-parse", "run/7"], capture_output=True,
                              text=True).stdout.strip()

    head = tip_of_run()
    tip = move_main('print("the main branch greets")\n')
    log = work / "main.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_HEAD": head}
    review = [str(BIN / "charter-local"), "--contract", str(folder / CONTRACT), "--root", str(clone), "--issue", "7",
              "--review"]
    run = subprocess.run(review, cwd=work, capture_output=True, text=True, check=False,
                         env={**env, "FAKE_HEADING": "1"})
    new = tip_of_run()
    merged = subprocess.run(["git", "-C", str(origin), "show", f"{new}:{APP}"], capture_output=True, text=True).stdout
    parents = subprocess.run(["git", "-C", str(origin), "rev-list", "--parents", "-n", "1", new], capture_output=True,
                             text=True).stdout.split()[1:]
    reports = sorted((folder / "reviews").glob(f"*-issue-7-{new}.md"))
    records = sorted((folder / "records").glob("*-issue-7-main.json"))
    good = run.returncode == 0 and parents == [head, tip] and len(reports) == 1 and len(records) == 1
    shown = subprocess.CompletedProcess([], 0 if good else 1, run.stdout + "".join(p.read_text() for p in reports)
                                        + "".join(p.read_text() for p in records) + "the merged file:\n" + merged,
                                        run.stderr)
    if not step("the main branch of a local run, the conflict", shown, 0,
                f"main branch: main at {tip} conflicts with {head}: {APP}",
                f"main branch: the merge commit {new} is pushed to run/7 of origin", f"Commit: {new}\n",
                '"kind": "main branch"', '"outcome": "resolved"', "the merged file:\n\"\"\"The sample product\n=======\n",
                absent=("refused", "not written", "a mark of a conflict stays")):
        return False
    # The remote of the copy (work-item-349): the main branch moves with a new file and no conflict; the check command
    # of a copy of the contract writes `git remote get-url origin` of its work tree to a file, and the file holds the
    # address of the bare origin, the `origin` of the clone, not the path of the clone.
    if not other.exists():
        subprocess.run(["git", "clone", "-q", "-b", "main", str(origin), str(other)], capture_output=True, check=True)
    (other / "notes.txt").write_text("the main branch moves with no conflict\n")
    for args in (["add", "notes.txt"], ["-c", "user.name=ann", "-c", "user.email=ann@example.invalid", "commit", "-q",
                                        "-m", "The main branch moves with no conflict"], ["push", "-q", "origin", "main"]):
        subprocess.run(["git", "-C", str(other), *args], capture_output=True, check=True)
    address_file, copy_contract = work / "main-copy-origin.txt", folder / "charter-main-copy.toml"
    written = (folder / CONTRACT).read_text()
    changed = written.replace(f'quality = ["{PRODUCT_COMMAND}"]',
                              f'quality = ["git remote get-url origin > {shlex.quote(str(address_file))}"]', 1)
    if changed == written:
        return step("the main branch of a local run, the remote of the copy, the contract",
                    subprocess.CompletedProcess([], 1, written, ""), 0)
    copy_contract.write_text(changed)
    try:
        run = subprocess.run([str(BIN / "charter-local"), "--contract", str(copy_contract), "--root", str(clone),
                              "--issue", "7", "--review"], cwd=work, capture_output=True, text=True, check=False,
                             env={**env, "FAKE_RUN_CHECKS": "1", "FAKE_HEAD": new})
    finally:
        copy_contract.unlink()
    address = subprocess.run(["git", "-C", str(clone), "remote", "get-url", "origin"], capture_output=True,
                             text=True).stdout.strip()
    found = address_file.read_text().strip() if address_file.exists() else ""
    shown = subprocess.CompletedProcess([], 0 if found == address and found != str(clone.resolve()) else 1,
                                        f"{run.stdout}the address of origin in the copy: {found}\n", run.stderr)
    if not step("the main branch of a local run, the remote of the copy", shown, 0,
                "with no conflict, and each check passes", f"the address of origin in the copy: {address}\n",
                absent=("refused",)):
        return False
    tip = move_main('print("the main branch greets again")\n')
    run = subprocess.run(review, cwd=work, capture_output=True, text=True, check=False,
                         env={**env, "FAKE_HEAD": new, "FAKE_SUBTYPE": "error_max_turns"})
    if not step("the main branch of a local run, a turn that does not resolve", run, 3,
                f"merge: a person merges: the main branch main conflicts with the head commit {new}: {APP}",
                "main branch: the turn failed: failed agent", absent=("refused", "is pushed")):
        return False
    if tip_of_run() != new:
        return step("the main branch of a local run, a turn that does not resolve pushes nothing",
                    subprocess.CompletedProcess([], 1, tip_of_run(), ""), 0)
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    return step("the main branch of a local run, the clone has no change", status, 0, "## main",
                absent=("?", " M", "records", "HEAD (no branch)"))


# The fake docker of the scenario "the newest main branch before the checks of a local run" (work-item-347): the one of
# the local run, whose agent runs the shell line FAKE_MOVE_MAIN, a commit on the main branch of the origin, while it
# works.
NEWEST_DOCKER = LOCAL_DOCKER.replace(
    'elif "--check" not in args:\n',
    'elif "--check" not in args:\n'
    '    if os.environ.get("FAKE_MOVE_MAIN"):\n'
    '        subprocess.run(["sh", "-c", os.environ["FAKE_MOVE_MAIN"]], capture_output=True, check=True)\n', 1)
# The check command of that scenario, as the check of a real repo: it fetches the main branch and refuses a head commit
# that does not hold it.
NEWEST_CHECK = "git fetch -q origin main && git merge-base --is-ancestor FETCH_HEAD HEAD"


def newest_main_before_the_checks(work: Path) -> bool:
    """The scenario "the newest main branch before the checks of a local run" (work-item-347): with the clone, the bare
    origin, and the folder of the scenario "a local run", and a copy of its contract that holds `run.newest_main = true`
    and a check command that refuses a head commit that does not hold `origin/main`, a fake agent that moves the main
    branch of the origin while it works, with no conflict: `charter-local --issue 51` ends as a published run, the
    pushed tip of `run/51` is a merge commit whose parents are the commit of the agent and the moved tip, the record
    names that merge in `main_merge`, and the clone is back on `main` with no change."""
    clone, folder, origin = work / "local-app", work / "local-person", work / "local-origin.git"
    fake, other = work / "fake-newest", work / "newest-other"
    fake.mkdir()
    (fake / "gh").write_text(LOCAL_GH)
    (fake / "docker").write_text(NEWEST_DOCKER)
    for name in ("gh", "docker"):
        (fake / name).chmod(0o755)
    subprocess.run(["git", "clone", "-q", "-b", "main", str(origin), str(other)], capture_output=True, check=True)
    move = (f"echo moved > {shlex.quote(str(other / 'notes.txt'))} && git -C {shlex.quote(str(other))} add . && "
            f"git -C {shlex.quote(str(other))} -c user.name=ann -c user.email=ann@example.invalid commit -q -m moves && "
            f"git -C {shlex.quote(str(other))} push -q origin main")
    contract = folder / "charter-newest.toml"
    written = (folder / CONTRACT).read_text()
    changed = written.replace('answer_start = "factory"\n', 'answer_start = "factory"\nnewest_main = true\n', 1)
    changed = changed.replace(f'quality = ["{PRODUCT_COMMAND}"]', f'quality = ["{PRODUCT_COMMAND}", "{NEWEST_CHECK}"]', 1)
    if changed.count("\nnewest_main = true\n") != 1 or NEWEST_CHECK not in changed:
        return step("the newest main branch before the checks of a local run, the contract",
                    subprocess.CompletedProcess([], 1, changed, ""), 0)
    contract.write_text(changed)
    try:
        env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
               "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
               "FAKE_LOG": str(work / "newest.log"), "FAKE_RUN_CHECKS": "1", "FAKE_MOVE_MAIN": move}
        base = subprocess.run(["git", "-C", str(origin), "rev-parse", "main"], capture_output=True, text=True,
                              check=True).stdout.strip()
        run = subprocess.run([str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone),
                              "--issue", "51"], cwd=work, capture_output=True, text=True, check=False, env=env)
        tip = subprocess.run(["git", "-C", str(origin), "rev-parse", "main"], capture_output=True, text=True,
                             check=True).stdout.strip()
        pushed = subprocess.run(["git", "-C", str(origin), "rev-parse", "run/51"], capture_output=True,
                                text=True).stdout.strip()
        if not step("the newest main branch before the checks of a local run, the run", run, 0, "outcome: published",
                    f"local run: check: {NEWEST_CHECK}\n", f"main branch: main at {tip} is merged into ",
                    f"the merge commit {pushed}", absent=("refused", "failed check")):
            return False
        parents = subprocess.run(["git", "-C", str(origin), "rev-list", "--parents", "-n", "1", pushed],
                                 capture_output=True, text=True).stdout.split()[1:]
        agent = parents[0] if parents else ""
        first = subprocess.run(["git", "-C", str(origin), "rev-list", "--parents", "-n", "1", agent],
                               capture_output=True, text=True).stdout.split()[1:]
        good = tip != base and len(parents) == 2 and parents[1] == tip and first == [base]
        if not step("the newest main branch before the checks of a local run, the merge commit",
                    subprocess.CompletedProcess([], 0 if good else 1, json.dumps([base, tip, parents, first]), ""), 0):
            return False
        records = sorted((folder / "records").glob("*-issue-51.json"))
        data = json.loads(records[-1].read_text()) if records else {}
        good = data.get("main_merge") == {"branch": "main", "tip": tip, "commit": pushed} and data.get("commit") == pushed
        if not step("the newest main branch before the checks of a local run, the record",
                    subprocess.CompletedProcess([], 0 if good else 1, json.dumps(data), ""), 0):
            return False
        status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone,
                                capture_output=True, text=True)
        return step("the newest main branch before the checks of a local run, the clone has no change", status, 0,
                    "## main", absent=("?", " M", "records", "HEAD (no branch)"))
    finally:
        contract.unlink()


# The fake gh of the scenario "the headings of a ready issue of a local run": the issue has the text of FAKE_BODY.
HEADINGS_GH = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(["gh", *args]) + "\n")
if args[:2] == ["api", "user"]:
    print("bob")
elif args[:2] == ["issue", "view"]:
    print(json.dumps({"number": 7, "title": "The app greets", "state": "OPEN", "body": os.environ["FAKE_BODY"]}))
elif args[:2] == ["pr", "create"]:
    print("https://github.com/bob/headings-app/pull/1")
'''
HEADINGS = ("### Goal", "### Done when", "### Out of scope")


def headings_of_a_local_run(work: Path) -> bool:
    """The scenario "the headings of a ready issue of a local run": with a clone, a bare origin, and a folder of a person
    written by `charter-person` with the three headings of level three, a fake `gh` and the fake `docker` of the
    scenario "a local run" on the path, `charter-local --issue` on an issue with the headings of today prints
    `outcome: not ready` and names `### Done when`, and on an issue with `### Goal`, `### Done when`, and
    `### Out of scope` prints `outcome: published`; the fake `gh` records no `gh issue edit` and no `gh issue comment`,
    and the clone has no change."""
    clone, folder, origin = work / "headings-app", work / "headings-person", work / "headings-origin.git"
    fake = work / "headings-fake"
    (clone / "src").mkdir(parents=True)
    fake.mkdir()
    (clone / APP).write_text(APP_TEXT)
    for args in (["init", "-q", "-b", "main"], ["config", "user.name", "bob"],
                 ["config", "user.email", "bob@example.invalid"], ["add", "."], ["commit", "-q", "-m", "one"],
                 ["init", "-q", "--bare", str(origin)], ["remote", "add", "origin", str(origin)],
                 ["push", "-q", "origin", "main"]):
        subprocess.run(["git", *args], cwd=clone, capture_output=True, check=True)
    if not step("the headings of a ready issue, the folder",
                command("charter-person", "--folder", str(folder), "--target", str(clone), "--repo", "headings-app",
                        "--person", "bob", "--quality", PRODUCT_COMMAND, "--goal-heading", HEADINGS[0],
                        "--checks-heading", HEADINGS[1], "--out-of-scope-heading", HEADINGS[2],
                        "--isolation", "container", cwd=work), 0,
                "written:"):
        return False
    record_of_a_build(folder)
    if not step("the headings of a ready issue, the contract", file(folder / CONTRACT), 0,
                '[issue]\ngoal = "### Goal"\nchecks = "### Done when"\nout_of_scope = "### Out of scope"\n'):
        return False
    (fake / "gh").write_text(HEADINGS_GH)
    (fake / "gh").chmod(0o755)
    shutil.copy(work / "fake" / "docker", fake / "docker")
    log = work / "headings.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token", "FAKE_LOG": str(log)}

    def run(goal: str, checks: str, out: str) -> subprocess.CompletedProcess:
        text = f"{goal}\n\nA greeting.\n\n{checks}\n\n1. It greets.\n\n{out}\n\nNone.\n"
        return subprocess.run([str(BIN / "charter-local"), "--contract", str(folder / CONTRACT), "--root", str(clone),
                               "--issue", "7"], cwd=work, capture_output=True, text=True, check=False,
                              env={**env, "FAKE_BODY": text})

    if not step("the headings of a ready issue, an issue in the form of today",
                run("## Goal", "## Acceptance checks", "## Out of scope"), 1, "outcome: not ready", "`### Done when`",
                absent=("outcome: published",)):
        return False
    if not step("the headings of a ready issue, an issue in the form of the repo", run(*HEADINGS), 0,
                "outcome: published", "https://github.com/bob/headings-app/pull/1"):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    written = [c for c in calls if c[:3] in (["gh", "issue", "edit"], ["gh", "issue", "comment"])]
    shown = subprocess.CompletedProcess([], 0 if not written else 1, json.dumps(written), "")
    if not step("the headings of a ready issue, no write to the issue", shown, 0):
        return False
    status = subprocess.run(["git", "status", "--porcelain", "--ignored", "--branch"], cwd=clone, capture_output=True,
                            text=True)
    return step("the headings of a ready issue, the clone has no change", status, 0, "## main",
                absent=("?", " M", "records"))


def numbers_of_a_local_run(work: Path) -> bool:
    """The scenario "the numbers of the checks of a local run": with a clone, a bare origin, and a folder of a person
    written by `charter-person`, a fake `gh` and the fake `docker` of the scenario "a local run" on the path,
    `charter-local --issue` on a ready issue whose acceptance checks are two lines with `-` marks starts the agent, and
    the brief of the agent in the log of the fake tool holds `Check 1:` and `Check 2:` with the two checks, in the order
    of the issue."""
    clone, folder, origin = work / "numbers-app", work / "numbers-person", work / "numbers-origin.git"
    (clone / "src").mkdir(parents=True)
    (clone / APP).write_text(APP_TEXT)
    for args in (["init", "-q", "-b", "main"], ["config", "user.name", "bob"],
                 ["config", "user.email", "bob@example.invalid"], ["add", "."], ["commit", "-q", "-m", "one"],
                 ["init", "-q", "--bare", str(origin)], ["remote", "add", "origin", str(origin)],
                 ["push", "-q", "origin", "main"]):
        subprocess.run(["git", *args], cwd=clone, capture_output=True, check=True)
    if not step("the numbers of the checks of a local run, the folder",
                command("charter-person", "--folder", str(folder), "--target", str(clone), "--repo", "numbers-app",
                        "--person", "bob", "--quality", PRODUCT_COMMAND, "--isolation", "container", cwd=work), 0,
                "written:"):
        return False
    record_of_a_build(folder)
    log = work / "numbers.log"
    text = ("## Goal\n\nA greeting.\n\n## Acceptance checks\n\n- The app prints a greeting.\n- The greeting ends with a "
            "full stop.\n\n## Out of scope\n\nColours.\n")
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{work / 'headings-fake'}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token",
           "FAKE_LOG": str(log), "FAKE_BODY": text}
    run = subprocess.run([str(BIN / "charter-local"), "--contract", str(folder / CONTRACT), "--root", str(clone),
                          "--issue", "7"], cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("the numbers of the checks of a local run, the run", run, 0, "outcome: published"):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    briefs = [c[c.index("-p") + 1] for c in calls if c[:1] == ["docker"] and "-p" in c]
    brief = briefs[0] if len(briefs) == 1 else ""
    first, second = "Check 1: The app prints a greeting.\n", "Check 2: The greeting ends with a full stop.\n"
    ordered = first in brief and second in brief and brief.index(first) < brief.index(second)
    shown = subprocess.CompletedProcess([], 0 if ordered else 1, brief, "")
    return step("the numbers of the checks of a local run, the brief of the agent", shown, 0,
                "each with its number, in the order of the issue:", first, second)


# The fake docker of the scenario "private material before a local run publishes": the first turn of the agent writes
# the app with a mail address of the domain of FAKE_DOMAIN, each later turn writes it without; a check passes.
PRIVATE_DOCKER = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(["docker", *args]) + "\n")
if "--check" in args:
    sys.exit(0)
mount = next(args[i + 1] for i, a in enumerate(args) if a == "--mount" and ",target=/workspace" in args[i + 1])
source = mount.split(",")[1].split("=", 1)[1]
counter = os.environ["FAKE_COUNTER"]
turn = int(open(counter).read()) if os.path.exists(counter) else 0
open(counter, "w").write(str(turn + 1))
owner = "alice" + os.environ["FAKE_DOMAIN"] if turn == 0 else "the team"
with open(os.path.join(source, "src", "app.py"), "w") as app:
    app.write('print("hello from the sample product")\nOWNER = "' + owner + '"\n')
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": "The app greets.",
                  "num_turns": 3, "duration_ms": 9000, "total_cost_usd": 0.25}))
'''


def private_before_publish(work: Path) -> bool:
    """The scenario "private material before a local run publishes": with a clone, a bare origin, and a folder of a
    person whose contract holds a pattern of private material, a fake `gh` and a fake `docker` on the path,
    `charter-local --issue` on a ready issue whose first agent turn adds a line with a value of that pattern prints the
    hit with its place and field, starts a second turn, and prints `outcome: published`; no commit of the branch in the
    bare origin holds a value of the pattern."""
    clone, folder, origin = work / "private-app", work / "private-person", work / "private-origin.git"
    fake = work / "private-fake"
    (clone / "src").mkdir(parents=True)
    fake.mkdir()
    (clone / APP).write_text(APP_TEXT)
    for args in (["init", "-q", "-b", "main"], ["config", "user.name", "bob"],
                 ["config", "user.email", "bob@example.invalid"], ["add", "."], ["commit", "-q", "-m", "one"],
                 ["init", "-q", "--bare", str(origin)], ["remote", "add", "origin", str(origin)],
                 ["push", "-q", "origin", "main"]):
        subprocess.run(["git", *args], cwd=clone, capture_output=True, check=True)
    if not step("private material before a local run publishes, the folder",
                command("charter-person", "--folder", str(folder), "--target", str(clone), "--repo", "private-app",
                        "--person", "bob", "--quality", PRODUCT_COMMAND, "--isolation", "container", cwd=work), 0,
                "written:"):
        return False
    record_of_a_build(folder)
    # The pattern of the contract of the person: the domain of a mail address, built from its parts.
    domain = "@" + "example" + ".com"
    contract = folder / CONTRACT
    contract.write_text(contract.read_text() + f"\n[text]\nprivate_material_patterns = {json.dumps([domain])}\n")
    shutil.copy(work / "fake" / "gh", fake / "gh")
    (fake / "docker").write_text(PRIVATE_DOCKER)
    (fake / "docker").chmod(0o755)
    log = work / "private.log"
    env = {**{k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "GH_TOKEN", "GITHUB_TOKEN")},
           "PATH": f"{fake}:{os.environ['PATH']}", "CLAUDE_CODE_OAUTH_TOKEN": "fake-" + "token", "FAKE_LOG": str(log),
           "FAKE_DOMAIN": domain, "FAKE_COUNTER": str(work / "private.count")}
    run = subprocess.run([str(BIN / "charter-local"), "--contract", str(contract), "--root", str(clone), "--issue", "7"],
                         cwd=work, capture_output=True, text=True, check=False, env=env)
    if not step("private material before a local run publishes, the run", run, 0,
                "local run: private material: src/app.py:2: matches a pattern of text.private_material_patterns",
                "local run: the agent corrects the hits of private material: 1", "outcome: published", absent=(domain,)):
        return False
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    agents = [c for c in calls if c[0] == "docker" and "--check" not in c]
    turns = subprocess.CompletedProcess([], 0 if len(agents) == 2 else 1, json.dumps(agents[1:]), "")
    if not step("private material before a local run publishes, the second turn", turns, 0,
                "src/app.py:2: matches a pattern of text.private_material_patterns"):
        return False
    tree = subprocess.run(["git", "-C", str(origin), "grep", "-c", domain, "run/7"], capture_output=True, text=True)
    diff = subprocess.run(["git", "-C", str(origin), "log", "-p", "--format=%H%n%B", "main..run/7"],
                          capture_output=True, text=True)
    pushed = subprocess.CompletedProcess([], 0 if tree.returncode == 1 and diff.returncode == 0 else 1,
                                         diff.stdout, tree.stdout)
    return step("private material before a local run publishes, the branch in the origin", pushed, 0, "the team",
                absent=(domain,))


def verdict_waits(repo: Path, work: Path) -> bool:
    """The scenario "the verdict waits": with the contract of the scenario "merge by tier", the verdict on the facts
    of a change whose check `tests` has no result yet ends with the exit code 3 and names the check; so does one whose
    newest report of the reviewer of the code is of another commit. With a failed check next to it, the verdict is
    not ready."""
    contract, facts = work / MERGE_CONTRACT, work / "waits.json"
    verdict = ["verdict", "--facts", str(facts), "--contract", str(contract), *SOURCE]
    pending = {**MERGE_FACTS["checks"], "tests": "pending"}
    facts.write_text(json.dumps({**MERGE_FACTS, "checks": pending}))
    if not step("the verdict waits, a check with no result yet", command("charter-gate", *verdict, cwd=repo), 3,
                "waits for: tests\n", "checks with no result yet: ['tests']", "merge: no decision yet: the verdict waits",
                absent=("not ready", "merge: the verdict merges", "merge: a person merges")):
        return False
    facts.write_text(json.dumps({**MERGE_FACTS, "code_review_commit": "b" * 40}))
    if not step("the verdict waits, the report of the head commit is not there", command("charter-gate", *verdict, cwd=repo), 3,
                "waits for: code review\n", "a push after the last report is not reviewed yet",
                absent=("not ready", "merge: the verdict merges")):
        return False
    facts.write_text(json.dumps({**MERGE_FACTS, "checks": {**pending, "contract": "fail"}}))
    return step("the verdict waits, a failed check makes it not ready", command("charter-gate", *verdict, cwd=repo), 1,
                "not ready\n", "checks not passed: ['contract']", "checks with no result yet: ['tests']",
                absent=("waits for:", "merge: no decision yet"))


def main() -> int:
    work = Path(tempfile.mkdtemp()).resolve()   # the real path: on macOS the temporary folder is behind a link
    try:
        return 0 if steps(work / "repo", work) else 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
