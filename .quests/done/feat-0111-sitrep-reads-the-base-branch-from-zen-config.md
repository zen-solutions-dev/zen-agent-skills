---
id: feat-0111
title: Have sitrep fall back to zen-config's base_branch for its integration branch
type: feat
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (docs/reviews/2026-11-25-rollout-first-adopter.md, finding 8)"
depends_on: [chore-0118]
spec: docs/spec/sitrep.md
scenarios: [S-039, S-043, S-044, S-045, S-046, S-047, S-048, S-049]
external: ""
mode: hitl
touched_files:
  - docs/spec/sitrep.md
  - docs/spec/sitrep.conformance.md
  - .agents/skills/sitrep/scripts/sitrep.py
  - .agents/skills/sitrep/SKILL.md
  - tests/
created: 2026-11-25
---

## Problem

`sitrep` chooses its integration branch from `.sitrep.json`, else `origin`'s default branch, else `main` ([`docs/spec/sitrep.md`](../../docs/spec/sitrep.md), the configuration table). A repository configured for the kit already says where its work lands, in the `base_branch` key of `docs/agents/zen.md`'s `zen-config` block ([`docs/spec/zen-config.md`](../../docs/spec/zen-config.md)). So every adopter whose base is not its default branch has to say the same thing twice. This kit is one (`chore-0122` adds its `.sitrep.json` meanwhile).

## Scope

**In scope:** An amendment to the sitrep spec: the order becomes `.sitrep.json`, then `zen-config`'s `base_branch`, then `origin`'s default branch, then `main`, with a scenario for each step it adds and the tier the figure earns. Then, once the maintainer approves the amended spec, the build, test first, and the conformance matrix updated.

**Out of scope:** Building before the amendment is approved. Any other sitrep change.

## Open question

Approve the amendment's order (`.sitrep.json` first, then `zen-config`), or should `zen-config` win over `.sitrep.json`? Recommended: `.sitrep.json` first, because it is sitrep's own file and the more specific one.

## Decision

2026-11-30, the maintainer, in the round 5 decision round: `.sitrep.json` first, then `zen-config`'s `base_branch`, then `origin`'s default branch, then `main`, the recommended order. The order is settled; the amended spec text still needs the maintainer's re-approval in round 5's pull request, so the build child writes the amendment marked pending re-approval and builds against it.

2026-12-07, the maintainer, in the round 6 decision round ([the round 6 plan](../../docs/reviews/2026-12-07-kit-r6-plan.md)): the amendment S-043 to S-049 and its three behaviour choices re-approved (`base_branch: none` means no integration branch; a `base_branch` naming no branch is reported, then discovery follows; `origin/<name>` is tried before the local branch). The figure's rename to "base branch", decided the same day, is `chore-0126`'s.

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] The spec carries the new order and scenarios, approved by the maintainer.
- [ ] The tests tagged with the new scenario ids pass.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
