---
id: bug-0138
title: Give advice on every record-write failure, relink a moved checkout's link by its text, and read a UNC link
type: bug
status: done
priority: P2
parent: "ROADMAP Campaign A item 11: Ready to share v0.3.0"
depends_on: []
mode: afk
touched_files:
  - scripts/install.py
  - tests/test_install.py
created: 2026-12-14
---

## Problem

Three defects round 9's verifiers and review left in [`install.py`](../../scripts/install.py), each re-read at `740159d` on 2026-12-14 by an exploration child and spot-checked by the orchestrator:

1. **A record-write failure with no advice.** `save_manifest` creates the record's folder (`MANIFEST.parent.mkdir`, about line 497), the temporary file (`tempfile.mkstemp`, about 498) and writes it (about 501). Only the final replace (`_replace_record`) turns an `OSError` into `ManifestWriteError` with `_record_write_advice`; an `OSError` from the folder, the temporary file or the write propagates bare, so `main()` does not catch it and the person sees a traceback with no advice.
2. **A moved checkout's link is refused.** `_place` (about 1128) compares `target.resolve()` with `src.resolve()`, and `_recorded_link` (about 1227) compares the recorded source's `resolve()` with that. For a dangling link (the old checkout moved, which is exactly when a relink is needed) the two spellings of one path can differ (a Windows 8.3 short name against the long name), so a link the record names is reported as `CONFLICT`. Round 9 fixed the same class for the unedited check (`_link_text_names`, commits `208d402` and `536b496`); `_place`'s relink path does not use it.
3. **A UNC link is never matched.** `_link_text_names` (about 1203) strips a leading `\\?\` from the link's text, so `\\?\UNC\server\share\x` becomes `UNC\server\share\x`, which never equals `\\server\share\x`.

## Scope

**In scope:**

1. Every `OSError` from `save_manifest`'s folder creation, temporary file and write raises `ManifestWriteError`, built the way `_replace_record` builds it (the record's path, the cause, and `_record_write_advice`), and the temporary file is still removed on failure. `main()` then reports it and returns 2, as it does today for a failed replace.
2. `_recorded_link` (or `_place`'s relink path) also accepts a link whose own text names the recorded source, through `_link_text_names`, before or beside the `resolve()` comparison. The record must still name the target: a link whose text names a source the record does not hold stays a `CONFLICT`.
3. `_link_text_names` maps a `\\?\UNC\` prefix to `\\` before it strips `\\?\`.

**Out of scope:** the copy-mode branch of `_place`, any change to the record's format or its readers, `_record_write_advice`'s texts, and every other file. Any wording change in `docs/` is the orchestrator's, after landing.

## Implementation notes

- Read and follow `tdd`: commit the red tests in their own commit before the fix, one test per item at least.
- Model the item 2 test on `RenamedSkillTests.test_a_dangling_link_naming_the_recorded_source_is_unedited` in `tests/test_install.py` (patching `inst.Path.resolve` so one path has two spellings), and keep `ForeignSymlinkTests` passing. Item 1: patch `inst.tempfile.mkstemp` (and separately `Path.mkdir`) to raise `OSError(28, ...)`. Item 3: patch `inst.os.readlink`.
- The fix must not widen what a relink may overwrite beyond the record (the answers to the shape read, carried in the brief, are binding).
- CI's Windows runners use an 8.3 short temp path: run the touched tests once with `TEMP` and `TMP` set to a short path as well.

## The shape read's tightenings (approved by the maintainer, 2026-12-14)

A fresh leaf read this shape on `house-review`'s security axis on 2026-12-14 (verdict: sound with tightenings). The maintainer approved every tightening through the question picker; each is binding:

1. **One entry decides.** The relink is accepted only when one and the same record entry names this target (compared as `_place` already compares targets) and its `source` is what the link's text names. A link whose text names a source that belongs to a different entry stays `CONFLICT` (a test for it).
2. **No `..` in the link's text.** A text holding a `..` component never matches, because `normpath` collapses it lexically while a POSIX kernel resolves it through a linked directory.
3. **Both sides absolute.** The link's text and the recorded `source` must both be absolute paths (`os.path.isabs`); a relative one never matches, so a hand-edited relative `source` cannot either.
4. **Text check first.** In `_recorded_link`, the text check runs before the `points_to is None` guard (a dangling link may resolve to nothing), still gated by item 1.
5. **UNC.** The `\\?\UNC\` prefix is matched case-insensitively and mapped to `\\` before `\\?\` is stripped, only when `os.name == "nt"` (on POSIX a backslash is a filename character).
6. **Cleanup cannot mask the advice.** `temporary` starts as `None`, and the cleanup unlinks only when it is set; a failure of `mkstemp` itself must reach the person as `ManifestWriteError`, not `UnboundLocalError`. If `os.fdopen` fails, the raw handle is closed.
7. **No double wrap.** A `ManifestWriteError` from `_replace_record` passes through unchanged (its `winerror`-based advice kept); only a bare `OSError` is wrapped. Never catch `BaseException` for the wrap, so `KeyboardInterrupt` still passes through.

Accepted as residual, recorded here rather than fixed: on Windows `normcase` folds case, so two paths differing only in case inside an NTFS per-directory case-sensitive folder compare equal.

## Risks and rollback

Item 2 changes which on-disk links `install.py` will rewrite. The guard is that the record still names the target and the link's text names the recorded source. Rollback is reverting the fix commit; the record format does not change.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A red test per item, committed before the fix and failing at its parent for the stated reason.
- [ ] Item 1: with `mkstemp` or `mkdir` raising `OSError`, `save_manifest` raises `ManifestWriteError` naming the record, no temporary file is left, and `main()` returns 2 without a traceback.
- [ ] Item 2: a dangling link whose text names the recorded source returns `relinked`; a link whose text names any other path, another entry's source, a relative path, or a path with a `..` component stays `CONFLICT` (a test for each).
- [ ] Item 1: a failure of `mkstemp` itself raises `ManifestWriteError`, not `UnboundLocalError`; a failure of the final replace keeps `_replace_record`'s message and advice, not wrapped twice.
- [ ] Item 3: `_link_text_names` returns True for `\\?\UNC\srv\share\src` against `\\srv\share\src`, and False against another share.
- [ ] `ForeignSymlinkTests` and `RenamedSkillTests` pass unchanged.
- [ ] The acceptance command passes.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents (by the orchestrator at the round's close).
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` (by the orchestrator at landing).
