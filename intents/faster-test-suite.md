# Intent: the full test suite runs on several processor cores, and no test repeats the work of another test

Work item: #271. Approval: the merge of the change request that carries this file and its code.

## Goal

A person runs the full test suite of Charter on several processor cores with one command, and no test does the work
of another test a second time.

## In scope

- The reason, from the issue. The test run on the code host took 0.5 minutes on 2026-11-29 and 4.5 minutes on
  2026-12-15, with half more tests. The new tests of the local factory start real programs, and the suite runs each
  test file one after the other on one core. The rule of the repo asks for the full suite before each push.
- One command, `python3 tests/suite.py`, the runner. It finds each file `tests/test_*.py` and runs each file in a
  child process of its own, several at a time. The option `--jobs N` sets how many; without it, the number is the
  number of the processor cores of the computer. With names of files as arguments, it runs only those files. It uses
  the standard library only.
- The result of the runner. For each file, one line with the name of the file, the number of its tests, and its
  time. For each file that failed, the full output of that file, which names each failed test. One last line with the
  number of the tests that ran, the number of the files, the number of the tests that failed, the number that were
  skipped, and the time. The exit code is 0 only when each file passed.
- No test is lost. The child process of a file says how many tests the file holds and how many ran. A file whose
  child process ends with no such result, or with fewer tests run than the file holds, is a failed file. The number of
  tests that the runner finds in `tests/` is the number that `python3 -m unittest discover -s tests` finds.
- The temporary folder of a file. Each child process gets a new temporary folder of its own in `TMPDIR`, by its real
  path, and the runner removes it after the file. So two files that run at the same time share no temporary name,
  and a person on a Mac sets no `TMPDIR` by hand.
- The files of the local run and of the folder of a person get a `TMPDIR` that is a link to their temporary folder.
  This is the list of the test of check 6 of `intents/work-item-246.md`, and the sentence of that check holds as it
  is: these test modules pass in a child process whose `TMPDIR` is a link. That test keeps its name. It no longer
  runs the modules a second time: it proves that the runner gives each module of the list a `TMPDIR` that is a link.
- The test of check 8 of `intents/product-test.md` keeps its name. It proves that the contract of this repo names the
  product test and that the script names its steps, from the text of the script. It no longer runs the product test:
  the command of that check, the gate `product`, runs it, and the workflow `tests` runs that gate as its own check.
- The product test makes its work folder by its real path. So it passes on a Mac with no `TMPDIR` set by hand, as
  the runner does.
- The contract of this repo: `checks.quality` names `python3 tests/suite.py`. The workflow `tests` runs the quality
  checks of the contract, so it runs the runner with no change of a workflow file.
- `python3 -m unittest discover -s tests` still runs the suite on one core.
- The README names the runner in its part "Checks".

## Out of scope

- A change of the rule that the full suite passes before each push.
- A choice of tests by the files that changed.
- A faster form of a single slow test, apart from the two tests above.
- A test tool that is not in the standard library.
- A change of a workflow file, of a template, or of a plugin. So no version changes.
- The runner as a command of Charter for an adopter. It is a file of the tests of this repo.

## Acceptance checks

Checks 1 to 8 are automatic. Checks 7 and 8 are commands, with one test. The tests of checks 1 to 6 are in
`tests/test_suite_runner.py`, apart from the two tests of today that keep their names, in checks 5 and 6. The tests
of that file run the runner on small folders of test files that the test writes, not on the suite of this repo,
apart from the count of check 3.

## Automatic checks

1. Several files at a time. With `--jobs 2`, two test files run at the same time: each of the two waits for a file
   that the other one writes at its start, and both pass. With `--jobs 1`, the same two files do not both pass. With
   names of files as arguments, the runner runs only those files. With no `--jobs`, on a computer with two cores or
   more, the two files both pass.
   test: `tests/test_suite_runner.py::Parallel.test_two_files_run_at_the_same_time`
   test: `tests/test_suite_runner.py::Parallel.test_without_the_option_the_runner_takes_the_cores_of_the_computer`
   test: `tests/test_suite_runner.py::Parallel.test_the_runner_runs_only_the_files_of_its_arguments`
2. The result. With one file that passes, one with a failed test, and one with a skipped test: the exit code is 1; the
   output holds one line for each file, the full output of the failed file with the name of its failed test, and one
   last line with the numbers of the tests that ran, failed, and were skipped. With only files that pass, the exit
   code is 0.
   test: `tests/test_suite_runner.py::Result.test_a_failed_file_shows_its_output_and_the_last_line_counts`
   test: `tests/test_suite_runner.py::Result.test_files_that_pass_give_exit_code_0`
3. No test is lost. A file that cannot be imported, and a file whose process ends in the middle of its tests, are
   failed files, and the exit code is 1. Numbers with fewer tests run than the file holds give a failed file, also
   with the exit code 0 of the process. The number of tests that the runner finds in the folder `tests/` of this repo
   is the number that the loader of `unittest` finds there.
   test: `tests/test_suite_runner.py::Lost.test_fewer_tests_run_than_the_file_holds_is_a_failed_file`
   test: `tests/test_suite_runner.py::Lost.test_a_file_that_ends_early_or_does_not_import_is_a_failed_file`
   test: `tests/test_suite_runner.py::Lost.test_the_runner_finds_each_test_that_discover_finds`
4. The temporary folder. The child process of a file has a `TMPDIR` that is a folder of its own by its real path, two
   files have two folders, and after the run no such folder is left.
   test: `tests/test_suite_runner.py::Temporary.test_each_file_gets_a_temporary_folder_of_its_own`
5. The link. For each module of the list of `tests/test_small_points_of_the_local_run.py`, the child process has a
   `TMPDIR` that is a link to a folder; for another module it is no link. Each module of the list is a file of
   `tests/`.
   test: `tests/test_small_points_of_the_local_run.py::Paths.test_the_tests_of_the_local_run_pass_when_the_temporary_folder_is_a_link`
   test: `tests/test_suite_runner.py::Temporary.test_a_module_of_the_list_gets_a_link`
6. No second run. The two tests of the in scope start no child process: the test of the link asks the runner for the
   environment of a module, and the test of the product test reads the contract and the text of the script.
   test: `tests/test_product.py::OwnProduct.test_the_contract_of_this_repo_names_its_product_test`
   test: `tests/test_suite_runner.py::Once.test_the_two_tests_start_no_run_of_other_tests`
7. `python3 charter/scripts/charter_gate.py quality --contract charter.toml`, which now runs the runner, and
   `python3 charter/scripts/charter_check.py all charter.toml` pass. `python3 -m unittest discover -s tests` passes.
   The quality check of the contract is the runner, and the part "Checks" of the README names the runner and its
   option.
   test: `tests/test_suite_runner.py::Texts.test_the_contract_and_the_readme_name_the_runner`
   command: `python3 charter/scripts/charter_gate.py quality --contract charter.toml`
   command: `python3 charter/scripts/charter_check.py all charter.toml`
   command: `python3 -m unittest discover -s tests`
8. `python3 tests/product.py` passes, also with no `TMPDIR` in the environment.
   command: `python3 tests/product.py`
   command: `env -u TMPDIR python3 tests/product.py`

## Manual checks

9. Manual, the leader, because the time of a run on the code host exists only after a push: the text of the change
   request names the time of the job `tests` on the last commit of the change request before this one, and on the
   last commit of this change request. Drafted by the agent, reviewed by an agent that is not the author, confirmed
   by the leader, who reads both times in the checks of the code host.
10. Manual, the leader, because a test that fails only sometimes shows only in repeated runs: the runner passes five
    times in sequence on the computer of the leader, with the number of jobs of that computer. Drafted by the agent,
    reviewed by an agent that is not the author, confirmed by the leader.
