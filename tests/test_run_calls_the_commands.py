"""Tests of the workflow `run` that calls a command of the scripts of Charter for each step of the factory, and of its
one copy in shell, the first lines of the comment of the outcome for a run with no scripts.
Intent: run-calls-the-script-commands. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test runs an agent: the step of the outcome runs with `bash -e`, the scripts of this version or no scripts, and a
stand-in for `gh` on the path. The class `LocalRun` reads the local run as code and runs each command of a shared step
with its function replaced by a stand-in.
"""

import ast
import contextlib
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_review as rv  # noqa: E402
import charter_run as cr  # noqa: E402
from test_run import (AGENT_STEP, AGAIN_STEP, ANSWER_PUBLISH_STEP, BRANCH_STEP, BRIEF_STEP, CORRECTED_STEP,  # noqa: E402
                      CORRECTION_STEP, DECIDE_STEP, FETCH_STEP, FIND_STEP, FORM_STEP, GATE_STEP, INSTALL_STEP,
                      NO_NUMBER_STEP, ORG, OUTCOME_STEP, OWN_STEP, PLANNED_STEP, PLANNER_BRIEF_STEP, PLANNER_STEP,
                      PRIVATE_STEP, PUBLISH_STEP, READY_STEP, RECORD, REPO, RESULT_STEP, SETTINGS_STEP, TEMPLATES,
                      WORKFLOWS, calls, fake, run_step, steps_of)
from test_workflows import run_block, step_text  # noqa: E402

FILES = {"this workflow": (WORKFLOWS / "run.yml").read_text(),
         "the template": (TEMPLATES / "run.yml").read_text()}
SCRIPTS = str(ROOT / "charter" / "scripts")
FOR_THE_DECISION = ", for the decision"
# The commands of the scripts of Charter that each step with logic of the factory calls, by script and command.
COMMANDS = {
    READY_STEP: {("charter_run.py", "ready"), ("charter_facts_github.py", "collect")},
    SETTINGS_STEP: {("charter_check.py", "source"), ("charter_check.py", "boundary"), ("charter_gate.py", "model")},
    PLANNER_BRIEF_STEP: {("charter_run.py", "brief")},
    FORM_STEP: {("charter_run.py", "form")},
    PLANNED_STEP: {("charter_run.py", "planned")},
    BRIEF_STEP: {("charter_run.py", "brief")},
    RESULT_STEP: {("charter_run.py", "result"), ("charter_run.py", "join")},
    GATE_STEP: {("charter_check.py", "source"), ("charter_gate.py", "boundary")},
    # a-run-on-the-code-host-checks-private-material: the check of private material and the result of a correction.
    PRIVATE_STEP: {("charter_check.py", "source"), ("charter_run.py", "private"), ("charter_run.py", "brief")},
    CORRECTED_STEP: {("charter_run.py", "result"), ("charter_check.py", "source"), ("charter_gate.py", "boundary"),
                     ("charter_run.py", "private")},
    PUBLISH_STEP: {("charter_run.py", "text"), ("charter_run.py", "record")},
    ANSWER_PUBLISH_STEP: {("charter_run.py", "body"), ("charter_run.py", "record")},
    # work-item-334, check 2: no step calls `moved` or `small`, the commands of the small points.
    OUTCOME_STEP: {("charter_run.py", "outcome"), ("charter_run.py", "link")},
    FIND_STEP: {("charter_facts_github.py", "find")},
    DECIDE_STEP: {("charter_check.py", "source"), ("charter_facts_github.py", "collect"), ("charter_gate.py", "answer")},
}
# The steps whose shell holds no logic of the factory: the fetch of Charter, the sandbox, the copy of .git, the
# start of an agent, and the job that says that a start names no number.
NO_COMMAND = {OWN_STEP, FETCH_STEP, OWN_STEP + FOR_THE_DECISION, FETCH_STEP + FOR_THE_DECISION, INSTALL_STEP,
              BRANCH_STEP, PLANNER_STEP, AGAIN_STEP, AGENT_STEP, CORRECTION_STEP, NO_NUMBER_STEP}
CALL = re.compile(r'python3 "\$CHARTER_SCRIPTS/(charter_\w+\.py)" (\w+)')
# The forms that the scripts write. No step writes them itself, apart from the copy of the outcome.
FORMS = ("<!-- charter", "Run:", "Closes #", "Done:", "Dropped finding:", "Small points:", "Intent:", "Models:")
COPY = ("<!-- charter-run -->", "Outcome:", "Answered commit:", "Reason:")
TOOLS = re.compile(r"(?<!--)\bjq\b|\bawk\b|\bsed\b")
HEAD = "1111111111111111111111111111111111111111"
URL = "https://example.invalid/owner/name/pull/8"


def code_of(block: str) -> str:
    """The shell of a step without its comment lines."""
    return "\n".join(line for line in block.splitlines() if not line.strip().startswith("#"))


def blocks_of(text: str) -> dict[str, str]:
    """The `run:` script of each step that has one."""
    return {name: run_block(text, name) for name in steps_of(text) if "\n        run: |\n" in step_text(text, name)}


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def outcome(self, folder: Path, charter: str, answer: bool, reason: str | None) -> str:
        """The comment that the step of the outcome posts for a blocked run or a blocked answer."""
        run = folder / "runner" / "run"
        (run / "out" / "agent").mkdir(parents=True)
        if reason is not None:
            (run / "reason").write_text(reason)
        fake(folder, "gh", RECORD.replace("$CALLS", "$GH_CALLS") + 'cp "$7" "$COMMENT"\n')
        env = {"GITHUB_TOKEN": "token-of-the-test", "ISSUE": "7", "URL": "", "GITHUB_REPOSITORY": "owner/name",
               "ANSWER": "true" if answer else "", "CHANGE_REQUEST": "8" if answer else "",
               "ANSWER_COMMIT": HEAD if answer else "", "RUNNER_TEMP": str(folder / "runner"),
               "CHARTER_SCRIPTS": charter, "GH_CALLS": str(folder / "gh.txt"), "COMMENT": str(folder / "comment.md")}
        code, out = run_step(run_block(FILES["this workflow"], OUTCOME_STEP), folder, env, folder / "bin")
        self.assertEqual(code, 0, out)
        gh = calls(folder / "gh.txt")
        self.assertEqual(len(gh), 1, gh)
        self.assertEqual(gh[0][:3], ["issue", "comment", "8" if answer else "7"])
        return (folder / "comment.md").read_text()


class Steps(Temp):
    def test_each_step_calls_its_command(self):
        """run-calls-the-script-commands, check 1."""
        for name, text in FILES.items():
            with self.subTest(file=name):
                blocks = blocks_of(text)
                self.assertEqual(set(blocks) - NO_COMMAND, set(COMMANDS))
                for step, commands in COMMANDS.items():
                    with self.subTest(step=step):
                        self.assertEqual(set(CALL.findall(blocks[step])), commands)
                for step in set(blocks) & NO_COMMAND:
                    with self.subTest(step=step):
                        self.assertEqual(CALL.findall(blocks[step]), [])
        own, template = blocks_of(FILES["this workflow"]), blocks_of(FILES["the template"])
        for step in COMMANDS:
            self.assertEqual(own[step], template[step], step)

    def test_no_step_holds_a_form_of_the_scripts(self):
        """run-calls-the-script-commands, check 2."""
        for name, text in FILES.items():
            for step, block in blocks_of(text).items():
                with self.subTest(file=name, step=step):
                    code = code_of(block)
                    self.assertIsNone(TOOLS.search(code), step)
                    if step == OUTCOME_STEP:
                        copy = [line for line in code.splitlines() if any(form in line for form in COPY)]
                        self.assertEqual(len(copy), len(COPY), copy)
                        for form in COPY:
                            self.assertEqual(sum(f'echo "{form}' in line for line in copy), 1, form)
                        code = "\n".join(line for line in code.splitlines() if line not in copy)
                    for form in FORMS:
                        self.assertNotIn(form, code)

    def test_the_copy_gives_the_lines_of_outcome(self):
        """run-calls-the-script-commands, check 3."""
        reasons = {"one line": "the intent intents/b.md is no file of the main branch\n",
                   "several lines": "boundary: fail\n  the path  .github/x.yml is closed to a run\n\n  one more line\n",
                   "no reason": None}
        for answer in (False, True):
            for case, reason in reasons.items():
                with self.subTest(answer=answer, case=case):
                    folder = self.dir / f"{'answer' if answer else 'run'}-{case.replace(' ', '-')}"
                    full = self.outcome(folder / "scripts", SCRIPTS, answer, reason).splitlines()
                    copy = self.outcome(folder / "none", "", answer, reason).splitlines()
                    self.assertEqual(copy, full[:len(copy)])
                    self.assertEqual(copy[0], cr.OUTCOME_MARKER)
                    self.assertEqual(copy[1], "Outcome: blocked")
                    self.assertEqual(len(copy), 4 if answer else 3, copy)
                    if answer:
                        self.assertEqual(copy[2], f"Answered commit: {HEAD}")
                    expected = " ".join(reason.split()) if reason else \
                        "the run stopped before its result; the log of the job names the cause"
                    self.assertEqual(copy[-1], f"Reason: {expected}")


LOCAL = ROOT / "charter" / "scripts" / "charter_local.py"
ALL_WORKFLOWS = {name: ((WORKFLOWS / name).read_text(), (TEMPLATES / name).read_text())
                 for name in ("review-code.yml", "review-intents.yml", "run.yml", "verdict.yml")}
REACHED = object()       # a stand-in that stops the command where it reaches the function of the step
# Each step that a workflow of the factory and the local run both do: the module, the functions behind it (the last one
# stops the command; each other one gives the value next to it), the workflows that call its command, the arguments of
# the command, and the names that the local run must not use, since they are the rule inside the function.
SHARED = {
    "the report out of the output of a reviewer": (
        rv, {"extract": REACHED}, ("review-code.yml", "review-intents.yml"), ["extract", "--result", "{f}", "--out", "{o}"],
        ("CODE_MARKER", "INTENT_MARKER", "REVIEWERS", "report_of", "result_text")),
    "the report of the round": (
        rv, {"round_report": REACHED}, ("review-code.yml", "review-intents.yml"),
        ["round", "--first", "{f}", "--second", "{f}", "--out", "{o}"],
        ("CODE_MARKER", "INTENT_MARKER", "REVIEWERS", "text_of_a_read")),
    "the list of the second read": (
        rv, {"second_lines": REACHED}, ("review-code.yml",),
        ["second", "--report", "{f}", "--changed", "{c}", "--diffs", "{d}", "--base", "main", "--out", "{o}"],
        ("not_read", "diff_name")),
    "the check of a complete report": (
        rv, {"has_commit": True, "code_report": REACHED}, ("review-code.yml",),
        ["code", "--report", "{f}", "--changed", "{c}", "--commit", "1111111"],
        ("CODE_MARKER", "COMMIT_START", "not_read", "unread_line")),
    "the diff files of the review": (
        rv, {"write_diffs": REACHED}, ("review-code.yml",), ["diffs", "--base", "main", "--out", "{d}"], ("DIFF_INDEX",)),
    "the limit of turns of the reviewer": (
        rv, {"turns": REACHED}, ("review-code.yml",), ["turns", "--changed", "{c}"], ()),
    "the gate of the boundary": (
        cg, {"effective": "{e}", "gate_boundary": REACHED}, ("run.yml",),
        ["boundary", "--contract", "{k}", "--changed", "{c}"], ("FIELD_NO_WRITE",)),
    "the decision on an answer": (
        cg, {"load_facts": {}, "effective": "{e}", "answer_of": REACHED}, ("run.yml",),
        ["answer", "--facts", "{f}", "--contract", "{k}"], ("answer_state", "RUN_BRANCH", "review_loop_state")),
    "the verdict and its evidence record": (
        cg, {"load_facts": {}, "effective": "{e}", "gate_verdict": (True, [], {}), "build_record": REACHED}, ("verdict.yml",),
        ["verdict", "--facts", "{f}", "--contract", "{k}"], ("merge_decision", "tier_of_change", "gate_plan", "RECORD_KEYS")),
    "the model of an agent role": (
        cg, {"effective": "{e}", "model_of": REACHED}, ("review-code.yml", "review-intents.yml", "run.yml"),
        ["model", "--role", "code_reviewer", "--contract", "{k}"], ("FIELD_MODEL", "DEFAULT_MODELS")),
    # a-run-on-the-code-host-checks-private-material: the workflow `run` calls the command since that work item.
    # the-workflows-call-the-last-commands: with the options of the folder of the result and of the issue, as the two
    # steps of the workflow call it.
    "the check of private material": (
        cr, {"local_added_text": {}, "private_check": REACHED}, ("run.yml",),
        ["private", "--contract", str(REPO), "--source", str(ORG), "--root", ".", "--base", "main", "--result", "{d}",
         "--issue", "{i}"],
        ("PRIVATE_HIT", "private_lines")),
}
# The literals of the rules of the shared steps: the local run holds none of them as a text of its own.
RULE_TEXTS = (rv.CODE_MARKER, rv.INTENT_MARKER, cc.FIELD_NO_WRITE, cg.FIELD_MODEL.split("{")[0],
              *cg.DEFAULT_MODELS.values())


# one-function-for-each-shared-rule: each rule that the local run and a script of the code host both use, with its
# module and its one function, the functions of the local run that call it, one caller on the code host as a function
# of the files of the test, and the names that the local run must not use, by module, since they are the rule inside
# the function. Rule 5 has no such name: the local run prints the line of the severity with the expression of
# `charter_review.py`, and the check of the expressions below guards its rule.
RULES = {
    "a failed result of an agent": (
        cr, "agent_failed", ("agent",), lambda f: cr.check_agent(f["result"]),
        (("charter_run", "AGENT_IS_ERROR"), ("charter_run", "AGENT_SUBTYPE_SUCCESS"))),
    "a line that names a tool as the author": (
        cr, "names_a_tool", ("summary_of",), lambda f: cr.text(7, f["request"]),
        (("charter_run", "ATTRIBUTION_LINE"), ("charter_run", "AROUND_AN_ATTRIBUTION"))),
    "the line Commit: of a report": (
        cf, "commit_of_report", ("review_folder", "local_facts", "answer"),
        lambda f: cf.report_commit([f["comment"]], cf.RECORD_AUTHOR, cf.CODE_REVIEW_MARKER),
        (("charter_facts_github", "REPORT_COMMIT_LINE"), ("charter_review", "COMMIT_START"))),
    "the line Commit: of a report, for the check of a complete report": (
        cf, "commit_of_report", (), lambda f: rv.has_commit(f["report"].read_text(), "1111111"), ()),
    # The command `commit` of `charter_review.py`, for the last step of the workflows of the reviewers.
    "the line Commit: of a report, for the command commit": (
        cf, "commit_of_report", (),
        lambda f: rv.main(["commit", "--report", str(f["report"]), "--commit", "1111111", "--reviewer", "intent"]), ()),
    "the forms of the answer lines": (
        cr, "answer_lines_in", ("answer_lines",), lambda f: cr.answer_lines(f["answers"]),
        (("charter_run", "ANSWER_LINE"),)),
    "the line of the highest open severity in a complete report": (
        rv, "has_severity", ("complete",),
        lambda f: rv.main(["code", "--report", str(f["report"]), "--changed", str(f["changed"])]), ()),
    "the line of a dropped finding of an agent": (
        cr, "dropped_by_agent", ("dropped_lines",), lambda f: cr.body(f["request"], f["answers"]),
        (("charter_gate", "AGENT_DROP"), ("charter_run", "DROPPED_BY_AGENT"))),
}
# The texts of these rules: no regular expression of the local run holds one of them.
RULE_PATTERN_TEXTS = ("commit:", "highest open severity", "corrected", "dropped finding", "for a person",
                      "generated with", "co-authored-by", "is_error")


class Reached(Exception):
    pass


def calls_command(text: str, script: str, command: str) -> bool:
    """Whether a step of the workflow text runs the command of the script with an option other than `--help`. A step
    that names the script in the variable SCRIPT counts as well."""
    call = re.compile(rf'{script}\.py"? {command} --(?!help\b)')
    for step in re.split(r"\n      - ", text):
        named = re.search(r'^\s*SCRIPT="[^"]*/([\w.]+)"$', step, re.M)
        if named:
            step = step.replace('"$SCRIPT"', f'{named.group(1)}"')
        if call.search(step):
            return True
    return False


def local_functions() -> dict[str, ast.FunctionDef]:
    """The functions of the local run, by name."""
    return {node.name: node for node in ast.walk(ast.parse(LOCAL.read_text())) if isinstance(node, ast.FunctionDef)}


def calls_in(node: ast.AST, aliases: dict[str, str]) -> set[tuple[str, str]]:
    """The calls of a function of a script inside one node of the local run, by the module and the name."""
    return {(aliases[call.func.value.id], call.func.attr) for call in ast.walk(node)
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
            and isinstance(call.func.value, ast.Name) and call.func.value.id in aliases}


def compiled_patterns() -> list[str]:
    """The text of each regular expression that the local run compiles."""
    return [node.args[0].value for node in ast.walk(ast.parse(LOCAL.read_text()))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "compile"
            and node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)]


def local_code() -> tuple[dict[str, str], set[tuple[str, str]], set[tuple[str, str]], set[str], list[str]]:
    """The local run as code: its aliases of the scripts, the calls and the names that it takes from them, the names of
    its own functions, and its texts."""
    tree = ast.parse(LOCAL.read_text())
    aliases = {alias.asname or alias.name: alias.name for node in ast.walk(tree) if isinstance(node, ast.Import)
               for alias in node.names}
    used = {(aliases[node.value.id], node.attr) for node in ast.walk(tree)
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in aliases}
    called = {(aliases[node.func.value.id], node.func.attr) for node in ast.walk(tree)
              if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
              and isinstance(node.func.value, ast.Name) and node.func.value.id in aliases}
    defined = {node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    texts = [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)]
    return aliases, called, used, defined, texts


class LocalRun(Temp):
    def command_reaches(self, module, functions: dict, argv: list[str]) -> dict:
        """Run the command of the module with each function of the step replaced; returns the stand-ins."""
        files = {"f": self.dir / "file.md", "o": self.dir / "out.md", "c": self.dir / "changed", "d": self.dir / "diff",
                 "k": self.dir / "charter.toml", "i": self.dir / "issue.json"}
        files["f"].write_text("report\n")
        files["i"].write_text(json.dumps({"number": 7, "title": "The title", "body": "", "state": "OPEN"}))
        files["c"].write_bytes(b"app.py\0")
        effective = cc.Effective({}, {}, [], "", {})
        stand_ins = {}
        with contextlib.ExitStack() as stack:
            for name, value in functions.items():
                if value is REACHED:
                    stand_in = mock.MagicMock(side_effect=Reached)
                else:
                    stand_in = mock.MagicMock(return_value=effective if value == "{e}" else value)
                stand_ins[name] = stack.enter_context(mock.patch.object(module, name, stand_in))
            args = [str(files[a[1]]) if a.startswith("{") else a for a in argv]
            with self.assertRaises(Reached), contextlib.redirect_stdout(io.StringIO()):
                module.main(args)
        return stand_ins

    def test_the_local_run_and_the_workflows_call_one_function_for_each_shared_step(self):
        """run-calls-the-script-commands, check 6. a-run-on-the-code-host-checks-private-material, check 12: the check
        of private material is one of the shared steps."""
        aliases, called, used, defined, texts = local_code()
        for step, (module, functions, workflows, argv, internals) in SHARED.items():
            with self.subTest(step=step):
                name = module.__name__
                self.assertIn(name, aliases.values())
                target = list(functions)[-1]
                # The local run calls the function of the step, and defines no function of that name itself.
                self.assertIn((name, target), called)
                self.assertNotIn(target, defined)
                # The command of the script reaches that same function through its `main`.
                for function, stand_in in self.command_reaches(module, functions, argv).items():
                    self.assertTrue(stand_in.called, function)
                # Each workflow of the step, and its template, calls that command, not only its help.
                for workflow in workflows:
                    for text in ALL_WORKFLOWS[workflow]:
                        self.assertTrue(calls_command(text, name, argv[0]), workflow)
                # The local run takes no name of the rule inside the function.
                for internal in internals:
                    self.assertNotIn((name, internal), used, internal)
        # The local run writes no text of the rules of these steps itself.
        for text in texts:
            for rule in RULE_TEXTS:
                self.assertNotIn(rule, text)

    def rule_files(self) -> dict[str, Path | dict]:
        """The files of a caller on the code host: a result, a text of a change request, a report, the changed
        paths, and the answers of an agent."""
        files = {"result": self.dir / "agent.json", "request": self.dir / "change-request.md",
                 "report": self.dir / "report.md", "changed": self.dir / "changed", "answers": self.dir / "answers.md"}
        files["result"].write_text(json.dumps({"type": "result", "subtype": "success", "is_error": False}))
        files["request"].write_text("The change.\n")
        report = f"{cf.CODE_REVIEW_MARKER}\nCommit: 1111111\n\nFiles not read: none\n\nHighest open severity: low\n"
        files["report"].write_text(report)
        files["changed"].write_bytes(b"app.py\0")
        files["answers"].write_text("Dropped finding: the name: the issue names it\n")
        files["comment"] = {cf.COMMENT_USER: {cf.USER_LOGIN: cf.RECORD_AUTHOR}, cf.COMMENT_BODY: report}
        return files

    def test_the_local_run_and_the_scripts_of_the_code_host_call_one_function_for_each_shared_rule(self):
        """one-function-for-each-shared-rule, check 8."""
        aliases, called, used, defined, _ = local_code()
        functions = local_functions()
        for rule, (module, function, callers, host, internals) in RULES.items():
            with self.subTest(rule=rule):
                name = module.__name__
                # The local run calls the function of the rule in each function that does the rule, and defines no
                # function of that name itself.
                if callers:
                    self.assertIn((name, function), called)
                for caller in callers:
                    self.assertIn((name, function), calls_in(functions[caller], aliases), caller)
                self.assertNotIn(function, defined)
                # The local run takes no name of the rule inside the function.
                for internal in internals:
                    self.assertNotIn(internal, used, internal)
                # The caller on the code host reaches the same function.
                stand_in = mock.MagicMock(side_effect=Reached)
                with mock.patch.object(module, function, stand_in), self.assertRaises(Reached), \
                        contextlib.redirect_stdout(io.StringIO()):
                    host(self.rule_files())
                self.assertTrue(stand_in.called, rule)
        # No regular expression of the local run holds a text of these rules: a second copy would.
        for pattern in compiled_patterns():
            for text in RULE_PATTERN_TEXTS:
                self.assertNotIn(text, pattern.lower(), pattern)


def one_line(text: str) -> str:
    return " ".join(text.split())


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """run-calls-the-script-commands, check 4."""
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreater(tuple(int(part) for part in versions[0].split(".")), (0, 3, 75))
        contract = (ROOT / "docs" / "contract.md").read_text()
        section = one_line(contract[contract.index("## The run\n"):contract.index("### The answer to the findings of the reviewers\n")])
        for part in ("The workflow calls a command of the scripts of Charter for each step that holds logic of the factory",
                     "(version 0.3.76)", "The step of the outcome keeps one copy in shell",
                     "puts the reason on one line with single spaces"):
            with self.subTest(part=part):
                self.assertIn(part, section)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        rows = decisions[decisions.index("## E. Agent boundary"):decisions.index("## F.")].splitlines()
        row = [r for r in rows if r.startswith("| E38 |")]
        self.assertEqual(len(row), 1)
        for part in ("The workflow `run` calls a command", "`outcome`", "`gate_boundary`", "`answer_of`", "| 2026-12-13 |"):
            self.assertIn(part, row[0])


if __name__ == "__main__":
    unittest.main()
