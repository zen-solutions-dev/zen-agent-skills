---
id: chore-0123
title: Add the private-terms and release-metadata gates, and print the commit a release tag will name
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
  - scripts/run-checks.py
  - scripts/scan-secrets.py
  - scripts/release.py
  - tests/test_run_checks.py
  - tests/test_scan_secrets.py
  - tests/test_release.py
created: 2026-11-30
---

## Problem

Three gaps, the first two from the round 2 retro ([report](../../docs/reviews/2026-11-25-retro-marjana-r2.md)), approved by the maintainer on 2026-11-30:

- **`R-304`**: private repository names and account details reached a public branch three times in round 2, though a written rule forbade them. The secret scan checks fixed-prefix token shapes only.
- **`R-305`**: [`release.py`](../../scripts/release.py) `--check` decides whether `VERSION` has a matching `CHANGELOG.md` section, but no gate runs it.
- **A seam recorded in round 4**: `release.py` prints `git tag -a vX.Y.Z -m ...` with no commit, so the tag lands on whatever `HEAD` is when the person runs it, not necessarily the release commit.

## Scope

**In scope:** Test first:

1. `R-304` as written: a "private terms" check reading a term list from a file never committed (the path in `ZEN_PRIVATE_TERMS`, else `~/.config/zen/private-terms`), one literal per line; fail on any tracked file containing one, printing the file and line and the term's line number in the list, never the term. With no list, report `not checked: no term list` and pass. Wire it into `run-checks.py`. Show it failing on a planted term in a test.
2. `R-305` as written: a "release metadata" gate in `run-checks.py` running `release.py --check`, with a test that a `VERSION` with no changelog section fails.
3. `release.py` prints the tag command naming the commit it means (`git tag -a vX.Y.Z <sha> -m ...`), with a test.

**Out of scope:** Writing any real term list, or any private name, into the repository or the tests (use invented terms); `CONTRIBUTING.md` (pass its one line under Notes for integration); changing `VERSION` or `CHANGELOG.md`.

## Implementation notes

- Decide whether the release gate belongs to the documentation-only scope or the full one in `_change_scope.py`'s terms, and say why.
- The gate count in AGENTS.md ("13 gates" in the round brief) will change; report the new count.

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] Tests: absent term list passes with the notice; clean tree passes; a planted term fails without printing it.
- [ ] A test shows the release gate failing on a `VERSION` with no changelog section.
- [ ] A test shows `release.py`'s printed tag command names a commit.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id (by the orchestrator at landing).
