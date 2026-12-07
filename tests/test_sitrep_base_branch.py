"""Acceptance tests for the integration branch read from zen-config's `base_branch` (feat-0111).

Derived from `docs/spec/sitrep.md`, scenarios S-043 to S-049, the amendment of 2026-11-30 that puts
`docs/agents/zen.md` between `.sitrep.json` and discovery from git. Each test names the scenario it
proves in its docstring.

test-quality notes: which branch the board compares against is a fact about real refs, so every
test runs against a throwaway repository with a local bare remote, never a fake of `git`. Each
fixture is built so the branches it lists differ by integration branch: `main` at A, `developer`
at A plus B, `feature` at B plus C. Against `developer` only `feature` is in flight, with one
commit; against `main`, `developer` has one and `feature` two. So an assertion on the in-flight
list tells the sources apart without reading how the script chose.

The defect each group protects against:
  order    - an adopter whose work lands on `developer` sees everything as in flight (S-043, S-044)
  refs     - a base branch that exists only locally, or not at all, is mishandled (S-045, S-046)
  absent   - a repository with no usable zen-config changes behaviour (S-047, S-048)
  tiers    - a branch read from an untracked file reads as solid as a tracked one (S-049)
"""
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / ".agents" / "skills" / "sitrep" / "scripts" / "sitrep.py"

_spec = importlib.util.spec_from_file_location("sitrep_base_branch_under_test", SCRIPT)
sitrep = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sitrep)

GIT_IDENTITY = {
    "GIT_AUTHOR_NAME": "sitrep test", "GIT_AUTHOR_EMAIL": "sitrep@example.invalid",
    "GIT_COMMITTER_NAME": "sitrep test", "GIT_COMMITTER_EMAIL": "sitrep@example.invalid",
}

ZEN_MD = "docs/agents/zen.md"
UNPARSED = ("docs/agents/zen.md could not be parsed, so its base_branch was not used: "
            "python .quests/validate.py shows why")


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


def zen_md(*lines, version="1"):
    """A `docs/agents/zen.md` holding one `zen-config` block with these lines."""
    head = [f"config_version: {version}"] if version is not None else []
    body = "\n".join(head + list(lines))
    return f"# Agent skills setup\n\nProse for people.\n\n```zen-config\n{body}\n```\n"


class Repo:
    """`main` at A, `developer` at A+B, `feature` at B+C, checked out on `main`.

    With `remote`, `origin` is a bare repository holding `main` (its default branch) and, when
    `push_developer`, `developer` too.
    """

    def __init__(self, test, *, remote=True, push_developer=True):
        self.test = test
        self.dir = scratch_dir(test, "sitrep-base-")
        run_git(self.dir, "init", "-q", "-b", "main")
        self.write("a.txt", "a\n")
        self.commit("A")
        if remote:
            bare = scratch_dir(test, "sitrep-base-remote-") / "origin.git"
            run_git(bare.parent, "init", "-q", "--bare", "-b", "main", str(bare))
            run_git(self.dir, "remote", "add", "origin", str(bare))
            run_git(self.dir, "push", "-q", "origin", "main")
            run_git(self.dir, "remote", "set-head", "origin", "main")
        run_git(self.dir, "switch", "-q", "-c", "developer")
        self.write("b.txt", "b\n")
        self.commit("B")
        if remote and push_developer:
            run_git(self.dir, "push", "-q", "origin", "developer")
        run_git(self.dir, "switch", "-q", "-c", "feature")
        self.write("c.txt", "c\n")
        self.commit("C")
        run_git(self.dir, "switch", "-q", "main")

    def write(self, rel, content):
        path = self.dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        text = content if isinstance(content, str) else json.dumps(content)
        path.write_text(text, encoding="utf-8")

    def commit(self, message="commit"):
        run_git(self.dir, "add", "-A")
        run_git(self.dir, "commit", "-q", "--allow-empty", "-m", message)

    def configure(self, *, zen=None, sitrep_json=None, track=True):
        """Write the configuration files on `main`, committed unless `track` is False."""
        if zen is not None:
            self.write(ZEN_MD, zen)
        if sitrep_json is not None:
            self.write(".sitrep.json", sitrep_json)
        if track:
            self.commit("configure")


def branches(board):
    return {e["name"]: e["unmerged_commits"] for e in board["in_flight"] if e["kind"] == "branch"}


def notices(board):
    """The board's notices, less `no task tracking`, which every fixture here carries."""
    return [n for n in board["notices"] if n != sitrep.NOTICE_NO_TASKS]


def integration_figure(board):
    matches = [f for f in board["figures"] if f["name"] == "integration branch"]
    return matches[0] if matches else None


# Against `origin/main` once `main` carries the configuration commit: `developer` lacks nothing
# but has B, `feature` has B and C. Against `developer` (local or remote): only `feature`, with C,
# and `main` with its configuration commit, which `developer` lacks.
AGAINST_MAIN = {"developer": 1, "feature": 2}


class OrderTests(unittest.TestCase):

    def test_s043_zen_config_base_branch_is_the_integration_branch(self):
        """S-043: no `.sitrep.json`, `base_branch: developer` held by `origin`: compared with it."""
        repo = Repo(self)
        repo.configure(zen=zen_md("base_branch: developer"))
        board = sitrep.build_board(repo.dir)
        self.assertEqual(branches(board), {"main": 1, "feature": 1})
        fig = integration_figure(board)
        self.assertEqual((fig["value"], fig["tier"], fig["provenance"]),
                         ("origin/developer", "blue", ZEN_MD))

    def test_s043_a_sitrep_json_without_the_key_still_reads_zen_config(self):
        """S-043: a `.sitrep.json` that declares figures but no `integration_branch` falls through."""
        repo = Repo(self)
        repo.configure(zen=zen_md("base_branch: developer"), sitrep_json={"figures": []})
        board = sitrep.build_board(repo.dir)
        self.assertEqual(integration_figure(board)["value"], "origin/developer")

    def test_s044_sitrep_json_wins_over_base_branch(self):
        """S-044: both name a branch that resolves; `.sitrep.json`'s is the one used."""
        repo = Repo(self)
        repo.configure(zen=zen_md("base_branch: developer"),
                       sitrep_json={"integration_branch": "origin/main"})
        board = sitrep.build_board(repo.dir)
        self.assertEqual(branches(board), {"main": 1, **AGAINST_MAIN})
        fig = integration_figure(board)
        self.assertEqual((fig["value"], fig["tier"], fig["provenance"]),
                         ("origin/main", "blue", ".sitrep.json"))


class RefTests(unittest.TestCase):

    def test_s045_a_base_branch_with_no_remote_ref_is_used_as_a_local_branch(self):
        """S-045: `origin` exists but holds no `developer`; the local `developer` is used."""
        repo = Repo(self, push_developer=False)
        repo.configure(zen=zen_md("base_branch: developer"))
        board = sitrep.build_board(repo.dir)
        self.assertEqual(branches(board), {"main": 1, "feature": 1})
        fig = integration_figure(board)
        self.assertEqual((fig["value"], fig["tier"], fig["provenance"]), ("developer", "blue", ZEN_MD))
        self.assertEqual(notices(board), [])

    def test_s045_with_no_origin_at_all_the_local_branch_is_used(self):
        """S-045: no remote named `origin`; the local `developer` is still the integration branch."""
        repo = Repo(self, remote=False)
        repo.configure(zen=zen_md("base_branch: developer"))
        board = sitrep.build_board(repo.dir)
        self.assertEqual(integration_figure(board)["value"], "developer")
        self.assertEqual(branches(board), {"main": 1, "feature": 1})

    def test_s046_a_base_branch_that_names_no_branch_is_reported_and_discovery_follows(self):
        """S-046: `base_branch: release` exists nowhere: a notice, then `origin`'s default branch."""
        repo = Repo(self)
        repo.configure(zen=zen_md("base_branch: release"))
        board = sitrep.build_board(repo.dir)
        self.assertIn("base_branch not found: release (docs/agents/zen.md)", board["notices"])
        self.assertEqual(branches(board), {"main": 1, **AGAINST_MAIN})
        fig = integration_figure(board)
        self.assertEqual((fig["value"], fig["tier"], fig["provenance"]), ("origin/main", "purple", "git"))

    def test_s046_with_nothing_to_discover_the_board_says_both(self):
        """S-046 into S-039: no such branch, no `origin`, no `main`: both notices, no branches."""
        repo = Repo(self, remote=False)
        run_git(repo.dir, "branch", "-q", "-m", "main", "trunk")
        repo.configure(zen=zen_md("base_branch: release"))
        board = sitrep.build_board(repo.dir)
        self.assertIn("base_branch not found: release (docs/agents/zen.md)", board["notices"])
        self.assertIn("no integration branch", board["notices"])
        self.assertEqual(branches(board), {})
        self.assertIsNone(integration_figure(board))


class AbsentTests(unittest.TestCase):

    def test_s047_no_usable_zen_config_falls_through_as_before(self):
        """S-047: no file, no key, an unparseable block, or a newer version: `origin`'s default."""
        cases = {
            "no file": (None, []),
            "no base_branch key": (zen_md("tracker: quests"), []),
            "an empty value": (zen_md("base_branch:"), [UNPARSED]),
            "two blocks": (zen_md("base_branch: developer") * 2, [UNPARSED]),
            "an unclosed block": ("```zen-config\nconfig_version: 1\nbase_branch: developer\n",
                                  [UNPARSED]),
            "a newer version": (zen_md("base_branch: developer", version="2"), [UNPARSED]),
            "no version": (zen_md("base_branch: developer", version=None), [UNPARSED]),
            "a repeated key": (zen_md("base_branch: developer", "base_branch: developer"),
                               [UNPARSED]),
            # The only block sits inside another fence, so the file holds none, and the
            # contract wants exactly one (zen-config S-011, S-036).
            "the only block inside another fence": (
                "~~~markdown\n" + zen_md("base_branch: developer") + "~~~\n", [UNPARSED]),
        }
        for name, (zen, expected) in cases.items():
            with self.subTest(case=name):
                repo = Repo(self)
                if zen is None:
                    repo.commit("nothing configured")
                else:
                    repo.configure(zen=zen)
                board = sitrep.build_board(repo.dir)
                self.assertEqual(branches(board), {"main": 1, **AGAINST_MAIN})
                fig = integration_figure(board)
                self.assertEqual((fig["value"], fig["tier"], fig["provenance"]),
                                 ("origin/main", "purple", "git"))
                self.assertEqual(notices(board), expected)

    def test_s047_with_no_origin_main_is_used_as_before(self):
        """S-047: no zen-config and no `origin`: `main`, Purple, from git."""
        repo = Repo(self, remote=False)
        board = sitrep.build_board(repo.dir)
        fig = integration_figure(board)
        self.assertEqual((fig["value"], fig["tier"], fig["provenance"]), ("main", "purple", "git"))
        self.assertEqual(branches(board), {"developer": 1, "feature": 2})

    def test_s048_base_branch_none_means_no_integration_branch(self):
        """S-048: `base_branch: none` with `origin/main` present: no branches, worktrees, a notice."""
        repo = Repo(self)
        repo.configure(zen=zen_md("base_branch: none"))
        repo.write("dirty.txt", "uncommitted\n")
        board = sitrep.build_board(repo.dir)
        self.assertEqual(branches(board), {})
        self.assertEqual([e["kind"] for e in board["in_flight"]], ["worktree"])
        self.assertIsNone(integration_figure(board))
        self.assertIn("no integration branch: docs/agents/zen.md sets base_branch: none",
                      board["notices"])


class TierTests(unittest.TestCase):

    def test_s049_an_untracked_zen_config_gives_a_white_figure(self):
        """S-049: the same `base_branch`, never committed: the branch is used, but White."""
        repo = Repo(self)
        repo.configure(zen=zen_md("base_branch: developer"), track=False)
        board = sitrep.build_board(repo.dir)
        fig = integration_figure(board)
        self.assertEqual((fig["value"], fig["tier"], fig["provenance"], fig.get("label")),
                         ("origin/developer", "white", ZEN_MD, "untracked"))

    def test_s049_an_untracked_sitrep_json_gives_a_white_figure(self):
        """S-049: an uncommitted `.sitrep.json` naming the branch: White, labelled untracked."""
        repo = Repo(self)
        repo.configure(sitrep_json={"integration_branch": "developer"}, track=False)
        board = sitrep.build_board(repo.dir)
        fig = integration_figure(board)
        self.assertEqual((fig["value"], fig["tier"], fig["provenance"], fig.get("label")),
                         ("developer", "white", ".sitrep.json", "untracked"))

    def test_s049_an_integration_argument_gives_a_white_figure_from_argument(self):
        """S-049: `integration=` wins over a tracked `.sitrep.json` and a tracked `base_branch`;
        nothing tracked says it, so the figure is White with the provenance `argument`."""
        repo = Repo(self)
        repo.configure(zen=zen_md("base_branch: main"),
                       sitrep_json={"integration_branch": "origin/main"})
        board = sitrep.build_board(repo.dir, integration="developer")
        self.assertEqual(branches(board), {"main": 1, "feature": 1})
        fig = integration_figure(board)
        self.assertEqual((fig["value"], fig["tier"], fig["provenance"], fig.get("label")),
                         ("developer", "white", "argument", None))

    def test_s049_a_tracked_source_carries_no_untracked_label(self):
        """S-049: Blue from a tracked file is not labelled."""
        repo = Repo(self)
        repo.configure(zen=zen_md("base_branch: developer"))
        self.assertNotIn("label", integration_figure(sitrep.build_board(repo.dir)))


if __name__ == "__main__":
    unittest.main()
