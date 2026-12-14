---
id: bug-0138
title: Give advice on every record-write failure, relink a moved checkout's link by its text, and read a UNC link
type: bug
status: open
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

Three defects round 9's verifiers and review left in [`install.py`](../scripts/install.py), each re-read at `740159d` on 2026-12-14 by an exploration child and spot-checked by the orchestrator:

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

## Risks and rollback

Item 2 changes which on-disk links `install.py` will rewrite. The guard is that the record still names the target and the link's text names the recorded source. Rollback is reverting the fix commit; the record format does not change.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A red test per item, committed before the fix and failing at its parent for the stated reason.
- [ ] Item 1: with `mkstemp` or `mkdir` raising `OSError`, `save_manifest` raises `ManifestWriteError` naming the record, no temporary file is left, and `main()` returns 2 without a traceback.
- [ ] Item 2: a dangling link whose text names the recorded source returns `relinked`; a link whose text names any other path stays `CONFLICT` (a test for each).
- [ ] Item 3: `_link_text_names` returns True for `\\?\UNC\srv\share\src` against `\\srv\share\src`, and False against another share.
- [ ] `ForeignSymlinkTests` and `RenamedSkillTests` pass unchanged.
- [ ] The acceptance command passes.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents (by the orchestrator at the round's close).
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` (by the orchestrator at landing).
