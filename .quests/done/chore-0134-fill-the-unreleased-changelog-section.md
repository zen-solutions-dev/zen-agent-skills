---
id: chore-0134
title: Fill CHANGELOG's empty Unreleased section with what developer carries since v0.2.0
type: chore
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (round 7 plan, docs/reviews/2026-12-08-kit-r7-plan.md)"
depends_on: []
mode: afk
touched_files:
  - CHANGELOG.md
created: 2026-12-08
---

## Problem

`CHANGELOG.md`'s `### Unreleased` section under `## Releases` is empty, though `origin/developer` carries rounds 3 to 6 and the 2026-12-01 research refresh since the `v0.2.0` tag. The next release needs it written before the maintainer cuts it (`docs/RELEASING.md`).

## Scope

**In scope:** a summary under `### Unreleased`, in the shape of the `v0.2.0` entry below it: per round, what it shipped (skills promoted, new gates, notable fixes), linking the round's plan in `docs/reviews/` and naming quests by id. Derive it from the task log in the same file and `git log v0.2.0..origin/developer --first-parent`, measured at a named commit, never from memory. Also report (do not fix) any stale sentence you meet in the v0.2.0 entry, such as one saying it is not yet a version.

**Out of scope:** the task log section, `VERSION`, tags, `docs/RELEASING.md`, any other file.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] `### Unreleased` is no longer empty and names the commit it was measured at.
- [ ] Every quest id it names exists under `.quests/done/`.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
