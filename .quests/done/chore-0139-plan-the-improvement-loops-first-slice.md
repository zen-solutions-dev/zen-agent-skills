---
id: chore-0139
title: Plan the daily improvement loop's first slice (one run by hand) with the maintainer
type: chore
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (round 8 plan, docs/reviews/2026-12-08-kit-r8-plan.md)"
depends_on: []
mode: hitl
touched_files:
  - docs/reviews/
  - .quests/.scaffold.json
created: 2026-12-08
---

## Problem

Plan F1 (`docs/reviews/2026-11-25-plan-f1-improvement-loop.md`) has all four of its questions answered (round 7, 2026-12-08): this repository first, a claude.ai scheduled task, the maintainer merges every loop pull request for two weeks, daily with at most one open. Its "Smallest first slice" starts with **one run by hand, no schedule**, plus a short reference holding the loop's brief, brakes and report. Nobody has decomposed that slice into buildable quests, and its remaining decisions (where the reference lives, how a run picks its one candidate, what stops it) are the maintainer's.

## Scope

**In scope:** a dated slice plan in `docs/reviews/` written by the round 8 orchestrator with the maintainer, through the question picker: the slice's quests (ids reserved, `touched_files`, acceptance), each one's door under `A8` guard 2, and the maintainer's recorded answers. Planning only.

**Out of scope:** building the reference, running the loop, scheduling anything, changing `merge_policy`.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] The slice plan exists in `docs/reviews/`, linked from the reviews index and from Plan F1.
- [ ] Every question it asks carries the maintainer's dated answer, or is listed as owed.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator; changelog line by the orchestrator.
