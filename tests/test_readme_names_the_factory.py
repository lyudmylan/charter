"""Tests of the README that names the factory, and of the reviewer of the code that reads it. Intent: work-item-272.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and no
test starts an agent.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_review as cr  # noqa: E402
import test_skills  # noqa: E402

ABOUT = ("Engineering discipline framework for human-agent teams: the AI-native software development lifecycle, "
         "including the software factory, through the eyes of the engineering leader.")
README_LINE = ("A file under a code path changed: read README.md, and report a finding of a stale document when the change "
               "adds, removes, or renames a thing that it names, or adds a part of the factory that it lacks.")
LINKS = ("docs/contract.md#the-run", "docs/contract.md#the-local-run", "docs/contract.md#the-isolation-of-a-local-run",
         "docs/contract.md#the-intent-reviewer", "docs/contract.md#the-reviewer-of-the-code",
         "docs/contract.md#the-merge-by-the-verdict")
PARTS = {"run on the code host": ("docs/contract.md#the-run",),
         "local run of a person": ("docs/contract.md#the-local-run",),
         "isolation of a run": ("docs/contract.md#the-isolation-of-a-local-run",),
         "two reviewers": ("docs/contract.md#the-intent-reviewer", "docs/contract.md#the-reviewer-of-the-code"),
         "verdict that merges by tier": ("docs/contract.md#the-merge-by-the-verdict",)}
MIN_MOVED_WORDS = 8    # a sentence of the README of at least this many words that a document of `docs/` holds is moved text
LINK = re.compile(r"\]\((docs/(?:contract|product)\.md)#([^)]+)\)")
MAX_README_LINES = 100
GIT_USER = ["-c", "user.name=test", "-c", "user.email=test@example.invalid"]


def one_line(text: str) -> str:
    return " ".join(text.split())


def anchor(heading: str) -> str:
    """The anchor of a heading in the form of the code host: lower case, spaces as `-`, no other mark."""
    return re.sub(r"[^a-z0-9 _-]", "", heading.strip().lower()).replace(" ", "-")


def anchors(path: Path) -> set[str]:
    return {anchor(line.lstrip("#")) for line in path.read_text().splitlines() if re.match(r"#{1,6} ", line)}


def first_sentence(text: str) -> str:
    """The first sentence of the text after the title and the badges, with each line break as one space."""
    lines = [line for line in text.splitlines()[1:] if line.strip() and not line.startswith("[![")]
    paragraph = []
    for line in lines:
        paragraph.append(line)
        if ". " in line or line.endswith("."):
            break
    joined = one_line(" ".join(paragraph))
    return joined[:joined.index(". ") + 1] if ". " in joined else joined


def versions() -> list[str]:
    return [json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
            for plugin in ("charter", "charter-practices")]


class Readme(unittest.TestCase):
    def test_the_readme_names_each_part_of_the_factory_with_a_link(self):
        """work-item-272, check 1: the section `## The factory` before `## Documents` names each part with its link in
        the same row of its table, and each link has an anchor that is a heading of its target file; the five links of the scope
        stand; no sentence of the section is text of `docs/`; at most 100 lines; each command of `charter/bin/` is
        still named."""
        text = (ROOT / "README.md").read_text()
        self.assertLessEqual(len(text.splitlines()), MAX_README_LINES)
        self.assertIn("\n## The factory\n", text)
        self.assertLess(text.index("\n## The factory\n"), text.index("\n## Documents\n"))
        section = text.split("\n## The factory\n", 1)[1].split("\n## ", 1)[0]
        flat = one_line(section)
        self.assertIn("intent reviewer", flat.lower())
        self.assertIn("reviewer of the code", flat.lower())
        items = [one_line(item) for item in section.split("\n| ")[1:]]     # the rows of the table of the parts
        for part, links in PARTS.items():
            with self.subTest(part=part):
                item = next((item for item in items if part in item.lower()), "")
                self.assertTrue(item, part)
                for link in links:
                    self.assertIn(f"]({link})", item)
        docs = " ".join(one_line(path.read_text()) for path in sorted((ROOT / "docs").glob("*.md")))
        for sentence in re.split(r"(?<=\.) ", flat):
            if len(sentence.split()) >= MIN_MOVED_WORDS:
                with self.subTest(sentence=sentence):
                    self.assertNotIn(sentence, docs)
        for link in LINKS:
            with self.subTest(link=link):
                self.assertIn(f"]({link})", section)
        found = LINK.findall(section)
        self.assertGreaterEqual(len(found), len(LINKS))
        for target, name in found:
            with self.subTest(target=target, anchor=name):
                self.assertIn(name, anchors(ROOT / target))
        for command in sorted(path.name for path in (ROOT / "charter" / "bin").iterdir()):
            with self.subTest(command=command):
                self.assertIn(f"`{command}`", text)

    def test_the_first_sentence_is_the_about_text(self):
        """work-item-272, check 2: the first sentence of the README after the title and the badges, and of the product
        document after the title, is the About text."""
        for path in (ROOT / "README.md", ROOT / "docs" / "product.md"):
            with self.subTest(file=path.name):
                self.assertEqual(first_sentence(path.read_text()), ABOUT)

    def test_the_readme_names_no_version(self):
        """work-item-272, check 3: no text of the form `<n>.<n>.<n>`, and neither version of the two manifests."""
        text = (ROOT / "README.md").read_text()
        self.assertIsNone(re.search(r"\d+\.\d+\.\d+", text))
        for version in versions():
            self.assertNotIn(version, text)


class Review(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)

    def git(self, repo: Path, *args: str) -> None:
        subprocess.run(["git", *GIT_USER, *args], cwd=repo, check=True, capture_output=True)

    def repo(self, contract: str | None = '[documents]\ncode_paths = ["src/**"]\n', readme: bool = True,
             changed: str = "src/list.py") -> Path:
        """A repo whose base holds the contract, the README, a file of code, and a test; the change takes a line from
        the test and changes the named file."""
        repo = self.dir / "repo"
        repo.mkdir()
        files = {"src/list.py": "items = []\n", "tests/test_list.py": "a = 1\nb = 2\n", "docs/notes.md": "Notes.\n"}
        if contract is not None:
            files[cr.CONTRACT_FILE] = contract
        if readme:
            files["README.md"] = "# App\n\nThe app.\n"
        for path, text in files.items():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text)
        self.git(repo, "init", "-q", "-b", "main")
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", "base")
        self.git(repo, "branch", "base")
        (repo / changed).write_text((repo / changed).read_text() + "more\n")
        (repo / "tests/test_list.py").write_text("a = 1\n")
        self.git(repo, "commit", "-q", "-a", "-m", "change")
        return repo

    def diffs(self, repo: Path) -> tuple[list[str], list[str]]:
        out = self.dir / "out"
        self.assertEqual(cr.main(["diffs", "--base", "base", "--out", str(out), "--root", str(repo)]), cc.PASS)
        return (out / cr.DIFF_INDEX).read_text().splitlines(), (out / cr.TEST_CHANGES).read_text().splitlines()

    def test_a_change_of_a_code_path_names_the_readme_in_the_list(self):
        """work-item-272, check 4: a change of `src/list.py` under the code path `src/**` puts the line of the README
        after the lines of the diff files and before the empty line and the lines of the test changes; the help text
        of `diffs` names the line."""
        index, tests = self.diffs(self.repo())
        self.assertEqual(cr.README_LINE, README_LINE)
        self.assertIn(README_LINE.split(": ", 1)[1], one_line(cr.__doc__))
        self.assertEqual(index.count(README_LINE), 1)
        at = index.index(README_LINE)
        self.assertEqual([line.split(": ", 1)[0] for line in index[1:at]], ["- 001.diff", "- 002.diff"])
        self.assertEqual(index[at + 1], "")
        self.assertEqual(index[at + 2:], tests)
        self.assertEqual(tests[1:], ["- tests/test_list.py: 1 deleted lines"])

    def test_no_line_of_the_readme_without_a_code_path_or_a_readme(self):
        """work-item-272, check 5: no line for a change of no file under a code path, a base whose contract has no
        field `documents.code_paths`, a base with no contract, and a repo with no README; the list is as before."""
        cases = {"no file under a code path": {"changed": "docs/notes.md"},
                 "no field": {"contract": '[checks]\ntest_paths = ["tests/**"]\n'},
                 "no contract": {"contract": None},
                 "no README": {"readme": False}}
        for name, case in cases.items():
            with self.subTest(case=name):
                index, tests = self.diffs(self.repo(**case))
                self.assertNotIn(README_LINE, index)
                self.assertEqual(index.count(""), 1)
                diffs = index[1:index.index("")]
                self.assertEqual(len(diffs), 2)
                self.assertTrue(all(re.match(r"- 00\d\.diff: .+ \(\d+ lines\)$", line) for line in diffs), diffs)
                self.assertEqual(index[index.index("") + 1:], tests)
                self.assertEqual(tests[1:], ["- tests/test_list.py: 1 deleted lines"])
                shutil.rmtree(self.dir / "repo")
                shutil.rmtree(self.dir / "out")


class Skill(unittest.TestCase):
    def test_the_reviewer_reads_the_readme_on_a_change_of_a_code_path(self):
        """work-item-272, check 6: the item of a stale document of the checklist of `change-review` names `README.md`,
        the line of the list of the diff files, a named thing that is added, removed, or renamed, a part of the
        factory that it lacks, and the severity `medium`; the skill passes the checks of the skills."""
        text = (ROOT / "charter-practices" / "skills" / "change-review" / "SKILL.md").read_text()
        item = next(line for line in text.splitlines() if line.startswith("- A document that the change made stale."))
        for words in ("`README.md`", "the list of the diff files", "A file under a code path changed: read README.md",
                      "adds, removes, or renames a thing that the README names", "a part of the factory that the README lacks",
                      "`medium`"):
            with self.subTest(words=words):
                self.assertIn(words, item)
        test_skills.check_skill(self, "change-review")


class Texts(unittest.TestCase):
    def test_the_version_and_the_documents(self):
        """work-item-272, check 7: both manifests name the same version after 0.5.1; the contract document names the
        line of the README with that version and the About text and the topics in the record of a release; the row
        "Deploy" names them; the decision record has a row of the README and the reviewer of the code.
        small-points-of-iteration-7, check 2: the version is 0.5.2 or later, and the note names 0.5.2."""
        first, second = versions()
        self.assertEqual(first, second)
        self.assertGreaterEqual(tuple(int(part) for part in first.split(".")), (0, 5, 2))
        contract = (ROOT / "docs" / "contract.md").read_text()
        reviewer = one_line(contract.split("\n## The reviewer of the code\n", 1)[1].split("\n## ", 1)[0])
        self.assertIn(README_LINE, reviewer)
        self.assertIn("(version 0.5.2)", reviewer)
        release = one_line(contract.split("\n## The record of a release\n", 1)[1].split("\n## ", 1)[0])
        self.assertIn("About text", release)
        self.assertIn("topics of the repo", release)
        product = (ROOT / "docs" / "product.md").read_text()
        deploy = next(line for line in product.splitlines() if line.startswith("| Deploy |"))
        self.assertIn("About text", deploy)
        self.assertIn("topics of the repo", deploy)
        decisions = (ROOT / "docs" / "decisions.md").read_text()
        self.assertTrue(any("README" in line and "reviewer of the code" in line for line in decisions.splitlines()
                            if line.startswith("| D")))


if __name__ == "__main__":
    unittest.main()
