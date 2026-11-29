# Plan: this repo builds its own work items by a run of an agent (#145)

Intent: `intents/this-repo-builds-itself.md`, checks 1 to 3.
The intent, the plan, and the code reach the leader together, and the merge approves the three.

## Steps

1. `charter.toml`: the table `[run]` with `answer_start = "factory"`.
2. `tests/test_this_repo.py`: the two tests.
3. In the tracker, after the merge: the milestone of the first runs with the three issues.

## Files

- `charter.toml`
- `tests/test_this_repo.py`
- `intents/this-repo-builds-itself.md`, `plans/this-repo-builds-itself.md`

## Tests

`tests/test_this_repo.py`, the classes `Contract` and `Workflows`. They read the contract and the workflow
files of this repo. No test calls the code host, and no test runs an agent.

## Choices

- Three issues of scripts and tests first. A run cannot change a workflow file of this repo, so an issue
  that needs one would end as blocked and show nothing new.
- The factory starts the answers here as at the adopters, so that this repo shows the same faults that
  they see.
