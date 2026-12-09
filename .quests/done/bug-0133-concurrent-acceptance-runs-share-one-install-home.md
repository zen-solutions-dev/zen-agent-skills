---
id: bug-0133
title: Give each acceptance run its own throwaway install home and install record, so two concurrent runs cannot collide
type: bug
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (round 8 plan, docs/reviews/2026-12-08-kit-r8-plan.md)"
depends_on: []
spec: "docs/spec/cloud-executable.md"
scenarios: [S-004]
mode: afk
touched_files:
  - scripts/run-checks.py
  - scripts/install.py
  - tests/test_run_checks.py
  - tests/test_install.py
  - docs/spec/cloud-executable.md
  - docs/spec/cloud-executable.conformance.md
  - docs/spec/install.md
  - docs/spec/install.conformance.md
  - docs/INSTALL.md
created: 2026-12-08
---

## Problem

At the base (`1b797b6`), two acceptance runs started from one checkout at once collide in two places:

1. **One home.** [`scripts/run-checks.py`](../../scripts/run-checks.py) fixes `THROWAWAY_HOME = "./.tmp/zen-home"`, and `gates()` passes it to all three install gates (`install_home = ["--home", THROWAWAY_HOME]`).
2. **One install record.** [`scripts/install.py`](../../scripts/install.py) keeps a single record, `MANIFEST = REPO_ROOT / "scripts" / ".install-manifest.json"`, read at the start of a run and written at its end with no lock, and written non-atomically (`MANIFEST.write_text(...)`). A record that fails to parse is read as empty (`except json.JSONDecodeError: return {"entries": []}`), so a torn write by one run can erase the record of every other installation from that checkout, the person's real one included. Two overlapping runs also drop each other's entries, so a run's second install sees its own targets as unmanaged and reports `CONFLICT`.

`chore-0135`'s verifier saw `install cycle` fail with `WinError 5` under two concurrent runs on 2026-12-08; the 2026-12-07 flake (`docs/reviews/2026-12-08-test-suite-flake-diagnosis.md`) never trialled this cause. The maintainer chose this design on 2026-12-08 after an adversarial read of the first shape found the shared record.

## Scope

**In scope:**

1. **`install.py` gains `--record PATH`**: the install record to read and write instead of `scripts/.install-manifest.json`. With no flag, behaviour is exactly as at the base. Every record write, with or without the flag, is atomic: write a temporary file in the same directory, then `os.replace` it over the record.
2. **`run-checks.py` gives each run its own directory** `REPO_ROOT/.tmp/zen-runs/run-<random>/` (an absolute path, created with `tempfile.mkdtemp(prefix="run-", dir=...)` in `main()`, never in `gates()`), holding that run's home and its record; all three install gates get `--home <dir>/home --record <dir>/record.json`. `gates()` takes the directory as an argument, so a test calling it creates nothing.
3. **Cleanup**, in a `try/finally` in `main()` so an interrupt still cleans up: the `install cycle` gate's uninstall runs first, as now; then `shutil.rmtree` of this run's directory only, with a read-only-bit handler (`onerror` on 3.11, `onexc` on 3.12+) and a short retry on Windows errors 5 and 32, then `(cleanup did not complete)` in the output rather than a crash. Never `ignore_errors=True`; never remove the shared parent `.tmp/zen-runs/` or a sibling, which may belong to a live run. A killed run's leftovers are left alone.
4. **Containment.** Before `mkdtemp` and again before `rmtree`, the resolved run directory must be beneath `REPO_ROOT.resolve() / ".tmp" / "zen-runs"`; otherwise (a symlink or junction there) the install gates report could-not-run and nothing is removed.
5. Test-first, the red tests committed on their own before the fix. Concurrency tests use an injected runner or a temporary record, never the checkout's real record.
6. **Spec amendments**, each a dated note marked pending the author's re-approval; never change `status` or `approved_digest`: `docs/spec/cloud-executable.md`'s Proposed Surface (the throwaway home is now one directory per run beneath `./.tmp/zen-runs/`, holding its own record, and a run never touches the checkout's record); `docs/spec/install.md` (the `--record` flag and the atomic write). Their conformance rows re-anchored.
7. `docs/INSTALL.md`: name `--record` where the flags are listed, and correct any sentence about the gates' throwaway home.

**Out of scope:** any other gate; the hermetic test home (`zen-hermetic-home-`); the hand-run example commands using `--home ./.tmp/zen-home` in `docs/ARCHITECTURE.md` and `docs/INSTALL.md` (a person's single run); a lock on the default record (atomic writes only).

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A test fails at the base and passes after: two runs' install gates name different absolute directories beneath `REPO_ROOT/.tmp/zen-runs/`, each with its own `--home` and `--record`.
- [ ] A test fails at the base and passes after: after `main()` returns, on a passing and on a failing install gate, the run's directory is gone and a sibling planted beneath `.tmp/zen-runs/` survives.
- [ ] A test: `install.py --record <tmp>` reads and writes only that file; with no flag, the default record is used as before.
- [ ] A test: the record write is atomic (a failure injected between write and replace leaves the old record intact and parseable).
- [ ] A test: a symlinked `.tmp/zen-runs` (skipped where the platform cannot create one) makes the install gates report could-not-run and removes nothing.
- [ ] Two `python scripts/run-checks.py` runs started together from one checkout both pass `install cycle`, and the checkout's `scripts/.install-manifest.json` is byte-identical before and after (record the command, both tails, and the two digests).

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
