"""Acceptance tests for .agents/hooks/skill-reachability-reminder.py (feat-0046).

Derived from docs/spec/cloud-executable.md, S-008 to S-016.

test-quality notes: every scenario is covered at the lowest faithful layer, calling
evaluate() and main() directly with injected streams and a temporary filesystem, matching
the convention in test_hooks.py. Oracles assert the exact emitted object or exact silence,
never "does not crash", because a hook that emits nothing is exactly what a broken one
also produces.

The defect each group protects against:
  reports      - a session starts with nothing loaded and is never told (S-008)
  foreign      - somebody else's skill library is counted as this kit's, so the hook is
                 silent in the exact state S-008 says it must speak in (bug-0021)
  stays quiet  - the hook speaks on every start and becomes a line agents skip (S-010)
  source       - it repeats itself on resume, clear, compact, and fork (S-013)
  writes       - a hook that never writes starts writing a cache or marker (S-014)
  robustness   - a malformed payload takes down the session (S-015)
  no detection - it grows an environment check and answers differently by host (S-016)
"""
import ast
import contextlib
import errno
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
import unittest.mock
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MODULE_PATH = REPO_ROOT / ".agents" / "hooks" / "skill-reachability-reminder.py"

_spec = importlib.util.spec_from_file_location("skill_reachability_reminder", MODULE_PATH)
srr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(srr)


def _analyse(path: Path):
    """Imported top-level modules, called names, and accessed attributes in a source file.

    Structural guards below assert on this rather than on raw text. Scanning text was
    tried first and fired on the word "subprocess" inside a docstring, which is prose
    describing why the hook does NOT spawn one. A guard that fails on its own
    documentation gets loosened until it catches nothing, so it is parsed instead.
    """
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules, calls, attributes = set(), [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module.split(".")[0])
        elif isinstance(node, ast.Call):
            target = node.func
            if isinstance(target, ast.Attribute):
                calls.append(target.attr)
            elif isinstance(target, ast.Name):
                calls.append(target.id)
        elif isinstance(node, ast.Attribute):
            attributes.add(node.attr)
    return modules, calls, attributes


def _attribute_chains(path: Path):
    """Every `name.attr` pair in a source file, for catching reads like `sys.platform`."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {f"{n.value.id}.{n.attr}" for n in ast.walk(tree)
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}


# A library that is genuinely somebody else's. These are the names a stock cloud
# container ships at ~/.claude/skills, taken from the live session recorded in bug-0021,
# where 24 of them silenced the hook with none of this kit installed.
FOREIGN_SKILL_NAMES = ("brand-guidelines", "canvas-design", "docx", "pdf", "pptx", "xlsx")


def place_skill(root: Path, subpath: Path, name="doc-sync"):
    """Create one discoverable skill under root/subpath.

    The default name is a real skill of this kit, because reachability is a question
    about THIS kit's skills and a synthetic `alpha` answers it no. Pass a foreign name
    (or use `place_foreign_library`) for the other side of that question.
    """
    skill = root / subpath / name
    skill.mkdir(parents=True, exist_ok=True)
    (skill / "SKILL.md").write_text(f"---\nname: {name}\n---\n", encoding="utf-8")
    return skill


def place_foreign_library(root: Path, subpath: Path, names=FOREIGN_SKILL_NAMES):
    """Create a whole skill library that belongs to somebody else."""
    return [place_skill(root, subpath, name=name) for name in names]


def payload(source="startup", cwd=None, event="SessionStart"):
    p = {"hook_event_name": event, "source": source}
    if cwd is not None:
        p["cwd"] = str(cwd)
    return p


class ReachabilityTests(unittest.TestCase):
    """S-008 to S-012: what counts as reachable, and what is reported."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.project = self.root / "project"
        self.home = self.root / "home"
        self.project.mkdir()
        self.home.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def test_no_skills_anywhere_is_reported(self):
        # S-008.
        out = srr.evaluate(payload(cwd=self.project), home=self.home)
        self.assertIsNotNone(out, "an unreachable session must be told")
        context = out["hookSpecificOutput"]["additionalContext"]
        self.assertEqual("SessionStart", out["hookSpecificOutput"]["hookEventName"])
        self.assertIn("NO SKILLS REACHABLE", context)

        # The placing command, specifically, and not merely the string "install.py".
        # Independent verification defeated the original assertion by replacing the
        # placing command with "(ask your administrator)": the test still passed, because
        # REPORT separately mentions `install.py --check` in its currency caveat, so the
        # substring survived while the actionable instruction did not. Blanking the
        # currency mention first is what makes this assert the thing it claims to.
        without_currency_note = context.replace("python scripts/install.py --check", "")
        self.assertIn("python scripts/install.py", without_currency_note,
                      "the report must name the command that PLACES skills, not only the "
                      "one that checks whether existing ones are current")

    def test_project_scope_skills_count_as_reachable(self):
        # S-009. The case a cloud session would be fixed by.
        place_skill(self.project, Path(".claude") / "skills")
        self.assertIsNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_user_scope_skills_count_as_reachable(self):
        # S-010, and the ordinary local case.
        place_skill(self.home, Path(".claude") / "skills")
        self.assertIsNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_the_opencode_user_scope_counts_too(self):
        # `.agents/skills` is opencode's USER-scope directory and install.py targets it.
        # A session with only the opencode tree installed is not an unreachable session.
        place_skill(self.home, Path(".agents") / "skills")
        self.assertIsNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_the_opencode_path_does_NOT_count_at_project_scope(self):
        # The defect this hook shipped with, pinned from the unit side. No harness
        # discovers project-scope skills at `.agents/skills`; it is where a kit keeps its
        # sources. Counting it there is what made the hook silent in its own repository.
        place_skill(self.project, Path(".agents") / "skills")
        self.assertIsNotNone(
            srr.evaluate(payload(cwd=self.project), home=self.home),
            "a project-local .agents/skills tree is a source directory, not a discovery "
            "directory; treating it as reachable is the bug the cloud run exposed")

    def test_an_empty_discovery_directory_is_not_reachable(self):
        # --uninstall leaves the parent directory behind, so treating its existence as
        # reachability would report success for a home whose skills were just removed.
        # Verified against the real installer: after an uninstall the tree is
        # .claude/skills with no files under it.
        (self.home / ".claude" / "skills").mkdir(parents=True)
        self.assertIsNotNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_a_directory_without_skill_md_does_not_count(self):
        # A stray directory in the discovery path is not a skill.
        (self.home / ".claude" / "skills" / "notes").mkdir(parents=True)
        (self.home / ".claude" / "skills" / "notes" / "README.md").write_text("x")
        self.assertIsNotNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_a_stale_install_is_still_reachable_and_still_silent(self):
        # S-011. The hook answers reachability, not currency: a skill whose content has
        # drifted from its source is still reachable, and this hook makes no claim about
        # it. Its silence therefore means reachable and never means current.
        skill = place_skill(self.home, Path(".claude") / "skills")
        (skill / "SKILL.md").write_text("---\nname: alpha\n---\nedited since install\n",
                                        encoding="utf-8")
        self.assertIsNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_skills_present_with_no_manifest_are_reachable(self):
        # S-012. The manifest is not consulted at all: reachability is a filesystem
        # question. install.py --check answers the other one and exits 2 for the same
        # home, which test_install.py already pins. Both answers are correct.
        place_skill(self.home, Path(".claude") / "skills")
        self.assertFalse((self.home / "scripts").exists(), "no manifest anywhere")
        self.assertIsNone(srr.evaluate(payload(cwd=self.project), home=self.home))


class ForeignLibraryTests(unittest.TestCase):
    """bug-0021: whose skills were found, not merely whether any were.

    `S-008`'s Given is "a clone where no KIT SKILL is present at project scope or at any
    user-scope discovery directory", and the Proposed Surface defines Reachable as "at
    least one KIT SKILL directory present". Counting any directory holding a SKILL.md
    answers a wider question than the contract asks, and the difference is not
    hypothetical: a stock cloud container ships its own ~/.claude/skills, so the hook was
    silent in a live session with none of this kit installed, which is the exact state
    S-008 says it must speak in.

    The risk running the other way is a recognition so narrow it cries wolf at an adopter
    who installed a subset. `--profile core` is three seeds, so that case has a test here
    too; a reminder that fires on a correct install gets uninstalled within a week, which
    costs more than the miss it fixes.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.project = self.root / "project"
        self.home = self.root / "home"
        self.project.mkdir()
        self.home.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_foreign_library_at_user_scope_is_not_reachability(self):
        # S-008, reproduced from the live cloud run in bug-0021. This is the case the
        # hook shipped wrong: 24 skills at ~/.claude/skills, not one of them from this
        # kit, and the session proceeded with the report suppressed.
        place_foreign_library(self.home, Path(".claude") / "skills")
        out = srr.evaluate(payload(cwd=self.project), home=self.home)
        self.assertIsNotNone(
            out,
            "a home full of somebody else's skills is not this kit installed; the "
            "contract asks whether a KIT skill is reachable and the answer here is no")
        self.assertIn("REACHABLE",
                      out["hookSpecificOutput"]["additionalContext"])

    def test_a_foreign_library_at_the_opencode_user_scope_is_not_reachability(self):
        # Both user-scope directories install.py targets, so a fix that only narrows one
        # of them does not pass.
        place_foreign_library(self.home, Path(".agents") / "skills")
        self.assertIsNotNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_a_foreign_library_at_project_scope_is_not_reachability(self):
        place_foreign_library(self.project, Path(".claude") / "skills")
        self.assertIsNotNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_one_kit_skill_beside_a_foreign_library_is_silence(self):
        # S-010 still holds, and this is the property not to trade away: the foreign
        # library is irrelevant once a kit skill is actually there.
        place_foreign_library(self.home, Path(".claude") / "skills")
        place_skill(self.home, Path(".claude") / "skills", name="fix-batch")
        self.assertIsNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_kit_skills_at_project_scope_only_are_silence(self):
        # S-009, with a foreign library at user scope to prove the two scopes are read
        # independently rather than one masking the other.
        place_foreign_library(self.home, Path(".claude") / "skills")
        place_skill(self.project, Path(".claude") / "skills", name="house-review")
        self.assertIsNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_a_partial_install_is_reachable(self):
        # The cries-wolf risk, from the task's Risks section. `--profile core` seeds
        # three skills, so an adopter can legitimately have a handful and no more.
        # Reporting "nothing reachable" at them is the false positive that gets a
        # reminder uninstalled.
        for name in ("project-bootstrap", "init-worktracking", "pr-describe"):
            place_skill(self.home, Path(".claude") / "skills", name=name)
        self.assertIsNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_a_kit_named_directory_without_skill_md_does_not_count(self):
        # Recognition is by name AND by the structural fact every harness agrees on. An
        # empty `doc-sync/` left behind by a half-finished copy is not a loaded skill.
        (self.home / ".claude" / "skills" / "doc-sync").mkdir(parents=True)
        self.assertIsNotNone(srr.evaluate(payload(cwd=self.project), home=self.home))

    def test_the_report_says_whose_skills_are_missing(self):
        # The old wording ("no skill directory found") is false in front of 24 foreign
        # skills, and a report an agent can see is wrong is a report it discounts.
        place_foreign_library(self.home, Path(".claude") / "skills")
        out = srr.evaluate(payload(cwd=self.project), home=self.home)
        context = out["hookSpecificOutput"]["additionalContext"]
        self.assertIn("kit", context.lower(),
                      "the report must say WHOSE skills are absent, since other skills "
                      "may well be present and loaded")


class ThisRepositoryTests(unittest.TestCase):
    """The hook, run against this repository itself.

    Every other test here builds a synthetic tree, and that is why all of them passed
    while the hook was inert in the one repository that ships it. The first live cloud run
    reported no message at startup; the cause was `.agents/skills` being counted at project
    scope, where this kit keeps its own twenty skill sources.

    A synthetic tree can never catch that, because the thing that broke it is a real
    property of this repository. So this class reads REPO_ROOT's real sources and builds
    no synthetic tree.

    It writes nothing into the checkout. The one test that needs a project-scope install,
    `test_a_real_project_scope_install_here_is_reachable`, runs against a fresh copy of
    this repository's `.agents/skills/` in a temporary root, because placing a skill in the
    checkout's own `.claude/skills/` failed a concurrent acceptance run's test while it was
    there (bug-0136). The copy is of the real sources, so the property is still this
    repository's; `CheckoutIsolationTests` holds the class to it.
    """

    def test_the_kits_own_source_tree_is_not_mistaken_for_installed_skills(self):
        # The exact cloud-clone case: this repository checked out, nothing installed.
        with tempfile.TemporaryDirectory() as empty_home:
            out = srr.evaluate(payload(cwd=REPO_ROOT), home=Path(empty_home))
        self.assertIsNotNone(
            out,
            "a fresh clone of this repository with nothing installed MUST be told. "
            "`.agents/skills/` here is the kit's source tree, not a discovery directory, "
            "and counting it silenced the hook in the environment it exists for")

    def test_the_sources_it_must_not_count_are_actually_there(self):
        # Guards the guard: if this repository ever stopped committing its skills to
        # `.agents/skills/`, the test above would pass for the wrong reason and quietly
        # stop testing anything.
        sources = REPO_ROOT / ".agents" / "skills"
        self.assertTrue(sources.is_dir())
        self.assertTrue(any((d / "SKILL.md").is_file() for d in sources.iterdir()),
                        "the premise of the test above is that these exist")

    def test_the_recognised_names_are_exactly_the_skills_this_kit_ships(self):
        # The standing objection to recognising a kit skill by name is that the list goes
        # stale the moment the catalog changes, and a hook cannot derive it at runtime
        # without importing from this repository, which the hooks module contract forbids.
        # It cannot derive it, but this repository can CHECK it, and that is what makes
        # the objection survivable: rename or drop a skill and this fails by name.
        #
        # Equality rather than a subset, in both directions. A shipped skill missing from
        # the constant is a false alarm waiting for whoever installs only that skill; a
        # constant naming a skill this kit no longer ships is a foreign directory that
        # could silence the hook by collision.
        shipped = {d.name for d in (REPO_ROOT / ".agents" / "skills").iterdir()
                   if (d / "SKILL.md").is_file()}
        self.assertTrue(shipped, "the premise of this test is that skills exist here")
        self.assertEqual(
            shipped, set(srr.KIT_SKILL_NAMES),
            "KIT_SKILL_NAMES in the hook and the skills under .agents/skills/ have "
            "diverged. Adding, renaming, or removing a skill means editing the constant "
            "in the same commit; that edit is the price of a hook that cannot import "
            "from this repository.")

    def test_a_real_project_scope_install_here_is_reachable(self):
        # The other direction, so the fix cannot be "always report". Placing a skill where
        # Claude Code actually discovers project skills must silence it, even though the
        # home is empty.
        #
        # It runs against a copy, not the checkout (bug-0136). Writing the skill into
        # REPO_ROOT/.claude/skills, even briefly, made a second acceptance run from the
        # same checkout see a kit skill at project scope and fail the test above. The copy
        # keeps what this class exists for: it is this repository's real `.agents/skills/`
        # tree, copied fresh each run, so a change to the sources still reaches the test.
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "project"
            shutil.copytree(REPO_ROOT / ".agents" / "skills",
                            project / ".agents" / "skills")
            # The copy must be faithful, or every assertion below is about some other tree.
            def skill_names(root):
                return {d.name for d in (root / ".agents" / "skills").iterdir()
                        if (d / "SKILL.md").is_file()}
            self.assertTrue(skill_names(REPO_ROOT), "the premise is that skills exist here")
            self.assertEqual(skill_names(project), skill_names(REPO_ROOT),
                             "the copy of .agents/skills/ is not this repository's")
            empty_home = Path(tmp) / "home"
            empty_home.mkdir()
            # The copy alone must still report, or the silence below proves nothing about
            # the placed skill: the source-tree case of the first test, on the copy.
            self.assertIsNotNone(srr.evaluate(payload(cwd=project), home=empty_home))
            # Named after a real skill of this kit, not `_reachability_probe`: since
            # bug-0021 the hook recognises a kit skill by directory name, so a probe named
            # anything else would prove the opposite of what this test claims.
            place_skill(project, Path(".claude") / "skills", name="doc-sync")
            self.assertIsNone(srr.evaluate(payload(cwd=project), home=empty_home))


def _is_inside(path, parent: Path) -> bool:
    # os.fsdecode, not os.fspath: a path given as bytes names the same file, and
    # Path(bytes) raises, which would read as "outside" (chore-0140).
    try:
        Path(os.fsdecode(path)).resolve().relative_to(parent)
        return True
    except (ValueError, OSError, TypeError):
        return False


def _is_absolute(path) -> bool:
    """Whether `path`, str, bytes or path-like, is absolute; a descriptor is not."""
    try:
        return os.path.isabs(os.fsdecode(path))
    except TypeError:
        return False


def _project_scope_snapshot(repo: Path):
    """Every path under repo's project-scope discovery directories, sorted.

    Only what the hook reads at project scope, which is what a write by the guarded tests
    would change and what a concurrent run would see. Not the whole of `.claude/`: in a
    main checkout that holds `.claude/worktrees/`, where sibling sessions create and
    delete files at any moment, and a snapshot of it fails for their work, not ours.
    """
    paths = []
    for sub in srr.PROJECT_SKILL_SUBPATHS:
        directory = repo / sub
        if directory.is_dir():
            paths.extend(str(p) for p in directory.rglob("*"))
    return sorted(paths)


class CheckoutWriteRefused(OSError):
    """What the guard raises for a write beneath the checkout.

    An OSError for a read-only filesystem, deliberately not a PermissionError: on Windows
    tempfile.mkdtemp retries a PermissionError up to TMP_MAX times, so a test whose temp
    directory falls inside the checkout would spin for minutes instead of failing.
    """


# An os.open flag that can create, change or empty a file.
_OS_OPEN_WRITE_FLAGS = (os.O_CREAT | os.O_WRONLY | os.O_RDWR | os.O_TRUNC
                        | os.O_APPEND | getattr(os, "O_EXCL", 0))


@contextlib.contextmanager
def _checkout_read_only(repo: Path, tmp_root=None):
    """Refuse and record every write beneath repo; yields the list of recorded writes.

    tmp_root, the system temporary directory by default, is exempt unless it contains
    repo or is repo (a clone under the temp directory, or TMPDIR set to the checkout),
    where exempting it would exempt the whole checkout.
    A call given `dir_fd` and a relative path names a path relative to a descriptor this
    guard cannot place, and is let through; the one caller that does so is shutil.rmtree,
    guarded at entry. With an absolute path the descriptor is ignored, so that call is
    guarded like any other (chore-0140).
    """
    repo = Path(repo).resolve()
    tmp_root = Path(tmp_root if tmp_root is not None else tempfile.gettempdir()).resolve()
    exempt = tmp_root if not _is_inside(repo, tmp_root) else None
    writes = []

    def guarded(path, what, dir_fd=None):
        if dir_fd is not None and not _is_absolute(path):
            return
        if _is_inside(path, repo) and not (exempt and _is_inside(path, exempt)):
            writes.append(f"{what} {path}")
            raise CheckoutWriteRefused(errno.EROFS,
                                       "checkout is read-only in this test", str(path))

    real = {name: getattr(os, name)
            for name in ("mkdir", "open", "replace", "rename", "unlink", "remove", "rmdir",
                         "link", "symlink", "truncate") if hasattr(os, name)}
    real_io_open, real_rmtree = io.open, shutil.rmtree

    def mkdir(path, *args, **kwargs):
        guarded(path, "mkdir", kwargs.get("dir_fd"))
        return real["mkdir"](path, *args, **kwargs)

    def open_(file, mode="r", *args, **kwargs):
        if isinstance(file, (str, bytes, os.PathLike)) and any(
                c in mode for c in "wax+"):
            guarded(file, f"open({mode})")
        return real_io_open(file, mode, *args, **kwargs)

    def os_open(path, flags, *args, **kwargs):
        if flags & _OS_OPEN_WRITE_FLAGS:
            guarded(path, f"os.open({flags:#x})", kwargs.get("dir_fd"))
        return real["open"](path, flags, *args, **kwargs)

    def two_path(name):
        def move(src, dst, *args, **kwargs):
            guarded(src, f"os.{name} from", kwargs.get("src_dir_fd"))
            guarded(dst, f"os.{name} to", kwargs.get("dst_dir_fd"))
            return real[name](src, dst, *args, **kwargs)
        return move

    def one_path(name):
        def remove(path, *args, **kwargs):
            guarded(path, f"os.{name}", kwargs.get("dir_fd"))
            return real[name](path, *args, **kwargs)
        return remove

    def rmtree(path, *args, **kwargs):
        guarded(path, "rmtree")
        return real_rmtree(path, *args, **kwargs)

    def new_name(name):
        # os.link and os.symlink create their second argument; the first is only read
        # (a hard link's source) or is text stored in the link (a symlink's target).
        def make(src, dst, *args, **kwargs):
            guarded(dst, f"os.{name}", kwargs.get("dst_dir_fd", kwargs.get("dir_fd")))
            return real[name](src, dst, *args, **kwargs)
        return make

    def truncate(path, length):
        # A descriptor (an int) is one this guard did not see opened: out of its reach.
        guarded(path, "os.truncate")
        return real["truncate"](path, length)

    patches = [
        ("os.mkdir", mkdir), ("io.open", open_), ("builtins.open", open_),
        ("os.open", os_open), ("os.replace", two_path("replace")),
        ("os.rename", two_path("rename")), ("os.unlink", one_path("unlink")),
        ("os.remove", one_path("remove")), ("os.rmdir", one_path("rmdir")),
        ("shutil.rmtree", rmtree),
    ] + [(f"os.{name}", patch) for name, patch in (
        ("link", new_name("link")), ("symlink", new_name("symlink")),
        ("truncate", truncate)) if name in real]
    with contextlib.ExitStack() as stack:
        for target, replacement in patches:
            stack.enter_context(unittest.mock.patch(target, replacement))
        yield writes


class CheckoutIsolationTests(unittest.TestCase):
    """bug-0136: no test in ThisRepositoryTests writes into the checkout.

    A test that creates `.claude/skills/doc-sync` in the real checkout, even briefly,
    changes what a second acceptance run from the same checkout sees: that run's
    `test_the_kits_own_source_tree_is_not_mistaken_for_installed_skills` finds a kit skill
    at project scope and fails with `unexpectedly None`. Cleaning up afterwards does not
    help, because the window is the problem, so the oracle here is the write itself.

    The class runs each test with the checkout made read-only in a patched path: every
    os.mkdir, write-mode open (builtins.open, io.open, and os.open with a create, write,
    truncate or append flag), os.replace, os.rename, os.unlink, os.remove, os.rmdir,
    os.link, os.symlink, os.truncate and shutil.rmtree aimed beneath REPO_ROOT, its path
    given as str, bytes or a path object, is refused and recorded, and the recorded list
    must be empty. The system temporary directory is exempt only when it sits inside the
    checkout, never when it contains it. Afterwards the project-scope discovery directory
    must be unchanged, a backstop for a route the patches miss.

    Out of its reach: a subprocess's writes, and anything written through a C extension or
    a file descriptor the guard did not see opened. The patches live in this process only;
    the after-the-run snapshot catches a write of that kind only if it lands at project
    scope and outlives the test.
    """

    def _run_with_checkout_read_only(self, test_name):
        result = unittest.TestResult()
        with _checkout_read_only(REPO_ROOT) as writes:
            ThisRepositoryTests(test_name).run(result)
        return writes, result

    def test_every_this_repository_test_writes_nothing_into_the_checkout(self):
        names = unittest.TestLoader().getTestCaseNames(ThisRepositoryTests)
        self.assertIn("test_a_real_project_scope_install_here_is_reachable", names,
                      "the premise of this test is that the install test exists")
        before = _project_scope_snapshot(REPO_ROOT)
        for name in names:
            with self.subTest(test=name):
                writes, result = self._run_with_checkout_read_only(name)
                self.assertEqual(
                    writes, [],
                    f"{name} wrote into the checkout; a concurrent run from the same "
                    "checkout sees those files (bug-0136)")
                problems = [str(e[1]) for e in result.errors + result.failures]
                self.assertTrue(result.wasSuccessful(),
                                f"{name} did not pass with the checkout read-only: "
                                f"{problems}")
        after = _project_scope_snapshot(REPO_ROOT)
        self.assertEqual(before, after,
                         "the checkout's project-scope discovery directory changed "
                         "across the run")


class CheckoutGuardTests(unittest.TestCase):
    """The guard CheckoutIsolationTests uses, tried on a throwaway checkout.

    A guard that cannot fail is unchecked. Each test here shows one way the guard could be
    fooled, or blinded, and that it is not.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name).resolve()
        self.repo = self.base / "checkout"
        self.repo.mkdir()
        # A temporary root unrelated to the fake checkout, so the temp exemption is out of
        # play except in the tests that are about it.
        self.elsewhere = self.base / "elsewhere"
        self.elsewhere.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def _outside(self, name):
        path = self.elsewhere / name
        path.write_text("x", encoding="utf-8")
        return path

    def _dir_fd(self, directory):
        """A descriptor for `directory`, closed at cleanup, or a stand-in where none opens.

        Windows cannot open a directory with os.open, and supports no dir_fd at all; the
        stand-in only has to be a value that is not None, since the guard decides before
        the real call is made.
        """
        try:
            fd = os.open(directory, os.O_RDONLY)
        except OSError:
            return 0
        self.addCleanup(os.close, fd)
        return fd

    @unittest.skipUnless(os.mkdir in os.supports_dir_fd, "this platform has no dir_fd")
    def test_a_relative_path_with_dir_fd_is_let_through(self):
        # The other half of the dir_fd rule: shutil.rmtree's own calls are relative to a
        # descriptor and must still pass, or the guard breaks every rmtree it allows.
        fd = self._dir_fd(self.elsewhere)
        with _checkout_read_only(self.repo, tmp_root=self.base / "unrelated") as writes:
            os.mkdir("relative-dir", dir_fd=fd)
        self.assertEqual(writes, [])
        self.assertTrue((self.elsewhere / "relative-dir").is_dir())

    def test_churn_under_worktrees_does_not_change_the_snapshot(self):
        # In a main checkout `.claude/worktrees/` holds sibling sessions' worktrees, which
        # create and delete files at any moment, skill directories included. The snapshot
        # must not see them, or the isolation test fails whenever a sibling is busy.
        worktrees = self.repo / ".claude" / "worktrees"
        (worktrees / "sibling-a").mkdir(parents=True)
        (worktrees / "sibling-a" / "old.txt").write_text("x", encoding="utf-8")
        (self.repo / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        before = _project_scope_snapshot(self.repo)
        (worktrees / "sibling-a" / "old.txt").unlink()
        place_skill(worktrees / "sibling-b", Path(".claude") / "skills", name="doc-sync")
        (self.repo / ".claude" / "settings.local.json").write_text("{}", encoding="utf-8")
        self.assertEqual(before, _project_scope_snapshot(self.repo))

    def test_a_skill_placed_at_project_scope_changes_the_snapshot(self):
        # Guards the test above: a snapshot that saw nothing would pass it.
        before = _project_scope_snapshot(self.repo)
        place_skill(self.repo, Path(".claude") / "skills", name="doc-sync")
        self.assertNotEqual(before, _project_scope_snapshot(self.repo))

    def test_every_write_route_into_the_checkout_is_refused(self):
        # Every file and directory a route needs is made before the guard is on, so a
        # refusal can only come from the route itself.
        def inside(name):
            path = self.repo / name
            path.write_text("x", encoding="utf-8")
            return path

        def inside_dir(name):
            path = self.repo / name
            path.mkdir()
            return path

        repo, out = self.repo, self.elsewhere
        routes = {
            "os.mkdir": lambda: os.mkdir(repo / "new-dir"),
            "open(w)": lambda: open(repo / "new.txt", "w").close(),
            "shutil.rmtree": (lambda p: shutil.rmtree(p), inside_dir("tree")),
            "os.open(O_CREAT)": lambda: os.close(
                os.open(repo / "created", os.O_CREAT | os.O_WRONLY)),
            "os.open(O_RDWR)": (lambda p: os.close(os.open(p, os.O_RDWR)),
                                inside("rdwr")),
            "os.open(O_WRONLY|O_TRUNC)": (
                lambda p: os.close(os.open(p, os.O_WRONLY | os.O_TRUNC)),
                inside("trunc")),
            "os.replace into": (lambda p: os.replace(p, repo / "replaced"),
                                self._outside("r-src")),
            "os.replace out of": (lambda p: os.replace(p, out / "r-dst"),
                                  inside("r-out")),
            "os.rename into": (lambda p: os.rename(p, repo / "renamed"),
                               self._outside("n-src")),
            "os.rename out of": (lambda p: os.rename(p, out / "n-dst"),
                                 inside("n-out")),
            # Looked up at call time, so the patched function is the one called.
            "os.unlink": (lambda p: os.unlink(p), inside("unlinked")),
            "os.remove": (lambda p: os.remove(p), inside("removed")),
            "os.rmdir": (lambda p: os.rmdir(p), inside_dir("emptied")),
            # chore-0140: three routes the bug-0136 guard did not patch.
            "os.link into": (lambda p: os.link(p, repo / "hard-linked"),
                             self._outside("l-src")),
            "os.symlink into": (lambda p: os.symlink(p, repo / "sym-linked"),
                                self._outside("s-src")),
            "os.truncate": (lambda p: os.truncate(p, 0), inside("truncated")),
            # A path given as bytes is the same path.
            "os.mkdir(bytes)": lambda: os.mkdir(os.fsencode(repo / "bytes-dir")),
            # With an absolute path the OS ignores dir_fd, so the call writes where the
            # path says; only a relative path is the descriptor's to place.
            "os.mkdir(absolute, dir_fd)": lambda: os.mkdir(repo / "fd-dir",
                                                           dir_fd=self._dir_fd(out)),
        }
        for what, route in routes.items():
            act, arg = route if isinstance(route, tuple) else (lambda _: route(), None)
            with self.subTest(route=what):
                with _checkout_read_only(repo, tmp_root=out) as writes:
                    with self.assertRaises(CheckoutWriteRefused):
                        act(arg)
                self.assertEqual(len(writes), 1, writes)

    def test_reading_the_checkout_is_not_refused(self):
        # The other direction: a guard that refused everything would pass the test above
        # and fail every real test for the wrong reason.
        source = self.repo / "read.txt"
        source.write_text("x", encoding="utf-8")
        with _checkout_read_only(self.repo, tmp_root=self.elsewhere) as writes:
            with open(source, encoding="utf-8") as fh:
                fh.read()
            os.close(os.open(source, os.O_RDONLY))
            os.mkdir(self.elsewhere / "fine")
            os.replace(self._outside("a"), self.elsewhere / "b")
        self.assertEqual(writes, [])

    def test_a_temp_root_that_contains_the_checkout_exempts_nothing(self):
        # With TMPDIR set to the checkout, or the checkout cloned under the system temp
        # directory, exempting the temp root would switch the guard off entirely.
        for label, tmp_root in (("parent", self.base), ("the checkout", self.repo)):
            with self.subTest(tmp_root=label):
                with _checkout_read_only(self.repo, tmp_root=tmp_root) as writes:
                    with self.assertRaises(CheckoutWriteRefused):
                        os.mkdir(self.repo / f"made-under-{label.replace(' ', '-')}")
                self.assertEqual(len(writes), 1, writes)

    def test_a_temp_root_inside_the_checkout_stays_exempt(self):
        inner = self.repo / "tmp"
        inner.mkdir()
        with _checkout_read_only(self.repo, tmp_root=inner) as writes:
            os.mkdir(inner / "scratch")
        self.assertEqual(writes, [])

    def test_an_empty_copy_of_the_sources_fails_the_install_test(self):
        # Replacing the copy with an empty directory must fail the install test, or it no
        # longer runs on this repository's real sources.
        def empty_copytree(src, dst, *args, **kwargs):
            Path(dst).mkdir(parents=True)
            return dst

        result = unittest.TestResult()
        with unittest.mock.patch("shutil.copytree", empty_copytree):
            ThisRepositoryTests(
                "test_a_real_project_scope_install_here_is_reachable").run(result)
        self.assertFalse(result.wasSuccessful(),
                         "the install test passed on an empty copy of .agents/skills/")


class SourceTests(unittest.TestCase):
    """S-013: only a genuinely new session fires."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def test_startup_fires(self):
        self.assertIsNotNone(
            srr.evaluate(payload("startup", cwd=self.root), home=self.home))

    def test_the_continuing_sources_do_not_fire(self):
        # Each is a session whose agent has already been told. Tested one at a time so a
        # failure names which source regressed.
        for source in ("resume", "clear", "compact", "fork"):
            with self.subTest(source=source):
                self.assertIsNone(
                    srr.evaluate(payload(source, cwd=self.root), home=self.home),
                    f"source {source} must not fire even when unreachable")

    def test_another_event_does_not_fire(self):
        # Two-stage filtering: the harness matcher is coarse, this is the precise check.
        self.assertIsNone(
            srr.evaluate(payload("startup", cwd=self.root, event="PostToolUse"),
                         home=self.home))


class SideEffectTests(unittest.TestCase):
    """S-014: it writes nothing, in every case."""

    def _tree(self, root):
        return sorted(str(p.relative_to(root)) for p in root.rglob("*"))

    def test_the_reporting_path_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project").mkdir()
            (root / "home").mkdir()
            before = self._tree(root)
            srr.evaluate(payload(cwd=root / "project"), home=root / "home")
            self.assertEqual(before, self._tree(root),
                             "the hook must not create a cache, marker, or log")

    def test_the_silent_path_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            home = root / "home"
            place_skill(home, Path(".claude") / "skills")
            before = self._tree(root)
            srr.evaluate(payload(cwd=root), home=home)
            self.assertEqual(before, self._tree(root))

    def test_main_writes_nothing_including_into_the_home_it_resolves(self):
        # The two snapshot tests above cover evaluate() and only the tree they created.
        # Independent verification defeated them three ways: a marker written into
        # Path.home(), a log written from main() rather than evaluate(), and a write into
        # the system temp directory. This covers the first two by steering Path.home() at
        # a snapshotted directory and going through main().
        saved = dict(os.environ)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                os.environ["HOME"] = str(root)
                os.environ["USERPROFILE"] = str(root)
                before = self._tree(root)
                out = io.StringIO()
                srr.main(stdin=io.StringIO(json.dumps(payload(cwd=root))), stdout=out)
                self.assertEqual(before, self._tree(root),
                                 "main() must not write into the home it resolves")
        finally:
            os.environ.clear()
            os.environ.update(saved)

    def test_the_source_performs_no_write_of_any_kind(self):
        # A structural guard for the third mutation, a write into the system temp
        # directory, which no snapshot of a directory the test controls can ever catch.
        # The honest way to keep "writes nothing anywhere" true is not to have a write
        # call in the file. The one permitted write is to the injected stdout.
        #
        # Parsed rather than substring-matched. The first version of the sibling guard
        # below scanned raw text and failed on the word "subprocess" appearing inside a
        # docstring, which is prose, not behaviour. A guard that fires on documentation
        # gets loosened until it fires on nothing.
        modules, calls, attributes = _analyse(MODULE_PATH)

        for forbidden in ("tempfile", "shutil"):
            with self.subTest(module=forbidden):
                self.assertNotIn(forbidden, modules)

        for forbidden in ("open", "write_text", "write_bytes", "mkdir", "touch",
                          "unlink", "rmdir", "remove"):
            with self.subTest(call=forbidden):
                self.assertNotIn(forbidden, calls,
                                 f"{forbidden}() writes; this hook must not")

        self.assertIn("write", attributes, "stdout.write is expected")
        self.assertEqual(1, calls.count("write"),
                         "exactly one write call, and it is to the injected stdout")


class RobustnessTests(unittest.TestCase):
    """S-015: an unreadable payload leaves the session unchanged."""

    def run_main(self, text):
        out = io.StringIO()
        code = srr.main(stdin=io.StringIO(text), stdout=out)
        return code, out.getvalue()

    def test_malformed_json_is_silent_and_exits_zero(self):
        code, out = self.run_main("{not json")
        self.assertEqual(0, code)
        self.assertEqual("", out)

    def test_empty_stdin_is_silent_and_exits_zero(self):
        code, out = self.run_main("")
        self.assertEqual(0, code)
        self.assertEqual("", out)

    def test_a_non_object_payload_is_silent(self):
        code, out = self.run_main("[1, 2, 3]")
        self.assertEqual(0, code)
        self.assertEqual("", out)

    def test_a_payload_missing_every_field_is_silent(self):
        code, out = self.run_main("{}")
        self.assertEqual(0, code)
        self.assertEqual("", out)

    def test_main_emits_exactly_one_json_object_when_it_fires(self):
        # main() resolves the user scope through Path.home() and takes no injection point
        # for it, which is correct for a hook: the streams are injectable because the
        # module contract requires it, and nothing else needs to be. So this steers
        # Path.home() through the environment it reads, covering both platforms, rather
        # than reaching into the module. Without it this test passes or fails depending on
        # whether the machine running it happens to have skills installed.
        saved = dict(os.environ)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["HOME"] = tmp          # POSIX
                os.environ["USERPROFILE"] = tmp   # Windows
                code, out = self.run_main(json.dumps(payload(cwd=tmp)))
        finally:
            os.environ.clear()
            os.environ.update(saved)

        self.assertEqual(0, code)
        parsed = json.loads(out)  # raises if it is not exactly one object
        self.assertIn("hookSpecificOutput", parsed)
        self.assertEqual("SessionStart", parsed["hookSpecificOutput"]["hookEventName"])


class CommittedRegistrationTests(unittest.TestCase):
    """The one registration this kit commits rather than prints.

    It had no test at all, which independent verification found by noticing that the
    interpreter disagreed with every other wiring in the kit. `.claude/settings.json` said
    `python`, while `install.py`'s hook_interpreter() returns `python3` off Windows,
    `.codex/hooks.json` uses `python3`, and the opencode adapter probes both and says in a
    comment that most platforms ship `python3`. `python3` is the portable default: cloud
    sessions run on Linux, where many distributions ship no `python`, and macOS has not
    since 12.3.

    The class of failure being guarded against is registered-and-inert, which is silent in
    the worst available way: the interpreter does not resolve, the hook never launches,
    nothing is emitted, and the session proceeds looking exactly as it would if skills were
    reachable. That is observed rather than argued, from the opposite direction, in
    feat-0038's Windows Store-alias failure on `python3`.

    What is deliberately not claimed here is that the first draft would have failed in the
    environment this file exists to serve. That counterfactual was falsified the first time
    anyone measured: observation 3 of the 2026-08-21 reachability run found
    /usr/local/bin/python3 and /usr/local/bin/python both present in a cloud container
    reporting Linux and Python 3.11.15, so `python` would have launched there, on that date.
    One container on one day is not a claim about every environment, which is why `python3`
    stays and why these assertions are unchanged: the reason is the portable default across
    environments nobody here has measured, not a proven break in a measured one.
    """

    SETTINGS = REPO_ROOT / ".claude" / "settings.json"

    def setUp(self):
        self.parsed = json.loads(self.SETTINGS.read_text(encoding="utf-8"))
        entries = self.parsed["hooks"]["SessionStart"]
        self.assertEqual(1, len(entries), "one matcher block")
        self.entry = entries[0]
        self.command = self.entry["hooks"][0]["command"]

    def test_it_is_committed(self):
        # The whole point. A user-level registration does not reach a cloud session, so an
        # untracked file here would leave the hook unregistered where it is needed.
        tracked = subprocess.run(["git", "ls-files", ".claude/settings.json"],
                                 cwd=str(REPO_ROOT), capture_output=True, text=True)
        self.assertIn("settings.json", tracked.stdout)

    def test_the_interpreter_resolves_on_every_platform_this_file_has_to_reach(self):
        # Both names, in that order, since bug-0050. `python3` leads because cloud sessions
        # are Linux, where `python` frequently does not exist and this exception exists for
        # them. `python` follows because on Windows `python3` is the Microsoft Store alias,
        # a stub that exits without running anything, which had left this hook inert on
        # every session start in this checkout for three weeks.
        #
        # This assertion used to read `startswith("python3 ")` and stop there, and it
        # passed throughout that period: it pinned the half of the decision that was right
        # and could not see the half that was wrong.
        self.assertTrue(self.command.startswith("python3 "),
                        "python3 no longer leads, so a cloud session on Linux without "
                        "`python` would take the wrong branch first")
        self.assertIn("|| python ", self.command,
                      "there is no fallback, so on Windows `python3` resolves to the Store "
                      "alias and the hook is placed, registered, and never run")

    def test_it_registers_the_reachability_hook_on_a_new_session_only(self):
        self.assertEqual("startup", self.entry["matcher"])
        self.assertIn("skill-reachability-reminder.py", self.command)

    def test_the_registered_script_exists_at_the_path_named(self):
        # A repository-relative path, so a fresh clone runs the hook in the checkout with
        # nothing installed, which is the state it reports on. If the path is wrong the
        # hook is inert and silent, the same failure by another route.
        # Every `.py` token, because the command is an interpreter fallback since bug-0050
        # and names the script once per branch. Splitting on the first space took the whole
        # remainder as one path and broke on the second branch.
        named = [tok.strip("'\"") for tok in self.command.split() if tok.endswith(".py")]
        self.assertTrue(named, "the command names no script at all")
        for rel in named:
            with self.subTest(path=rel):
                self.assertTrue((REPO_ROOT / rel).is_file(), f"{rel} does not exist")

    def test_the_exception_is_documented_where_the_rule_it_bends_lives(self):
        # AGENTS.md states hook installation is opt-in. This file breaks that for every
        # collaborator, so the carve-out has to be written beside the rule rather than
        # discovered by whoever notices the file.
        agents = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(".claude/settings.json", agents)
        self.assertIn("skill-reachability-reminder.py", agents)

    def test_the_committed_file_registers_exactly_one_hook(self):
        # AGENTS.md bounds the exception to one non-blocking hook and says a second is a
        # new decision. This is that sentence made mechanical.
        all_hooks = [h for entries in self.parsed["hooks"].values()
                     for e in entries for h in e["hooks"]]
        self.assertEqual(1, len(all_hooks),
                         "AGENTS.md bounds this exception to one hook; adding another is "
                         "a new decision, not a change to make quietly")


class NoEnvironmentDetectionTests(unittest.TestCase):
    """S-016: the answer does not depend on where it runs."""

    def test_output_is_byte_identical_across_differing_environments(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "project").mkdir()
            (root / "home").mkdir()
            args = (payload(cwd=root / "project"),)
            kwargs = {"home": root / "home"}

            first = srr.evaluate(*args, **kwargs)
            saved = dict(os.environ)
            try:
                # Plausible cloud-ish markers. None of them may change the answer.
                os.environ["CI"] = "true"
                os.environ["CLAUDE_CODE_CLOUD"] = "1"
                os.environ["CODESPACES"] = "true"
                second = srr.evaluate(*args, **kwargs)
            finally:
                os.environ.clear()
                os.environ.update(saved)

        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))

    def test_the_source_reads_no_environment(self):
        # A structural guard: the honest way to keep S-016 true is not to look. If this
        # ever needs relaxing, that is a contract change, not a test to loosen.
        #
        # The list was three entries and independent verification walked through it twice:
        # host detection via socket.gethostname() survived, and so would `sys.platform ==`
        # since it contains no "platform." substring. Both are exactly the environment
        # sniffing S-016 forbids. Widened, and the byte-identical test below is the weaker
        # of the two guards because it can only catch detection through variables it
        # happens to set.
        modules, calls, _attributes = _analyse(MODULE_PATH)

        # You cannot read the environment without importing one of these. `sys` is
        # legitimately imported for stdin and stdout, so it is handled separately below.
        for forbidden in ("os", "platform", "socket", "subprocess"):
            with self.subTest(module=forbidden):
                self.assertNotIn(forbidden, modules,
                                 f"importing {forbidden} is how environment detection "
                                 f"gets in; S-016 says the hook does not look")

        for forbidden in ("getenv", "gethostname", "uname", "system"):
            with self.subTest(call=forbidden):
                self.assertNotIn(forbidden, calls)

        # sys.platform reads the environment without importing anything new, and contains
        # no "platform." substring, so the previous text-scanning version missed it.
        chains = _attribute_chains(MODULE_PATH)
        for forbidden in ("sys.platform", "os.name", "os.environ", "os.sep"):
            with self.subTest(chain=forbidden):
                self.assertNotIn(forbidden, chains)

    def test_only_the_listed_sources_fire(self):
        # FIRING_SOURCES is an allowlist and must stay one. Inverting it to a denylist of
        # the four continuing sources survived every existing test, because every source
        # anyone thought to test was named in it. An unknown source is the case that
        # separates the two shapes, and an allowlist is the safer default: a source added
        # by the harness later stays silent until someone decides it should not.
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(
                srr.evaluate(payload("some-future-source", cwd=tmp), home=Path(tmp)),
                "an unrecognised source must not fire; FIRING_SOURCES is an allowlist")


if __name__ == "__main__":
    unittest.main()
