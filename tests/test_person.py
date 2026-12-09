"""Tests of the folder of a person: the contract of a person beside a repo that Charter does not control, and the
root of the code apart from the folder of the contract. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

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
import charter_check as cc  # noqa: E402

GIT_USER = ["-c", "user.name=test", "-c", "user.email=test@example.invalid"]
RULES = "RULES.md"
MARK = "only-in-the-clone.txt"
# A command that passes only in the clone: the file MARK is there, and not in the folder of the person.
QUALITY = f"test -f {MARK}"
PRODUCT = f"test -f {RULES}"


def command(name: str, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([str(BIN / name), *args], cwd=cwd, capture_output=True, text=True, check=False,
                          stdin=subprocess.DEVNULL)


class Temp(unittest.TestCase):
    """A temporary git clone with one commit, and the place of a folder of a person beside it."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.clone = self.dir / "clone"
        self.clone.mkdir()
        (self.clone / RULES).write_text("# The rules of the repo\n")
        (self.clone / MARK).write_text("here\n")
        subprocess.run(["git", "init", "-q", str(self.clone)], check=True)
        subprocess.run(["git", "-C", str(self.clone), "add", "."], check=True)
        subprocess.run(["git", *GIT_USER, "-C", str(self.clone), "commit", "-q", "-m", "one"], check=True)
        self.folder = self.dir / "person"

    def person(self, *extra: str, folder: Path | None = None, repo: str = "app") -> subprocess.CompletedProcess:
        return command("charter-person", "--folder", str(folder or self.folder), "--target", str(self.clone),
                       "--repo", repo, "--branch", "trunk", "--person", "bob", "--quality", QUALITY,
                       "--instructions", RULES, *extra)

    def status(self) -> str:
        return subprocess.run(["git", "-C", str(self.clone), "status", "--porcelain", "--ignored"],
                              capture_output=True, text=True, check=True).stdout

    def index(self) -> str:
        return subprocess.run(["git", "-C", str(self.clone), "ls-files", "--stage"],
                              capture_output=True, text=True, check=True).stdout


class Setup(Temp):
    def test_writes_the_folder_of_a_person_and_no_file_into_the_repo(self):
        """person-folder, check 1."""
        index = self.index()
        result = self.person()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        contract = tomllib.loads((self.folder / "charter.toml").read_text())
        self.assertEqual(contract["repo"], {"name": "app", "main_branch": "trunk"})
        self.assertEqual(contract["person"], {"name": "bob"})
        self.assertEqual(contract["checks"]["quality"], [QUALITY])
        self.assertEqual(contract["instructions"]["read"], [RULES])
        self.assertNotIn("source", contract)
        self.assertTrue((self.folder / "records").is_dir())
        self.assertEqual(list((self.folder / "records").iterdir()), [])
        self.assertEqual(self.status(), "")
        self.assertEqual(self.index(), index)

    def test_refuses_a_folder_inside_the_work_tree(self):
        """person-folder, check 2."""
        before = sorted(p.relative_to(self.clone) for p in self.clone.rglob("*"))
        for folder in (self.clone, self.clone / "charter", self.clone / "deep" / "er"):
            with self.subTest(folder=folder):
                result = self.person(folder=folder)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("inside the work tree", result.stdout)
                self.assertEqual(sorted(p.relative_to(self.clone) for p in self.clone.rglob("*")), before)
                self.assertEqual(self.status(), "")

    def test_refuses_a_folder_inside_a_clone_with_no_git(self):
        """person-folder, check 2: with no git work tree, the clone itself is the work tree."""
        shutil.rmtree(self.clone / ".git")
        result = self.person(folder=self.clone / "person")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertFalse((self.clone / "person").exists())

    def test_a_clone_or_a_folder_that_is_no_folder_cannot_run(self):
        """person-folder: a clone that is not a folder, or a folder of the person that is a file, exits with code 2."""
        result = command("charter-person", "--folder", str(self.folder), "--target", str(self.dir / "absent"),
                         "--repo", "app", "--person", "bob", "--quality", QUALITY)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("the clone is not a folder", result.stdout + result.stderr)
        self.assertFalse(self.folder.exists())
        self.folder.write_text("a file\n")
        result = self.person()
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("the folder of the person is not a folder", result.stdout + result.stderr)
        self.assertEqual(self.folder.read_text(), "a file\n")
        self.assertEqual(self.status(), "")

    def test_one_folder_serves_one_repo(self):
        """person-folder, check 3."""
        self.assertEqual(self.person(repo="other").returncode, 0)
        contract = (self.folder / "charter.toml").read_text()
        result = self.person(repo="app")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("another repo: other", result.stdout)
        self.assertEqual((self.folder / "charter.toml").read_text(), contract)
        again = self.person("--quality", "something else", repo="other")
        self.assertEqual(again.returncode, 0, again.stdout)
        self.assertIn("set up already", again.stdout)
        self.assertNotIn("written:", again.stdout)
        self.assertEqual((self.folder / "charter.toml").read_text(), contract)

    def test_a_missing_value_is_named(self):
        """person-folder, check 4."""
        full = {"--folder": str(self.folder), "--repo": "app", "--person": "bob", "--quality": QUALITY}
        for flag in full:
            with self.subTest(flag=flag):
                args = [part for name, value in full.items() if name != flag for part in (name, value)]
                result = command("charter-person", "--target", str(self.clone), *args)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn(f"no value for {flag}", result.stdout)
                self.assertFalse(self.folder.exists())
                self.assertEqual(self.status(), "")

    def test_an_instruction_file_outside_the_clone_is_refused(self):
        """person-folder: an instruction file is a path relative to the clone."""
        for name in ("../elsewhere.md", "/etc/rules.md"):
            with self.subTest(name=name):
                result = self.person("--instructions", name)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertFalse(self.folder.exists())


class Contract(Temp):
    def test_the_contract_of_a_person_has_no_source(self):
        """person-folder, check 5."""
        self.assertEqual(self.person().returncode, 0)
        contract = self.folder / "charter.toml"
        valid = command("charter-check", "validate", str(contract))
        self.assertEqual(valid.returncode, 0, valid.stdout)
        check = command("charter-check", "check", str(contract))
        self.assertEqual(check.returncode, 0, check.stdout)
        self.assertIn("no source", check.stdout)
        e = cc.effective_contract(contract, cc.DEFAULT_SCHEMA, None, self.dir / "no-cache")
        self.assertEqual(e.failures, [])
        self.assertEqual(e.values["checks.quality"], [QUALITY])
        self.assertEqual(e.repo_name, "app")

        both = self.dir / "both.toml"
        both.write_text(contract.read_text() + '\n[source]\naddress = "https://example.com/org/rules"\n'
                        'file = "organization.toml"\nversion = "v1"\n')
        refused = command("charter-check", "validate", str(both))
        self.assertEqual(refused.returncode, 1, refused.stdout)
        self.assertIn("the contract of a person has no [source]", refused.stdout)
        self.assertEqual(command("charter-check", "check", str(both)).returncode, 1)

        source = command("charter-check", "source", str(contract))
        self.assertEqual(source.returncode, 1, source.stdout + source.stderr)
        self.assertIn("has no [source]", source.stdout)
        self.assertNotIn("Traceback", source.stdout + source.stderr)

    def test_a_contract_with_no_person_still_needs_a_source(self):
        """person-folder: a repo contract with neither [person] nor [source] is refused, as before."""
        plain = self.dir / "plain.toml"
        plain.write_text('schema = 1\n\n[repo]\nname = "app"\n')
        result = command("charter-check", "validate", str(plain))
        self.assertEqual(result.returncode, 1)
        self.assertIn("[source] is missing", result.stdout)


class Root(Temp):
    def setUp(self):
        super().setUp()
        self.assertEqual(self.person().returncode, 0)
        self.contract = self.folder / "charter.toml"

    def test_the_quality_gate_runs_in_the_root_of_the_code(self):
        """person-folder, check 6."""
        rooted = command("charter-gate", "quality", "--contract", str(self.contract), "--root", str(self.clone))
        self.assertEqual(rooted.returncode, 0, rooted.stdout + rooted.stderr)
        plain = command("charter-gate", "quality", "--contract", str(self.contract))
        self.assertEqual(plain.returncode, 1, plain.stdout + plain.stderr)
        only = command("charter-gate", "quality", "--contract", str(self.contract), "--root", str(self.clone),
                       "--repo-only")
        self.assertEqual(only.returncode, 0, only.stdout + only.stderr)

    def test_the_contract_checks_read_the_files_under_the_root(self):
        """person-folder, check 7."""
        rooted = command("charter-check", "all", str(self.contract), "--root", str(self.clone))
        self.assertEqual(rooted.returncode, 0, rooted.stdout)
        plain = command("charter-check", "all", str(self.contract))
        self.assertEqual(plain.returncode, 1, plain.stdout)
        self.assertIn(f"{RULES}: an instruction file of instructions.read is missing", plain.stdout)
        (self.clone / RULES).unlink()
        missing = command("charter-check", "all", str(self.contract), "--root", str(self.clone))
        self.assertEqual(missing.returncode, 1, missing.stdout)
        self.assertIn(RULES, missing.stdout)
        (self.dir / "outside.md").write_text("# Outside the clone\n")
        written = self.contract.read_text()
        for name in ("../outside.md", str(self.dir / "outside.md")):
            with self.subTest(name=name):
                self.contract.write_text(written.replace(f'"{RULES}"', f'"{name}"'))
                outside = command("charter-check", "all", str(self.contract), "--root", str(self.clone))
                self.assertEqual(outside.returncode, 1, outside.stdout)
                self.assertIn(f"{name}: an instruction file of instructions.read is not a path under the root",
                              outside.stdout)
        self.contract.write_text(written)

        text = self.contract.read_text().replace("[checks]", '[boundary]\nno_write = [".github/**"]\nno_read = [".env"]\n\n[checks]')
        self.contract.write_text(text)
        boundary = command("charter-check", "boundary", str(self.contract), "--root", str(self.clone))
        self.assertEqual(boundary.returncode, 0, boundary.stdout)
        settings = json.loads(boundary.stdout)
        clone = self.clone.resolve().as_posix()
        self.assertIn(f"Edit(/{clone}/.github/**)", settings["permissions"]["deny"])
        self.assertIn(f"{clone}/.github/**", settings["sandbox"]["filesystem"]["denyWrite"])
        self.assertIn(f"Read(/{clone}/.env)", settings["permissions"]["deny"])
        self.assertIn(f"{clone}/.env", settings["sandbox"]["filesystem"]["denyRead"])
        folder = command("charter-check", "boundary", str(self.contract))
        self.assertIn(f"{self.folder.resolve().as_posix()}/.github/**",
                      json.loads(folder.stdout)["sandbox"]["filesystem"]["denyWrite"])

    def test_the_product_gate_runs_in_the_root_of_the_code(self):
        """person-folder, check 8."""
        self.contract.write_text(self.contract.read_text() + f'product = ["{PRODUCT}"]\n')
        rooted = command("charter-gate", "product", "--contract", str(self.contract), "--root", str(self.clone))
        self.assertEqual(rooted.returncode, 0, rooted.stdout + rooted.stderr)
        plain = command("charter-gate", "product", "--contract", str(self.contract))
        self.assertEqual(plain.returncode, 1, plain.stdout + plain.stderr)


class Texts(unittest.TestCase):
    def test_the_command_the_version_and_the_product_document(self):
        """person-folder, check 9."""
        path = BIN / "charter-person"
        self.assertTrue(path.is_file())
        self.assertTrue(path.stat().st_mode & 0o111, "charter-person is not executable")
        self.assertIn("scripts/charter_person.py", path.read_text())
        core = json.loads((ROOT / "charter" / ".claude-plugin" / "plugin.json").read_text())["version"]
        practices = json.loads((ROOT / "charter-practices" / ".claude-plugin" / "plugin.json").read_text())["version"]
        self.assertEqual(core, practices)
        self.assertGreater(tuple(int(part) for part in core.split(".")), (0, 3, 61))
        product = (ROOT / "docs" / "product.md").read_text()
        self.assertIn("`charter-person`", product)
        self.assertRegex(product, re.compile(r"level of a person", re.I))


if __name__ == "__main__":
    unittest.main()
