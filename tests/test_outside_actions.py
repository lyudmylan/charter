"""Tests of the lines `uses:` of the workflows. Intent: outside-actions-by-commit.
Run: python3 -m unittest discover -s tests

No test uses the network: a test reads the form of each line, and that the files agree. It cannot read that a
commit is the one of its version; a person reads that at the code host when the commits are renewed.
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
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
import charter_setup as cs  # noqa: E402
import charter_update as cu  # noqa: E402

WORKFLOWS = ROOT / ".github" / "workflows"
TEMPLATES = ROOT / "charter" / "templates"
USES = re.compile(r"^\s*(?:- )?uses:\s*(.*?)\s*$", re.M)
# The owner and the repo, a full commit of 40 signs, and the full version in a comment.
BY_COMMIT = re.compile(r"([\w.-]+/[\w.-]+(?:/[\w./-]+)?)@([0-9a-f]{40}) # (v\d+\.\d+\.\d+)")
FLAGS = ["--repo", "sample", "--source", "https://example.com/org/rules", "--source-version", "v1",
         "--leader", "alice", "--quality", "python3 -m unittest discover -s tests"]
TOOLCHAIN_STEP = "- uses: example/setup-tool@v1"
WRITTEN = ".github/workflows"


LOCAL = "./"   # a workflow of the same repo, at the same commit: no outside action


def uses_of(text: str) -> list[str]:
    """What stands after `uses:` in each such line of a workflow that names an outside action, with its comment.
    A line that calls a workflow of the same repo, `uses: ./<path>`, is left out: it names no outside code."""
    return [line for line in USES.findall(text) if not line.startswith(LOCAL)]


def files() -> dict[str, str]:
    """Each workflow of this repo and each workflow template, by its folder and its name."""
    return {f"{folder.name}/{path.name}": path.read_text()
            for folder in (WORKFLOWS, TEMPLATES) for path in sorted(folder.glob("*.yml"))}


def outside_the_block(text: str) -> str:
    """A written workflow with no line of the toolchain block: the steps of the block are of the repo."""
    lines, kept, inside = text.splitlines(), [], False
    for line in lines:
        if line.strip() == cs.TOOLCHAIN_START:
            inside = True
        elif line.strip() == cs.TOOLCHAIN_END:
            inside = False
        elif not inside:
            kept.append(line)
    return "\n".join(kept) + "\n"


class Lines(unittest.TestCase):
    def test_each_line_names_a_full_commit_and_the_version(self):
        """outside-actions-by-commit, check 1."""
        texts = files()
        added = "a workflow or a line `uses:` was added or removed: read it, then change this count"
        self.assertEqual(len([name for name in texts if name.startswith("workflows/")]), 7, added)
        self.assertEqual(len([name for name in texts if name.startswith("templates/")]), 6, added)
        count = 0
        for name, text in texts.items():
            lines = uses_of(text)
            self.assertTrue(lines, f"{name}: no line `uses:`")
            local = [line for line in USES.findall(text) if line.startswith(LOCAL)]
            # record-of-a-release: the workflow `milestone` calls the workflow `tests` of the same repo, and no other one.
            self.assertEqual(local, ["./.github/workflows/tests.yml"] if name.endswith("/milestone.yml") else [], name)
            self.assertEqual(len(lines) + len(local), text.count("uses:"), f"{name}: a line `uses:` in another form")
            for line in lines:
                with self.subTest(file=name, line=line):
                    self.assertIsNotNone(BY_COMMIT.fullmatch(line), "no full commit with the version in a comment")
                    count += 1
        # second-try-of-the-intent-reviewer: the workflow `review-intents` and its template run the reviewer two times.
        self.assertEqual(count, 29, added)

    def test_the_form_refuses_a_tag_a_branch_and_a_short_commit(self):
        """outside-actions-by-commit, check 1: the test of the form fails for each other way to name an action."""
        commit = "11d5960a326750d5838078e36cf38b85af677262"
        for line in ("actions/checkout@v4", "actions/checkout@v4.4.0", "actions/checkout@main",
                     f"actions/checkout@{commit[:12]} # v4.4.0", f"actions/checkout@{commit}",
                     f"actions/checkout@{commit} # v4", f"actions/checkout@{commit.upper()} # v4.4.0",
                     f"actions/checkout@{commit}  # v4.4.0 and a word"):
            with self.subTest(line=line):
                self.assertIsNone(BY_COMMIT.fullmatch(line))
        self.assertIsNotNone(BY_COMMIT.fullmatch(f"actions/checkout@{commit} # v4.4.0"))
        self.assertIsNotNone(BY_COMMIT.fullmatch(f"owner/repo/a/path@{commit} # v1.0.292"))

    def test_the_files_agree_on_the_commit_of_a_version(self):
        """outside-actions-by-commit, check 2: one commit for one version of an action, one version for one
        commit, and one version for one major version of an action, in all files."""
        commits, versions, majors = {}, {}, {}
        for name, text in files().items():
            for line in uses_of(text):
                action, commit, version = BY_COMMIT.fullmatch(line).groups()
                major = version.split(".")[0]
                with self.subTest(file=name, line=line):
                    self.assertEqual(commits.setdefault((action, version), commit), commit)
                    self.assertEqual(versions.setdefault(commit, (action, version)), (action, version))
                    self.assertEqual(majors.setdefault((action, major), version), version)
        self.assertEqual(sorted(majors), [("actions/checkout", "v4"), ("actions/checkout", "v7"),
                                          ("anthropics/claude-code-action", "v1")],
                         "a new action or a new major version: compare its commit with the code host, then add it here")

    def test_a_workflow_of_this_repo_names_the_lines_of_its_template(self):
        """outside-actions-by-commit, check 2."""
        for template in sorted(TEMPLATES.glob("*.yml")):
            with self.subTest(file=template.name):
                self.assertEqual(uses_of((WORKFLOWS / template.name).read_text()), uses_of(template.read_text()))


class Repo(unittest.TestCase):
    def setUp(self):
        self.work = Path(tempfile.mkdtemp())
        self.toolchain = self.work / "toolchain.yml"
        self.toolchain.write_text(TOOLCHAIN_STEP + "\n")
        self.repo = self.work / "repo"
        self.repo.mkdir()

    def tearDown(self):
        shutil.rmtree(self.work, ignore_errors=True)

    def set_up(self, templates: Path) -> None:
        with mock.patch.object(cs, "TEMPLATES", templates), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cs.main([*FLAGS, "--toolchain", str(self.toolchain), "--target", str(self.repo)]), 0)

    def written(self) -> dict[str, str]:
        return {path.name: path.read_text() for path in sorted((self.repo / WRITTEN).glob("*.yml"))}

    def assert_by_commit(self) -> None:
        texts = self.written()
        self.assertEqual(sorted(texts), sorted(path.name for path in TEMPLATES.glob("*.yml")))
        for name, text in texts.items():
            with self.subTest(file=name):
                self.assertEqual(uses_of(outside_the_block(text)), uses_of((TEMPLATES / name).read_text()))
                for line in uses_of(outside_the_block(text)):
                    self.assertIsNotNone(BY_COMMIT.fullmatch(line), line)

    def test_the_setup_writes_the_lines(self):
        """outside-actions-by-commit, check 3: each written workflow names the lines of its template, and the
        step of the toolchain of the repo stays as the repo gave it."""
        self.set_up(cs.TEMPLATES)
        self.assert_by_commit()
        self.assertIn(cs.STEP_INDENT + TOOLCHAIN_STEP + "\n", self.written()["tests.yml"])

    def test_the_update_brings_the_lines(self):
        """outside-actions-by-commit, check 4: a repo that was set up from templates that name a tag gets the
        commits with the update, and the step of the toolchain of the repo stays."""
        old = self.work / "old-templates"
        shutil.copytree(cs.TEMPLATES, old)
        for path in old.glob("*.yml"):
            text = re.sub(r"(uses: [\w./-]+)@[0-9a-f]{40} # (v\d+)\.\d+\.\d+", r"\1@\2", path.read_text())
            self.assertNotRegex(text, r"@[0-9a-f]{40}")
            path.write_text(text)
        self.set_up(old)
        self.assertIn("uses: actions/checkout@v4\n", self.written()["verdict.yml"])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cu.main(["--target", str(self.repo), "--old-templates", str(old)])
        self.assertEqual(code, 0, out.getvalue())
        self.assert_by_commit()
        self.assertIn(cs.STEP_INDENT + TOOLCHAIN_STEP + "\n", self.written()["tests.yml"])
        for name in self.written():
            self.assertIn(f"updated: {WRITTEN}/{name}\n", out.getvalue())


class Texts(unittest.TestCase):
    def test_the_document_and_the_version(self):
        """outside-actions-by-commit, check 5."""
        text = (ROOT / "docs" / "contract.md").read_text()
        section = text[text.index("## The setup step"):text.index("## The checker")]
        for part in ("names each outside action by its full commit", "with the version in a comment",
                     "can move a tag to other code", "a job\nwith a secret of the repo would run that code",
                     "git ls-remote", "the line that ends with `^{}`", "The steps of the block of the toolchain",
                     "tests/test_outside_actions.py"):
            self.assertIn(part, section)
        versions = [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")]
        self.assertEqual(versions[0], versions[1])
        self.assertGreaterEqual(tuple(int(part) for part in versions[0].split(".")), (0, 3, 41))


if __name__ == "__main__":
    unittest.main()
