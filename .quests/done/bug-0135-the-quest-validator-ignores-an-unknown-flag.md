---
id: bug-0135
title: Refuse an unknown flag in the quest validator instead of running a silently weaker check
type: bug
status: done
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

At the base (`1b797b6`), [`.quests/validate.py`](../validate.py)'s `main()` reads its options by membership:

    strict = "--strict" in args

and ignores every other argument. `python .quests/validate.py --strcit` (a typo) exits 0 after a non-strict run, so a mistyped CI step or pre-PR check passes while checking less than it says. Measured 2026-12-08: `python .quests/validate.py --bogus` exits 0. The same file ships as `.agents/skills/init-worktracking/templates/validate.py`, and a test holds the two copies' executable code identical.

## Scope

**In scope:** any argument other than `--strict`, or `--links` followed by its globs, makes `main()` print one `could not run:` line naming the unknown argument (with `!r`, so a newline in it cannot split the line) and the accepted ones, and exit 2, the convention `scripts/scan-secrets.py` already uses. `--strict` together with `--links` is refused the same way (today `--strict` is silently ignored there). `--links` with no globs keeps its base behaviour (exit 1). Hand-parse the arguments: no `argparse`, whose abbreviation matching would accept `--str` and whose option parsing would break a glob starting with `-`. The argument handling is changed identically in both copies, whose `main()` bodies already differ in comments and the ledger call. Both copies changed identically; the marketplace regenerated with `python scripts/build-adapters.py --marketplace`. Test-first, the red test committed on its own before the fix.

**Out of scope:** `--links`'s own glob handling; any rule the validator checks; any new option.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A test fails at the base and passes after: `main(["--bogus"])` returns 2 and names `--bogus`.
- [ ] A test: `main([])`, `main(["--strict"])` and `main(["--links", "<glob>"])` behave as at the base.
- [ ] A test: `main(["--strict", "--links", "*.md"])` returns 2, and `main(["--links"])` still returns 1.
- [ ] The two copies' executable code is still identical (the existing test passes).
- [ ] A note for the changelog line names the break for an adopter whose CI passes another argument.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
