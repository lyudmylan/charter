"""Tests of the check of a change against the architecture documents that the contract names (work item 333,
intents/work-item-333.md). Run: python3 -m unittest discover -s tests

Each test names the check of the intent that it implements, in its docstring. No test calls the code host and no test
runs a model: the step of the workflow runs with `bash -e` and the scripts of this version.
"""

import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "charter" / "bin"
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_container as ccont  # noqa: E402
import charter_local as cl  # noqa: E402
import charter_review as rv  # noqa: E402
from test_skills import check_skill, one_line  # noqa: E402
from test_workflows import TEMPLATES, run_block, run_shell, with_scripts  # noqa: E402

GIT_USER = ["-c", "user.name=test", "-c", "user.email=test@example.invalid"]
RULES = "RULES.md"
DOCUMENTS = ["docs/architecture.md", "docs/parts.md"]
STEP = "Name the architecture documents to the reviewer"
LINE_OUTPUT = "${{ steps.architecture.outputs.line }}"
DEPTH_LINE = ("The tier of the change is ${{ steps.tier.outputs.tier }}, and the depth of the review is "
              "${{ steps.tier.outputs.depth }}.")
SKILL = ROOT / "charter-practices" / "skills" / "change-review" / "SKILL.md"
HEAD = "a" * 40


def command(name: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(BIN / name), *args], capture_output=True, text=True, check=False,
                          stdin=subprocess.DEVNULL)


def with_documents(contract: Path, documents: list[str]) -> None:
    """The contract with the field set to the documents, in a table [documents] at its end."""
    value = ", ".join(json.dumps(name) for name in documents)
    contract.write_text(contract.read_text() + f"\n[documents]\narchitecture = [{value}]\n")


class Contract(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.clone = self.dir / "clone"
        (self.clone / "docs").mkdir(parents=True)
        (self.clone / RULES).write_text("# The rules of the repo\n")
        for name in DOCUMENTS:
            (self.clone / name).write_text("# The architecture\n\nThe parser calls no network.\n")
        subprocess.run(["git", "init", "-q", str(self.clone)], check=True)
        subprocess.run(["git", "-C", str(self.clone), "add", "."], check=True)
        subprocess.run(["git", *GIT_USER, "-C", str(self.clone), "commit", "-q", "-m", "one"], check=True)
        folder = self.dir / "person"
        made = command("charter-person", "--folder", str(folder), "--target", str(self.clone), "--repo", "app",
                       "--person", "bob", "--quality", "true", "--instructions", RULES)
        self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
        self.contract = folder / "charter.toml"
        self.written = self.contract.read_text()

    def check(self, documents: list[str] | None) -> subprocess.CompletedProcess:
        self.contract.write_text(self.written)
        if documents is not None:
            with_documents(self.contract, documents)
        return command("charter-check", "all", str(self.contract), "--root", str(self.clone))

    def test_the_field_and_its_check(self):
        """work-item-333, check 2: the schema holds the field of kind `set`; a contract that names existing documents
        passes; a missing, absolute, outside, or spaced path fails and is named; no value passes as today."""
        schema = tomllib.loads((ROOT / "charter" / "schema" / "contract.toml").read_text())
        self.assertEqual(schema["fields"][cc.FIELD_ARCHITECTURE]["kind"], "set")
        self.assertIn("architecture documents", schema["fields"][cc.FIELD_ARCHITECTURE]["note"])
        today = self.check(None)
        self.assertEqual(today.returncode, 0, today.stdout)
        self.assertNotIn("architecture", today.stdout)
        named = self.check(DOCUMENTS)
        self.assertEqual(named.returncode, 0, named.stdout)
        self.assertIn("pass: all contract checks", named.stdout)
        (self.dir / "outside.md").write_text("# Outside the clone\n")
        (self.clone / "docs" / "a b.md").write_text("# Spaced\n")
        field = cc.FIELD_ARCHITECTURE
        cases = {
            "docs/missing.md": f"docs/missing.md: an architecture document of {field} is missing under the root",
            "../outside.md": f"../outside.md: an architecture document of {field} is not a path under the root",
            str(self.dir / "outside.md"): f"{self.dir / 'outside.md'}: an architecture document of {field} is not a "
                                          "path under the root",
            "docs/a b.md": f"'docs/a b.md': an architecture document of {field} holds a space or a line break",
            "docs/a\nb.md": f"'docs/a\\nb.md': an architecture document of {field} holds a space or a line break",
        }
        for name, message in cases.items():
            with self.subTest(name=name):
                failed = self.check([DOCUMENTS[0], name])
                self.assertEqual(failed.returncode, 1, failed.stdout)
                self.assertIn(message, failed.stdout)
                self.assertNotIn(f"{DOCUMENTS[0]}: an architecture document", failed.stdout)


class Brief(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def start(self, documents: list[str], mode: str = cl.MODE_PRODUCT) -> cl.Start:
        start = cl.Start(self.dir / "charter.toml", self.dir / "clone", 7)
        start.architecture, start.mode = list(documents), mode
        return start

    def test_the_brief_of_a_local_review_names_each_document(self):
        """work-item-333, check 3: with two documents, the brief of the review and of the second read name
        `/workspace/<path>` of each and say that the reviewer checks the change against them; with no value both
        equal the brief of today; the brief of the prototype mode does not change."""
        found = {"earlier": False, "since": False}
        today = {"review": cl.REVIEW_BRIEF.format(number=7, depth=cl.REVIEW_DEPTH, base="b" * 40, head=HEAD,
                                                  earlier=cl.NO_EARLIER, headings=cl.headings_text(cc.ISSUE_HEADINGS)),
                 "second": cl.SECOND_BRIEF.format(number=7, depth=cl.REVIEW_DEPTH, head=HEAD,
                                                  headings=cl.headings_text(cc.ISSUE_HEADINGS))}
        plain = self.start([])
        self.assertEqual(cl.review_brief(plain, "b" * 40, HEAD, found), today["review"])
        self.assertEqual(cl.second_brief(plain, HEAD), today["second"])
        start = self.start(DOCUMENTS)
        line = rv.architecture_line(DOCUMENTS, "/workspace/")
        self.assertEqual(line, "The architecture documents of the repo: `/workspace/docs/architecture.md`, "
                               "`/workspace/docs/parts.md`. Read each one, and check the change against them, as the "
                               "item of the architecture of the checklist of the skill says.")
        for name, brief in (("review", cl.review_brief(start, "b" * 40, HEAD, found)),
                            ("second", cl.second_brief(start, HEAD))):
            with self.subTest(brief=name):
                for document in DOCUMENTS:
                    self.assertIn(f"`/workspace/{document}`", brief)
                self.assertIn("check the change against them", brief)
                depth = f"The depth of the review is {cl.REVIEW_DEPTH}.\n"
                self.assertIn(f"{depth}{line}\n", brief)
                self.assertEqual(brief.replace(f"{line}\n", ""), today[name])
        # The kind sandbox-runtime: the line names each document at the real place of the clone.
        start.isolation = ccont.Isolation(ccont.KIND_SANDBOX, "srt", (), (), "app")
        sandboxed = cl.review_brief(start, "b" * 40, HEAD, found, self.dir / "review")
        for document in DOCUMENTS:
            self.assertIn(f"`{(self.dir / 'clone').resolve()}/{document}`", sandboxed)
        # The prototype mode: its reviewer looks for cheating only, with or without the field.
        for name, call in (("review", lambda s: cl.review_brief(s, "b" * 40, HEAD, found)),
                           ("second", lambda s: cl.second_brief(s, HEAD))):
            with self.subTest(prototype=name):
                self.assertEqual(call(self.start(DOCUMENTS, cl.MODE_PROTOTYPE)), call(self.start([], cl.MODE_PROTOTYPE)))
                self.assertNotIn("architecture", call(self.start(DOCUMENTS, cl.MODE_PROTOTYPE)))

    def architecture(self, contract: Path) -> tuple[int, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = rv.main(["architecture", "--contract", str(contract)])
        return code, out.getvalue() + err.getvalue()

    def test_the_workflow_takes_the_documents_from_the_base_contract(self):
        """work-item-333, check 4: the command prints one line that names each document, and nothing with no value;
        the template calls it on the base contract in a step before the reviewer, with the guard of `--help`, and the
        prompt of both runs of the reviewer holds its output; the local run and the command share one function."""
        contract = self.dir / "base-charter.toml"
        contract.write_text('schema = 1\n\n[repo]\nname = "app"\n')
        self.assertEqual(self.architecture(contract), (0, ""))
        with_documents(contract, DOCUMENTS)
        self.assertEqual(self.architecture(contract), (0, rv.architecture_line(DOCUMENTS) + "\n"))
        for document in DOCUMENTS:
            self.assertIn(f"`{document}`", rv.architecture_line(DOCUMENTS))
        contract.write_text('schema = 1\n\n[documents]\narchitecture = ["docs/a\\nb.md"]\n')
        code, text = self.architecture(contract)
        self.assertEqual(code, 2)
        self.assertIn("holds a space or a line break", text)
        for refused in ("/etc/passwd", "../outside.md", "docs/a`b.md"):
            contract.write_text(f'schema = 1\n\n[documents]\narchitecture = ["{refused}"]\n')
            code, text = self.architecture(contract)
            self.assertEqual(code, 2, refused)
            self.assertIn("is absolute, leaves the root of the code, or holds a backtick", text)
        # The template: the step after the step of the tier and before the first run of the reviewer.
        workflow = (TEMPLATES / "review-code.yml").read_text()
        lines = workflow.splitlines()
        place = lines.index(f"      - name: {STEP}")
        self.assertLess(lines.index("      - name: Read the tier of the change and the depth of its review"), place)
        self.assertLess(place, workflow.splitlines().index("        id: review"))
        self.assertEqual(lines[place + 1], "        id: architecture")
        script = run_block(workflow, STEP)
        self.assertIn('charter_review.py" architecture --help >/dev/null', script)
        self.assertIn('--contract "$RUNNER_TEMP/base-charter.toml"', script)
        prompts = re.findall(r"          prompt: \|\n(.*?)\n          claude_args:", workflow, re.S)
        self.assertEqual(len(prompts), 2)
        for prompt in prompts:
            with self.subTest(prompt=prompt.splitlines()[0]):
                self.assertIn(f"{DEPTH_LINE}\n            {LINE_OUTPUT}\n", prompt)
        # The real step text, with the scripts of this version: the line of the base contract, or no line.
        for documents, expected in ((DOCUMENTS, rv.architecture_line(DOCUMENTS)), ([], "")):
            with self.subTest(documents=documents):
                runner = Path(tempfile.mkdtemp(dir=self.dir))
                with_scripts(runner)
                base = runner / "base-charter.toml"
                base.write_text('schema = 1\n\n[repo]\nname = "app"\n')
                if documents:
                    with_documents(base, documents)
                output = runner / "output"
                code, text = run_shell(script, runner, {"RUNNER_TEMP": str(runner), "GITHUB_OUTPUT": str(output)})
                self.assertEqual(code, 0, text)
                self.assertEqual(output.read_text(), f"line={expected}\n")
        # A Charter without the command: the guard gives an empty line and one line in the log.
        runner = Path(tempfile.mkdtemp(dir=self.dir))
        with_scripts(runner)
        (runner / "charter" / "charter" / "scripts" / "charter_review.py").write_text(
            "import sys\nsys.stderr.write(\"error: argument command: invalid choice: 'architecture'\\n\")\nsys.exit(2)\n")
        output = runner / "output"
        code, text = run_shell(script, runner, {"RUNNER_TEMP": str(runner), "GITHUB_OUTPUT": str(output)})
        self.assertEqual(code, 0, text)
        self.assertEqual(output.read_text(), "line=\n")
        self.assertIn("the command architecture of Charter gave no answer", text)
        # One function for the line: the local run calls the function of the review script.
        local = (ROOT / "charter" / "scripts" / "charter_local.py").read_text()
        self.assertIn("rv.architecture_line(start.architecture", local)
        self.assertNotIn("The architecture documents of the repo", local)


class Skill(unittest.TestCase):
    def test_the_rule_and_its_severity(self):
        """work-item-333, check 5: the checklist item of the architecture, its two cases, the change of the
        architecture that the work item does not name, the severity, the sentence with its path, the fit of a change
        that changes the document, and "no finding" with no document; the skill still passes `check_skill`."""
        check_skill(self, "change-review")
        text = one_line(SKILL.read_text())
        checklist = text.split("## The checklist", 1)[1].split("## The depth", 1)[0]
        item = next(part for part in checklist.split(" - ") if "architecture document" in part)
        for part in ("A change that does not fit an architecture document that the brief names",
                     "it breaks a rule, an invariant, or a boundary between parts that a named document states",
                     "it adds a part that the documents do not hold",
                     "it needs a change of the architecture that its work item does not name",
                     "The finding is `high`", "it names the sentence of the document with its path",
                     "A change that also changes the named document, as its work item asks, fits",
                     'With no architecture document in the brief, the item is "no finding"'):
            with self.subTest(part=part):
                self.assertIn(part, item)
        severity = text.split("## Severity", 1)[1].split("`medium`:", 1)[0]
        self.assertIn("`high`:", severity)
        self.assertIn("a change that does not fit an architecture document of the brief", severity.split("`high`:", 1)[1])


class Documents(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-333, check 6: one version of the two manifests, the row of the field, the sentence of the product
        document, the row D23 after D22, and the field as a comment line only in both templates of a contract."""
        versions = {json.loads((ROOT / name / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for name in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 5, 28))
        contract = (ROOT / "docs" / "contract.md").read_text()
        self.assertRegex(contract, r"(?m)^\| `documents\.architecture` \| set \| ")
        product = (ROOT / "docs" / "product.md").read_text()
        test_row = re.search(r"^\| Test \| .*$", product, re.M).group(0)
        self.assertIn("The reviewer of the code checks each change against the architecture documents that the "
                      "contract names, and a change that does not fit is a high finding", test_row)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        group = decisions.split("## D. Lifecycle", 1)[1].split("\n## ", 1)[0]
        ids = re.findall(r"^\| (D\d+) \|", group, re.M)
        self.assertEqual(ids[ids.index("D22") + 1], "D23")
        row = re.search(r"^\| D23 \| (.*) \| (.*) \| 2026-12-30 \|$", group, re.M)
        self.assertIsNotNone(row, "no row D23 dated 2026-12-30")
        self.assertIn("a job of the reviewer of the code, not a new agent", row.group(1))
        self.assertIn("only when the contract names the documents", row.group(1))
        self.assertIn('"Building effective agents"', row.group(2))
        self.assertIn("add a part only when it improves the result", row.group(2))
        for name in ("charter.toml", "person.toml"):
            with self.subTest(template=name):
                text = (ROOT / "charter" / "templates" / name).read_text()
                self.assertIn('\n# architecture = ["docs/architecture.md"]\n', text)
                self.assertIsNone(re.search(r"(?m)^architecture\s*=", text))


if __name__ == "__main__":
    unittest.main()
