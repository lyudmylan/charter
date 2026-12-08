"""Tests of the gate of private material in each change request. Intent: private-material-in-each-change.
Run: python3 -m unittest discover -s tests

Each test names the intent and the check that it implements, in its docstring. No test calls the code host: the
collector reads a stand-in of its answers. Each sample value is built from its parts when the test runs, so no file of
the repo holds a value that a text pattern of the sample organization, or of the organization of this repo, matches.
"""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "charter" / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import charter_check as cc  # noqa: E402
import charter_facts_github as cf  # noqa: E402
import charter_gate as cg  # noqa: E402
from test_charter_facts_github import FakeHost  # noqa: E402
from test_charter_gate import NO_ADDED_TEXT  # noqa: E402
from test_merge_by_tier import CODE, HEAD, MERGES, ORG, PERSON_MERGES, Temp  # noqa: E402

PRIVATE, SESSION, PROJECT = "text.private_material_patterns", "text.session_link_patterns", "text.project_name_patterns"
# The sample values: a mail address, a session link, and the name of another project of the sample organization.
MAIL = "alice" + "@" + "example" + ".com"
LINK = "https://host/" + "code/" + "session" + "_1"
NAME = "secret" + "-" + "project"
COMMIT = "c0ffee1" + "0" * 33
# A ready change request of code with no fact of the added text, as an older collector writes it.
OLDER = {key: value for key, value in CODE.items() if key != cg.FACT_ADDED_TEXT}


def added(lines: list[tuple[str, int, str]] = (), not_read: list[str] = (), title: str = "", text: str = "",
          commits: list[tuple[str, str]] = ()) -> dict:
    """The fact `added_text`."""
    return {cg.ADDED_LINES: [{cg.ADDED_PATH: p, cg.ADDED_LINE: n, cg.ADDED_LINE_TEXT: t} for p, n, t in lines],
            cg.ADDED_NOT_READ: list(not_read), cg.ADDED_TITLE: title, cg.ADDED_TEXT: text,
            cg.ADDED_COMMITS: [{cg.ADDED_COMMIT: c, cg.ADDED_MESSAGE: m} for c, m in commits]}


def changed(name: str, status: str = "modified", patch: str | None = None, additions: int = 0, deletions: int = 0) -> dict:
    """One changed file, as the code host lists it."""
    return {cf.FILE_NAME: name, cf.FILE_STATUS: status, cf.FILE_ADDITIONS: additions, cf.FILE_DELETIONS: deletions,
            **({cf.FILE_PATCH: patch} if patch is not None else {})}


def commit(sha: str, message: str) -> dict:
    """One commit, as the code host lists it."""
    return {cf.COMMIT_SHA: sha, cf.COMMIT_DATA: {cf.COMMIT_MESSAGE: message}}


# A patch with two parts: a removed line that holds a pattern, an added line after it, and a line of the end of the file.
TWO_PARTS = ("@@ -1,3 +1,3 @@\n"
             " first\n"
             f"-mail {MAIL}\n"
             "+mail of the team\n"
             " third\n"
             "@@ -20,2 +20,4 @@ def app():\n"
             " twenty\n"
             f"+{LINK}\n"
             "+++ two plus signs\n"
             " twenty-one\n"
             "\\ No newline at end of file")


class Patch(unittest.TestCase):
    def test_the_added_lines_and_their_numbers(self):
        """private-material-in-each-change, check 1: the added lines of a patch, each with its number in the new file,
        also in a patch with two parts. A removed line that holds a pattern is no added line, and neither is a header
        `+++` before the first part; a line of the end of the file is skipped. A part whose first line has another
        form gives no value."""
        self.assertEqual(cf.patch_lines(TWO_PARTS), [(2, "mail of the team"), (21, LINK), (22, "++ two plus signs")])
        with_header = f"--- a/src/app.py\n+++ b/src/app.py\n@@ -0,0 +1,2 @@\n+one\n+{NAME}"
        self.assertEqual(cf.patch_lines(with_header), [(1, "one"), (2, NAME)])
        self.assertEqual(cf.patch_lines(""), [])
        self.assertEqual(cf.patch_lines(f"@@ -1 +1 @@\n-{MAIL}\n+x"), [(1, "x")])
        self.assertIsNone(cf.patch_lines("@@ a part with no numbers @@\n+one"))


class Collector(unittest.TestCase):
    PR = {cf.PR_NUMBER: 8, cf.PR_TITLE: f"Add {NAME}", cf.PR_BODY: f"Closes #7\n\n{LINK}"}

    def test_the_collector_writes_the_added_text(self):
        """private-material-in-each-change, check 2: the collector writes the fact `added_text`: the added lines of each
        changed file with their numbers, the files whose patch the code host does not give, the title, the text, and the
        message of each commit. A removed file and a renamed file with no changed line add nothing. The collector reads
        the commits of the change request, or of the comparison for an older commit. The gate reads the facts file, and
        a value of another form cannot run."""
        files = [changed("src/app.py", patch=TWO_PARTS, additions=3, deletions=1),
                 changed("data/large.csv", "added", additions=20000), changed("data/big.json", additions=4000),
                 changed("src/old.py", "removed", deletions=9), changed("src/new.py", "renamed"),
                 changed("src/bad.py", patch="@@ no numbers @@\n+x", additions=1)]
        commits = [commit(COMMIT, f"Add the mail\n\n{MAIL}"), {cf.COMMIT_SHA: "d" * 40}, {cf.FILE_NAME: "src/app.py"}]
        facts = cf.build_facts(self.PR, files, {}, 0, {}, commits=commits)
        expected = added(lines=[("src/app.py", 2, "mail of the team"), ("src/app.py", 21, LINK),
                                ("src/app.py", 22, "++ two plus signs")],
                         not_read=["data/large.csv", "data/big.json", "src/bad.py"], title=f"Add {NAME}",
                         text=f"Closes #7\n\n{LINK}", commits=[(COMMIT, f"Add the mail\n\n{MAIL}")])
        self.assertEqual(facts[cg.FACT_ADDED_TEXT], expected)
        self.assertNotIn(cg.FACT_ADDED_TEXT, cf.build_facts(self.PR, files, {}, 0, {}))

        class Host(FakeHost):
            def get(self, path: str, optional: bool = False) -> object:
                if "/contents/" in path:
                    return None
                if "/compare/" in path:
                    self.asked.append(path)
                    return {cf.COMPARE_FILES: files[:1], cf.COMPARE_COMMITS: [commit("e" * 40, "older")]}
                found = super().get(path, optional)
                return {**found, cf.PR_BASE: {cf.BASE_REF: "main"}} if path.endswith(f"/pulls/{self.NUMBER}") else found

            def pages(self, path: str) -> list:
                self.asked.append(path)
                return commits if path.endswith("/commits") else files

        host = Host(set())
        facts = cf.collect(FakeHost.REPO, FakeHost.NUMBER, {}, [], host)
        self.assertIn(f"/repos/{FakeHost.REPO}/pulls/{FakeHost.NUMBER}/commits", host.asked)
        self.assertEqual(facts[cg.FACT_ADDED_TEXT][cg.ADDED_COMMITS], expected[cg.ADDED_COMMITS])
        self.assertEqual(facts[cg.FACT_ADDED_TEXT][cg.ADDED_LINES], expected[cg.ADDED_LINES])
        older = cf.collect(FakeHost.REPO, FakeHost.NUMBER, {}, [], Host(set()), sha="f" * 40)
        self.assertEqual(older[cg.FACT_ADDED_TEXT][cg.ADDED_COMMITS], [{cg.ADDED_COMMIT: "e" * 40, cg.ADDED_MESSAGE: "older"}])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "facts.json"
            path.write_text(json.dumps(facts))
            self.assertEqual(cg.load_facts(path)[cg.FACT_ADDED_TEXT], facts[cg.FACT_ADDED_TEXT])
            for wrong in ({**expected, cg.ADDED_TITLE: None}, {**expected, cg.ADDED_LINES: [{cg.ADDED_PATH: "a"}]},
                          {**expected, cg.ADDED_LINES: [{cg.ADDED_PATH: "a", cg.ADDED_LINE: 0, cg.ADDED_LINE_TEXT: ""}]},
                          {**expected, cg.ADDED_COMMITS: [{cg.ADDED_COMMIT: "a"}]}, []):
                with self.subTest(wrong=str(wrong)[:60]):
                    path.write_text(json.dumps({**facts, cg.FACT_ADDED_TEXT: wrong}))
                    with self.assertRaises(cc.CannotRun):
                        cg.load_facts(path)


class Gate(Temp):
    def gate(self, text: dict | None, **contract: str) -> tuple[int, str]:
        facts = OLDER if text is None else {**CODE, cg.FACT_ADDED_TEXT: text}
        path = self.dir / "gate.json"
        path.write_text(json.dumps(facts))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = cg.main([cg.CMD_PRIVATE, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}",
                            str(self.contract_path(**contract)), f"--{cc.ARG_SOURCE}", str(ORG)])
        return code, out.getvalue()

    def hits(self, text: dict) -> list[str]:
        found = cg.private_hits({**CODE, cg.FACT_ADDED_TEXT: text}, self.effective())
        return found[0]

    def test_a_hit_in_an_added_line(self):
        """private-material-in-each-change, check 3: an added line that holds a pattern fails the gate, and its line
        names the path, the line number, and the field. The verdict is not ready."""
        text = added(lines=[("src/app.py", 12, f"owner = '{MAIL}'"), ("src/app.py", 13, "x = 1")])
        code, out = self.gate(text)
        self.assertEqual(code, cc.FAIL, out)
        self.assertEqual(out, f"fail: private: src/app.py:12: matches a pattern of {PRIVATE}\n")
        code, out = self.verdict({**CODE, cg.FACT_ADDED_TEXT: text})
        self.assertEqual(code, cc.FAIL, out)
        self.assertEqual(out.splitlines()[0], cg.VERDICT_NOT_READY)
        self.assertIn(f"  private: src/app.py:12: matches a pattern of {PRIVATE}\n", out)
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the verdict is not ready")

    def test_the_title_the_text_and_the_commits(self):
        """private-material-in-each-change, check 4: a pattern in the title, in the text of the change request, and in
        the message of a commit fails the gate; each line names the place, the commit by its first seven characters,
        and the field. Two lines of one text with the same field give one line of the gate."""
        text = added(title=f"Ask {MAIL}", text=f"Closes #7\n{MAIL}\nand {MAIL}",
                     commits=[(COMMIT, "A clean message"), ("d" * 40, f"Add\n\n{MAIL}")])
        code, out = self.gate(text)
        self.assertEqual(code, cc.FAIL, out)
        self.assertEqual(out.splitlines(), [f"fail: private: the title: matches a pattern of {PRIVATE}",
                                            f"fail: private: the text of the change request: matches a pattern of {PRIVATE}",
                                            f"fail: private: the message of the commit ddddddd: matches a pattern of {PRIVATE}"])

    def test_each_field(self):
        """private-material-in-each-change, check 5: each of the three fields of the contract gives its own line, also
        for one line that holds patterns of two fields."""
        text = added(lines=[("a.md", 1, MAIL), ("a.md", 2, LINK), ("a.md", 3, NAME), ("a.md", 4, f"{NAME} {MAIL}")])
        self.assertEqual(self.hits(text), [f"a.md:1: matches a pattern of {PRIVATE}", f"a.md:2: matches a pattern of {SESSION}",
                                           f"a.md:3: matches a pattern of {PROJECT}", f"a.md:4: matches a pattern of {PRIVATE}",
                                           f"a.md:4: matches a pattern of {PROJECT}"])

    def test_the_case_of_each_field(self):
        """private-material-in-each-change, check 6: the names of projects match in any case of the letters; a pattern
        of private material and of a session link matches only in its own case, as the command `text` reads them."""
        text = added(lines=[("a.md", 1, NAME.upper()), ("a.md", 2, MAIL.upper()), ("a.md", 3, LINK.upper())])
        self.assertEqual(self.hits(text), [f"a.md:1: matches a pattern of {PROJECT}"])

    def test_the_name_of_the_repo(self):
        """private-material-in-each-change, check 7: a pattern that is the name of the repo itself is no hit, as in the
        command `text`."""
        path = self.contract_path()
        path.write_text(path.read_text().replace('name = "sample-repo"', f'name = "{NAME}"'))
        e = cg.effective(type("Args", (), {"contract": path, "schema": cc.DEFAULT_SCHEMA, "source": ORG,
                                           "cache_dir": self.dir / "cache"})())
        text = added(lines=[("a.md", 1, NAME.title()), ("a.md", 2, MAIL)], title=NAME)
        self.assertEqual(cg.private_hits({**CODE, cg.FACT_ADDED_TEXT: text}, e)[0], [f"a.md:2: matches a pattern of {PRIVATE}"])

    def test_a_file_with_no_patch(self):
        """private-material-in-each-change, check 8: a changed file whose patch the code host does not give is named as
        not read. The gate passes, the verdict is ready, and in a tier whose approver is `agent` a person merges, with a
        reason that names the count of such files. In another tier the reason of the approver stays."""
        text = added(lines=[("src/app.py", 1, "x = 1")], not_read=["docs/logo.png", "data/big.json"])
        code, out = self.gate(text)
        self.assertEqual(code, cc.PASS, out)
        self.assertIn("pass: private: docs/logo.png: not read, the code host gives no patch of this file\n", out)
        self.assertIn("pass: private: data/big.json: not read, the code host gives no patch of this file\n", out)
        code, out = self.verdict({**CODE, cg.FACT_ADDED_TEXT: text})
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the gate of private material did not read 2 changed files: "
                                                               "the code host gives no patch of them")
        code, out = self.verdict({**CODE, cg.FACT_ADDED_TEXT: text}, approver="engineer")
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the approver of the tier is engineer, not agent")
        code, out = self.verdict({**CODE, cg.FACT_ADDED_TEXT: NO_ADDED_TEXT})
        self.assertEqual(self.merge_line(out), MERGES + f": the approver of the tier is agent, and the reviews by agents "
                                                        f"closed on the head commit {HEAD}")

    def test_no_fact(self):
        """private-material-in-each-change, check 9: with no fact of the added text, from an older collector, the gate
        passes with one line that says so, and in a tier whose approver is `agent` a person merges. A contract with no
        text pattern checks nothing, and the merge does not stop at the gate."""
        code, out = self.gate(None)
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(out, "pass: private: the facts hold no added text, from an older collector, so this gate read "
                              "nothing; in a tier whose approver is agent, a person merges\n")
        code, out = self.verdict(OLDER)
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the facts hold no added text, so the gate of private "
                                                               "material read nothing")
        bare = self.dir / "org.toml"
        org = ORG.read_text()
        for field in ("private_material_patterns", "session_link_patterns", "project_name_patterns"):
            org = "\n".join(f"{field} = []" if line.startswith(f"{field} = ") else line for line in org.splitlines())
        bare.write_text(org + "\n")
        e = cg.effective(type("Args", (), {"contract": self.contract_path(), "schema": cc.DEFAULT_SCHEMA, "source": bare,
                                           "cache_dir": self.dir / "cache"})())
        result = cg.gate_private({**CODE, cg.FACT_ADDED_TEXT: added(lines=[("a.md", 1, MAIL)])}, e)
        self.assertEqual((result.passed, result.reasons), (True, ["the contract holds no text pattern, so this gate checks nothing"]))
        self.assertTrue(cg.merge_decision(OLDER, e, True, {cg.TIER_APPROVER: cg.APPROVER_AGENT})[0])

    def test_the_false_failure_of_the_leader(self):
        """private-material-in-each-change, check 10: a line `False failure: private: <reason>` closes the hits: the gate
        passes, still names each hit, and says that a person merges; the verdict is ready, and a person merges in each
        tier, because any writer of the text can write such a line. A false failure of another gate closes nothing.
        The collector reads the line from the text of the change request."""
        self.assertEqual(cf.false_failures(f"Closes #7\nFalse failure: Private: the sample address of the docs"),
                         [{cg.JSON_KEY_GATE: "private", "reason": "the sample address of the docs"}])
        text = added(lines=[("src/app.py", 12, MAIL)])
        closed = {**CODE, cg.FACT_ADDED_TEXT: text, cg.FACT_FALSE_FAILURES: [{cg.JSON_KEY_GATE: "private", "reason": "r"}]}
        result = cg.gate_private(closed, self.effective())
        self.assertTrue(result.passed)
        self.assertEqual(result.reasons, [f"src/app.py:12: matches a pattern of {PRIVATE}",
                                          "a line `False failure: private: <reason>` of the change request closes the 1 "
                                          "hits above; a person merges"])
        code, out = self.verdict(closed)
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "a line `False failure: private` closes 1 hits of the gate "
                                                               "of private material, and a person reads them")
        other = {**closed, cg.FACT_FALSE_FAILURES: [{cg.JSON_KEY_GATE: "documents", "reason": "r"}]}
        self.assertFalse(cg.gate_private(other, self.effective()).passed)

    def test_the_output_names_no_value(self):
        """private-material-in-each-change, check 11: the lines of the gate and of the verdict, in text and as JSON, name
        the place and the field and hold no value of a pattern, no added line, and no pattern."""
        text = added(lines=[("src/app.py", 12, f"owner = '{MAIL}'")], title=f"Add {NAME}", text=LINK,
                     commits=[(COMMIT, f"Add {MAIL}")])
        outputs = [self.gate(text)[1], self.verdict({**CODE, cg.FACT_ADDED_TEXT: text})[1]]
        path = self.dir / "json.json"
        path.write_text(json.dumps({**CODE, cg.FACT_ADDED_TEXT: text}))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cg.main([cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(self.contract_path()),
                     f"--{cc.ARG_SOURCE}", str(ORG), f"--{cc.ARG_JSON}"])
        outputs.append(out.getvalue())
        patterns = [pattern for _, pattern, _ in cc.checked_patterns(self.effective())]
        for output in outputs:
            self.assertIn("matches a pattern of", output)
            for value in (MAIL, LINK, "owner = '", f"Add {MAIL}", *patterns):
                self.assertNotIn(value, output)
            self.assertNotIn(NAME, output.lower())

    def test_the_record_holds_no_text(self):
        """private-material-in-each-change, check 12: the evidence record that the verdict writes and that the comment
        carries holds no added line, no title, no text of the change request, and no commit message, also when nothing
        in them matches a pattern."""
        words = ("the first added line", "the title of the change", "the words of the text", "the message of one commit")
        text = added(lines=[("src/app.py", 1, words[0])], title=words[1], text=words[2], commits=[(COMMIT, words[3])])
        path, record = self.dir / "facts.json", self.dir / "record.json"
        path.write_text(json.dumps({**CODE, cg.FACT_ADDED_TEXT: text}))
        with contextlib.redirect_stdout(io.StringIO()):
            code = cg.main([cg.CMD_VERDICT, f"--{cg.ARG_FACTS}", str(path), f"--{cc.ARG_CONTRACT}", str(self.contract_path()),
                            f"--{cc.ARG_SOURCE}", str(ORG), f"--{cg.ARG_RECORD}", str(record)])
        self.assertEqual(code, cc.PASS)
        written = record.read_text()
        self.assertNotIn(cg.FACT_ADDED_TEXT, json.loads(written))
        comment = cf.comment_body(json.loads(written))
        for word in words:
            self.assertNotIn(word, written)
            self.assertNotIn(word, comment)


def organization(folder: Path, private: list[str]) -> Path:
    """The sample organization with other patterns of private material."""
    path = folder / "org-private.toml"
    lines = [f"private_material_patterns = {json.dumps(private)}" if line.startswith("private_material_patterns = ")
             else line for line in ORG.read_text().splitlines()]
    path.write_text("\n".join(lines) + "\n")
    return path


# The patterns of private material of the cases of the match rule, each built from its parts: the start of a home
# folder, the start of a token, the start of a key of a cloud, and the domain of a mail address.
HOME, TOKEN, KEY, DOMAIN = "/Us" + "ers/", "gh" + "p_", "AK" + "IA", "@" + "example" + ".com"
# A home folder with a user name and no trailing separator, and the start of a token with no separator.
USER_HOME, TOKEN_START = "/ho" + "me/" + "bob", "xo" + "xb"


class MatchRule(Temp):
    def effective_with(self, private: list[str]) -> cc.Effective:
        return cg.effective(type("Args", (), {"contract": self.contract_path(), "schema": cc.DEFAULT_SCHEMA,
                                              "source": organization(self.dir, private), "cache_dir": self.dir / "cache"})())

    def test_a_search_is_no_hit_and_a_value_is_one(self):
        """private-material-in-each-change, check 15: a place of a pattern of private material is no hit only when a
        sign of a search stands next to it: after it, or before it for a pattern that starts with `@`. The six forms of
        the measurement are no hits: a `grep` alternation and a regular expression with a character class, for a home
        folder, a token start, and a key start, and a mail form with `+@`; a quoted list of the patterns that are parts
        of a value, that end with `/`, `_`, or `-` or start with `@`, is no hit, and a `grep` alternation of a full value
        is no hit. A real home folder that goes on with a name, a `/`, or a `-`, a pattern with no trailing separator
        followed by `/`, a token that goes on with `_` or `-`, a value at the end or the start of a line, and a mail
        address with a name are hits. A full value, a pattern with no trailing separator, in quotes or before a closing
        bracket is a hit. A line with one search and one real value is a hit. The check of the documents follows the same
        rule, the case rules of each field stay, and the other two fields count each place of their patterns."""
        e = self.effective_with([HOME, USER_HOME, TOKEN, TOKEN_START, KEY, DOMAIN])
        searches = {
            "a grep alternation for a home folder": f'grep -rE "{HOME}|/srv/" .',
            "a regular expression for a home folder": f'PATH_FORM = re.compile(r"{HOME}[^/]+")',
            "a grep alternation for a token": f'grep -E "{KEY}|{TOKEN}" log.txt',
            "a regular expression for a token": f'TOKEN_FORM = r"{TOKEN}[A-Za-z0-9]{{36}}"',
            "a grep alternation for a key": f"grep -E '{KEY}|x' log.txt",
            "a regular expression for a key": f'KEY_FORM = r"{KEY}[0-9A-Z]{{16}}"',
            "a mail form with +@": f'MAIL_FORM = r"[A-Za-z0-9._%+-]+{DOMAIN}"',
            "a quoted list of the patterns": f'PATTERNS = ["{HOME}", `{TOKEN}`, \'{DOMAIN}\', ({HOME}), {{{TOKEN}}}]',
            "a grep alternation for a full value": f'grep -E "{USER_HOME}|{TOKEN_START}|x" .',
        }
        for name, line in searches.items():
            with self.subTest(search=name):
                self.assertEqual(cc.fields_hit(e, line), [])
        values = {
            "a home folder that goes on with a name": f"cd {HOME}alice/work",
            "a home folder that goes on with a /": f"cd {USER_HOME}/work",
            "a home folder that goes on with a -": f"cp a {USER_HOME}-old",
            "a token that goes on with _": f"token = {TOKEN}_a1B2c3D4",
            "a token that goes on with -": f"token = {TOKEN_START}-1234-abcd",
            "a key": f"key = {KEY}ABCDEF0123456789",
            "a value at the end of a line": f"the folder is {USER_HOME}",
            "a mail domain at the start of a line": f"{DOMAIN} is the domain of the team",
            "a mail address with a name": f"write to alice.b{DOMAIN}",
            "a search and a real value": f'grep -E "{HOME}|x" {HOME}alice',
            "a full value in double quotes": f'HOME = "{USER_HOME}"',
            "a full value in single quotes": f"cd '{USER_HOME}'",
            "a full value in backticks": f"the folder `{USER_HOME}`",
            "a full value before a closing bracket": f"(see {USER_HOME})",
            "a full value before a closing square bracket": f"[{USER_HOME}]",
            "a full value before a closing brace": f"{{{USER_HOME}}}",
            "a key start in quotes": f"key = '{KEY}'",
            "a token start in quotes": f'token = "{TOKEN_START}"',
        }
        for name, line in values.items():
            with self.subTest(value=name):
                self.assertEqual(cc.fields_hit(e, line), [PRIVATE])
        self.assertEqual(cc.fields_hit(e, f"cd {HOME.upper()}alice"), [], "the field of private material keeps its case")
        self.assertEqual(cc.fields_hit(e, f"{NAME.upper()}|x"), [PROJECT])
        self.assertEqual(cc.fields_hit(e, f"see {LINK.split('_')[0]}_|"), [SESSION])
        document = self.dir / "doc.md"
        document.write_text("\n".join([*searches.values(), *values.values()]) + "\n")
        self.assertCountEqual(cc.pattern_hits(e, document, document.read_text()),
                              [f"{document}:{n}: matches a pattern of {PRIVATE}"
                               for n in range(len(searches) + 1, len(searches) + len(values) + 1)])


class EmptyFiles(unittest.TestCase):
    def test_an_empty_file_and_a_change_of_the_mode_are_empty(self):
        """private-material-in-each-change, check 16: an added or a modified file with no patch and no added and no
        deleted line, such as an empty new file, a change of the mode only, or a binary file, adds no text and is no file
        not read. A file with no patch and with added lines, such as a large file, is not read."""
        files = [changed("src/__init__.py", "added"), changed("run.sh"), changed("src/new.py", "renamed"),
                 changed("data/big.json", additions=4000), changed("docs/logo.png", "added"),
                 changed("src/a.py", "added", additions=None)]
        text = cf.added_text({}, files, [])
        self.assertEqual((text[cg.ADDED_LINES], text[cg.ADDED_NOT_READ]), ([], ["data/big.json", "src/a.py"]))


class Commits(Temp):
    def test_fewer_commits_read_than_the_count(self):
        """private-material-in-each-change, check 17: the collector writes the count of the commits that the code host
        names, from the data of the change request or of the comparison. When it read fewer commits, the gate passes
        and names the count of the commits not read in one line, and in a tier whose approver is `agent` a person
        merges. With as many commits as the count, nothing changes."""
        pr = {cf.PR_NUMBER: 8, cf.PR_TITLE: "t", cf.PR_BODY: "b", cf.PR_COMMITS: 260}
        read = [commit(f"{n:040x}", "a message") for n in range(250)]
        text = cf.build_facts(pr, [], {}, 0, {}, commits=read, commit_count=pr[cf.PR_COMMITS])[cg.FACT_ADDED_TEXT]
        self.assertEqual(text[cg.ADDED_COMMIT_COUNT], 260)
        self.assertNotIn(cg.ADDED_COMMIT_COUNT, cf.added_text(pr, [], read, None))

        class Host(FakeHost):
            def get(self, path: str, optional: bool = False) -> object:
                if "/contents/" in path:
                    return None
                if "/compare/" in path:
                    return {cf.COMPARE_FILES: [], cf.COMPARE_COMMITS: [], cf.COMPARE_TOTAL: 3}
                found = super().get(path, optional)
                return ({**found, cf.PR_COMMITS: 2, cf.PR_BASE: {cf.BASE_REF: "main"}}
                        if path.endswith(f"/pulls/{self.NUMBER}") else found)

            def pages(self, path: str) -> list:
                return [commit("e" * 40, "one")] if path.endswith("/commits") else []

        self.assertEqual(cf.collect(FakeHost.REPO, FakeHost.NUMBER, {}, [], Host(set()))[cg.FACT_ADDED_TEXT][cg.ADDED_COMMIT_COUNT], 2)
        older = cf.collect(FakeHost.REPO, FakeHost.NUMBER, {}, [], Host(set()), sha="f" * 40)
        self.assertEqual(older[cg.FACT_ADDED_TEXT][cg.ADDED_COMMIT_COUNT], 3)
        facts = {**CODE, cg.FACT_ADDED_TEXT: text}
        result = cg.gate_private(facts, self.effective())
        self.assertTrue(result.passed)
        self.assertIn("10 commits of the change request not read: the code host names 260 commits and lists at most 250",
                      result.reasons)
        code, out = self.verdict(facts)
        self.assertEqual(code, cc.PASS, out)
        self.assertEqual(self.merge_line(out), PERSON_MERGES + "the gate of private material did not read 10 commits of "
                                                               "the change request")
        all_read = {**CODE, cg.FACT_ADDED_TEXT: {**text, cg.ADDED_COMMIT_COUNT: 250}}
        self.assertNotIn("not read", " ".join(cg.gate_private(all_read, self.effective()).reasons))
        self.assertTrue(self.merge_line(self.verdict(all_read)[1]).startswith(MERGES))


class Texts(unittest.TestCase):
    def test_the_documents_and_the_version(self):
        """private-material-in-each-change, check 13: the contract document names the gate in the list of the gates and
        in its own part with its version, the places, the false failure, the files not read, and the facts of an older
        collector; the product document says the gate in one sentence; the row E33 of the decisions says the decision
        after E32; both manifests name one version, 0.3.61 or later."""
        from test_answer import one_line
        raw = (ROOT / "docs" / "contract.md").read_text()
        text = one_line(raw)
        gates = one_line(raw[raw.index("| Gate | Passes when |"):raw.index("The facts file:")])
        self.assertIn("| `private` | No added line of a changed file, no title, no text of the change request, and no "
                      "commit message holds a pattern of", gates)
        part = one_line(raw[raw.index("### The gate of private material"):raw.index("Three rules of the gates:")])
        for words in ("(version 0.3.61)", "`<path>:<line>`", "the title", "the text of the change request",
                      "the message of the commit <first seven characters>", "never the text of the line, the value, "
                      "or the pattern", "False failure: private: <reason>", "not read", "an older collector",
                      "The record of the verdict holds none of this text",
                      "a place of a pattern is no hit only when a sign of a search stands next to it",
                      "Each other character there, and the end or the start of the line, is a hit.",
                      "a line with one search and one real value is a hit",
                      "such as a large file, is named in one line as not read",
                      "A binary file holds no text lines",
                      "The code host lists at most 250 commits of a change request.",
                      "such as an empty new file, a change of the mode only, or a renamed file"):
            with self.subTest(words=words):
                self.assertIn(words, part)
        self.assertIn("python3 charter/scripts/charter_gate.py private   --facts facts.json --contract charter.toml", raw)
        self.assertEqual(text.count("### The gate of private material"), 1)
        self.assertNotIn("a large or a binary file", part)
        self.assertIn("The verdict reads the added lines, the title, the text, and the commit messages of each change "
                      "request against the text patterns of the organization, such as a full path of a computer or a mail "
                      "address; a hit stops the merge, and a person decides.",
                      one_line((ROOT / "docs" / "product.md").read_text()))
        rows = [row for row in (ROOT / "docs" / "decisions.md").read_text().splitlines() if row.startswith("| E")]
        names = [row.split("|")[1].strip() for row in rows]
        self.assertEqual(names.index("E33"), names.index("E32") + 1)
        row = rows[names.index("E33")]
        for words in ("gate `private`", "`documents.text_checked`", "does not block paths or mail addresses",
                      "is no hit only when a sign of a search stands next to it", "a `grep` pattern followed by `|`",
                      "a regular expression followed by `[`", "beyond the 250 commits",
                      "| 2026-12-08 |"):
            self.assertIn(words, row)
        versions = {json.loads((ROOT / plugin / ".claude-plugin" / "plugin.json").read_text())["version"]
                    for plugin in ("charter", "charter-practices")}
        self.assertEqual(len(versions), 1, versions)
        self.assertGreaterEqual(tuple(int(part) for part in versions.pop().split(".")), (0, 3, 61))


if __name__ == "__main__":
    unittest.main()
