---
id: chore-0138
title: Silence the observatory server's aborted-connection traceback, time two claim-age subtests, and test the citation audit's .checks exclusion
type: chore
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (round 8 plan, docs/reviews/2026-12-08-kit-r8-plan.md)"
depends_on: []
mode: afk
touched_files:
  - scripts/observatory/serve.py
  - tests/test_observatory_serve.py
  - tests/test_orchestrate_claim.py
  - tests/test_check_citations.py
created: 2026-12-08
---

## Problem

Three small items from round 7's owed list, each re-read at the base (`1b797b6`):

1. **Noise traceback.** The test suite prints `ConnectionAbortedError: [WinError 10053]` from the observatory server when a client closes a connection (`docs/reviews/2026-12-08-test-suite-flake-diagnosis.md`, its remedy 2). [`scripts/observatory/serve.py`](../../scripts/observatory/serve.py)'s event stream already treats a closed client as the normal exit (`except (BrokenPipeError, ConnectionResetError, OSError, ValueError): pass`), but the server's default `handle_error` prints a traceback for a close anywhere else.
2. **Two subtests still assume a fast run.** In `tests/test_orchestrate_claim.py`, `test_s023_age_is_whole_units_never_negative` plants its `2d 3h 5m` and `1d 5m` cases five seconds past a minute boundary (`-(2 * 86400 + 3 * 3600 + 5 * 60) - 5`), so a run slower than 55 seconds between planting and `status` reads the next minute. `chore-0135` timed only the `(-40, "0m")` case.
3. **An exclusion nothing tests.** [`scripts/check-citations.py`](../../scripts/check-citations.py) adds `.checks` to `UNINDEXED` (`chore-0135`), and no test in `tests/test_check_citations.py` would fail if it were removed.

## Scope

**In scope:**

1. Override `handle_error` on `ObservatoryServer` to swallow exactly `ConnectionAbortedError`, `ConnectionResetError` and `BrokenPipeError`, read from `sys.exc_info()`, and defer to the default for anything else (never a broad `OSError`, which would hide a store read failure). The test calls `handle_error` directly inside an `except` block, for each of the three errors (nothing on captured standard error) and for a `RuntimeError` (still reported), so it is deterministic on every operating system.
2. Time the two cases as `chore-0135` timed the `-40` case, so each asserts the age the measured span allows; a fast run still reads exactly `2d 3h 5m` and `1d 5m`. `_assert_whole_minutes_within` requires `^\d+m$`, so parse the canonical `Nd Nh Nm` form strictly and bound its total minutes; never widen the format check.
3. A test, over a fixture root with a planted `.checks/` file (never the real repository's `.checks/`, which concurrent runs write to), that the file is not indexed, which fails if `.checks` is dropped from `UNINDEXED`.

Test-first where a test can fail at the base (items 1 and 3), the red tests committed before the fix.

**Out of scope:** any other observatory behaviour; the S-023 contract; any other check in `check-citations.py`.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] Item 1's test fails at the base on every operating system, by calling `handle_error` directly, and passes after.
- [ ] Item 2: with a pinned 61-second delay between planting and `status` (a temporary local trial, not committed), both cases pass; record the trial command and its tail.
- [ ] Item 3's test passes, and fails with `.checks` removed from `UNINDEXED` (record that mutation).

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
