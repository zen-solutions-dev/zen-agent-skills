---
id: chore-0118
title: Resolve the double-quoted phrases the citation audit only warns on, then make it fail on them
type: chore
status: done
priority: P2
parent: "ROADMAP Campaign A: broadly shareable (docs/reviews/2026-11-30-kit-r5-plan.md)"
depends_on: []
spec: ""
scenarios: []
external: ""
mode: afk
touched_files:
  - scripts/check-citations.py
  - tests/test_check_citations.py
  - docs/spec/
created: 2026-11-30
---

## Problem

[`check-citations.py`](../../scripts/check-citations.py) audits the Evidence cells of every conformance matrix under [`docs/spec/`](../../docs/spec/). For a multi-word double-quoted phrase that resolves in no file its row names, it prints a `WARN` line and passes. When retro `R-004` switched that class on (`feat-0103`, 2026-11-25), 24 phrases were unresolved; the round 2 retro counted 23 at `fcb5419` ([retro report](../../docs/reviews/2026-11-25-retro-marjana-r2.md), `R-307`). A warning cannot stop a fix round from leaving a stale quote behind, which is what happened at `S-044` (`3b1bd22`). Retro `R-307`, approved by the maintainer on 2026-11-30, asks for this quest first in the round, before any child edits a contract. The 24, with their two kinds (attribution and stale), are listed in [the platform dogfood record](../../docs/reviews/2026-11-25-dogfood/platform.md#the-double-quoted-phrase-class-first-run-r-004).

## Scope

**In scope:** Re-measure the unresolved phrases on the current tip. For each one, either correct the Evidence cell so the phrase resolves where its row points (requote the source as it now reads, or point the row at the file that holds it), or, where the phrase is an attribution that cannot resolve by design, reword the cell so it is not a double-quoted citation. Then make an unresolved double-quoted phrase fail the gate, test first.

**Out of scope:** Changing any spec's scenarios or status; any other citation class; any file outside `docs/spec/*.conformance.md`, the audit script and its test.

## Implementation notes

- An Evidence cell is a record of what was true; when the source moved on, quote the source as it is now only if the row's verdict still holds. Where it no longer holds, leave the cell, report the row under Notes for integration, and keep it on an exception list beside the check that only shrinks.
- Keep the existing tests that pin the class (`test_a_stale_double_quoted_phrase_warns_without_failing` becomes a failing-case test under a new name).

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] `python scripts/check-citations.py` prints no `WARN` line for a double-quoted phrase, and exits 1 on a fixture with one stale double-quoted phrase (a test shows it).
- [ ] Any exception list is beside the check, names each row, and is shorter than the 24 measured on 2026-11-25.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id (by the orchestrator at landing).
