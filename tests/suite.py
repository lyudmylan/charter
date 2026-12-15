"""The runner of the test suite of this repo (faster-test-suite): it runs each file `test_*.py` of the folder `tests/`
in a child process of its own, several at a time, and gives each child a new temporary folder and an environment in
which git starts no cleanup in the background.

Run: python3 tests/suite.py [--jobs N] [--count] [--folder DIR] [FILE ...]
Without FILE, the runner takes each file `test_*.py` of its own folder. A FILE is a name in the folder, or a path.
Python 3.11 or later, standard library only. The form `--one FILE` is the child process of one file.
"""

import argparse
import collections.abc
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The modules that get a `TMPDIR` that is a link to their temporary folder, as on macOS: the modules of the local run
# and of the folder of a person.
LINKED = ("test_local_run", "test_local_review", "test_local_answer", "test_local_verdict", "test_local_queue",
          "test_local_headings", "test_container", "test_person", "test_person_points_stop_the_factory",
          "test_private_material_before_publish")
# The settings of git for each child process, by the variables `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_<n>`, and
# `GIT_CONFIG_VALUE_<n>`: git starts no cleanup in the background after a command. Such a cleanup removes its lock file
# from the folder `.git` while a test copies that folder, and the copy fails.
GIT_SETTINGS = (("maintenance.auto", "false"), ("gc.auto", "0"))
KEYS = ("loaded", "ran", "failures", "errors", "skipped")
NO_RESULT = "the process of the file printed no last line of JSON with the numbers of its tests"
EARLY = "the file holds {loaded} tests and {ran} ran"
EXIT_CODE = "the process of the file ended with the exit code {code}"


def files(folder: Path) -> list[Path]:
    """Each file `test_*.py` of the folder, sorted."""
    return sorted(Path(folder).glob("test_*.py"))


def environment(module: str, base: Path | None = None) -> tuple[dict[str, str], list[Path]]:
    """The environment of the child process of a module, and the new folders to remove after it. `TMPDIR` is a new
    folder by its real path; for a module of `LINKED`, it is a link to that folder, inside a second new folder."""
    real = Path(tempfile.mkdtemp(prefix="suite-", dir=base)).resolve()
    made = [real]
    tmpdir = real
    if module in LINKED:
        holder = Path(tempfile.mkdtemp(prefix="suite-link-", dir=base)).resolve()
        made.append(holder)
        tmpdir = holder / "tmp"
        tmpdir.symlink_to(real, target_is_directory=True)
    return {**os.environ, "TMPDIR": str(tmpdir), **git_settings(os.environ)}, made


def git_settings(env: collections.abc.Mapping[str, str]) -> dict[str, str]:
    """The variables that give git the settings of `GIT_SETTINGS`, after the settings that the environment holds."""
    try:
        first = max(0, int(env.get("GIT_CONFIG_COUNT", "0")))
    except ValueError:
        first = 0
    found = {"GIT_CONFIG_COUNT": str(first + len(GIT_SETTINGS))}
    for number, (key, value) in enumerate(GIT_SETTINGS, start=first):
        found[f"GIT_CONFIG_KEY_{number}"] = key
        found[f"GIT_CONFIG_VALUE_{number}"] = value
    return found


def child(path: Path, count_only: bool) -> int:
    """The child process of one file: load its tests as `discover` does, run them, print the numbers."""
    folder = path.resolve().parent
    os.chdir(folder.parent)
    sys.path.insert(0, str(folder))
    suite = unittest.TestLoader().discover(start_dir=str(folder), pattern=path.name)
    numbers = dict.fromkeys(KEYS, 0)
    numbers["loaded"] = suite.countTestCases()
    ok = True
    if not count_only:
        result = unittest.TextTestRunner(stream=sys.stderr, verbosity=1).run(suite)
        numbers.update(ran=result.testsRun, failures=len(result.failures), errors=len(result.errors),
                       skipped=len(result.skipped))
        ok = result.wasSuccessful()
    sys.stderr.flush()
    print(json.dumps(numbers), flush=True)
    return 0 if ok else 1


def numbers_of(output: str) -> dict | None:
    lines = output.strip().splitlines()
    try:
        found = json.loads(lines[-1])
    except (IndexError, ValueError):
        return None
    return found if isinstance(found, dict) and all(isinstance(found.get(key), int) for key in KEYS) else None


def why_failed(found: dict | None, code: int, count_only: bool = False) -> str:
    """The reason that a file is a failed file, or no text: no numbers, fewer tests run than the file holds, or an
    exit code of its process that is not 0."""
    if found is None:
        return NO_RESULT
    if not count_only and found["ran"] < found["loaded"]:
        return EARLY.format(**found)
    return EXIT_CODE.format(code=code) if code != 0 else ""


def run_one(path: Path, count_only: bool, base: Path) -> dict:
    """Run the child process of one file. Remove its temporary folders after, also when the file failed."""
    env, made = environment(path.stem, base)
    command = [sys.executable, str(Path(__file__).resolve()), "--one", str(path)] + (["--count"] if count_only else [])
    started = time.monotonic()
    try:
        done = subprocess.run(command, env=env, capture_output=True, text=True, check=False, stdin=subprocess.DEVNULL)
    finally:
        for folder in made:
            shutil.rmtree(folder, ignore_errors=True)
    found = numbers_of(done.stdout)
    return {"path": path, "numbers": found, "why": why_failed(found, done.returncode, count_only),
            "seconds": time.monotonic() - started, "output": done.stdout + done.stderr}


def failed_count(result: dict) -> int:
    """The failed tests of a file; a failed file with no failed test of its own counts as one."""
    found = result["numbers"]
    own = found["failures"] + found["errors"] if found else 0
    return own if own else (1 if result["why"] else 0)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the test files of a folder in child processes, in parallel.")
    parser.add_argument("names", nargs="*", metavar="FILE", help="run only these files")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1, help="the number of files at a time")
    parser.add_argument("--count", action="store_true", help="count the tests of each file; run nothing")
    parser.add_argument("--folder", type=Path, default=HERE, help="the folder of the names of files")
    parser.add_argument("--one", type=Path, help="the child process of one file")
    args = parser.parse_args(argv)
    if args.one:
        return child(args.one, args.count)
    if args.jobs < 1:
        parser.error("--jobs is 1 or more")
    paths = [Path(name) if Path(name).parent != Path(".") else args.folder / name for name in args.names]
    paths = paths or files(args.folder)
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        parser.error("no such file: " + ", ".join(missing))
    paths = [path.resolve() for path in sorted(paths, key=lambda path: path.stat().st_size, reverse=True)]
    base = Path(tempfile.mkdtemp(prefix="suite-run-")).resolve()
    started = time.monotonic()
    results = []
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            for result in (f.result() for f in concurrent.futures.as_completed(
                    [pool.submit(run_one, path, args.count, base) for path in paths])):
                results.append(result)
                found = result["numbers"]
                tests = found["loaded"] if found else 0
                state = "FAIL" if result["why"] else "ok"
                print(f"{state:<5} {result['path'].name}  {tests} tests  {result['seconds']:.1f} s", flush=True)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    seconds = time.monotonic() - started
    bad = [result for result in results if result["why"]]
    for result in sorted(bad, key=lambda result: result["path"].name):
        print(f"\n===== {result['path'].name}: {result['why']} =====")
        print(result["output"].rstrip())
    if args.count:
        print(f"Found {sum(r['numbers']['loaded'] for r in results if r['numbers'])} tests in {len(results)} files")
        return 1 if bad else 0
    ran = sum(r["numbers"]["ran"] for r in results if r["numbers"])
    skipped = sum(r["numbers"]["skipped"] for r in results if r["numbers"])
    failed = sum(failed_count(result) for result in results)
    print(f"Ran {ran} tests in {len(results)} files: {failed} failed, {skipped} skipped, {seconds:.1f} s")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
