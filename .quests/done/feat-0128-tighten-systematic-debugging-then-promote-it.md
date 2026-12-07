---
id: feat-0128
title: Tighten systematic-debugging's trial-versus-repair wording and add a sibling-symptoms check, then promote it
type: feat
status: done
priority: P2
parent: "ROADMAP Campaign C #5 systematic-debugging"
depends_on: [feat-0063]
spec: docs/spec/systematic-debugging.md
scenarios: []
mode: afk
touched_files:
  - .agents/skills/systematic-debugging/SKILL.md
  - docs/spec/systematic-debugging.md
  - docs/spec/systematic-debugging.conformance.md
  - scripts/install.py
  - docs/CATALOG.md
  - README.md
  - ROADMAP.md
  - tests/test_validate_skills.py
  - tests/
  - .claude-plugin/
created: 2026-12-07
---

## Problem

`systematic-debugging` has now run twice, the second time (`feat-0063`, 2026-12-07) by a session that did not write it, on a defect it did not choose, with the diagnosis confirmed by a third agent ([run](../../docs/reviews/2026-12-07-dogfood/systematic-debugging-run-2.md), [check](../../docs/reviews/2026-12-07-dogfood/systematic-debugging-run-2-check.md)). The check judged two things worth changing before it ships: step 5's sufficient-condition trial is, in a copy, the fix itself, and the skill does not say where a trial ends and the repair step 8 forbids begins; and nothing in the procedure asks whether the confirmed cause produces other symptoms, which is how the check found four more leaks the run's regression observable missed. The maintainer decided on 2026-12-07: fix the wording first, then promote.

## Scope

**In scope:**

1. In the skill: one sentence at step 5 or step 8 that draws the trial-versus-repair line (a trial is recorded as the single thing varied and its observation; the record carries no patch), and one step or "Done when" clause that asks, once a cause is confirmed, which other inputs the same cause would mis-handle, listed in the record as candidate symptoms, not fixed. Keep the body's length reason true.
2. The spec: an amendment note for these two behaviours, dated, marked pending the maintainer's re-approval per `docs/spec/README.md`, with a scenario each; the conformance matrix updated.
3. Promotion, following `feat-0116`'s precedent (`.quests/done/feat-0116-promote-sitrep-vet-skill-research-and-orchestrate-and-extend-two-draft.md`): remove `status: draft` and `drafted` from its `metadata`, place it in the profiles (`install.py`; recommend `spine` and `all`, say which and why), give `docs/CATALOG.md` its shipped row, update every listing a gate checks (README's skill list if it has one), the `ROADMAP.md` "Current state" bullet's shipped and draft counts and draft list only (derive them with `python scripts/install.py --dry-run`), regenerate the marketplace, and adjust any test that names it as a draft.

**Out of scope:** the guard defect the run diagnosed (`bug-0066`); every other skill; every ROADMAP section other than "Current state"; `CHANGELOG.md` and quest files (the orchestrator's).

## Implementation notes

Test seam: the existing validators and `install.py --dry-run`, as `feat-0116` used them; the skill change is prose, conformed by citation in the matrix. Write files with `newline='\n'`.

## Decisions

- Profiles: `spine` and `all`, not `core`: the router's bug chain is this skill then `tdd`, and its record feeds `new-quest`, the intake of the delivery loop.
- **A premise that turned out false**: `README.md` needed no change; no gate checks a skill list there.

## Risks and rollback

Promotion moves the skill into profiles and in front of adopters, and touches more than one module. Rollback: revert the commit; the skill returns to draft with its profiles.

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] `python scripts/install.py --dry-run` shows `systematic-debugging` placed in its profiles.
- [ ] `python scripts/validate-skills.py` passes, the description budget included.
- [ ] `docs/CATALOG.md` lists it as shipped.
- [ ] The spec carries the amendment note pending re-approval, and its `status` and `approved_digest` are unchanged.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` (by the orchestrator at landing).
