"""Tests for scripts/run-checks.py, the committed acceptance command (feat-0045).

Derived from docs/spec/cloud-executable.md, S-001 to S-007.

The aggregation branches are exercised with a stubbed gate table and a stubbed runner.
That is the lowest faithful layer for them: making a real gate fail on demand would mean
breaking a real script, and making one unrunnable would mean deleting one. The stub makes
both deterministic, and what is under test is the aggregation, not the gates themselves.

The two branches that a stub could not prove honestly are tested against real artifacts
instead: S-004's filesystem claim, and S-005's claim about a checked-in workflow file.
"""
import importlib.util
import io
import os
import json
import platform
import re
import shutil
import stat
import tempfile
import tokenize
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent

# Loaded by path: the filename has a hyphen, so it is not importable as a module name.
# Mirrors how the other script tests in this suite reach their subject.
_spec = importlib.util.spec_from_file_location(
    "run_checks", REPO_ROOT / "scripts" / "run-checks.py")
rc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rc)

# A run directory for tests that read the gate set's shape (bug-0133). `gates()` only
# names it; nothing here creates it, which is the property `main()` keeps for itself.
PINNED_RUN = REPO_ROOT / ".tmp" / "zen-runs" / "run-pinned"
PINNED_INSTALL = ["--home", str(PINNED_RUN / "home"),
                  "--record", str(PINNED_RUN / "record.json")]


class _Done:
    def __init__(self, returncode, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def stub_runner(outcomes):
    """A subprocess.run stand-in driven by a {command-tail: outcome} mapping.

    An outcome is an int return code, or an exception instance to raise.
    """
    calls = []

    def run(command, cwd=None, capture_output=False, text=False):
        calls.append(command)
        key = command[-1]
        outcome = outcomes.get(key, 0)
        if isinstance(outcome, Exception):
            raise outcome
        return _Done(outcome, stdout=f"output of {key}")

    run.calls = calls
    return run


def gate(name, tail, cleanup_tail=None):
    """A stub gate whose command names no script file.

    The `-c` form matters: `_script_of` treats a bare second element as a path and marks
    the gate unrunnable when it does not exist, which is correct for real gates and would
    make every stub here unrunnable regardless of the outcome being tested.
    """
    return rc.Gate(name, [["py", "-c", tail]],
                   cleanup=["py", "-c", cleanup_tail] if cleanup_tail else None)


class GateSetTests(unittest.TestCase):
    """The gate set itself, pinned.

    This test is deliberately a second source of truth. The obvious guard, comparing the
    table against the steps in checks.yml, cannot work: S-005 replaces those seven steps
    with one call to this command, so after that change there is nothing left there to
    compare against. Without a pinned list, a gate quietly deleted from run-checks.py
    would narrow what CI checks and nothing would notice, which is strictly worse than
    the situation this command was written to fix.
    """

    # The full shape of every gate, with the interpreter dropped because sys.executable
    # varies by host. Names alone are not enough: the first version of this pinned
    # (name, commands[0][-1]), and independent verification showed that swapping a gate's
    # script for a different one with the same trailing token survived, as did deleting
    # the install cycle's SECOND run, which is the entire idempotence proof. Both are
    # exactly the "silently narrowing what is checked" the criterion names, so the pin
    # now covers every command and the cleanup.
    EXPECTED = [
        ("lint skills",
         [["scripts/validate-skills.py"]],
         None),
        ("test suite",
         [["-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"]],
         None),
        ("backlog",
         [[".quests/validate.py", "--strict"]],
         None),
        ("adapters dry run",
         [["scripts/build-adapters.py", "--dry-run"]],
         None),
        # Added by feat-0079: the committed marketplace must match what would be generated.
        ("plugin tree",
         [["scripts/build-adapters.py", "--marketplace", "--check"]],
         None),
        ("install dry run",
         [["scripts/install.py", "--dry-run", *PINNED_INSTALL]],
         None),
        # `--with-hooks` added by chore-0067. The cleanup deliberately does not carry it:
        # `install.py`'s uninstall branch returns before it ever reads the flag, and the
        # reversal is driven by the recorded manifest entry instead.
        ("install cycle",
         [["scripts/install.py", "--with-hooks", *PINNED_INSTALL],
          ["scripts/install.py", "--with-hooks", *PINNED_INSTALL]],
         ["scripts/install.py", "--uninstall", *PINNED_INSTALL]),
        ("doc links",
         [[".quests/validate.py", "--links", "*.md", ".github/**/*.md", "docs/**/*.md"]],
         None),
        # Added by chore-0049. The doc-links gate above resolves a link's path; a matrix
        # cites a symbol, a test name, or a quoted phrase, none of which is a path.
        ("matrix citations",
         [["scripts/check-citations.py"]],
         None),
        # Added by chore-0072, and the first gate whose work is a callable rather than a
        # subprocess, so it pins as no commands and no cleanup. The empty list is not the
        # whole shape, which is why the test below asserts the callable separately: a gate
        # that lost its `check` would pin identically and do nothing.
        ("roadmap bookkeeping",
         [],
         None),
        # Added by feat-0103 (retro R-204): a callable that warns and never fails.
        ("changelog lines",
         [],
         None),
        # Added by feat-0103 (E9): the router and the catalog name every skill.
        ("skill listings",
         [],
         None),
        # Added by chore-0098 (retro R-008): runs on every change, docs-only ones included.
        ("secret scan",
         [["scripts/scan-secrets.py"]],
         None),
        # Added by chore-0123 (retro R-304): a term list kept outside the repository.
        ("private terms",
         [["scripts/scan-secrets.py", "--private-terms"]],
         None),
        # Added by chore-0123 (retro R-305): VERSION has its changelog section.
        ("release metadata",
         [["scripts/release.py", "--check"]],
         None),
    ]

    @staticmethod
    def _shape(gate_):
        return (gate_.name,
                [command[1:] for command in gate_.commands],
                gate_.cleanup[1:] if gate_.cleanup else None)

    def test_the_gate_set_is_present_ordered_and_complete(self):
        # Renamed by chore-0049 from `test_the_seven_gates_are_...`. The gate set is open
        # and the eighth gate landed in that task, so a name carrying a count was already
        # false of the thing it pins. That is the same count-shaped staleness the
        # cloud-executable `Gate set` element was amended to remove on the same date, and
        # a test name is read far more often than the list beneath it.
        actual = [self._shape(g) for g in rc.gates(PINNED_RUN)]
        self.assertEqual(self.EXPECTED, actual,
                         "the gate set changed; if that was deliberate, update this list "
                         "and checks.yml's expectations together")

    def test_the_roadmap_gate_is_a_callable_and_not_an_empty_gate(self):
        # The pin above records `roadmap bookkeeping` as carrying no commands, which is
        # also exactly what a gate whose `check` was deleted would look like. This is the
        # half of its shape the pin cannot express.
        roadmap = next(g for g in rc.gates(PINNED_RUN) if g.name == "roadmap bookkeeping")
        self.assertEqual([], roadmap.commands)
        self.assertTrue(callable(roadmap.check),
                        "an empty command list with no check is a gate that never runs")

    def test_no_gate_carries_both_commands_and_a_check(self):
        # Two gate kinds, and `run_gate` dispatches on the check first, so a gate carrying
        # both would silently never run its commands.
        for gate_ in rc.gates(PINNED_RUN):
            with self.subTest(gate=gate_.name):
                self.assertFalse(gate_.commands and gate_.check is not None,
                                 "a gate carries commands or a check, never both")

    def test_the_install_cycle_runs_twice_to_prove_idempotence(self):
        # Called out separately from the pin above because it is the one duplicate in the
        # table and reads like a copy-paste mistake to anyone tidying up. Re-running the
        # install is what proves a second run recognises its own targets rather than
        # reporting a conflict against its own work (install.md S-003).
        cycle = next(g for g in rc.gates(PINNED_RUN) if g.name == "install cycle")
        self.assertEqual(2, len(cycle.commands),
                         "the second install run is the idempotence proof, not a typo")
        self.assertEqual(cycle.commands[0], cycle.commands[1])

    def test_only_the_install_cycle_cleans_up_after_itself(self):
        # The cleanup is what makes S-004 hold when a gate fails midway. If another gate
        # grows one, that is a design change worth noticing rather than absorbing.
        with_cleanup = [g.name for g in rc.gates(PINNED_RUN) if g.cleanup is not None]
        self.assertEqual(["install cycle"], with_cleanup)

    def test_the_install_cycle_reverses_what_it_placed(self):
        cycle = next(g for g in rc.gates(PINNED_RUN) if g.name == "install cycle")
        self.assertIn("--uninstall", cycle.cleanup)
        self.assertEqual(PINNED_INSTALL, cycle.cleanup[-4:],
                         "the uninstall must name the same home and record as the installs")

    def test_without_a_run_directory_the_install_gates_cannot_run(self):
        # bug-0133: `gates()` makes nothing, so with no directory from `main()` the
        # install gates are refused rather than pointed at a shared default.
        for gate_ in rc.gates():
            if gate_.name in ("install dry run", "install cycle"):
                with self.subTest(gate=gate_.name):
                    status, output, _ = rc.run_gate(gate_, runner=lambda *a, **k: 1 / 0)
                    self.assertEqual("unrunnable", status)
                    self.assertIn("could not run: no per-run directory", output)

    def test_the_install_cycle_exercises_the_hook_placement_path(self):
        # Called out separately from the pin above for the same reason the duplicate run
        # is: the flag reads like something to drop when tidying, and dropping it costs
        # more than it looks. `.agents/hooks/` is the only module the kit runs inside an
        # adopter's session, and before chore-0067 its placement path ran on none of the
        # six CI cells: `grep -n with-hooks scripts/run-checks.py` returned nothing.
        #
        # The component tests in tests/test_install.py cover placement in-process and in
        # copy mode; this gate is what covers it through the real CLI in whichever mode
        # the platform defaults to, which is symlink on macOS and Linux.
        cycle = next(g for g in rc.gates(PINNED_RUN) if g.name == "install cycle")
        for command in cycle.commands:
            with self.subTest(command=command):
                self.assertIn("--with-hooks", command,
                              "the hooks module ships untested on every cell without it")
        self.assertNotIn("--with-hooks", cycle.cleanup,
                         "reversal is driven by the manifest entry, not by the flag")


class AggregationTests(unittest.TestCase):
    """S-001 to S-003: what the exit code means."""

    def test_every_gate_runs_and_all_passing_exits_zero(self):
        # S-001.
        stub = stub_runner({})
        buf = io.StringIO()
        code = rc.run_all([gate("a", "one"), gate("b", "two")], stub, buf)
        self.assertEqual(0, code)
        self.assertEqual(2, len(stub.calls), "every gate must run")
        self.assertIn("ok", buf.getvalue())

    def test_a_failing_gate_does_not_stop_the_ones_after_it(self):
        # S-002. The load-bearing half: an unattended agent gets one round trip, so a
        # report truncated at the first failure costs it another.
        stub = stub_runner({"one": 1})
        buf = io.StringIO()
        code = rc.run_all([gate("a", "one"), gate("b", "two")], stub, buf)
        self.assertEqual(1, code)
        self.assertEqual(2, len(stub.calls),
                         "the gate after a failure must still run")
        out = buf.getvalue()
        self.assertIn("failed", out)
        self.assertIn("output of one", out, "the failing gate's own output is reported")

    def test_a_gate_that_cannot_run_outranks_one_that_failed(self):
        # S-003. Both branches present at once, so precedence is actually exercised
        # rather than inferred from two separate single-branch runs.
        stub = stub_runner({"one": 1, "two": FileNotFoundError("no such script")})
        buf = io.StringIO()
        code = rc.run_all([gate("a", "one"), gate("b", "two")], stub, buf)
        self.assertEqual(2, code, "could-not-run must outrank failed")
        self.assertIn("unrunnable", buf.getvalue())

    def test_an_unrunnable_gate_is_not_reported_as_failed(self):
        # The distinction is the whole point of the third exit code: "the report is
        # incomplete" is a different claim from "the change is bad".
        stub = stub_runner({"one": OSError("interpreter could not start")})
        buf = io.StringIO()
        rc.run_all([gate("a", "one")], stub, buf)
        out = buf.getvalue()
        self.assertIn("unrunnable", out)
        self.assertIn("0 passed, 0 failed, 1 could not run", out)

    def test_cleanup_runs_even_when_the_gate_failed(self):
        # S-004's mechanism. A run that fails midway must not leave a populated
        # throwaway home behind.
        stub = stub_runner({"install": 1})
        buf = io.StringIO()
        rc.run_all([gate("cycle", "install", cleanup_tail="uninstall")], stub, buf)
        self.assertIn(["py", "-c", "uninstall"], stub.calls,
                      "the reversal must run even after the gate failed")

    def test_a_failed_cleanup_is_reported_without_masking_the_result(self):
        stub = stub_runner({"uninstall": 1})
        buf = io.StringIO()
        code = rc.run_all([gate("cycle", "install", cleanup_tail="uninstall")], stub, buf)
        self.assertEqual(0, code, "a cleanup failure says nothing about the change")
        self.assertIn("cleanup did not complete", buf.getvalue())


class CoverageReportTests(unittest.TestCase):
    """S-001 and S-002, the passing half (bug-0045): a gate reports what it covered.

    S-001 requires every gate to be "named in the output with its own outcome" and S-002
    requires a failing gate to be "named with its output". Neither says what a *passing*
    gate carries, and the answer used to be one status word: `run_all()` collected every
    gate's output and appended it only `if status != "ok"`. Measured 2026-08-22 over a
    copy of this repository with the skills, the tests, and the task files removed, six
    of the seven gates exited 0 having examined nothing and the report was byte-identical
    to a full clean run.

    The tests below assert the *property* rather than any gate's current wording, as
    bug-0045 required, so a gate rewording its summary line does not break them.
    """

    @staticmethod
    def _runner(outputs):
        """A subprocess.run stand-in returning a chosen (returncode, stdout) per tail."""
        def run(command, cwd=None, capture_output=False, text=False):
            code, text_out = outputs[command[-1]]
            return _Done(code, stdout=text_out)
        return run

    def _report(self, gates_, outputs):
        buf = io.StringIO()
        code = rc.run_all(gates_, self._runner(outputs), buf)
        return code, buf.getvalue()

    @staticmethod
    def _coverage_of(report, name):
        """The line the report puts directly beneath a named gate's status line."""
        pattern = re.compile(
            r"^(ok|failed|unrunnable)\s+" + re.escape(name) + r"(\s+\(cleanup.*)?$")
        lines = report.splitlines()
        for index, line in enumerate(lines):
            if pattern.match(line):
                return lines[index + 1].strip()
        raise AssertionError(f"{name} is not named in the report:\n{report}")

    def test_a_passing_run_differs_when_a_gate_reports_different_coverage(self):
        # The property, with two injected gates whose outputs differ only in the count.
        # Asserted by comparing the two coverage lines to each other rather than to a
        # fixed string, so nothing here has to be edited when a gate rewords its summary.
        full = "walking the tree\nChecked 20 skill(s): 0 error(s), 0 warning(s)."
        empty = "walking the tree\nChecked 0 skill(s): 0 error(s), 0 warning(s)."
        code, report = self._report(
            [gate("full scope", "one"), gate("empty scope", "two")],
            {"one": (0, full), "two": (0, empty)})
        self.assertEqual(0, code, "both gates passed, so the exit code is unchanged")
        self.assertNotEqual(self._coverage_of(report, "full scope"),
                            self._coverage_of(report, "empty scope"),
                            "two gates that covered different amounts must not read alike")

    def test_two_passing_runs_over_different_scopes_are_not_byte_identical(self):
        # The same property stated end to end over the whole report, which is the form
        # the defect took: a run over an empty tree printed the bytes of a clean run.
        gates_ = [gate("a", "one")]
        _, full = self._report(gates_, {"one": (0, "Checked 155 task files.")})
        _, empty = self._report(gates_, {"one": (0, "Checked 0 task files.")})
        self.assertNotEqual(full, empty)

    def test_a_passing_gate_carries_a_coverage_line_at_all(self):
        # The branch the old code excluded outright, named directly so its removal is
        # not something a wording change could quietly undo.
        _, report = self._report([gate("a", "one")], {"one": (0, "Checked 9 documents.")})
        self.assertEqual("Checked 9 documents.", self._coverage_of(report, "a"))

    def test_a_gate_that_examined_nothing_says_so_instead_of_only_ok(self):
        # `validate-skills.py`, `install.py`, and `build-adapters.py` all print this
        # sentence over an empty tree and exit 0. It carries no digit, so it is the
        # fallback rather than the count rule that has to surface it.
        _, report = self._report([gate("a", "one")],
                                 {"one": (0, "No skills found under /x/skills.")})
        self.assertEqual("No skills found under /x/skills.",
                         self._coverage_of(report, "a"))

    def test_a_trailing_status_word_does_not_displace_the_count_before_it(self):
        # unittest's own output shape, and the reason the rule is not simply "the last
        # non-blank line": its final line is a bare `OK`, byte-identical over 482 tests
        # and over zero, which is the exact failure this whole class exists to remove.
        output = ("-" * 70 + "\nRan 482 tests in 8.395s\n\nOK\n")
        _, report = self._report([gate("a", "one")], {"one": (0, output)})
        self.assertEqual("Ran 482 tests in 8.395s", self._coverage_of(report, "a"))

    def test_the_addition_is_one_line_per_gate_not_the_whole_output(self):
        # bug-0045's stated risk: a report so long that the tally at the bottom stops
        # being read would be a worse outcome than the terseness it replaced.
        output = "\n".join(f"detail line {n}" for n in range(50)) + "\nChecked 7 things."
        _, report = self._report([gate("a", "one")], {"one": (0, output)})
        self.assertNotIn("detail line 0", report,
                         "a passing gate's whole output must not be dumped")
        head = report.split("\n\n")[0].splitlines()
        self.assertEqual(2, len(head),
                         "a gate contributes its status line and exactly one more")

    def test_a_multi_command_gate_reports_its_last_commands_count(self):
        # The `install cycle` gate runs `install.py` twice, so "the last count" there is
        # the re-install's. That is the right one to show: the second run is the
        # idempotence proof, the one that has to recognise its own targets rather than
        # report a conflict against its own work. The stated limitation is that one line
        # cannot show the two runs disagreeing, which the exit code would not catch
        # either, since both runs returning 0 is the whole of the gate's verdict.
        two_runs = rc.Gate("cycle", [["py", "-c", "first"], ["py", "-c", "second"]])
        _, report = self._report(
            [two_runs],
            {"first": (0, "Done: placed 18 skill(s)."),
             "second": (0, "Done: re-placed 18 skill(s).")})
        self.assertEqual("Done: re-placed 18 skill(s).",
                         self._coverage_of(report, "cycle"))

    def test_the_failure_branch_still_shows_the_gates_full_output(self):
        # Unchanged by bug-0045, and pinned here because the coverage line is a summary
        # and a failing gate's detail is the thing that gets acted on.
        output = "first\nsecond\nChecked 3 things.\nfourth"
        code, report = self._report([gate("a", "one")], {"one": (1, output)})
        self.assertEqual(1, code)
        self.assertIn("----- a: failed -----", report)
        for line in output.splitlines():
            self.assertIn(line, report)

    def test_the_could_not_run_branch_still_shows_its_full_output(self):
        # Run for real rather than stubbed, for the reason RealSubprocessTests gives:
        # subprocess does not raise for a missing script, so a stub of this branch tests
        # the assumption instead of the behaviour.
        missing = rc.Gate("missing", [[rc.PY, "scripts/does-not-exist.py"]])
        buf = io.StringIO()
        code = rc.run_all([missing], out=buf)
        report = buf.getvalue()
        self.assertEqual(2, code)
        self.assertIn("----- missing: unrunnable -----", report)
        self.assertIn("scripts/does-not-exist.py does not exist",
                      self._coverage_of(report, "missing"))


class CoverageLineRuleTests(unittest.TestCase):
    """`coverage_line()` on its own: which line, and what happens when there is none."""

    def test_the_last_line_carrying_a_count_is_chosen(self):
        self.assertEqual(
            "Checked 155 task files: 0 error(s), 0 warning(s).",
            rc.coverage_line("reading .quests\n"
                             "Checked 155 task files: 0 error(s), 0 warning(s).\n"))

    def test_a_later_line_without_a_count_does_not_win(self):
        # Both install gates end on `install.py`'s "Run ... --check" advice, which says
        # nothing about what was placed.
        output = ("Done: profile 'spine', 18 of 20 skill(s) x 2 tool(s).\n"
                  "Run `python scripts/install.py --check` to compare an installed set.\n")
        self.assertEqual("Done: profile 'spine', 18 of 20 skill(s) x 2 tool(s).",
                         rc.coverage_line(output))

    def test_output_with_no_digits_anywhere_falls_back_to_its_last_line(self):
        self.assertEqual("No skills found under /x/skills.",
                         rc.coverage_line("scanning\nNo skills found under /x/skills.\n"))

    def test_a_silent_gate_is_named_as_silent_rather_than_left_blank(self):
        # A blank second line would read as a formatting glitch; this reads as a fact.
        self.assertEqual("(no output)", rc.coverage_line(""))
        self.assertEqual("(no output)", rc.coverage_line("   \n\n\t\n"))


class RealSubprocessTests(unittest.TestCase):
    """The branches that a stub got wrong, exercised against real subprocesses.

    These exist because the stubbed version of `test_a_gate_that_cannot_run_outranks_one
    _that_failed` passed while the real behaviour was different. The stub raised
    FileNotFoundError because that is what the code expected; subprocess does not raise
    for a missing script at all. Every branch below therefore runs a real process, and
    the cost of being slower than the stubbed tests is the point of them.
    """

    def test_a_missing_script_is_unrunnable_not_failed(self):
        # The realistic cause of a gate that cannot run, and the one the stub hid:
        # subprocess.run([python, "gone.py"]) starts the interpreter fine and exits
        # non-zero, so without an explicit check this reports `failed` at exit 1.
        missing = rc.Gate("missing", [[rc.PY, "scripts/does-not-exist.py"]])
        buf = io.StringIO()
        code = rc.run_all([missing], out=buf)
        self.assertEqual(2, code)
        self.assertIn("unrunnable", buf.getvalue())
        self.assertIn("does not exist", buf.getvalue())

    def test_unrunnable_outranks_failed_for_real(self):
        missing = rc.Gate("missing", [[rc.PY, "scripts/does-not-exist.py"]])
        failing = rc.Gate("failing", [[rc.PY, "-c", "import sys; sys.exit(1)"]])
        buf = io.StringIO()
        self.assertEqual(2, rc.run_all([missing, failing], out=buf))

    def test_a_real_failure_exits_one_and_later_gates_still_run(self):
        failing = rc.Gate("failing", [[rc.PY, "-c", "import sys; sys.exit(1)"]])
        passing = rc.Gate("passing", [[rc.PY, "-c", "print('fine')"]])
        buf = io.StringIO()
        self.assertEqual(1, rc.run_all([failing, passing], out=buf))
        self.assertIn("ok          passing", buf.getvalue())

    def test_a_module_command_is_not_mistaken_for_a_missing_script(self):
        # `-m unittest` names no file. Treating "-m" as a path would make the real test
        # suite gate permanently unrunnable, which is the inverse defect.
        module = rc.Gate("module", [[rc.PY, "-c", "print('ran')"]])
        buf = io.StringIO()
        self.assertEqual(0, rc.run_all([module], out=buf))

    def test_every_real_gate_names_a_script_that_exists(self):
        # Guards the whole table against the same class: a gate whose script was renamed
        # would report unrunnable at exit 2 on every run.
        for g in rc.gates(PINNED_RUN):
            for command in g.commands + ([g.cleanup] if g.cleanup else []):
                script = rc._script_of(command)
                if script is not None:
                    with self.subTest(gate=g.name, script=script):
                        self.assertTrue((REPO_ROOT / script).exists(),
                                        f"{g.name} names a script that does not exist")


class ReleaseMetadataGateTests(unittest.TestCase):
    """chore-0123 (retro R-305): the gate fails when VERSION has no changelog section.

    The real gate's own command, run as a real subprocess, pointed at a fixture tree with
    `--root` so the real repository's VERSION and CHANGELOG.md are never the subject.
    """

    CHANGELOG = ("# Changelog\n\n## Releases\n\n### Unreleased\n\n"
                 "### v0.1.0 (2026-07-29)\n\nFirst release.\n\n## Task log\n")

    def _run_against(self, version):
        real = next(g for g in rc.gates(PINNED_RUN) if g.name == "release metadata")
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "VERSION").write_bytes(f"{version}\n".encode("utf-8"))
            Path(tmp, "CHANGELOG.md").write_bytes(self.CHANGELOG.encode("utf-8"))
            probe = rc.Gate(real.name, [real.commands[0] + ["--root", tmp]])
            return rc.run_gate(probe)

    def test_a_version_with_no_changelog_section_fails_the_gate(self):
        status, output, _ = self._run_against("0.2.0")
        self.assertEqual("failed", status, output)
        self.assertIn("no '### v0.2.0' section", output)

    def test_a_version_with_its_section_passes_the_gate(self):
        status, output, _ = self._run_against("0.1.0")
        self.assertEqual("ok", status, output)
        self.assertIn("has a section for v0.1.0", output)


class HermeticHomeTests(unittest.TestCase):
    """R-001 (feat-0094): the test gate runs with a home that is not anyone's real home.

    `docs/reviews/2026-11-retro-pr-108.md` R-001: thirty tests read the real home through
    the hook under test, so they failed on the maintainer's machine, which has a
    `~/.claude/CLAUDE.md`, and passed on all six CI cells, whose homes hold none. The test
    files were fixed by `chore-0097`; this is the guard for the next one. The scratch home
    is seeded with decoy instruction files, so a test that reads the real home sees them in
    CI too and fails there the same way it would on a person's machine.

    Real subprocesses throughout, for the reason `RealSubprocessTests` gives: what matters
    is the environment a child process actually receives.
    """

    PROBE = ("import os, json; print(json.dumps({k: os.environ.get(k) for k in "
             "('HOME', 'USERPROFILE', 'XDG_CONFIG_HOME')}))")

    def _hermetic(self, code):
        return rc.Gate("probe", [[rc.PY, "-c", code]], hermetic_home=True)

    def test_the_test_suite_gate_is_hermetic(self):
        suite = [g for g in rc.gates(PINNED_RUN) if g.name == "test suite"]
        self.assertEqual(len(suite), 1)
        self.assertTrue(suite[0].hermetic_home)

    def test_every_home_variable_points_at_one_scratch_directory(self):
        status, output, _ = rc.run_gate(self._hermetic(self.PROBE))
        self.assertEqual(status, "ok", output)
        seen = json.loads(output.strip().splitlines()[-1])
        real = str(Path.home())
        self.assertEqual(seen["HOME"], seen["USERPROFILE"])
        self.assertNotEqual(seen["HOME"], real)
        self.assertEqual(Path(seen["XDG_CONFIG_HOME"]), Path(seen["HOME"]) / ".config")

    def test_the_scratch_home_holds_the_decoys(self):
        code = ("import os, pathlib; h = pathlib.Path(os.environ['HOME']); "
                "print(sorted(str(p.relative_to(h)).replace(os.sep, '/') "
                "for p in h.rglob('*') if p.is_file()))")
        status, output, _ = rc.run_gate(self._hermetic(code))
        self.assertEqual(status, "ok", output)
        for decoy in (".claude/CLAUDE.md", ".claude/settings.json", "AGENTS.md"):
            with self.subTest(decoy=decoy):
                self.assertIn(decoy, output)

    def test_a_test_that_reads_the_real_home_fails_under_the_gate(self):
        # The constructed bad input: a check that assumes the home holds no CLAUDE.md, the
        # assumption chore-0097's thirty tests made. Under the hermetic gate it fails
        # wherever it runs, which is the property R-001 asks for.
        code = ("import pathlib, sys; "
                "sys.exit(1 if (pathlib.Path.home() / '.claude' / 'CLAUDE.md').exists() else 0)")
        status, _, _ = rc.run_gate(self._hermetic(code))
        self.assertEqual(status, "failed")

    def test_the_scratch_home_is_removed_afterwards(self):
        status, output, _ = rc.run_gate(self._hermetic(
            "import os; print(os.environ['HOME'])"))
        self.assertEqual(status, "ok", output)
        self.assertFalse(Path(output.strip().splitlines()[-1]).exists())

    def test_the_hermetic_environment_drops_the_private_term_list(self):
        # chore-0123: the test suite must never read the developer's real term list, so
        # the variable naming it is not passed on, just as the home is replaced.
        code = "import os; print(os.environ.get('ZEN_PRIVATE_TERMS', 'unset'))"
        before = os.environ.get("ZEN_PRIVATE_TERMS")
        os.environ["ZEN_PRIVATE_TERMS"] = "invented-list-path"
        try:
            status, output, _ = rc.run_gate(self._hermetic(code))
        finally:
            if before is None:
                os.environ.pop("ZEN_PRIVATE_TERMS", None)
            else:
                os.environ["ZEN_PRIVATE_TERMS"] = before
        self.assertEqual(status, "ok", output)
        self.assertEqual("unset", output.strip().splitlines()[-1])

    def test_the_private_terms_gate_is_not_hermetic(self):
        # The opposite choice, on purpose: the gate's whole subject is the list in the
        # person's real home.
        terms = next(g for g in rc.gates(PINNED_RUN) if g.name == "private terms")
        self.assertFalse(terms.hermetic_home)

    def test_a_gate_that_does_not_ask_inherits_the_environment(self):
        status, output, _ = rc.run_gate(rc.Gate("probe", [[rc.PY, "-c", self.PROBE]]))
        self.assertEqual(status, "ok", output)
        self.assertEqual(json.loads(output.strip().splitlines()[-1])["HOME"],
                         os.environ.get("HOME"))


class SummaryTests(unittest.TestCase):
    """S-006: the run states the bound of its own answer."""

    def test_the_summary_names_the_platform_and_interpreter(self):
        buf = io.StringIO()
        rc.run_all([gate("a", "one")], stub_runner({}), buf)
        out = buf.getvalue()
        self.assertIn(platform.system(), out)
        self.assertIn(platform.python_version(), out)

    def test_the_summary_states_that_passing_is_not_sufficient(self):
        buf = io.StringIO()
        rc.run_all([gate("a", "one")], stub_runner({}), buf)
        self.assertIn("necessary but not sufficient", buf.getvalue())

    def test_every_assignment_in_the_acceptance_command_is_spaced_evenly(self):
        # bug-0137, item 1: the summary line read `skipped =(f"...`, a space on one side of
        # `=` only (pycodestyle E225). The file is the acceptance command, so it is held to
        # PEP 8 here without pycodestyle, which the kit does not depend on. A keyword
        # argument (`a=b`) is spaced on neither side and an assignment (`a = b`) on both;
        # one side only is the defect. Tokenized, so an `=` inside a string is not read.
        path = REPO_ROOT / "scripts" / "run-checks.py"
        with path.open("rb") as handle:
            tokens = [t for t in tokenize.tokenize(handle.readline)
                      if t.type not in (tokenize.NL, tokenize.COMMENT,
                                        tokenize.ENCODING)]
        uneven = []
        for before, tok, after in zip(tokens, tokens[1:], tokens[2:]):
            if tok.type != tokenize.OP or tok.string != "=":
                continue
            spaced_before = (before.end[0] != tok.start[0]
                             or tok.start[1] > before.end[1])
            spaced_after = (after.start[0] != tok.end[0]
                            or after.start[1] > tok.end[1])
            if spaced_before != spaced_after:
                uneven.append(f"line {tok.start[0]}: {tok.line.strip()}")
        self.assertEqual([], uneven, "an `=` spaced on one side only (PEP 8 E225)")

    def test_agents_md_states_the_bound_in_those_words(self):
        # S-006's second half, and S-007's. The bound has to be where an agent reads the
        # rules before working, not only in the output of a run that already happened.
        agents = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("run-checks.py", agents)
        self.assertIn("necessary but not sufficient", agents)


class WorkflowWiringTests(unittest.TestCase):
    """S-005: CI calls the command instead of restating the gates."""

    def setUp(self):
        self.workflow = (REPO_ROOT / ".github" / "workflows" / "checks.yml").read_text(
            encoding="utf-8")

    def test_ci_invokes_the_acceptance_command(self):
        self.assertIn("scripts/run-checks.py", self.workflow)

    def _run_lines(self):
        """Every `run:` value in the workflow, which is where a gate could be restated.

        Scanning `run:` values rather than the whole file on purpose. The workflow's
        comments legitimately name scripts and task ids while explaining why the gates are
        no longer listed, and a whole-file scan would either fail on those or force the
        comments to be written around the test.
        """
        lines = []
        for raw in self.workflow.splitlines():
            stripped = raw.strip()
            if stripped.startswith("run:"):
                lines.append(stripped[len("run:"):].strip())
        return lines

    def test_ci_does_not_separately_restate_any_gate(self):
        # One rule, two callers. An inline copy of the link rule drifted once already and
        # let a correctly quoted changelog entry pass --strict and fail CI (chore-0029).
        #
        # This assertion was rewritten after independent verification found the first
        # version vacuous for five of the seven gates. It built `assertNotIn("run: python
        # " + tail)` where `tail` was the command's LAST token, so for the backlog gate it
        # asserted the absence of "run: python --strict", a string that can never appear:
        # a real restatement reads "run: python .quests/validate.py --strict". Four genuine
        # restatements were reinserted into checks.yml and the suite stayed green. Only the
        # two hardcoded lines below did any work, while the comment claimed the chore-0029
        # lesson was mechanical for all seven.
        #
        # The fix is to match on each gate's identifying script or module, derived from the
        # gate table rather than hand-listed, so a gate added later is covered without
        # anyone remembering to come back here.
        markers = set()
        for gate_ in rc.gates(PINNED_RUN):
            for command in gate_.commands + ([gate_.cleanup] if gate_.cleanup else []):
                script = rc._script_of(command)
                if script:
                    markers.add(script)
                elif "-m" in command:
                    markers.add(command[command.index("-m") + 1])

        self.assertIn("scripts/run-checks.py", " ".join(self._run_lines()),
                      "CI must call the acceptance command")
        for marker in sorted(markers):
            for line in self._run_lines():
                if "run-checks.py" in line:
                    continue
                with self.subTest(marker=marker, line=line):
                    self.assertNotIn(marker, line,
                                     f"checks.yml restates the {marker} gate; the gate set "
                                     f"must live only in run-checks.py")

    def test_the_marker_set_actually_covers_every_gate(self):
        # Guards the guard. The rewritten test above is only as strong as the markers it
        # derives, and a gate whose command names neither a script nor a `-m` module would
        # contribute no marker and be silently unprotected.
        for gate_ in rc.gates(PINNED_RUN):
            with self.subTest(gate=gate_.name):
                # An in-process gate (chore-0072) names no command, so there is nothing
                # checks.yml could restate and nothing for a marker to protect. The
                # guarantee is kept rather than widened: such a gate must prove it is that
                # kind by carrying a check, so "no marker" can never mean "no work".
                if not gate_.commands:
                    self.assertIsNotNone(gate_.check,
                                         f"{gate_.name} names no command and no "
                                         f"check, so it contributes no marker and "
                                         f"does nothing")
                    continue
                command = gate_.commands[0]
                self.assertTrue(rc._script_of(command) or "-m" in command,
                                f"{gate_.name} contributes no marker, so restating it in "
                                f"checks.yml would not be caught")


class DocsScopeTests(unittest.TestCase):
    """S-021: a documentation-only change runs the documentation gates and names the rest.

    Stubbed gates and runner, as in AggregationTests: what is under test is which gates
    the aggregator runs for a scope, not the gates themselves. Which paths make a change
    documentation only is tested in tests/test_change_scope.py.
    """

    def _gates(self):
        return [rc.Gate("test suite", [["x"]]), rc.Gate("doc links", [["x"]]),
                rc.Gate("secret scan", [["x"]])]

    def _run(self, scope, returncode=0):
        ran = []

        def runner(command, **_):
            ran.append(command)
            return _Done(returncode, "1 thing checked\n")
        buf = io.StringIO()
        code = rc.run_all(self._gates(), runner, buf, scope)
        return code, buf.getvalue(), len(ran)

    def test_a_docs_scope_runs_only_the_documentation_gates(self):
        code, report, ran = self._run(("docs", "2 changed path(s), all documentation"))
        self.assertEqual(0, code)
        self.assertEqual(2, ran)
        self.assertIn("skipped     test suite", report)
        self.assertIn("not run: the change is documentation only", report)
        self.assertIn("2 passed, 0 failed, 0 could not run, 1 skipped", report)
        self.assertIn("Scope: docs. 2 changed path(s), all documentation.", report)

    def test_a_full_scope_runs_every_gate(self):
        code, report, ran = self._run(("full", "1 changed path(s), 1 not documentation"))
        self.assertEqual(3, ran)
        self.assertNotIn("skipped", report)

    def test_a_skipped_gate_never_turns_a_failure_into_a_pass(self):
        code, _, _ = self._run(("docs", "all documentation"), returncode=1)
        self.assertEqual(1, code)

    def test_every_documentation_gate_names_a_real_gate(self):
        # A typo here would make the docs scope skip a gate it meant to keep, silently.
        self.assertLessEqual(rc.DOCS_GATES, {g.name for g in rc.gates(PINNED_RUN)})

    def test_the_secret_scan_runs_in_both_scopes(self):
        self.assertIn("secret scan", rc.DOCS_GATES)

    def test_the_private_terms_and_release_metadata_gates_run_in_both_scopes(self):
        # chore-0123: a private name leaks through prose first, and a CHANGELOG.md edit,
        # which is documentation, can remove the section VERSION needs.
        self.assertIn("private terms", rc.DOCS_GATES)
        self.assertIn("release metadata", rc.DOCS_GATES)

    def test_an_injected_gate_set_is_never_scoped(self):
        # main() decides a scope only for the real gate set, so a test of the aggregator
        # does not change behaviour with the state of the checkout running it.
        buf = io.StringIO()
        rc.main([], the_gates=self._gates(), runner=lambda c, **_: _Done(0, "1\n"), out=buf)
        self.assertNotIn("Scope:", buf.getvalue())
        self.assertNotIn("skipped", buf.getvalue())


class ArgumentTests(unittest.TestCase):
    """The Proposed Surface says no flags. An unrecognised one is refused, not ignored."""

    def test_any_argument_is_refused(self):
        buf = io.StringIO()
        code = rc.main(["--only", "tests"], out=buf)
        self.assertEqual(2, code)
        self.assertIn("takes no arguments", buf.getvalue())


class RoadmapBookkeepingTests(unittest.TestCase):
    """The `roadmap bookkeeping` gate (chore-0072).

    Characterization, not spec-derived: `docs/spec/cloud-executable.md` contracts the gate
    SET as an open membership and says nothing about any individual gate, so there is no
    S-NNN scenario to be faithful to here. What these pin instead is that the check fires
    on the input it claims to reject and stays quiet on the input it claims to accept, and
    both halves are anchored to real text rather than to invented examples.

    The fixtures are built in a temporary directory rather than under `tests/fixtures/`,
    so the whole change stays inside the two files chore-0072 owns.
    """

    def _repo(self, roadmap, done=(), still_open=()):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        (root / ".quests" / "done").mkdir(parents=True)
        for task_id in done:
            (root / ".quests" / "done" / f"{task_id}-slug.md").write_text(
                "x", encoding="utf-8")
        for task_id in still_open:
            (root / ".quests" / f"{task_id}-slug.md").write_text("x", encoding="utf-8")
        (root / "ROADMAP.md").write_text(roadmap, encoding="utf-8")
        return root

    # The two sentences below are verbatim from ROADMAP.md at b7cd720^, the state
    # chore-0066 found. Quoting the real defect rather than inventing one is the point:
    # a check proved against a fixture written to match it has proved nothing.
    SCOPED_AS = ("- **The lite tier scaffolds a required field that cannot be "
                 "satisfied.** Lite ships no `ROADMAP.md`,\n  `_TEMPLATE.md.tmpl` seeds "
                 "`parent`. Scoped as [`bug-0030`]"
                 "(.quests/done/bug-0030-lite-tier-parent-field-has-no-roadmap-to-name.md).")
    FILED_NOT_FIXED = ("**Landed 2026-08-18, in one worktree-isolated batch of six**: "
                       "`bug-0026`, `bug-0028`.\nTwo findings the batch itself surfaced "
                       "are filed rather\nthan fixed: [`chore-0042`]"
                       "(.quests/done/chore-0042-renormalise-the-authors-working-tree.md), "
                       "the\nrenormalise remainder.")

    def test_an_open_state_claim_over_a_closed_id_is_reported(self):
        root = self._repo(self.SCOPED_AS, done=["bug-0030"])
        ok, report = rc.check_roadmap(root)
        self.assertFalse(ok, "the gate did not fail on the defect it exists for")
        self.assertIn("bug-0030", report)
        self.assertIn("ROADMAP.md:1", report)
        self.assertIn("scoped as", report)

    def test_the_shipped_clause_chore_0066_added_clears_the_finding(self):
        # The correction, not a different sentence: the same block with the completion
        # clause chore-0066 appended. If this still fired, the check would have failed
        # every run since 2026-08-27 and been disabled within a week.
        fixed = self.SCOPED_AS[:-1] + " and **shipped 2026-08-19**."
        root = self._repo(fixed, done=["bug-0030"])
        ok, report = rc.check_roadmap(root)
        self.assertTrue(ok, report)

    def test_a_present_tense_claim_survives_a_completion_marker_elsewhere(self):
        # `**Landed 2026-08-18**` is a true claim about the batch and says nothing about
        # the two findings the same paragraph reports as unfixed. A block-wide marker
        # suppressing a present-tense claim would lose this whole defect, which is what an
        # earlier draft of the check did.
        root = self._repo(self.FILED_NOT_FIXED, done=["chore-0042", "bug-0026", "bug-0028"])
        ok, report = rc.check_roadmap(root)
        self.assertFalse(ok, "a present-tense claim must not be excused by a marker")
        self.assertIn("chore-0042", report)

    def test_the_past_tense_correction_of_that_sentence_is_clean(self):
        # chore-0066 corrected it to "were filed rather than fixed and **both closed
        # 2026-08-19**". The tense is the whole distinction between a claim and a record.
        fixed = self.FILED_NOT_FIXED.replace(
            "are filed rather\nthan fixed:",
            "were filed rather\nthan fixed and **both closed 2026-08-19**:")
        root = self._repo(fixed, done=["chore-0042", "bug-0026", "bug-0028"])
        ok, report = rc.check_roadmap(root)
        self.assertTrue(ok, report)

    def test_a_phrase_split_across_a_line_break_is_still_found(self):
        # ROADMAP.md wraps prose at about a hundred columns, so every multi-word phrase in
        # the vocabulary straddles a newline somewhere. Matching the raw block text missed
        # the chore-0042 defect for exactly this reason.
        self.assertIn("rather\nthan fixed", self.FILED_NOT_FIXED)
        root = self._repo(self.FILED_NOT_FIXED, done=["chore-0042"])
        self.assertFalse(rc.check_roadmap(root)[0])

    def test_the_same_claim_over_an_open_id_is_not_reported(self):
        # `bug-0030` in `.quests/` makes "Scoped as" true, and the check must say nothing.
        root = self._repo(self.SCOPED_AS, still_open=["bug-0030"])
        ok, report = rc.check_roadmap(root)
        self.assertTrue(ok, report)

    def test_a_returned_last_updated_header_is_reported(self):
        root = self._repo("**Status:** living document | **Last updated:** 2026-08-07\n")
        ok, report = rc.check_roadmap(root)
        self.assertFalse(ok, "the header chore-0066 removed came back unreported")
        self.assertIn("Last updated", report)
        self.assertIn("chore-0066", report)

    def test_the_sentence_recording_the_removal_is_not_read_as_the_header(self):
        # The live file explains the removal in prose and names the field while doing it.
        # A check that fired on its own rationale would be uninstalled on day one.
        root = self._repo("A whole-file `Last updated` header was removed on 2026-08-27.\n")
        self.assertTrue(rc.check_roadmap(root)[0])

    def test_an_id_naming_no_task_file_is_reported_but_not_judged(self):
        root = self._repo("Scoped as `feat-9999`, which is still to do.\n")
        ok, report = rc.check_roadmap(root)
        self.assertTrue(ok, "an unresolvable id is a bound on the answer, not a failure")
        self.assertIn("feat-9999", report)
        self.assertIn("not judged", report)

    def test_the_report_carries_the_arithmetic_and_not_a_claim(self):
        root = self._repo(self.SCOPED_AS, done=["bug-0030"])
        report = rc.check_roadmap(root)[1]
        self.assertIn("1 task ids named, 1 in .quests/done/", report)
        self.assertIn("blocks read", report)

    def test_the_report_names_the_class_it_cannot_reach(self):
        # The bound is the point of the gate as much as the findings are. Epic E item 2
        # restating a bar `docs/spec/cloud-executable.md` had already repointed is the
        # defect that mattered most in chore-0066's pass and the one nothing mechanical
        # catches, so a passing run must not read as "the roadmap is current".
        report = rc.check_roadmap(self._repo("Nothing here.\n"))[1]
        self.assertIn("restated-contract", report)
        self.assertIn("2 of the 3 shapes", report)

    def test_the_coverage_line_run_checks_shows_is_the_bound(self):
        # `coverage_line` echoes the last line carrying a digit, so the arithmetic and the
        # bound have to share that line or the run shows one without the other.
        report = rc.check_roadmap(self._repo("Nothing here.\n"))[1]
        line = rc.coverage_line(report)
        self.assertIn("task ids named", line)
        self.assertIn("restated-contract", line)

    def test_the_check_is_clean_over_this_repositorys_own_roadmap(self):
        # Run over the real file, per the task's own criterion. This is also what keeps
        # the check honest in the other direction: the fixtures above are small, and a
        # rule that over-fires shows up here or nowhere.
        ok, report = rc.check_roadmap(REPO_ROOT)
        self.assertTrue(ok, report)
        self.assertRegex(report, r"\d+ task ids named")


class RoadmapDraftStatusTests(unittest.TestCase):
    """The draft-status half of `roadmap bookkeeping` (feat-0094, inventory P3).

    `ROADMAP.md`'s "Current state" said on 2026-11-23 that ten skills were drafts, six of
    them already promoted by PR #113, and the gate passed, because it read task ids and a
    count or a draft list names none. The status it restates is one `install.py` reads
    mechanically from `metadata.status`, so this reads the same field and compares.

    Scoped to the `## Current state` section on purpose: it is the one section that
    claims to say what is true now, and the history below it ("draft `grill`" in a shipped
    overhaul bullet) is a record, which a whole-file check would misread as a claim.
    """

    # The bullet verbatim from ROADMAP.md at 9598355, the state the inventory found.
    STALE = ("- **29 skills**, of which **19 ship** and **10 are drafts** "
             "(`metadata.status: draft`, placed only on request): `agent-observatory`, "
             "`domain-language`, `grill`, `improve-architecture`, `quest-tracker`, `retro`, "
             "`sitrep`, `systematic-debugging`, `tdd`, and `zen`.")

    def _repo(self, current_state, drafts=(), shipped=(), exceptions=None):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        (root / ".quests" / "done").mkdir(parents=True)
        for name in drafts:
            self._skill(root, name, "  status: draft\n")
        for name in shipped:
            self._skill(root, name, "")
        (root / "ROADMAP.md").write_text(
            "# Roadmap\n\n## Current state\n\n" + current_state
            + "\n\n## Forward plan\n\n- draft `shipped-one` was written in 2026-08.\n",
            encoding="utf-8")
        return root

    @staticmethod
    def _skill(root, name, metadata):
        d = root / ".agents" / "skills" / name
        d.mkdir(parents=True)
        meta = f"metadata:\n{metadata}" if metadata else ""
        (d / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: x\n{meta}---\nbody\n", encoding="utf-8")

    def _check(self, root, exceptions=frozenset()):
        return rc.check_roadmap(root, status_exceptions=exceptions)

    def test_a_promoted_skill_named_as_a_draft_fails(self):
        root = self._repo("- **2 are drafts**: `draft-one` and `shipped-one`.",
                          drafts=["draft-one"], shipped=["shipped-one"])
        ok, report = self._check(root)
        self.assertFalse(ok, "a promoted skill listed as a draft passed")
        self.assertIn("shipped-one", report)
        self.assertIn("named as a draft", report)

    def test_a_draft_named_as_shipped_fails(self):
        root = self._repo("- **1 is a draft**: `draft-one`.\n"
                          "- **The shipped spine**: `shipped-one` and `draft-two`.",
                          drafts=["draft-one", "draft-two"], shipped=["shipped-one"])
        ok, report = self._check(root)
        self.assertFalse(ok)
        self.assertIn("draft-two", report)
        self.assertIn("named as shipped", report)

    def test_a_draft_missing_from_the_draft_list_fails(self):
        root = self._repo("- **Drafts**: `draft-one`.",
                          drafts=["draft-one", "draft-two"], shipped=["shipped-one"])
        ok, report = self._check(root)
        self.assertFalse(ok, "an incomplete draft list passed")
        self.assertIn("draft-two", report)
        self.assertIn("missing from", report)

    def test_a_stale_count_fails(self):
        root = self._repo("- **3 skills**, of which **1 ships** and **2 are drafts**: "
                          "`draft-one`.",
                          drafts=["draft-one"], shipped=["shipped-one", "shipped-two"])
        ok, report = self._check(root)
        self.assertFalse(ok)
        self.assertIn("says 1 ship", report)
        self.assertIn("says 2 drafts", report)
        self.assertNotIn("says 3 skills", report, "the true total is not a finding")

    def test_a_true_section_passes(self):
        root = self._repo("- **3 skills**, of which **2 ship** and **1 is a draft**: "
                          "`draft-one`.\n- **The shipped spine**: `shipped-one`, "
                          "`shipped-two`.",
                          drafts=["draft-one"], shipped=["shipped-one", "shipped-two"])
        ok, report = self._check(root)
        self.assertTrue(ok, report)

    def test_history_outside_the_section_is_not_read(self):
        # The fixture's Forward plan names `shipped-one` beside the word "draft".
        root = self._repo("Run `install.py --dry-run` for the current draft list.",
                          shipped=["shipped-one"])
        ok, report = self._check(root)
        self.assertTrue(ok, report)

    def test_the_verbatim_stale_bullet_fails_against_the_tree_it_was_wrong_about(self):
        drafts = ["agent-observatory", "quest-tracker", "sitrep", "systematic-debugging"]
        promoted = ["domain-language", "grill", "improve-architecture", "retro", "tdd", "zen"]
        others = [f"shipped-{i}" for i in range(19)]
        root = self._repo(self.STALE, drafts=drafts, shipped=promoted + others)
        ok, report = self._check(root)
        self.assertFalse(ok)
        for name in promoted:
            with self.subTest(skill=name):
                self.assertIn(f"`{name}`", report)

    # WS-A's rewrite of the section (branch `zen/marjana-ws-a`, 2026-11-24), verbatim: a true
    # section that the first version of this check failed twice, once for naming the skills
    # PR #113 promoted in the same bullet as the draft list, once for reading "places 20
    # skills" as the total. A check that fires on a true roadmap gets switched off.
    TRUE_REWRITE = "Measured 2026-11-24 at `zen/marjana-2026-11-24` `9598355`, which carries `main` at `220282a` (pull requests #109 to #116 merged). Counts are derived, not kept: `python3 scripts/install.py --dry-run` prints the draft list and every profile, and `ls .agents/skills` the total.\n\n- **29 skills, 25 shipped and 4 drafts** (`metadata.status: draft`, placed only with `--include-drafts`): `agent-observatory`, `quest-tracker`, `sitrep` and `systematic-debugging`. Pull request #113 promoted `domain-language`, `grill`, `improve-architecture`, `retro`, `tdd` and `zen` (`feat-0084` to `feat-0089`).\n- **The shipped skills**: `project-bootstrap` and `init-worktracking` set a repository up; `zen` routes; `grill` and `domain-language` align before planning; `new-quest` and the spec chain (`spec-author`, `spec-quality`, `spec-plan-readiness`, `spec-conformance`) turn decisions into contracts and tasks; `fix-batch` and `reconcile-worktrees` dispatch and land parallel work; `tdd`, `test-author`, `test-quality`, `verifier-agent` and `house-review` build and check it; `doc-author`, `doc-revise` and `doc-sync` keep the documents true; `pr-describe`, `agent-handoff` and `human-handoff` close and hand over; `retro` and `improve-architecture` learn from it.\n- **Four swappable lenses** under `.agents/rules/` (`house-style`, `autonomy` with `A1` to `A11`, `review-quality`, `writing-for-agents`), plus the always-loaded `core.md`, and **seven opt-in hooks** under `.agents/hooks/`.\n- **Distribution**: `install.py` (profiles `core`, `spine`, `all`; the default `spine` places 20 skills), `build-adapters.py` for Cursor and VS Code or Copilot, and the committed Claude Code marketplace under `.claude-plugin/`. `run-checks.py` is the acceptance command, and CI calls it.\n- **13 approved behavioural contracts** under `docs/spec/`, several with amendments pending the author's re-approval.\n\nThis section says only what was true on its date; the next change to the kit makes it a record of that date."

    DRAFTS_AT_9598355 = ["agent-observatory", "quest-tracker", "sitrep", "systematic-debugging"]
    SHIPPED_AT_9598355 = [
        "agent-handoff", "doc-author", "doc-revise", "doc-sync", "domain-language", "fix-batch",
        "grill", "house-review", "human-handoff", "improve-architecture", "init-worktracking",
        "new-quest", "pr-describe", "project-bootstrap", "reconcile-worktrees", "retro",
        "spec-author", "spec-conformance", "spec-plan-readiness", "spec-quality", "tdd",
        "test-author", "test-quality", "verifier-agent", "zen"]

    def test_a_true_rewrite_naming_promotions_and_a_profile_size_passes(self):
        root = self._repo(self.TRUE_REWRITE, drafts=self.DRAFTS_AT_9598355,
                          shipped=self.SHIPPED_AT_9598355)
        ok, report = self._check(root)
        self.assertTrue(ok, report)

    def test_the_same_rewrite_still_fails_when_a_draft_is_promoted_under_it(self):
        drafts = [d for d in self.DRAFTS_AT_9598355 if d != "sitrep"]
        root = self._repo(self.TRUE_REWRITE, drafts=drafts,
                          shipped=self.SHIPPED_AT_9598355 + ["sitrep"])
        ok, report = self._check(root)
        self.assertFalse(ok)
        self.assertIn("`sitrep` is named as a draft", report)
        self.assertIn("says 4 drafts", report)

    def test_an_exception_excuses_its_finding_and_says_so(self):
        root = self._repo("- **Drafts**: `draft-one`, `shipped-one`.",
                          drafts=["draft-one"], shipped=["shipped-one"])
        ok, report = self._check(root, exceptions={"draft:shipped-one"})
        self.assertTrue(ok, report)
        self.assertIn("excepted", report)

    def test_a_count_exception_excuses_only_the_value_it_names(self):
        # The verifier's finding on the first version: a kind-level key would excuse any
        # future wrong count of that kind for as long as it stood.
        root = self._repo("- **3 are drafts**: `draft-one`.", drafts=["draft-one"])
        self.assertTrue(self._check(root, exceptions={"count:drafts=3"})[0])
        root = self._repo("- **5 are drafts**: `draft-one`.", drafts=["draft-one"])
        ok, report = self._check(root, exceptions={"count:drafts=3"})
        self.assertFalse(ok, report)
        self.assertIn("says 5 drafts", report)

    def test_an_exception_that_no_longer_fires_fails_the_gate(self):
        # Plan principle 9's prune half, and the landing review's finding: a stale key was
        # reported only in output nobody sees on a pass, and while it stood it could mask
        # a regression it happened to name. A stale key now fails, and says why.
        root = self._repo("- **Drafts**: `draft-one`.", drafts=["draft-one"])
        ok, report = self._check(root, exceptions={"draft:shipped-one"})
        self.assertFalse(ok, report)
        self.assertIn("no longer needed", report)
        self.assertIn("draft:shipped-one", report)

    def test_the_summary_line_carries_the_stale_key_count(self):
        root = self._repo("- **Drafts**: `draft-one`.", drafts=["draft-one"])
        report = self._check(root, exceptions={"draft:shipped-one"})[1]
        self.assertIn("1 stale exception", rc.coverage_line(report))

    def test_a_finding_is_cited_at_its_own_line(self):
        root = self._repo("Intro.\n\n- **Drafts**: `draft-one` and, wrapped onto a\n"
                          "  second line, `shipped-one`.",
                          drafts=["draft-one"], shipped=["shipped-one"])
        report = self._check(root)[1]
        # Line 1 is the title, 3 the heading, 5 "Intro.", 7 the bullet, 8 its wrapped line.
        self.assertIn("ROADMAP.md:8: `shipped-one`", report)
        root = self._repo("- **3 are drafts**: `draft-one`.\n- **Shipped**: `shipped-one`.",
                          drafts=["draft-one"], shipped=["shipped-one"])
        self.assertIn("ROADMAP.md:5: says 3 drafts", self._check(root)[1])

    def test_no_current_state_section_is_reported_as_not_judged(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        (root / ".quests").mkdir()
        (root / "ROADMAP.md").write_text("Nothing here.\n", encoding="utf-8")
        ok, report = self._check(root)
        self.assertTrue(ok, report)
        self.assertIn("no `## Current state` section", report)

    def test_this_repositorys_roadmap_has_the_section_this_reads(self):
        # Without the heading the check judges nothing; a rename must be seen, not absorbed.
        ok, report = rc.check_roadmap(REPO_ROOT)
        self.assertTrue(ok, report)
        self.assertNotIn("no `## Current state` section", report)
        self.assertRegex(report, r"\d+ skill status claim")


class CheckGateWiringTests(unittest.TestCase):
    """`run_gate`'s second branch: a gate whose work is a callable (chore-0072)."""

    def test_a_check_returning_false_is_a_failure_not_an_error(self):
        failing = rc.Gate("check", [], check=lambda: (False, "found 1 thing"))
        buf = io.StringIO()
        self.assertEqual(1, rc.run_all([failing], out=buf))
        self.assertIn("found 1 thing", buf.getvalue())

    def test_a_check_that_raises_is_unrunnable_not_failed(self):
        # Same precedence as a missing script: the question was never answered, which is
        # a different claim from "the answer is no".
        def boom():
            raise RuntimeError("no ROADMAP.md")

        buf = io.StringIO()
        self.assertEqual(2, rc.run_all([rc.Gate("check", [], check=boom)], out=buf))
        self.assertIn("unrunnable", buf.getvalue())
        self.assertIn("no ROADMAP.md", buf.getvalue())

    def test_a_raising_check_does_not_stop_the_gates_after_it(self):
        # The whole reason the exception is caught rather than allowed to propagate: an
        # unattended agent gets one round trip, and an aborted aggregator costs another.
        def boom():
            raise RuntimeError("boom")

        after = rc.Gate("after", [[rc.PY, "-c", "print('ran 1 thing')"]])
        buf = io.StringIO()
        self.assertEqual(2, rc.run_all([rc.Gate("check", [], check=boom), after], out=buf))
        self.assertIn("ok          after", buf.getvalue())

    def test_a_check_gate_never_invokes_the_subprocess_runner(self):
        stub = stub_runner({})
        passing = rc.Gate("check", [], check=lambda: (True, "read 2 files"))
        buf = io.StringIO()
        self.assertEqual(0, rc.run_all([passing], stub, buf))
        self.assertEqual([], stub.calls)
        self.assertIn("read 2 files", buf.getvalue())


class KeptOutputTests(unittest.TestCase):
    """A failed or could-not-run gate leaves its full output in a file (chore-0135).

    The 2026-12-07 `test suite` failure could not be diagnosed because nobody kept the
    output `run-checks.py` printed (docs/reviews/2026-12-08-test-suite-flake-diagnosis.md).
    Each test here gives `run_all` a scratch `log_dir`, so no test writes into the
    repository's own `.checks/` while a real run may be using it.
    """

    MARKER = "full output: "

    def setUp(self):
        self.log_dir = Path(tempfile.mkdtemp(prefix="zen-run-checks-log-"))
        self.addCleanup(shutil.rmtree, self.log_dir, ignore_errors=True)

    def _run(self, gates_, runner=None):
        buf = io.StringIO()
        code = rc.run_all(gates_, runner, buf, log_dir=self.log_dir)
        return code, buf.getvalue()

    def _kept_paths(self, report):
        """Every path the report names as a kept output, resolved against the repo root."""
        paths = []
        for line in report.splitlines():
            line = line.strip()
            if line.startswith(self.MARKER):
                named = Path(line[len(self.MARKER):])
                paths.append(named if named.is_absolute() else REPO_ROOT / named)
        return paths

    def _files(self):
        return sorted(p for p in self.log_dir.rglob("*") if p.is_file())

    def test_a_failing_gate_leaves_its_output_in_the_file_the_report_names(self):
        failing = rc.Gate("test suite", [[rc.PY, "-c",
                                          "print('line one'); print('FAIL: the_test');"
                                          "import sys; sys.exit(1)"]])
        code, report = self._run([failing])
        self.assertEqual(1, code, report)
        paths = self._kept_paths(report)
        self.assertEqual(1, len(paths), report)
        self.assertEqual([paths[0].resolve()], [p.resolve() for p in self._files()])
        kept = paths[0].read_text(encoding="utf-8")
        self.assertIn("line one", kept)
        self.assertIn("FAIL: the_test", kept)

    def test_the_path_is_printed_beside_that_gates_result(self):
        # Beside its own result, not merely somewhere: with two gates, the path line sits
        # in the failing gate's block, before the next gate's status line.
        failing = rc.Gate("bad", [[rc.PY, "-c", "import sys; print('oops 1'); sys.exit(1)"]])
        passing = rc.Gate("good", [[rc.PY, "-c", "print('ran 1 thing')"]])
        _code, report = self._run([failing, passing])
        lines_ = report.splitlines()
        bad = next(i for i, l in enumerate(lines_) if l.startswith("failed") and "bad" in l)
        good = next(i for i, l in enumerate(lines_) if l.startswith("ok") and "good" in l)
        self.assertTrue(any(self.MARKER in l for l in lines_[bad + 1:good]), report)

    def test_an_unrunnable_gate_leaves_its_output_too(self):
        missing = rc.Gate("missing", [[rc.PY, "scripts/no-such-script-0135.py"]])
        code, report = self._run([missing])
        self.assertEqual(2, code, report)
        paths = self._kept_paths(report)
        self.assertEqual(1, len(paths), report)
        self.assertIn("no-such-script-0135.py", paths[0].read_text(encoding="utf-8"))

    def test_passing_gates_write_nothing(self):
        passing = rc.Gate("good", [[rc.PY, "-c", "print('ran 1 thing')"]])
        code, report = self._run([passing, gate("stub", "one")], stub_runner({}))
        self.assertEqual(0, code, report)
        self.assertEqual([], self._kept_paths(report))
        self.assertEqual([], self._files())

    def test_an_earlier_runs_file_is_never_this_runs(self):
        # Same gate name, same directory, two runs: the second report must name a file
        # holding the second run's output, never the first run's file.
        first = rc.Gate("flaky", [[rc.PY, "-c", "import sys; print('first run'); sys.exit(1)"]])
        second = rc.Gate("flaky", [[rc.PY, "-c", "import sys; print('second run'); sys.exit(1)"]])
        _c, report_one = self._run([first])
        _c, report_two = self._run([second])
        (one,), (two,) = self._kept_paths(report_one), self._kept_paths(report_two)
        self.assertNotEqual(one.resolve(), two.resolve())
        kept = two.read_text(encoding="utf-8")
        self.assertIn("second run", kept)
        self.assertNotIn("first run", kept)

    def test_no_log_dir_means_no_file_and_an_unchanged_report(self):
        # The injected-gate tests above every other class run without a log_dir and must
        # keep writing nothing, so they never touch the real `.checks/`.
        failing = rc.Gate("bad", [[rc.PY, "-c", "import sys; sys.exit(1)"]])
        buf = io.StringIO()
        rc.run_all([failing], out=buf)
        self.assertNotIn(self.MARKER, buf.getvalue())

    def test_main_with_the_real_gate_set_keeps_output_in_the_checks_directory(self):
        # chore-0136: kills "main keeps nothing". `run_all` is replaced so no real gate
        # runs, and the scope is stubbed so the call never reads this checkout's state.
        seen = {}

        def fake_run_all(the_gates, runner, out, scope, log_dir, **kwargs):
            seen["log_dir"] = log_dir
            return 0

        saved_run_all, saved_decide = rc.run_all, rc._change_scope.decide
        rc.run_all = fake_run_all
        rc._change_scope.decide = lambda *a, **k: ("full", "stubbed for the test")
        try:
            self.assertEqual(0, rc.main([]))
        finally:
            rc.run_all, rc._change_scope.decide = saved_run_all, saved_decide
        self.assertEqual(rc.CHECKS_DIR, seen["log_dir"])

    def test_a_log_dir_that_cannot_be_written_says_so_and_keeps_the_verdict(self):
        # chore-0136: the write-failure branch. A file where the directory should be makes
        # the write fail; the report says the output was not kept, and the verdict and the
        # gate's own output are what they would have been.
        blocked = self.log_dir / "not-a-directory"
        blocked.write_text("", encoding="utf-8")
        failing = rc.Gate("bad", [[rc.PY, "-c", "import sys; print('oops 1'); sys.exit(1)"]])
        buf = io.StringIO()
        code = rc.run_all([failing], None, buf, log_dir=blocked)
        report = buf.getvalue()
        self.assertEqual(1, code, report)
        self.assertIn("full output not kept: ", report)
        self.assertNotIn(self.MARKER, report)
        self.assertIn("----- bad: failed -----", report)
        self.assertIn("oops 1", report)
        self.assertIn("0 passed, 1 failed, 0 could not run.", report)

    def test_the_real_run_keeps_output_in_a_gitignored_directory(self):
        self.assertEqual(REPO_ROOT / ".checks", rc.CHECKS_DIR)
        if shutil.which("git") is None:
            self.skipTest("git is not installed")
        import subprocess
        done = subprocess.run(["git", "check-ignore", "-q", ".checks/run/test-suite.log"],
                              cwd=str(REPO_ROOT), capture_output=True)
        self.assertEqual(0, done.returncode, ".checks/ is not gitignored")


def _link_dir(link, target):
    """Make `link` a directory symlink, or a junction on Windows, to `target`.

    Returns False when the platform or account can make neither, so the caller skips.
    """
    try:
        os.symlink(str(target), str(link), target_is_directory=True)
        return True
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        try:
            import _winapi
            _winapi.CreateJunction(str(target), str(link))
            return True
        except (ImportError, AttributeError, OSError):
            pass
    return False


def _unlink_dir(link):
    """Remove a directory link without following it into its target."""
    if os.name == "nt":
        os.rmdir(link)
    else:
        os.unlink(link)


class PerRunDirectoryTests(unittest.TestCase):
    """bug-0133: each real run gets its own install home and install record.

    `rc.REPO_ROOT` is pointed at a temporary directory, so no test here touches the
    checkout's `.tmp/zen-runs/` or its install record. `run_all` is replaced by one that
    runs only the install gates, through a runner stand-in that never starts a process,
    and the change scope is stubbed so the result never depends on this checkout's state.
    """

    INSTALL_GATES = ("install dry run", "install cycle")

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()
        self.parent = self.root / ".tmp" / "zen-runs"
        # `_run` refuses a command whose script is missing beneath REPO_ROOT, so the
        # temporary root carries an empty stand-in; the runner never executes it.
        (self.root / "scripts").mkdir()
        (self.root / "scripts" / "install.py").write_bytes(b"")
        self._saved = (rc.REPO_ROOT, rc.run_all, rc._change_scope.decide)
        rc.REPO_ROOT = self.root
        rc._change_scope.decide = lambda *a, **k: ("full", "stubbed for the test")
        self.seen = []

    def tearDown(self):
        rc.REPO_ROOT, rc.run_all, rc._change_scope.decide = self._saved
        self._tmp.cleanup()

    @staticmethod
    def _value(command, flag):
        return command[command.index(flag) + 1]

    def _install_commands(self, the_gates):
        commands = []
        for g in the_gates:
            if g.name in self.INSTALL_GATES:
                commands.extend(g.commands + ([g.cleanup] if g.cleanup else []))
        return commands

    def _fake_run_all(self, returncode=0, raise_inside=None):
        """A `run_all` that runs only the install gates, with a stub runner.

        The runner writes a file, a read-only one included, into the home each install
        command names, which is what the real install leaves behind for cleanup to meet.
        """
        real_run_all = self._saved[1]
        test = self

        def runner(command, **_):
            home = Path(command[command.index("--home") + 1])
            if not home.is_absolute():
                # Relative to the real checkout, which this class never writes into.
                return _Done(returncode, "1 placed\n")
            home.mkdir(parents=True, exist_ok=True)
            placed = home / "placed.txt"
            if not placed.exists():
                placed.write_bytes(b"placed\n")
                os.chmod(placed, 0o444)
            return _Done(returncode, "1 placed\n")

        def fake(the_gates, runner_, out, scope, log_dir, **kwargs):
            # None only before bug-0133, when main() left the gate set to run_all.
            the_gates = rc.gates() if the_gates is None else the_gates
            commands = test._install_commands(the_gates)
            test.seen.append(commands)
            if raise_inside is not None:
                for command in commands:
                    if "--home" in command:
                        runner(command)
                raise raise_inside
            subset = [g for g in the_gates if g.name in test.INSTALL_GATES]
            # Whatever else main() hands run_all (chore-0140's step before the summary)
            # goes through unchanged, so the report is the one a real run prints.
            return real_run_all(subset, runner, out, None, None, **kwargs)

        return fake

    def _run_main(self, **kwargs):
        rc.run_all = self._fake_run_all(**kwargs)
        buf = io.StringIO()
        code = rc.main([], out=buf)
        return code, buf.getvalue()

    def _run_dirs(self, commands):
        """The single run directory a run's install commands name, checked as it goes."""
        dirs = set()
        for command in commands:
            self.assertIn("--home", command, command)
            self.assertIn("--record", command, command)
            home = Path(self._value(command, "--home"))
            record = Path(self._value(command, "--record"))
            self.assertTrue(home.is_absolute(), home)
            self.assertTrue(record.is_absolute(), record)
            self.assertEqual("home", home.name)
            self.assertEqual("record.json", record.name)
            self.assertEqual(home.parent, record.parent)
            self.assertEqual(self.parent, home.parent.parent,
                             f"{home} is not beneath {self.parent}")
            self.assertTrue(home.parent.name.startswith("run-"), home)
            dirs.add(home.parent)
        self.assertEqual(1, len(dirs), f"one run named several directories: {dirs}")
        return dirs.pop()

    def test_two_runs_name_different_absolute_directories_beneath_zen_runs(self):
        self._run_main()
        self._run_main()
        self.assertEqual(2, len(self.seen))
        first, second = (self._run_dirs(commands) for commands in self.seen)
        self.assertNotEqual(first, second)

    def test_the_run_directory_is_removed_and_a_sibling_survives(self):
        for returncode, expected in ((0, 0), (1, 1)):
            with self.subTest(install_gate_returncode=returncode):
                sibling = self.parent / "run-sibling" / "home"
                sibling.mkdir(parents=True, exist_ok=True)
                (sibling / "kept.txt").write_bytes(b"another run's\n")
                self.seen.clear()
                code, report = self._run_main(returncode=returncode)
                self.assertEqual(expected, code, report)
                run_dir = self._run_dirs(self.seen[0])
                self.assertFalse(run_dir.exists(), f"{run_dir} was left behind")
                self.assertTrue((sibling / "kept.txt").is_file(),
                                "a sibling run's directory was removed")
                self.assertTrue(self.parent.is_dir(), "the shared parent was removed")
                self.assertNotIn("was not removed", report)

    def test_an_interrupted_run_still_removes_its_directory(self):
        with self.assertRaises(KeyboardInterrupt):
            self._run_main(raise_inside=KeyboardInterrupt())
        run_dir = self._run_dirs(self.seen[0])
        self.assertFalse(run_dir.exists(), f"{run_dir} was left behind")

    def test_a_removal_that_fails_is_reported_and_does_not_crash(self):
        with mock.patch.object(rc.shutil, "rmtree",
                               side_effect=PermissionError(13, "denied")):
            code, report = self._run_main()
        self.assertEqual(0, code, report)
        self.assertIn("(cleanup did not complete)", report)

    def test_a_normal_run_ends_with_the_summary(self):
        # chore-0140 (R8-04): docs/spec/cloud-executable.md's Output row says the output
        # ends with the summary. The run directory is removed, and a failed removal
        # announced, before the summary, never after it.
        cases = {"the removal succeeds": None,
                 "the removal fails": PermissionError(13, "denied")}
        for label, failure in cases.items():
            with self.subTest(label):
                self.seen.clear()
                if failure is None:
                    code, report = self._run_main()
                else:
                    with mock.patch.object(rc.shutil, "rmtree", side_effect=failure):
                        code, report = self._run_main()
                self.assertEqual(0, code, report)
                lines = [line for line in report.splitlines() if line.strip()]
                counts, platform_line = lines[-2], lines[-1]
                self.assertRegex(counts, r"^\d+ passed, \d+ failed, \d+ could not run",
                                 report)
                self.assertTrue(platform_line.startswith("Ran on "), report)
                if failure is None:
                    self.assertFalse(self._run_dirs(self.seen[0]).exists(), report)
                    self.assertNotIn("was not removed", report)
                else:
                    self.assertEqual(1, report.count("was not removed"), report)
                    self.assertLess(report.index("(cleanup did not complete)"),
                                    report.index(counts), report)

    def test_a_linked_runs_parent_makes_the_install_gates_unrunnable(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "kept.txt").write_bytes(b"not the run's\n")
        self.parent.parent.mkdir(parents=True)
        if not _link_dir(self.parent, outside):
            self.skipTest("this platform cannot create a directory link")
        try:
            code, report = self._run_main()
            self.assertEqual(2, code, report)
            for name in self.INSTALL_GATES:
                self.assertRegex(report, rf"unrunnable\s+{name}")
            self.assertEqual(["kept.txt"], sorted(p.name for p in outside.iterdir()),
                             "something was created or removed through the link")
        finally:
            _unlink_dir(self.parent)


class RunDirectoryGuardTests(unittest.TestCase):
    """chore-0140: the checks around making and removing a run directory, each exercised.

    `bug-0133`'s verifier found three of them that no test reached: a mutation deleting
    any one survived the suite. `rc.REPO_ROOT` points at a temporary directory, as in
    `PerRunDirectoryTests`, so nothing here touches the checkout.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()
        self._saved = rc.REPO_ROOT
        rc.REPO_ROOT = self.root
        self.out = io.StringIO()

    def tearDown(self):
        rc.REPO_ROOT = self._saved
        self._tmp.cleanup()

    def _made(self):
        run_dir, refusal = rc.make_run_dir()
        self.assertIsNone(refusal)
        (run_dir / "home").mkdir()
        (run_dir / "home" / "placed.txt").write_bytes(b"placed\n")
        return run_dir

    def test_removal_rechecks_containment_and_removes_nothing_when_it_fails(self):
        # Between make_run_dir and remove_run_dir the run directory stops resolving
        # beneath the parent (the parent swapped for a link, say). Patched rather than
        # linked, so the check is reached on every platform and account.
        run_dir = self._made()
        with mock.patch.object(rc, "_directly_beneath", return_value=False):
            removed = rc.remove_run_dir(run_dir, self.out)
        self.assertFalse(removed)
        self.assertIn("(cleanup did not complete)", self.out.getvalue())
        self.assertIn("no longer resolves", self.out.getvalue())
        self.assertTrue((run_dir / "home" / "placed.txt").is_file(),
                        "a run directory that failed the containment check was removed")

    def test_a_removal_refused_once_by_a_sharing_violation_is_retried(self):
        real_rmtree = shutil.rmtree
        for winerror in (5, 32):
            with self.subTest(winerror=winerror):
                run_dir = self._made()
                calls = []

                def flaky(path, *args, **kwargs):
                    calls.append(path)
                    if len(calls) == 1:
                        error = OSError(13, "in use by another process")
                        error.winerror = winerror
                        raise error
                    return real_rmtree(path, *args, **kwargs)

                out = io.StringIO()
                with mock.patch.object(rc.shutil, "rmtree", side_effect=flaky), \
                        mock.patch.object(rc.time, "sleep") as slept:
                    removed = rc.remove_run_dir(run_dir, out)
                self.assertTrue(removed, out.getvalue())
                self.assertEqual(2, len(calls), calls)
                self.assertFalse(run_dir.exists(), f"{run_dir} was left behind")
                self.assertEqual("", out.getvalue())
                self.assertTrue(slept.called, "the retry did not pause")

    def test_any_other_removal_error_is_not_retried(self):
        run_dir = self._made()
        with mock.patch.object(rc.shutil, "rmtree",
                               side_effect=PermissionError(13, "denied")) as rmtree, \
                mock.patch.object(rc.time, "sleep"):
            removed = rc.remove_run_dir(run_dir, self.out)
        self.assertFalse(removed)
        self.assertEqual(1, rmtree.call_count)
        self.assertIn("(cleanup did not complete)", self.out.getvalue())
        self.assertTrue(run_dir.is_dir())

    def test_a_new_directory_that_resolves_elsewhere_is_refused_and_left(self):
        outside = self.root / "outside" / "run-elsewhere"
        outside.mkdir(parents=True)
        with mock.patch.object(rc.tempfile, "mkdtemp", return_value=str(outside)):
            run_dir, refusal = rc.make_run_dir()
        self.assertIsNone(run_dir)
        self.assertIsNotNone(refusal)
        self.assertIn("does not resolve beneath", refusal)
        self.assertTrue(outside.is_dir(), "the refused directory was removed")

    def test_file_not_found_counts_as_removed_only_when_the_directory_is_gone(self):
        # R8-12: a FileNotFoundError from inside the tree says one entry vanished, not
        # that the run directory did.
        run_dir = self._made()
        with mock.patch.object(rc.shutil, "rmtree",
                               side_effect=FileNotFoundError(2, "an entry vanished")), \
                mock.patch.object(rc.time, "sleep"):
            removed = rc.remove_run_dir(run_dir, self.out)
        self.assertFalse(removed, "a directory still present was counted as removed")
        self.assertTrue(run_dir.is_dir())
        self.assertIn("(cleanup did not complete)", self.out.getvalue())

        real_rmtree = shutil.rmtree

        def removes_then_raises(path, *args, **kwargs):
            real_rmtree(path)
            raise FileNotFoundError(2, "already gone")

        out = io.StringIO()
        with mock.patch.object(rc.shutil, "rmtree", side_effect=removes_then_raises):
            removed = rc.remove_run_dir(run_dir, out)
        self.assertTrue(removed, out.getvalue())
        self.assertEqual("", out.getvalue())


class ClearReadOnlyTests(unittest.TestCase):
    """chore-0140 (R8-01): the rmtree error handler adds the write bit and follows no link."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_the_write_bit_is_added_and_the_other_bits_are_kept(self):
        path = self.base / "read-only.txt"
        path.write_bytes(b"x\n")
        os.chmod(path, 0o444)
        before = os.lstat(path).st_mode
        retried = []
        with mock.patch.object(rc.os, "chmod") as chmod:
            rc._clear_read_only(retried.append, str(path), None)
        self.assertEqual([str(path)], retried, "the failed call was not tried again")
        chmod.assert_called_once()
        mode = chmod.call_args[0][1]
        self.assertTrue(mode & stat.S_IWRITE, f"{mode:o} lacks the write bit")
        self.assertEqual(before & 0o7777 & ~stat.S_IWRITE, mode & 0o7777 & ~stat.S_IWRITE,
                         f"{before:o} became {mode:o}: bits other than write changed")

    def test_a_link_is_never_followed(self):
        target = self.base / "outside.txt"
        target.write_bytes(b"x\n")
        link = self.base / "link.txt"
        try:
            os.symlink(str(target), str(link))
        except (OSError, NotImplementedError):
            self.skipTest("this platform or account cannot make a symlink")
        retried = []
        with mock.patch.object(rc.os, "chmod") as chmod:
            rc._clear_read_only(retried.append, str(link), None)
        chmod.assert_not_called()
        self.assertEqual([str(link)], retried)

    def test_a_path_reported_as_a_link_is_never_chmodded(self):
        # The same property without needing the privilege to make a link.
        path = self.base / "plain.txt"
        path.write_bytes(b"x\n")
        with mock.patch.object(rc.os.path, "islink", return_value=True), \
                mock.patch.object(rc.os, "chmod") as chmod:
            rc._clear_read_only(lambda _: None, str(path), None)
        chmod.assert_not_called()


if __name__ == "__main__":
    unittest.main()
