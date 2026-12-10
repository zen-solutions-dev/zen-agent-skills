---
id: chore-0147
title: Cut v0.3.0 with release.py on the maintainer's go
type: chore
status: open
priority: P2
parent: "ROADMAP Campaign A item 11: Ready to share v0.3.0"
depends_on:
  - chore-0142
  - chore-0143
  - chore-0144
  - chore-0083
mode: hitl
touched_files:
  - VERSION
  - CHANGELOG.md
created: 2026-12-09
---

## Problem

The "Ready to share: v0.3.0" chain ends in a tagged release on `main`, so the kit can be shared without pointing anyone at a branch that keeps changing. On 2026-12-09 the maintainer chose to cut it in round 9, with the Mac install gate (`chore-0146`) deferred.

## Scope

**In scope:** after `chore-0142` (the `R2-10` removal), `chore-0143` (the guide) and the two verified installs have landed, and on the maintainer's explicit go through the question picker: `python scripts/release.py --version 0.3.0` on the round's integration branch, which writes `VERSION` and dates the changelog's release section; then `python scripts/release.py --check`. The tag is the maintainer's: after the maintainer merges the round into `developer` and `developer` into `main`, `python scripts/release.py --tag-command --ref origin/main` prints the command the maintainer runs.

**Out of scope:** pushing any tag; merging into `developer` or `main`; a GitHub release page.

## Acceptance criteria (mechanically verifiable)

    python scripts/release.py --check

- [ ] `VERSION` reads `0.3.0` and the changelog has a dated `0.3.0` section naming the `R2-10` removal as a breaking change.
- [ ] The pull request body carries the tag command and says the Mac gate was deferred.

## Definition of done

- [ ] Acceptance command(s) pass locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id.
