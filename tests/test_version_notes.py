"""Tests of the version notes: a note `(version X)` in a document names the version that brought the behaviour of its
sentence, and a test that asks a document for a note names the fixed version of its own work item, not the version
that it read from a manifest. Intent: small-points-of-iteration-7.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. The tests read files only.
"""

import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve()
CONTRACT = ROOT / "docs" / "contract.md"
DECISIONS = ROOT / "docs" / "decisions.md"
# A piece of the text of a string that ends with the word "version" and a space, such as "(version " or "the version ".
BEFORE_VERSION = re.compile(r"\bversion $")
# The same word with a place of `format` or of `%` after it, in a plain string.
PLACE_AFTER_VERSION = re.compile(r"\bversion (\{[^{}]*\}|%[sr])")
# Each behaviour of a local run and the one version that brought it; a clause of the contract document that names the
# behaviour names no other version of 0.5.
BEHAVIOURS = (
    ("0.5.5", ("test of the main branch", "turn on the main branch")),
    ("0.5.6", ("numbers of the checks", "each check with its number", "each check with the number")),
    ("0.5.7", ("second try",)),
    ("0.5.8", ("change-request.md",)),
    # The rule of the marks of a conflict is a behaviour of its own, inside the text on the turn on the main branch.
    ("0.5.9", ("alone is no mark",)),
)
NOTE = re.compile(r"\bversion (0\.5\.\d+)")
RECIPE_START = "The record of the build (version 0.5.0)."
RECIPE_TEST = "test_the_recipe_keeps_its_hash_and_the_document_names_the_owner_of_the_clone"


def is_text(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def version_from_a_variable(source: str) -> list[int]:
    """The lines of the source where a string puts a value that the code computes right after the word "version":
    an f-string such as f"(version {core})", a sum such as "(version " + core, and a string with a place for `format`
    or `%`, such as "(version {})" or "(version %s)". A version in the text itself, such as "(version 0.5.5)", is no
    hit."""
    lines = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.JoinedStr):
            for before, after in zip(node.values, node.values[1:]):
                if is_text(before) and isinstance(after, ast.FormattedValue) and BEFORE_VERSION.search(before.value):
                    lines.add(node.lineno)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            if is_text(node.left) and not is_text(node.right) and BEFORE_VERSION.search(node.left.value):
                lines.add(node.lineno)
        elif is_text(node) and PLACE_AFTER_VERSION.search(node.value):
            lines.add(node.lineno)
    return sorted(lines)


def clauses(text: str) -> list[str]:
    """The text on one line, cut at each end of a sentence and at each semicolon."""
    return re.split(r"\.\s+(?=[A-Z`\"])|;\s+", " ".join(text.split()))


def mixed_notes(text: str) -> list[str]:
    """Each clause that names a behaviour of BEHAVIOURS together with another version of 0.5, with the version that
    it should name."""
    found = []
    for clause in clauses(text):
        for version, words in BEHAVIOURS:
            if any(word in clause for word in words):
                others = sorted({note for note in NOTE.findall(clause) if note != version})
                if others:
                    found.append(f"{version} only, not {', '.join(others)}: {clause}")
    return found


def recipe_part(text: str) -> str:
    start = text.index(RECIPE_START)
    return " ".join(text[start:text.index("\n\n", start)].split())


class Tests(unittest.TestCase):
    def test_no_test_asks_a_document_for_the_newest_version(self):
        """small-points-of-iteration-7, check 1."""
        # The pattern finds the old forms and lets the fixed forms pass.
        for sample in ('x = f"(version {core})"', 'x = f"The second try (version {versions[0]})"',
                       'x = f"""text\n(version {version})"""', 'x = "(version " + version + ")"',
                       'x = "(version {})".format(core)', 'x = "(version %s)" % core', 'x = f"the version {first}"'):
            with self.subTest(sample=sample):
                self.assertTrue(version_from_a_variable(sample))
        for sample in ('x = "(version 0.5.5)"', 'x = f"(version 0.5.5) {name}"', 'x = f"version: {old} -> {new}"',
                       "x = f'version = \"{value}\"'", 'x = "version " + "0.5.5"'):
            with self.subTest(sample=sample):
                self.assertEqual(version_from_a_variable(sample), [])
        hits = []
        for path in sorted((ROOT / "tests").rglob("*.py")):
            if path.resolve() == HERE:
                continue
            for line in version_from_a_variable(path.read_text()):
                hits.append(f"{path.relative_to(ROOT)}:{line}")
        self.assertEqual(hits, [], "a test asks a document for a note with a version from a variable")


class Document(unittest.TestCase):
    def test_the_contract_document_names_one_version_for_one_behaviour(self):
        """small-points-of-iteration-7, check 3."""
        contract = CONTRACT.read_text()
        self.assertEqual(mixed_notes(contract), [])
        for version, words in BEHAVIOURS:
            with self.subTest(version=version):
                self.assertTrue(any(any(word in clause for word in words) and version in NOTE.findall(clause)
                                    for clause in clauses(contract)), f"no note of {version} at {words[0]}")
        # The finder sees a mixed note.
        self.assertTrue(mixed_notes("The numbers of the checks (version 0.5.7) are also the ones of the second try."))
        recipe = recipe_part(contract)
        versions = [tuple(int(part) for part in found) for found in re.findall(r"\b(\d+)\.(\d+)\.(\d+)\b", recipe)]
        self.assertTrue(versions)
        self.assertLessEqual(max(versions), (0, 5, 0), recipe)
        self.assertIn("No version after 0.5.0 changes a file of the recipe", recipe)
        self.assertIn(f"`{RECIPE_TEST}`", recipe)
        self.assertIn("`tests/test_setup_of_a_sandbox_run.py`", recipe)
        self.assertIn("`RECIPE_SHA256`", recipe)
        test = (ROOT / "tests" / "test_setup_of_a_sandbox_run.py").read_text()
        self.assertIn(f"def {RECIPE_TEST}(self):", test)
        self.assertIn("RECIPE_SHA256", test)

    def test_the_decisions_hold_the_row_on_the_version_notes(self):
        """small-points-of-iteration-7, check 3."""
        rows = [row for row in DECISIONS.read_text().splitlines()
                if re.match(r"\| G\d+ \|", row) and "`(version X)`" in row]
        self.assertEqual(len(rows), 1)
        for part in ("names the version that brought the behaviour", "one behaviour has one version",
                     "the fixed version of its own work item", "that version or a later one", "newest version",
                     "severity high", "| 2026-12-16 |"):
            self.assertIn(part, rows[0])


if __name__ == "__main__":
    unittest.main()
