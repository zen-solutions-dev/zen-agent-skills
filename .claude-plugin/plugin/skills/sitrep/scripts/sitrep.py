#!/usr/bin/env python3
"""sitrep: a board for one repository, generated from its own tracked records.

    python sitrep.py

The behavioural contract is `docs/spec/sitrep.md` in the Zen Agent Skills repository. This file
implements it one task at a time, in the order that spec's readiness record sets: `feat-0066`
built what waits on the person and what is blocked, `feat-0067` added in-flight work and what
changed since a revision, `feat-0068` added evidence tiers and declared figures, `feat-0069` adds
the person's watermark, and the tasks after it add the renderings and the session-start hook.
`feat-0111` reads the base branch from `zen-config`'s `base_branch` when `.sitrep.json` names
none, and puts the base branch on the board as a figure with its tier; `chore-0126` gave the
figure that name, keeping the `.sitrep.json` key `integration_branch` as it was.
Sections owed to a later task are present in the board with an empty value, so the board's shape
never changes under a reader.

Standard library only, so it runs on a bare Python 3 wherever the skill is installed.

Six properties are load-bearing and shape everything below.

**Only tracked records are state.** Task files are found with `git ls-files`, never with a
directory listing, because an untracked file on one machine is not part of the repository. The
sample-app prototype this replaces met a simulator output in an untracked folder that reported 70
where a fresh run reported 74, and it looked exactly as authoritative as everything else.

**A decision answers only the questions above it.** A task routinely carries an answered
`## Decision` from one round and a new `## Open question` raised after it. Asking whether both
headings exist anywhere marked such a task answered and dropped the only P1 from the prototype's
queue, so the rule here is positional: the task waits while its last open question has no decision
below it.

**In flight comes from git, not from task status.** No task file in any of the author's
repositories sets `status: in_progress`, and the prototype reported nothing in progress while a
worktree held uncommitted work. Worktrees and unmerged branches are what work in flight actually
looks like.

**A figure's tier is derived from where it came from, never asserted.** A page where every number
looks equally solid is how a wrong number survives, so each figure carries the tier its source
earns and no more: an untracked file cannot rise above White whatever it is declared as, and Gold
needs a named test this script can actually find.

**The watermark is the person's, and only the person moves it.** Several sessions share one
checkout, and the prototype moved its "since you last looked" marker whenever any of them started,
so it was cleared before anyone had read a thing. Here it lives outside the repository, and it moves
only when a session transcript shows a prompt marked as typed by a person after a sitrep was shown.
`chore-0093` settled that the transcript, and not the prompt hook's input, is where that can be told.

**Nothing in the repository changes.** Every git call runs with optional locks off, so not even
`git status` refreshes the index behind the person's back, and the person's state is written only
under their own home directory.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SCHEMA_VERSION = 1

# The evidence ladder, lowest first. The names are the spec's Proposed Surface, and the rules
# module that restates them for agents uses the same ones.
TIERS = ("white", "green", "blue", "purple", "gold")
TIER_NAMES = {tier: tier.capitalize() for tier in TIERS}

# The tracker directory, `.quests/`. Its name before the rename to quests (feat-0101),
# `.tasks/`, was read as an alias until v0.3.0 removed it (R2-10, `chore-0142`). It is listed
# only to count what goes unread and, in the changed-since diff, as the source of a rename, so a
# commit that moves it to `.quests/` is recognised as a move rather than as files arriving.
TRACKER_DIR = ".quests"
OLD_TRACKER_DIR = ".tasks"
TRACKER_DIRS = (TRACKER_DIR, OLD_TRACKER_DIR)
TASK_PATH_RE = re.compile(r"^\.quests/(?:done/)?([a-z]+-\d{4})-[^/]+\.md$")
DONE_PATH_RE = re.compile(r"^\.quests/done/")
# A task file under the old name, counted for the notice and never read. A rename's source may
# sit under either `done/`, so the history diff asks this of it.
OLD_TASK_PATH_RE = re.compile(r"^\.tasks/(?:done/)?[a-z]+-\d{4}-[^/]+\.md$")
ANY_DONE_PATH_RE = re.compile(r"^\.(?:quests|tasks)/done/")
TASK_ID_RE = re.compile(r"\b[a-z]+-\d{4}\b")
FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)
FIELD_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):[ \t]*(.*)$")
LIST_ITEM_RE = re.compile(r"^[ \t]+-[ \t]*(.*)$")

# A level-two heading whose text begins with these words. Matched in any letter case: a missed
# row on the person's queue is the worst failure this board can have, and a repository that
# writes "## Open Question" should not lose one for its capitalisation.
OPEN_QUESTION_RE = re.compile(r"^##[ \t]+open question", re.M | re.I)
DECISION_RE = re.compile(r"^##[ \t]+decision", re.M | re.I)
# Any heading, at any level, carrying the phrase bug-0126 in sample-app already used.
HUMAN_EYE_RE = re.compile(r"^#{1,6}[ \t]+.*held open for a human eye", re.M | re.I)
PRIORITY_RE = re.compile(r"^P(\d+)$", re.I)

# The repository's own board configuration, committed at its top level.
CONFIG_FILE = ".sitrep.json"
# The kit's per-repository setup file, whose `zen-config` block may name `base_branch`
# (`docs/spec/zen-config.md`). Read without running its validator, per that contract's Readers rule.
ZEN_CONFIG_FILE = "docs/agents/zen.md"
ZEN_CONFIG_VERSION = "1"
# The fence that opens or closes a block: backticks or tildes, indented at most three spaces.
ZEN_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
# Where the base branch came from when it was passed to build_board() directly.
SOURCE_ARGUMENT = "argument"
# One `name` or `name[field=value]` per dotted segment.
SEGMENT_RE = re.compile(r"^([^\[\]]*)(?:\[([^=\[\]]+)=([^\[\]]*)\])?$")
# The spec's "tracked test file": a name starting `test_`, or containing `.test.` or `_test.`.
TEST_FILE_GLOBS = (":(glob)**/test_*", ":(glob)**/*.test.*", ":(glob)**/*_test.*")

# The tree git uses for "nothing", so a first look over a young repository covers all of it.
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
FIRST_LOOK_DAYS = 7
# How many shown sitreps a person's state remembers. Enough to span several sessions a day for a
# week; older ones can no longer move the watermark forward anyway once a later one has.
SHOWN_KEPT = 50

KIND_CAUGHT_UP = "caught-up"
KIND_FIRST_LOOK = "first-look"
KIND_RESET = "reset"
KIND_EXPLICIT = "explicit"

NOTICE_NO_TASKS = "no task tracking"
NOTICE_NO_INTEGRATION = "no base branch"
NOTICE_BASE_NONE = "no base branch: docs/agents/zen.md sets base_branch: none"
NOTICE_ZEN_UNPARSED = ("docs/agents/zen.md could not be parsed, so its base_branch was not used: "
                       "python .quests/validate.py shows why")
NOTICE_RESET = "watermark reset"
# The old name went in v0.3.0 (R2-10, `chore-0142`; v0.2.0 warned, `feat-0103`). Each notice
# says how many task files went unread, so nobody takes a short board for a complete one.
NOTICE_BOTH_TRACKERS = ("both .quests/ and .tasks/ are tracked: the board reads only .quests/, so "
                        "{count} under .tasks/ went unread; finish the move with git mv of what is "
                        "left in .tasks/ into .quests/")
NOTICE_OLD_TRACKER = ("{count} under .tasks/, the tracker's old name, went unread: v0.3.0 removed "
                      "the old name, so waiting on you and blocked are not known; move it with "
                      "git mv .tasks .quests")
# A tracked `.quests` link to `.tasks/`: `git mv .tasks .quests` cannot succeed while the link
# is there, so the advice names the link first, as the validator's does.
NOTICE_OLD_TRACKER_LINK = ("{count} under .tasks/, the tracker's old name, went unread through "
                           "the .quests link to it: v0.3.0 removed the old name, so waiting on "
                           "you and blocked are not known; remove the link with git rm .quests, "
                           "then move the directory with git mv .tasks .quests")
# Any other tracked `.quests` entry that is not a directory (a plain file, a submodule) is the
# same bare entry to `git ls-files` and blocks the move the same way, but is not a link
# (`chore-0148`), so only a mode 120000 entry gets the notice above.
NOTICE_OLD_TRACKER_NOT_DIR = ("{count} under .tasks/, the tracker's old name, went unread: a "
                              ".quests entry that is not a directory hides the tracker, and "
                              "v0.3.0 removed the old name, so waiting on you and blocked are "
                              "not known; remove the entry with git rm .quests, then move the "
                              "directory with git mv .tasks .quests")
SYMLINK_MODE = "120000"
PROVENANCE_NOT_READ = "not read: the task files are under .tasks/, the tracker's old name"
REASON_OPEN_QUESTION = "open question"
REASON_HUMAN_EYE = "needs a human eye"
LABEL_UNTRACKED = "untracked"


class SitrepError(Exception):
    """The board could not be produced, with a reason a person can act on."""


class FigureError(Exception):
    """One declared figure could not be read. The board reports it and carries on."""


# ---------------------------------------------------------------------------------------------
# Git
# ---------------------------------------------------------------------------------------------

def _git_env():
    env = dict(os.environ)
    # Without this, `git status` takes the index lock and rewrites its stat cache, which is a
    # change to the repository made by a tool that promises to make none.
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return env


def git(repo, *args):
    """Run git in `repo` and return its stdout, or raise SitrepError naming what failed."""
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=_git_env(),
        )
    except FileNotFoundError:
        raise SitrepError("git is not installed or is not on PATH") from None
    if proc.returncode != 0:
        detail = proc.stderr.strip() or f"exit {proc.returncode}"
        raise SitrepError(f"git {' '.join(args)} failed: {detail}")
    return proc.stdout


def git_quiet(repo, *args):
    """Like `git`, but None instead of an error, for facts that may legitimately be absent."""
    try:
        return git(repo, *args)
    except SitrepError:
        return None


def repository_facts(repo):
    """The repository's top-level path, its origin URL if any, and the revision at HEAD."""
    top = git(repo, "rev-parse", "--show-toplevel").strip()
    origin = (git_quiet(top, "remote", "get-url", "origin") or "").strip() or None
    revision = (git_quiet(top, "rev-parse", "HEAD") or "").strip() or None
    return {"path": top, "origin": origin}, revision


def held_at_head(top, rel):
    """True when the current revision holds `rel`, which is the spec's meaning of tracked."""
    return git_quiet(top, "cat-file", "-e", f"HEAD:{rel}") is not None


def is_commit(top, revision):
    return bool(revision) and git_quiet(top, "cat-file", "-e", f"{revision}^{{commit}}") is not None


# ---------------------------------------------------------------------------------------------
# Task files
# ---------------------------------------------------------------------------------------------

def parse_frontmatter(text):
    """Flat `key: value` fields and `- item` lists, by regex rather than a YAML parser.

    The same call `.quests/validate.py` makes: the fields a task file carries are scalars and one
    list, which this reads correctly in both the inline `[a, b]` and the block form.
    Returns (fields, body).
    """
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    fields, current = {}, None
    for line in match.group(1).splitlines():
        field = FIELD_RE.match(line)
        if field:
            current = field.group(1)
            fields[current] = field.group(2).strip()
            continue
        item = LIST_ITEM_RE.match(line)
        if item and current is not None:
            fields[current] = (fields[current] + " " + item.group(1)).strip()
    return fields, text[match.end():]


def waiting_reasons(body):
    """Why a task's body puts it on the person's queue, in the order the spec lists them.

    Positional: an open question counts as answered only when a decision heading follows it, so
    the task waits while its last open question has no decision heading anywhere below it.
    """
    reasons = []
    last_question = max((m.start() for m in OPEN_QUESTION_RE.finditer(body)), default=-1)
    last_decision = max((m.start() for m in DECISION_RE.finditer(body)), default=-1)
    if last_question >= 0 and last_decision < last_question:
        reasons.append(REASON_OPEN_QUESTION)
    if HUMAN_EYE_RE.search(body):
        reasons.append(REASON_HUMAN_EYE)
    return reasons


def parse_task(rel, text):
    """One task file as the board needs it: identity, priority, dependencies, and its reasons."""
    fields, body = parse_frontmatter(text)

    def scalar(name):
        return fields.get(name, "").strip().strip("'\"")

    path_match = TASK_PATH_RE.match(rel)
    task_id = scalar("id") or (path_match.group(1) if path_match else rel)
    return {
        "id": task_id,
        "title": scalar("title") or task_id,
        "priority": scalar("priority") or "",
        "depends_on": TASK_ID_RE.findall(fields.get("depends_on", "")),
        "file": rel,
        "closed": bool(DONE_PATH_RE.match(rel)),
        "reasons": waiting_reasons(body),
    }


def _files(count):
    return f"{count} file{'' if count == 1 else 's'}"


def load_tasks(top):
    """Every tracked task file under `.quests/`, parsed, plus any notice the reading raised."""
    tasks, notices, _ = read_tracker(top)
    return tasks, notices


def index_mode(top, rel):
    """The mode git's index records for the entry at exactly `rel`, or "" when it has none."""
    for entry in git(top, "ls-files", "-s", "-z", "--", rel).split("\0"):
        info, _, path = entry.partition("\t")
        if path == rel:
            return info.split(" ", 1)[0]
    return ""


def read_tracker(top):
    """(tasks, notices, known): the tracked task files and whether the board can count them.

    A repository with nothing tracked under `.quests/` and no task file under `.tasks/` has no
    quest tracking, which is a notice and not an error: the board still reports what git can
    tell it (S-010). `.tasks/`, the tracker's old name, is never read since v0.3.0 (S-041 as
    amended by `chore-0142`). With task files there and no task file under `.quests/`, the
    notice names the move and how many went unread, and `known` is False, so the board shows its
    task counts as not known rather than as a zero it never counted (S-042 as amended). That
    holds whatever else `.quests/` holds: an empty scaffold with only a README, or a tracked
    `.quests` link to `.tasks/`, which git lists as the one bare entry `.quests` and whose
    notice names removing the link first. A bare `.quests` entry that is not a link (a plain
    file, a submodule) gets a notice that names removing the entry first, without calling it a
    link (`chore-0148`). Beside task files under `.quests/`, a reworded notice counts what went
    unread (S-041). Only task-shaped files count, so a `.tasks` link to `.quests`, which git
    tracks as one entry, raises nothing.
    """
    listed = [p for p in git(top, "ls-files", "-z", "--", TRACKER_DIR).split("\0") if p]
    unread = [p for p in git(top, "ls-files", "-z", "--", OLD_TRACKER_DIR).split("\0")
              if OLD_TASK_PATH_RE.match(p)]
    if not any(TASK_PATH_RE.match(p) for p in listed):
        if unread:
            if TRACKER_DIR not in listed:
                notice = NOTICE_OLD_TRACKER
            elif index_mode(top, TRACKER_DIR) == SYMLINK_MODE:
                notice = NOTICE_OLD_TRACKER_LINK
            else:
                notice = NOTICE_OLD_TRACKER_NOT_DIR
            return [], [notice.format(count=_files(len(unread)))], False
        if not listed:
            return [], [NOTICE_NO_TASKS], True
        return [], [], True
    tasks, notices = [], []
    if unread:
        notices.append(NOTICE_BOTH_TRACKERS.format(count=_files(len(unread))))
    for rel in sorted(listed):
        if not TASK_PATH_RE.match(rel):
            continue
        path = Path(top) / rel
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            continue  # tracked but deleted in the working tree: not a task any more
        except (OSError, UnicodeDecodeError) as exc:
            notices.append(f"task file could not be read: {rel} ({exc.__class__.__name__})")
            continue
        tasks.append(parse_task(rel, text))
    return tasks, notices, True


def priority_rank(priority):
    """P1 before P2 and so on; a missing or unrecognised priority after every known one."""
    match = PRIORITY_RE.match(priority or "")
    return int(match.group(1)) if match else 10_000


def by_priority(entries):
    return sorted(entries, key=lambda e: (priority_rank(e["priority"]), e["id"]))


def task_entry(task, **extra):
    """A task as it appears on the board. Read out of a task file, so its tier is Green (S-014)."""
    entry = {
        "id": task["id"],
        "title": task["title"],
        "priority": task["priority"],
        "file": task["file"],
        "tier": "green",
        "provenance": task["file"],
    }
    entry.update(extra)
    return entry


def classify(tasks):
    """Split open tasks into waiting on the person, blocked, and planned.

    A closed task is never waiting, whatever its body says (S-005). A task can be both waiting and
    blocked, and then it is listed under both, because each list answers a different question.
    """
    done_ids = {t["id"] for t in tasks if t["closed"]}
    waiting, blocked, planned = [], [], []
    for task in tasks:
        if task["closed"]:
            continue
        unfinished = [d for d in task["depends_on"] if d not in done_ids]
        if task["reasons"]:
            waiting.append(task_entry(task, reason=", ".join(task["reasons"])))
        if unfinished:
            blocked.append(task_entry(task, waits_on=unfinished))
        if not task["reasons"] and not unfinished:
            planned.append(task_entry(task))
    return by_priority(waiting), by_priority(blocked), by_priority(planned)


# ---------------------------------------------------------------------------------------------
# In flight and changed, from git
# ---------------------------------------------------------------------------------------------

def worktree_entries(top):
    """Every worktree of this clone with uncommitted changes, its branch, and how many paths.

    A path counts as changed when `git status --porcelain` lists it, untracked files included,
    because a new file nobody has added yet is exactly the work the prototype missed. A worktree
    whose directory is gone is skipped rather than reported, since there is nothing to look at.
    """
    entries = []
    for block in git(top, "worktree", "list", "--porcelain").strip().split("\n\n"):
        fields = {}
        for line in block.splitlines():
            key, _, value = line.partition(" ")
            fields[key] = value
        path = fields.get("worktree")
        if not path or "bare" in fields or not Path(path).is_dir():
            continue
        status = git_quiet(path, "status", "--porcelain")
        changed = len([line for line in (status or "").splitlines() if line.strip()])
        if not changed:
            continue
        branch = fields.get("branch", "")
        branch = branch[len("refs/heads/"):] if branch.startswith("refs/heads/") else "(detached)"
        entries.append({
            "kind": "worktree", "name": path, "branch": branch, "changed_paths": changed,
            "tier": "purple", "provenance": "git",
        })
    return entries


def parse_zen_config(text):
    """The keys of the one `zen-config` block in `text`, or None when no reader may rely on it.

    The contract's block recognition and line grammar (`docs/spec/zen-config.md`, Proposed
    Surface), restated here because a skill cannot reach the repository's `validate.py`: exactly
    one closed block, every other fence skipped whole, every line `key: value` with a value, no key
    twice. Anything else is a file that does not parse, and its values are not used (its S-022).
    """
    blocks, current, fence = [], None, None
    for line in text.replace("\r\n", "\n").split("\n"):
        match = ZEN_FENCE_RE.match(line)
        if current is None:
            if match:
                info = match.group(2).strip()
                if match.group(1)[0] == "`" and "`" in info:
                    continue
                current, fence = ([] if info == "zen-config" else False), match.group(1)
            continue
        if (match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence)
                and not match.group(2).strip()):
            if current is not False:
                blocks.append(current)
            current, fence = None, None
            continue
        if current is not False:
            current.append(line)
    if current not in (None, False) or len(blocks) != 1:
        return None
    values = {}
    for line in blocks[0]:
        stripped = line.strip(" \t")
        if not stripped or stripped.startswith("#"):
            continue
        key, sep, value = stripped.partition(":")
        key, value = key.strip(" \t"), value.strip(" \t")
        if not sep or not key or not value or key in values:
            return None
        values[key] = value
    return values


def read_zen_config(top):
    """(values, notice): the `zen-config` keys of `docs/agents/zen.md`, or none and why.

    No file is no notice: a repository need not be configured for the kit. A file that is there
    but does not parse, or carries a `config_version` other than the one this reader knows, gives
    no values and one notice naming the check that shows why (zen-config S-022).
    """
    path = Path(top) / ZEN_CONFIG_FILE
    if not path.is_file():
        return {}, None
    try:
        values = parse_zen_config(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        values = None
    if values is None or values.get("config_version") != ZEN_CONFIG_VERSION:
        return {}, NOTICE_ZEN_UNPARSED
    return values, None


def _resolves(top, ref):
    return bool(git_quiet(top, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"))


def _integration(top, branch, source):
    """The `base branch` figure, with the tier its source earns (S-049).

    Read from a file: Blue when the current revision holds that file, White and labelled
    `untracked` when it does not. Discovered from git: Purple, like every entry read from git.
    """
    figure = {"name": "base branch", "value": branch, "tier": "purple", "provenance": "git"}
    if source == SOURCE_ARGUMENT:
        figure.update(tier="white", provenance=SOURCE_ARGUMENT)
    elif source:
        figure.update(tier="blue", provenance=source)
        if not held_at_head(top, source):
            figure["tier"], figure["label"] = "white", LABEL_UNTRACKED
    return figure


def choose_integration(top, declared=None, source=CONFIG_FILE):
    """(figure, notices): the branch finished work merges into, as a board figure, or None.

    The spec's order (S-039, S-043 to S-049): the branch `.sitrep.json` declares, else
    `zen-config`'s `base_branch`, else the default branch of remote `origin`, else `main`.

    A declared branch that does not resolve is reported and nothing after it is tried, because a
    board that quietly compares against the wrong branch reports the wrong work as in flight and
    nothing on it says so. A `base_branch` is different: sitrep reads one that names no branch as
    absent, as its row in `zen-config`'s Readers table says, so it is reported and discovery follows, and
    the figure's provenance then says `git`. It is looked for as `origin`'s copy first, the branch
    work has landed on once pushed, and then as a local branch, which is all a repository with no
    remote has. `none` is the contract's "this repository has no such thing".
    """
    if declared:
        if _resolves(top, declared):
            return _integration(top, declared, source), []
        return None, [f"base branch not found: {declared}"]
    values, notice = read_zen_config(top)
    notices = [notice] if notice else []
    base = values.get("base_branch")
    if base == "none":
        return None, notices + [NOTICE_BASE_NONE]
    if base:
        for ref, short in ((f"refs/remotes/origin/{base}", f"origin/{base}"),
                           (f"refs/heads/{base}", base)):
            if _resolves(top, ref):
                return _integration(top, short, ZEN_CONFIG_FILE), notices
        notices.append(f"base_branch not found: {base} ({ZEN_CONFIG_FILE})")
    origin_head = (git_quiet(top, "symbolic-ref", "--quiet", "--short",
                             "refs/remotes/origin/HEAD") or "").strip()
    if origin_head:
        return _integration(top, origin_head, None), notices
    if _resolves(top, "refs/heads/main"):
        return _integration(top, "main", None), notices
    return None, notices + [NOTICE_NO_INTEGRATION]


def resolve_integration(top, declared=None):
    """(branch, notice): choose_integration() as a branch name and its first notice, if any."""
    figure, notices = choose_integration(top, declared)
    return (figure["value"] if figure else None), (notices[0] if notices else None)


def branch_entries(top, integration):
    """Local branches holding commits the base branch does not, most recent first.

    Compared with the integration ref exactly as resolved, so when that is `origin/main`, a local
    `main` carrying unpushed commits is listed: work nobody else can see yet is in flight.
    """
    rows = []
    listing = git(top, "for-each-ref", "--format=%(refname:short)%09%(committerdate:unix)",
                  "refs/heads")
    for line in listing.splitlines():
        name, _, stamp = line.partition("\t")
        if not name or name == integration:
            continue
        count = (git_quiet(top, "rev-list", "--count", f"{integration}..{name}") or "0").strip()
        unmerged = int(count) if count.isdigit() else 0
        if unmerged:
            rows.append((int(stamp) if stamp.isdigit() else 0, name, unmerged))
    rows.sort(key=lambda row: (-row[0], row[1]))
    return [{"kind": "branch", "name": name, "unmerged_commits": unmerged,
             "tier": "purple", "provenance": "git"} for _, name, unmerged in rows]


def changes_since(top, base):
    """What changed between `base` and HEAD: how many commits, which tasks closed, which updated.

    `base` may be `EMPTY_TREE`, for a first look over a repository younger than the window, and then
    the whole history counts. A task is closed when its file arrives under `.quests/done/` in the
    range, and updated when its file changed in place under `.quests/` outside it. Only a
    destination under `.quests/` counts (`chore-0142`): `.tasks/`, the tracker's old name, is read
    only as the source of a rename, so a file planted under `.tasks/done/` closes nothing, and a
    file already done that only moved from `.tasks/done/` to `.quests/done/` is neither closed nor
    updated. Ids come from the file names, which the kit's validator keeps equal to each file's `id`.
    """
    if not base:
        return {"commits": 0, "closed": [], "updated": []}
    span = "HEAD" if base == EMPTY_TREE else f"{base}..HEAD"
    commits = (git(top, "rev-list", "--count", span) or "0").strip()
    closed, updated = set(), set()
    diff = git(top, "diff", "--name-status", "-M", base, "HEAD", "--", *TRACKER_DIRS)
    for line in diff.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        code, path = parts[0][:1], parts[-1]
        match = TASK_PATH_RE.match(path)
        if not match:
            continue  # includes every destination under `.tasks/`
        moved_done = code == "R" and bool(ANY_DONE_PATH_RE.match(parts[1]))
        if DONE_PATH_RE.match(path) and code in ("A", "R", "C") and not moved_done:
            closed.add(match.group(1))
        elif code == "M" and not DONE_PATH_RE.match(path):
            updated.add(match.group(1))
    return {"commits": int(commits) if commits.isdigit() else 0,
            "closed": sorted(closed), "updated": sorted(updated - closed)}


# ---------------------------------------------------------------------------------------------
# Figures and their tiers
# ---------------------------------------------------------------------------------------------

def tier_rank(tier):
    return TIERS.index(tier)


def lowest_tier(tiers, default):
    """The weakest tier among `tiers`, or `default` when there are none to compare."""
    known = [tier for tier in tiers if tier in TIERS]
    return min(known, key=tier_rank) if known else default


def count_figure(name, entries, default):
    """A count of board entries, carrying the lowest tier among what it counts (S-019).

    A count is only as good as the weakest thing in it: eight tasks read out of task files make a
    Green eight, however exactly they were counted. `default` is the tier of the source the list
    comes from, used when the list is empty and there is nothing to take the minimum over.
    """
    return {"name": name, "value": len(entries),
            "tier": lowest_tier([e.get("tier") for e in entries], default),
            "provenance": "count of board entries"}


def unknown_figure(name):
    """A count the board could not make: no value, tier White, and the reason as provenance.

    Used when the task files sit under `.tasks/`, which is not read (`chore-0142`). A Green zero
    there would say nothing waits on the person, which nobody counted.
    """
    return {"name": name, "value": None, "tier": "white", "provenance": PROVENANCE_NOT_READ}


def load_config(top):
    """The repository's `.sitrep.json`, or an empty configuration, plus any notice.

    Read from the working tree, so a person editing it sees the effect before committing it. The
    data files it points at are read at the current revision instead, because their tier depends on
    what the repository holds rather than on what one machine has edited.
    """
    path = Path(top) / CONFIG_FILE
    if not path.is_file():
        return {}, []
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        return {}, [f"configuration could not be read: {CONFIG_FILE} ({exc.__class__.__name__})"]
    if not isinstance(config, dict):
        return {}, [f"configuration could not be read: {CONFIG_FILE} is not an object"]
    return config, []


def select(data, path):
    """Follow a dotted path, with at most one `[field=value]` filter on an array.

    A filter compares a string field as it is and any other value in its JSON spelling, so
    `[released=true]` matches a JSON `true` rather than Python's `True`.
    """
    current, filtered = data, False
    for segment in (path or "").split("."):
        match = SEGMENT_RE.match(segment)
        if not match:
            raise FigureError(f"selection {path!r} is not a dotted path")
        key, field, value = match.groups()
        if key:
            if not isinstance(current, dict) or key not in current:
                raise FigureError(f"nothing at {key!r} in selection {path!r}")
            current = current[key]
        if field is not None:
            if filtered:
                raise FigureError(f"selection {path!r} has more than one filter")
            if not isinstance(current, list):
                raise FigureError(f"selection {path!r} filters something that is not an array")

            def keep(item):
                if not isinstance(item, dict) or field not in item:
                    return False
                found = item[field]
                return (found if isinstance(found, str) else json.dumps(found)) == value

            current, filtered = [item for item in current if keep(item)], True
    return current


def declared_figure(top, declaration):
    """One figure from `.sitrep.json`, with the tier its source earns (S-012, S-013, S-015)."""
    rel = str(declaration.get("file") or "").replace("\\", "/")
    kind = declaration.get("kind")
    if kind not in ("count", "value"):
        raise FigureError(f"kind must be count or value, not {kind!r}")
    if not rel:
        raise FigureError("no file is named")
    tracked = held_at_head(top, rel)
    if tracked:
        text = git(top, "show", f"HEAD:{rel}")
    else:
        try:
            text = (Path(top) / rel).read_text(encoding="utf-8")
        except FileNotFoundError:
            raise FigureError(f"{rel} does not exist") from None
        except (OSError, UnicodeDecodeError) as exc:
            raise FigureError(f"{rel} could not be read ({exc.__class__.__name__})") from None
    try:
        data = json.loads(text)
    except ValueError:
        raise FigureError(f"{rel} is not JSON") from None
    selected = select(data, declaration.get("select", ""))
    if kind == "count":
        if not isinstance(selected, (list, dict)):
            raise FigureError(f"selection {declaration.get('select')!r} is not something to count")
        value, tier = len(selected), "purple"
    else:
        if isinstance(selected, (list, dict)):
            raise FigureError(f"selection {declaration.get('select')!r} is not a single value")
        value, tier = selected, "blue"
    figure = {"name": declaration.get("name"), "value": value, "tier": tier, "provenance": rel}
    if not tracked:
        figure["tier"], figure["label"] = "white", LABEL_UNTRACKED
    return figure


def test_name_present(top, name):
    """True when a tracked test file at the current revision contains `name`."""
    found = git_quiet(top, "grep", "-F", "-l", "-e", name, "HEAD", "--", *TEST_FILE_GLOBS)
    return bool(found and found.strip())


def figures_from_config(top, config):
    """Every declared, pinned and hand-entered figure, plus a notice for each one that failed."""
    figures, notices = [], []
    for declaration in config.get("figures") or []:
        name = (declaration or {}).get("name") or "(unnamed)"
        try:
            figures.append(declared_figure(top, declaration or {}))
        except FigureError as exc:
            notices.append(f"figure {name} could not be read: {exc}")
    by_name = {figure["name"]: figure for figure in figures}
    for pin in config.get("pins") or []:
        figure, test = by_name.get((pin or {}).get("figure")), (pin or {}).get("test")
        if figure is None:
            notices.append(f"pin names no figure: {(pin or {}).get('figure')}")
            continue
        if figure["tier"] not in ("blue", "purple"):
            continue  # an untracked source stays White whatever pins it (S-015)
        if test and test_name_present(top, test):
            figure["tier"], figure["pinned_by"] = "gold", test
        else:
            notices.append(f"pinned test not found: {test} (figure {figure['name']})")
    for entry in config.get("manual") or []:
        entry = entry or {}
        figures.append({"name": entry.get("name"), "value": entry.get("value"), "tier": "white",
                        "provenance": entry.get("source") or "no source given"})
    return figures, notices


# ---------------------------------------------------------------------------------------------
# The person's watermark
# ---------------------------------------------------------------------------------------------

def _utc_now():
    return _dt.datetime.now(_dt.timezone.utc)


def _iso(moment, timespec="seconds"):
    return moment.astimezone(_dt.timezone.utc).isoformat(timespec=timespec).replace("+00:00", "Z")


def _parse_iso(text):
    """An aware UTC datetime from an ISO 8601 string, or None. A naive one is read as UTC."""
    try:
        moment = _dt.datetime.fromisoformat(str(text).replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=_dt.timezone.utc)


def state_root():
    """The person's own sitrep folder. Computed on each call, so it follows the home directory."""
    return Path.home() / ".claude" / "sitrep"


def state_path(top):
    """Where this person keeps the state for this repository, keyed by its git common directory.

    Every worktree of one clone shares a common directory, so they share one watermark, which is the
    spec's definition of a repository: one clone, including every worktree of it.
    """
    common = Path(git(top, "rev-parse", "--git-common-dir").strip())
    if not common.is_absolute():
        common = Path(top) / common
    identity = os.path.normcase(str(common.resolve()))
    return state_root() / f"{hashlib.sha256(identity.encode('utf-8')).hexdigest()[:16]}.json"


def load_state(top):
    """(path, state). Missing or unreadable state reads as none, never as an error."""
    path = state_path(top)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        raw = {}
    if not isinstance(raw, dict):
        raw = {}
    return path, {"watermark": raw.get("watermark") or None, "shown": list(raw.get("shown") or [])}


def save_state(path, state):
    """Write the person's state atomically, under their home directory and nowhere else."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2), encoding="utf-8")
    os.replace(temporary, path)


def record_shown(top, revision, session_id, transcript_path, now=None):
    """Remember that a sitrep describing `revision` was shown in a session, for a later board.

    Called by the session-start path, which `feat-0071` adds. Recording is all it does: nothing
    moves until a later board finds, in that session's transcript, a prompt the person typed.
    """
    path, state = load_state(top)
    state["shown"].append({
        "session_id": session_id, "transcript_path": transcript_path, "revision": revision,
        "shown_at": _iso(now or _utc_now(), "milliseconds"),
    })
    state["shown"] = state["shown"][-SHOWN_KEPT:]
    save_state(path, state)


def human_prompt_after(transcript_path, after):
    """True when a transcript holds a prompt marked as typed by a person, later than `after`.

    Only a main-thread `user` record whose `origin.kind` is `human` counts. `chore-0093` measured
    that every typed prompt carries that mark, that background completions arrive as
    `task-notification`, that sub-agent prompts sit in the side chain unmarked, and that a
    print-mode prompt is unmarked too. Anything without the mark counts as nobody (S-040), and a
    missing or unreadable transcript counts as no prompt at all. `after` is an aware datetime.
    """
    if not transcript_path:
        return False
    try:
        with open(transcript_path, "rb") as handle:
            for raw in handle:
                try:
                    record = json.loads(raw)
                except ValueError:
                    continue
                if not isinstance(record, dict) or record.get("type") != "user":
                    continue
                if record.get("isSidechain"):
                    continue
                origin = record.get("origin")
                if not isinstance(origin, dict) or origin.get("kind") != "human":
                    continue
                stamp = _parse_iso(record.get("timestamp"))
                if stamp is not None and stamp > after:
                    return True
    except OSError:
        return False
    return False


def advance_watermark(top):
    """Move the watermark to the newest shown sitrep the person has since replied after.

    The most recent qualifying sitrep wins, and every sitrep shown at or before it is forgotten,
    since none of them can move the watermark further. Returns the watermark, possibly unchanged.
    """
    path, state = load_state(top)
    current = state["watermark"]
    current_at = _parse_iso((current or {}).get("shown_at"))
    candidates = []
    for entry in state["shown"]:
        shown_at = _parse_iso(entry.get("shown_at"))
        if shown_at is not None and (current_at is None or shown_at > current_at):
            candidates.append((shown_at, entry))
    for shown_at, entry in sorted(candidates, key=lambda pair: pair[0], reverse=True):
        if human_prompt_after(entry.get("transcript_path"), shown_at):
            state["watermark"] = {"revision": entry.get("revision"), "shown_at": entry.get("shown_at")}
            state["shown"] = [s for s in state["shown"]
                              if (_parse_iso(s.get("shown_at")) or shown_at) > shown_at]
            save_state(path, state)
            return state["watermark"]
    return current


def first_look_base(top, now=None):
    """The newest commit older than the first-look window, or the empty tree when there is none.

    The cutoff is spelled in git's own date form with an explicit offset, so the window does not
    depend on how git reads a trailing `Z` or on the timezone of the machine running it.
    """
    cutoff = (now or _utc_now()) - _dt.timedelta(days=FIRST_LOOK_DAYS)
    stamp = cutoff.astimezone(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S +0000")
    older = (git_quiet(top, "rev-list", "-1", f"--before={stamp}", "HEAD") or "").strip()
    return older or EMPTY_TREE


def resolve_since(top, revision, since=None, now=None):
    """(base, kind, notices) for changed-since.

    An explicit `since` is used for this run only and touches no state (S-026). Otherwise the
    watermark is advanced from transcripts first, then used; with none it is a first look (S-021),
    and one naming a commit this repository no longer has resets to a first look (S-024).
    """
    if not revision:
        return None, KIND_FIRST_LOOK, []
    if since:
        resolved = (git_quiet(top, "rev-parse", "--verify", "--quiet", f"{since}^{{commit}}")
                    or "").strip()
        if resolved:
            return resolved, KIND_EXPLICIT, []
        return first_look_base(top, now), KIND_FIRST_LOOK, [f"since revision not found: {since}"]
    watermark = advance_watermark(top)
    if not watermark:
        return first_look_base(top, now), KIND_FIRST_LOOK, []
    if is_commit(top, watermark.get("revision")):
        return watermark["revision"], KIND_CAUGHT_UP, []
    return first_look_base(top, now), KIND_RESET, [NOTICE_RESET]


# ---------------------------------------------------------------------------------------------
# The board
# ---------------------------------------------------------------------------------------------

def build_board(repo=".", *, since=None, integration=None, now=None):
    """Everything the sitrep derives for one repository, as one dictionary.

    `since` is an explicit revision for changed-since, used for this run only; without it the
    person's watermark decides. `integration` overrides the `integration_branch` a `.sitrep.json`
    declares, and its figure is White with the provenance `argument`, since nothing tracked says it.
    """
    repository, revision = repository_facts(repo)
    top = repository["path"]
    config, notices = load_config(top)
    tasks, task_notices, tasks_known = read_tracker(top)
    notices += task_notices
    waiting, blocked, planned = classify(tasks)
    in_flight = worktree_entries(top)
    if integration:
        chosen, integration_notices = choose_integration(top, integration, SOURCE_ARGUMENT)
    else:
        chosen, integration_notices = choose_integration(top, config.get("integration_branch"))
    notices += integration_notices
    if chosen:
        in_flight += branch_entries(top, chosen["value"])
    declared, figure_notices = figures_from_config(top, config)
    notices += figure_notices
    base, kind, since_notices = resolve_since(top, revision, since, now)
    notices += since_notices
    if tasks_known:
        task_figures = [count_figure("waiting on you", waiting, "green"),
                        count_figure("blocked", blocked, "green")]
    else:
        task_figures = [unknown_figure("waiting on you"), unknown_figure("blocked")]
    figures = task_figures + [
        count_figure("in flight", in_flight, "purple"),
    ] + ([chosen] if chosen else []) + declared
    return {
        "schema_version": SCHEMA_VERSION,
        "repository": repository,
        "revision": revision,
        "generated": _iso(now or _utc_now()),
        "watermark": {"revision": None if base == EMPTY_TREE else base, "kind": kind},
        "waiting": waiting,
        "blocked": blocked,
        "planned": planned,
        "in_flight": in_flight,
        "changed": changes_since(top, base),
        "figures": figures,
        "notices": notices,
    }


def _describe(entry):
    if entry.get("kind") == "worktree":
        return f"worktree {entry['name']} [{entry['branch']}]  {entry['changed_paths']} changed paths"
    if entry.get("kind") == "branch":
        return f"branch {entry['name']}  {entry['unmerged_commits']} unmerged commits"
    detail = entry.get("reason") or ", ".join(entry.get("waits_on", []))
    return f"{entry['priority'] or '-'} {entry['id']}  {entry['title']}  ({detail})"


def main(argv=None):
    """Print the board plainly. `feat-0070` replaces this with the sitrep, the page and the document."""
    try:
        board = build_board(".")
    except SitrepError as exc:
        print(f"sitrep could not be produced: {exc}", file=sys.stderr)
        return 1
    unknown = {f["name"] for f in board["figures"] if f.get("provenance") == PROVENANCE_NOT_READ}
    for title, key in (("waiting on you", "waiting"), ("in flight", "in_flight"),
                       ("blocked", "blocked")):
        print(f"{title} ({'not known' if title in unknown else len(board[key])})")
        for entry in board[key]:
            print(f"  {_describe(entry)}")
    changed = board["changed"]
    print(f"changed since ({board['watermark']['kind']}): {changed['commits']} commits, "
          f"closed {changed['closed']}, updated {changed['updated']}")
    print("figures")
    for figure in board["figures"]:
        value = "not known" if figure["name"] in unknown else figure["value"]
        print(f"  {figure['name']}: {value}  [{TIER_NAMES[figure['tier']]}] "
              f"{figure['provenance']}")
    for notice in board["notices"]:
        print(f"notice: {notice}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
