#!/usr/bin/env python3
"""Kit-level lint for every skill in .agents/skills/.

Checks that each skill has a well-formed SKILL.md: frontmatter with `name` and
`description`, `name` matching its directory, a description that says both what
and when (a rough proxy: non-trivial length) and that fits the 1024-character
limit both target harnesses enforce, and a body that is not so long it
defeats progressive disclosure, and frontmatter written in a form no real YAML
parser can read. It also checks that inline relative links resolve
on disk, that `../<name>/SKILL.md` references point at a skill that actually
exists, that every self-declared lens under `.agents/rules/` is referenced by at
least one skill, that a skill declaring itself a lens is not built as a
workflow, that `metadata.invocation` is `user` or `model` when present (feat-0079),
and warns when a skill asserts both draft and shipped status. Since the
2026-10 kit refresh it also checks what the rules module costs every session: a lens
must carry `paths` frontmatter so Claude Code loads it on demand, and the rules files
without it (the always-loaded core) stay under `ALWAYS_LOADED_MAX_LINES`. It flags an
em-dash in a skill body or a rules file when the house-style lens forbids one, and warns
on a description over `DESC_ADVISORY_CHARS`. Since `chore-0116` three rules fail, each
beside a shrinking exception list: a workflow step with no "Done when" line, a body past
`LONG_BODY_LINES` that gives no one-line reason, and a draft with no `metadata.drafted`
(see `apply_exception_lists()`). A link inside
an inline code span or a fenced code block is left alone, because it renders as
literal text and opens nothing, so a skill may show an example link. Standard
library only. Exits non-zero on error.

Link checks are made against the *shipped* layout, not just the authoring one. A
skill is distributed as a directory alongside the rules module (see
scripts/install.py), so a link that escapes the `.agents/` tree resolves here and
dangles everywhere the skill is actually used. Those are errors even though the
file they name exists in this repository.

The same link rules run over the markdown a skill ships *beside* its SKILL.md, in
`references/` or anywhere else in the skill directory, because those files are part
of the one tree that installs into an adopter's repository and nothing else looks at
them: the `--links` globs the CI gate passes never reach `.agents/` (chore-0036).
A file whose name carries the `.tmpl` suffix is deliberately not checked; see
`classify_supporting_file` for the rule and why it is drawn there.

They run once more over the markdown that ships under `.agents/` *outside* any skill
directory, which is the rules module and the hooks README (chore-0058). Those travel
to an adopter exactly as a skill does, so a link in one is exactly as breakable, and
until this rule nothing read a link out of them: `check_lenses_are_composed` opens the
rules directory to ask a different question entirely, and the CI `--links` globs stop
at `docs/`. See `check_portable_markdown` for the walk and the one geometry it
declines to run over.

    python scripts/validate-skills.py
"""
from __future__ import annotations

import datetime
import re
import subprocess
import sys
from pathlib import Path

# `_textio` is a sibling module in this directory, imported through the repository root so
# the one spelling works whether this file is run as a script or imported as a module of
# `scripts`, which `observatory/serve.py` already does for `install`. Same preamble as there,
# and the same reason: the two invocations put different directories on `sys.path`.
_TEXTIO_ROOT = Path(__file__).resolve().parent.parent
if str(_TEXTIO_ROOT) not in sys.path:
    sys.path.insert(0, str(_TEXTIO_ROOT))
from scripts._textio import NotUTF8, read_text_utf8   # noqa: E402
from scripts._skillmeta import (   # noqa: E402
    INVOCATION_VALUES, RENDERED_KEY, fenced_block_ranges, is_draft_text, link_targets,
    literal_ranges, metadata_fields, sibling_edges)
from scripts._skillmeta import names_skill as _names_skill   # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / ".agents" / "skills"

MAX_BODY_LINES = 500          # progressive-disclosure guideline
MIN_DESC_CHARS = 40           # a real "what + when" description is not tiny
# Hard upper bound enforced by both harnesses install.py targets, so it is an
# error rather than a guideline: a description over it is rejected or truncated
# by the harness, and the skill then simply never gets selected. Five skills
# shipped over this limit before the check existed (bug-0005).
MAX_DESC_CHARS = 1024
# Advisory, not a limit. Claude Code lists every installed skill's description in a budget
# of about 1% of the context window and drops descriptions, least-used first, when the list
# overflows; the kit refresh audit (2026-10) watched four of this kit's skills appear by
# name alone. A warning, because the cap above is the harness's and this is a judgment.
DESC_ADVISORY_CHARS = 700
# The always-loaded part of the rules module: files with no `paths` frontmatter, which
# Claude Code loads into every session once installed. One line per rule fits easily.
ALWAYS_LOADED_MAX_LINES = 40
EM_DASH = "\u2014"

# The frontmatter properties the skill schema permits. An unrecognised key is
# rejected outright rather than ignored, so this is an allow-list and not a
# style preference. Source: ALLOWED_PROPERTIES in quick_validate.py from
# Anthropic's skill-creator plugin, read 2026-07-29. If a harness adds a legal
# property, this constant is what to update; `version` is deliberately absent
# because that reference implementation rejects it even though Anthropic's own
# example skill documents it (bug-0008).
ALLOWED_FRONTMATTER_KEYS = frozenset({
    "name", "description", "license", "allowed-tools", "metadata", "compatibility",
})

# A YAML block scalar puts an indicator on the field line and the text on the
# continuation lines below. parse_frontmatter folds those lines together, so
# without this the indicator is counted as description content and every length
# check reads three characters more than a harness would (S-018).
BLOCK_SCALAR_RE = re.compile(r"^[|>][+-]?\s*")

SIBLING_SKILL_RE = re.compile(r"^\.\./([^/]+)/SKILL\.md$")
EXTERNAL_LINK_PREFIXES = ("http://", "https://", "mailto:")

# The two file kinds a skill ships beside its SKILL.md, and the marker that tells them
# apart. See `classify_supporting_file` for the argument; these are the constants it reads.
# Both are written lowercase and both are matched against a lowered name, because the case
# an author typed is not a fact about where a file's links resolve (chore-0055).
TEMPLATE_SUFFIX = ".tmpl"
SUPPORTING_MARKDOWN_SUFFIXES = frozenset({".md", ".mdc"})

# What a link is, and what renders as literal text, is decided once in `_skillmeta.py`
# for this script, install.py and build-adapters.py alike (feat-0090). The span helpers
# there are reproduced from `.quests/validate.py`, the original, and a test holds the two
# identical, since `validate.py` ships to adopters and may import nothing from scripts/.

# A skill declaring itself a draft in prose while also declaring itself shipped
# (typically a "- Shipped <date>" provenance bullet) is self-contradictory.
#
# Neither half needs to be precise on its own, because the finding requires BOTH.
# That conjunction is what keeps the check specific, and it is why these patterns
# can afford to be generous: a skill merely discussing drafts, or merely recording
# that it shipped, produces nothing. Narrow patterns were the actual defect here
# (S-014, 2026-07-27): matching only "is a draft" and a "- Shipped" list item let
# through "remains a draft" beside "- Blessed <date>", among others.
DRAFT_STATUS_RE = re.compile(
    r"\b(?:is|remains|stays)\s+(?:still\s+)?(?:a\s+)?draft\b"
    r"|^\s*status:\s*draft\b"
    r"|\bdraft\s+pending\b",
    re.IGNORECASE | re.MULTILINE,
)
SHIPPED_STATUS_RE = re.compile(
    r"^\s*[-*]\s*\**(?:shipped|blessed)\b"
    r"|\b(?:shipped|blessed)\s+(?:on\s+)?\d{4}-\d{2}-\d{2}\b",
    re.IGNORECASE | re.MULTILINE,
)

# A rules file that presents itself as a lens: something a skill is meant to compose,
# rather than a plain document that happens to live beside them. All three shipped
# lenses say so in their own opening, either by naming themselves one in the title or
# by the "swappable module" formula the rules directory uses as a header convention.
#
# Keyed off that self-declaration rather than a list of filenames, deliberately: a
# hardcoded list passes the day a fourth lens is added and nobody edits this script,
# which is the exact failure feat-0048 was filed for. `autonomy.md` called itself the
# third lens for ten days while no skill composed it, and every gate passed.
LENS_DECLARATION_RE = re.compile(r"\*\*swappable module\*\*|\blens\b", re.IGNORECASE)

# A lens may ask for the stronger rule: every skill references it, not merely one. The
# marker lives in the lens and not in a list here, for the same reason the declaration above
# is derived rather than hardcoded. Bolded and line-leading, because the phrase has to be
# unmistakable prose a reader sees rather than something a lens could match by accident
# while discussing scope. Unbounded by line count, unlike the declaration window: this
# marker earns its place in the opening paragraphs of a module whose openings differ in
# length, and a window sized to today's files is the kind of number that goes stale.
UNIVERSAL_SCOPE_RE = re.compile(r"^\s*\*\*Scope:\s*universal\.?\*\*",
                                re.IGNORECASE | re.MULTILINE)

# How far into a rules file the self-declaration has to appear. See
# `declares_itself_a_lens` for why the window exists and why it is this size.
LENS_DECLARATION_LINES = 10

# A *skill* body classifying itself as a lens: something composed into another skill rather
# than run on its own. Read out of the body for the same reason `declares_universal_scope`
# is read out of a lens: a list of names, here or in `AGENTS.md`, passes the day another lens
# is added and nobody edits it, which is the failure feat-0048 and feat-0064 were both filed
# for. That list was wrong here too. On 2026-08-27 the shape rule in `AGENTS.md` named three
# lenses and was right about one, and nothing could report it (chore-0069).
#
# Deliberately far narrower than LENS_DECLARATION_RE above, which matches the bare word. That
# pattern is safe only because a rules directory holds nothing but lenses and a README; a
# skill body is full of the word. `house-review`, the former `review-depth`, `spec-author`,
# `test-author`, `verifier-agent` and `fix-batch` all name the lens they compose, and a
# bare-word pattern would conscript every one of them. What separates a declaration from a
# mention is the copula: a body saying it *is* a lens is classifying itself, and a body
# saying it *composes* one is pointing at something else.
#
# Unwindowed, unlike the rules-file declaration, and that is a measurement rather than a
# preference: the three declarations in this kit sit at lines 16, 21 and 37 of their bodies,
# so a window sized to an opening would silently drop one of the three. The window exists
# there to stop a bare word matching a body mention, and this pattern has no bare word to
# protect.
SKILL_LENS_DECLARATION_RE = re.compile(
    r"\b(?:this|it)\s+(?:skill\s+)?is\s+a\s+lens\b", re.IGNORECASE)

# A top-level body heading. `###` and deeper do not match, because the shape rule is about
# the sections a body is divided into and not about what sits inside one.
BODY_HEADING_RE = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.MULTILINE)

# The three headings the skill-structure section of AGENTS.md names for a lens, and the one
# it names for a workflow. Matched as roles rather than as exact strings: a heading answers a
# role when it is that word, or begins with that word followed by a space. `spec-conformance`
# writes `Output` and `spec-plan-readiness` writes `Output format`, and which of the two an
# author typed is not a fact about whether the skill can be run standalone. The trailing
# space is what stops a prefix collision clearing a role, so `Intended readers` is not
# `Intent`.
LENS_SHAPE_ROLES = ("Intent", "Workflow", "Output")
WORKFLOW_SHAPE_ROLE = "Procedure"


def parse_frontmatter(text: str):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, 0
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None, 0
    data = {}
    key = None
    for raw in lines[1:end]:
        m = re.match(r"^(\w[\w-]*):\s*(.*)$", raw)
        if m:
            key = m.group(1)
            value = m.group(2).strip().strip('"').strip("'")
            # Drop a block-scalar indicator so the value is the text, not the
            # YAML that introduces it (S-018). Only at the head of a field line:
            # a `>` inside prose is content.
            data[key] = BLOCK_SCALAR_RE.sub("", value, count=1)
        elif key and raw.strip():
            # folded continuation of the previous scalar
            data[key] = (data[key] + " " + raw.strip()).strip()
    body_lines = len(lines) - (end + 1)
    return data, body_lines


def _rel(path: Path) -> str:
    """Repo-relative display path, falling back to the full path when outside the repo."""
    try:
        return path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _link_targets(text: str):
    """Yield the raw target of every inline markdown link found in text.

    A link whose opening bracket falls inside an inline code span or a fenced code
    block is skipped: it renders as literal text, so it opens nothing and there is no
    reader to strand (bug-0027). The rule is the shared reader's, `link_targets()` in
    `_skillmeta.py`, so the installer's edges and this check cannot disagree (feat-0090).
    """
    yield from link_targets(text)


def check_links(source: Path, text: str, skill_names: set, label: str, errors: list,
                portable_root: Path | None = None, sibling_shortcut: bool = True) -> None:
    """Flag unresolved relative links, dangling siblings, and non-portable links.

    `source` is the file the links were read from, and every relative target resolves
    from its parent directory. `label` is what the error messages name, so a caller
    checking a supporting file passes that file's path rather than the skill's.

    `portable_root` is the highest directory a skill link may reach: the `.agents/`
    tree that install.py ships (the skills plus the rules module beside them). A link
    above it resolves in this repository and dangles once the skill is installed.

    `sibling_shortcut` governs the `../<name>/SKILL.md` rule, and is off for a
    supporting file. That rule reads the target as a skill *name* rather than as a
    path, which is only correct one directory level up from a sibling skill, where a
    SKILL.md sits. From a supporting file one level deeper, `../beta/SKILL.md` names a
    subdirectory of this skill and not the skill `beta`, so the shortcut would clear a
    genuinely broken link whenever a real skill happened to share the name. With the
    shortcut off, the same link is resolved on disk like any other, which is correct
    there and simply reports the ordinary "does not exist" message.

    A link inside an inline code span or a fenced code block is not checked at all, by
    any of the three rules here, because it is not a link: it renders as literal text.
    That includes the escape rule, which protects a reader who follows a link that
    dangles once the skill is installed, and there is no such reader for an example
    (bug-0027). Outside a span or a fence the escape rule is unchanged, and an absolute
    or `file://` link is still an error here even though the backlog validator skips one.
    """
    for target in _link_targets(text):
        if target.lower().startswith(EXTERNAL_LINK_PREFIXES):
            continue
        path_part, _, _anchor = target.partition("#")
        if not path_part:
            continue  # anchor-only link within the same page
        sibling = SIBLING_SKILL_RE.match(path_part) if sibling_shortcut else None
        if sibling:
            sibling_name = sibling.group(1)
            if sibling_name not in skill_names:
                errors.append(
                    f"{label}: references sibling skill {sibling_name!r} via "
                    f"{path_part}, but no such skill exists in this kit"
                )
            continue
        resolved = (source.parent / path_part).resolve()
        if portable_root is not None and not resolved.is_relative_to(portable_root):
            errors.append(
                f"{label}: link escapes the shipped skill tree: {path_part}. "
                f"It resolves in this repo but dangles once the skill is installed; "
                f"name the file in prose instead of linking to it."
            )
            continue
        if not resolved.exists():
            errors.append(f"{label}: link target does not exist: {path_part}")


def classify_supporting_file(path: Path) -> str:
    """Sort a file shipped beside a SKILL.md into `template`, `markdown`, or `other`.

    Only `markdown` is link-checked, and the bound is the whole point of this rule
    (chore-0036). A skill directory holds two kinds of file, and they answer the
    question "where do this file's links resolve from?" differently:

    - Read **in place**, from inside the installed skill tree: a `references/` note, or
      a document describing the directory it sits in. Its relative links must resolve
      from where the file sits, which is exactly what `check_links` already tests, so
      the SKILL.md rule extends to it unchanged.
    - Written **somewhere else**: a template, whose links are authored for the
      destination and are meant to dangle where the file currently sits. A link to
      `.quests/` inside `AGENTS.md.tmpl` is correct at an adopter's repository root.
      Resolving it from `.agents/skills/init-worktracking/templates/` would report every
      such link as broken and make the check unusable.

    The marker is the `.tmpl` suffix, which this kit already puts on exactly the files
    it writes into another repository. It is deliberately a property of the file itself
    rather than a table of destinations declared in a skill body or in this script: a
    table is a second source of truth that drifts from the skill silently, and the
    silent-drift failure is the one this whole rule exists to catch. The cost is that a
    destination-bound markdown file added *without* the suffix would be checked against
    this repository and would report links written for somewhere else. That failure is
    loud rather than silent, and the fix is to rename the file, which is also what makes
    it a template to every other reader.

    `other` covers the non-markdown files (a `.py`, a `.toml`, a `.json`). Markdown link
    syntax in those is not a link, so they are counted and not read.

    **Both suffix tests are case-insensitive, and they have to agree** (chore-0055). They
    did not until then: the marker was matched exactly while the markdown suffixes were
    lowered first, so `AGENTS.md.TMPL` was neither a template nor markdown and fell to
    `other`. The direction is the one the markdown line already took, so an author's
    shift key changes no classification: `.TMPL` names a destination-bound file as plainly
    as `.tmpl` does, and the two spellings are the same file to a case-insensitive
    filesystem. Widening the marker can only move a file out of the checked set, never
    into it, since a name ending in `.tmpl` in any case has `.tmpl` as its suffix and so
    can never also be `.md` or `.mdc`. What it moves is one skipped count into the other.
    """
    name = path.name.lower()
    if name.endswith(TEMPLATE_SUFFIX):
        return "template"
    if path.suffix.lower() in SUPPORTING_MARKDOWN_SUFFIXES:
        return "markdown"
    return "other"


def _is_shipped(rel: Path, path: Path) -> bool:
    """Whether a file under a skill directory is authored content the kit distributes.

    Mirrors `_digestable` in scripts/install.py, which in turn mirrors the ignore list
    its `_copy` places with (`shutil.ignore_patterns("__pycache__", "*.pyc")`). A byte
    cache is in no installed skill, so it belongs in neither the checking nor the count.

    Not hypothetical: `init-worktracking/templates/validate.py` grows a `__pycache__` the
    moment the test suite imports it, and without this the reported supporting-file count
    would depend on whether the tests had already run.
    """
    return path.suffix != ".pyc" and "__pycache__" not in rel.parts


def check_supporting_files(skill_dir: Path, skill_names: set, rel: str, errors: list,
                           portable_root: Path | None = None) -> dict:
    """Link-check the markdown a skill ships beside its SKILL.md; return the file counts.

    The counts are returned rather than printed so `main` can report one total across
    the tree. All three are reported, including the two that were skipped, because a
    coverage number nobody can compare across runs is the gap this rule closes rather
    than a report of it: "0 supporting files checked" reads identically whether the rule
    is working or the walk is broken, until the count of what it declined to read sits
    beside it.
    """
    counts = {"markdown": 0, "template": 0, "other": 0}
    skill_md = skill_dir / "SKILL.md"
    for path in sorted(p for p in skill_dir.rglob("*") if p.is_file()):
        if path == skill_md:
            continue
        if not _is_shipped(path.relative_to(skill_dir), path):
            continue
        kind = classify_supporting_file(path)
        counts[kind] += 1
        if kind != "markdown":
            continue
        label = f"{rel}/{path.relative_to(skill_dir).as_posix()}"
        try:
            body = read_text_utf8(path)
        except NotUTF8 as exc:
            errors.append(str(exc))
            continue
        check_links(path, body, skill_names, label, errors,
                    portable_root, sibling_shortcut=False)
    return counts


def check_portable_markdown(portable_root: Path, skills_dir: Path, skill_names: set,
                            errors: list) -> dict | None:
    """Link-check the shipped markdown under `.agents/` that sits outside every skill.

    The same three rules a supporting file gets, one directory level up: the rules
    module and the hooks README ship to an adopter as surely as a skill does, so a link
    in one of them is exactly as clickable and exactly as breakable (chore-0058). Both
    existing link gates miss them by construction. `main` walks `SKILLS_DIR.iterdir()`,
    which cannot reach a sibling of the skills tree, and the `--links` globs the CI gate
    passes (`*.md`, `.github/**/*.md`, `docs/**/*.md`) never enter `.agents/` at all.

    `sibling_shortcut` stays off for the same reason it is off for a supporting file, and
    the reason is sharper here rather than weaker: from `.agents/rules/`,
    `../skills/doc-sync/SKILL.md` is a path to resolve on disk, and a bare
    `../doc-sync/SKILL.md` names a sibling of the *rules* directory that does not exist,
    not the skill `doc-sync`. With the shortcut on, the second form would be cleared
    whenever a real skill happened to share the name, which is the broken link this rule
    is for.

    The escape ceiling is `portable_root` unchanged. A rules file reaching
    `../skills/y/SKILL.md` stays inside it, and one reaching `../../ROADMAP.md` does not.
    That second form is the half worth having: it resolves in this repository, so it
    reads correctly to everyone here, and it dangles in every installed tree, because
    install.py places `rules/` beside `skills/` and nothing above.

    Classification, the `.tmpl` skip, and the byte-cache exclusion are `classify_supporting_file`
    and `_is_shipped` reused rather than reimplemented. Both decisions carry over unchanged:
    a template's links are authored for its destination, and a `__pycache__` is in no
    installed tree, so counting one would make the coverage number depend on whether the
    test suite had already run.

    Returns the counts, or `None` when the walk did not run. It runs only where the
    skills directory is named the way every layout install.py places names it
    (`<base>/skills`, with the rules module at `<base>/../rules`), because only then is
    the parent directory a shipped tree. `main` is deliberately callable against any
    directory of skill folders, and for such a caller the parent is whatever happens to
    sit beside it: pointed at a scratch directory it would walk that directory's parent,
    read unrelated markdown, and report someone else's broken links as this kit's. The
    returned `None` is reported in words rather than as a count of zero, so a run that
    declined to look never reads like a run that looked and found nothing.
    """
    if skills_dir.name != SKILLS_DIR.name:
        return None
    counts = {"markdown": 0, "template": 0, "other": 0}
    for path in sorted(p for p in portable_root.rglob("*") if p.is_file()):
        if path.is_relative_to(skills_dir):
            continue
        if not _is_shipped(path.relative_to(portable_root), path):
            continue
        kind = classify_supporting_file(path)
        counts[kind] += 1
        if kind != "markdown":
            continue
        try:
            body = read_text_utf8(path)
        except NotUTF8 as exc:
            errors.append(str(exc))
            continue
        check_links(path, body, skill_names, _rel(path),
                    errors, portable_root, sibling_shortcut=False)
    return counts


def portable_coverage(counts: dict | None, portable_root: Path, skills_dir: Path) -> str:
    """One sentence saying what the walk beside the skills tree actually covered.

    Three renderings, because there are three different facts and a coverage line that
    renders them identically is the failure bug-0045 exists to remove rather than a
    report of it:

    - It did not look, because the tree it was given is not a shipped layout.
    - It looked and there is nothing there, said in words and naming the directory.
    - It looked and found files, said as the checked count with both skipped counts
      beside it, so "0 checked" is separable from "0 present".

    Only the third has the shape `coverage_line()` in scripts/run-checks.py selects on,
    which is why the words in the first two matter: that function shows the last line of
    a gate's output containing a digit, and a gate declining to look must not be able to
    borrow a number from somewhere else in the sentence and look busy.
    """
    if counts is None:
        return (f"Did not look beside {_rel(skills_dir)}: a shipped skills tree is named "
                f"{SKILLS_DIR.name!r} in every layout install.py places, so this one has "
                f"no shipped tree around it to check.")
    if not any(counts.values()):
        return f"Nothing ships under {_rel(portable_root)} outside the skills tree."
    return (f"Also link-checked {counts['markdown']} file(s) under {_rel(portable_root)} "
            f"outside the skills tree; skipped {counts['template']} template(s) and "
            f"{counts['other']} non-markdown file(s).")


def check_frontmatter_is_parseable(text: str, rel: str, errors: list) -> None:
    """Flag a plain frontmatter scalar that a real YAML parser would reject.

    Deliberately narrow, and not a YAML validator: the standard-library-only rule
    rules out importing one. This catches the single construct that has actually
    shipped here (S-019). A plain unquoted value containing ": " reads as a nested
    mapping, and one ending in ":" reads as a key expecting a value, so YAML
    rejects the whole file. This script's own parser is a regex and accepts both,
    which is how eight skills stayed unreadable by every real consumer while every
    gate passed (bug-0007). Quote the value or use a block scalar.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return
    for raw in lines[1:]:
        if raw.strip() == "---":
            break
        m = re.match(r"^(\w[\w-]*):[ \t]+(\S.*)$", raw)
        if not m:
            continue
        key, value = m.group(1), m.group(2).rstrip()
        if BLOCK_SCALAR_RE.match(value):
            continue  # a block scalar may contain anything
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
            continue  # quoted, so the colon is just text
        if ": " in value or value.endswith(":"):
            errors.append(
                f"{rel}/SKILL.md: `{key}` is a plain scalar containing a colon, which YAML "
                f"reads as a nested mapping, so no real parser can read this file. Quote the "
                f"value or write it as a block scalar (`{key}: >-`). This checks one known "
                f"construct, not YAML validity in general."
            )


def declares_itself_a_lens(text: str) -> bool:
    """True when a rules file's opening presents it as a lens skills compose.

    Bounded to the first `LENS_DECLARATION_LINES` lines because the declaration is a
    header convention, not a fact stated anywhere in the body: all three shipped lenses
    make it by line 3 (a title ending in "lens", or "This file is a **swappable
    module**"). Without the bound the patterns are broad enough to match any rules file
    that merely *mentions* a lens further down, for instance a directory README
    describing what the other files are, and a check that fires on a document nobody
    intended as a lens gets switched off rather than satisfied.
    """
    opening = "\n".join(text.splitlines()[:LENS_DECLARATION_LINES])
    return bool(LENS_DECLARATION_RE.search(opening))


def _names_file_outside_fences(text: str, filename: str) -> bool:
    """True when `filename` appears in `text` somewhere other than a fenced code block.

    A fence is the body *showing* what a reference looks like rather than making one. In
    a skill that is usually sample text some other agent is being told to write, so it
    points no reader at the file and composes nothing, which is the failure the lens rule
    exists to catch rather than a lesser form of compliance (`bug-0040`).

    Inline code spans are deliberately **not** excluded, which is where this parts company
    with the link rules and their S-022 exception. A link inside a span is not a link at
    all: its brackets render as literal text, so there is nothing to follow and no reader
    to strand. A filename inside a span is still prose naming the file, and backticks are
    how the house style writes such a mention, so excluding spans here would reject the
    exact form S-023 protects and push an author to drop the backticks to satisfy a
    validator.

    An unterminated opening fence yields no range at all, inherited from
    `fenced_block_ranges()`, so one stray fence cannot suppress every mention below it and
    report a wired lens as unwired.
    """
    fences = fenced_block_ranges(text)
    start = text.find(filename)
    while start != -1:
        if not any(lo <= start < hi for lo, hi in fences):
            return True
        start = text.find(filename, start + len(filename))
    return False


def check_lenses_are_composed(rules_dir: Path, skill_texts: dict, errors: list) -> None:
    """Flag a self-declared lens under `.agents/rules/` that no skill references.

    A lens is composed, not run: it reaches an agent only through the skill that points
    at it. One nobody points at is inert, and the failure is silent, because the module
    still reads correctly on its own and its claim to govern anything is never tested.
    The swappability promise fails with it: an adopter who rewrites the module changes
    nothing, which is the same class of defect the link-escape rule catches.

    A reference is the lens's filename appearing in a `SKILL.md` outside every fenced
    code block, which counts both the usual relative link and a prose mention that names
    the file. The bare word (`autonomy`) is deliberately not enough, or any skill
    discussing the subject would satisfy the rule without giving a reader a way to reach
    the module. A mention inside a fence is not enough either, for the same reason: it
    shows what a reference looks like instead of making one. See
    `_names_file_outside_fences()` for why inline code spans still count.

    Skipped entirely when there is no sibling `rules/` directory, since a skills tree
    without one has no lens to leave unwired.
    """
    if not rules_dir.is_dir():
        return
    for rules_file in sorted(rules_dir.glob("*.md")):
        try:
            text = read_text_utf8(rules_file)
        except NotUTF8 as exc:
            errors.append(str(exc))
            continue
        if not declares_itself_a_lens(text):
            continue
        if any(_names_file_outside_fences(skill_text, rules_file.name)
               for skill_text in skill_texts.values()):
            continue
        errors.append(
            f"{_rel(rules_file)}: declares itself a lens but no skill references it, so "
            f"nothing composes it and an adopter who rewrites it changes nothing. Point at "
            f"it from the skills whose rules it holds (one line in a `## Conventions` "
            f"section is the usual shape), or drop the self-declaration from its opening. "
            f"Naming the file only inside a fenced code block does not count: that shows "
            f"what a reference looks like rather than making one."
        )


def loads_on_demand(text: str) -> bool:
    """True when a rules file carries `paths` frontmatter, so Claude Code reads it on demand.

    Claude Code loads every `.md` under `~/.claude/rules/`, which is where `install.py`
    places this module, into every session in every project, unless the file's
    frontmatter names `paths`: then it loads only when Claude reads or edits a matching
    file. The kit refresh audit (2026-10) measured what the first case cost: three lenses
    written to be read on demand, 488 lines in every session, most of it citations.
    """
    fm, _ = parse_frontmatter(text)
    return bool(fm and fm.get("paths"))


def check_rules_load_on_demand(rules_dir: Path, errors: list) -> None:
    """Flag a lens that would load into every session, and an always-loaded part over budget.

    Two rules, one question: what does this module put in front of every agent before it
    has asked for anything. A self-declared lens is composed by the skills that point at
    it, so it must carry `paths` frontmatter and load when one of them reads it. A file
    with no `paths` is always loaded on purpose (`core.md`), and the always-loaded files
    together stay under `ALWAYS_LOADED_MAX_LINES`, because that is the figure that grew
    unwatched before.
    """
    if not rules_dir.is_dir():
        return
    always_loaded = []
    for rules_file in sorted(rules_dir.glob("*.md")):
        try:
            text = read_text_utf8(rules_file)
        except NotUTF8 as exc:
            errors.append(str(exc))
            continue
        if loads_on_demand(text):
            continue
        if declares_itself_a_lens(text):
            errors.append(
                f"{_rel(rules_file)}: declares itself a lens but carries no `paths` "
                f"frontmatter, so Claude Code loads it into every session in every project "
                f"once installed. Add a `paths` list naming the lens file itself (for "
                f"example `**/rules/{rules_file.name}`) so it loads when a skill reads it."
            )
        always_loaded.append((rules_file, len(text.splitlines())))
    total = sum(n for _, n in always_loaded)
    if total > ALWAYS_LOADED_MAX_LINES:
        named = ", ".join(f"{p.name} ({n})" for p, n in always_loaded)
        errors.append(
            f"{_rel(rules_dir)}: the always-loaded rules files total {total} lines, over the "
            f"{ALWAYS_LOADED_MAX_LINES}-line budget: {named}. Move detail into a lens that "
            f"carries `paths` frontmatter, and keep one line per rule in the always-loaded "
            f"file."
        )


FOLDED_HYPHEN_RE = re.compile(r"[A-Za-z]-\s*$")


def check_folded_hyphen_break(text: str, rel: str, errors: list) -> None:
    """Flag a folded description whose line ends inside a hyphenated word.

    A `>` block scalar folds each line break into a space, so a description wrapped as
    `doc-` then `author` reads "doc- author" to every YAML parser, which names a skill that
    does not exist. The kit refresh shipped three of these from a wrapper that broke on
    hyphens, and the independent verification caught them rather than this script.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return
    try:
        end = lines.index("---", 1)
    except ValueError:
        return
    folded, block = False, []
    for raw in lines[1:end]:
        if re.match(r"^\w[\w-]*:", raw):
            if folded:
                break
            folded = raw.startswith("description:") and raw.split(":", 1)[1].strip().startswith(">")
            continue
        if folded and raw.strip():
            block.append(raw)
    for line in block[:-1]:
        if FOLDED_HYPHEN_RE.search(line):
            errors.append(
                f"{rel}/SKILL.md: a folded description line ends in a hyphen ({line.strip()[-20:]!r}), "
                f"and YAML joins it to the next line with a space; rewrap so the hyphenated word "
                f"stays on one line")
            return


def house_style_forbids_em_dashes(rules_dir: Path) -> bool:
    """True when the house-style lens in this tree states the no-em-dash rule.

    Read from the lens rather than assumed, because the lens is swappable: an adopter who
    drops the rule from their copy has chosen to allow em-dashes, and this check follows
    that choice instead of overruling it.
    """
    lens = rules_dir / "house-style.md"
    try:
        return lens.is_file() and "**No em-dashes.**" in read_text_utf8(lens)
    except NotUTF8:
        return False


def check_no_em_dashes(path: Path, text: str, errors: list) -> None:
    """Flag an em-dash outside fenced code in a skill body or a rules file.

    Fences are skipped for the reason the lens rule skips them: a fence shows text rather
    than writing it, and a skill may need to show the character it forbids.
    """
    fences = fenced_block_ranges(text)
    start = text.find(EM_DASH)
    while start != -1:
        if not any(lo <= start < hi for lo, hi in fences):
            line = text.count("\n", 0, start) + 1
            errors.append(
                f"{_rel(path)}:{line}: an em-dash, which the house-style lens forbids; use a "
                f"comma, a colon, or parentheses")
            return
        start = text.find(EM_DASH, start + 1)


def declares_universal_scope(text: str) -> bool:
    """True when a lens declares that **every** skill must reference it, not merely one.

    Read out of the lens rather than out of a list in this script, for the same reason
    `declares_itself_a_lens()` is: a hardcoded set here passes the day a fourth lens is
    added and nobody edits this file, which is the exact failure `feat-0048` was filed for.
    A lens that wants the stronger rule says so in its own opening and this finds it.

    Absence means topical, which is the correct default and is a decision rather than an
    omission: `review-quality.md` is composed only by the skills that review, and requiring
    the other eighteen to name a rubric they never apply would be the noise that gets a
    rule ignored. A topical lens is still covered by the at-least-one rule above.

    The marker is matched outside fenced blocks, for the reason a reference is: inside a
    fence it is sample text showing what a declaration looks like rather than making one.
    """
    for match in UNIVERSAL_SCOPE_RE.finditer(text):
        if not any(lo <= match.start() < hi for lo, hi in fenced_block_ranges(text)):
            return True
    return False


def check_universal_lenses_reach_every_skill(rules_dir: Path, skill_texts: dict,
                                             errors: list) -> None:
    """Flag a universal lens that some skill never references.

    `check_lenses_are_composed()` above asks whether **at least one** skill points at a
    lens, which is the right question for a topical one and too weak for a universal one.
    A lens reaches an agent only through a skill that points at it, so a universal lens
    missing from some bodies is not partially wired: it is inert for exactly those skills,
    and the failure is silent because every other skill still names it and the module still
    reads correctly on its own.

    Measured before this rule existed (`feat-0064`): `house-style.md` was referenced by all
    twenty-two skills with nothing enforcing it, and `autonomy.md` by five, for the
    twenty-one days after `A10`, the kit's only rule about material an agent did not
    author, was added to it. Both facts were invisible to every gate, because the only lens
    rule asked whether anybody pointed at each module and somebody always did.

    Reported once per lens naming every skill that misses it, rather than once per skill:
    the fix is one edit per named skill and a reader wants the list, not twenty lines.
    """
    if not rules_dir.is_dir():
        return
    for rules_file in sorted(rules_dir.glob("*.md")):
        try:
            text = read_text_utf8(rules_file)
        except NotUTF8 as exc:
            errors.append(str(exc))
            continue
        if not declares_itself_a_lens(text) or not declares_universal_scope(text):
            continue
        missing = sorted(
            name for name, skill_text in skill_texts.items()
            if not _names_file_outside_fences(skill_text, rules_file.name)
        )
        if not missing:
            continue
        errors.append(
            f"{_rel(rules_file)}: declares universal scope but {len(missing)} of "
            f"{len(skill_texts)} skill(s) never reference it, so it is inert for exactly "
            f"those and an adopter who rewrites it changes nothing there: "
            f"{', '.join(missing)}. Name the file in each of them (one line in a "
            f"`## Conventions` section is the usual shape, saying what that skill composes "
            f"it for), or drop the `**Scope: universal.**` declaration from its opening if "
            f"the stronger rule is not what it wants."
        )


def body_headings(text: str) -> list:
    """The top-level headings of a body, excluding any inside a fenced code block.

    A fence is a body *showing* a heading rather than carrying one, and that is not
    hypothetical: `spec-author` prints a whole spec skeleton of `##` headings inside a fence,
    so reading those as its own sections would describe the document it writes rather than the
    document it is. Same reasoning as `_names_file_outside_fences()`.
    """
    fences = fenced_block_ranges(text)
    return [m.group(1) for m in BODY_HEADING_RE.finditer(text)
            if not any(lo <= m.start() < hi for lo, hi in fences)]


def declares_lens_shape(text: str) -> bool:
    """True when a skill body classifies itself as a lens rather than naming one.

    Matched outside fenced blocks, for the reason a reference and a scope marker are: inside a
    fence the body is showing what a declaration looks like rather than making one, so a skill
    documenting this convention does not thereby classify itself.
    """
    fences = fenced_block_ranges(text)
    return any(not any(lo <= m.start() < hi for lo, hi in fences)
               for m in SKILL_LENS_DECLARATION_RE.finditer(text))


def _fills_role(heading: str, role: str) -> bool:
    """Whether one heading answers one of the named shape roles. See LENS_SHAPE_ROLES."""
    text = heading.strip().lower()
    role = role.lower()
    return text == role or text.startswith(role + " ")


def lens_shape_disagreements(headings: list) -> list:
    """What a declared lens's headings say that its own declaration does not.

    Both halves of the rule, reported separately because they are separate facts and the fix
    differs. A missing role breaks the rule's letter; a `Procedure` heading is its stated
    harm, since a step-by-step procedure is what invites an agent to run a lens standalone,
    which is the one thing it is not for.
    """
    problems = [f"no `{role}` heading" for role in LENS_SHAPE_ROLES
                if not any(_fills_role(h, role) for h in headings)]
    if any(_fills_role(h, WORKFLOW_SHAPE_ROLE) for h in headings):
        problems.append(f"a `{WORKFLOW_SHAPE_ROLE}` heading, which is the workflow shape")
    return problems


def check_declared_shape(text: str, rel: str, warnings: list) -> None:
    """Warn when a skill declares itself a lens and is built as a workflow.

    The rule is the skill-structure section of `AGENTS.md`, and until chore-0069 nothing
    checked it: the one rule governing the internal structure of every deliverable this kit
    ships had no gate, which is how it could name three lenses and be right about one for
    months in the file every agent reads in full.

    **The declaration is what makes this falsifiable, and it is the whole design.** A checker
    that read the intended shape out of the headings would make every skill conform by
    construction, and a check that cannot fail is unchecked whatever it printed, per the
    conventions section of `AGENTS.md`. So the intended shape is read from a claim the
    headings cannot supply, and the actual shape from the headings, and the finding is the
    disagreement between the two.

    A warning rather than an error, decided after measuring both numbers rather than before.
    On 2026-08-31 three shipped skills declared themselves lenses and one of them,
    `test-quality`, disagreed with the shape: its headings are a rubric (`Goal`, `Core rules`,
    `Review checklist`, `Commit gate`, `Reporting`) rather than the three named roles. As an
    error that one skill would fail the tree on landing, and the resolution is a decision
    about the skill rather than about this script. `check_status_contradiction` below is the
    prior art for the severity as well as for the shape: a body-content rule reported over
    parsed text. `feat-0077` settled that decision on 2026-11-23 by reshaping `test-quality`
    as a lens, so no shipped skill trips this today; it stays a warning for the next one.
    """
    if not declares_lens_shape(text):
        return
    problems = lens_shape_disagreements(body_headings(text))
    if not problems:
        return
    warnings.append(
        f"{rel}/SKILL.md: declares itself a lens but is not shaped like one: "
        f"{'; '.join(problems)}. A lens is composed into another skill rather than run on "
        f"its own, so it carries `Intent`, `Workflow` and an `Output` heading and no "
        f"procedure. Renaming headings to clear this is not the fix: either the body is the "
        f"wrong shape or the declaration is, and which one is a decision about the skill."
    )


ANY_HEADING_RE = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$", re.MULTILINE)
STEP_HEADING_RE = re.compile(r"^step\s+\d+\b", re.IGNORECASE)
DONE_WHEN_RE = re.compile(r"^[ \t]*(?:[*_]{1,2})?Done when\b", re.MULTILINE)


def steps_missing_done_when(text: str) -> list:
    """The step headings of a workflow body that carry no "Done when" line (R-005).

    The definitions are `chore-0096`'s, the check it ran by hand and never wired in: a step
    is a `###` heading inside the `## Procedure` section, or a `## Step N` heading anywhere
    (the shape `agent-handoff` uses), and its span runs to the next heading of the same or a
    higher level, so a `####` subsection belongs to its step. A criterion is a line that
    *starts* "Done when", outside a code fence. Fences are skipped both ways: a heading or a
    criterion shown inside one is an example, not the skill's own.
    """
    fences = fenced_block_ranges(text)

    def outside(pos):
        return not any(lo <= pos < hi for lo, hi in fences)

    headings = [(m.start(), len(m.group(1)), m.group(2))
                for m in ANY_HEADING_RE.finditer(text) if outside(m.start())]
    missing = []
    section = None
    for i, (start, level, title) in enumerate(headings):
        if level <= 2:
            section = title
        is_step = ((level == 3 and section is not None and _fills_role(section,
                                                                       WORKFLOW_SHAPE_ROLE))
                   or (level in (2, 3) and STEP_HEADING_RE.match(title)))
        if not is_step:
            continue
        end = next((s for s, lv, _ in headings[i + 1:] if lv <= level), len(text))
        if not any(outside(start + m.start())
                   for m in DONE_WHEN_RE.finditer(text[start:end])):
            missing.append(title)
    return missing


def check_steps_end_on_done_when(text: str, rel: str):
    """The finding for a workflow-shaped skill with a step with no "Done when" line, else None.

    Added as a warning by `feat-0094` (R-005); an error since `chore-0116` (R-102, the
    Marjana plan's rule 6), with `DONE_WHEN_EXCEPTIONS` beside it, so `main()` collects the
    finding and `apply_exception_lists()` reports it. A declared lens is exempt: its
    headings are a rubric composed into another skill, not steps an agent executes. One
    line per skill, naming every step, so a long procedure is one finding.
    """
    if declares_lens_shape(text):
        return None
    missing = steps_missing_done_when(text)
    if not missing:
        return None
    named = "; ".join(f"`{t}`" for t in missing)
    return (f"{rel}/SKILL.md: {len(missing)} step(s) with no \"Done when\" line: {named}. "
            f"End each step on a line of its own beginning \"Done when\", per the checklist "
            f"in writing-for-agents.md")


# Three rules that became errors in `chore-0116` (retro `R-102` and `R-306`), each with an
# exception list beside it. An entry is `(skill name, why it is excused)` and excuses that one
# skill from that one rule. **Each list only shrinks**: an entry for a skill the rule no
# longer finds fails the run as stale, so the change that fixes a skill also deletes its
# entry, and the tests pin each list's ceiling. An entry naming a skill the tree does not
# hold is neither applied nor stale, because a test's fixture tree holds none of the real
# skills; that a shipped entry names a real skill is pinned by a test over this repository.

# A workflow step with no "Done when" line (R-102, the Marjana plan's rule 6). Measured on
# 2026-11-30 at 7256244: 0 skills had one, so the list starts empty.
DONE_WHEN_EXCEPTIONS = ()

# A body past LONG_BODY_LINES with no one-line reason in it (R-102, the Marjana plan's rule
# 6). Measured on 2026-11-30 at 7256244: 7 bodies past 250 lines, 4 of them giving a reason
# (house-review, orchestrate, quest-tracker, systematic-debugging), these 3 not. Rewording a
# body to give a reason, or slimming it, is the skill owner's change, not this script's.
LONG_BODY_LINES = 250
LONG_BODY_EXCEPTIONS = (
    ("fix-batch", "255 lines with no reason on 2026-11-30; the reason, or the cut, is its "
                  "owner's edit"),
    ("pr-describe", "257 lines with no reason on 2026-11-30; the reason, or the cut, is its "
                    "owner's edit"),
    ("reconcile-worktrees", "257 lines with no reason on 2026-11-30; the reason, or the cut, "
                            "is its owner's edit"),
)

# A draft with no `metadata.drafted` (R-306). Measured on 2026-11-30 at 7256244: 3 drafts
# (agent-observatory, quest-tracker, systematic-debugging), each given the date of the
# first commit adding its SKILL.md from a full clone in the same change, so the list is
# empty.
DRAFTED_EXCEPTIONS = ()

# The one-line reason a long body gives: "runs past", then "250", then "because", in one
# sentence (no full stop between them, no blank line), which may wrap across lines.
_SAME_SENTENCE = r"(?:(?!\n[ \t]*\n)[^.])*?"
LONG_BODY_REASON_RE = re.compile(
    rf"\bruns\s+past\b{_SAME_SENTENCE}\b{LONG_BODY_LINES}\b{_SAME_SENTENCE}\bbecause\b",
    re.IGNORECASE)


def gives_long_body_reason(text: str) -> bool:
    """Whether a body says, outside a code fence, why it runs past LONG_BODY_LINES.

    The detectable form is the one every body that already gave a reason shared on
    2026-11-30, so the rule asks for nothing they did not already write: "runs past", the
    number 250, and "because", in that order in one sentence, which may wrap across lines
    (`orchestrate`'s does). `house-review`'s "The body runs past the writing lens's 250
    lines because ..." and `systematic-debugging`'s "This body runs past the kit's 250-line
    guide because ..." are both instances. A sentence shown inside a fence is an example,
    not the skill's own reason.
    """
    fences = fenced_block_ranges(text)
    return any(not any(lo <= m.start() < hi for lo, hi in fences)
               for m in LONG_BODY_REASON_RE.finditer(text))


def long_body_finding(body_lines: int, text: str, rel: str):
    """The error for a body past LONG_BODY_LINES that gives no reason, else None (R-102)."""
    if body_lines <= LONG_BODY_LINES or gives_long_body_reason(text):
        return None
    return (f"{rel}/SKILL.md: body is {body_lines} lines, past the {LONG_BODY_LINES}-line "
            f"guide, with no one-line reason; say in the body why it runs past it (\"This "
            f"body runs past the kit's {LONG_BODY_LINES}-line guide because ...\"), or move "
            f"detail into a references/ file")


def missing_drafted_finding(text: str, rel: str):
    """The error for a draft with no `metadata.drafted`, else None (R-306).

    The expiry falls back to the first git commit of `SKILL.md`, and in a shallow clone
    that reads "unknown", so the expiry could not fire where cloud rounds run. A draft
    writes its date down. `metadata.extended` does not stand in for it: it records when
    the clock restarted, not when the draft began.
    """
    if not is_draft_text(text) or metadata_fields(text).get("drafted", ""):
        return None
    return (f"{rel}/SKILL.md: a draft with no metadata.drafted; add `drafted: "
            f"\"YYYY-MM-DD\"` under `metadata`, the date of the first commit adding its "
            f"SKILL.md (git log --diff-filter=A --format=%cs), because the git fallback the "
            f"expiry uses reads unknown in a shallow clone")


# Each rule's list, the name its messages give it, and what it excuses.
EXCEPTION_RULES = (
    ("DONE_WHEN_EXCEPTIONS", "a step with no \"Done when\" line"),
    ("LONG_BODY_EXCEPTIONS", "a body past 250 lines with no reason"),
    ("DRAFTED_EXCEPTIONS", "a draft with no metadata.drafted"),
)


def apply_exception_lists(findings: dict, rels: dict, errors: list) -> None:
    """Report each rule's findings except the excused ones, and each stale entry.

    `findings` maps a list's name to `{skill: message}`; `rels` maps every skill in the
    tree to its display path. Read at call time, so a test may patch a list.
    """
    for list_name, excuses in EXCEPTION_RULES:
        entries = globals()[list_name]
        excused = {name for name, _reason in entries}
        found = findings.get(list_name, {})
        for name in sorted(found):
            if name not in excused:
                errors.append(found[name])
        for name, _reason in entries:
            if name in rels and name not in found:
                errors.append(f"{rels[name]}/SKILL.md: on {list_name}, which excuses "
                              f"{excuses}, and it has none; delete its entry from "
                              f"{list_name} in scripts/validate-skills.py, a list that only "
                              f"shrinks")


def check_invocation(text: str, fm: dict, rel: str, errors: list) -> None:
    """`metadata.invocation` must be `user` or `model` (feat-0079).

    The value decides whether a Claude Code copy is rendered with
    `disable-model-invocation: true`, and every reader treats a value it does not know
    as model-invoked. So a typo would ship silently as the opposite of what was meant,
    costing description budget on every session; failing it here is the only place it
    can be caught. The rendered key itself is legal for Claude Code and rejected by
    claude.ai, so a source that writes it is told where the declaration belongs.
    """
    value = metadata_fields(text).get("invocation")
    if value is not None and value not in INVOCATION_VALUES:
        errors.append(f"{rel}/SKILL.md: metadata.invocation is {value!r}; it must be one of "
                      f"{', '.join(INVOCATION_VALUES)}")
    if RENDERED_KEY in fm:
        errors.append(f"{rel}/SKILL.md: {RENDERED_KEY!r} belongs only in a copy rendered for "
                      f"Claude Code; declare `invocation: user` under `metadata` instead, and "
                      f"the install paths render it")


def check_status_contradiction(text: str, rel: str, warnings: list) -> None:
    """Warn when a skill asserts both draft and shipped status."""
    if DRAFT_STATUS_RE.search(text) and SHIPPED_STATUS_RE.search(text):
        warnings.append(
            f"{rel}/SKILL.md: asserts both draft and shipped status; reconcile which is current"
        )


# "Composed by A, B and C" in a description is a claim about other skills' bodies, and
# it went stale twice with every gate green (retro R-003, #98 F1). Each named composer must
# link this skill's SKILL.md, which is also the install edge that makes the claim true.
COMPOSED_BY_RE = re.compile(r"\bComposed by\s+(.+?)(?:;|\.(?:\s|$)|$)")


def composed_by_claims(description: str) -> list:
    """The skill names a description claims compose it, in the order written."""
    m = COMPOSED_BY_RE.search(description or "")
    if not m:
        return []
    parts = re.split(r",\s*(?:and\s+)?|\s+and\s+", m.group(1).strip())
    return [p.strip().strip("`") for p in parts if p.strip().strip("`")]


def check_composed_by(descriptions: dict, skill_texts: dict, errors: list) -> None:
    """Fail each claimed composer that does not exist or does not link the claimant."""
    for name in sorted(descriptions):
        for composer in composed_by_claims(descriptions[name]):
            if composer not in skill_texts:
                errors.append(f"{name}: description says it is composed by {composer!r}, "
                              f"and no skill has that name")
            elif (name not in sibling_edges(skill_texts[composer])
                  and not (is_draft_text(skill_texts[name])
                           and guards_load_of(skill_texts[composer], name))):
                errors.append(f"{name}: description says it is composed by {composer!r}, "
                              f"but {composer}/SKILL.md has no relative link to "
                              f"../{name}/SKILL.md; add the link or drop the claim"
                              + (" (for a draft, the guarded sentence 'If "
                                 f"`{name}` is installed, read and follow it; otherwise "
                                 "...' also satisfies it)"
                                 if is_draft_text(skill_texts[name]) else ""))


# The one way a shipped skill may load a draft (maintainer decision R2-3, feat-0103): the
# draft is named in backticks, which draws no install edge, inside a guard that says what
# to do when it is absent. A relative link to a draft is an install edge, and fails. The
# guarded sentence needs no pattern of its own: it says "read and follow it", which the
# unguarded pattern below cannot match, and its backticks are no link.
# An instruction to load a backticked skill with no guard around it, in either of the
# kit's phrasings: "read and follow `x`", or "read `x` (now) and follow it". Matched
# without regard to case, so one at the start of a sentence is caught too. The guarded
# sentence matches neither: it names the skill before "read" and follows "it".
# "the" may stand before the name ("read and follow the `x` skill", review N1).
UNGUARDED_LOAD_RE = re.compile(
    r"\bread\s+(?:and\s+follow\s+(?:the\s+)?`([a-z0-9][a-z0-9-]*)`"
    r"|(?:the\s+)?`([a-z0-9][a-z0-9-]*)`[^.;\n]*?\bfollow\s+it\b)", re.IGNORECASE)
# The guard's opening, and the rest of its sentence: words such as "now" may follow "it",
# "its" may name a file of the draft ("read and follow its publishing reference", the
# maintainer's wording for `new-quest`, round 2 close), and the sentence must go on with a
# clause starting "; otherwise". The sentence may wrap across lines (plan item (c), retro
# R-301), but it ends at a full stop, a semicolon, or a line that starts a new Markdown
# block, so a guard cannot borrow "; otherwise" from unrelated later text. The block starts
# are the ones CommonMark (John MacFarlane, spec 0.31) lets interrupt a paragraph: a blank
# line, a list item, a fence, an ATX heading, a setext underline, a thematic break, an HTML
# block of types 1 to 6, and a blockquote (bug-0066). An inline tag such as `<id>` (type 7)
# and a word such as "#12" start no block, so a line opening with one is still a wrap.
_HTML_BLOCK_TAGS = (
    "address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|dd|"
    "details|dialog|dir|div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset|"
    "h[1-6]|head|header|hr|html|iframe|legend|li|link|main|menu|menuitem|nav|noframes|ol|"
    "optgroup|option|p|param|search|section|source|summary|table|tbody|td|tfoot|th|thead|"
    "title|tr|track|ul")
_BLOCK_START = "|".join((
    r"\n",                                                        # blank line
    r"(?:[-*+]|\d+[.)])[ \t]",                                    # list item
    r"(?:```|~~~)",                                               # fence
    r"#{1,6}(?:[ \t]|\n|$)",                                      # ATX heading
    r"(?:=+|-+)[ \t]*(?:\n|$)",                                   # setext underline
    r"(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})(?:\n|$)",  # thematic break
    r"<(?:!--|\?|!\[CDATA\[|![A-Za-z])",                          # HTML types 2 to 5
    r"(?i:<(?:script|pre|style|textarea)(?:[ \t>]|\n|$))",        # HTML type 1
    rf"(?i:</?(?:{_HTML_BLOCK_TAGS})(?:[ \t>]|/>|\n|$))",         # HTML type 6
))
# A GitHub Flavored Markdown table (GFM spec 0.29, section 4.10) is the one block outside
# CommonMark that GFM renderers let interrupt a paragraph (bug-0132). It starts at a header
# row, which is any line directly followed by a delimiter row: cells of dashes, each with an
# optional colon at either end, split by at least one pipe (a pipeless "---" is a setext
# underline, above). A `|` in prose with no delimiter row under it is paragraph text, so a
# line that merely starts with `|` is still a wrap. Cell counts are not compared.
_TABLE_CELL = r"[ \t]*:?-+:?[ \t]*"
_TABLE_DELIMITER = (rf"(?=[^\n]*\|)\|?(?:{_TABLE_CELL}\|)*{_TABLE_CELL}\|?[ \t]*(?:\n|$)")
# A guard outside a blockquote also ends at a quote line. One inside a quote wraps onto the
# quote's next line, so there the markers are skipped and the other block starts still count.
_GUARD_STOP = (rf"\n[ \t]*(?:>|{_BLOCK_START}|{_TABLE_DELIMITER}"
               rf"|[^\n]+\n[ \t]*{_TABLE_DELIMITER})")
_QUOTED_GUARD_STOP = (rf"\n(?:[ \t]*>)*[ \t]*(?:{_BLOCK_START}|{_TABLE_DELIMITER}"
                      rf"|[^\n]+\n(?:[ \t]*>)*[ \t]*{_TABLE_DELIMITER})")
_GUARD_OPEN = (r"\bIf\s+`([a-z0-9][a-z0-9-]*)`\s+is\s+installed,\s+read\s+and\s+follow"
               r"\s+its?\b")
GUARD_OPEN_RE = re.compile(
    _GUARD_OPEN + rf"((?:(?!{_GUARD_STOP})[^.;])*)(;\s*otherwise\b)?")
QUOTED_GUARD_OPEN_RE = re.compile(
    _GUARD_OPEN + rf"((?:(?!{_QUOTED_GUARD_STOP})[^.;])*)(;\s*otherwise\b)?")


def guard_matches(text: str):
    """Each guard opening in `text`, read to the end of its sentence.

    A guard on a blockquote line is re-read with `QUOTED_GUARD_OPEN_RE`, so its sentence
    may wrap onto the quote's next line but still ends at a block start inside the quote.
    """
    for m in GUARD_OPEN_RE.finditer(text):
        line = text[text.rfind("\n", 0, m.start()) + 1:m.start()]
        if re.match(r"[ \t]*>", line):
            m = QUOTED_GUARD_OPEN_RE.match(text, m.start())
        yield m


def guards_load_of(text: str, name: str) -> bool:
    """Whether `text` loads `name` with the complete guarded sentence, outside a literal.

    The one way a shipped skill may compose a draft (R2-3), so it also satisfies a
    draft's "Composed by" claim, which would otherwise demand the link S-030 forbids.
    """
    ranges = literal_ranges(text)
    return any(m.group(1) == name and m.group(3) is not None
               and not any(a <= m.start() < b for a, b in ranges)
               for m in guard_matches(text))


def check_draft_references(skill_texts: dict, errors: list, warnings: list) -> None:
    """A shipped skill links no draft, and loads one by name only behind the guard.

    The guarded sentence, "If `x` is installed, read and follow it; otherwise ...", is
    accepted and draws no install edge, since `install.py` and `build-adapters.py` follow
    relative links only. An unguarded "read and follow `x`" of a draft warns: it reads
    as a load that cannot fail, and fails wherever the draft was not installed.

    A draft's own loads are not checked, by decision at the round 2 close (plan item (m)):
    a draft reaches an adopter only with `--include-drafts`, and this check applies to it
    from the day it is promoted (AGENTS.md section 5).
    """
    drafts = {n for n, text in skill_texts.items() if is_draft_text(text)}
    for name in sorted(skill_texts):
        if name in drafts:
            continue
        text = skill_texts[name]
        for ref in sorted(sibling_edges(text) & drafts):
            errors.append(f"{name}/SKILL.md: links the draft {ref!r} as ../{ref}/SKILL.md, "
                          f"an install edge to a skill a default install does not place; "
                          f"name it in backticks, or load it with the guarded form "
                          f"'If `{ref}` is installed, read and follow it; otherwise ...'")
        ranges = literal_ranges(text)
        for m in guard_matches(text):
            ref = m.group(1)
            if (ref in drafts and m.group(3) is None
                    and not any(a <= m.start() < b for a, b in ranges)):
                warnings.append(f"{name}/SKILL.md: guards the draft {ref!r} with no "
                                f"'; otherwise' clause in the same sentence; say what to do "
                                f"when it is not installed")
        for m in UNGUARDED_LOAD_RE.finditer(text):
            ref = m.group(1) or m.group(2)
            if ref in drafts and not any(a <= m.start() < b for a, b in ranges):
                warnings.append(f"{name}/SKILL.md: tells the agent to read and follow the "
                                f"draft {ref!r} with no guard; write 'If `{ref}` is "
                                f"installed, read and follow it; otherwise ...'")


# A draft that nobody has run goes stale (maintainer decision D1, feat-0103): after this
# many days with no dogfood record naming it, the validator says so. A warning, never an
# error: whether to promote, keep or drop it is a person's call.
DRAFT_EXPIRY_DAYS = 90
# Where a dogfood record lives, as the messages say it; dogfood_text() applies it.
DOGFOOD_GLOB = "docs/reviews/ with 'dogfood' in its path"
DRAFTED_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _iso_date(value: str, today):
    """`value` as a date when it is YYYY-MM-DD and not after `today`; else ValueError."""
    if not DRAFTED_RE.match(value):
        raise ValueError(value)
    when = datetime.date.fromisoformat(value)
    if today is not None and when > today:
        raise ValueError(value)
    return when


def drafted_date(skill_md: Path, text: str, today=None):
    """`(date or None, source)`: `metadata.extended`, else `metadata.drafted`, else git.

    `source` says where the date came from, or why there is none, for the message. The
    two fields read the same quoted or unquoted, since `metadata_fields()` strips the
    quotes; a date after `today` is invalid, not a reason to stay silent for years.
    """
    fields = metadata_fields(text)
    extended = fields.get("extended", "")
    if extended:
        # `metadata.extended: "YYYY-MM-DD: <reason>"` restarts the clock from that date
        # (the rule feat-0102 wrote for D1). A value that does not start with a date is
        # reported, never silently honoured.
        head = extended.split(":", 1)[0].strip()
        try:
            return _iso_date(head, today), "metadata.extended"
        except ValueError:
            return None, (f"metadata.extended {extended!r} does not start with a "
                          f"YYYY-MM-DD date that is not in the future")
    value = fields.get("drafted", "")
    if value:
        try:
            return _iso_date(value, today), "metadata.drafted"
        except ValueError:
            return None, (f"metadata.drafted {value!r} is not a YYYY-MM-DD date that is "
                          f"not in the future")
    try:
        # A shallow clone's oldest commit is its boundary, which "adds" every file: its
        # date says when the clone was cut, not when the skill was drafted.
        shallow = subprocess.run(
            ["git", "rev-parse", "--is-shallow-repository"],
            cwd=skill_md.parent, capture_output=True, text=True, timeout=30)
        if shallow.returncode == 0 and shallow.stdout.strip() == "true":
            return None, "unknown (no metadata.drafted, and this is a shallow clone)"
        out = subprocess.run(
            ["git", "log", "--diff-filter=A", "--format=%as", "--", skill_md.name],
            cwd=skill_md.parent, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None, "unknown (no metadata.drafted, and git is unavailable)"
    dates = out.stdout.split()
    if out.returncode != 0 or not dates:
        return None, "unknown (no metadata.drafted, and git has no commit adding it)"
    try:
        return datetime.date.fromisoformat(dates[-1]), "the first git commit adding it"
    except ValueError:
        return None, "unknown (git printed no date)"


def dogfood_text(repo_root: Path) -> str:
    """Every file under `docs/reviews/` whose path below it contains `dogfood`, joined.

    The rule as AGENTS.md defines a dogfood record: no date is required in the path.
    """
    chunks = []
    reviews = repo_root / "docs" / "reviews"
    if not reviews.is_dir():
        return ""
    for f in sorted(p for p in reviews.rglob("*") if p.is_file()):
        if "dogfood" not in f.relative_to(reviews).as_posix().lower():
            continue
        try:
            chunks.append(f.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            continue
    return "\n".join(chunks)


def names_skill(text: str, name: str) -> bool:
    """A record names a skill as `` `name` ``, `[name]`, or `name/SKILL.md`.

    AGENTS.md section 7's wording, and the same rule as `run-checks.py`'s listing gate
    (`_skillmeta.names_skill`). Not a bare word: a draft called `plan` is not named by
    every record that uses the word "plan". Nor part of a longer name, so
    `orchestrate-lite/SKILL.md` does not name `orchestrate`.
    """
    return _names_skill(text, name)


def check_draft_expiry(skills_dir: Path, skill_texts: dict, repo_root: Path,
                       warnings: list, today=None) -> None:
    """Warn on each draft older than DRAFT_EXPIRY_DAYS that no dogfood record names."""
    today = today or datetime.date.today()
    record = dogfood_text(repo_root)
    for name in sorted(skill_texts):
        text = skill_texts[name]
        if not is_draft_text(text) or names_skill(record, name):
            continue
        when, source = drafted_date(skills_dir / name / "SKILL.md", text, today)
        if when is None:
            warnings.append(f"{name}/SKILL.md: a draft no file under {DOGFOOD_GLOB} names, "
                            f"drafted {source}; the {DRAFT_EXPIRY_DAYS}-day expiry cannot "
                            f"be checked")
        elif (today - when).days > DRAFT_EXPIRY_DAYS:
            warnings.append(f"{name}/SKILL.md: a draft for {(today - when).days} days "
                            f"(since {when}, from {source}), over {DRAFT_EXPIRY_DAYS}, and "
                            f"no file under {DOGFOOD_GLOB} names it; run it and record the "
                            f"run, promote it, or drop it")


def main(skills_dir: Path = SKILLS_DIR, repo_root: Path | None = None, today=None) -> int:
    if not skills_dir.is_dir():
        print(f"ERROR no skills directory at {skills_dir}")
        return 1

    errors, warnings = [], []
    skills = sorted(p for p in skills_dir.iterdir() if p.is_dir())

    if not skills:
        print(f"No skills found under {_rel(skills_dir)}.")
        return 0

    skill_names = {d.name for d in skills}
    # Everything install.py ships: the skills plus the sibling rules module.
    portable_root = skills_dir.parent.resolve()
    skill_texts: dict = {}
    descriptions: dict = {}
    supporting = {"markdown": 0, "template": 0, "other": 0}
    forbids_em_dashes = house_style_forbids_em_dashes(portable_root / "rules")
    # The three rules with exception lists (chore-0116): their findings are gathered here
    # and reported after the loop, against the lists. `checked` holds every skill the
    # rules actually ran on, so a stale entry is never reported for one they could not.
    excepted_findings = {name: {} for name, _excuses in EXCEPTION_RULES}
    checked: dict = {}

    for d in skills:
        rel = _rel(d)
        skill_md = d / "SKILL.md"
        # Before the SKILL.md checks, and outside every `continue` below them: what a
        # skill ships beside its body is a fact about the directory, so a skill whose
        # frontmatter fails to parse must not silently drop its supporting files from
        # both the checking and the count.
        for kind, n in check_supporting_files(d, skill_names, rel, errors,
                                              portable_root).items():
            supporting[kind] += n
        if not skill_md.is_file():
            errors.append(f"{rel}: no SKILL.md")
            continue
        try:
            text = read_text_utf8(skill_md)
        except NotUTF8 as exc:
            # Reported and skipped, never read past. A body decoded with `errors="ignore"`
            # would validate and install with a quietly mangled description, which is worse
            # than the traceback this replaces (chore-0081).
            errors.append(str(exc))
            continue
        skill_texts[d.name] = text
        fm, body_lines = parse_frontmatter(text)
        if fm is None:
            errors.append(f"{rel}/SKILL.md: no YAML frontmatter")
            continue
        name = fm.get("name", "")
        desc = fm.get("description", "")
        descriptions[d.name] = desc
        if not name:
            errors.append(f"{rel}/SKILL.md: missing `name`")
        elif name != d.name:
            errors.append(f"{rel}/SKILL.md: name {name!r} != directory {d.name!r}")
        if not desc:
            errors.append(f"{rel}/SKILL.md: missing `description`")
        elif len(desc) < MIN_DESC_CHARS:
            warnings.append(f"{rel}/SKILL.md: description looks thin "
                            f"({len(desc)} chars); say what it does and when to use it")
        elif len(desc) > MAX_DESC_CHARS:
            errors.append(f"{rel}/SKILL.md: description is {len(desc)} chars, over the "
                          f"{MAX_DESC_CHARS}-char limit both target harnesses enforce; "
                          f"cut prose that restates the body and keep the trigger phrases")
        elif len(desc) > DESC_ADVISORY_CHARS:
            warnings.append(f"{rel}/SKILL.md: description is {len(desc)} chars, over the "
                            f"{DESC_ADVISORY_CHARS}-char advisory; a crowded skill listing "
                            f"drops long descriptions first, so lead with the key use case")
        # Checked on the parsed value, not the raw line: a block scalar's field line
        # is literally `description: >-`, so a raw-text check would flag the twelve
        # skills that use one (S-020).
        if desc and ("<" in desc or ">" in desc):
            errors.append(f"{rel}/SKILL.md: description contains an angle bracket, which the "
                          f"skill schema both target harnesses enforce rejects; use a plain "
                          f"noun instead of a `<placeholder>` in trigger phrases")
        for key in sorted(set(fm) - ALLOWED_FRONTMATTER_KEYS):
            errors.append(f"{rel}/SKILL.md: frontmatter key {key!r} is not in the skill schema, "
                          f"which rejects an unrecognised property rather than ignoring it; "
                          f"allowed: {', '.join(sorted(ALLOWED_FRONTMATTER_KEYS))}")
        if body_lines > MAX_BODY_LINES:
            warnings.append(f"{rel}/SKILL.md: body is {body_lines} lines "
                            f"(> {MAX_BODY_LINES}); push detail into referenced files")
        checked[d.name] = rel
        for list_name, finding in (
                ("DONE_WHEN_EXCEPTIONS", check_steps_end_on_done_when(text, rel)),
                ("LONG_BODY_EXCEPTIONS", long_body_finding(body_lines, text, rel)),
                ("DRAFTED_EXCEPTIONS", missing_drafted_finding(text, rel))):
            if finding:
                excepted_findings[list_name][d.name] = finding
        check_links(skill_md, text, skill_names, f"{rel}/SKILL.md", errors, portable_root)
        if forbids_em_dashes:
            check_no_em_dashes(skill_md, text, errors)
        check_frontmatter_is_parseable(text, rel, errors)
        check_folded_hyphen_break(text, rel, errors)
        check_declared_shape(text, rel, warnings)
        check_status_contradiction(text, rel, warnings)
        check_invocation(text, fm, rel, errors)

    # Checked once over the whole tree rather than per skill: "no skill references this
    # lens" is a fact about every skill together, and it is the one rule here that reads
    # outside .agents/skills/ to ask that question.
    check_lenses_are_composed(portable_root / "rules", skill_texts, errors)
    # The stronger half of the same question, and a separate function because it is a
    # separate rule with a separate verdict: the one above asks whether anybody composes a
    # lens, this one asks whether everybody composes the ones that say they need it.
    check_universal_lenses_reach_every_skill(portable_root / "rules", skill_texts, errors)
    # What the module costs every session before any skill runs (2026-10 kit refresh).
    check_rules_load_on_demand(portable_root / "rules", errors)
    if forbids_em_dashes and (portable_root / "rules").is_dir():
        for rules_file in sorted((portable_root / "rules").glob("*.md")):
            try:
                check_no_em_dashes(rules_file, read_text_utf8(rules_file), errors)
            except NotUTF8:
                pass  # already reported by check_lenses_are_composed
    # And once over the markdown beside the skills tree, which is a different question
    # about the same files: check_lenses_are_composed asks whether a skill points *at*
    # a lens and never reads a link *out* of one (chore-0058). Deliberately not folded
    # into that function, which skips whenever there is no rules directory, a branch that
    # is correct for the lens rule and would silently drop `.agents/hooks/README.md` here.
    portable = check_portable_markdown(portable_root, skills_dir.resolve(),
                                       skill_names, errors)
    # Three checks over the skills together (feat-0103): who composes whom (R-003),
    # how a shipped skill may name a draft (R2-3), and how long a draft may sit unrun (D1).
    check_composed_by(descriptions, skill_texts, errors)
    apply_exception_lists(excepted_findings, checked, errors)
    check_draft_references(skill_texts, errors, warnings)
    # The expiry needs the repository the skills sit in, for its dogfood records and its
    # git history; a skills directory outside the `.agents/skills` layout has neither.
    if repo_root is None and skills_dir.parent.name == ".agents":
        repo_root = skills_dir.parent.parent
    if repo_root is not None:
        check_draft_expiry(skills_dir, skill_texts, Path(repo_root), warnings, today)

    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")

    print(f"\nChecked {len(skills)} skill(s): "
          f"{len(errors)} error(s), {len(warnings)} warning(s).")
    # A second line rather than a longer first one: the summary above is the shape the
    # contract states and the tests assert, and the supporting-file coverage is a
    # different count answering a different question.
    #
    # The walk beside the skills tree lands on that same second line rather than on a
    # third, and that is a decision rather than a layout preference (chore-0058).
    # `coverage_line()` in scripts/run-checks.py shows one line per gate: the last line
    # of its output containing a digit. For the `lint skills` gate that is already this
    # line, so a third line would take its place and the acceptance command would stop
    # reporting the supporting-file coverage that bug-0045 and chore-0036 put there.
    # Appending keeps every count in the one line that survives, which is what makes the
    # criterion "the run reports how many it checked" true of `validate-skills.py` and of
    # `run-checks.py` at once instead of only the first.
    #
    # The skill count is named here as well as on the line above, and that is the whole
    # of chore-0064 (2026-08-27). The same rule that keeps this line is what discards the
    # one before it, so until now the only line the acceptance command showed for this
    # gate carried no count of the thing the gate is named after: two clean runs, one
    # over 20 skills and one over 21, printed a byte-identical line. It also opened
    # "beside them", whose antecedent was the discarded line, so a reader of
    # `python scripts/run-checks.py` had none. Carrying the count into this line is the
    # one fix of the three available that neither reorders the two lines nor merges
    # them, both of which diverge from the `Output` surface element of
    # docs/spec/validate-skills.md, which fixes their order and their shape.
    print(f"Link-checked {supporting['markdown']} supporting file(s) beside the "
          f"{len(skills)} skill(s) checked; skipped {supporting['template']} "
          f"template(s) whose links are written for another repository and "
          f"{supporting['other']} non-markdown file(s). "
          f"{portable_coverage(portable, portable_root, skills_dir)}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
