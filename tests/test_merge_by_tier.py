"""Tests of the merge by tier: the label of the leader, the intent of a planned run, and the test that exists.
Intent: merge-by-tier. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and
no test merges a change request: the collector runs against a stand-in for the class `GitHub`.
"""

import contextlib
import io
import json
import re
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
import charter_milestone as cm  # noqa: E402
import charter_run as cr  # noqa: E402
from test_charter_facts_github import FakeHost  # noqa: E402
from test_charter_gate import NO_ADDED_TEXT  # noqa: E402

SAMPLES = ROOT / "tests" / "samples"
ORG, REPO = SAMPLES / "organization.toml", SAMPLES / "repo.toml"
BOT, PERSON = cf.RECORD_AUTHOR, "alice"
HEAD, OTHER = "a" * 40, "b" * 40
INTENT = "intents/work-item-7.md"
MERGES = "merge: the verdict merges"
PERSON_MERGES = "merge: a person merges: "


def detail(path: str, status: str = "modified", deleted: int | None = 0, previous: str | None = None) -> dict:
    return {cg.DETAIL_PATH: path, cg.DETAIL_STATUS: status, cg.DETAIL_PREVIOUS: previous, cg.DETAIL_DELETED: deleted}


def issue(number: int = 7, state: str = "open", labels: list[str] | None = None, approved: bool = True,
          tier: str | None = None) -> dict:
    return {cg.ISSUE_NUMBER: number, cg.ISSUE_STATE: state, cg.ISSUE_LABELS: labels or [], cg.ISSUE_APPROVED: approved,
            cg.ISSUE_APPROVED_TIER: tier}


CHANGED = ["src/app.py", "docs/product.md", INTENT, "plans/work-item-7.md"]
# A ready change request of the planned run of issue 7: both reviewers closed at `low` on the head commit.
PLANNED = {
    cg.FACT_CHANGE_REQUEST: 8,
    cg.FACT_LINKED_ISSUES: [issue()],
    cg.FACT_CHANGED_FILES: CHANGED,
    cg.FACT_CHANGED_DETAILS: [detail("src/app.py"), detail("docs/product.md", deleted=3), detail(INTENT, "added"),
                              detail("plans/work-item-7.md", "added")],
    cg.FACT_REASON: None,
    cg.FACT_UNRESOLVED_THREADS: 0,
    cg.FACT_CHECKS: {"tests": cg.CHECK_PASS},
    cg.FACT_HEAD_COMMIT: HEAD,
    cg.FACT_CODE_REVIEW_REPORTS: ["low"],
    cg.FACT_CODE_REVIEW_COMMIT: HEAD,
    cg.FACT_REVIEW_REPORTS: ["medium", "low"],
    cg.FACT_REVIEW_COMMIT: HEAD,
    cg.FACT_RUN: {cg.RUN_COMMIT: HEAD, cg.RUN_TURNS: 20, cg.RUN_DURATION: 84, cg.RUN_COST: 0.35},
    cg.FACT_HEAD_BRANCH: "run/7",
    cg.FACT_STATE: "open",
    cg.FACT_FROM_FORK: False,
    cg.FACT_ADDED_TEXT: NO_ADDED_TEXT,
}
# A ready change request of code, of no run.
CODE = {key: value for key, value in PLANNED.items()
        if key not in (cg.FACT_RUN, cg.FACT_HEAD_BRANCH, cg.FACT_REVIEW_REPORTS, cg.FACT_REVIEW_COMMIT)}
CODE = {**CODE, cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md"],
        cg.FACT_CHANGED_DETAILS: [detail("src/app.py"), detail("docs/product.md")]}


class Temp(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def contract_path(self, approver: str = "agent", high: str = '"contract.toml", "scripts/**"', before: str = "",
                      test_paths: str | None = None) -> Path:
        """The sample contract with the approver of the low tier, the paths of the high tier, a tier before the high
        one, the flag `review.code_blocks` true, and `checks.test_paths` when one is given."""
        text = REPO.read_text().replace('review = "light"\napprover = "engineer"', f'review = "light"\napprover = "{approver}"')
        text = text.replace('paths = ["contract.toml", "scripts/**"]', f"paths = [{high}]")
        text = text.replace("[tiers.high]\n", before + "[tiers.high]\n")
        text = text.replace('[review]\nthreshold = "medium"\n', '[review]\nthreshold = "medium"\ncode_blocks = true\n')
        if test_paths is not None:
            text = text.replace("[checks]\n", f"[checks]\ntest_paths = {test_paths}\n")
        path = self.dir / "repo.toml"
        path.write_text(text)
        return path

    def effective(self, **contract: str) -> cc.Effective:
        return cg.effective(type("Args", (), {"contract": self.contract_path(**contract), "schema": cc.DEFAULT_SCHEMA,
                                              "source": ORG, "cache_dir": self.dir / "cache"})())

    def verdict(self, facts: dict, **contract: str) -> tuple[int, str]:
        path = self.dir / "facts.json"
        path.write_text(json.dumps(facts))
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = cg.main([cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}",
                            str(self.contract_path(**contract)), f"--{cc.ARG_SOURCE}", str(ORG)])
        return code, out.getvalue()

    def merge_line(self, out: str) -> str:
        lines = [line.strip() for line in out.splitlines() if line.strip().startswith("merge: ")]
        self.assertEqual(len(lines), 1, out)
        return lines[0]


class Tier(Temp):
    def test_the_label_of_the_leader_raises_the_tier(self):
        """merge-by-tier, check 1: a label `tier:high` on a linked open issue gives the high tier to a change of low
        paths; a label of a lower tier, a label with no tier of the contract, and a label on a closed issue change
        nothing; the tier of the newest approval counts when the label is gone."""
        e = self.effective()
        cases = {
            "no label": ([issue()], "low", None),
            "the label of the high tier": ([issue(labels=["tier:high"])], "high", "the label `tier:high` of the issue #7"),
            "another case and blanks": ([issue(labels=[" Tier: HIGH "])], "high", "the label `Tier: HIGH` of the issue #7"),
            "a label of the low tier": ([issue(labels=["tier:low"])], "low", None),
            "a label with no tier of the contract": ([issue(labels=["tier:urgent", "tier:", "high", "epic"])], "low", None),
            "a label on a closed issue": ([issue(state="closed", labels=["tier:high"])], "low", None),
            "the approval, with the label gone": ([issue(tier="high")], "high", "the approval of the issue #7, the line `Tier: high`"),
            "the approval with two names": ([issue(tier="low, high")], "high", "the line `Tier: low, high`"),
            "the approval with no tier of the contract": ([issue(tier="urgent")], "low", None),
            "the approval on a closed issue": ([issue(state="closed", tier="high")], "low", None),
            "a second linked issue": ([issue(), issue(9, labels=["tier:high"])], "high", "of the issue #9"),
            "an issue of an older collector": ([{cg.ISSUE_NUMBER: 7, cg.ISSUE_STATE: "open"}], "low", None),
        }
        for name, (issues, tier, source) in cases.items():
            with self.subTest(case=name):
                found, spec, line, paths = cg.tier_of_change({**CODE, cg.FACT_LINKED_ISSUES: issues}, e)
                self.assertEqual((found, spec[cg.TIER_APPROVER]), (tier, "leader" if tier == "high" else "agent"))
                self.assertEqual(paths[0], "low")
                if source is None:
                    self.assertIsNone(line)
                else:
                    self.assertIn(source, line)
                    self.assertTrue(line.startswith(f"tier {tier} from "), line)
                    self.assertTrue(line.endswith("the changed paths give the tier low"), line)
        # A label never lowers the tier of the paths.
        high = {**CODE, cg.FACT_CHANGED_FILES: ["scripts/x.py", "docs/product.md"], cg.FACT_LINKED_ISSUES: [issue(labels=["tier:low"])]}
        self.assertEqual(cg.tier_of_change(high, e)[:1], ("high",))
        # When the paths give no tier, no label gives one.
        narrow = self.effective(high='"contract.toml"').values
        narrow = cc.Effective({**narrow, "tiers.low.paths": ["src/**"]}, {}, [], "", self.effective().repo_values)
        self.assertEqual(cg.tier_of_change({**CODE, cg.FACT_CHANGED_FILES: ["README.md"],
                                            cg.FACT_LINKED_ISSUES: [issue(labels=["tier:high"])]}, narrow)[0], None)
        # The verdict: the line of the label, the tier, and a person merges.
        code, out = self.verdict({**CODE, cg.FACT_LINKED_ISSUES: [issue(labels=["tier:high"])]})
        self.assertEqual(code, cc.PASS, out)
        lines = [line.strip() for line in out.splitlines()]
        label = lines.index("tier high from the label `tier:high` of the issue #7; the changed paths give the tier low")
        self.assertTrue(lines[label + 1].startswith("tier high: review deep, the leader merges"), out)
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the approver of the tier is leader, not agent")
        code, out = self.verdict(CODE)
        self.assertNotIn(" from the label ", out)
        self.assertTrue(self.merge_line(out).startswith(MERGES), out)
        # A contract that puts a tier of the agent first: its label does not give the merge to the verdict.
        quick = '[tiers.quick]\npaths = ["examples/**"]\nreview = "light"\napprover = "agent"\napprovals = 1\n\n'
        code, out = self.verdict({**CODE, cg.FACT_LINKED_ISSUES: [issue(labels=["tier:quick"])]}, approver="engineer", before=quick)
        self.assertIn("tier quick from the label `tier:quick`", out)
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the approver of the tier of the changed paths, low, is engineer, not agent")
        # The depth of the review of the code stays by the paths.
        changed = self.dir / "changed"
        changed.write_text("src/app.py\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cg.main([cg.CMD_TIER, f"--{cc.ARG_CONTRACT}", str(self.contract_path()), "--repo-only", f"--{cg.ARG_CHANGED}", str(changed)])
        self.assertEqual((code, out.getvalue()), (cc.PASS, "low\nlight\n"))

    def test_a_renamed_file_keeps_its_tier(self):
        """merge-by-tier, check 1: a file that a change renames away from a path of the high tier keeps the high tier."""
        e = self.effective()
        files = ["src/app.py", "docs/product.md", "src/moved.py"]
        details = [detail("src/app.py"), detail("docs/product.md")]
        renamed = {**CODE, cg.FACT_CHANGED_FILES: files,
                   cg.FACT_CHANGED_DETAILS: [*details, detail("src/moved.py", "renamed", previous="scripts/x.py")]}
        self.assertEqual(cg.tier_of_change(renamed, e)[0], "high")
        code, out = self.verdict(renamed)
        self.assertIn("tier high:", out)
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the approver of the tier is leader, not agent")
        # The same file as a new file is in the tier of its path, and the verdict merges.
        added = {**renamed, cg.FACT_CHANGED_DETAILS: [*details, detail("src/moved.py", "added")]}
        self.assertEqual(cg.tier_of_change(added, e)[0], "low")
        code, out = self.verdict(added)
        self.assertTrue(self.merge_line(out).startswith(MERGES), out)

    def test_the_intent_of_a_planned_run(self):
        """merge-by-tier, check 3: the intent of a planned run gives no tier by its path when the issue is linked,
        open, and approved, the branch is the branch of its run, and the head commit is the commit of the run; without
        the approval, on another branch, for another number, after a push that is no commit of the run, when the change
        does not add that file, for a change request with no file outside intents/ and plans/, and for each other file
        under `intents/`, the path gives its tier."""
        e = self.effective(high='"contract.toml", "scripts/**", "intents/**"')
        self.assertEqual(cr.planned_path_of(7), cg.planned_path_of(7))
        self.assertEqual(cg.planned_path_of(7), INTENT)
        self.assertTrue(cg.is_planned_intent(INTENT, PLANNED))
        self.assertEqual(cg.tier_of_change(PLANNED, e)[0], "low")
        cases = {
            "no approval": {cg.FACT_LINKED_ISSUES: [issue(approved=False)]},
            "an issue of an older collector": {cg.FACT_LINKED_ISSUES: [{cg.ISSUE_NUMBER: 7, cg.ISSUE_STATE: "open"}]},
            "a closed issue": {cg.FACT_LINKED_ISSUES: [issue(state="closed")]},
            "another linked issue": {cg.FACT_LINKED_ISSUES: [issue(9)]},
            "another branch": {cg.FACT_HEAD_BRANCH: "run/9"},
            "a branch of no run": {cg.FACT_HEAD_BRANCH: "work-item-7"},
            "no branch": {cg.FACT_HEAD_BRANCH: ...},
            "no run": {cg.FACT_RUN: ...},
            "a push after the run": {cg.FACT_HEAD_COMMIT: "b" * 40},
            "no head commit": {cg.FACT_HEAD_COMMIT: ...},
            "a fork": {cg.FACT_FROM_FORK: True},
            "not known to be no fork": {cg.FACT_FROM_FORK: ...},
            "another number": {cg.FACT_CHANGED_FILES: ["src/app.py", "intents/work-item-9.md"]},
            "another intent": {cg.FACT_CHANGED_FILES: ["src/app.py", "intents/app.md"]},
            "a plan at the old place": {cg.FACT_CHANGED_FILES: ["src/app.py", "intents/work-item-7.plan.md"]},
            "the change does not add the file": {cg.FACT_CHANGED_DETAILS: [detail("src/app.py"), detail(INTENT, "modified")]},
            "no status of the file": {cg.FACT_CHANGED_DETAILS: ...},
            "no file outside intents/ and plans/": {cg.FACT_CHANGED_FILES: [INTENT, "plans/work-item-7.md"]},
        }
        for name, changes in cases.items():
            with self.subTest(case=name):
                facts = {key: value for key, value in {**PLANNED, **changes}.items() if value is not ...}
                path = [f for f in facts[cg.FACT_CHANGED_FILES] if f.startswith(cg.INTENTS_DIR)][0]
                self.assertFalse(cg.is_planned_intent(path, facts))
                self.assertEqual(cg.tier_of_change(facts, e)[0], "high")
        # The other files of the change request give the tier; the intent alone keeps the tier of its path.
        self.assertEqual(cg.tier_of_change({**PLANNED, cg.FACT_CHANGED_FILES: [INTENT, "scripts/x.py"]}, e)[0], "high")
        self.assertEqual(cg.tier_of_change({**PLANNED, cg.FACT_CHANGED_FILES: [INTENT]}, e)[0], "high")


class Approval(unittest.TestCase):
    def comment(self, body: str, author: str = BOT) -> dict:
        return {cm.KEY_AUTHOR: author, cm.KEY_BODY: body}

    def test_the_approval_keeps_the_tier(self):
        """merge-by-tier, check 2: the comment of the approval of an issue with the label holds the line
        `Tier: <name>`, and the collector reads it back only from a comment of the account of the workflow."""
        plain = cm.APPROVAL.format(account=PERSON, date="2026-11-29", title="A user sees the list")
        marked = plain + "Tier: high\n"

        def work_item(number: int, labels: list[str], comments: list[dict] | None = None) -> dict:
            return {cm.KEY_NUMBER: number, cm.KEY_TITLE: "A user sees the list", cm.KEY_LABELS: labels,
                    cm.KEY_COMMENTS: comments or [], cm.KEY_BLOCKED_BY: []}

        data = {cm.KEY_MILESTONE: "v1", cm.KEY_ISSUES: [
            work_item(1, []),
            work_item(2, ["tier:high"]),
            work_item(3, [" Tier: High ", "epic-like", "tier:LOW", "tier:high"]),
            work_item(4, ["tier:high"], [self.comment(plain)]),
            work_item(5, ["tier:high"], [self.comment(marked)]),
            work_item(6, [], [self.comment(marked)]),
            work_item(7, ["tier:high"], [self.comment(plain), self.comment(cm.START)]),
            work_item(8, [], [self.comment(plain)]),
        ]}
        written, lines = cm.approvals(data, PERSON, "2026-11-29")
        self.assertEqual(written[1], plain)
        self.assertEqual(written[2], marked)
        self.assertEqual(written[3], plain + "Tier: high, low\n")
        self.assertEqual(written[4], marked)
        self.assertNotIn(5, written)
        self.assertEqual(written[6], plain)
        self.assertNotIn(7, written)
        self.assertNotIn(8, written)
        self.assertIn("#5 has its approval: A user sees the list", lines)
        self.assertIn("#7 is started and keeps the approval of its start: A user sees the list", lines)
        # The reader: the newest approval of the account of the workflow, with the marker at its start.
        self.assertEqual(cm.approved_tier([self.comment(marked)]), "high")
        self.assertEqual(cm.approved_tier([self.comment(plain + "Tier: High, low \n")]), "high, low")
        self.assertIsNone(cm.approved_tier([self.comment(plain)]))
        self.assertIsNone(cm.approved_tier([self.comment(marked), self.comment(plain)]))
        self.assertIsNone(cm.approved_tier([self.comment(marked, PERSON)]))
        self.assertIsNone(cm.approved_tier([self.comment("A note.\n" + marked)]))
        self.assertIsNone(cm.approved_tier([self.comment(cm.MARKER + "\nTier: high\nDone: A user sees the list\n")]))
        self.assertIsNone(cm.approved_tier([]))
        # The collector: the labels, whether the issue holds an approval, and its tier, for each linked issue.
        for comments, approved, tier in (([{cf.COMMENT_USER: {cf.USER_LOGIN: BOT}, cf.COMMENT_BODY: marked}], True, "high"),
                                         ([{cf.COMMENT_USER: {cf.USER_LOGIN: PERSON}, cf.COMMENT_BODY: marked}], False, None),
                                         ([{cf.COMMENT_USER: {cf.USER_LOGIN: BOT}, cf.COMMENT_BODY: plain}], True, None),
                                         ([], False, None)):
            class Host(FakeHost):
                def get(self, path: str, optional: bool = False) -> object:
                    found = super().get(path, optional)
                    if path == f"/repos/{self.REPO}/issues/4":
                        return {**found, cf.ISSUE_LABELS: [{cf.LABEL_NAME: "tier:high"}, {cf.LABEL_NAME: "epic"}]}
                    return found

                def pages(self, path: str) -> list:
                    self.asked.append(path)
                    return comments if path == f"/repos/{self.REPO}/issues/4/comments" else super().pages(path)

            with self.subTest(approved=approved, tier=tier):
                host = Host(set())
                facts = cf.collect(FakeHost.REPO, FakeHost.NUMBER, {}, [], host)
                self.assertEqual(facts[cg.FACT_LINKED_ISSUES], [issue(4, labels=["tier:high", "epic"], approved=approved, tier=tier)])
                self.assertIn(f"/repos/{FakeHost.REPO}/issues/4/comments", host.asked)


class Merge(Temp):
    def test_the_planned_intent_and_the_report_of_the_intent_reviewer(self):
        """merge-by-tier, check 4: the verdict merges a ready change request of a run in a tier of the approver
        `agent` that holds the intent of its planned run, when the newest report of the intent reviewer is below
        the threshold on the head commit; with that report at the threshold, on another commit, or missing, a person
        merges, and the line says why."""
        for high in ('"contract.toml", "scripts/**"', '"contract.toml", "scripts/**", "intents/**"'):
            with self.subTest(high=high):
                code, out = self.verdict(PLANNED, high=high)
                self.assertEqual(code, cc.PASS, out)
                self.assertIn("tier low:", out)
                self.assertEqual(self.merge_line(out), MERGES + f": the approver of the tier is agent, and the reviews by agents "
                                                                f"closed on the head commit {HEAD}")
        newest = "the newest report of the intent reviewer"
        cases = {
            "at the threshold": ({cg.FACT_REVIEW_REPORTS: ["low", "medium"]}, f"{newest} is open at medium, at medium or above"),
            "above it": ({cg.FACT_REVIEW_REPORTS: ["high"]}, f"{newest} is open at high, at medium or above"),
            "another commit": ({cg.FACT_REVIEW_COMMIT: OTHER}, f"{newest} names the commit {OTHER}, not the head commit {HEAD}"),
            "no commit": ({cg.FACT_REVIEW_COMMIT: None}, f"{newest} names the commit None, not the head commit {HEAD}"),
            "no report": ({cg.FACT_REVIEW_REPORTS: []}, "the facts hold no report of the intent reviewer"),
            "no facts of the review": ({cg.FACT_REVIEW_REPORTS: ..., cg.FACT_REVIEW_COMMIT: ...},
                                       "the facts hold no report of the intent reviewer"),
            "no severity line": ({cg.FACT_REVIEW_REPORTS: ["low", None]}, f"{newest} has no severity line"),
        }
        for name, (changes, reason) in cases.items():
            with self.subTest(case=name):
                facts = {key: value for key, value in {**PLANNED, **changes}.items() if value is not ...}
                code, out = self.verdict(facts)
                self.assertEqual(code, cc.PASS, out)
                self.assertEqual(self.merge_line(out), PERSON_MERGES + f"the intent of the planned run {INTENT} changed, and {reason}")
        # Without the conditions of a planned run, the intent goes to a person as before.
        intent = PERSON_MERGES + "a file under intents/ changed, and a person approves an intent"
        renamed = {cg.FACT_CHANGED_FILES: [*CHANGED, "docs/app.md"],
                   cg.FACT_CHANGED_DETAILS: [*PLANNED[cg.FACT_CHANGED_DETAILS], detail("docs/app.md", "renamed", previous="intents/app.md")]}
        # The planner adds its file: an intent of that path that the change removes, renames away, or changes on the
        # main branch is an intent as each other one. So is the intent of a change with no file outside intents/ and
        # plans/: such a run built nothing.
        others = [d for d in PLANNED[cg.FACT_CHANGED_DETAILS] if d[cg.DETAIL_PATH] != INTENT]
        removed = {cg.FACT_CHANGED_DETAILS: [*others, detail(INTENT, "removed", deleted=30)]}
        moved_away = {cg.FACT_CHANGED_FILES: [f for f in CHANGED if f != INTENT] + ["docs/old.md"],
                      cg.FACT_CHANGED_DETAILS: [*others, detail("docs/old.md", "renamed", previous=INTENT)]}
        modified = {cg.FACT_CHANGED_DETAILS: [*others, detail(INTENT, "modified")]}
        no_details = {cg.FACT_CHANGED_DETAILS: ...}
        no_code = {cg.FACT_CHANGED_FILES: [INTENT, "plans/work-item-7.md"],
                   cg.FACT_CHANGED_DETAILS: [detail(INTENT, "added"), detail("plans/work-item-7.md", "added")]}
        for changes in ({cg.FACT_LINKED_ISSUES: [issue(approved=False)]},
                        {cg.FACT_CHANGED_FILES: [*CHANGED, "intents/app.md"]}, renamed, removed, moved_away, modified, no_details,
                        no_code):
            with self.subTest(changes=changes):
                facts = {key: value for key, value in {**PLANNED, **changes}.items() if value is not ...}
                code, out = self.verdict(facts)
                self.assertEqual(self.merge_line(out), intent)
        # The change request of a run links the open issue of its branch, or a person merges: a text that links
        # another issue must not hide the label of the leader on the issue of the run.
        for changes, number in (({cg.FACT_HEAD_BRANCH: "run/9"}, 9), ({cg.FACT_LINKED_ISSUES: [issue(9)]}, 7),
                                ({cg.FACT_LINKED_ISSUES: [issue(state="closed"), issue(9)]}, 7)):
            with self.subTest(changes=changes):
                facts = {**PLANNED, **changes}
                code, out = self.verdict(facts)
                self.assertEqual(self.merge_line(out), PERSON_MERGES + f"the change request of the branch {facts[cg.FACT_HEAD_BRANCH]} "
                                                                         f"does not link the open issue #{number} of its run")
        # A push after the run: the head commit is no commit of the run, so the intent goes to a person.
        code, out = self.verdict({**PLANNED, cg.FACT_RUN: {**PLANNED[cg.FACT_RUN], cg.RUN_COMMIT: OTHER}})
        self.assertEqual(self.merge_line(out), intent)
        code, out = self.verdict({**PLANNED, cg.FACT_LINKED_ISSUES: [issue(approved=False)]}, high='"contract.toml", "intents/**"')
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the approver of the tier is leader, not agent")
        # A change that is not ready, a label of the leader, and the shadow period keep the merge with a person.
        code, out = self.verdict({**PLANNED, cg.FACT_UNRESOLVED_THREADS: 1})
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the verdict is not ready")
        code, out = self.verdict({**PLANNED, cg.FACT_LINKED_ISSUES: [issue(labels=["tier:high"])]})
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the approver of the tier is leader, not agent")
        e = cc.Effective({cg.FIELD_CODE_BLOCKS: False}, {}, [], "", {})
        self.assertFalse(cg.merge_decision(PLANNED, e, True, {cg.TIER_APPROVER: cg.APPROVER_AGENT})[0])

    def test_a_test_that_exists(self):
        """merge-by-tier, check 5: a change that removes or renames a file of the test paths, or deletes a line of
        one, goes to a person; one that only adds lines to a test file, or adds a test file, does not; the field
        `checks.test_paths` of the contract replaces the default list."""
        test = "tests/test_app.py"
        base = {**CODE, cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md", test]}
        merges = {"lines added": [detail(test, deleted=0)], "a new test file": [detail(test, "added")]}
        for name, details in merges.items():
            with self.subTest(case=name):
                code, out = self.verdict({**base, cg.FACT_CHANGED_DETAILS: [detail("src/app.py"), *details]})
                self.assertEqual(code, cc.PASS, out)
                self.assertTrue(self.merge_line(out).startswith(MERGES), out)
        reason = "and a person reads a change of a test that exists"
        person = {
            "a deleted line": ([detail(test, deleted=1)], f"1 lines of the test file {test} are deleted, {reason}"),
            "removed": ([detail(test, "removed", deleted=12)], f"the test file {test} is removed, {reason}"),
            "renamed away": ([detail("src/app_check.py", "renamed", previous=test)],
                             f"the test file {test} is renamed to src/app_check.py, {reason}"),
            "renamed into the tests": ([detail(test, "renamed", previous="src/check.py")],
                                       f"the test file src/check.py is renamed to {test}, {reason}"),
            "copied": ([detail(test, "copied")], f"the test file {test} has the status copied, {reason}"),
            "no count": ([detail(test, deleted=None)],
                         f"the test file {test} changed, and the facts hold no status or no count of deleted lines for it"),
            "no detail of the file": ([], f"the test file {test} changed, and the facts hold no status or no count of deleted lines for it"),
            "the first such file": ([detail("tests/a_test.py", deleted=2), detail(test, "removed")],
                                    f"2 lines of the test file tests/a_test.py are deleted, {reason}"),
        }
        for name, (details, line) in person.items():
            with self.subTest(case=name):
                code, out = self.verdict({**base, cg.FACT_CHANGED_DETAILS: [detail("src/app.py"), *details]})
                self.assertEqual(code, cc.PASS, out)
                self.assertEqual(self.merge_line(out), PERSON_MERGES + line)
        # The default list holds the common forms; a path of another form is no test.
        for path in ("tests/a.py", "test/a.py", "src/tests/a.py", "src/test/a.py", "web/__tests__/a.js", "src/test_a.py",
                     "src/a_test.go", "web/a.test.js", "web/a.spec.ts", "test_a.py"):
            with self.subTest(path=path):
                self.assertTrue(cc.matches(path, cg.DEFAULT_TEST_PATHS))
        for path in ("src/app.py", "docs/testing.md", "src/contest.py"):
            with self.subTest(path=path):
                self.assertFalse(cc.matches(path, cg.DEFAULT_TEST_PATHS))
        # The field of the contract replaces the default list.
        removed = {**base, cg.FACT_CHANGED_DETAILS: [detail("src/app.py"), detail(test, "removed")]}
        code, out = self.verdict(removed, test_paths='["spec/**"]')
        self.assertEqual(code, cc.PASS, out)
        self.assertTrue(self.merge_line(out).startswith(MERGES), out)
        spec = {**base, cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md", "spec/app_spec.rb"],
                cg.FACT_CHANGED_DETAILS: [detail("src/app.py"), detail("spec/app_spec.rb", "removed")]}
        code, out = self.verdict(spec, test_paths='["spec/**"]')
        self.assertEqual(self.merge_line(out), PERSON_MERGES + f"the test file spec/app_spec.rb is removed, {reason}")
        # The collector: the status, the earlier path, and the count of deleted lines of each changed file.
        files = [{cf.FILE_NAME: "src/a.py", cf.FILE_STATUS: "modified", cf.FILE_ADDITIONS: 3, cf.FILE_DELETIONS: 1},
                 {cf.FILE_NAME: "tests/b.py", cf.FILE_STATUS: "renamed", cf.FILE_PREVIOUS: "tests/a.py", cf.FILE_ADDITIONS: 0, cf.FILE_DELETIONS: 0},
                 {cf.FILE_NAME: "tests/c.bin", cf.FILE_STATUS: "modified", cf.FILE_ADDITIONS: 0, cf.FILE_DELETIONS: 0},
                 {cf.FILE_NAME: "tests/d.py", cf.FILE_STATUS: "added", cf.FILE_ADDITIONS: 9, cf.FILE_DELETIONS: 0},
                 {cf.FILE_NAME: "tests/e.py", cf.FILE_STATUS: "removed"}]
        self.assertEqual(cf.changed_details(files), [detail("src/a.py", deleted=1), detail("tests/b.py", "renamed", previous="tests/a.py"),
                                                      detail("tests/c.bin", deleted=None), detail("tests/d.py", "added"),
                                                      detail("tests/e.py", "removed", deleted=None)])
        pr = {cf.PR_NUMBER: 8, cf.PR_TITLE: "t", cf.PR_BODY: "Closes #7\n"}
        self.assertEqual(cf.build_facts(pr, files, {}, 0, {})[cg.FACT_CHANGED_DETAILS], cf.changed_details(files))
        # A wrong form of the facts cannot run.
        for changes in ({cg.FACT_CHANGED_DETAILS: "tests/a.py"}, {cg.FACT_CHANGED_DETAILS: [{cg.DETAIL_PATH: test}]},
                        {cg.FACT_CHANGED_DETAILS: [{**detail(test), cg.DETAIL_DELETED: -1}]},
                        {cg.FACT_CHANGED_DETAILS: [{**detail(test), cg.DETAIL_DELETED: True}]},
                        {cg.FACT_CHANGED_DETAILS: [{**detail(test), cg.DETAIL_PREVIOUS: 3}]},
                        {cg.FACT_LINKED_ISSUES: [{**issue(), cg.ISSUE_LABELS: "tier:high"}]},
                        {cg.FACT_LINKED_ISSUES: [{**issue(), cg.ISSUE_APPROVED: "yes"}]},
                        {cg.FACT_LINKED_ISSUES: [{**issue(), cg.ISSUE_APPROVED_TIER: ["high"]}]}):
            with self.subTest(changes=changes):
                code, out = self.verdict({**base, **changes})
                self.assertEqual(code, cc.CANNOT_RUN, out)

    def test_the_facts_of_an_older_collector(self):
        """merge-by-tier, check 6: a facts file of an older collector, with no labels, no status, and no deleted
        lines, gives the decision of today: a person merges a change of a file under `intents/`."""
        old = {key: value for key, value in PLANNED.items() if key != cg.FACT_CHANGED_DETAILS}
        old[cg.FACT_LINKED_ISSUES] = [{cg.ISSUE_NUMBER: 7, cg.ISSUE_STATE: "open"}]
        code, out = self.verdict(old)
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "a file under intents/ changed, and a person approves an intent")
        # A change of code alone merges as before; a changed test file goes to a person, since no count says that no
        # line was deleted.
        code_only = {**old, cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md"]}
        code, out = self.verdict(code_only)
        self.assertTrue(self.merge_line(out).startswith(MERGES), out)
        code, out = self.verdict({**code_only, cg.FACT_CHANGED_FILES: ["src/app.py", "docs/product.md", "tests/test_app.py"]})
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the test file tests/test_app.py changed, and the facts hold no "
                                                               "status or no count of deleted lines for it")


class Texts(unittest.TestCase):
    def test_the_skill_the_documents_and_the_version(self):
        """merge-by-tier, check 7: the skill `tracker` and the documents hold the label, the five questions, the
        conditions, and the scope of the token; the skill `change-review` tells the reviewer to read each file that its
        newest earlier report names as not read, or to name it again; both manifests name the version 0.3.29 or a later one."""
        def one_line(text: str) -> str:
            return " ".join(text.split())

        review = (ROOT / "charter-practices" / "skills" / "change-review" / "SKILL.md").read_text()
        self.assertLess(len(review.splitlines()), 40)
        self.assertIn("After the first report, read each file that this line of the newest earlier report names, or name it again.",
                      one_line(review))
        text = (ROOT / "charter-practices" / "skills" / "tracker" / "SKILL.md").read_text()
        self.assertLess(len(text.splitlines()), 40)
        skill = one_line(text)
        questions = ("act on the outside with no way back", "send a message to a person, spend money, delete data, or publish",
                     "guard security: secrets, the login, permissions, the boundary of a run",
                     "change stored data, or the form of that data",
                     "control the factory itself: the contract, the checks, the verdict, the hooks, the workflows",
                     "change the architecture")
        for part in (*questions, "propose the label `tier:high` (or the name of the first tier of the contract)",
                     "write the question in one line on the issue", "The start of the milestone by the leader approves it"):
            with self.subTest(part=part):
                self.assertIn(part, skill)
        contract = (ROOT / "docs" / "contract.md").read_text()
        merge = one_line(contract[contract.index("## The merge by the verdict\n"):contract.index("## The evidence record\n")])
        for part in ("It acts on the outside with no way back", "It guards security", "It changes stored data",
                     "It controls the factory itself", "It changes the architecture", "`tier:high`", "A label `tier:<name>`",
                     "The line `Tier: <name>`", "a label raises a tier and never lowers one", "`checks.test_paths`",
                     "the intent of the planned run of the change request", "`intents/work-item-<number>.md`",
                     "a fine-grained token for this repo only, with write access to the contents and the pull requests, and no "
                     "access to the workflow files", "the approver `agent` in a tier", "the flag `review.code_blocks`",
                     "waits for the leader in each tier", "`charter-gate tier --repo-only` reads no label"):
            with self.subTest(part=part):
                self.assertIn(part, merge)
        self.assertIn("| `checks.test_paths` | set |", contract)
        start = one_line(contract[contract.index("## The start of a milestone\n"):contract.index("## On the code host\n")])
        self.assertIn("For an issue with a label `tier:<name>`, the approval holds one more line after the line `Done:`, "
                      "`Tier: <name>`", start)
        for key in ("`labels`", "`approved`", "`approved_tier`", "`changed_details`", "`deleted_lines`"):
            self.assertIn(key, contract)
        self.assertNotIn("—", contract)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        control = decisions[decisions.index("## C. Control"):decisions.index("## D.")]
        c12 = next(row for row in control.splitlines() if row.startswith("| C12 |"))
        # reviewer-judges-tests-and-drops changed the condition on a test that is renamed or loses a line (E23).
        for part in ("other than the intent of a planned run", "no test that exists is removed, and the reviewer of the code "
                     "accepts the change of each test that is renamed or loses a line (E20, E23)"):
            self.assertIn(part, c12)
        rows = decisions[decisions.index("## E. Agent boundary"):decisions.index("## F.")].splitlines()
        row = [r for r in rows if r.startswith("| E20 |")]
        self.assertEqual(len(row), 1)
        for part in ("`tier:<name>`", "`Tier: <name>`", "five questions", "never lowers one", "planned run", "| 2026-11-29 |"):
            self.assertIn(part, row[0])
        self.assertEqual(rows.index(row[0]), rows.index(next(r for r in rows if r.startswith("| E19 |"))) + 1)
        deploy = re.search(r"^\| Deploy \| (.*)$", (ROOT / "docs" / "product.md").read_text(), re.M).group(1)
        self.assertIn("A label `tier:<name>` of the leader on the issue of a work item raises its tier", deploy)
        for path in (ROOT / "AGENTS.md", ROOT / "charter" / "templates" / "AGENTS.md"):
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertIn("the merge by the approver of the tier approves both. [build.plan_before_code]", one_line(path.read_text()))
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 29))


if __name__ == "__main__":
    unittest.main()
