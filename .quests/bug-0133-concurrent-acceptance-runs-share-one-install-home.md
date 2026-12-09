---
id: bug-0133
title: Give each acceptance run its own throwaway install home, so two concurrent runs cannot collide on it
type: bug
status: open
priority: P2
parent: "ROADMAP Campaign G: rollout (round 8 plan, docs/reviews/2026-12-08-kit-r8-plan.md)"
depends_on: []
spec: "docs/spec/cloud-executable.md"
scenarios: [S-004]
mode: afk
touched_files:
  - scripts/run-checks.py
  - tests/test_run_checks.py
  - docs/spec/cloud-executable.md
  - docs/spec/cloud-executable.conformance.md
  - docs/INSTALL.md
created: 2026-12-08
---

## Problem

At the base (`1b797b6`), [`scripts/run-checks.py`](../scripts/run-checks.py) fixes one home for every run:

    THROWAWAY_HOME = "./.tmp/zen-home"

and `gates()` passes it to all three install gates (`install_home = ["--home", THROWAWAY_HOME]`): `install dry run`, `install cycle` (install twice, then `--uninstall` as cleanup), and the one between them. Two acceptance runs started from the same checkout at once (two worktree agents, or an agent and a person) install into, and uninstall from, the same directory. `chore-0135`'s verifier saw `install cycle` fail with `WinError 5` under exactly two concurrent runs on 2026-12-08, and the 2026-12-07 flake that `chore-0133` could not reproduce (diagnosis: `docs/reviews/2026-12-08-test-suite-flake-diagnosis.md`) never trialled this cause.

The path is a contract: [`docs/spec/cloud-executable.md`](../docs/spec/cloud-executable.md)'s Proposed Surface names `./.tmp/zen-home` as the throwaway home, and its S-004 says a run leaves no installation behind.

## Scope

**In scope:**

- Each run of `run-checks.py` uses its own home **beneath** `./.tmp/zen-home/`, created atomically (`tempfile.mkdtemp(dir=...)`, so two runs in the same second still differ), used by all three install gates of that run, and removed when the run ends whether its gates passed or failed. Removal touches only the directory this run created, never a sibling and never anything outside `./.tmp/zen-home/`.
- Test-first: commit a red test before the fix, in its own commit. The test runs two install cycles against the gate set concurrently (or proves two `gates()` calls name different homes beneath `./.tmp/zen-home/`, plus a test that the run's home is gone after `main()` returns, on pass and on fail).
- A dated amendment note in `docs/spec/cloud-executable.md` under its Proposed Surface's throwaway home row, marked pending the author's re-approval, saying the home is now one directory per run beneath `./.tmp/zen-home/`. Never change the spec's `status` or `approved_digest`.
- The S-004 and throwaway-home rows of `docs/spec/cloud-executable.conformance.md` re-anchored to the new code.
- `docs/INSTALL.md`'s sentence about the throwaway home under `./.tmp/`, if it now misleads.

**Out of scope:** `install.py` itself; any other gate; the hermetic test home (`zen-hermetic-home-`, already per run); the example commands in `docs/ARCHITECTURE.md` and `docs/INSTALL.md` that run `install.py --home ./.tmp/zen-home` by hand (a person's single run is not concurrent).

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A test fails at the base and passes after: two runs' install gates name different homes, each beneath `./.tmp/zen-home/`.
- [ ] A test fails at the base and passes after: the run's own home does not exist once `main()` returns, after a passing and after a failing install gate.
- [ ] A test shows the cleanup removes nothing outside the run's own directory (a sibling directory planted beneath `./.tmp/zen-home/` survives).
- [ ] Two `python scripts/run-checks.py` runs started together from one checkout both pass `install cycle` (record the command and both tails).

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
