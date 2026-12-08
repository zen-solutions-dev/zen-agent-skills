---
id: chore-0129
title: Record the maintainer's round 6 re-approvals and drop zen-config's stale "(a draft)" labels
type: chore
status: open
priority: P1
parent: "ROADMAP Campaign G: rollout (round 7 plan, docs/reviews/2026-12-08-kit-r7-plan.md)"
depends_on: []
mode: afk
touched_files:
  - docs/spec/zen-config.md
  - docs/spec/systematic-debugging.md
  - docs/spec/sitrep.md
  - docs/spec/orchestrate.md
created: 2026-12-08
---

## Problem

Round 6 left spec amendments marked "pending the author's re-approval". On 2026-12-08 the maintainer, Hans Havlik, re-approved all of them through the round 7 orchestrator's question picker: `zen-config`'s Readers row for `orchestrate` (`integration_prefix`), `systematic-debugging` S-021 and S-022, `sitrep`'s rename text (the base branch), and the close round's amendments to `orchestrate` (S-024's condition, S-032's curly quotes, the push-URL scenario). He also approved doc-sync finding D-003 of round 6: `zen-config`'s Readers table labels `orchestrate` and `sitrep` "(a draft)", though both ship.

## Scope

**In scope:** beside each pending note, record "re-approved by Hans Havlik on 2026-12-08 in the round 7 decision round", in the wording chore-0126 used for round 5 (see `.quests/done/chore-0126-record-round-5-approvals-and-rename-sitreps-base-branch.md` and the notes it left in `docs/spec/sitrep.md`). Drop "(a draft)" from the `orchestrate` and `sitrep` rows of `zen-config`'s Readers table, with a dated note that the maintainer approved it on 2026-12-08 (D-003). Leave any other row's label alone unless its skill ships; a label on a skill that still is a draft stays.

**Out of scope:** any spec's `status` or `approved_digest` (the maintainer records digests himself); any conformance matrix; any skill body; any amendment not in the list above (report one you find as a finding).

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] Every "pending the author's re-approval" note in the four files that belongs to one of the listed amendments now records the 2026-12-08 re-approval; `grep -n "pending" docs/spec/{zen-config,systematic-debugging,sitrep,orchestrate}.md` lists none of them.
- [ ] The `orchestrate` and `sitrep` rows of the Readers table no longer say "(a draft)".
- [ ] No `status:` or `approved_digest:` line changed (`git diff` shows none).

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
