#!/usr/bin/env python3
"""claim: take, show and release the orchestrator claim on a repository's `origin`.

    python claim.py [-C <path>] status
    python claim.py [-C <path>] claim --round <r> --integration-branch <b> [--session <s>] [--who <name>]
    python claim.py [-C <path>] release --commit <sha>

The behavioural contract is `docs/spec/orchestrate.md` in the Zen Agent Skills repository, built
by `feat-0127`. The orchestrator claim is the record that one orchestrating session holds a
repository for a round: `claim.json`, alone in an orphan commit, on the claim branch on `origin`.

Standard library only, calling only `git` (2.24 or later), so it runs wherever the skill is
installed. Three properties shape everything below.

**The remote decides, never a local copy.** A claim is written only by a plain push of a fresh
orphan commit, which the remote refuses when the branch already exists, so two sessions racing to
claim cannot both win. A release deletes only under a lease on the commit it names, a server-side
compare-and-swap, so it never removes a newer claim. Every read asks `origin` at that moment.

**Nothing waits for a person.** Every git call runs with prompts off, so an unreachable or
credential-guarded `origin` is an answer of "cannot tell" (exit 2), never a hang and never "no
orchestrator claim".

**Nothing leaks, nothing impersonates.** The claim commit carries a neutral identity and is never
signed; URLs are cleaned of userinfo before they are written or printed, and git's own text is
echoed only redacted and prefixed. A claim's values may hold no control or line-separator
character, so nothing a claim holds can pass itself off as a line of this script's output.
"""
import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

MIN_GIT = (2, 24)
ZEN_CONFIG_FILE = "docs/agents/zen.md"
ZEN_CONFIG_VERSION = "1"
ZEN_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
BRANCH_SUFFIX = "orchestrator-claim"
CLAIM_FILE = "claim.json"
CLAIM_VERSION = 1
MAX_CLAIM_BYTES = 16 * 1024
MAX_STRING = 256
NEUTRAL_NAME = "orchestrator claim"
NEUTRAL_EMAIL = "orchestrator-claim@invalid"
MESSAGE = "orchestrator claim"
STARTED_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")
STARTED_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
# The Claim file table, in its order: each key and the type its value must have.
CLAIM_KEYS = (
    ("claim_version", "an integer"),
    ("who", "a string"),
    ("session", "a string"),
    ("round", "a string"),
    ("integration_branch", "a string"),
    ("started", "a string"),
    ("remote", "a string"),
)
STRING_KEYS = tuple(key for key, kind in CLAIM_KEYS if kind == "a string")
# The labels a well-formed claim is shown with, in the spec's order.
LABELS = (("who", "who"), ("session", "session"), ("round", "round"),
          ("integration branch", "integration_branch"), ("started", "started"),
          ("remote", "remote"))

EXIT_OK, EXIT_HELD, EXIT_CANNOT = 0, 1, 2


class CannotTell(Exception):
    """Git could not answer; carries the lines that say why."""

    def __init__(self, detail):
        super().__init__("\n".join(detail))
        self.detail = detail


# ---------------------------------------------------------------- text safety


URL_AUTHORITY_RE = re.compile(r"([A-Za-z][A-Za-z0-9+.\-]*://)([^/?#\s]*)")


def redact(text):
    """Git's text with the userinfo of every URL that has a scheme replaced by `<redacted>`."""
    def replace(match):
        scheme, authority = match.groups()
        if "@" not in authority:
            return match.group(0)
        return scheme + "<redacted>@" + authority.rsplit("@", 1)[1]
    return URL_AUTHORITY_RE.sub(replace, text)


def clean_url(url):
    """The spec's cleaned URL: userinfo removed, then any query and fragment removed."""
    match = re.match(r"^([A-Za-z][A-Za-z0-9+.\-]*://)([^/?#]*)(.*)$", url, re.S)
    if match:
        scheme, authority, rest = match.groups()
        url = scheme + authority.rsplit("@", 1)[-1] + rest
    else:
        head, colon, tail = url.partition(":")
        if colon and "/" not in head and "@" in head:
            url = head.rsplit("@", 1)[1] + ":" + tail
    return re.split(r"[?#]", url, maxsplit=1)[0]


def unsafe_char(text):
    """True when `text` holds a character of a category beginning `C`, or of `Zl` or `Zp`."""
    for char in text:
        category = unicodedata.category(char)
        if category.startswith("C") or category in ("Zl", "Zp"):
            return True
    return False


def printable(text):
    """`text` with every unsafe character escaped, so it can never start a line of its own."""
    out = []
    for char in text:
        category = unicodedata.category(char)
        if category.startswith("C") or category in ("Zl", "Zp"):
            out.append("\\u%04x" % ord(char) if ord(char) < 0x10000 else "\\U%08x" % ord(char))
        else:
            out.append(char)
    return "".join(out)


def string_problem(value):
    """Why a string value breaks the string rule, or None."""
    if value == "":
        return "is empty"
    if len(value) > MAX_STRING:
        return f"is longer than {MAX_STRING} characters"
    if unsafe_char(value):
        return "holds a control or line-separator character"
    return None


def git_text(*streams):
    """Git's output, redacted, one `git:` line per line, with unsafe characters escaped."""
    out = []
    for stream in streams:
        for line in (stream or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
            if line.strip():
                out.append("git: " + printable(redact(line.replace("\t", " ")).rstrip()))
    return out


# ---------------------------------------------------------------- git


# Variables that would point git at some other repository than the one `-C` or the working
# directory names, which every command acts on.
REPOSITORY_ENV = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
                  "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE")


def find_git(env):
    """The git program on the path, or None. The path's own directories only, in order: never
    the working directory, which on Windows a plain lookup would search first."""
    names = ["git"]
    if os.name == "nt":
        exts = [e for e in env.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(";") if e]
        names = ["git" + ext.lower() for ext in exts]
    for folder in env.get("PATH", "").split(os.pathsep):
        if not folder or not os.path.isabs(folder):
            continue
        for name in names:
            candidate = os.path.join(folder, name)
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate
    return None


class Git:
    """Runs git in one repository with prompts off and signing off."""

    def __init__(self, cwd, program):
        self.cwd = cwd
        self.program = program
        self.env = {k: v for k, v in os.environ.items() if k not in REPOSITORY_ENV}
        self.env["GIT_TERMINAL_PROMPT"] = "0"
        self.env["GCM_INTERACTIVE"] = "never"

    def default_ssh(self):
        """Batch-mode ssh, unless the person has chosen an ssh command of their own."""
        if "GIT_SSH_COMMAND" in self.env or "GIT_SSH" in self.env:
            return
        proc = self.run("config", "--get", "core.sshCommand")
        if proc.returncode == 0 and proc.stdout.strip():
            return
        self.env["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes"

    def run(self, *args, input=None, env=None):
        full_env = dict(self.env)
        if env:
            full_env.update(env)
        try:
            proc = subprocess.run(
                [self.program, "-c", "commit.gpgsign=false", "-c", "gc.auto=0",
                 "-c", "maintenance.auto=false", *args],
                cwd=self.cwd, env=full_env, input=input, capture_output=True,
                stdin=None if input is not None else subprocess.DEVNULL)
        except OSError as exc:
            raise CannotTell([f"reason: git could not be run ({printable(str(exc))})"])
        return Result(proc)

    def check(self, *args, input=None, env=None):
        result = self.run(*args, input=input, env=env)
        if result.returncode != 0:
            raise CannotTell(git_text(result.stdout, result.stderr))
        return result


class Result:
    def __init__(self, proc):
        self.returncode = proc.returncode
        self.raw = proc.stdout
        self.stdout = proc.stdout.decode("utf-8", "replace")
        self.stderr = proc.stderr.decode("utf-8", "replace")


def check_git_version(cwd):
    """The git program to run, once it reports 2.24 or later (S-018)."""
    program = find_git(os.environ)
    if program is None:
        raise CannotTell(["reason: git was not found on the path; git 2.24 or later is needed"])
    try:
        proc = subprocess.run([program, "--version"], cwd=cwd, capture_output=True,
                              stdin=subprocess.DEVNULL)
    except OSError as exc:
        raise CannotTell([f"reason: git could not be run ({printable(str(exc))}); "
                          f"git 2.24 or later is needed"])
    text = proc.stdout.decode("utf-8", "replace").strip()
    match = re.search(r"(\d+)\.(\d+)(?:\.\d+)*", text)
    if proc.returncode != 0 or not match:
        raise CannotTell(["reason: git did not report its version; git 2.24 or later is needed"])
    if (int(match.group(1)), int(match.group(2))) < MIN_GIT:
        raise CannotTell([f"reason: git {match.group(0)} found; git 2.24 or later is needed"])
    return program


# ---------------------------------------------------------------- the claim branch


def parse_zen_config(text):
    """The keys of the one `zen-config` block in `text`, or None when it does not parse.

    The `zen-config` contract's block recognition and line grammar, restated because an
    installed skill cannot reach a repository's `validate.py`: exactly one closed block, every
    other fence skipped whole, every line `key: value` with a value, no key twice.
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


def claim_branch(top):
    """(branch, source): the claim branch's name and the source that named it."""
    path = Path(top) / ZEN_CONFIG_FILE
    if not path.is_file():
        return BRANCH_SUFFIX, f"{ZEN_CONFIG_FILE} missing"
    try:
        values = parse_zen_config(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        values = None
    if values is None:
        return BRANCH_SUFFIX, f"the zen-config block in {ZEN_CONFIG_FILE} does not parse"
    if values.get("config_version") != ZEN_CONFIG_VERSION:
        return BRANCH_SUFFIX, (f"the zen-config block in {ZEN_CONFIG_FILE} names a "
                               f"config_version this reader does not know (it knows 1)")
    prefix = values.get("integration_prefix")
    if prefix is None:
        return BRANCH_SUFFIX, "integration_prefix absent"
    if prefix == "none":
        return BRANCH_SUFFIX, f"integration_prefix is none in {ZEN_CONFIG_FILE}"
    return prefix + BRANCH_SUFFIX, f"integration_prefix in {ZEN_CONFIG_FILE}"


def branch_problem(git, branch):
    """Why `branch` cannot name the claim branch, or None (S-031). Never falls back: two
    readings of one repository would then use two branches."""
    if branch.startswith("-"):
        return "the name begins with -"
    if git.run("check-ref-format", f"refs/heads/{branch}").returncode != 0:
        return f"git check-ref-format refuses refs/heads/{printable(branch)}"
    return None


# ---------------------------------------------------------------- output


def quote_posix(text):
    return "'" + text.replace("'", "'\\''") + "'"


# PowerShell reads each of these as a single quote, and a doubled one as the literal character.
POWERSHELL_QUOTES = ("'", "‘", "’", "‚", "‛")


def quote_powershell(text):
    for char in POWERSHELL_QUOTES:
        text = text.replace(char, char * 2)
    return "'" + text + "'"


def release_commands(interpreter, script, top, commit):
    """The two release command lines, every path single-quoted for its shell (S-032)."""
    tail = f"release --commit {commit}"
    posix = f"{quote_posix(interpreter)} {quote_posix(script)} -C {quote_posix(top)} {tail}"
    pwsh = (f"& {quote_powershell(interpreter)} {quote_powershell(script)} "
            f"-C {quote_powershell(top)} {tail}")
    return [f"release: {posix}", f"release (PowerShell): {pwsh}"]


def git_release_lines(ctx, commit):
    """The plain leased git deletion for this checkout's `origin`, for each shell (S-030)."""
    out = []
    for label, quote in (("release with git", quote_posix),
                         ("release with git (PowerShell)", quote_powershell)):
        out.append(f"{label}: git -C {quote(ctx.top)} push "
                   f"--force-with-lease={quote(f'{ctx.ref}:{commit}')} origin "
                   f"{quote(':' + ctx.ref)}")
    return out


def format_age(seconds):
    """Whole minutes, as days, hours and minutes with every zero unit left out; `0m` alone when
    the span is under a minute or negative."""
    minutes = int(seconds // 60) if seconds > 0 else 0
    if minutes <= 0:
        return "0m"
    days, rest = divmod(minutes, 24 * 60)
    hours, mins = divmod(rest, 60)
    parts = [f"{n}{unit}" for n, unit in ((days, "d"), (hours, "h"), (mins, "m")) if n]
    return " ".join(parts)


class Context:
    """What every command knows once it has found the repository and its claim branch."""

    def __init__(self, git, top, branch, source, origin):
        self.git = git
        self.top = top
        self.branch = branch
        self.source = source
        self.origin = origin

    @property
    def ref(self):
        return f"refs/heads/{self.branch}"

    def branch_line(self):
        return f"branch: {printable(self.branch)} ({self.source})"

    def release_lines(self, commit):
        return release_commands(os.path.abspath(sys.executable),
                                os.path.abspath(__file__), self.top, commit)


def claim_lines(ctx, commit, claim):
    started = datetime.strptime(claim["started"], STARTED_FORMAT).replace(tzinfo=timezone.utc)
    age = format_age((datetime.now(timezone.utc) - started).total_seconds())
    out = []
    for label, key in LABELS:
        value = clean_url(claim[key]) if key == "remote" else claim[key]
        out.append(f"{label}: {value}")
    out.append(f"commit: {commit}")
    out.append(f"age: {age}")
    out.extend(ctx.release_lines(commit))
    return out


def emit(lines):
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


# ---------------------------------------------------------------- reading origin


def read_origin(git):
    """`origin`'s configured URL, once every read and every push go to the same repository.

    Every read asks the fetch URL; `git push origin` sends to the push URLs, `pushurl` or
    `pushInsteadOf` when set. When one of those does not match the fetch URL, a read cannot see
    what a push writes, so the answer is "cannot tell" (S-034), never "no orchestrator claim".
    """
    if "origin" not in git.check("remote").stdout.split():
        raise CannotTell(["reason: no origin remote"])
    configured = git.run("config", "--get", "remote.origin.url")
    if configured.returncode != 0 or not configured.stdout.strip():
        raise CannotTell(["reason: origin has no url"])
    fetch_url = git.check("remote", "get-url", "--end-of-options", "origin").stdout.strip()
    pushes = git.check("remote", "get-url", "--push", "--all", "--end-of-options",
                       "origin").stdout.splitlines()
    for push_url in (url.strip() for url in pushes):
        if push_url and not urls_match(push_url, fetch_url):
            raise CannotTell([
                "reason: origin pushes to another repository than it reads from, so a read "
                "cannot see what a push writes",
                f"fetch URL: {printable(clean_url(fetch_url))}",
                f"push URL: {printable(clean_url(push_url))}"])
    return configured.stdout.strip()


def read_tip(ctx):
    """The claim branch's commit on `origin`, or None when there is no claim branch."""
    result = ctx.git.check("ls-remote", "--end-of-options", "origin", ctx.ref)
    for line in result.stdout.splitlines():
        sha, _tab, name = line.partition("\t")
        if name.strip() == ctx.ref:
            return sha.strip()
    return None


class Claim:
    """What `origin` holds: no branch (commit None), or a commit with its claim or its problem."""

    def __init__(self, commit=None, data=None, problem=None):
        self.commit = commit
        self.data = data
        self.problem = problem

    @property
    def exists(self):
        return self.commit is not None


def read_claim(ctx):
    """Read the claim branch on `origin` now, never from a local remote-tracking ref."""
    tip = read_tip(ctx)
    if tip is None:
        return Claim()
    fetched = ctx.git.run("fetch", "--quiet", "--no-tags", "--no-recurse-submodules",
                          "--refmap=", "--end-of-options", "origin", ctx.ref)
    if fetched.returncode != 0:
        if read_tip(ctx) is None:
            return Claim()
        raise CannotTell(git_text(fetched.stdout, fetched.stderr))
    commit = ctx.git.check("rev-parse", "--verify", "FETCH_HEAD^{commit}").stdout.strip()
    return inspect(ctx, commit)


def _reject_constant(name):
    raise ValueError(f"not JSON: {name}")


def inspect(ctx, commit):
    """The claim at `commit`, checked against the Claim file rules in the spec's order (S-019)."""
    header = ctx.git.check("cat-file", "commit", commit).raw.split(b"\n\n", 1)[0]
    if any(line.startswith(b"parent ") for line in header.split(b"\n")):
        return Claim(commit, problem="the tip commit has a parent")
    entries = []
    listing = ctx.git.check("ls-tree", "-z", "--full-tree", commit).raw
    for record in listing.split(b"\0"):
        if not record:
            continue
        meta, _tab, name = record.partition(b"\t")
        mode, kind, sha = meta.decode("ascii", "replace").split(" ")
        entries.append((mode, kind, sha, name))
    found = [entry for entry in entries if entry[3] == CLAIM_FILE.encode()]
    if not found:
        return Claim(commit, problem=f"the tree has no {CLAIM_FILE}")
    mode, kind, sha, _name = found[0]
    if kind != "blob" or mode not in ("100644", "100755"):
        return Claim(commit, problem=f"{CLAIM_FILE} is not a regular file (git mode {mode})")
    if len(entries) > 1:
        return Claim(commit, problem=f"the tree holds an entry other than {CLAIM_FILE}")
    size = int(ctx.git.check("cat-file", "-s", sha).stdout.strip())
    if size > MAX_CLAIM_BYTES:
        return Claim(commit, problem=f"{CLAIM_FILE} is larger than 16 KiB")
    raw = ctx.git.check("cat-file", "blob", sha).raw
    try:
        data = json.loads(raw.decode("utf-8"), parse_constant=_reject_constant)
    except (UnicodeDecodeError, ValueError, RecursionError):
        data = None
    if not isinstance(data, dict):
        return Claim(commit, problem=f"{CLAIM_FILE} is not UTF-8 text holding one JSON object")
    problem = claim_problem(data)
    return Claim(commit, data=None if problem else data, problem=problem)


def claim_problem(data):
    """The first Claim file rule a parsed `claim.json` object breaks, or None."""
    for key, _kind in CLAIM_KEYS:
        if key not in data:
            return f"{CLAIM_FILE} lacks the key {key}"
    for key, kind in CLAIM_KEYS:
        value = data[key]
        if kind == "an integer":
            wrong = isinstance(value, bool) or not isinstance(value, int)
        else:
            wrong = not isinstance(value, str)
        if wrong:
            return f"{key} is not {kind}"
    for key in STRING_KEYS:
        why = string_problem(data[key])
        if why:
            return f"{key} {why}"
    if data["claim_version"] != CLAIM_VERSION:
        return f"claim_version is not {CLAIM_VERSION}"
    if not started_ok(data["started"]):
        return "started is not in the YYYY-MM-DDTHH:MM:SSZ form"
    return None


def started_ok(text):
    if not STARTED_RE.match(text):
        return False
    try:
        datetime.strptime(text, STARTED_FORMAT)
    except ValueError:
        return False
    return True


# ---------------------------------------------------------------- commands


def new_claim(ctx, values):
    """Write the claim commit locally, an orphan by the neutral identity, never signed; returns
    its sha. Its dates are written in UTC, so the commit does not carry the person's offset."""
    body = {"claim_version": CLAIM_VERSION}
    for key in STRING_KEYS:
        body[key] = values[key]
    data = (json.dumps(body, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    blob = ctx.git.check("hash-object", "-w", "--no-filters", "--stdin", input=data).stdout.strip()
    row = f"100644 blob {blob}\t{CLAIM_FILE}\n".encode()
    tree = ctx.git.check("mktree", input=row).stdout.strip()
    started = datetime.strptime(values["started"], STARTED_FORMAT).replace(tzinfo=timezone.utc)
    when = f"{int(started.timestamp())} +0000"
    identity = {"GIT_AUTHOR_NAME": NEUTRAL_NAME, "GIT_AUTHOR_EMAIL": NEUTRAL_EMAIL,
                "GIT_COMMITTER_NAME": NEUTRAL_NAME, "GIT_COMMITTER_EMAIL": NEUTRAL_EMAIL,
                "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    return ctx.git.check("commit-tree", "--no-gpg-sign", "-m", MESSAGE, tree,
                         env=identity).stdout.strip()


def urls_match(first, second):
    """Two URLs match when, once cleaned, they are equal after removing one trailing `/` and
    then one trailing `.git`."""
    def norm(url):
        url = clean_url(url)
        if url.endswith("/"):
            url = url[:-1]
        if url.endswith(".git"):
            url = url[:-4]
        return url
    return norm(first) == norm(second)


def remote_warning(ctx, claim):
    """The `warning:` line for a well-formed claim taken through another remote, or None."""
    if claim.problem is not None or urls_match(claim.data["remote"], ctx.origin):
        return None
    return (f"warning: this orchestrator claim was taken through {clean_url(claim.data['remote'])}, "
            f"but this checkout's origin is {printable(clean_url(ctx.origin))}")


def show(ctx, first, claim, warn=True):
    """The lines that show a claim: well-formed, or malformed with its problem."""
    if claim.problem is not None:
        body = [f"commit: {claim.commit}", f"problem: {claim.problem}"]
        body += ctx.release_lines(claim.commit)
    else:
        body = claim_lines(ctx, claim.commit, claim.data)
        warning = remote_warning(ctx, claim) if warn else None
        if warning:
            body.append(warning)
    return [first] + body + [ctx.branch_line()]


def show_found(ctx, found, session):
    """Exit status and lines for an existing claim met by `claim` (S-003, S-005, S-020)."""
    if found.problem is not None:
        return EXIT_CANNOT, show(ctx, "malformed orchestrator claim", found)
    if found.data["session"] == session:
        return EXIT_OK, show(ctx, "resumed", found)
    return EXIT_HELD, show(ctx, "refused", found)


def values_problem(args, values):
    """Why `claim` cannot write these values, naming the value at fault, or None (S-021)."""
    sources = {"who": "--who" if args.who is not None else "git's user.name",
               "session": "--session", "round": "--round",
               "integration_branch": "--integration-branch"}
    for key in ("who", "session", "round", "integration_branch"):
        if values[key] is None:
            if key == "who":
                return "no --who was given and git's user.name is not set"
            return f"{sources[key]} is missing"
        why = string_problem(values[key])
        if why:
            return f"{sources[key]} {why}"
    why = string_problem(values["remote"])
    if why:
        return f"remote, this checkout's cleaned origin URL, {why}"
    return None


# Git's words for a push refused because the branch was already there when it arrived.
EXISTED_RE = re.compile(r"\[rejected\]|fetch first|non-fast-forward|already exists|"
                        r"failed to update ref|cannot lock ref|failed to lock|stale info")


def cmd_claim(ctx, args):
    session = args.session if args.session is not None else secrets.token_hex(16)
    found = read_claim(ctx)
    if found.exists:
        code, out = show_found(ctx, found, session)
        emit(out)
        return code
    values = {
        "who": args.who,
        "session": session,
        "round": args.round,
        "integration_branch": args.integration_branch,
        "started": datetime.now(timezone.utc).strftime(STARTED_FORMAT),
        "remote": clean_url(ctx.origin),
    }
    if values["who"] is None:
        name = ctx.git.run("config", "--get", "user.name").stdout.strip("\r\n")
        values["who"] = name or None
    problem = values_problem(args, values)
    if problem:
        emit(["could not claim", f"reason: {problem}", ctx.branch_line()])
        return EXIT_CANNOT
    commit = new_claim(ctx, values)
    pushed = ctx.git.run("push", "--porcelain", "--no-signed", "--end-of-options", "origin",
                         f"{commit}:{ctx.ref}")
    if pushed.returncode == 0:
        emit(show(ctx, "claimed", Claim(commit, data=dict(values, claim_version=CLAIM_VERSION))))
        return EXIT_OK
    found = read_claim(ctx)
    if found.exists:
        if found.commit == commit:
            emit(show(ctx, "claimed", found))
            return EXIT_OK
        code, out = show_found(ctx, found, session)
        emit(out)
        return code
    said = git_text(pushed.stdout, pushed.stderr)
    if EXISTED_RE.search(pushed.stdout + pushed.stderr):
        advice = ("advice: an orchestrator claim was there when the push arrived and is gone "
                  "now; claim may be run again")
    else:
        advice = ("advice: a retry helps only when git's text shows a transient refusal; a "
                  "protection rule or a missing permission refuses again, so ask the person")
    emit(["could not claim", "reason: the push was refused, and no orchestrator claim "
          "stands behind the refusal"] + said + [advice, ctx.branch_line()])
    return EXIT_CANNOT


def cmd_status(ctx, args):
    found = read_claim(ctx)
    if not found.exists:
        emit(["no orchestrator claim", ctx.branch_line()])
        return EXIT_OK
    if found.problem is not None:
        emit(show(ctx, "malformed orchestrator claim", found))
        return EXIT_CANNOT
    emit(show(ctx, "held", found))
    return EXIT_HELD


def cmd_release(ctx, args):
    named = args.commit.strip().lower()
    found = read_claim(ctx)
    if not found.exists:
        emit(["no orchestrator claim; nothing released", ctx.branch_line()])
        return EXIT_OK
    if found.commit != named:
        emit(show(ctx, "refused", found, warn=False))
        return EXIT_HELD
    if found.problem is None and not urls_match(found.data["remote"], ctx.origin):
        emit(["refused",
              f"reason: this orchestrator claim was taken through "
              f"{clean_url(found.data['remote'])}, but this checkout's origin is "
              f"{printable(clean_url(ctx.origin))}; release it from a checkout of that "
              f"repository, or check which repository the git deletion below acts on",
              f"commit: {found.commit}"]
             + git_release_lines(ctx, found.commit) + [ctx.branch_line()])
        return EXIT_HELD
    deleted = ctx.git.run("push", "--porcelain", "--no-signed",
                          f"--force-with-lease={ctx.ref}:{found.commit}",
                          "--end-of-options", "origin", f":{ctx.ref}")
    if deleted.returncode == 0:
        emit(["released", f"commit: {found.commit}", ctx.branch_line()])
        return EXIT_OK
    after = read_claim(ctx)
    if not after.exists:
        emit(["no orchestrator claim; nothing released", ctx.branch_line()])
        return EXIT_OK
    if after.commit != found.commit:
        emit(show(ctx, "refused", after, warn=False))
        return EXIT_HELD
    emit(["could not release"] + git_text(deleted.stdout, deleted.stderr)
         + ctx.release_lines(found.commit) + [ctx.branch_line()])
    return EXIT_CANNOT


# ---------------------------------------------------------------- entry point


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="claim.py", description=__doc__.split("\n")[0])
    parser.add_argument("-C", dest="path", default=None,
                        help="act on the repository containing this path")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="show whether an orchestrator claim is held")
    claim = sub.add_parser("claim", help="take the orchestrator claim")
    claim.add_argument("--round")
    claim.add_argument("--integration-branch", dest="integration_branch")
    claim.add_argument("--session")
    claim.add_argument("--who")
    release = sub.add_parser("release", help="release the orchestrator claim at one commit")
    release.add_argument("--commit", required=True)
    return parser.parse_args(argv)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args = parse_args(sys.argv[1:] if argv is None else argv)
    cwd = os.path.abspath(args.path) if args.path else os.getcwd()
    branch_line = None
    try:
        program = check_git_version(cwd)
        top = Git(cwd, program).check("rev-parse", "--show-toplevel").stdout.rstrip("\r\n")
        top = str(Path(top))
        git = Git(top, program)
        git.default_ssh()
        branch, source = claim_branch(top)
        unusable = branch_problem(git, branch)
        if unusable:
            emit(["cannot use branch", f"branch: {printable(branch)} ({source})",
                  f"reason: {unusable}"])
            return EXIT_CANNOT
        branch_line = Context(git, top, branch, source, None).branch_line()
        origin = read_origin(git)
        ctx = Context(git, top, branch, source, origin)
        command = {"status": cmd_status, "claim": cmd_claim, "release": cmd_release}[args.command]
        return command(ctx, args)
    except CannotTell as exc:
        emit(["cannot tell whether an orchestrator claim is held"] + exc.detail
             + ([branch_line] if branch_line else []))
        return EXIT_CANNOT


if __name__ == "__main__":
    sys.exit(main())
