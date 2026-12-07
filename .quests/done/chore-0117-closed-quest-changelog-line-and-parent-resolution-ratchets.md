---
id: chore-0117
title: Fail on a closed quest with no changelog line and on a parent that resolves nowhere, each with a shrinking exception list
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
  - .quests/validate.py
  - .agents/skills/init-worktracking/templates/validate.py
  - scripts/run-checks.py
  - tests/test_quests_validate.py
  - tests/test_run_checks_changelog.py
created: 2026-11-30
---

## Problem

Two ratchets from the round 1 retro, accepted as `B13` on 2026-11-25 and reserved as this quest (`R-103` and `R-105`, recorded in [the round 2 plan](../../docs/reviews/2026-11-25-marjana-r2-plan.md)):

- **`R-103`**: a quest file under `.quests/done/` whose id appears in no `CHANGELOG.md` line passes every gate, though AGENTS.md section 3 step 5 requires the line. The changelog-line gate `feat-0103` added checks something nearby; find what it checks and what it misses.
- **`R-105`**: a quest's `parent` is free text, and nothing checks that it points at anything (a ROADMAP campaign or chain, or a file that exists).

## Scope

**In scope:** Test first, for each: measure today's offenders, then make the check fail on a new offender, with the existing offenders on an exception list beside the check that only shrinks. Put each check where the nearest existing check already lives (`.quests/validate.py` or the changelog-line gate), and keep `.quests/validate.py` and its template copy under `init-worktracking` identical if the copy is meant to match (check how they relate first, and say).

**Out of scope:** Editing any closed quest file or old changelog line to clear the list; a controlled vocabulary for `parent` (that is `feat-0050`); a new gate in `run-checks.py` (extend an existing one; if you find you need a new gate, stop and say so under Notes for integration, because another child owns `run-checks.py` this round).

## Implementation notes

- Define "resolves" narrowly and write it down in the check: for example, the text names a ROADMAP campaign letter that exists, or contains a relative path that exists. Measure how many current parents each definition would reject before choosing, and report the numbers.
- `scripts/run-checks.py` is in `touched_files` only to read; do not edit it.

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] A test shows a new closed quest without a changelog line fails, and one with the line passes.
- [ ] A test shows a new quest whose `parent` resolves nowhere fails, and an exception-listed one passes.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id (by the orchestrator at landing).
