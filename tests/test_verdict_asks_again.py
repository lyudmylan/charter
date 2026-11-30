"""Tests of the second and third try of the collector after a server error. Intent: verdict-asks-again.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host and
no test waits: a stand-in takes the place of the request of the standard library and of the pause. The steps
of the workflow run with `bash -e` and a stand-in for `python3` and for `gh`.
"""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
from test_run import fake  # noqa: E402
from test_run import run_step as run_the_step  # noqa: E402
from test_setup import PUBLISH_STEP, run_step  # noqa: E402
from test_workflows import run_block  # noqa: E402

COLLECT_STEP = "Collect the facts of the change request, for the commit that the check describes"
FILES = {"this workflow": (ROOT / ".github" / "workflows" / "verdict.yml").read_text(),
         "the template": (ROOT / "charter" / "templates" / "verdict.yml").read_text()}
URL = f"{cf.API}/repos/owner/name/pulls/7"
SERVER_ERROR = ("the code host gave a server error: GitHub answered 503 for " + URL + " in each of 3 tries. "
                "This is no verdict on the change request; start the workflow again. Service Unavailable")


def error(code: int, text: str = "Service\n Unavailable") -> urllib.error.HTTPError:
    return urllib.error.HTTPError(URL, code, "an error", None, io.BytesIO(text.encode()))


def answer(data: object) -> io.BytesIO:
    return io.BytesIO(json.dumps(data).encode())


def version(plugin: str) -> tuple[int, ...]:
    text = json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
    return tuple(int(part) for part in text.split("."))


def one_line(text: str) -> str:
    return " ".join(text.split())


class Retry(unittest.TestCase):
    def request(self, answers: list, call=None) -> tuple[object, mock.Mock, mock.Mock]:
        """One request with the answers of the stand-in, in their order: the result or the error, the stand-in
        of the request, and the stand-in of the pause."""
        call = call or (lambda github: github.get("/repos/owner/name/pulls/7"))
        with mock.patch.object(cf.urllib.request, "urlopen", side_effect=answers) as opened, \
                mock.patch.object(cf.time, "sleep") as pause:
            try:
                result = call(cf.GitHub("a-token"))
            except cc.CannotRun as e:
                result = e
        return result, opened, pause

    def test_a_server_error_is_asked_again(self):
        """verdict-asks-again, check 1: a read that the code host answers with a server error one time, and then
        with a result, gives that result, after two requests and one pause of two seconds. Two server errors
        and then a result give the result at the third request."""
        self.assertEqual((cf.TRIES, cf.PAUSE_SECONDS, cf.HTTP_SERVER_ERROR), (3, 2.0, 500))
        for code in (500, 502, 503):
            with self.subTest(code=code):
                result, opened, pause = self.request([error(code), answer({"number": 7})])
                self.assertEqual(result, {"number": 7})
                self.assertEqual(opened.call_count, 2)
                self.assertEqual([call.args for call in pause.call_args_list], [(2.0,)])
        result, opened, pause = self.request([error(503), error(502), answer({"number": 7})])
        self.assertEqual(result, {"number": 7})
        self.assertEqual((opened.call_count, pause.call_count), (3, 2))
        # The second try sends the request of the first one.
        first, second = (call.args[0] for call in opened.call_args_list[:2])
        self.assertIs(first, second)
        self.assertEqual(first.full_url, URL)

    def test_each_try_fails(self):
        """verdict-asks-again, check 2: three server errors end the read as "cannot run", after three requests
        and two pauses. The message is one line: the server error, the status, the address, the count of the
        tries, and the sentence that this is no verdict on the change request. The command `collect` prints it
        and ends with 2."""
        result, opened, pause = self.request([error(503), error(503), error(503)])
        self.assertIsInstance(result, cc.CannotRun)
        self.assertEqual(str(result), SERVER_ERROR)
        self.assertNotIn("\n", str(result))
        self.assertEqual((opened.call_count, pause.call_count), (3, 2))
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, True)
        out = io.StringIO()
        with mock.patch.object(cf.urllib.request, "urlopen", side_effect=[error(503), error(503), error(503)]), \
                mock.patch.object(cf.time, "sleep"), mock.patch.dict(os.environ, {cf.ENV_TOKEN: "a-token"}), \
                contextlib.redirect_stdout(out):
            code = cf.main(["collect", "--repo", "owner/name", "--pr", "7", "--out", str(folder / "facts.json")])
        self.assertEqual(code, cc.CANNOT_RUN)
        self.assertEqual(out.getvalue(), f"{cc.OUT_CANNOT_RUN}: {SERVER_ERROR}\n")
        self.assertFalse((folder / "facts.json").exists())

    def test_an_error_of_the_request_and_a_write_are_tried_one_time(self):
        """verdict-asks-again, check 3: a status of 403, 404, or 422 gets one request and the message of today;
        a missing thing that may be absent gives nothing; a network that is not reachable gets one request; a
        write that the code host answers with 503 gets one request, no pause, and the message of today."""
        for code in (403, 404, 422):
            with self.subTest(code=code):
                result, opened, pause = self.request([error(code, "No.")])
                self.assertEqual(str(result), f"GitHub answered {code} for {URL}: No.")
                self.assertEqual((opened.call_count, pause.call_count), (1, 0))
        result, opened, pause = self.request([error(404)], lambda github: github.get("/repos/owner/name/pulls/7", optional=True))
        self.assertIsNone(result)
        self.assertEqual((opened.call_count, pause.call_count), (1, 0))
        result, opened, pause = self.request([urllib.error.URLError("no route")])
        self.assertEqual(str(result), f"GitHub is not reachable: {URL}: no route")
        self.assertEqual((opened.call_count, pause.call_count), (1, 0))
        for method in ("POST", "PATCH"):
            with self.subTest(method=method):
                result, opened, pause = self.request(
                    [error(503, "Later."), answer({})], lambda github: github.send("/repos/owner/name/pulls/7", {"body": "x"}, method))
                self.assertEqual(str(result), f"GitHub answered 503 for {URL}: Later.")
                self.assertEqual((opened.call_count, pause.call_count), (1, 0))


class Workflow(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)

    def collect(self, case: str, script: str, printed: str, code: int) -> tuple[int, Path]:
        """The step that collects the facts, with a stand-in for `python3` that records its arguments, prints a
        text, and ends with a code."""
        folder = self.dir / case
        folder.mkdir(parents=True)
        fake(folder, "python3", f'printf "%s\\n" "$@" > "$CALLED"\nprintf "%s\\n" "$PRINTED"\nexit {code}\n')
        env = {"PR_NUMBER": "7", "PR_SHA": "0123abc", "CONTRACT_RESULT": "success", "GITHUB_REPOSITORY": "owner/name",
               "CHARTER_SCRIPTS": "scripts", "PRINTED": printed, "CALLED": str(folder / "called.txt")}
        exit_code, _ = run_the_step(script, folder, env, folder / "bin")
        return exit_code, folder

    def test_the_check_publishes_the_message_of_the_collector(self):
        """verdict-asks-again, check 4: in each file, the step that collects the facts leaves `collect.txt` with
        the message and ends with the exit code of the collector when the collector could not run, and leaves
        no such file when it passed. The step that publishes the check, with no verdict, gives the first line of
        the message as the title, at most 200 characters, and the message as the text, with the conclusion
        `failure`; with neither file it gives the general text; with a verdict it gives the verdict."""
        message = f"{cc.OUT_CANNOT_RUN}: {SERVER_ERROR}"
        self.assertGreater(len(message), 200)
        for name, text in FILES.items():
            with self.subTest(file=name):
                script = run_block(text, COLLECT_STEP)
                self.assertIn("| tee collect.txt\n", script)
                self.assertNotIn("cut -c", run_block(text, PUBLISH_STEP))
                self.assertIn("CODE=${PIPESTATUS[0]}\n", script)
                self.assertIn('if [ "$CODE" = "0" ]; then rm -f collect.txt; fi\nexit "$CODE"\n', script)
                self.assertEqual(run_block(text, PUBLISH_STEP), run_block(FILES["this workflow"], PUBLISH_STEP))
                tag = name.replace(" ", "-")
                code, folder = self.collect(f"{tag}-stopped", script, message, 2)
                self.assertEqual(code, 2)
                self.assertEqual((folder / "collect.txt").read_text(), message + "\n")
                called = (folder / "called.txt").read_text().splitlines()
                self.assertEqual(called[1:6], ["collect", "--repo", "owner/name", "--pr", "7"])
                self.assertEqual(called[-2:], ["--out", "facts.json"])
                for flag in ("--check-run", "--review-workflow", "--code-review-workflow"):
                    self.assertIn(flag, called)
                code, folder = self.collect(f"{tag}-passed", script, "facts written: facts.json", 0)
                self.assertEqual(code, 0)
                self.assertFalse((folder / "collect.txt").exists())
        step = run_block(FILES["this workflow"], PUBLISH_STEP)
        long = f"{cc.OUT_CANNOT_RUN}: " + "é" * 400   # a letter of two bytes: the title counts characters
        cases = (
            ("the collector stopped", "", {"collect.txt": message + "\n"}, False,
             ("conclusion=failure", f"output[title]={message[:200]}", f"output[summary]={message}")),
            ("a long message", "", {"collect.txt": long + "\nA second line.\n"}, False,
             ("conclusion=failure", f"output[title]={long[:200]}", f"output[summary]={long}", "A second line.")),
            ("neither file", "", {}, False,
             ("conclusion=failure", "output[title]=the verdict could not run",
              "output[summary]=the verdict could not run; see the log of the job")),
            ("an empty message", "", {"collect.txt": ""}, False,
             ("conclusion=failure", "output[title]=the verdict could not run")),
            ("a verdict", "0", {"verdict.txt": "ready\nlink: the change request links the open issue 1\n",
                                "collect.txt": message + "\n"}, True, ("conclusion=success", "output[title]=ready")),
            ("not ready", "1", {"verdict.txt": "not ready\nplan: no plan\n"}, False,
             ("conclusion=failure", "output[title]=not ready")),
        )
        for name, code, files, passes, expected in cases:
            with self.subTest(case=name):
                env = {"VERDICT_CODE": code, "PR_SHA": "0123abc", "GITHUB_REPOSITORY": "owner/name"}
                exit_code, call = run_step(step, self.dir / name.replace(" ", "-"), env, files)
                self.assertEqual(exit_code == 0, passes, call)
                for part in expected:
                    self.assertIn(part, call.splitlines())
                if name == "the collector stopped":
                    self.assertIn("the code host gave a server error", call)
                    self.assertNotIn("not ready", call)


class Texts(unittest.TestCase):
    def test_the_document_and_the_version(self):
        """verdict-asks-again, check 5: the document of the contract names the tries, the message, and the text
        of the check; the script says the same in its first lines; both manifests name the version 0.3.38 or a
        later one."""
        contract = one_line((ROOT / "docs" / "contract.md").read_text())
        for part in ("When the collector could not run, the check holds its message: the first line as the title, at most "
                     "200 characters, and the whole message as the text.",
                     "The collector asks the code host again after a server error, a status of 500 or above: three tries "
                     "for a read, with a pause of two seconds.",
                     "its message says that the code host gave a server error and that this is no verdict on the change request",
                     "The check stays a failure",
                     "An error of the request, a status of 400 to 499, and each write are tried one time."):
            with self.subTest(part=part):
                self.assertIn(part, contract)
        self.assertIn("is asked again: three tries, with a pause of two seconds between them", one_line(cf.__doc__))
        for plugin in ("charter", "charter-practices"):
            self.assertGreaterEqual(version(plugin), (0, 3, 38), plugin)


if __name__ == "__main__":
    unittest.main()
