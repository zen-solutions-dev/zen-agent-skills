---
id: chore-0133
title: Diagnose the test suite gate that failed once under concurrent load on 2026-12-07
type: chore
status: open
priority: P2
parent: "ROADMAP Campaign G: rollout (round 7 plan, docs/reviews/2026-12-08-kit-r7-plan.md)"
depends_on: []
mode: afk
touched_files:
  - docs/reviews/
created: 2026-12-08
---

## Problem

During round 6 (2026-12-07) one run of the `test suite` gate of `python scripts/run-checks.py` failed while several worktree children ran the acceptance command at once; it passed on re-run and the failing test was not captured. A flake in the acceptance command makes every verdict weaker.

## Scope

**In scope:** read and follow the `systematic-debugging` skill: build a red command that reproduces the failure under concurrent load (for example several `python -m unittest` runs of the suite at once, from separate worktrees or temp copies inside your own worktree), localize it, and return its verdict. Write the diagnosis record at `docs/reviews/2026-12-08-test-suite-flake-diagnosis.md` (a new file; `touched_files` names its directory, since the backlog gate fails on a path that does not exist yet), with the red command, the runs, the cause or the evidence that none was found, and a proposed fix with its test.

**Out of scope:** editing any tracked file but the diagnosis record. The fix, if one is found, becomes its own quest in this round.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] The record exists, names the red command exactly as run and its verbatim output, and ends in one of systematic-debugging's three verdicts.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
