"""Tests of the runner of the test suite (faster-test-suite): the files that run at the same time, the result, the
tests that are not lost, the temporary folder of each file, and the two tests that start no second run. Each test
writes small test files into a temporary folder and starts the runner on them as a child process. No test runs the
suite of this repo; the one test of the count only loads it. Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring.
"""

import inspect
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
import suite  # noqa: E402
import test_product  # noqa: E402
import test_small_points_of_the_local_run as small  # noqa: E402

# A file that writes its marker at its start and waits, with a time limit, for the marker of the other file.
MEETING = """
import time, unittest
from pathlib import Path

class Meet(unittest.TestCase):
    def test_meet(self):
        Path({mine!r}).write_text("here")
        end = time.monotonic() + 4
        while time.monotonic() < end and not Path({other!r}).exists():
            time.sleep(0.05)
        self.assertTrue(Path({other!r}).exists(), "the other file did not start")
"""
PASSING = "import unittest\n\nclass Fine(unittest.TestCase):\n    def test_fine(self):\n        pass\n"


class Folder(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def write(self, name: str, text: str) -> Path:
        path = self.folder / name
        path.write_text(textwrap.dedent(text) if text.startswith("\n") else text)
        return path

    def run_suite(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(TESTS / "suite.py"), "--folder", str(self.folder), *args],
                              capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL, timeout=120)


class Parallel(Folder):
    def meeting(self) -> None:
        self.write("test_a.py", MEETING.format(mine=str(self.folder / "a.mark"), other=str(self.folder / "b.mark")))
        self.write("test_b.py", MEETING.format(mine=str(self.folder / "b.mark"), other=str(self.folder / "a.mark")))

    def test_two_files_run_at_the_same_time(self):
        """faster-test-suite, check 1: with two jobs both files pass, with one job they do not both pass."""
        self.meeting()
        two = self.run_suite("--jobs", "2", "test_a.py", "test_b.py")
        self.assertEqual(two.returncode, 0, two.stdout + two.stderr)
        for marker in ("a.mark", "b.mark"):
            (self.folder / marker).unlink()
        one = self.run_suite("--jobs", "1", "test_a.py", "test_b.py")
        self.assertEqual(one.returncode, 1, one.stdout + one.stderr)
        self.assertIn("FAIL  test_", one.stdout)

    @unittest.skipUnless((os.cpu_count() or 1) >= 2, "this computer has one processor core")
    def test_without_the_option_the_runner_takes_the_cores_of_the_computer(self):
        """faster-test-suite, check 1: with no `--jobs`, the two files that wait for each other both pass."""
        self.meeting()
        done = self.run_suite("test_a.py", "test_b.py")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_the_runner_runs_only_the_files_of_its_arguments(self):
        """faster-test-suite, check 1: with names of files, only those files run."""
        for name in ("test_a.py", "test_b.py", "test_c.py"):
            self.write(name, PASSING)
        done = self.run_suite("test_a.py", str(self.folder / "test_b.py"))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("test_a.py", done.stdout)
        self.assertIn("test_b.py", done.stdout)
        self.assertNotIn("test_c.py", done.stdout)
        self.assertRegex(done.stdout.splitlines()[-1], r"^Ran 2 tests in 2 files: ")
        everything = self.run_suite()
        self.assertIn("Ran 3 tests in 3 files", everything.stdout)


class Result(Folder):
    def test_a_failed_file_shows_its_output_and_the_last_line_counts(self):
        """faster-test-suite, check 2: one line for each file, the output of the failed file, one last line."""
        self.write("test_fine.py", PASSING)
        self.write("test_broken.py", "import unittest\n\nclass Broken(unittest.TestCase):\n"
                                     "    def test_the_broken_one(self):\n        self.assertEqual(1, 2)\n")
        self.write("test_skipped.py", "import unittest\n\nclass Skip(unittest.TestCase):\n"
                                      "    @unittest.skip('no reason')\n    def test_skipped(self):\n        pass\n")
        done = self.run_suite("--jobs", "2")
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        lines = done.stdout.splitlines()
        for state, name in (("ok", "test_fine.py"), ("FAIL", "test_broken.py"), ("ok", "test_skipped.py")):
            self.assertEqual(len([line for line in lines if line.startswith(f"{state} ") and name in line]), 1,
                             done.stdout)
        self.assertIn("test_the_broken_one", done.stdout)
        self.assertIn("AssertionError", done.stdout)
        self.assertRegex(lines[-1], r"^Ran 3 tests in 3 files: 1 failed, 1 skipped, [\d.]+ s$")

    def test_files_that_pass_give_exit_code_0(self):
        """faster-test-suite, check 2: with only files that pass, the exit code is 0."""
        self.write("test_one.py", PASSING)
        self.write("test_two.py", PASSING)
        done = self.run_suite("--jobs", "2")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertRegex(done.stdout.splitlines()[-1], r"^Ran 2 tests in 2 files: 0 failed, 0 skipped, [\d.]+ s$")


class Lost(Folder):
    def test_a_file_that_ends_early_or_does_not_import_is_a_failed_file(self):
        """faster-test-suite, check 3: a file that does not import and a file that ends in its tests fail."""
        self.write("test_syntax.py", "def broken(:\n")
        self.write("test_early.py", "import os, unittest\n\nclass Early(unittest.TestCase):\n"
                                    "    def test_first(self):\n        pass\n\n"
                                    "    def test_second(self):\n        os._exit(0)\n")
        done = self.run_suite("--jobs", "2")
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        for name in ("test_syntax.py", "test_early.py"):
            self.assertRegex(done.stdout, rf"(?m)^FAIL  {name}")
        self.assertIn(suite.NO_RESULT, done.stdout)
        self.assertNotRegex(done.stdout.splitlines()[-1], r": 0 failed")

    def test_fewer_tests_run_than_the_file_holds_is_a_failed_file(self):
        """faster-test-suite, check 3: fewer tests run than loaded give a failed file, also with exit code 0."""
        numbers = {"loaded": 3, "ran": 2, "failures": 0, "errors": 0, "skipped": 0}
        self.assertEqual(suite.why_failed(numbers, 0), suite.EARLY.format(loaded=3, ran=2))
        self.assertEqual(suite.why_failed({**numbers, "ran": 3}, 0), "")
        self.assertEqual(suite.why_failed({**numbers, "ran": 3}, 1), suite.EXIT_CODE.format(code=1))
        self.assertEqual(suite.why_failed(None, 0), suite.NO_RESULT)
        self.assertEqual(suite.why_failed({**numbers, "ran": 0}, 0, count_only=True), "", "a count runs nothing")

    def test_the_runner_finds_each_test_that_discover_finds(self):
        """faster-test-suite, check 3: the count of the runner in `tests/` is the count of the loader."""
        import unittest as loader
        expected = loader.TestLoader().discover(start_dir=str(TESTS)).countTestCases()
        done = subprocess.run([sys.executable, str(TESTS / "suite.py"), "--count"], capture_output=True, text=True,
                              check=False, stdin=subprocess.DEVNULL, timeout=300)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(done.stdout.strip().splitlines()[-1].split()[:2], ["Found", str(expected)], done.stdout[-500:])


class Temporary(Folder):
    PROBE = ("import os, unittest\nfrom pathlib import Path\n\nclass Probe(unittest.TestCase):\n"
             "    def test_probe(self):\n"
             "        tmp = os.environ['TMPDIR']\n"
             "        Path({out!r}).write_text(__import__('json').dumps(\n"
             "            {{'tmp': tmp, 'link': os.path.islink(tmp), 'real': os.path.realpath(tmp) == tmp,\n"
             "              'listing': sorted(os.listdir(tmp))}}))\n")

    def probe(self, name: str) -> dict:
        out = self.folder / (name + ".json")
        self.write(name + ".py", self.PROBE.format(out=str(out)))
        return {"out": out}

    def test_each_file_gets_a_temporary_folder_of_its_own(self):
        """faster-test-suite, check 4: two files, two real folders, and none is left after the run."""
        first, second = self.probe("test_first"), self.probe("test_second")
        done = self.run_suite("--jobs", "2")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        seen = [json.loads(item["out"].read_text()) for item in (first, second)]
        self.assertNotEqual(seen[0]["tmp"], seen[1]["tmp"])
        for found in seen:
            self.assertTrue(found["real"], found)
            self.assertFalse(found["link"], found)
            self.assertFalse(Path(found["tmp"]).exists(), found)

    def test_a_module_of_the_list_gets_a_link(self):
        """faster-test-suite, check 5: a module of the list gets a link to a folder, another module gets no link."""
        module = suite.LINKED[0]
        linked, other = self.probe(module), self.probe("test_not_in_the_list")
        done = self.run_suite("--jobs", "2")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertTrue(json.loads(linked["out"].read_text())["link"])
        self.assertFalse(json.loads(other["out"].read_text())["link"])
        for name in suite.LINKED:
            self.assertTrue((TESTS / f"{name}.py").is_file(), name)
        self.assertEqual(small.LINKED_MODULES, suite.LINKED)
        env, made = suite.environment(module)
        try:
            self.assertTrue(os.path.islink(env["TMPDIR"]))
            self.assertTrue(os.path.isdir(env["TMPDIR"]))
        finally:
            for folder in made:
                shutil.rmtree(folder, ignore_errors=True)


class Git(Folder):
    GIT_PROBE = ("import json, subprocess, unittest\nfrom pathlib import Path\n\nclass Probe(unittest.TestCase):\n"
                 "    def test_probe(self):\n"
                 "        subprocess.run(['git', 'init', '-q', {repo!r}], check=True)\n"
                 "        found = {{key: subprocess.run(['git', '-C', {repo!r}, 'config', '--get', key],\n"
                 "                                     capture_output=True, text=True).stdout.strip()\n"
                 "                 for key in {keys!r}}}\n"
                 "        Path({out!r}).write_text(json.dumps(found))\n")

    @unittest.skipUnless(shutil.which("git"), "git is not on this computer")
    def test_git_starts_no_cleanup_in_the_background_in_a_child_process(self):
        """tests-start-no-background-cleanup-of-git, check 1: a real git in a child process of the runner reads the two
        settings from its environment, also when the environment of the runner holds a setting of its own."""
        out, repo = self.folder / "git.json", self.folder / "repo"
        keys = [key for key, _ in suite.GIT_SETTINGS] + ["user.name"]
        self.write("test_git.py", self.GIT_PROBE.format(repo=str(repo), keys=keys, out=str(out)))
        env = {**os.environ, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "user.name", "GIT_CONFIG_VALUE_0": "probe"}
        done = subprocess.run([sys.executable, str(TESTS / "suite.py"), "--folder", str(self.folder)], env=env,
                              capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL, timeout=120)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(json.loads(out.read_text()), {**dict(suite.GIT_SETTINGS), "user.name": "probe"})

    def test_the_settings_come_after_the_settings_of_the_environment(self):
        """tests-start-no-background-cleanup-of-git, check 1: the variables continue the count of the environment."""
        self.assertEqual(suite.git_settings({}), {
            "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "maintenance.auto", "GIT_CONFIG_VALUE_0": "false",
            "GIT_CONFIG_KEY_1": "gc.auto", "GIT_CONFIG_VALUE_1": "0"})
        self.assertEqual(suite.git_settings({"GIT_CONFIG_COUNT": "3"})["GIT_CONFIG_COUNT"], "5")
        self.assertIn("GIT_CONFIG_KEY_4", suite.git_settings({"GIT_CONFIG_COUNT": "3"}))
        for no_count in ("-1", "many"):
            self.assertEqual(suite.git_settings({"GIT_CONFIG_COUNT": no_count})["GIT_CONFIG_COUNT"], "2", no_count)
        env, made = suite.environment("test_any")
        try:
            self.assertEqual(env["GIT_CONFIG_KEY_" + str(int(env["GIT_CONFIG_COUNT"]) - 1)], "gc.auto")
        finally:
            for folder in made:
                shutil.rmtree(folder, ignore_errors=True)


class Texts(unittest.TestCase):
    def test_the_contract_and_the_readme_name_the_runner(self):
        """faster-test-suite, check 7: the quality check of the contract is the runner, and the README names it."""
        import tomllib
        root = TESTS.parent
        checks = tomllib.loads((root / "charter.toml").read_text())["checks"]
        self.assertEqual(checks["quality"], ["python3 tests/suite.py"])
        readme = (root / "README.md").read_text()
        part = readme.split("## Checks", 1)[1].split("\n## ", 1)[0]
        self.assertIn("`python3 tests/suite.py`", part)
        self.assertIn("`--jobs N`", part)


class Once(unittest.TestCase):
    def test_the_two_tests_start_no_run_of_other_tests(self):
        """faster-test-suite, check 6: the text of each of the two tests holds no call of `subprocess`."""
        for function in (small.Paths.test_the_tests_of_the_local_run_pass_when_the_temporary_folder_is_a_link,
                         test_product.OwnProduct.test_the_contract_of_this_repo_names_its_product_test):
            self.assertNotIn("subprocess", inspect.getsource(function), function.__name__)


if __name__ == "__main__":
    unittest.main()
