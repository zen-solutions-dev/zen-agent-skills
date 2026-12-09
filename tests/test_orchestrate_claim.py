"""Acceptance tests for the orchestrator claim script (feat-0127).

Derived from `docs/spec/orchestrate.md`, scenarios S-001 to S-034, with S-024, S-032 and S-034 as
the 2026-12-07 amendment notes there state them. Each test names the scenario it
proves in its name and docstring; a scenario no local stand-in can reach is listed as not built in
`docs/spec/orchestrate.conformance.md`, with the reason, never here.

test-quality notes: the seam is `claim.py` run as a subprocess against a throwaway checkout whose
`origin` is a local bare repository, asserting stdout, the exit code and the remote's refs. Every
behaviour the spec states is at that command line, so a test inside the module would prove only
that the module agrees with itself. Two pure functions are also tested directly, because their
inputs cannot be produced from a test run: the release commands for an interpreter path this
machine does not have (S-032), and the age for a fixed span (S-023). Where a hosting service's
behaviour is needed, a `pre-receive` hook on the bare repository or a `pre-push` hook in the
checkout stands in for it, and races are made deterministic the same way: the hook runs the rival
session at the exact moment the race needs. No test reaches the network.

Every test isolates git from the person's configuration (`GIT_CONFIG_GLOBAL` points at an empty
file and `GIT_CONFIG_NOSYSTEM` is set), so a credential helper, a signing key or an identity on
the machine running the suite cannot change a verdict.
"""
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / ".agents" / "skills" / "orchestrate" / "scripts" / "claim.py"

_spec = importlib.util.spec_from_file_location("orchestrate_claim_under_test", SCRIPT)
claim_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(claim_module)

BRANCH = "zen/orchestrator-claim"
NEUTRAL = "orchestrator claim <orchestrator-claim@invalid>"
ZEN_MD = "```zen-config\nconfig_version: 1\nintegration_prefix: zen/\n```\n"
KEYS = ["claim_version", "who", "session", "round", "integration_branch", "started", "remote"]


def _writable_then_retry(func, path, _exc):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="\n", encoding="utf-8") as handle:
        handle.write(text)


class Sandbox:
    """A scratch directory with an empty git configuration, a bare `origin`, and checkouts of it."""

    def __init__(self, test):
        self.test = test
        # Resolved, so the paths here are the ones git reports: on macOS the temporary
        # directory is reached through a link, and on Windows it may be a short 8.3 name.
        self.dir = Path(tempfile.mkdtemp(prefix="zen-claim-test-")).resolve()
        test.addCleanup(shutil.rmtree, self.dir, onerror=_writable_then_retry)
        global_config = self.dir / "gitconfig"
        write_text(global_config, "")
        self.env = {k: v for k, v in os.environ.items()
                    if k not in ("GIT_SSH_COMMAND", "GIT_SSH", "GIT_DIR", "GIT_WORK_TREE",
                                 "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME",
                                 "GIT_COMMITTER_EMAIL", "GIT_ASKPASS", "SSH_ASKPASS")}
        self.env.update({"GIT_CONFIG_GLOBAL": str(global_config), "GIT_CONFIG_NOSYSTEM": "1",
                         "HOME": str(self.dir), "PYTHONIOENCODING": "utf-8"})
        self.bare = self.dir / "origin.git"
        self.git(self.dir, "init", "-q", "--bare", str(self.bare))

    def git(self, cwd, *args, check=True, input=None):
        env = dict(self.env)
        env.update({"GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
                    "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.invalid"})
        proc = subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=cwd, env=env,
                              capture_output=True, input=input, check=False)
        if check and proc.returncode != 0:
            raise AssertionError(f"git {args} failed: {proc.stderr.decode('utf-8', 'replace')}")
        return proc.stdout.decode("utf-8", "replace").strip()

    def checkout(self, name="work", user_name="Ada", zen_md=ZEN_MD, origin=None):
        path = self.dir / name
        self.git(self.dir, "init", "-q", str(path))
        self.git(path, "remote", "add", "origin", origin or str(self.bare))
        if user_name is not None:
            self.git(path, "config", "user.name", user_name)
        if zen_md is not None:
            write_text(path / "docs" / "agents" / "zen.md", zen_md)
        return path

    def run(self, cwd, *args, env=None, timeout=60, script=SCRIPT):
        proc = subprocess.run([sys.executable, str(script), *args], cwd=cwd,
                              env=env or self.env, capture_output=True,
                              stdin=subprocess.DEVNULL, timeout=timeout)
        out = proc.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
        err = proc.stderr.decode("utf-8", "replace").replace("\r\n", "\n")
        return proc.returncode, out, err

    def on_next_push(self, checkout, *commands):
        """Run `commands` (each an argv list) from the checkout's `pre-push` hook, once.

        The hook runs after git has read `origin` for the push and before the push reaches it,
        which is exactly where a rival session must act to make a race deterministic.
        """
        hooks = self.dir / f"hooks-{Path(checkout).name}"
        plan = hooks / "plan.json"
        write_text(plan, json.dumps({"commands": [list(map(str, c)) for c in commands],
                                     "log": str(hooks / "log.txt"), "done": str(hooks / "done")}))
        runner = hooks / "run.py"
        write_text(runner, (
            "import json, os, subprocess, sys\n"
            f"plan = json.load(open({str(plan)!r}, encoding='utf-8'))\n"
            "if os.path.exists(plan['done']):\n    sys.exit(0)\n"
            "open(plan['done'], 'w').close()\n"
            "with open(plan['log'], 'ab') as log:\n"
            "    for command in plan['commands']:\n"
            "        proc = subprocess.run(command, capture_output=True, stdin=subprocess.DEVNULL)\n"
            "        log.write(proc.stdout + proc.stderr + b'\\n=====\\n')\n"
        ))
        write_text(hooks / "pre-push",
                   f"#!/bin/sh\nexec '{Path(sys.executable).as_posix()}' '{runner.as_posix()}'\n")
        os.chmod(hooks / "pre-push", 0o755)
        self.git(checkout, "config", "core.hooksPath", hooks.as_posix())
        return hooks / "log.txt"

    def plant(self, entries=None, claim=None, parent=False, branch=BRANCH):
        """Put a claim branch on `origin` directly, as another session or a person might have.

        `claim` is a dict written as `claim.json`; `entries` overrides the tree with
        (mode, kind, name, content-bytes-or-None) tuples, for the malformed cases.
        """
        if entries is None:
            entries = [("100644", "blob", "claim.json", json.dumps(claim).encode("utf-8"))]
        rows = []
        for mode, kind, name, content in entries:
            if kind == "blob":
                sha = self.git(self.bare, "hash-object", "-w", "--stdin", input=content)
            elif kind == "tree":
                inner = self.git(self.bare, "hash-object", "-w", "--stdin", input=b"x")
                sha = self.git(self.bare, "mktree", input=f"100644 blob {inner}\tinner\n".encode())
            else:
                sha = "1" * 40
            rows.append(f"{mode} {kind} {sha}\t{name}\n")
        tree = self.git(self.bare, "mktree", "--missing", input="".join(rows).encode())
        args = ["commit-tree", "-m", "orchestrator claim", tree]
        if parent:
            empty = self.git(self.bare, "mktree", input=b"")
            first = self.git(self.bare, "commit-tree", "-m", "first", empty)
            args = ["commit-tree", "-p", first, "-m", "orchestrator claim", tree]
        commit = self.git(self.bare, *args)
        self.git(self.bare, "update-ref", f"refs/heads/{branch}", commit)
        return commit

    def alias(self, checkout, url):
        """Make `url` reach the bare `origin` from this checkout, as a hosted URL would."""
        self.git(checkout, "config", f"url.{self.bare}.insteadOf", url)

    def pre_receive(self, script_body):
        """A `pre-receive` hook on the bare origin: the stand-in for a hosting service's rules."""
        hook = self.bare / "hooks" / "pre-receive"
        write_text(hook, "#!/bin/sh\n" + script_body)
        os.chmod(hook, 0o755)

    def well_formed(self, branch=BRANCH, **overrides):
        """Plant a well-formed claim whose `remote` matches the checkouts' `origin`."""
        overrides.setdefault("remote", str(self.bare))
        return self.plant(claim=a_claim(**overrides), branch=branch)

    def tip(self, branch=BRANCH):
        return self.git(self.bare, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}",
                        check=False)

    def claim_json(self, branch=BRANCH):
        return json.loads(self.git(self.bare, "cat-file", "blob", f"refs/heads/{branch}:claim.json"))

    def ssh_server(self, actions):
        """A stand-in server for `SSH_ORIGIN`, reached through an ssh command the person set.

        It serves the bare origin and moves refs between connections, which no hook on either
        side can time: `actions` maps a connection's number, counted from 1, to the ref moves
        made once that connection has closed, each `["set", ref, sha]` or `["delete", ref]`.
        Returns the environment that reaches it and the file that counts its connections.
        """
        state = self.dir / "server-state.json"
        write_text(state, json.dumps({"count": 0, "actions": actions}))
        server = self.dir / "server.py"
        write_text(server, (
            "import json, subprocess, sys\n"
            "state_path, bare = sys.argv[1:3]\n"
            "service = sys.argv[-1].split(' ', 1)[0]\n"
            "state = json.load(open(state_path))\n"
            "state['count'] += 1\n"
            "json.dump(state, open(state_path, 'w'))\n"
            "code = subprocess.call(['git', service[len('git-'):], bare])\n"
            "for action in state['actions'].get(str(state['count']), []):\n"
            "    if action[0] == 'set':\n"
            "        subprocess.call(['git', '--git-dir', bare, 'update-ref', action[1], action[2]])\n"
            "    elif action[0] == 'delete':\n"
            "        subprocess.call(['git', '--git-dir', bare, 'update-ref', '-d', action[1]])\n"
            "sys.exit(code)\n"))
        quoted = " ".join(f"'{part}'" for part in (
            Path(sys.executable).as_posix(), server.as_posix(), state.as_posix(),
            self.bare.as_posix()))
        return dict(self.env, GIT_SSH_COMMAND=quoted, GIT_SSH_VARIANT="simple"), state


SSH_ORIGIN = "ssh://claim-test.invalid/origin.git"
REF = f"refs/heads/{BRANCH}"


def iso(delta_seconds=0):
    moment = datetime.now(timezone.utc) + timedelta(seconds=delta_seconds)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def a_claim(**overrides):
    claim = {"claim_version": 1, "who": "Ada", "session": "s-1", "round": "6",
             "integration_branch": "zen/kit-r6-2026-12-07", "started": iso(-3600),
             "remote": "PLACEHOLDER"}
    claim.update(overrides)
    return claim


def lines(out):
    return out.rstrip("\n").split("\n")


def labelled(out):
    """The `label: value` lines of an output, as a dict (first occurrence of each label)."""
    found = {}
    for line in lines(out)[1:]:
        label, sep, value = line.partition(": ")
        if sep and label not in found:
            found[label] = value
    return found


class ClaimTests(unittest.TestCase):

    def test_s001_claim_on_a_repository_with_no_claim(self):
        """S-001: an orphan commit by the neutral identity holding only claim.json, printed."""
        box = Sandbox(self)
        work = box.checkout()
        code, out, err = box.run(work, "claim", "--session", "s-1", "--round", "6",
                                 "--integration-branch", "zen/kit-r6-2026-12-07")
        self.assertEqual(code, 0, out + err)
        tip = box.tip()
        self.assertTrue(tip, "no claim branch on origin")
        commit = box.git(box.bare, "cat-file", "commit", tip)
        self.assertNotIn("\nparent ", "\n" + commit)
        self.assertIn(f"author {NEUTRAL} ", commit)
        self.assertIn(f"committer {NEUTRAL} ", commit)
        self.assertEqual(commit.split("\n\n", 1)[1].strip(), "orchestrator claim")
        # Beyond the spec, this script's own choice: dates in UTC, so no offset is carried.
        self.assertIn(" +0000\n", commit)
        tree = box.git(box.bare, "ls-tree", tip)
        self.assertEqual(len(tree.splitlines()), 1, tree)
        mode, kind, _rest = tree.split(" ", 2)
        self.assertEqual((mode, kind, tree.split("\t")[1]), ("100644", "blob", "claim.json"))
        data = box.claim_json()
        self.assertEqual(data["claim_version"], 1)
        self.assertEqual(data["who"], "Ada")
        self.assertEqual(data["session"], "s-1")
        self.assertEqual(data["round"], "6")
        self.assertEqual(data["integration_branch"], "zen/kit-r6-2026-12-07")
        self.assertRegex(data["started"], r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")
        self.assertEqual(data["remote"], str(box.bare))
        self.assertEqual(lines(out)[0], "claimed")
        self.assertIn(f"branch: {BRANCH} (integration_prefix in docs/agents/zen.md)", lines(out))
        fields = labelled(out)
        self.assertEqual(fields["who"], "Ada")
        self.assertEqual(fields["session"], "s-1")
        self.assertEqual(fields["commit"], tip)
        self.assertIn("release", fields)
        self.assertIn("release (PowerShell)", fields)

    def test_s002_second_claimant_is_rejected(self):
        """S-002: s-1's push lands between s-2's read and s-2's push; origin refuses s-2."""
        box = Sandbox(self)
        first = box.checkout("first")
        second = box.checkout("second")
        log = box.on_next_push(second, [sys.executable, SCRIPT, "-C", first, "claim",
                                        "--session", "s-1", "--round", "6",
                                        "--integration-branch", "zen/kit-r6"])
        code, out, err = box.run(second, "claim", "--session", "s-2", "--round", "6",
                                 "--integration-branch", "zen/kit-r6")
        rival = log.read_text(encoding="utf-8")
        self.assertEqual(rival.split("\n")[0].strip(), "claimed", rival)
        self.assertEqual(code, 1, out + err)
        self.assertEqual(lines(out)[0], "refused")
        self.assertEqual(labelled(out)["session"], "s-1")
        self.assertEqual(box.claim_json()["session"], "s-1")
        self.assertEqual(labelled(out)["commit"], box.tip())

    def assert_claim_shown(self, out, commit, first, session="s-1"):
        shown = lines(out)
        self.assertEqual(shown[0], first, out)
        labels = [line.split(": ", 1)[0] for line in shown[1:9]]
        self.assertEqual(labels, ["who", "session", "round", "integration branch", "started",
                                  "remote", "commit", "age"], out)
        self.assertTrue(shown[9].startswith("release: "), out)
        self.assertTrue(shown[10].startswith("release (PowerShell): "), out)
        self.assertEqual(labelled(out)["session"], session)
        self.assertEqual(labelled(out)["commit"], commit)
        self.assertIn(f"release --commit {commit}", shown[9])

    def test_s003_claim_refuses_under_another_sessions_claim(self):
        """S-003: nothing pushed; `refused`, the labelled lines in order, the release commands."""
        box = Sandbox(self)
        work = box.checkout()
        c1 = box.well_formed(session="s-1")
        code, out, err = box.run(work, "claim", "--session", "s-2", "--round", "6",
                                 "--integration-branch", "zen/kit-r6")
        self.assertEqual(code, 1, out + err)
        self.assert_claim_shown(out, c1, "refused")
        self.assertEqual(box.tip(), c1)

    def test_s005_same_session_resuming_holds_its_own_claim(self):
        """S-005: `resumed`, the recorded fields unchanged even under other arguments, exit 0."""
        box = Sandbox(self)
        work = box.checkout()
        c1 = box.well_formed(session="s-1", round="6", integration_branch="zen/kit-r6")
        code, out, err = box.run(work, "claim", "--session", "s-1", "--round", "7",
                                 "--integration-branch", "zen/other")
        self.assertEqual(code, 0, out + err)
        self.assert_claim_shown(out, c1, "resumed")
        self.assertEqual(labelled(out)["round"], "6")
        self.assertEqual(labelled(out)["integration branch"], "zen/kit-r6")
        self.assertEqual(box.tip(), c1)

    def test_s006_status_reports_a_live_claim(self):
        """S-006: `held`, the S-003 lines, exit 1; an undefined key is neither printed nor fatal."""
        box = Sandbox(self)
        work = box.checkout()
        c1 = box.well_formed(extra_key="EXTRA-VALUE-NOT-SHOWN")
        code, out, err = box.run(work, "status")
        self.assertEqual(code, 1, out + err)
        self.assert_claim_shown(out, c1, "held")
        self.assertNotIn("EXTRA-VALUE-NOT-SHOWN", out)
        self.assertNotIn("extra_key", out)

    def test_s007_status_with_no_claim(self):
        """S-007: `no orchestrator claim` with the branch it looked for, exit 0."""
        box = Sandbox(self)
        work = box.checkout()
        code, out, err = box.run(work, "status")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(lines(out)[0], "no orchestrator claim")
        self.assertIn(f"branch: {BRANCH} (integration_prefix in docs/agents/zen.md)", lines(out))


def run_in_its_shell(box, out, cwd, swap_path=None):
    """Paste the release command `out` printed into the shell it was printed for, from `cwd`.

    PowerShell on Windows, `sh` elsewhere: each is the shell its line is written for. With
    `swap_path`, the `-C` path is first changed to another checkout, as S-009 allows.
    """
    fields = labelled(out)
    if os.name == "nt":
        line = fields["release (PowerShell)"]
        shell = shutil.which("pwsh") or shutil.which("powershell")
        argv = [shell, "-NoProfile", "-NonInteractive", "-Command", line + "; exit $LASTEXITCODE"]
        quote = claim_module.quote_powershell
    else:
        line = fields["release"]
        argv = ["sh", "-c", line]
        quote = claim_module.quote_posix
    if swap_path is not None:
        before = line
        line = line.replace(f"-C {quote(str(Path(swap_path[0])))}",
                            f"-C {quote(str(Path(swap_path[1])))}")
        assert line != before, f"no -C path to swap in {before}"
        argv[-1] = line + ("; exit $LASTEXITCODE" if os.name == "nt" else "")
    proc = subprocess.run(argv, cwd=cwd, env=box.env, capture_output=True,
                          stdin=subprocess.DEVNULL, timeout=120)
    return (proc.returncode, proc.stdout.decode("utf-8", "replace").replace("\r\n", "\n"),
            proc.stderr.decode("utf-8", "replace"))


class ReleaseTests(unittest.TestCase):

    def test_s028_release_raced_by_a_fresh_claim_leaves_the_fresh_claim(self):
        """S-028: between release's read and its deletion the claim is released and retaken."""
        box = Sandbox(self)
        mine = box.checkout("mine")
        rival = box.checkout("rival")
        c1 = box.well_formed(session="s-1")
        log = box.on_next_push(
            mine,
            [sys.executable, SCRIPT, "-C", rival, "release", "--commit", c1],
            [sys.executable, SCRIPT, "-C", rival, "claim", "--session", "s-3", "--round", "7",
             "--integration-branch", "zen/kit-r7"])
        code, out, err = box.run(mine, "release", "--commit", c1)
        rival_out = log.read_text(encoding="utf-8")
        self.assertIn("released", rival_out)
        self.assertIn("claimed", rival_out)
        c2 = box.tip()
        self.assertTrue(c2 and c2 != c1, rival_out)
        self.assertEqual(box.claim_json()["session"], "s-3")
        self.assertEqual(code, 1, out + err)
        ClaimTests.assert_claim_shown(self, out, c2, "refused", session="s-3")

    def test_s028_the_lease_refuses_a_branch_moved_before_the_push_reads_it(self):
        """S-028, the lease itself: the branch moves to c2 after `release` has read c1 and
        before its push connects, so the push sees c2. Only the lease on c1 stops the deletion
        of c2 there; a plain forced deletion would remove the fresh claim.

        The test above times its rival from `pre-push`, after git has read the remote for the
        push, where the server's own check of the old value refuses even an unleased deletion.
        """
        box = Sandbox(self)
        c2 = box.well_formed(session="s-3", round="7", remote=SSH_ORIGIN)
        c1 = box.well_formed(session="s-1", remote=SSH_ORIGIN)
        self.assertNotEqual(c1, c2)
        # Connection 1 is `release`'s ls-remote, 2 its fetch of c1, 3 its push.
        env, state = box.ssh_server({"2": [["set", REF, c2]]})
        work = box.checkout(origin=SSH_ORIGIN)
        code, out, err = box.run(work, "release", "--commit", c1, env=env)
        self.assertGreaterEqual(json.loads(state.read_text())["count"], 3, out + err)
        self.assertEqual(box.tip(), c2, out + err)
        self.assertEqual(code, 1, out + err)
        ClaimTests.assert_claim_shown(self, out, c2, "refused", session="s-3")

    def test_s011_release_names_a_claim_that_is_no_longer_there(self):
        """S-011: the tip is c2, release names c1: nothing deleted, `refused` with c2, exit 1."""
        box = Sandbox(self)
        work = box.checkout()
        c1 = box.well_formed(session="s-1")
        c2 = box.well_formed(session="s-2")
        self.assertNotEqual(c1, c2)
        code, out, err = box.run(work, "release", "--commit", c1)
        self.assertEqual(code, 1, out + err)
        ClaimTests.assert_claim_shown(self, out, c2, "refused", session="s-2")
        self.assertEqual(box.tip(), c2)

    def test_s012_release_when_there_is_nothing_to_release(self):
        """S-012: no claim branch: `no orchestrator claim; nothing released`, exit 0."""
        box = Sandbox(self)
        work = box.checkout()
        code, out, err = box.run(work, "release", "--commit", "c" * 40)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(lines(out)[0], "no orchestrator claim; nothing released")
        self.assertEqual(box.tip(), "")

    def test_s008_owner_releases_at_retirement(self):
        """S-008: `release --commit c1` by the owner deletes the branch; status then shows none."""
        box = Sandbox(self)
        work = box.checkout()
        code, out, _ = box.run(work, "claim", "--session", "s-1", "--round", "6",
                               "--integration-branch", "zen/kit-r6")
        self.assertEqual(code, 0, out)
        c1 = labelled(out)["commit"]
        code, out, err = box.run(work, "release", "--commit", c1)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(lines(out)[0], "released")
        self.assertEqual(box.tip(), "")
        code, out, _ = box.run(work, "status")
        self.assertEqual((code, lines(out)[0]), (0, "no orchestrator claim"))

    def _person_releases(self, plant):
        box = Sandbox(self)
        printed_in = box.checkout("printed in")
        other = box.checkout("other checkout")
        plant(box)
        code, out, _ = box.run(printed_in, "status")
        self.assertIn(code, (1, 2), out)
        # As printed, from an unrelated directory.
        elsewhere = box.dir / "somewhere else"
        elsewhere.mkdir()
        code, shell_out, err = run_in_its_shell(box, out, elsewhere)
        self.assertEqual(code, 0, shell_out + err)
        self.assertEqual(lines(shell_out)[0], "released")
        self.assertEqual(box.tip(), "")
        code, claimed, _ = box.run(other, "claim", "--session", "s-9", "--round", "7",
                                   "--integration-branch", "zen/kit-r7")
        self.assertEqual(code, 0, claimed)
        # With -C changed to another checkout of the same repository.
        code, out, _ = box.run(printed_in, "status")
        code, shell_out, err = run_in_its_shell(box, out, elsewhere,
                                                swap_path=(printed_in, other))
        self.assertEqual(code, 0, shell_out + err)
        self.assertEqual(lines(shell_out)[0], "released")
        self.assertEqual(box.tip(), "")

    def test_s009_person_releases_a_stale_well_formed_claim(self):
        """S-009: the printed release command, pasted from anywhere, frees the repository."""
        self._person_releases(lambda box: box.well_formed(session="s-1"))

    def test_s009_person_releases_a_stale_malformed_claim(self):
        """S-009: the same holds for a malformed claim, whose release has the lease alone."""
        self._person_releases(lambda box: box.plant(
            entries=[("100644", "blob", "claim.json", b"not json")]))


def blob(data):
    return [("100644", "blob", "claim.json", data)]


def claim_bytes(**overrides):
    claim = a_claim(**overrides)
    for key in [k for k, v in overrides.items() if v is DROP]:
        del claim[key]
    return json.dumps(claim, ensure_ascii=False).encode("utf-8")


DROP = object()
VALID = json.dumps(a_claim(who="SECRET-WHO")).encode("utf-8")

# (case, tree entries, parent?, words the problem line must hold). Each case also breaks every
# later rule it can, so the first rule broken, in the spec's order, is what must be named.
MALFORMED = [
    ("a parent", [("100644", "blob", "other.txt", b"x")], True, "parent"),
    ("no claim.json", [("100644", "blob", "other.txt", b"x")], False, "no claim.json"),
    ("a symbolic link", [("120000", "blob", "claim.json", b"target")], False, "not a regular file"),
    ("a submodule", [("160000", "commit", "claim.json", None)], False, "not a regular file"),
    ("a directory", [("040000", "tree", "claim.json", None)], False, "not a regular file"),
    ("another entry", blob(b"x" * 20000) + [("100644", "blob", "z.txt", b"x")], False,
     "other than claim.json"),
    ("over 16 KiB", blob(b"{" + b" " * (16 * 1024 - 1) + b"}"), False, "16 KiB"),
    ("not UTF-8", blob(b'{"who": "\xff"}'), False, "UTF-8 text holding one JSON object"),
    ("a JSON array", blob(b"[1, 2]"), False, "UTF-8 text holding one JSON object"),
    ("two JSON objects", blob(b"{} {}"), False, "UTF-8 text holding one JSON object"),
    ("NaN", blob(b'{"claim_version": NaN}'), False, "UTF-8 text holding one JSON object"),
    ("a missing key, in table order", blob(claim_bytes(session=DROP, remote=DROP, who=7)),
     False, "lacks the key session"),
    ("a boolean version", blob(claim_bytes(claim_version=True, who="")), False,
     "claim_version is not an integer"),
    ("a wrong type, in table order", blob(claim_bytes(who=7, round=6)), False,
     "who is not a string"),
    ("an empty string, in table order", blob(claim_bytes(session="", round="x" * 300)), False,
     "session is empty"),
    ("an over-long string", blob(claim_bytes(round="x" * 257, claim_version=2)), False,
     "round is longer than 256 characters"),
    ("a line break", blob(claim_bytes(who="Ada\nclaimed")), False, "who holds a control"),
    ("a direction override", blob(claim_bytes(who="Ada‮")), False, "who holds a control"),
    ("U+2028", blob(claim_bytes(remote="a b")), False, "remote holds a control"),
    ("a version other than 1", blob(claim_bytes(claim_version=2, started="soon")), False,
     "claim_version is not 1"),
    ("a started of the wrong form", blob(claim_bytes(started="2026-12-07 10:00:00")), False,
     "started is not in the YYYY-MM-DDTHH:MM:SSZ form"),
    ("a started that is no time", blob(claim_bytes(started="2026-13-45T99:99:99Z")), False,
     "started is not in the YYYY-MM-DDTHH:MM:SSZ form"),
]


class MalformedTests(unittest.TestCase):

    def test_s019_status_over_a_malformed_claim(self):
        """S-019: each rule, in order: `malformed orchestrator claim`, commit, problem, release
        commands, exit 2, no value from the claim, never `no orchestrator claim`."""
        box = Sandbox(self)
        work = box.checkout()
        for case, entries, parent, words in MALFORMED:
            with self.subTest(case):
                commit = box.plant(entries=entries, parent=parent)
                code, out, err = box.run(work, "status")
                self.assertEqual(code, 2, out + err)
                shown = lines(out)
                self.assertEqual(shown[0], "malformed orchestrator claim", out)
                self.assertEqual(shown[1], f"commit: {commit}")
                self.assertTrue(shown[2].startswith("problem: "), out)
                self.assertIn(words, shown[2])
                self.assertTrue(shown[3].startswith("release: "), out)
                self.assertIn(f"release --commit {commit}", shown[3])
                self.assertTrue(shown[4].startswith("release (PowerShell): "), out)
                self.assertNotIn("no orchestrator claim", out)
                self.assertNotIn("SECRET-WHO", out)
                self.assertNotIn("Ada", out)

    def test_s019_limits_are_inclusive(self):
        """S-019's limits read as 'larger than' and 'longer than': exactly 16 KiB, exactly 256
        characters, and git mode 100755 are all still well-formed."""
        box = Sandbox(self)
        work = box.checkout()
        data = json.dumps(a_claim(remote=str(box.bare), who="w" * 256)).encode("utf-8")
        exact = data[:-1] + b" " * (16 * 1024 - len(data)) + b"}"
        self.assertEqual(len(exact), 16 * 1024)
        for case, entries in [("16 KiB", blob(exact)),
                              ("100755", [("100755", "blob", "claim.json", data)])]:
            with self.subTest(case):
                commit = box.plant(entries=entries)
                code, out, err = box.run(work, "status")
                self.assertEqual(code, 1, out + err)
                ClaimTests.assert_claim_shown(self, out, commit, "held")

    def test_s020_claim_over_a_malformed_claim(self):
        """S-020: `claim`, for any session, prints what S-019 prints, pushes nothing, exits 2."""
        box = Sandbox(self)
        work = box.checkout()
        commit = box.plant(entries=blob(claim_bytes(session="s-1", started="no time")))
        _, status_out, _ = box.run(work, "status")
        for session in ("s-1", "s-2"):
            with self.subTest(session):
                code, out, err = box.run(work, "claim", "--session", session, "--round", "6",
                                         "--integration-branch", "zen/kit-r6")
                self.assertEqual(code, 2, out + err)
                self.assertEqual(out, status_out)
                self.assertEqual(box.tip(), commit)


class AgeAndHandoverTests(unittest.TestCase):

    def test_s010_no_age_makes_a_claim_stale(self):
        """S-010: a thirty-day-old claim still refuses another session; age begins `30d`."""
        box = Sandbox(self)
        work = box.checkout()
        c1 = box.well_formed(session="s-1", started=iso(-30 * 86400 - 30))
        code, out, err = box.run(work, "claim", "--session", "s-2", "--round", "6",
                                 "--integration-branch", "zen/kit-r6")
        self.assertEqual(code, 1, out + err)
        ClaimTests.assert_claim_shown(self, out, c1, "refused")
        self.assertTrue(labelled(out)["age"].startswith("30d"), out)
        self.assertEqual(box.tip(), c1)

    def test_s023_age_is_whole_units_never_negative(self):
        """S-023: `2d 3h 5m`, `1d 5m`, `0m` and `0m`, read by `status` over live claims.

        Every past claim is timed, and the age asserted is the one the measured span allows.
        The 40-seconds-ago claim is 20 seconds from its next minute, which a loaded machine
        can spend between planting the claim and reading it (chore-0133 made it read `1m`
        with a 22.6-second gap); see `_assert_whole_minutes_within`. The two day-long claims
        sit five seconds past a minute, so a run slower than 55 seconds reads the next one
        (chore-0138); see `_assert_canonical_age_within`. A fast run still has to read
        exactly `2d 3h 5m`, `1d 5m` and `0m`.
        """
        box = Sandbox(self)
        work = box.checkout()
        cases = [(-(2 * 86400 + 3 * 3600 + 5 * 60) - 5, "2d 3h 5m"),
                 (-(86400 + 5 * 60) - 5, "1d 5m"),
                 (-40, "0m"),
                 (10 * 60, "0m")]
        for offset, expected in cases:
            with self.subTest(expected=expected, offset=offset):
                planted = time.monotonic()
                box.well_formed(started=iso(offset))
                code, out, err = box.run(work, "status")
                elapsed = time.monotonic() - planted
                self.assertEqual(code, 1, out + err)
                if offset == -40:
                    self._assert_whole_minutes_within(labelled(out)["age"], 40, elapsed)
                elif offset < 0:
                    self._assert_canonical_age_within(labelled(out)["age"], -offset, elapsed)
                else:
                    self.assertEqual(labelled(out)["age"], expected)

    def _assert_whole_minutes_within(self, age, seconds_ago, elapsed):
        """`age` is whole minutes, never negative, and no more than the delay allows.

        `iso()` truncates to the second, so `started` is between `seconds_ago` and
        `seconds_ago + 1` seconds before the plant, and `status` reads its clock at most
        `elapsed` seconds after it. The true age is therefore in
        `[seconds_ago, seconds_ago + 1 + elapsed)`, and its whole minutes in the range
        below. With no delay worth the name the range is `0` to `0`, as strict as S-023's
        literal `0m`; a slow run widens it by exactly what the clock says it took.
        """
        self.assertRegex(age, r"^\d+m$", "the age is whole minutes, and never negative")
        low = seconds_ago // 60
        high = int((seconds_ago + 1 + elapsed) // 60)
        self.assertTrue(low <= int(age[:-1]) <= high,
                        f"age {age!r} outside {low}m to {high}m for a {elapsed:.2f}s run")

    AGE_UNITS = (("d", 24 * 60), ("h", 60), ("m", 1))

    def _assert_canonical_age_within(self, age, seconds_ago, elapsed):
        """`age` is S-023's canonical `Nd Nh Nm` form, and no more than the delay allows.

        The form is parsed strictly rather than loosened: one space between units, units in
        day, hour, minute order and each at most once, no leading zero, no zero unit, hours
        under 24 and minutes under 60. Its total minutes are then bounded exactly as
        `_assert_whole_minutes_within` bounds a bare `Nm`, so a fast run is held to the one
        exact age and a slow run is widened by exactly what the clock says it took.
        """
        total, last = 0, -1
        for part in age.split(" "):
            match = re.fullmatch(r"([1-9]\d*)([dhm])", part)
            self.assertIsNotNone(match, f"age {age!r}: {part!r} is not a non-zero whole unit")
            units = [unit for unit, _ in self.AGE_UNITS]
            position = units.index(match.group(2))
            self.assertGreater(position, last, f"age {age!r}: units out of order or repeated")
            last = position
            count, per = int(match.group(1)), self.AGE_UNITS[position][1]
            if position:
                self.assertLess(count * per, self.AGE_UNITS[position - 1][1],
                                f"age {age!r}: {part!r} should carry into the larger unit")
            total += count * per
        low = seconds_ago // 60
        high = int((seconds_ago + 1 + elapsed) // 60)
        self.assertTrue(low <= total <= high,
                        f"age {age!r} ({total} minutes) outside {low} to {high} minutes "
                        f"for a {elapsed:.2f}s run")

    def test_the_canonical_age_helper_refuses_what_it_must(self):
        """A self-test of `_assert_canonical_age_within` (chore-0140).

        `chore-0138`'s verifier found two mutations of the helper that the suite did not
        notice, because every live run hands it a well-formed age. Here it is fed the
        exact age for a span of 2d 3h 5m and 5s at an elapsed of 0.5 s, which it must
        accept, and near misses, each of which it must refuse.
        """
        seconds_ago, elapsed = 2 * 86400 + 3 * 3600 + 5 * 60 + 5, 0.5
        self._assert_canonical_age_within("2d 3h 5m", seconds_ago, elapsed)
        refused = {
            "2d 03h 5m": "a leading zero",
            "1d 0h 5m": "a zero unit",
            "2d 3h 6m": "a minute past the bound",
            "2d 3h 4m": "a minute short of the bound",
            "1d 27h 5m": "hours that should carry into a day",
            "3h 2d 5m": "units out of order",
            "2d 3h 3h": "a unit repeated",
            "2d  3h 5m": "two spaces between units",
            "2d 3h 5m ": "a trailing space",
            "2d 3h 5": "a count with no unit",
            "-2d 3h 5m": "a negative count",
        }
        for age, why in refused.items():
            with self.subTest(age=age, why=why):
                with self.assertRaises(AssertionError):
                    self._assert_canonical_age_within(age, seconds_ago, elapsed)

    def test_s023_age_format_for_fixed_spans(self):
        """S-023 at the function, for spans no live run can hold still."""
        cases = [(2 * 86400 + 3 * 3600 + 5 * 60, "2d 3h 5m"), (86400 + 5 * 60, "1d 5m"),
                 (40, "0m"), (-600, "0m"), (59.9, "0m"), (60, "1m"), (3600, "1h"),
                 (86400 + 59, "1d")]
        for seconds, expected in cases:
            with self.subTest(seconds=seconds):
                self.assertEqual(claim_module.format_age(seconds), expected)

    def test_s014_handover_then_the_successor_claims_afresh(self):
        """S-014: s-1 releases, s-2 claims round 7 as Grace: a new commit, nothing carried over."""
        box = Sandbox(self)
        work = box.checkout()
        code, out, _ = box.run(work, "claim", "--session", "s-1", "--round", "6",
                               "--integration-branch", "zen/kit-r6")
        self.assertEqual(code, 0, out)
        c1 = labelled(out)["commit"]
        first_started = box.claim_json()["started"]
        code, out, _ = box.run(work, "release", "--commit", c1)
        self.assertEqual(code, 0, out)
        before = datetime.now(timezone.utc).replace(microsecond=0)
        code, out, err = box.run(work, "claim", "--session", "s-2", "--who", "Grace",
                                 "--round", "7", "--integration-branch", "zen/kit-r7")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(lines(out)[0], "claimed")
        c2 = box.tip()
        self.assertNotEqual(c2, c1)
        data = box.claim_json()
        self.assertEqual((data["session"], data["who"], data["round"],
                          data["integration_branch"]), ("s-2", "Grace", "7", "zen/kit-r7"))
        started = datetime.strptime(data["started"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc)
        self.assertGreaterEqual(started, before)
        self.assertGreaterEqual(data["started"], first_started)
        self.assertEqual(box.git(box.bare, "rev-list", "--count", c2), "1")

    def test_s029_no_harness_session_id(self):
        """S-029: without --session the claim's session is 32 lowercase hex characters, printed,
        and a second such run in another repository writes a different token."""
        tokens = []
        for _ in range(2):
            box = Sandbox(self)
            work = box.checkout()
            code, out, err = box.run(work, "claim", "--round", "6",
                                     "--integration-branch", "zen/kit-r6")
            self.assertEqual(code, 0, out + err)
            token = box.claim_json()["session"]
            self.assertRegex(token, r"^[0-9a-f]{32}$")
            self.assertEqual(labelled(out)["session"], token)
            tokens.append(token)
        self.assertNotEqual(tokens[0], tokens[1])


class BranchNameTests(unittest.TestCase):

    def assert_branch(self, zen_md, branch, source_words, commands=("status", "claim", "release")):
        box = Sandbox(self)
        work = box.checkout(zen_md=zen_md)
        for command in commands:
            with self.subTest(command=command):
                args = {"status": ["status"],
                        "claim": ["claim", "--session", "s-1", "--round", "6",
                                  "--integration-branch", "zen/kit-r6"],
                        "release": ["release", "--commit", "c" * 40]}[command]
                code, out, err = box.run(work, *args)
                branch_lines = [l for l in lines(out) if l.startswith("branch: ")]
                self.assertEqual(len(branch_lines), 1, out + err)
                self.assertTrue(branch_lines[0].startswith(f"branch: {branch} ("), out)
                self.assertIn(source_words, branch_lines[0])
        return box

    def test_s015_no_integration_prefix_configured(self):
        """S-015: a usable block without the key: `orchestrator-claim`, `integration_prefix absent`."""
        box = self.assert_branch("```zen-config\nconfig_version: 1\ntracker: quests\n```\n",
                                 "orchestrator-claim", "integration_prefix absent")
        self.assertTrue(box.tip("orchestrator-claim"))

    def test_s016_an_unusable_integration_prefix_is_treated_as_absent(self):
        """S-016: a missing file, a block that does not parse, a newer version, or `none`."""
        cases = [
            (None, "docs/agents/zen.md missing"),
            ("```zen-config\nconfig_version: 1\nintegration_prefix zen/\n```\n", "does not parse"),
            ("```zen-config\nconfig_version: 2\nintegration_prefix: zen/\n```\n",
             "config_version"),
            ("```zen-config\nconfig_version: 1\nintegration_prefix: none\n```\n",
             "integration_prefix is none"),
        ]
        for zen_md, words in cases:
            with self.subTest(words=words):
                box = self.assert_branch(zen_md, "orchestrator-claim", words)
                self.assertEqual(box.tip(), "")

    def test_s031_an_integration_prefix_that_makes_no_valid_branch_name(self):
        """S-031: `-x/` and `zen..bad/`: `cannot use branch`, the name and the reason, exit 2,
        nothing read or pushed, no fallback to `orchestrator-claim`."""
        for prefix, reason in (("-x/", "begins with -"), ("zen..bad/", "check-ref-format")):
            box = Sandbox(self)
            # An origin that cannot be read proves nothing was read: a read would say so.
            work = box.checkout(zen_md=f"```zen-config\nconfig_version: 1\n"
                                       f"integration_prefix: {prefix}\n```\n",
                                origin=str(box.dir / "no such origin.git"))
            for args in (["status"], ["claim", "--session", "s", "--round", "6",
                                      "--integration-branch", "zen/x"],
                         ["release", "--commit", "c" * 40]):
                with self.subTest(prefix=prefix, command=args[0]):
                    code, out, err = box.run(work, *args)
                    self.assertEqual(code, 2, out + err)
                    self.assertEqual(lines(out)[0], "cannot use branch", out)
                    self.assertIn(f"{prefix}orchestrator-claim", out)
                    self.assertIn(reason, out)
                    self.assertNotIn("git: ", out)
                    self.assertNotIn("branch: orchestrator-claim", out)


class ReleaseCommandTests(unittest.TestCase):

    def test_s032_paths_with_spaces_are_quoted_for_each_shell(self):
        """S-032: the spec's own example, at the function that writes the two lines."""
        got = claim_module.release_commands(
            r"C:\Program Files\Python312\python.exe",
            r"C:\Users\Ada\my tools\orchestrate\scripts\claim.py", r"D:\work\my kit", "c1")
        self.assertEqual(got, [
            r"release: 'C:\Program Files\Python312\python.exe' "
            r"'C:\Users\Ada\my tools\orchestrate\scripts\claim.py' -C 'D:\work\my kit' "
            r"release --commit c1",
            r"release (PowerShell): & 'C:\Program Files\Python312\python.exe' "
            r"'C:\Users\Ada\my tools\orchestrate\scripts\claim.py' -C 'D:\work\my kit' "
            r"release --commit c1",
        ])

    def test_s032_a_quote_in_a_path(self):
        """S-032: `'` is written `'\\''` in the `release:` line and `''` in the PowerShell line."""
        got = claim_module.release_commands("/usr/bin/python3", "/opt/claim.py",
                                            "/home/o'neil/kit", "c1")
        self.assertEqual(got[0], "release: '/usr/bin/python3' '/opt/claim.py' "
                                 "-C '/home/o'\\''neil/kit' release --commit c1")
        self.assertEqual(got[1], "release (PowerShell): & '/usr/bin/python3' '/opt/claim.py' "
                                 "-C '/home/o''neil/kit' release --commit c1")

    def test_s032_curly_single_quotes_are_doubled_for_powershell(self):
        """S-032 as amended: PowerShell reads U+2018, U+2019, U+201A and U+201B as single
        quotes, so the PowerShell line doubles each; the POSIX line leaves them alone."""
        for char in ("‘", "’", "‚", "‛"):
            with self.subTest(char=f"U+{ord(char):04X}"):
                got = claim_module.release_commands("/usr/bin/python3", "/opt/claim.py",
                                                    f"/home/o{char}neil/kit", "c1")
                self.assertEqual(got[0], f"release: '/usr/bin/python3' '/opt/claim.py' "
                                         f"-C '/home/o{char}neil/kit' release --commit c1")
                self.assertEqual(got[1], f"release (PowerShell): & '/usr/bin/python3' "
                                         f"'/opt/claim.py' -C '/home/o{char}{char}neil/kit' "
                                         f"release --commit c1")

    def test_s032_a_curly_apostrophe_in_a_path_runs_in_powershell(self):
        """S-032 as amended, end to end: a script and a checkout under paths holding U+2019,
        the printed PowerShell line run by PowerShell, releases."""
        shell = shutil.which("pwsh") or (shutil.which("powershell") if os.name == "nt" else None)
        if shell is None:
            self.skipTest("no PowerShell on this machine to run the PowerShell line through")
        box = Sandbox(self)
        tools = box.dir / "o’neil tools"
        tools.mkdir(parents=True)
        script = tools / "claim.py"
        shutil.copyfile(SCRIPT, script)
        work = box.checkout("my’kit")
        box.well_formed()
        code, out, err = box.run(work, "status", script=script)
        self.assertEqual(code, 1, out + err)
        line = labelled(out)["release (PowerShell)"]
        proc = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command",
                               line + "; exit $LASTEXITCODE"], cwd=box.dir, env=box.env,
                              capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
        shell_out = proc.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
        self.assertEqual(proc.returncode, 0, shell_out + proc.stderr.decode("utf-8", "replace"))
        self.assertEqual(lines(shell_out)[0], "released")
        self.assertEqual(box.tip(), "")

    def test_s032_printed_lines_run_from_paths_with_spaces_and_quotes(self):
        """S-032 end to end: a script and a checkout under paths with a space and a quote, the
        printed line pasted into its shell, releases."""
        box = Sandbox(self)
        tools = box.dir / "my tools" / "o'neil"
        tools.mkdir(parents=True)
        script = tools / "claim.py"
        shutil.copyfile(SCRIPT, script)
        work = box.checkout("my kit")
        box.well_formed()
        code, out, err = box.run(work, "status", script=script)
        self.assertEqual(code, 1, out + err)
        self.assertIn(claim_module.quote_posix(str(script)), labelled(out)["release"])
        self.assertIn("-C " + claim_module.quote_posix(str(work)), labelled(out)["release"])
        code, shell_out, shell_err = run_in_its_shell(box, out, box.dir)
        self.assertEqual(code, 0, shell_out + shell_err)
        self.assertEqual(lines(shell_out)[0], "released")
        self.assertEqual(box.tip(), "")


UPSTREAM = "https://github.com/acme/kit.git"
FORK = "https://github.com/someone/kit-fork.git"
REFUSE_CLAIM_PUSH = ('while read old new ref; do case "$ref" in *orchestrator-claim)\n'
                     '  echo "protected branch: you are not allowed to push here" >&2; exit 1;;\n'
                     'esac; done\nexit 0\n')
REFUSE_DELETION = ('while read old new ref; do case "$new" in 0000000000000000000000000000000000000000)\n'
                   '  echo "deletion of $ref is not allowed" >&2; exit 1;;\n'
                   'esac; done\nexit 0\n')


class RemoteTests(unittest.TestCase):

    def test_s017_a_checkout_with_a_different_remote_is_warned(self):
        """S-017: status and a refused claim each add one `warning:` naming both URLs, exit 1."""
        box = Sandbox(self)
        work = box.checkout(origin=FORK)
        box.alias(work, FORK)
        c1 = box.well_formed(remote=UPSTREAM)
        for args, first in ((["status"], "held"),
                            (["claim", "--session", "s-2", "--round", "6",
                              "--integration-branch", "zen/x"], "refused")):
            with self.subTest(first):
                code, out, err = box.run(work, *args)
                self.assertEqual(code, 1, out + err)
                ClaimTests.assert_claim_shown(self, out, c1, first)
                warnings = [l for l in lines(out) if l.startswith("warning:")]
                self.assertEqual(len(warnings), 1, out)
                self.assertIn(UPSTREAM, warnings[0])
                self.assertIn(FORK, warnings[0])

    def test_s017_one_trailing_slash_or_git_raises_no_warning(self):
        """S-017: URLs that differ only by one trailing `/` or one trailing `.git` match."""
        box = Sandbox(self)
        work = box.checkout(origin=FORK)
        box.alias(work, FORK)
        for remote in ("https://github.com/someone/kit-fork", "https://github.com/someone/kit-fork.git/",
                       "https://github.com/someone/kit-fork/"):
            with self.subTest(remote):
                box.well_formed(remote=remote)
                code, out, _ = box.run(work, "status")
                self.assertEqual(code, 1, out)
                self.assertNotIn("warning:", out)
        box.well_formed(remote="https://github.com/someone/kit-fork.git.git")
        code, out, _ = box.run(work, "status")
        self.assertIn("warning:", out, "two trailing .git are not one")

    def test_s030_release_from_a_checkout_of_another_repository_is_refused(self):
        """S-030: nothing deleted, `refused` naming both URLs, exit 1, and the plain leased git
        deletion for the -C repository in both shells' quoting, which acts on its origin."""
        box = Sandbox(self)
        work = box.checkout("my fork", origin=FORK)
        box.alias(work, FORK)
        c1 = box.well_formed(remote=UPSTREAM)
        code, out, err = box.run(work, "release", "--commit", c1)
        self.assertEqual(code, 1, out + err)
        self.assertEqual(lines(out)[0], "refused")
        self.assertIn(UPSTREAM, out)
        self.assertIn(FORK, out)
        self.assertEqual(box.tip(), c1)
        fields = labelled(out)
        lease = f"--force-with-lease='refs/heads/{BRANCH}:{c1}' origin ':refs/heads/{BRANCH}'"
        self.assertEqual(fields["release with git"],
                         f"git -C {claim_module.quote_posix(str(work))} push {lease}")
        self.assertEqual(fields["release with git (PowerShell)"],
                         f"git -C {claim_module.quote_powershell(str(work))} push {lease}")
        if os.name == "nt":
            shell = shutil.which("pwsh") or shutil.which("powershell")
            argv = [shell, "-NoProfile", "-NonInteractive", "-Command",
                    fields["release with git (PowerShell)"] + "; exit $LASTEXITCODE"]
        else:
            argv = ["sh", "-c", fields["release with git"]]
        proc = subprocess.run(argv, cwd=box.dir, env=box.env, capture_output=True,
                              stdin=subprocess.DEVNULL, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(box.tip(), "", "the printed deletion acts on the -C repository's origin")

    def test_s034_a_push_url_other_than_the_fetch_url_cannot_tell(self):
        """S-034: `origin` pushes to another repository than it fetches from, and the claim is
        in the push repository: every command says `cannot tell`, naming both cleaned URLs,
        exits 2, and never says `no orchestrator claim`."""
        box = Sandbox(self)
        push_bare = box.dir / "push.git"
        box.git(box.dir, "init", "-q", "--bare", str(push_bare))
        code, out, _ = box.run(box.checkout("taker", origin=str(push_bare)), "claim",
                               "--session", "s-1", "--round", "6", "--integration-branch", "zen/x")
        self.assertEqual(code, 0, out)
        held = box.git(push_bare, "rev-parse", REF)
        work = box.checkout()
        box.git(work, "config", "remote.origin.pushurl", str(push_bare))
        for args in ALL_COMMANDS:
            with self.subTest(command=args[0]):
                code, out, err = box.run(work, *args)
                self.assertEqual(code, 2, out + err)
                self.assertEqual(lines(out)[0], "cannot tell whether an orchestrator claim is held")
                self.assertNotIn("no orchestrator claim", out)
                self.assertIn(f"fetch URL: {box.bare}", lines(out))
                self.assertIn(f"push URL: {push_bare}", lines(out))
                self.assertIn(f"branch: {BRANCH} (integration_prefix in docs/agents/zen.md)",
                              lines(out))
                self.assertEqual(box.tip(), "")
                self.assertEqual(box.git(push_bare, "rev-parse", REF), held)

    def test_s034_the_urls_are_named_cleaned(self):
        """S-034: a push URL carrying a credential is named cleaned, before anything is read."""
        box = Sandbox(self)
        work = box.checkout()
        box.git(work, "config", "remote.origin.pushurl",
                "https://ada:tok123@claim-test.invalid/acme/kit.git?ref=x")
        code, out, err = box.run(work, "status")
        self.assertEqual(code, 2, out + err)
        self.assertIn("push URL: https://claim-test.invalid/acme/kit.git", lines(out))
        self.assertNotIn("tok123", out + err)

    def test_s013_the_remote_refuses_the_deletion(self):
        """S-013: `could not release` with git's refusal text, exit 2, the branch still there,
        and the release commands for the person."""
        box = Sandbox(self)
        work = box.checkout()
        c1 = box.well_formed()
        box.pre_receive(REFUSE_DELETION)
        code, out, err = box.run(work, "release", "--commit", c1)
        self.assertEqual(code, 2, out + err)
        self.assertEqual(lines(out)[0], "could not release")
        self.assertIn("deletion of refs/heads/zen/orchestrator-claim is not allowed", out)
        self.assertIn(f"release --commit {c1}", labelled(out)["release"])
        self.assertIn("release (PowerShell)", labelled(out))
        self.assertEqual(box.tip(), c1)

    def test_s027_a_credential_in_the_origin_url_never_leaves_the_machine(self):
        """S-027: the claim and its output carry the cleaned URL; git's echo is redacted."""
        secret_url = "https://ada:tok123@github.com/acme/kit.git?ref=x#frag"
        box = Sandbox(self)
        work = box.checkout(origin=secret_url)
        box.alias(work, secret_url)
        code, out, err = box.run(work, "claim", "--session", "s-1", "--round", "6",
                                 "--integration-branch", "zen/kit-r6")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(box.claim_json()["remote"], "https://github.com/acme/kit.git")
        self.assertEqual(labelled(out)["remote"], "https://github.com/acme/kit.git")
        printed = out + err
        c1 = labelled(out)["commit"]
        box.pre_receive(f'echo "refusing a push to {secret_url}" >&2\nexit 1\n')
        code, out, err = box.run(work, "release", "--commit", c1)
        self.assertEqual(code, 2, out + err)
        self.assertIn("https://<redacted>@github.com/acme/kit.git?ref=x#frag", out)
        printed += out + err
        _, out, err = box.run(work, "status")
        printed += out + err
        self.assertNotIn("tok123", printed)
        pushed = box.git(box.bare, "cat-file", "--batch-all-objects", "--batch")
        self.assertNotIn("tok123", pushed)
        self.assertIn("https://github.com/acme/kit.git", pushed)

    def test_s027_redaction_and_cleaning_at_the_functions(self):
        """S-027 and the Terms: cleaned URL and redacted text, for forms no hook produces."""
        self.assertEqual(claim_module.clean_url("https://ada:tok123@github.com/acme/kit.git?ref=x#frag"),
                         "https://github.com/acme/kit.git")
        self.assertEqual(claim_module.clean_url("ssh://git@host:22/a/b.git"), "ssh://host:22/a/b.git")
        self.assertEqual(claim_module.clean_url("git@github.com:acme/kit.git"), "github.com:acme/kit.git")
        self.assertEqual(claim_module.clean_url("https://a@b:c@host/x"), "https://host/x")
        self.assertEqual(claim_module.redact("fatal: 'https://ada:tok123@github.com/acme/kit.git?ref=x#frag'"),
                         "fatal: 'https://<redacted>@github.com/acme/kit.git?ref=x#frag'")
        self.assertEqual(claim_module.redact("see https://github.com/acme/kit.git"),
                         "see https://github.com/acme/kit.git")


class UnsafeValueTests(unittest.TestCase):

    def test_s021_a_value_claim_would_write_is_missing_or_unsafe(self):
        """S-021: nothing pushed, `could not claim` naming the value at fault, exit 2."""
        base = {"--session": "s-1", "--round": "6", "--integration-branch": "zen/kit-r6"}
        cases = [
            ("no who", dict(base), None, "user.name"),
            ("no round", {k: v for k, v in base.items() if k != "--round"}, "Ada", "--round"),
            ("no integration branch", {k: v for k, v in base.items()
                                       if k != "--integration-branch"}, "Ada", "--integration-branch"),
            ("a line break in who", dict(base, **{"--who": "Ada\nclaimed"}), "Ada", "--who"),
            ("an over-long session", dict(base, **{"--session": "s" * 257}), "Ada", "--session"),
            ("an empty round", dict(base, **{"--round": ""}), "Ada", "--round"),
            ("a direction override", dict(base, **{"--integration-branch": "zen/‮x"}), "Ada",
             "--integration-branch"),
            ("a control character in user.name", dict(base), "Ada\u0007", "user.name"),
        ]
        for case, flags, user_name, names in cases:
            with self.subTest(case):
                box = Sandbox(self)
                work = box.checkout(user_name=user_name)
                args = ["claim"]
                for flag, value in flags.items():
                    args += [flag, value]
                code, out, err = box.run(work, *args)
                self.assertEqual(code, 2, out + err)
                self.assertEqual(lines(out)[0], "could not claim")
                self.assertIn(names, out)
                self.assertEqual(box.tip(), "")

    def test_s021_an_unsafe_remote_is_named_without_echoing_it(self):
        """S-021: a cleaned origin over 256 characters: `remote` and the rule, never the URL."""
        box = Sandbox(self)
        long_url = "https://github.com/acme/" + "k" * 300 + ".git"
        work = box.checkout(origin=long_url)
        box.alias(work, long_url)
        code, out, err = box.run(work, "claim", "--session", "s-1", "--round", "6",
                                 "--integration-branch", "zen/kit-r6")
        self.assertEqual(code, 2, out + err)
        self.assertEqual(lines(out)[0], "could not claim")
        self.assertIn("remote", out)
        self.assertIn("256", out)
        self.assertNotIn("k" * 300, out + err)
        self.assertEqual(box.tip(), "")


class RefusedPushTests(unittest.TestCase):

    def test_s024_a_push_refused_for_another_reason(self):
        """S-024: a protection rule refuses the claim push and no claim stands behind it:
        `could not claim` with git's text, nothing more pushed, exit 2, and the advice that a
        retry helps only for a transient refusal and to ask the person."""
        box = Sandbox(self)
        work = box.checkout()
        box.pre_receive(REFUSE_CLAIM_PUSH)
        code, out, err = box.run(work, "claim", "--session", "s-1", "--round", "6",
                                 "--integration-branch", "zen/kit-r6")
        self.assertEqual(code, 2, out + err)
        self.assertEqual(lines(out)[0], "could not claim")
        self.assertIn("protected branch: you are not allowed to push here", out)
        self.assertIn("transient", out)
        self.assertIn("ask the person", out)
        self.assertNotIn("may be run again", out)
        self.assertEqual(box.tip(), "")
        self.assertEqual(box.git(box.bare, "for-each-ref"), "")

    def test_s024_the_winner_released_in_between(self):
        """S-024: the branch was there when the push arrived and gone when `claim` re-read:
        `could not claim` with git's text, exit 2, and `claim` may be run again.

        The stand-in ssh server moves the branch between connections: it appears after
        `claim`'s first read and is deleted after its refused push.
        """
        box = Sandbox(self)
        rival = box.well_formed(session="s-1")
        box.git(box.bare, "update-ref", "-d", REF)
        env, state = box.ssh_server({"1": [["set", REF, rival]], "2": [["delete", REF]]})
        work = box.checkout(origin=SSH_ORIGIN)
        code, out, err = box.run(work, "claim", "--session", "s-2", "--round", "6",
                                 "--integration-branch", "zen/kit-r6", env=env)
        self.assertEqual(json.loads(state.read_text())["count"], 3, out + err)
        self.assertEqual(code, 2, out + err)
        self.assertEqual(lines(out)[0], "could not claim")
        self.assertIn("git: ", out)
        self.assertIn("may be run again", out)
        self.assertNotIn("ask the person", out)
        self.assertEqual(box.tip(), "")

    def test_s024_a_push_refused_by_the_checkouts_own_hook(self):
        """S-024: the checkout's own `pre-push` hook refuses the claim push. The output says the
        push was refused, never that `origin` refused it, and git's text says where."""
        box = Sandbox(self)
        work = box.checkout()
        hooks = box.dir / "local-hooks"
        write_text(hooks / "pre-push", "#!/bin/sh\necho 'local policy: no pushes today' >&2\nexit 1\n")
        os.chmod(hooks / "pre-push", 0o755)
        box.git(work, "config", "core.hooksPath", hooks.as_posix())
        code, out, err = box.run(work, "claim", "--session", "s-1", "--round", "6",
                                 "--integration-branch", "zen/kit-r6")
        self.assertEqual(code, 2, out + err)
        self.assertEqual(lines(out)[0], "could not claim")
        self.assertIn("reason: the push was refused", out)
        self.assertNotIn("origin refused", out)
        self.assertIn("git: local policy: no pushes today", out)
        self.assertEqual(box.tip(), "")

    def test_s033_the_claim_commit_is_never_signed(self):
        """S-033: with signing on and a working signing program, the claim commit carries no
        signature; the same program does sign an ordinary commit, so the fixture is live."""
        box = Sandbox(self)
        work = box.checkout()
        fake = box.dir / "fake-gpg.py"
        write_text(fake, (
            "import sys\nsys.stdin.buffer.read()\n"
            "sys.stderr.write('[GNUPG:] SIG_CREATED D 1 8 00 1 X\\n')\n"
            "sys.stdout.write('-----BEGIN PGP SIGNATURE-----\\n\\nZmFrZQ==\\n"
            "-----END PGP SIGNATURE-----\\n')\n"))
        wrapper = box.dir / "fake-gpg"
        write_text(wrapper, f"#!/bin/sh\nexec '{Path(sys.executable).as_posix()}' "
                            f"'{fake.as_posix()}' \"$@\"\n")
        os.chmod(wrapper, 0o755)
        box.git(work, "config", "commit.gpgsign", "true")
        box.git(work, "config", "user.signingkey", "TESTKEY")
        box.git(work, "config", "user.email", "ada@example.invalid")
        box.git(work, "config", "gpg.program", wrapper.as_posix())
        env = dict(box.env)
        proc = subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "signed"], cwd=work,
                              env=env, capture_output=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("gpgsig", box.git(work, "cat-file", "commit", "HEAD"),
                      "the fixture's signing program must work")
        code, out, err = box.run(work, "claim", "--session", "s-1", "--round", "6",
                                 "--integration-branch", "zen/kit-r6")
        self.assertEqual(code, 0, out + err)
        commit = box.git(box.bare, "cat-file", "commit", box.tip())
        self.assertNotIn("gpgsig", commit)

    def test_s033_a_repository_that_requires_signed_commits(self):
        """S-033: origin refuses unsigned commits on every branch: `claim` answers as S-024."""
        box = Sandbox(self)
        work = box.checkout()
        box.pre_receive('while read old new ref; do\n'
                        '  git cat-file commit "$new" | grep -q "^gpgsig" || '
                        '{ echo "commits must be signed" >&2; exit 1; }\n'
                        'done\nexit 0\n')
        code, out, err = box.run(work, "claim", "--session", "s-1", "--round", "6",
                                 "--integration-branch", "zen/kit-r6")
        self.assertEqual(code, 2, out + err)
        self.assertEqual(lines(out)[0], "could not claim")
        self.assertIn("commits must be signed", out)
        self.assertIn("ask the person", out)
        self.assertEqual(box.tip(), "")


ALL_COMMANDS = (["status"],
                ["claim", "--session", "s-1", "--round", "6", "--integration-branch", "zen/x"],
                ["release", "--commit", "c" * 40])


class GitCannotAnswerTests(unittest.TestCase):

    def assert_cannot_tell(self, box, work, env=None, words=None, timeout=60):
        for args in ALL_COMMANDS:
            with self.subTest(command=args[0]):
                code, out, err = box.run(work, *args, env=env, timeout=timeout)
                self.assertEqual(code, 2, out + err)
                self.assertEqual(lines(out)[0], "cannot tell whether an orchestrator claim is held")
                self.assertNotIn("no orchestrator claim\n", out)
                self.assertNotIn("nothing released", out)
                if words:
                    self.assertIn(words, out)
                # The branch is known before origin is read, and every command prints it.
                self.assertIn(f"branch: {BRANCH} (integration_prefix in docs/agents/zen.md)",
                              lines(out))
                self.assertEqual(box.tip(), "")

    def test_s018_origin_cannot_be_reached(self):
        """S-018: an unreachable origin: `cannot tell`, git's text, exit 2, for every command."""
        box = Sandbox(self)
        work = box.checkout(origin=str(box.dir / "nowhere" / "origin.git"))
        self.assert_cannot_tell(box, work, words="git: ")

    def test_s018_no_origin_remote(self):
        """S-018: a checkout with no `origin` remote."""
        box = Sandbox(self)
        work = box.checkout()
        box.git(work, "remote", "remove", "origin")
        self.assert_cannot_tell(box, work, words="reason: no origin remote")

    def test_s018_a_credential_git_could_only_get_by_prompting(self):
        """S-018: an origin answering 401: git fails at once instead of prompting."""
        import http.server
        import threading

        class Unauthorised(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="kit"')
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Unauthorised)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        box = Sandbox(self)
        work = box.checkout(origin=f"http://127.0.0.1:{server.server_address[1]}/kit.git")
        # The stand-in for a credential manager: it waits for a person, as a window or a
        # terminal prompt would, unless git's environment tells it no person is there.
        helper = box.dir / "credential-helper.py"
        write_text(helper, (
            "import os, sys, time\nsys.stdin.read()\n"
            "if os.environ.get('GIT_TERMINAL_PROMPT') != '0' or "
            "os.environ.get('GCM_INTERACTIVE') != 'never':\n"
            "    time.sleep(45)\n"))
        box.git(work, "config", "credential.helper",
                f"!'{Path(sys.executable).as_posix()}' '{helper.as_posix()}'")
        self.assert_cannot_tell(box, work, words="git: ", timeout=30)

    def test_s018_ssh_runs_in_batch_mode_unless_the_person_chose_a_command(self):
        """S-018: with no ssh command of the person's, git's ssh runs with BatchMode=yes, so a
        passphrase or host-key question fails instead of waiting."""
        # The ssh command git runs is read from git's own trace, not only from a stand-in `ssh`
        # on PATH: on a Windows runner, Git for Windows can resolve `ssh` to its bundled
        # client ahead of PATH, so the stand-in is never run there. The stand-in still goes
        # first on PATH, so no real ssh is reached where the PATH lookup is honoured.
        box = Sandbox(self)
        fake_bin = box.dir / "bin"
        write_text(fake_bin / "ssh", "#!/bin/sh\n"
                                     "echo 'Permission denied (publickey).' >&2\nexit 255\n")
        os.chmod(fake_bin / "ssh", 0o755)
        trace = box.dir / "git-trace.txt"
        work = box.checkout(origin="ssh://git@claim-test.invalid/acme/kit.git")
        env = dict(box.env, PATH=str(fake_bin) + os.pathsep + box.env.get("PATH", ""),
                   GIT_TRACE=str(trace))

        def ssh_commands():
            return [line for line in trace.read_text(errors="replace").splitlines()
                    if "run_command" in line and "claim-test.invalid" in line]

        code, out, err = box.run(work, "status", env=env, timeout=30)
        self.assertEqual(code, 2, out + err)
        self.assertEqual(lines(out)[0], "cannot tell whether an orchestrator claim is held")
        ran = ssh_commands()
        self.assertTrue(ran, "git never ran ssh")
        self.assertTrue(all("BatchMode=yes" in line for line in ran), ran)
        # The person's own choice is left alone.
        box.git(work, "config", "core.sshCommand", "ssh -o PersonsOwn=yes")
        trace.unlink()
        code, out, err = box.run(work, "status", env=env, timeout=30)
        self.assertEqual(code, 2, out + err)
        ran = ssh_commands()
        self.assertTrue(ran, "git never ran ssh")
        self.assertTrue(all("PersonsOwn=yes" in line for line in ran), ran)
        self.assertFalse(any("BatchMode" in line for line in ran), ran)

    def test_s018_git_is_not_on_the_path(self):
        """S-018: no git: `cannot tell`, naming the version needed, exit 2."""
        box = Sandbox(self)
        work = box.checkout()
        empty = box.dir / "empty-bin"
        empty.mkdir()
        env = dict(box.env, PATH=str(empty))
        for args in ALL_COMMANDS:
            with self.subTest(command=args[0]):
                code, out, err = box.run(work, *args, env=env)
                self.assertEqual(code, 2, out + err)
                self.assertEqual(lines(out)[0], "cannot tell whether an orchestrator claim is held")
                self.assertIn("2.24", out)

    def test_s018_git_older_than_2_24(self):
        """S-018: a git that reports 2.23.4: the version found and the one needed, exit 2."""
        box = Sandbox(self)
        work = box.checkout()
        fake_bin = box.dir / "old-git"
        if os.name == "nt":
            write_text(fake_bin / "git.bat", "@echo git version 2.23.4.windows.1\r\n")
        else:
            write_text(fake_bin / "git", "#!/bin/sh\necho 'git version 2.23.4'\n")
            os.chmod(fake_bin / "git", 0o755)
        env = dict(box.env, PATH=str(fake_bin) + os.pathsep + box.env.get("PATH", ""))
        for args in ALL_COMMANDS:
            with self.subTest(command=args[0]):
                code, out, err = box.run(work, *args, env=env)
                self.assertEqual(code, 2, out + err)
                self.assertEqual(lines(out)[0], "cannot tell whether an orchestrator claim is held")
                self.assertIn("2.23.4", out)
                self.assertIn("2.24", out)
                self.assertEqual(box.tip(), "")


if __name__ == "__main__":
    unittest.main()
