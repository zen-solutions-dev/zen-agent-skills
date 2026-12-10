"""Acceptance tests for in-flight work and changes, read from git (feat-0067).

Derived from `docs/spec/sitrep.md`, scenarios S-008, S-009, S-011 and S-039, with S-010 run again
now that a board without task tracking has in-flight work to carry. Each test names the scenario
it proves in its docstring.

test-quality notes: every scenario here is a fact about git state, so each runs against a real
throwaway repository with real worktrees, branches, and a local bare remote. A fake of
`git worktree list` would prove only that the parser reads the fake.

The defect each group protects against:
  worktrees   - uncommitted work reads as nothing in progress, the prototype's failure (S-008)
  branches    - unmerged or unpushed work is invisible (S-009)
  base        - the board compares against the wrong branch and says nothing (S-009, S-039)
  changes     - a closed task reads as updated, or an update as nothing (S-011)
"""
import contextlib
import importlib.util
import io
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / ".agents" / "skills" / "sitrep" / "scripts" / "sitrep.py"

_spec = importlib.util.spec_from_file_location("sitrep_git_under_test", SCRIPT)
sitrep = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sitrep)

GIT_IDENTITY = {
    "GIT_AUTHOR_NAME": "sitrep test", "GIT_AUTHOR_EMAIL": "sitrep@example.invalid",
    "GIT_COMMITTER_NAME": "sitrep test", "GIT_COMMITTER_EMAIL": "sitrep@example.invalid",
}


def run_git(cwd, *args):
    env = dict(os.environ)
    env.update(GIT_IDENTITY)
    proc = subprocess.run(["git", "-c", "commit.gpgsign=false", *args],
                          cwd=cwd, check=True, capture_output=True, text=True, env=env)
    return proc.stdout.strip()


def _writable_then_retry(func, path, _exc):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def scratch_dir(test, prefix):
    path = Path(tempfile.mkdtemp(prefix=prefix))
    test.addCleanup(shutil.rmtree, path, onerror=_writable_then_retry)
    return path


class ThrowawayRepo:
    def __init__(self, test, branch="main"):
        self.dir = scratch_dir(test, "sitrep-git-")
        run_git(self.dir, "init", "-q", "-b", branch)

    def write(self, rel, text):
        path = self.dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message="commit"):
        run_git(self.dir, "add", "-A")
        run_git(self.dir, "commit", "-q", "--allow-empty", "-m", message)
        return run_git(self.dir, "rev-parse", "HEAD")


def task_text(task_id, extra=""):
    return (f"---\nid: {task_id}\ntitle: Task {task_id}\ntype: feat\nstatus: open\npriority: P2\n"
            f"parent: \"a goal\"\ndepends_on: []\ncreated: 2026-09-11\n---\n\n## Problem\n\nX.\n{extra}")


class WorktreeTests(unittest.TestCase):

    def test_s008_uncommitted_work_in_a_worktree_is_in_flight(self):
        """S-008: a worktree with uncommitted changes is in flight, with its branch and count.

        No task file says `in_progress`, which is the state every repository of the author's was
        in when the prototype reported nothing in progress.
        """
        repo = ThrowawayRepo(self)
        repo.write(".quests/feat-0001-a.md", task_text("feat-0001"))
        repo.commit()
        target = scratch_dir(self, "sitrep-wt-") / "feature"
        run_git(repo.dir, "worktree", "add", "-q", str(target), "-b", "feature")
        (target / "new.txt").write_text("unadded work\n", encoding="utf-8")
        (target / ".quests" / "feat-0001-a.md").write_text(task_text("feat-0001", "edited\n"),
                                                          encoding="utf-8")

        board = sitrep.build_board(repo.dir)
        worktrees = [e for e in board["in_flight"] if e["kind"] == "worktree"]
        self.assertEqual(len(worktrees), 1, board["in_flight"])
        self.assertEqual(Path(worktrees[0]["name"]).resolve(), target.resolve())
        self.assertEqual(worktrees[0]["branch"], "feature")
        self.assertEqual(worktrees[0]["changed_paths"], 2)
        self.assertEqual(worktrees[0]["tier"], "purple")

    def test_s008_a_clean_worktree_is_not_in_flight(self):
        """S-008: a worktree with nothing uncommitted is not listed."""
        repo = ThrowawayRepo(self)
        repo.write("a.txt", "a\n")
        repo.commit()
        board = sitrep.build_board(repo.dir)
        self.assertEqual([e for e in board["in_flight"] if e["kind"] == "worktree"], [])


class BranchTests(unittest.TestCase):

    def test_s009_a_branch_with_unmerged_commits_is_in_flight(self):
        """S-009: a branch holding commits `main` lacks is listed, with how many; a merged one is not."""
        repo = ThrowawayRepo(self)
        repo.write("a.txt", "a\n")
        repo.commit()
        run_git(repo.dir, "branch", "merged")
        run_git(repo.dir, "switch", "-q", "-c", "feature")
        repo.write("b.txt", "b\n")
        repo.commit("feature work")
        run_git(repo.dir, "switch", "-q", "main")

        board = sitrep.build_board(repo.dir)
        branches = [(e["name"], e["unmerged_commits"]) for e in board["in_flight"]
                    if e["kind"] == "branch"]
        self.assertEqual(branches, [("feature", 1)])

    def test_s009_the_default_branch_of_origin_is_the_base_branch(self):
        """S-009, the surface's default: with no declaration, `origin`'s default branch wins."""
        repo = ThrowawayRepo(self)
        repo.write("a.txt", "a\n")
        repo.commit()
        remote = scratch_dir(self, "sitrep-remote-") / "origin.git"
        run_git(remote.parent, "init", "-q", "--bare", "-b", "main", str(remote))
        run_git(repo.dir, "remote", "add", "origin", str(remote))
        run_git(repo.dir, "push", "-q", "origin", "main")
        run_git(repo.dir, "remote", "set-head", "origin", "main")
        repo.write("local.txt", "not pushed\n")
        repo.commit("unpushed")

        self.assertEqual(sitrep.resolve_integration(repo.dir), ("origin/main", None))
        board = sitrep.build_board(repo.dir)
        self.assertEqual([(e["name"], e["unmerged_commits"]) for e in board["in_flight"]
                          if e["kind"] == "branch"], [("main", 1)])

    def test_s009_a_declared_branch_that_does_not_exist_is_reported(self):
        """S-009's surface: a declared base branch that does not resolve is named, not replaced."""
        repo = ThrowawayRepo(self)
        repo.write("a.txt", "a\n")
        repo.commit()
        self.assertEqual(sitrep.resolve_integration(repo.dir, "developer"),
                         (None, "base branch not found: developer"))


class NoBaseBranchTests(unittest.TestCase):

    def test_s039_a_repository_with_no_base_branch_reports_no_branches_and_says_so(self):
        """S-039: no declaration, no `origin`, no `main`: no branches, worktrees still, and the notice."""
        repo = ThrowawayRepo(self, branch="trunk")
        repo.write("a.txt", "a\n")
        repo.commit()
        run_git(repo.dir, "switch", "-q", "-c", "feature")
        repo.write("b.txt", "b\n")
        repo.commit()
        repo.write("dirty.txt", "uncommitted\n")

        board = sitrep.build_board(repo.dir)
        self.assertIn("no base branch", board["notices"])
        self.assertEqual([e for e in board["in_flight"] if e["kind"] == "branch"], [])
        self.assertEqual([e["kind"] for e in board["in_flight"]], ["worktree"])


class ChangedSinceTests(unittest.TestCase):

    def test_s011_changes_since_a_revision_are_summarised(self):
        """S-011: the commit count, the task moved into `done/` as closed, the one edited as updated."""
        repo = ThrowawayRepo(self)
        repo.write(".quests/feat-0001-to-close.md", task_text("feat-0001"))
        repo.write(".quests/feat-0002-to-edit.md", task_text("feat-0002"))
        base = repo.commit("base")
        (repo.dir / ".quests" / "done").mkdir()
        run_git(repo.dir, "mv", ".quests/feat-0001-to-close.md", ".quests/done/feat-0001-to-close.md")
        repo.write(".quests/feat-0002-to-edit.md", task_text("feat-0002", "\nMore detail.\n"))
        repo.commit("close one, edit one")
        repo.write("notes.txt", "unrelated\n")
        repo.commit("unrelated")

        board = sitrep.build_board(repo.dir, since=base)
        self.assertEqual(board["changed"],
                         {"commits": 2, "closed": ["feat-0001"], "updated": ["feat-0002"]})


class OldTrackerNameTests(unittest.TestCase):
    """`.tasks/`, the tracker's name before the rename to quests (feat-0101), is not read.

    v0.2.0 read it as an alias with a warning (`feat-0103`); v0.3.0 removed it (R2-10,
    `chore-0142`). A board over a repository that still has it says how many files went
    unread and names the move, and never shows a Green zero it did not count.
    """

    OPEN_QUESTION = "\n## Open question\n\nWhich one?\n"

    def _figure(self, board, name):
        return next(f for f in board["figures"] if f["name"] == name)

    def test_only_the_old_directory_is_not_read_and_its_figures_are_not_known(self):
        repo = ThrowawayRepo(self)
        repo.write(".tasks/feat-0001-asks.md", task_text("feat-0001", self.OPEN_QUESTION))
        repo.write(".tasks/feat-0002-waits.md",
                   task_text("feat-0002").replace("depends_on: []", "depends_on: [feat-0001]"))
        repo.write(".tasks/done/feat-0003-shut.md", task_text("feat-0003"))
        repo.commit()
        board = sitrep.build_board(repo.dir)
        self.assertEqual((board["waiting"], board["blocked"], board["planned"]), ([], [], []))
        for name in ("waiting on you", "blocked"):
            with self.subTest(figure=name):
                figure = self._figure(board, name)
                self.assertIsNone(figure["value"], figure)
                self.assertEqual(figure["tier"], "white", figure)
        moved = [n for n in board["notices"] if "git mv .tasks .quests" in n]
        self.assertEqual(len(moved), 1, board["notices"])
        self.assertIn("3 files", moved[0])
        self.assertIn("v0.3.0", moved[0])
        self.assertNotIn("no task tracking", board["notices"])

    def _old_tasks(self, repo):
        repo.write(".tasks/feat-0001-asks.md", task_text("feat-0001", self.OPEN_QUESTION))
        repo.write(".tasks/feat-0002-waits.md",
                   task_text("feat-0002").replace("depends_on: []", "depends_on: [feat-0001]"))

    def _assert_not_known_with_the_old_tracker_notice(self, board):
        for name in ("waiting on you", "blocked"):
            with self.subTest(figure=name):
                figure = self._figure(board, name)
                self.assertIsNone(figure["value"], figure)
                self.assertEqual(figure["tier"], "white", figure)
        self.assertFalse([n for n in board["notices"] if n.startswith("both .quests/")],
                         board["notices"])
        moved = [n for n in board["notices"] if "git mv .tasks .quests" in n]
        self.assertEqual(len(moved), 1, board["notices"])
        self.assertIn("2 files", moved[0])
        return moved[0]

    def test_a_quests_scaffold_with_no_task_file_beside_the_old_directory_is_not_known(self):
        """S-042 as amended: `.quests/` holding only a README is not a tracker the board read."""
        repo = ThrowawayRepo(self)
        repo.write(".quests/README.md", "# Quests\n")
        self._old_tasks(repo)
        repo.commit()
        board = sitrep.build_board(repo.dir)
        self._assert_not_known_with_the_old_tracker_notice(board)

    def test_a_tracked_quests_link_to_the_old_directory_is_not_known_and_named(self):
        """S-042 as amended: a `.quests` link to `.tasks/`, which git lists as one entry.

        The link is written straight into the index as a symbolic-link entry (mode 120000),
        so the test sees what git reports on every platform, whether or not this one can make
        a link on disk. The advice names the link first, since `git mv .tasks .quests` cannot
        succeed while it is there.
        """
        repo = ThrowawayRepo(self)
        self._old_tasks(repo)
        run_git(repo.dir, "add", "-A")
        blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=repo.dir, check=True,
                              capture_output=True, text=True, input=".tasks").stdout.strip()
        run_git(repo.dir, "update-index", "--add", "--cacheinfo", f"120000,{blob},.quests")
        run_git(repo.dir, "commit", "-q", "-m", "link the new name to the old directory")
        self.assertIn(".quests", run_git(repo.dir, "ls-files", "--", ".quests").splitlines())
        board = sitrep.build_board(repo.dir)
        notice = self._assert_not_known_with_the_old_tracker_notice(board)
        self.assertIn("link", notice)
        self.assertIn("git rm .quests", notice)
        self.assertLess(notice.index("git rm .quests"), notice.index("git mv .tasks .quests"))

    def test_a_tracked_quests_file_that_is_not_a_link_is_not_called_a_link(self):
        """`chore-0148` item 4: a plain `.quests` file is the same bare entry to `ls-files`.

        Only a symbolic-link entry (mode 120000) is named a link. Any other `.quests` entry
        that is not a directory still hides the tracker and still has to go first.
        """
        repo = ThrowawayRepo(self)
        self._old_tasks(repo)
        repo.write(".quests", "not a directory\n")
        repo.commit()
        self.assertIn(".quests", run_git(repo.dir, "ls-files", "--", ".quests").splitlines())
        board = sitrep.build_board(repo.dir)
        notice = self._assert_not_known_with_the_old_tracker_notice(board)
        self.assertNotIn("link", notice)
        self.assertIn("not a directory", notice)
        self.assertIn("git rm .quests", notice)
        self.assertLess(notice.index("git rm .quests"), notice.index("git mv .tasks .quests"))

    def test_the_printed_board_says_not_known_rather_than_zero(self):
        """The text output carries the White figures as words, never as a count of 0."""
        repo = ThrowawayRepo(self)
        self._old_tasks(repo)
        repo.commit()
        here = os.getcwd()
        self.addCleanup(os.chdir, here)
        os.chdir(repo.dir)
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            self.assertEqual(sitrep.main([]), 0)
        lines = printed.getvalue().splitlines()
        for name in ("waiting on you", "blocked"):
            with self.subTest(figure=name):
                self.assertIn(f"{name} (not known)", lines)
                self.assertTrue(any(line.startswith(f"  {name}: not known  [White]")
                                    for line in lines), lines)
                self.assertNotIn(f"{name} (0)", lines)

    def test_both_directories_read_only_the_new_one_and_count_what_went_unread(self):
        repo = ThrowawayRepo(self)
        repo.write(".tasks/feat-0001-left.md", task_text("feat-0001", self.OPEN_QUESTION))
        repo.write(".quests/feat-0002-moved.md", task_text("feat-0002", self.OPEN_QUESTION))
        repo.commit()
        tasks, notices = sitrep.load_tasks(repo.dir)
        self.assertEqual({t["id"] for t in tasks}, {"feat-0002"})
        self.assertEqual(len(notices), 1, notices)
        self.assertIn("1 file", notices[0])
        self.assertIn("git mv", notices[0])
        board = sitrep.build_board(repo.dir)
        figure = self._figure(board, "waiting on you")
        self.assertEqual((figure["value"], figure["tier"]), (1, "green"))

    def test_one_tracker_name_raises_no_notice(self):
        repo = ThrowawayRepo(self)
        repo.write(".quests/feat-0001-a.md", task_text("feat-0001"))
        repo.commit()
        self.assertEqual(sitrep.load_tasks(repo.dir)[1], [])

    def test_an_old_directory_link_to_the_new_one_raises_no_notice(self):
        repo = ThrowawayRepo(self)
        repo.write(".quests/feat-0001-a.md", task_text("feat-0001"))
        try:
            os.symlink(".quests", repo.dir / ".tasks", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("this system cannot make a directory link")
        repo.commit()
        tasks, notices = sitrep.load_tasks(repo.dir)
        self.assertEqual(notices, [])
        self.assertEqual({t["id"] for t in tasks}, {"feat-0001"})

    def test_a_file_planted_under_the_old_done_directory_closes_nothing(self):
        repo = ThrowawayRepo(self)
        repo.write(".quests/feat-0001-open.md", task_text("feat-0001"))
        base = repo.commit("base")
        repo.write(".tasks/done/feat-0009-planted.md", task_text("feat-0009"))
        repo.commit("plant one")
        board = sitrep.build_board(repo.dir, since=base)
        self.assertEqual(board["changed"]["closed"], [])

    def test_an_edit_under_the_old_directory_updates_nothing(self):
        repo = ThrowawayRepo(self)
        repo.write(".quests/feat-0001-open.md", task_text("feat-0001"))
        repo.write(".tasks/feat-0002-left.md", task_text("feat-0002"))
        base = repo.commit("base")
        repo.write(".tasks/feat-0002-left.md", task_text("feat-0002", "\nMore.\n"))
        repo.commit("edit the old one")
        board = sitrep.build_board(repo.dir, since=base)
        self.assertEqual(board["changed"]["updated"], [])

    def test_the_move_commit_alone_closes_nothing(self):
        """A window holding only the `git mv .tasks .quests` commit closes and updates nothing."""
        repo = ThrowawayRepo(self)
        repo.write(".tasks/feat-0001-open.md", task_text("feat-0001"))
        repo.write(".tasks/done/feat-0002-shut.md", task_text("feat-0002"))
        base = repo.commit("base")
        run_git(repo.dir, "mv", ".tasks", ".quests")
        repo.commit("rename the tracker")
        board = sitrep.build_board(repo.dir, since=base)
        self.assertEqual(board["changed"]["closed"], [])
        self.assertEqual(board["changed"]["updated"], [])

    def test_moving_the_tracker_to_its_new_name_closes_nothing(self):
        """A done file that only moved from `.tasks/done/` to `.quests/done/` was closed before."""
        repo = ThrowawayRepo(self)
        repo.write(".tasks/feat-0001-open.md", task_text("feat-0001"))
        repo.write(".tasks/feat-0003-to-close.md", task_text("feat-0003"))
        repo.write(".tasks/done/feat-0002-shut.md", task_text("feat-0002"))
        base = repo.commit("base")
        run_git(repo.dir, "mv", ".tasks", ".quests")
        repo.commit("rename the tracker")
        (repo.dir / ".quests" / "done").mkdir(exist_ok=True)
        run_git(repo.dir, "mv", ".quests/feat-0003-to-close.md",
                ".quests/done/feat-0003-to-close.md")
        repo.commit("close one")
        board = sitrep.build_board(repo.dir, since=base)
        self.assertEqual(board["changed"]["closed"], ["feat-0003"])
        self.assertEqual(board["changed"]["updated"], [])

class NoTrackingWithWorkInFlightTests(unittest.TestCase):

    def test_s010_a_board_without_task_tracking_carries_its_work_in_flight(self):
        """S-010 again: with no `.quests/`, uncommitted work still appears in flight."""
        repo = ThrowawayRepo(self)
        repo.write("README.md", "# no task files\n")
        repo.commit()
        repo.write("draft.md", "work in progress\n")

        board = sitrep.build_board(repo.dir)
        self.assertIn("no task tracking", board["notices"])
        self.assertEqual([e["kind"] for e in board["in_flight"]], ["worktree"])
        self.assertEqual((board["waiting"], board["blocked"]), ([], []))


if __name__ == "__main__":
    unittest.main()
