---
id: chore-0146
title: Verify a real install and acceptance run of the kit on a Mac
type: chore
status: open
priority: P2
parent: "ROADMAP Campaign A item 11: Ready to share v0.3.0"
depends_on: []
mode: hitl
touched_files:
  - docs/reviews/
created: 2026-12-09
---

## Problem

The "Ready to share: v0.3.0" chain named a real install and acceptance run on a Mac, beyond CI's macOS cells, as one of three install gates. On 2026-12-09 the maintainer said he has no Mac to test on now, and chose to cut v0.3.0 in round 9 with the Mac gate deferred until he has one. This quest keeps the gate on the record so it is not forgotten.

## Scope

**In scope:** a person on a Mac clones the latest release tag, runs `python3 scripts/install.py` for Claude Code, then `python3 scripts/run-checks.py`, opens a Claude Code session in a fresh repository, and asks for one skill by name. The record names the macOS and Python versions, the tag, the commands, their output tails, and anything that failed.

**Out of scope:** Xcode (`chore-0145` researches it); fixing what the run shows, which becomes its own quest.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] `docs/reviews/2026-12-09-dogfood/mac.md` (or a dated successor named in this file) exists with the run's facts.

## Definition of done

- [ ] Acceptance command(s) pass locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id.
