# Plan: the full test suite runs on several processor cores, and no test repeats the work of another test (#271)

Intent: `intents/faster-test-suite.md`, checks 1 to 8. Checks 9 and 10 are manual; the author of the change request
does them after the push and on the computer of the leader.

## Steps

1. `tests/suite.py`, the runner, standard library only:
   - `files(folder)`: the files `test_*.py` of the folder, sorted. `LINKED`, the names of the modules that get a
     link, imported by the test of the link, so the list has one place.
   - The form of a child process: `python3 tests/suite.py --one FILE`. It loads the tests of the one file with the
     loader of `unittest` from the folder of the file, as `discover` does, runs them with the text runner of
     `unittest`, and prints one last line of JSON on the standard output: the number of tests that the file holds,
     the number that ran, the failures, the errors, and the skipped.
   - `environment(module, folder)`: the environment of a child process. A new temporary folder by its real path in
     `TMPDIR`; for a module of `LINKED`, a second new folder that holds a link `tmp` to the first, and `TMPDIR` names
     the link.
   - The run: a pool of threads of `--jobs` threads; each thread starts one child process, keeps its output, reads
     its last line, and removes the temporary folders of the file. The large files start first. A file with no line
     of JSON, with an exit code that is not 0, or with fewer tests run than it holds, is a failed file.
   - The output: one line for each file when it ends; then, for each failed file, its full output; then the last
     line. `--count` prints the number of tests of each file and their sum and runs nothing.
2. `tests/test_small_points_of_the_local_run.py`: `LINKED_MODULES` comes from the runner. The test of the link keeps
   its name and asks `environment` for each module of the list: `TMPDIR` is a link to a folder. It starts no child
   process.
3. `tests/test_product.py`: the test of the contract keeps its name. It reads `checks.product` of the contract and
   finds each name of a step in the text of `tests/product.py`. It starts no child process.
4. `charter.toml`: `checks.quality = ["python3 tests/suite.py"]`.
   `tests/product.py`: the work folder of the product test is a real path.
5. `README.md`, the part "Checks": one sentence that names the runner and its option `--jobs`.
6. The tests of today that fail when they run at the same time as another file, if a run of the runner shows one:
   the test gets what it shares for itself. Each such change is named in the change request.

## Files

`tests/suite.py`, `tests/test_suite_runner.py`, `tests/test_small_points_of_the_local_run.py`,
`tests/test_product.py`, `tests/product.py`, `charter.toml`, `README.md`, `intents/faster-test-suite.md`,
`plans/faster-test-suite.md`,
and a test of today that the step 6 names.

## Tests

`tests/test_suite_runner.py`, a new file. Each test writes a small folder of test files into a temporary folder and
starts the runner on it with `--jobs` and the names of the files; no test runs the suite of this repo.

- `Parallel`, check 1: two files that each write a file at the start and wait, with a time limit, for the file of
  the other one. Both pass with `--jobs 2`; with `--jobs 1` the first one fails at its time limit. A third file is
  not run when the arguments name only two.
- `Result`, check 2: a file that passes, a file with one failed test, a file with one skipped test. The lines, the
  output of the failed file, the last line, and the exit code.
- `Lost`, check 3: a file with a syntax error; a file whose second test ends the process with `os._exit(0)`. Both are
  failed files. `--count` on `tests/` of this repo gives the number of `unittest.TestLoader().discover`.
- `Temporary`, checks 4 and 5: each test file writes its `TMPDIR` and whether it is a link into a file that the test
  reads. Two files have two folders; a folder is a real path; after the run none exists. A file with the name of a
  module of `LINKED` gets a link.
- `Once`, check 6: the text of the two test functions, read with `inspect`, holds no call of `subprocess`.
- `Texts`, check 7: `checks.quality` of the contract is the runner, and the part "Checks" of the README names the
  runner and `--jobs N`.
- `Parallel` also runs the two files with no `--jobs`; `Lost` also gives the function of the reason numbers with
  fewer tests run than loaded.
