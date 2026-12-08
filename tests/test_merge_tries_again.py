"""Tests of the step of the merge that tries again. Intent: merge-tries-again.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host: the
step runs with `bash -e`, as the host runs it, with stand-ins for `gh` and `sleep`.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from test_workflows import HEAD, MERGE_STEP, TEMPLATES, WORKFLOWS, merge_env, run_block, step_text  # noqa: E402

FILES = {"this workflow": (WORKFLOWS / "verdict.yml").read_text(), "the template": (TEMPLATES / "verdict.yml").read_text()}
MERGE = ["pr", "merge", "7", "--repo", "owner/name", "--merge", "--match-head-commit", HEAD]


def one_line(text: str) -> str:
    return " ".join(text.split())


class Step(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        (self.dir / "bin").mkdir()
        # `gh` writes its arguments, counts its calls, and fails for the first $REFUSALS calls.
        self.fake("gh", 'printf "%s\\n" "$@" >> "$GH_CALL"; echo "--end--" >> "$GH_CALL"\n'
                        'n=$(cat "$COUNT" 2>/dev/null || echo 0); n=$((n + 1)); echo "$n" > "$COUNT"\n'
                        '[ "$n" -gt "$REFUSALS" ] || { echo "the base branch policy prohibits the merge" >&2; exit 1; }\n')
        self.fake("sleep", 'echo "$1" >> "$WAITS"\n')
        (self.dir / "record.json").write_text(json.dumps({"merge_by_verdict": True}))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def fake(self, name: str, script: str) -> None:
        path = self.dir / "bin" / name
        path.write_text("#!/bin/sh\n" + script)
        path.chmod(0o755)

    def merge(self, refusals: int) -> tuple[int, str, list[list[str]], list[str]]:
        """Runs the step with a code host that refuses the first calls. Returns the exit code, the output, the
        arguments of each call of `gh`, and the seconds of each wait."""
        for name in ("calls", "count", "waits"):
            (self.dir / name).unlink(missing_ok=True)
        env = {**merge_env(), "PATH": f"{self.dir / 'bin'}:{os.environ['PATH']}", "GH_CALL": str(self.dir / "calls"),
               "COUNT": str(self.dir / "count"), "WAITS": str(self.dir / "waits"), "REFUSALS": str(refusals)}
        done = subprocess.run(["bash", "-e", "-c", run_block(FILES["this workflow"], MERGE_STEP)], cwd=self.dir,
                              capture_output=True, text=True, env=env)
        text = (self.dir / "calls").read_text() if (self.dir / "calls").exists() else ""
        calls = [part.splitlines() for part in text.split("--end--\n") if part]
        waits = (self.dir / "waits").read_text().splitlines() if (self.dir / "waits").exists() else []
        return done.returncode, done.stdout + done.stderr, calls, waits

    def test_the_step_tries_again_after_a_refusal(self):
        """merge-tries-again, check 1: after one refusal, two refusals, or three, the step waits 20 seconds before
        each new try, calls the merge again with the same commit, and ends with success when the code host takes
        the merge. With no refusal it calls one time and waits no time."""
        for refusals in (0, 1, 2, 3):
            with self.subTest(refusals=refusals):
                code, out, calls, waits = self.merge(refusals)
                self.assertEqual(code, 0, out)
                self.assertEqual(calls, [MERGE] * (refusals + 1))
                self.assertEqual(waits, ["20"] * refusals)
                self.assertIn(f"merge: the verdict merged change request 7 at the commit {HEAD}", out)
                for number in range(2, refusals + 2):
                    self.assertIn(f"merge: the code host refused the merge: try {number} of 4 comes after 20 seconds", out)
                self.assertNotIn("four times", out)

    def test_the_fourth_refusal_fails_the_step(self):
        """merge-tries-again, check 2: a code host that refuses each call gets four calls and three waits. The
        step then fails, says that a person merges or starts the workflow `verdict` by hand, and does not say
        that the verdict merged."""
        code, out, calls, waits = self.merge(9)
        self.assertEqual(code, 1, out)
        self.assertEqual(calls, [MERGE] * 4)
        self.assertEqual(waits, ["20"] * 3)
        self.assertIn("merge: the code host refused the merge of change request 7 four times: a person merges, or starts the "
                      "workflow verdict by hand for it", out)
        self.assertNotIn("the verdict merged", out)

    def test_each_try_names_the_commit_and_the_two_files_agree(self):
        """merge-tries-again, check 3: the script holds one call of the merge, in the condition of the loop, with
        the commit that the verdict read; the step is the same text in the workflow and in its template."""
        for name, text in FILES.items():
            with self.subTest(file=name):
                script = run_block(text, MERGE_STEP)
                self.assertEqual(script.count("gh pr merge"), 1)
                self.assertIn('until gh pr merge "$PR_NUMBER" --repo "$GITHUB_REPOSITORY" --merge --match-head-commit "$PR_SHA"; do\n', script)
                self.assertIn('  if [ "$TRY" -ge 4 ]; then\n', script)
                self.assertEqual(script.count("sleep "), 1)
        self.assertEqual(step_text(FILES["this workflow"], MERGE_STEP), step_text(FILES["the template"], MERGE_STEP))


class Texts(unittest.TestCase):
    def test_the_document_and_the_version(self):
        """merge-tries-again, check 4: the contract document says the rule, and both manifests name one version,
        0.3.56 or later."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        self.assertIn("So the step tries the merge up to four times, with 20 seconds before each new try", contract)
        self.assertIn("The fourth refusal of the code host fails the run, and a person merges, or starts the workflow `verdict` by "
                      "hand for the change request.", contract)
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 3, 56))


if __name__ == "__main__":
    unittest.main()
