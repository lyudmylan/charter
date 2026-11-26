<!-- charter-intent-review -->
Commit: 46721b24ff32746018484df8307c5e9c573d8425

## Answers

### intents/reviewer-boundary.md
- Q1: does not hold: "A reviewer in CI can do what its prompt allows and no more: it reads the change and the skill, and it posts one report.": no check proves "no more". `Bash(gh pr comment:*)` still allows `--body-file <any path>`, which the issue names, so the shell can post a file outside the two read folders. The patterns also don't limit how many comments it posts, or on which change request. `git diff` also works without the `--no-index` flag when a path is outside the working tree, so refusing the flag does not stop that read. Check 5 does not list its refused cases. Close these routes and add checks that try them. Or narrow the goal, for example: "The reviewer's read tools take only two folders, and the listed command forms are refused", and state which routes stay open.
- Q1: does not hold: "No token is in a file that it can read.": check 3 covers only the credentials that the checkout keeps. The test did not run through `claude-code-action`, and check 6 only confirms that reports appear. Nothing shows that the action or a later step leaves no token in a readable file, such as under `.git/` through an allowed shell command. Add a check that looks for tokens in readable files during an action run, or narrow the sentence to "The checkout leaves no token in a file".
- Q2: holds
- Q3: holds
- Q4: holds
- Q5: does not hold: "The two reviewer workflows, `review-intents` and `review-code`, as templates and in this repo:": neither this list nor "Out of scope" covers the issue's item "The later steps of the job do not run a file that the reviewer could write." Add to the scope: "No later step of a reviewer job runs a file that the reviewer could write", with a check. Or put the item out of scope with a reason.
- Q6: holds
- Q7: holds
- Q8: does not hold: "The two reviewer workflows, `review-intents` and `review-code`, as templates and in this repo:": the repo has a product test, and this changes the templates that an adopter gets. The intent names no scenario of that test that shows the change. I found no reviewer-workflow scenario by searching `tests/product.py`. Name a scenario, for example one that runs the setup step and checks the closed tool list and `persist-credentials: false` in both written workflows, and add it to the product test.

## Notes
- `intents/reviewer-boundary.md`: the issue says "the intent names the page" of the action's official documentation on what it hides from the tools. The intent names no page.
- `intents/reviewer-boundary.md`: the scope and check 2 speak of refused patterns for the allowed commands. The workflows and the test also refuse `Read(//proc/**)` and `Read(./.git/**)`. The new paragraph in `docs/contract.md` leaves out both.
- `plans/reviewer-boundary.md`: it says one merge approves the intent, plan and code together. `docs/product.md` says a person approves acceptance checks before the work starts, and `AGENTS.md` says code starts after the plan is accepted, except in cases such as a run with no person present. The files don't say this was such a run.
- `intents/reviewer-boundary.md`: the scope requires the same version in both manifests, but check 4's test only requires each to be at least 0.3.20. The existing `Toolchain.test_both_manifests_name_the_version` does test that they match.
- `intents/reviewer-boundary.md`: I saw no comment on #131 with `gh issue view`, so I could not confirm the record of the 2026-11-25 test or of check 5. The plan also says the test branch is removed after step 1, then runs the test workflow again in step 5.

Highest open severity: high
