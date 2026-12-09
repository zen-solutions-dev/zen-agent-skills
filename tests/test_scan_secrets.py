"""Tests for scripts/scan-secrets.py, the `secret scan` gate (chore-0098).

Every credential below is assembled at runtime from parts, so this file never contains a
match for the patterns it tests and the gate stays clean over its own test.
"""
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "scan_secrets", REPO_ROOT / "scripts" / "scan-secrets.py")
ss = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ss)

SAMPLES = {
    "private key": "-----BEGIN RSA " + "PRIVATE KEY-----",
    "AWS access key id": "AK" + "IA" + "Q" * 16,
    "GitHub token": "gh" + "p_" + "a1" * 18,
    "GitHub fine-grained token": "github" + "_pat_" + "A" * 60,
    "Anthropic API key": "sk-" + "ant-" + "x" * 30,
    "OpenAI API key": "sk-" + "proj-" + "A" * 40,
    "Slack token": "xo" + "xb-" + "1234567890-abc",
    "Google API key": "AI" + "za" + "B" * 35,
    "Stripe live key": "sk" + "_live_" + "C" * 24,
}


def no_git(command, **_):
    raise FileNotFoundError("git")


class PatternTests(unittest.TestCase):
    def test_every_pattern_has_a_sample_that_it_finds(self):
        self.assertEqual({kind for kind, _ in ss.PATTERNS}, set(SAMPLES))
        for kind, sample in SAMPLES.items():
            with self.subTest(kind=kind):
                self.assertEqual([(1, kind)], ss.scan_text(f"token = {sample}\n"))

    def test_ordinary_prose_and_code_are_clean(self):
        text = ("The key is to ask: what does sk-ant mean here?\n"
                "AKIA is a prefix, and ghp_ alone is not a token.\n"
                "def ask_for_key(api_key): return api_key\n")
        self.assertEqual([], ss.scan_text(text))

    def test_an_allowed_line_is_skipped(self):
        line = f"example = {SAMPLES['GitHub token']}  # {ss.ALLOW_MARKER}\n"
        self.assertEqual([], ss.scan_text(line))


class ScanTests(unittest.TestCase):
    def test_a_planted_token_fails_the_gate_and_is_not_echoed(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "README.md").write_text(
                f"# x\n\nexport TOKEN={SAMPLES['Anthropic API key']}\n", encoding="utf-8")
            buf = io.StringIO()
            code = ss.main(root=Path(tmp), runner=no_git, out=buf, env={}, home=Path(tmp))
            self.assertEqual(1, code)
            self.assertIn("README.md:3: looks like a Anthropic API key", buf.getvalue())
            self.assertNotIn(SAMPLES["Anthropic API key"], buf.getvalue())

    def test_a_clean_tree_passes_and_says_what_it_scanned(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.md").write_text("nothing here\n", encoding="utf-8")
            Path(tmp, "b.bin").write_bytes(b"\0\1\2")
            buf = io.StringIO()
            self.assertEqual(0, ss.main(root=Path(tmp), runner=no_git, out=buf, env={},
                                        home=Path(tmp)))
            self.assertIn("Scanned 1 file(s)", buf.getvalue())
            self.assertIn("skipped 1 binary or oversized; 0 finding(s)", buf.getvalue())

    def test_the_tree_walk_skips_the_git_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, ".git").mkdir()
            Path(tmp, ".git", "config").write_text(SAMPLES["GitHub token"], encoding="utf-8")
            self.assertEqual([], ss.scan(Path(tmp), no_git)[0])

    def test_the_tree_walk_skips_the_checks_directory(self):
        # chore-0136: `run-checks.py` keeps failed gates' output under `.checks/`
        # (chore-0135), gitignored, so git's view never lists it; the no-git walk must not
        # either, or a kept log quoting a credential-shaped string fails the scan.
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, ".checks", "run").mkdir(parents=True)
            Path(tmp, ".checks", "run", "test-suite.log").write_text(
                SAMPLES["GitHub token"], encoding="utf-8")
            self.assertEqual([], ss.scan(Path(tmp), no_git)[0])

    def test_this_repository_is_clean(self):
        findings, scanned, _ = ss.scan()
        self.assertGreater(scanned, 0)
        self.assertEqual([], findings)


# Invented terms only (chore-0123): no real private name appears in this file. They are
# assembled from parts so that a term list holding them would not match this file either.
TERM_A = "Quill" + "feather Labs"
TERM_B = "zx-" + "orchard-internal"


class PrivateTermsTests(unittest.TestCase):
    """`--private-terms`, the `private terms` gate (chore-0123, retro R-304).

    Every test passes its own environment and home, so the developer's real term list,
    in `ZEN_PRIVATE_TERMS` or `~/.config/zen/private-terms`, is never read here.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.root = base / "repo"
        self.home = base / "home"
        self.root.mkdir()
        self.home.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def default_list(self, text):
        path = self.home / ".config" / "zen" / "private-terms"
        path.parent.mkdir(parents=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_terms(self, env=None, argv=("--private-terms",)):
        buf = io.StringIO()
        code = ss.main(list(argv), root=self.root, runner=no_git, out=buf,
                       env={} if env is None else env, home=self.home)
        return code, buf.getvalue()

    def test_no_term_list_passes_and_says_not_checked(self):
        Path(self.root, "a.md").write_text(f"{TERM_A}\n", encoding="utf-8")
        code, out = self.run_terms()
        self.assertEqual(0, code)
        self.assertIn("not checked: no term list", out)

    def test_a_clean_tree_passes_and_says_what_it_checked(self):
        self.default_list(f"{TERM_A}\n{TERM_B}\n")
        Path(self.root, "a.md").write_text("nothing private here\n", encoding="utf-8")
        Path(self.root, "b.bin").write_bytes(b"\0" + TERM_A.encode())
        code, out = self.run_terms()
        self.assertEqual(0, code, out)
        self.assertIn("Checked 1 file(s) against 2 private term(s)", out)
        self.assertIn("0 finding(s)", out)

    def test_a_planted_term_fails_naming_file_line_and_list_line_but_never_the_term(self):
        self.default_list(f"{TERM_A}\n\n{TERM_B}\n")
        Path(self.root, "docs").mkdir()
        Path(self.root, "docs", "plan.md").write_text(
            f"# Plan\n\nok\nAsk the {TERM_B} team first.\n", encoding="utf-8")
        code, out = self.run_terms()
        self.assertEqual(1, code)
        self.assertIn("docs/plan.md:4:", out)
        self.assertIn("line 3 of the term list", out)
        self.assertIn("1 finding(s)", out)
        for leaked in (TERM_A, TERM_B, TERM_B.lower(), "Ask the"):
            with self.subTest(leaked=leaked):
                self.assertNotIn(leaked, out)

    def test_a_term_matches_whatever_its_case(self):
        self.default_list(f"{TERM_A}\n")
        Path(self.root, "a.py").write_text(f"x = '{TERM_A.upper()}'\n", encoding="utf-8")
        code, out = self.run_terms()
        self.assertEqual(1, code)
        self.assertIn("a.py:1:", out)
        self.assertNotIn(TERM_A.upper(), out)

    def test_the_environment_variable_names_the_list_and_wins_over_the_default(self):
        self.default_list("nothing-in-the-tree\n")
        named = Path(self._tmp.name, "elsewhere.txt")
        named.write_text(f"{TERM_A}\n", encoding="utf-8")
        Path(self.root, "a.md").write_text(f"by {TERM_A}\n", encoding="utf-8")
        code, out = self.run_terms(env={ss.PRIVATE_TERMS_ENV: str(named)})
        self.assertEqual(1, code)
        self.assertIn(f"from {ss.PRIVATE_TERMS_ENV}", out)
        self.assertNotIn(str(named), out)

    def test_a_named_list_that_does_not_exist_could_not_run(self):
        code, out = self.run_terms(
            env={ss.PRIVATE_TERMS_ENV: str(Path(self._tmp.name, "gone.txt"))})
        self.assertEqual(2, code)
        self.assertIn("could not run", out)
        self.assertIn("does not exist", out)

    def test_an_empty_list_passes_and_says_not_checked(self):
        self.default_list("\n   \n")
        Path(self.root, "a.md").write_text("text\n", encoding="utf-8")
        code, out = self.run_terms()
        self.assertEqual(0, code)
        self.assertIn("not checked: the term list holds no terms", out)

    def test_the_report_never_prints_the_home_path(self):
        self.default_list(f"{TERM_A}\n")
        Path(self.root, "a.md").write_text("text\n", encoding="utf-8")
        _, out = self.run_terms()
        self.assertNotIn(str(self.home), out)
        self.assertIn("from ~/.config/zen/private-terms", out)

    def test_an_unknown_argument_could_not_run(self):
        code, out = self.run_terms(argv=("--nope",))
        self.assertEqual(2, code)
        self.assertIn("--private-terms", out)

    def test_a_list_saved_with_a_byte_order_mark_still_reads_its_first_term(self):
        # F1 (round 5 fixes): a list saved by an editor that writes a BOM must not lose
        # term 1 silently. Only term 1 is planted, so a lost term is a pass here.
        path = self.home / ".config" / "zen" / "private-terms"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"\xef\xbb\xbf" + f"{TERM_A}\n{TERM_B}\n".encode("utf-8"))
        Path(self.root, "a.md").write_text(f"by {TERM_A}\n", encoding="utf-8")
        code, out = self.run_terms()
        self.assertEqual(1, code, out)
        self.assertIn("a.md:1:", out)
        self.assertIn("line 1 of the term list", out)

    def assert_no_term_in_any_case(self, out, *terms):
        for term in terms:
            with self.subTest(leaked=term):
                self.assertNotIn(term.casefold(), out.casefold())

    def test_a_term_in_a_file_path_is_a_finding_shown_with_the_term_masked(self):
        # F2 (round 5 fixes) found a term in a path; bug-0131: the finding shows the path
        # with the term masked, so the owner can find the file and the term never prints.
        self.default_list(f"{TERM_A}\n{TERM_B}\n")
        Path(self.root, "docs", TERM_B).mkdir(parents=True)
        Path(self.root, "docs", TERM_B, "notes.md").write_text("clean text\n",
                                                                 encoding="utf-8")
        code, out = self.run_terms()
        self.assertEqual(1, code, out)
        self.assertIn("docs/***/notes.md: its path holds the private term on line 2 "
                      "of the term list", out)
        self.assertIn("1 finding(s)", out)
        self.assert_no_term_in_any_case(out, TERM_A, TERM_B)

    def test_a_term_in_the_path_of_a_skipped_binary_file_is_still_found(self):
        # F2: the contents of a binary are skipped, its path is not.
        self.default_list(f"{TERM_B}\n")
        Path(self.root, f"{TERM_B}-logo.png").write_bytes(b"\0\x89PNG")
        code, out = self.run_terms()
        self.assertEqual(1, code, out)
        self.assertIn("***-logo.png: its path holds the private term on line 1", out)
        self.assert_no_term_in_any_case(out, TERM_B)

    def test_a_content_finding_in_a_file_whose_path_holds_a_term_masks_the_term(self):
        self.default_list(f"{TERM_A}\n{TERM_B}\n")
        Path(self.root, f"{TERM_B}.md").write_text(f"ok\nby {TERM_A}\n", encoding="utf-8")
        code, out = self.run_terms()
        self.assertEqual(1, code, out)
        self.assertIn("***.md:2: holds the private term on line 1", out)
        self.assertIn("***.md: its path holds the private term on line 2", out)
        self.assertIn("2 finding(s)", out)
        self.assert_no_term_in_any_case(out, TERM_A, TERM_B)

    def test_a_term_in_path_and_content_in_another_case_than_the_list_is_masked(self):
        # bug-0131: matching ignores case, so masking must too. Two terms in one path,
        # each in a case the list does not use, and the first in the content as well.
        self.default_list(f"{TERM_A}\n{TERM_B}\n")
        folder = Path(self.root, "docs", TERM_A.upper())
        folder.mkdir(parents=True)
        Path(folder, f"from-{TERM_B.upper()}.md").write_text(
            f"ok\nsigned {TERM_A.lower()}\n", encoding="utf-8")
        code, out = self.run_terms()
        self.assertEqual(1, code, out)
        self.assertIn("docs/***/from-***.md: its path holds the private term on line 1", out)
        self.assertIn("docs/***/from-***.md: its path holds the private term on line 2", out)
        self.assertIn("docs/***/from-***.md:2: holds the private term on line 1", out)
        self.assertIn("3 finding(s)", out)
        self.assert_no_term_in_any_case(out, TERM_A, TERM_B)

    def test_a_term_twice_in_one_path_is_masked_at_each_occurrence(self):
        # chore-0136: kills "mask only the first occurrence".
        self.default_list("acme\n")
        Path(self.root, "docs", "acme").mkdir(parents=True)
        Path(self.root, "docs", "acme", "acme-notes.md").write_text("clean text\n",
                                                                    encoding="utf-8")
        code, out = self.run_terms()
        self.assertEqual(1, code, out)
        self.assertIn("docs/***/***-notes.md: its path holds the private term on line 1",
                      out)
        self.assert_no_term_in_any_case(out, "acme")

    def test_a_casefold_that_changes_length_before_a_match_masks_the_right_characters(self):
        # chore-0136: a sharp s casefolds to "ss", one character longer, so every later
        # position in the folded path is one past the original. Kills "drop the
        # casefold-to-original position mapping", which would mask "cme." instead.
        self.default_list("acme\n")
        Path(self.root, "ß-acme.md").write_text("clean text\n", encoding="utf-8")
        code, out = self.run_terms()
        self.assertEqual(1, code, out)
        self.assertIn("ß-***.md: its path holds the private term on line 1", out)
        self.assert_no_term_in_any_case(out, "acme")

    def test_a_could_not_run_message_never_echoes_a_term(self):
        # bug-0131: an exception's text can carry a path, and so a term.
        self.default_list(f"{TERM_B}\n")

        def broken(command, **_):
            raise ValueError(f"cannot list docs/{TERM_B.upper()}/notes.md")

        buf = io.StringIO()
        code = ss.main(["--private-terms"], root=self.root, runner=broken, out=buf,
                       env={}, home=self.home)
        out = buf.getvalue()
        self.assertEqual(2, code, out)
        self.assertIn("could not run: ValueError: cannot list docs/***/notes.md", out)
        self.assert_no_term_in_any_case(out, TERM_B)

    def test_the_default_mode_still_scans_for_credentials(self):
        self.default_list(f"{TERM_A}\n")
        Path(self.root, "a.md").write_text(f"{TERM_A}\n", encoding="utf-8")
        code, out = self.run_terms(argv=())
        self.assertEqual(0, code)
        self.assertIn("credential shape(s)", out)


class CredentialPathMaskingTests(unittest.TestCase):
    """bug-0134: the credential half masks a private term in the paths it prints.

    Every test passes its own environment and home, so the developer's real term list is
    never read here.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.root = base / "repo"
        self.home = base / "home"
        self.root.mkdir()
        self.home.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def default_list(self, data):
        path = self.home / ".config" / "zen" / "private-terms"
        path.parent.mkdir(parents=True)
        path.write_bytes(data.encode("utf-8") if isinstance(data, str) else data)
        return path

    def plant(self, *parts):
        path = Path(self.root, *parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"token = {SAMPLES['GitHub token']}\n".encode("utf-8"))
        return "/".join(parts)

    def run_scan(self, env=None, runner=no_git):
        buf = io.StringIO()
        code = ss.main(root=self.root, runner=runner, out=buf,
                       env={} if env is None else env, home=self.home)
        return code, buf.getvalue()

    def assert_no_term_in_any_case(self, out, *terms):
        for term in terms:
            with self.subTest(leaked=term):
                self.assertNotIn(term.casefold(), out.casefold())

    def test_a_credential_in_a_path_holding_a_term_is_reported_with_the_term_masked(self):
        self.default_list(f"{TERM_A}\n{TERM_B}\n")
        self.plant("docs", TERM_B.upper(), "notes.md")
        code, out = self.run_scan()
        self.assertEqual(1, code, out)
        self.assertIn("docs/***/notes.md:1: looks like a GitHub token", out)
        self.assertIn("1 finding(s)", out)
        self.assert_no_term_in_any_case(out, TERM_A, TERM_B)

    def test_with_no_term_list_a_finding_path_prints_verbatim(self):
        rel = self.plant("docs", TERM_B, "notes.md")
        code, out = self.run_scan()
        self.assertEqual(1, code, out)
        self.assertIn(f"{rel}:1: looks like a GitHub token", out)
        self.assertNotIn("withheld", out)

    def test_a_list_that_cannot_be_read_withholds_the_path_but_still_reports(self):
        # Not UTF-8: a lone 0xff byte before the terms. Its contents must not print.
        malformed = b"\xff" + f"{TERM_A}\n{TERM_B}\n".encode("utf-8")
        cases = {
            "named list missing": ({ss.PRIVATE_TERMS_ENV: str(Path(self._tmp.name, "gone"))},
                                   None, "does not exist"),
            "default list not UTF-8": ({}, malformed, "could not be read"),
        }
        for label, (env, data, reason) in cases.items():
            with self.subTest(label):
                if data is not None:
                    self.default_list(data)
                rel = self.plant("docs", TERM_B, "notes.md")
                code, out = self.run_scan(env=env)
                self.assertEqual(1, code, out)
                self.assertIn(":1: looks like a GitHub token", out)
                self.assertIn("withheld", out)
                self.assertIn(reason, out)
                self.assertIn("1 finding(s)", out)
                self.assertNotIn(rel, out)
                self.assertNotIn("notes.md", out)
                self.assertNotIn(self._tmp.name, out)
                self.assert_no_term_in_any_case(out, TERM_A, TERM_B)

    def test_a_broken_list_does_not_disturb_a_clean_run(self):
        Path(self.root, "a.md").write_text("nothing here\n", encoding="utf-8")
        code, out = self.run_scan(env={ss.PRIVATE_TERMS_ENV: str(Path(self._tmp.name, "x"))})
        self.assertEqual(0, code, out)
        self.assertNotIn("withheld", out)
        self.assertNotIn("could not", out)

    def test_a_term_in_a_could_not_run_message_is_masked(self):
        self.default_list(f"{TERM_B}\n")

        def broken(command, **_):
            raise ValueError(f"cannot list docs/{TERM_B.upper()}/notes.md")

        code, out = self.run_scan(runner=broken)
        self.assertEqual(2, code, out)
        self.assertIn("could not run: ValueError: cannot list docs/***/notes.md", out)
        self.assert_no_term_in_any_case(out, TERM_B)

    def test_a_could_not_run_message_is_withheld_when_the_list_cannot_be_read(self):
        def broken(command, **_):
            raise ValueError(f"cannot list docs/{TERM_B}/notes.md")

        code, out = self.run_scan(
            env={ss.PRIVATE_TERMS_ENV: str(Path(self._tmp.name, "gone"))}, runner=broken)
        self.assertEqual(2, code, out)
        self.assertIn("could not run: ValueError", out)
        self.assertIn("does not exist", out)
        self.assertNotIn("notes.md", out)
        self.assert_no_term_in_any_case(out, TERM_B)

    def test_any_failure_reading_the_list_withholds_rather_than_crashing(self):
        # chore-0140: not only CannotRun. Whatever reading the list raises, the paths and
        # the could-not-run text are withheld, and the exception's own text, which may
        # carry the list's path, is never printed.
        self.default_list(f"{TERM_B}\n")

        def unexpected(env, home):
            raise RuntimeError(f"failed at {self._tmp.name}/{TERM_B}")

        def broken(command, **_):
            raise ValueError(f"cannot list docs/{TERM_B}/notes.md")

        with mock.patch.object(ss, "term_list", side_effect=unexpected):
            with self.subTest("a finding"):
                rel = self.plant("docs", TERM_B, "notes.md")
                code, out = self.run_scan()
                self.assertEqual(1, code, out)
                self.assertIn(":1: looks like a GitHub token", out)
                self.assertIn("withheld", out)
                self.assertIn("1 finding(s)", out)
                self.assertNotIn(rel, out)
                self.assertNotIn(self._tmp.name, out)
                self.assertNotIn("Traceback", out)
                self.assert_no_term_in_any_case(out, TERM_B)
            with self.subTest("a could-not-run message"):
                code, out = self.run_scan(runner=broken)
                self.assertEqual(2, code, out)
                self.assertIn("could not run: ValueError", out)
                self.assertIn("withheld", out)
                self.assertNotIn("notes.md", out)
                self.assertNotIn(self._tmp.name, out)
                self.assert_no_term_in_any_case(out, TERM_B)


if __name__ == "__main__":
    unittest.main()
