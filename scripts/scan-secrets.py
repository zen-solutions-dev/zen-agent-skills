#!/usr/bin/env python3
"""Scan the repository's files for credentials that must never be committed.

    python scripts/scan-secrets.py

Runs as the `secret scan` gate in `run-checks.py`, on every change, documentation-only
ones included: a pasted token in a README is the commonest way a secret reaches a public
repository, so this is the one gate the docs-only scope keeps beside the documentation
checks (`chore-0098`, from `retro` proposal `R-008`).

What it reads: every file git tracks or would add (`git ls-files --cached --others
--exclude-standard`), skipping binaries and files over 1 MB. Outside a git checkout it walks
the tree instead, skipping `.git/` and the usual generated directories.

What it looks for: credential shapes with a fixed, published prefix, so a match is very
unlikely to be anything else (private-key headers, cloud and platform tokens). It does not
guess at high-entropy strings: that finds real secrets and a great many false ones, and a
gate that cries wolf gets switched off. The bound is stated in every report.

A finding names the file, the line and the kind of credential, never the matched text, so
the report cannot itself leak what it found. A line that must carry a credential-shaped
example says `secret-scan: allow` on the same line.

When the private term list described below is configured, a finding's path and the text
of a `could not run` message are printed with every term masked, as that mode does
(`bug-0134`); the list is read only when there is something to print. One message is not
masked: `could not run: unknown arguments ...`, which echoes only the caller's own command
line. With a list configured but unreadable, each finding keeps its line and kind and its
path is withheld, and a `could not run` message keeps its exception's name and its text
is withheld, with the reason stated; the exit code is unchanged.

The second mode: private terms
------------------------------
    python scripts/scan-secrets.py --private-terms

Runs as the `private terms` gate (`chore-0123`, from `retro` proposal `R-304`). Private
repository names and account details reached a public branch three times in one round while
a written rule forbade them; the shapes above cannot see a name. This mode reads a term list
from a file that is never committed: the path in `ZEN_PRIVATE_TERMS`, else
`~/.config/zen/private-terms`. One literal per line; blank lines are skipped and surrounding
whitespace is dropped. A term matches whatever its case. It reads the same files as the
credential scan, which includes untracked files git would add, so a new file is checked
before the commit that would publish it.

It scans each file's repository-relative path as well as its contents, the path of a skipped
binary or oversized file included. A finding names the file, the line, and the term's line
number in the list, never the term, the matching line, or the list's path (a home directory
names its owner). A path that holds a term is shown with each occurrence of every term, in
any case, replaced by `***`, as is the text of a `could not run` message, since either would
echo the term; the owner, who knows the terms, can still find the file. The list may be
saved with a byte order mark. With no list, or a list holding no terms, it says
`not checked: ...` and passes, so adopters and CI are unaffected. A `ZEN_PRIVATE_TERMS`
naming a file that does not exist could not run (exit 2): a person who set it meant a list
to be read. There is no allow marker here: a private term has no legitimate place in a
tracked file.

Exit codes: 0 nothing found, 1 at least one finding, 2 the scan could not run.

Standard library only.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 1_000_000
ALLOW_MARKER = "secret-scan: allow"
PRIVATE_TERMS_FLAG = "--private-terms"
PRIVATE_TERMS_ENV = "ZEN_PRIVATE_TERMS"
DEFAULT_TERMS = (".config", "zen", "private-terms")
TERM_MASK = "***"
SKIP_DIRS = {".git", "__pycache__", ".tmp", "node_modules", ".venv", "venv", ".checks"}

# Each pattern is a credential with a fixed, documented prefix. Built from parts so this
# file does not contain a match for its own patterns.
PATTERNS = [
    ("private key", re.compile("-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?"
                               "PRIVATE" + " KEY-----")),
    ("AWS access key id", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{60,}\b")),
    ("Anthropic API key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("OpenAI API key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9]{40,}\b")),
    ("Slack token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Stripe live key", re.compile(r"\b[rs]k_live_[0-9A-Za-z]{24,}\b")),
]


def candidate_files(root=REPO_ROOT, runner=None):
    """Repository-relative paths to scan: git's view when available, else a tree walk."""
    runner = subprocess.run if runner is None else runner
    try:
        done = runner(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                      cwd=str(root), capture_output=True)
    except OSError:
        done = None
    if done is not None and done.returncode == 0:
        return sorted({p for p in done.stdout.decode("utf-8", "surrogateescape").split("\0")
                       if p})
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            found.append(str(Path(dirpath, name).relative_to(root)).replace("\\", "/"))
    return sorted(found)


def scan_text(text):
    """`[(line_number, kind)]` for every credential-shaped match outside an allowed line."""
    findings = []
    for number, line in enumerate(text.splitlines(), start=1):
        if ALLOW_MARKER in line:
            continue
        for kind, pattern in PATTERNS:
            if pattern.search(line):
                findings.append((number, kind))
    return findings


def _texts(root, runner):
    """`(texts, stats)`: an iterator of `(rel, text)` over every candidate text file, and
    a dict whose `skipped` counts the binary, oversized or unreadable ones once the
    iterator is spent, and whose `skipped_paths` names them, since a skipped file's path
    can still hold a private term. One reader for both modes, so they skip the same files."""
    stats = {"skipped": 0, "skipped_paths": []}

    def generate():
        for rel in candidate_files(root, runner):
            path = Path(root, rel)
            try:
                if not path.is_file() or path.stat().st_size > MAX_BYTES:
                    stats["skipped"] += 1
                    stats["skipped_paths"].append(rel)
                    continue
                data = path.read_bytes()
            except OSError:
                stats["skipped"] += 1
                stats["skipped_paths"].append(rel)
                continue
            if b"\0" in data:
                stats["skipped"] += 1
                stats["skipped_paths"].append(rel)
                continue
            yield rel, data.decode("utf-8", "replace")
    return generate(), stats


def scan(root=REPO_ROOT, runner=None):
    """`(findings, scanned, skipped)` where findings is `[(path, line, kind)]`."""
    findings, scanned = [], 0
    texts, stats = _texts(root, runner)
    for rel, text in texts:
        scanned += 1
        findings.extend((rel, line, kind) for line, kind in scan_text(text))
    return findings, scanned, stats["skipped"]


class CannotRun(Exception):
    """The private-terms check could not answer (exit 2)."""


def term_list(env, home):
    """`(terms, source)`: terms is `[(list_line, term)]`, or None when no list exists.

    `source` names where the list came from without naming the path, since a home
    directory carries its owner's name and this text lands in reports.
    """
    named = (env.get(PRIVATE_TERMS_ENV) or "").strip()
    if named:
        path, source = Path(named).expanduser(), PRIVATE_TERMS_ENV
        if not path.is_file():
            raise CannotRun(f"{PRIVATE_TERMS_ENV} names a file that does not exist")
    else:
        path, source = Path(home, *DEFAULT_TERMS), "~/" + "/".join(DEFAULT_TERMS)
        if not path.is_file():
            return None, source
    try:
        # utf-8-sig: a list saved with a byte order mark keeps its first term.
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise CannotRun(f"the term list from {source} could not be read "
                        f"({type(exc).__name__})") from None
    terms = [(number, line.strip()) for number, line in enumerate(text.splitlines(), 1)
             if line.strip()]
    return terms, source


def mask_terms(text, terms):
    """`text` with every occurrence of every term replaced by `TERM_MASK`.

    Matches as the scan does, on casefolded text, so a term in any case is masked. Each
    character is mapped to the span its casefold occupies, so a fold that changes length
    (such as a sharp s to "ss") still masks the right characters; a character only partly
    covered by a match is masked whole. A run of masked characters becomes one mask, so
    the output does not reveal a term's length.
    """
    folded, owner = [], []
    for index, char in enumerate(text):
        fold = char.casefold()
        folded.append(fold)
        owner.extend([index] * len(fold))
    haystack = "".join(folded)
    hidden = [False] * len(text)
    for _, term in terms:
        needle = term.casefold()
        start = haystack.find(needle) if needle else -1
        while start != -1:
            for position in range(start, start + len(needle)):
                hidden[owner[position]] = True
            start = haystack.find(needle, start + 1)
    shown = []
    for index, char in enumerate(text):
        if not hidden[index]:
            shown.append(char)
        elif index == 0 or not hidden[index - 1]:
            shown.append(TERM_MASK)
    return "".join(shown)


def scan_terms(root, runner, terms):
    """`(findings, scanned, skipped)` where findings is `[(path, line, list_line)]`.

    The relative path is scanned as well as the contents, a skipped binary or oversized
    file's path included; a term in the path is a finding whose line is None. A file whose
    path holds any term is reported with every term in its path masked (`mask_terms`),
    never verbatim, since the path would echo the term.
    """
    folded = [(number, term.casefold()) for number, term in terms]
    findings, scanned = [], 0
    texts, stats = _texts(root, runner)

    def path_findings(rel):
        in_path = [number for number, term in folded if term in rel.casefold()]
        shown = mask_terms(rel, terms) if in_path else rel
        findings.extend((shown, None, number) for number in in_path)
        return shown

    for rel, text in texts:
        scanned += 1
        shown = path_findings(rel)
        for line_number, line in enumerate(text.splitlines(), start=1):
            haystack = line.casefold()
            findings.extend((shown, line_number, number) for number, term in folded
                            if term in haystack)
    for rel in stats["skipped_paths"]:
        path_findings(rel)
    return findings, scanned, stats["skipped"]


def private_terms_main(root, runner, out, env, home) -> int:
    try:
        terms, source = term_list(env, home)
    except CannotRun as exc:
        out.write(f"could not run: {exc}.\n")
        return 2
    if terms is None:
        out.write(f"not checked: no term list (set {PRIVATE_TERMS_ENV}, or keep one at "
                  f"{source}).\n")
        return 0
    if not terms:
        out.write(f"not checked: the term list holds no terms (from {source}).\n")
        return 0
    try:
        findings, scanned, skipped = scan_terms(root, runner, terms)
    except Exception as exc:  # report, never crash silently
        # An exception's text can carry a path, and so a term: mask it like a path.
        out.write(f"could not run: {type(exc).__name__}: {mask_terms(str(exc), terms)}\n")
        return 2
    for rel, line, number in findings:
        where = f"{rel}: its path" if line is None else f"{rel}:{line}:"
        out.write(f"{where} holds the private term on line {number} of the term "
                  f"list. Remove it before this reaches a public branch.\n")
    out.write(f"Checked {scanned} file(s) against {len(terms)} private term(s) from "
              f"{source}, skipped {skipped} binary or oversized; {len(findings)} "
              f"finding(s).\n")
    return 1 if findings else 0


def _path_masker(env, home):
    """`(shown, withheld)` for the credential half's output (`bug-0134`).

    `shown` maps a text that may hold a path to what may print: every private term masked
    with `mask_terms`, as the private terms half does, or the text unchanged when no list
    is configured (a list is optional). `withheld` is None, or, when a list is configured
    but cannot be read, the reason a path is withheld instead: `CannotRun`'s message,
    which names the list's source, never its path or contents. Any other exception from
    reading the list withholds too, naming only the exception's type, since its text may
    carry the list's path (chore-0140); a broken list never turns a report into a
    traceback. Called only when there is something to print, so a broken list cannot
    disturb a clean run. Paths are slash-normalised, so a term holding a backslash never
    matches; the private terms half shares that limit.
    """
    try:
        terms, _ = term_list(env, home)
    except CannotRun as exc:
        return None, f"withheld: {exc}"
    except Exception as exc:  # withhold, never crash: the text may carry the list's path
        return None, (f"withheld: the term list could not be read "
                      f"({type(exc).__name__})")
    terms = terms or []
    return (lambda text: mask_terms(text, terms)), None


def main(argv=None, root=REPO_ROOT, runner=None, out=None, env=None, home=None) -> int:
    """`argv` None means no arguments, so a test calling this under unittest never reads
    unittest's own command line."""
    out = sys.stdout if out is None else out
    argv = [] if argv is None else list(argv)
    if argv == [PRIVATE_TERMS_FLAG]:
        return private_terms_main(root, runner, out,
                                  os.environ if env is None else env,
                                  Path.home() if home is None else home)
    if argv:
        out.write(f"could not run: unknown arguments {argv}; the only option is "
                  f"{PRIVATE_TERMS_FLAG}.\n")
        return 2
    env = os.environ if env is None else env
    home = Path.home() if home is None else home
    try:
        findings, scanned, skipped = scan(root, runner)
    except Exception as exc:  # report, never crash silently
        shown, withheld = _path_masker(env, home)
        text = f": {shown(str(exc))}" if withheld is None else f" (message {withheld})"
        out.write(f"could not run: {type(exc).__name__}{text}\n")
        return 2
    if findings:
        shown, withheld = _path_masker(env, home)
        if withheld is not None:
            out.write(f"Paths {withheld}.\n")
    for rel, line, kind in findings:
        where = shown(rel) if withheld is None else "<path withheld>"
        out.write(f"{where}:{line}: looks like a {kind}. Remove it and rotate the credential; "
                  f"mark a deliberate example with '{ALLOW_MARKER}' on the same line.\n")
    out.write(f"Scanned {scanned} file(s) for {len(PATTERNS)} credential shape(s), skipped "
              f"{skipped} binary or oversized; {len(findings)} finding(s). Fixed-prefix "
              f"shapes only: a credential with no published prefix is not detected.\n")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
