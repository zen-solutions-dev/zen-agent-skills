---
id: chore-0112
title: Plan one shared vocabulary across kit, website and courses (F3)
type: chore
status: done
priority: P2
parent: "Marjana round 2, Phase 3: plans only (docs/reviews/2026-11-25-marjana-r2-plan.md)"
depends_on: []
spec: ""
scenarios: []
external: ""
mode: hitl
touched_files:
  - docs/reviews/2026-11-25-plan-f3-shared-vocabulary.md
  - docs/reviews/README.md
created: 2026-11-25
---

## Problem

Phase 3 of the [round 2 handoff](../../docs/reviews/2026-11-25-round-2-handoff.md) (section 6) asks for one short plan per wider goal, ending in the questions only the maintainer can answer, and says to stop and check in before building any of them. This quest is the plan for F3, one shared vocabulary across the kit, the website and the courses, seeded from `GLOSSARY.md`. Decision F3 said yes. The kit keeps a glossary, but nothing exports it, and the website (G9) is a later session's work.

## Scope

**In scope:** the plan [`docs/reviews/2026-11-25-plan-f3-shared-vocabulary.md`](../../docs/reviews/2026-11-25-plan-f3-shared-vocabulary.md): goal, what exists to build on (with paths), the smallest first slice, risks and one-way doors, a rough size, and the questions for the maintainer, each standing on its own with the recommended option first. Its row in [`docs/reviews/README.md`](../../docs/reviews/README.md).

**Out of scope:** Editing `GLOSSARY.md`, writing an export script, or touching the website repository. Building any slice the plan proposes: that waits on the maintainer's answers and becomes its own quests.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] The plan exists, is under about 120 lines, and ends in a "Questions for the maintainer" section.
- [ ] Every podcast claim in it cites a section of [the podcast extraction](../../docs/reviews/2026-11-25-podcast-extraction.md).
- [ ] `docs/reviews/README.md` lists the plan.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] The maintainer has answered the plan's questions, and the answers are recorded in the plan or the decision record.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id (by the integration owner, `feat-0109`).
