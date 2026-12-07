---
id: chore-0124
title: Stop the quest-tracker tests failing on a slow Node start
type: chore
status: done
priority: P2
parent: "ROADMAP Campaign A: broadly shareable (docs/reviews/2026-11-30-kit-r5-plan.md)"
depends_on: [chore-0118]
spec: ""
scenarios: []
external: ""
mode: afk
touched_files:
  - tests/test_quest_tracker.py
created: 2026-11-30
---

## Problem

Two tests in [`test_quest_tracker.py`](../../tests/test_quest_tracker.py) assert that a run finished in under 30 seconds of wall-clock time (`assertLess(... .total_seconds(), 30)`, near lines 793 and 812 at `ca392ac`). One CI cell (Windows, Python 3.11) failed that assertion once in round 4 on a slow Node start, a flake rather than a defect.

## Scope

**In scope:** Find what the 30-second bound is meant to prove (read the tests and the code they exercise), then make the tests prove it without depending on the runner's start-up time: for example, measure from after the process is up, or assert on the behaviour the bound stood for (a timeout firing, a loop ending). Keep the test able to fail: show the new assertion failing on a planted hang.

**Out of scope:** The `quest-tracker` skill's code; any other test file.

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] Neither test asserts a wall-clock bound that includes interpreter or Node start-up.
- [ ] The report shows each changed test failing on a planted hang, then passing.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id (by the orchestrator at landing).
