---
id: chore-0135
title: Keep a failing gate's full output in a file, and drop the 19-second wall-clock assumption from the claim-age test
type: chore
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (round 7 plan, docs/reviews/2026-12-08-kit-r7-plan.md)"
depends_on: []
mode: afk
touched_files:
  - scripts/run-checks.py
  - tests/test_run_checks.py
  - tests/test_orchestrate_claim.py
  - .gitignore
created: 2026-12-08
---

## Problem

`chore-0133` (diagnosis record `docs/reviews/2026-12-08-test-suite-flake-diagnosis.md`) could not reproduce the `test suite` gate failure of 2026-12-07: eleven concurrent hermetic runs passed. Two things would have made it diagnosable. First, nobody kept the failing gate's output, though `run-checks.py` printed it, so the next failure must leave a file behind. Second, the `(-40, "0m")` subtest of `test_s023_age_is_whole_units_never_negative` in `tests/test_orchestrate_claim.py` passes only if the run between planting the claim and reading its age takes under about 19 seconds; the diagnosis made it fail at 22.6 seconds with a pinned sleep. That is a real wall-clock bound under load, even if it was not the 2026-12-07 failure.

## Scope

**In scope:** (1) `run-checks.py` writes each failed or could-not-run gate's full output to a file under a gitignored directory (choose the name, for example `.checks/`) and prints that path beside the gate's result; a passing gate writes nothing; a stale file from an earlier run never passes for a fresh one. (2) The s023 `(-40, "0m")` subtest asserts what S-023 says (age is whole units and never negative) without depending on how long the run takes. Tests first, committed red, then the change. If a spec under `docs/spec/` describes `run-checks.py`'s output (search for it, for example `cloud-executable.md`), the change must not contradict it; report any such text as a finding rather than editing the spec.

**Out of scope:** the observatory server's noise traceback (`scripts/observatory/serve.py`), any other gate's behaviour, `DOCS_GATES`, CI workflow files.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A test runs a failing stub gate and finds its output in the named file and the file's path in the report; a test with only passing gates finds no file.
- [ ] The s023 subtest passes with a 25-second sleep inserted between planting the claim and reading its age (shown by the child, not committed).
- [ ] The new directory is gitignored.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
