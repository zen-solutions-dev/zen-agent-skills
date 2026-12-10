---
id: bug-0137
title: Fix three small message and error-handling defects round 8's verifier left in install.py and run-checks.py
type: bug
status: done
priority: P2
parent: "ROADMAP Campaign A item 11: Ready to share v0.3.0"
depends_on: []
mode: afk
touched_files:
  - scripts/run-checks.py
  - scripts/install.py
  - tests/test_run_checks.py
  - tests/test_install.py
created: 2026-12-09
---

## Problem

`chore-0140`'s verifier (round 8, 2026-12-09) passed that quest and left three small findings, recorded in round 8's handoff as owed:

1. [`scripts/run-checks.py`](../../scripts/run-checks.py) builds its summary with `skipped =(f", ...` (near line 1104): a dropped space, PEP 8 E225. Cosmetic, but the file is the acceptance command.
2. [`scripts/install.py`](../../scripts/install.py)'s `ManifestWriteError` message (near line 538) always ends "Close whatever holds the file open and run the same command again." That advice fits only a Windows sharing refusal (the `winerror` values the retry loop already recognises). A full disk, a read-only directory or a permission error gets the same advice, which sends the person after a lock that does not exist.
3. `uninstall` (near line 1440) saves the record in a `finally:` block. When a removal raises and the `save_manifest` call in `finally` then raises `ManifestWriteError`, the second exception replaces the first, and `main` prints only the record error. The removal error that started it is lost to the person, although it is the one that explains what is left on disk.

## Scope

**In scope:** the three fixes above, each with a test that fails before it:

1. The missing space.
2. The closing advice of the record-write error depends on the cause: the "close whatever holds the file open" advice only for the retried sharing refusals; for any other `OSError`, advice that names the cause (for example: check the directory is writable and has space) without claiming a lock.
3. When both a removal and the record save fail in `uninstall`, the person sees both: the removal error and the record error, in that order, and the exit code stays 2 (could not run), as `chore-0140` set for a record-write failure.

Tightenings from the adversarial shape read, approved by the maintainer on 2026-12-09:

- Item 2: WinError 5 is in the retry set but also means access denied or a read-only file, so for it the advice names both causes. A test shows a non-retried error gets no "close whatever holds the file open" advice.
- Item 3: raise a `ManifestWriteError` (an `OSError` subclass) whose message leads with the removal error and its target, raised `from` the removal error, so in-process callers and the traceback chain keep it. Pair only `Exception`, never `KeyboardInterrupt`. A removal error alone, with the record saved, behaves exactly as today.

**Out of scope:** any change to which exit code means what; the record format; the retry loop's error list or timing; the R2-10 alias removal (`chore-0142`), which also edits `scripts/install.py` and lands before this quest is briefed.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A test pins each of the three behaviours, committed red before the fix.
- [ ] `python -m pycodestyle --select=E225 scripts/run-checks.py` reports nothing at the summary line, or, where pycodestyle is not installed, the test for item 1 reads the source line.
- [ ] Existing tests still pass, unchanged in intent.

## Definition of done

- [ ] Acceptance command(s) pass locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id.
