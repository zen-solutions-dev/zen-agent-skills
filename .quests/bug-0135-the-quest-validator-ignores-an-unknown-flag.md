---
id: bug-0135
title: Refuse an unknown flag in the quest validator instead of running a silently weaker check
type: bug
status: open
priority: P2
parent: "ROADMAP Campaign G: rollout (round 8 plan, docs/reviews/2026-12-08-kit-r8-plan.md)"
depends_on: []
mode: afk
touched_files:
  - .quests/validate.py
  - .agents/skills/init-worktracking/templates/validate.py
  - .claude-plugin/
  - tests/test_quests_validate.py
created: 2026-12-08
---

## Problem

At the base (`1b797b6`), [`.quests/validate.py`](validate.py)'s `main()` reads its options by membership:

    strict = "--strict" in args

and ignores every other argument. `python .quests/validate.py --strcit` (a typo) exits 0 after a non-strict run, so a mistyped CI step or pre-PR check passes while checking less than it says. Measured 2026-12-08: `python .quests/validate.py --bogus` exits 0. The same file ships as `.agents/skills/init-worktracking/templates/validate.py`, and a test holds the two copies' executable code identical.

## Scope

**In scope:** any argument other than `--strict`, or `--links` followed by its globs, makes `main()` print one `could not run:` line naming the unknown argument and the accepted ones, and exit 2, the convention `scripts/scan-secrets.py` already uses. Both copies changed identically; the marketplace regenerated with `python scripts/build-adapters.py --marketplace`. Test-first, the red test committed on its own before the fix.

**Out of scope:** `--links`'s own glob handling; any rule the validator checks; any new option.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A test fails at the base and passes after: `main(["--bogus"])` returns 2 and names `--bogus`.
- [ ] A test: `main([])`, `main(["--strict"])` and `main(["--links", "<glob>"])` behave as at the base.
- [ ] The two copies' executable code is still identical (the existing test passes).

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
