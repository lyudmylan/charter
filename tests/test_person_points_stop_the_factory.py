"""Tests of the stop of the factory after a finding for a person, and of the small points that came with it.
Intent: person-points-stop-the-factory.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test starts an agent: the commands run on the sample contracts, and the steps of the workflows run with `bash -e`,
as the host runs them, with stand-ins on the path where a step needs one.
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "charter" / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_gate as cg  # noqa: E402
import charter_review as crv  # noqa: E402
import charter_run as cr  # noqa: E402
import test_merge_by_tier as mbt  # noqa: E402
import test_model_of_each_role as mor  # noqa: E402
from test_answer import FACTS, HEAD, OLDER, ORG, REPO, gate, one_line  # noqa: E402
from test_workflows import TEMPLATES, WORKFLOWS, prompt_of, run_block  # noqa: E402

BOT = cf.RECORD_AUTHOR
FACTORY = '\n[run]\nanswer_start = "factory"\n'
STOP_REASON = "no answer: the newest answer of the agent gave findings to a person, {count} in all: a person decides"
STOP_LINE = ("answer: the newest answer of the agent gave findings to a person, {count} in all, and the factory starts no "
             "answer: a person decides, and can start one more answer of the agent, with a start of the workflow `run` by "
             "hand for this change request")
FOR_A_PERSON = ("Write `For a person:` only for a finding that no change of a file that this run may change can close: the "
                "line stops the factory, and no agent answers the change request again until a person starts one.")
NO_TOOL = ("An acceptance check that needs a tool that a run of an agent does not have, such as a container engine "
           "(Docker), a network service, or a device, is a manual check, with who runs it and why.")
READY_STEP, OUTCOME_STEP = "Read the issue and decide whether it is ready", "Write the outcome on the issue"
NO_NUMBER = "the start names no number of an issue, so no run starts: start the workflow again with the number alone"
PROBE_FAILED = "the probe of the command model of Charter failed, its error is above"
# A Charter whose gate fails on the command `model` with another error than a parser that lacks it.
BROKEN_GATE = mor.OLD_GATE.replace(
    "    print(\"charter_gate: error: argument command: invalid choice: 'model'\", file=sys.stderr)\n    sys.exit(2)\n",
    "    print(\"ModuleNotFoundError: No module named 'charter_models'\", file=sys.stderr)\n    sys.exit(1)\n")


def answer_comment(*lines: str, author: str = BOT, commit: str = HEAD) -> dict:
    """A comment of an answer, as the step of the outcome writes it, with the lines of the answer."""
    body = "\n".join([cg.RUN_MARKER, "Outcome: answered", f"Answered commit: {commit}", "Change request: https://example.invalid/8",
                      "", "Answers of the agent:", *lines]) + "\n"
    return {"user": {"login": author}, "body": body}


class Collector(unittest.TestCase):
    def test_the_collector_counts_the_lines_of_the_newest_answer(self):
        """person-points-stop-the-factory, check 1: the collector counts the lines `For a person:` of the newest
        comment of an answer of the account of the workflow, with a list marker and without. An older answer, a
        comment of another account, and a comment of a run with no line `Answered commit:` do not count. With no
        comment of an answer the fact is absent from the facts."""
        older = answer_comment("- For a person: the intent: check 3 needs Docker", "- For a person: the env file", commit=OLDER)
        newest = answer_comment("- Corrected: the name: renamed", "- For a person: the intent: check 3 needs Docker")
        other = answer_comment("- For a person: a", "- For a person: b", "- For a person: c", author="someone")
        no_answer = {"user": {"login": BOT}, "body": f"{cg.RUN_MARKER}\nOutcome: published\nFor a person: not an answer\n"}
        self.assertEqual(cf.person_points([older, newest, other, no_answer], BOT), 1)
        self.assertEqual(cf.person_points([newest, older], BOT), 2)
        self.assertEqual(cf.person_points([older, answer_comment("- Corrected: the name: renamed")], BOT), 0)
        self.assertEqual(cf.person_points([answer_comment("For a person: a", "* For a person: b")], BOT), 2)
        self.assertIsNone(cf.person_points([other, no_answer], BOT))
        self.assertIsNone(cf.person_points([], BOT))
        # The comment that the script of a run writes counts too.
        folder = Path(tempfile.mkdtemp())
        try:
            answers = folder / "answers.md"
            answers.write_text("Corrected: the name: renamed\nFor a person: the env file: the run cannot read it\n")
            written = cr.outcome(cr.STATE_ANSWERED, "", folder / "agent.json", "https://example.invalid/8", HEAD, answers)
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        self.assertEqual(cf.person_points([{"user": {"login": BOT}, "body": written}], BOT), 1)
        pr = {"number": 8, "title": "t", "body": "", "head": {"ref": "run/7"}, "state": "open"}
        self.assertEqual(cf.build_facts(pr, [], {}, 0, {}, person=1)[cg.FACT_PERSON_POINTS], 1)
        self.assertNotIn(cg.FACT_PERSON_POINTS, cf.build_facts(pr, [], {}, 0, {}))


class Decision(mbt.Temp):
    def answer(self, by: str, start: str = FACTORY, **changes: object) -> dict:
        """The lines of the decision for the facts of a run whose reviewer of intents is open at round 2 of 3, and
        whose newest answer gave one finding to a person."""
        contract = self.dir / "r.toml"
        contract.write_text(REPO.read_text() + start)
        facts = {**FACTS, cg.FACT_REVIEW_REPORTS: ["medium", "high"], cg.FACT_ANSWERED: [OLDER], cg.FACT_PERSON_POINTS: 1, **changes}
        path = self.dir / "facts.json"
        path.write_text(json.dumps({key: value for key, value in facts.items() if value is not ...}))
        code, out = gate(cg.CMD_ANSWER, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(contract),
                         f"--{cc.ARG_SOURCE}", str(ORG), f"--{cg.ARG_BY}", by)
        self.assertEqual(code, cc.PASS, out)
        return dict(line.split("=", 1) for line in out.splitlines())

    def test_the_factory_starts_no_answer_after_a_finding_for_a_person(self):
        """person-points-stop-the-factory, check 2: with a line `For a person:` in the newest answer and a reviewer
        open at the threshold on the head commit, the factory starts no answer, with the reason; also for a head
        commit that an answer handled, and for an open report of the reviewer of the code. With no such line it
        starts one. At the limit the reason of the limit stays. The facts refuse a value that is no whole number."""
        for count in (1, 3):
            with self.subTest(count=count):
                lines = self.answer("factory", **{cg.FACT_PERSON_POINTS: count})
                self.assertEqual(lines, {"start": "false", "reason": STOP_REASON.format(count=count)})
        lines = self.answer("factory", **{cg.FACT_ANSWERED: [HEAD]})
        self.assertEqual(lines["reason"], STOP_REASON.format(count=1))
        lines = self.answer("factory", **{cg.FACT_REVIEW_REPORTS: ["low"], cg.FACT_CODE_REVIEW_REPORTS: ["medium"]})
        self.assertEqual(lines["reason"], STOP_REASON.format(count=1))
        for points in (0, ...):
            with self.subTest(points=points):
                lines = self.answer("factory", **{cg.FACT_PERSON_POINTS: points})
                self.assertEqual((lines["start"], lines["small"]), ("true", "false"))
                self.assertEqual(lines["reason"], "answer: round 2 of 3, open at medium or above: the reviewer of intents")
        lines = self.answer("factory", **{cg.FACT_REVIEW_REPORTS: ["medium", "high", "medium"]})
        self.assertEqual(lines["reason"], "no answer: the reviewer of intents is at round 3 of 3: a person decides")
        lines = self.answer("factory", **{cg.FACT_REVIEW_COMMIT: OLDER})
        self.assertIn("no answer yet: the newest report of the reviewer of intents is not for the head commit", lines["reason"])
        for bad in (-1, "1", True, 1.5):
            with self.subTest(bad=bad):
                path = self.dir / "bad.json"
                path.write_text(json.dumps({**FACTS, cg.FACT_PERSON_POINTS: bad}))
                code, out = gate(cg.CMD_ANSWER, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(REPO),
                                 f"--{cc.ARG_SOURCE}", str(ORG))
                self.assertNotEqual(code, cc.PASS, out)
                self.assertIn(cg.FACT_PERSON_POINTS, out)

    def test_a_person_and_the_small_points_start_as_before(self):
        """person-points-stop-the-factory, check 3: a start by a person starts an answer of the open loop, also at the
        limit; with each newest report below the threshold no answer starts, for the factory and for a person
        (decision E42), and the answer of the documents starts as the answer on the small points did."""
        lines = self.answer("person")
        self.assertEqual((lines["start"], lines["small"], lines["round"]), ("true", "false", "2"))
        self.assertEqual(lines["reason"], "answer: round 2 of 3, open at medium or above: the reviewer of intents")
        lines = self.answer("person", **{cg.FACT_REVIEW_REPORTS: ["medium", "high", "medium"]})
        self.assertEqual((lines["start"], lines["round"]), ("true", "3"))
        for by in ("factory", "person"):
            with self.subTest(by=by):
                lines = self.answer(by, **{cg.FACT_REVIEW_REPORTS: ["medium", "low"], cg.FACT_PERSON_POINTS: 2})
                self.assertEqual(lines, {"start": "false", "reason": "no answer: no reviewer has an open finding at medium or above"})
                lines = self.answer(by, **{cg.FACT_REVIEW_REPORTS: ["medium", "low"], cg.FACT_PERSON_POINTS: 2,
                                           cg.FACT_REASON: None, cg.FACT_CHANGED_FILES: ["plans/a.md", "src/app.py"]})
                self.assertEqual((lines["start"], lines["small"], lines["documents"]), ("true", "false", "true"))
                self.assertIn("answer: round 2 of 3, closed below medium: the gate of the documents fails", lines["reason"])


class Verdict(mbt.Temp):
    def facts(self, **changes: object) -> dict:
        """The change request of the planned run of issue 7: the reviewer of intents is open at round 2 of 3, and the
        newest answer gave one finding to a person."""
        facts = {**mbt.PLANNED, cg.FACT_REVIEW_REPORTS: ["medium", "high"], cg.FACT_ANSWERED: [OLDER], cg.FACT_PERSON_POINTS: 1,
                 **changes}
        return {key: value for key, value in facts.items() if value is not ...}

    def test_the_verdict_tells_the_leader(self):
        """person-points-stop-the-factory, check 4: the verdict prints the line for the leader one time when the
        factory starts no answer because of a line `For a person:`. It prints no such line with no such line, when a
        person starts each answer, after the loops closed, at the limit, and for a change request that no run
        built."""
        factory = '[run]\nanswer_start = "factory"\n\n'
        code, out = self.verdict(self.facts(), before=factory)
        self.assertEqual(one_line(out).count(STOP_LINE.format(count=1)), 1, out)
        code, out = self.verdict(self.facts(**{cg.FACT_PERSON_POINTS: 4}), before=factory)
        self.assertEqual(one_line(out).count(STOP_LINE.format(count=4)), 1, out)
        cases = {
            "no line For a person": (self.facts(**{cg.FACT_PERSON_POINTS: 0}), factory),
            "no fact": (self.facts(**{cg.FACT_PERSON_POINTS: ...}), factory),
            "a person starts each answer": (self.facts(), ""),
            "the loops closed": (self.facts(**{cg.FACT_REVIEW_REPORTS: ["medium", "low"]}), factory),
            "at the limit": (self.facts(**{cg.FACT_REVIEW_REPORTS: ["medium", "high", "medium"]}), factory),
            "no run": (self.facts(**{cg.FACT_RUN: ...}), factory),
        }
        for case, (facts, before) in cases.items():
            with self.subTest(case=case):
                code, out = self.verdict(facts, before=before)
                self.assertNotIn("gave findings to a person", out)
        code, out = self.verdict(self.facts(**{cg.FACT_REVIEW_REPORTS: ["medium", "high", "medium"]}), before=factory)
        self.assertIn("answer: the reviewer of intents is at round 3 of 3, and the factory starts no answer", one_line(out))

    def test_the_name_at_the_limit_comes_from_the_reviewers_that_take_part(self):
        """person-points-stop-the-factory, check 6: with a change of code only, the reviewer of the code open at the
        limit, and old open reports of the reviewer of intents at the limit, the line of the verdict names the
        reviewer of the code, the one that takes part."""
        facts = self.facts(**{cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md"], cg.FACT_CHANGED_DETAILS: ...,
                              cg.FACT_REVIEW_REPORTS: ["high", "high", "high"], cg.FACT_CODE_REVIEW_REPORTS: ["medium"] * 3,
                              cg.FACT_PERSON_POINTS: ...})
        code, out = self.verdict(facts)
        self.assertEqual(one_line(out).count("answer: the reviewer of the code is at round 3 of 3, and the factory starts no answer"),
                         1, out)
        self.assertNotIn("answer: the reviewer of intents is at round", one_line(out))


class Briefs(unittest.TestCase):
    def test_the_briefs(self):
        """person-points-stop-the-factory, check 5: the brief of the planner says that a check that needs a tool that
        a run does not have is a manual check, in its step on the form of the checks. The brief of an answer and the
        brief of the answer of the planner say that `For a person:` stops the factory. The brief of the answer on
        the small points holds no such form."""
        planner = one_line(cr.PLANNER_BRIEF)
        self.assertIn(NO_TOOL, planner)
        self.assertLess(planner.index("A manual check names who does it and why it is not automatic."), planner.index(NO_TOOL))
        self.assertLess(planner.index(NO_TOOL), planner.index("6. When the contract names a product test"))
        for name, brief in (("answer", cr.ANSWER_BRIEF), ("answer of the planner", cr.PLANNER_ANSWER_BRIEF)):
            with self.subTest(brief=name):
                text = one_line(brief)
                self.assertEqual(text.count(FOR_A_PERSON), 1)
                self.assertLess(text.index("`For a person: <the finding, in a few words>: <the reason>`"), text.index(FOR_A_PERSON))
        self.assertNotIn("For a person", cr.SMALL_BRIEF)


class Points(unittest.TestCase):
    def test_the_lines_on_question_9_are_no_answer(self):
        """person-points-stop-the-factory, check 7: each line of the answers of code on question 9 starts with
        `- Code`, names Q9, says that it is no answer, and keeps its words; none starts with `- Q9:`."""
        approved = {crv.KEY_ISSUE: 7, crv.KEY_LINE: "A user sees the list", crv.KEY_APPROVED: True, crv.KEY_BY: "alice",
                    crv.KEY_DATE: "2026-11-29"}
        cases = {
            "approved": (approved, ("- Code gives the line for Q9:", '"done" line of #7, approved by alice on 2026-11-29: '
                                    '"A user sees the list"', "Answer Q9 for this intent in a line of your own.")),
            "not approved": ({**approved, crv.KEY_APPROVED: False, crv.KEY_MILESTONE: "Iteration 4"},
                             ("- Code gives the line for Q9:", 'the leader did not approve a "done" line of #7; its title of '
                              'today is "A user sees the list"', "Answer Q9 for this intent in a line of your own.")),
            "no milestone": ({**approved, crv.KEY_APPROVED: False, crv.KEY_MILESTONE: None},
                             ("- Code gives the line for Q9:", 'the issue #7 is in no milestone, so no leader approved its '
                              '"done" line; its title of today is "A user sees the list"', "Answer Q9 for this intent")),
            "no issue": (None, ("- Code gives no line for Q9:", 'no linked issue names this intent, so it has no "done" line',
                                "You give no answer to Q9.")),
        }
        for case, (item, parts) in cases.items():
            with self.subTest(case=case):
                line = crv.text_on_the_line(item)
                self.assertTrue(line.startswith(parts[0]), line)
                self.assertFalse(line.startswith("- Q9:"), line)
                self.assertEqual(line.count("This line is no answer."), 1, line)
                for part in parts[1:]:
                    self.assertIn(part, line)

    def test_the_repository_instructions(self):
        """person-points-stop-the-factory, check 8, and work-item-334, check 3: both files of the repository
        instructions say that a finding below the threshold blocks nothing and that no later answer and no issue takes
        it; they name no small point and no form `Left on the intent:` any more. This repo names `docs/decisions.md`
        for a choice of the architecture, and the template keeps `docs/architecture.md`."""
        mine, template = (one_line((path / "AGENTS.md").read_text()) for path in (ROOT, ROOT / "charter" / "templates"))
        for name, text in (("this repo", mine), ("the template", template)):
            with self.subTest(file=name):
                self.assertIn("A finding below the threshold blocks nothing: the author corrects it in the same answer when the "
                              "correction is small, or drops it with a reason, `Dropped finding: <reason>`; no later answer and "
                              "no issue takes it. [review.threshold]", text)
                self.assertNotIn("`Left on the intent:`", text)
                self.assertNotIn("small point", text)
        self.assertIn("A choice of the architecture and its reason go into `docs/decisions.md`, in a row of its group.", mine)
        self.assertNotIn("docs/architecture.md", mine)
        self.assertIn("A choice of the architecture and its reason go into `docs/architecture.md`, in the row of the part.", template)
        self.assertTrue((ROOT / "docs" / "decisions.md").is_file())


class Workflows(mor.Temp):
    def bin_with_gh(self) -> Path:
        self.fake("gh", 'printf "%s\\n" "$@" >> "$GH_CALL"\n')
        return self.dir / "calls"

    def test_a_start_with_no_number_writes_its_reason(self):
        """person-points-stop-the-factory, check 9: a start with spaces as the number writes its reason to the summary
        and to the file of the reason; the step of the outcome then prints that reason, writes no comment, and ends
        with success. The workflow and its template hold the same two steps."""
        files = {"this workflow": (WORKFLOWS / "run.yml").read_text(), "the template": (TEMPLATES / "run.yml").read_text()}
        for step in (READY_STEP, OUTCOME_STEP):
            self.assertEqual(run_block(files["this workflow"], step), run_block(files["the template"], step))
        calls = self.bin_with_gh()
        for name, text in files.items():
            with self.subTest(file=name):
                runner = self.dir / name.replace(" ", "-")
                runner.mkdir()
                calls.unlink(missing_ok=True)
                env = {"ISSUE": "   ", "RUN_TOKEN_SET": "true", "RUNNER_TEMP": str(runner), "GITHUB_REPOSITORY": "owner/name",
                       "GITHUB_STEP_SUMMARY": str(runner / "summary.md"), "GITHUB_OUTPUT": str(runner / "output"),
                       "GH_CALL": str(calls)}
                code, out = self.bash(run_block(text, READY_STEP), runner, **env)
                self.assertEqual(code, 1, out)
                self.assertEqual((runner / "run" / "reason").read_text().strip(), NO_NUMBER)
                self.assertIn(NO_NUMBER, (runner / "summary.md").read_text())
                code, out = self.bash(run_block(text, OUTCOME_STEP), runner, **env, URL="", ANSWER="",
                                      CHARTER_SCRIPTS=str(SCRIPTS))
                self.assertEqual(code, 0, out)
                self.assertIn(f"Reason: {NO_NUMBER}", out)
                self.assertNotIn("the run stopped before its result", out)
                self.assertFalse(calls.exists(), out)

    def test_the_prompt_names_a_file_with_no_diff_file(self):
        """person-points-stop-the-factory, check 10: the first prompt of the reviewer of the code, in the workflow and in
        its template, says that a changed file under `intents/` or `plans/` that is no intent and no plan, such as a
        template, has no diff file, and how the reviewer reads it."""
        sentence = ("A changed file under `intents/` or `plans/` that is no intent and no plan of a work item, such as a "
                    "template, has no diff file: read it with `git diff origin/${{ github.base_ref }}...HEAD -- <path>`.")
        for path in (WORKFLOWS / "review-code.yml", TEMPLATES / "review-code.yml"):
            with self.subTest(file=str(path.relative_to(ROOT))):
                text = path.read_text()
                prompt = one_line(prompt_of(text))
                self.assertEqual(prompt.count(sentence), 1)
                self.assertLess(prompt.index("listed in ${{ runner.temp }}/review/diff/index.md."), prompt.index(sentence))
                self.assertEqual(one_line(text).count(sentence), 1)

    def broken_charter(self) -> Path:
        """The folder of a fetched Charter whose gate fails on the command `model` with an error of an import."""
        broken = self.dir / "broken" / "charter"
        shutil.rmtree(broken.parent, ignore_errors=True)
        shutil.copytree(SCRIPTS, broken / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SCRIPTS.parent / "schema", broken / "schema")
        (broken / "scripts" / "charter_gate.py").write_text(BROKEN_GATE)
        return broken.parent

    def test_the_probe_of_the_command_model(self):
        """person-points-stop-the-factory, check 11: in the workflow `run` and in both reviewer workflows, a Charter
        with no command `model` takes the default model, prints its error and its line, and ends the step with success.
        A Charter whose gate fails in another way ends the step with the code 2, prints its error, and writes no model.
        The step of `run` removes the clone of the organization source in both cases. Each step is the same in the
        workflow and in its template."""
        self.org = mor.Run.org_repo(self)
        code, out, found, cache = mor.Run.settings(self, self.old_charter() / "charter" / "scripts")
        self.assertEqual((code, found), (0, {"planner_model": "", "developer_model": ""}), out)
        self.assertIn("invalid choice: 'model'", out)
        self.assertIn(mor.NO_COMMAND + ", its error is above: each agent runs on the model of Claude Code", out)
        self.assertNotIn(PROBE_FAILED, out)
        code, out, found, cache = mor.Run.settings(self, self.broken_charter() / "charter" / "scripts")
        self.assertEqual(code, 2, out)
        self.assertEqual(found, {})
        self.assertIn("ModuleNotFoundError: No module named 'charter_models'", out)
        self.assertIn(PROBE_FAILED + ": the run stops", out)
        self.assertNotIn(mor.NO_COMMAND, out)
        self.assertFalse((cache / "example.com" / "org" / "rules").exists())
        self.assertEqual(run_block(mor.RUN_FILES["this workflow"], mor.SETTINGS_STEP),
                         run_block(mor.RUN_FILES["the template"], mor.SETTINGS_STEP))
        for name, (step, _) in mor.REVIEWERS.items():
            files = {"this workflow": (WORKFLOWS / name).read_text(), "the template": (TEMPLATES / name).read_text()}
            self.assertEqual(run_block(files["this workflow"], step), run_block(files["the template"], step))
            repo = mor.Reviewers.repo(self, REPO.read_text(), REPO.read_text())
            with self.subTest(file=name, charter="no command"):
                code, out, found = mor.Reviewers.step(self, name, files["this workflow"], repo, self.old_charter())
                self.assertEqual((code, found["model"]), (0, ""), out)
                self.assertIn("invalid choice: 'model'", out)
                self.assertIn(mor.NO_COMMAND + ", its error is above: the reviewer runs on the model of the action", out)
                self.assertNotIn(PROBE_FAILED, out)
            with self.subTest(file=name, charter="a failing script"):
                code, out, found = mor.Reviewers.step(self, name, files["this workflow"], repo, self.broken_charter())
                self.assertEqual(code, 2, out)
                self.assertNotIn("model", found)
                self.assertIn("ModuleNotFoundError: No module named 'charter_models'", out)
                self.assertIn(PROBE_FAILED + ": the reviewer does not start", out)
                self.assertNotIn(mor.NO_COMMAND, out)


class Texts(unittest.TestCase):
    def test_a_person_approves_a_weaker_test_with_a_check(self):
        """person-points-stop-the-factory, check 12: the file `judgments.md` of the skill `change-review` and the
        contract document say that a person approves a test change that weakens a test with a commit that adds to the
        intent an acceptance check that asks for the new behaviour, that the reviewer then answers `follows check <n>`,
        and that the leader merges. Neither names a line of a person in the text of the change request as such a
        way."""
        judgments = one_line((ROOT / "charter-practices" / "skills" / "change-review" / "judgments.md").read_text())
        sentence = ("A person approves such a change with a commit that adds to the intent an acceptance check that asks for "
                    "the new behaviour; you then answer `follows check <n>`, and the leader merges.")
        self.assertEqual(judgments.count(sentence), 1)
        self.assertLess(judgments.index("`Test change: <path>: weakens a test`"), judgments.index(sentence))
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        rule = ("A person approves such a change in one way: a commit of a person adds to the intent an acceptance check that "
                "asks for the new behaviour, the reviewer then answers `follows check <n>`, and the leader merges (version 0.3.59).")
        self.assertEqual(contract.count(rule), 1)
        self.assertLess(contract.index("`weakens a test`, when no acceptance check asks for it"), contract.index(rule))
        for text in (sentence, rule):
            self.assertNotIn("Dropped finding", text)
            self.assertNotIn("text of the change request", text)

    def test_the_documents_and_the_version(self):
        """person-points-stop-the-factory, check 13: the contract document says the rule of the stop with its version,
        shows the line of the verdict in a block of code, and says the sentences on an example of an env file, on the
        brief of the planner, on the lines of code on question 9, on a file with no diff file, and on the probe. The
        product document says the stop. The row E31 of the decisions says the decision after E30. Both manifests name one version, 0.3.59 or later."""
        raw = (ROOT / "docs" / "contract.md").read_text()
        contract = one_line(raw)
        for part in ("When the newest comment of an answer holds such a line, and a reviewer that takes part is still open at "
                     "the threshold on the head commit, the factory starts no answer, and a person decides. A start by a person "
                     "still starts an answer. The answer of the documents does not change.",
                     "as the fact `person_points` (version 0.3.59).",
                     "An example of an env file with no secret gets a name that no pattern of `boundary.no_read` matches, such as "
                     "`example.env`",
                     "an acceptance check that needs a tool that a run does not have, such as a container engine (Docker), a "
                     "network service, or a device, is a manual check, with who runs it and why (version 0.3.59).",
                     "it starts with `- Code gives the line for Q9:` or `- Code gives no line for Q9:`",
                     "has no diff file; the prompt tells the reviewer to read it with the same command (version 0.3.59).",
                     "Only the error of a parser with no command `model`, `invalid choice: 'model'`, counts as such a Charter.",
                     "prints its error and fails the step with the code 2"):
            with self.subTest(part=part[:40]):
                self.assertIn(part, contract)
        self.assertEqual(raw.count("```\n" + STOP_LINE.replace("{count}", "<n>") + "\n```"), 1)
        self.assertIn("When an answer gives a finding to a person, the factory starts no more answers, and the verdict tells the "
                      "leader at once.", one_line((ROOT / "docs" / "product.md").read_text()))
        rows = [row for row in (ROOT / "docs" / "decisions.md").read_text().splitlines() if row.startswith("| E")]
        names = [row.split("|")[1].strip() for row in rows]
        self.assertEqual(names.index("E31"), names.index("E30") + 1)
        row = rows[names.index("E31")]
        for part in ("`For a person:`", "stops the factory at once", "A start by a person still runs one more answer",
                     "21 work items", "example env file", "Docker", "| 2026-12-08 |"):
            self.assertIn(part, row)
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 3, 59))


if __name__ == "__main__":
    unittest.main()
