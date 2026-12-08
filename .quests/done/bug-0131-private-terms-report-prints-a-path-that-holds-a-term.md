---
id: bug-0131
title: Stop the private terms gate printing, verbatim, a file path that holds a private term
type: bug
status: done
priority: P1
parent: "ROADMAP Campaign G: rollout (round 7 plan, docs/reviews/2026-12-08-kit-r7-plan.md)"
depends_on: []
mode: afk
touched_files:
  - scripts/scan-secrets.py
  - tests/test_scan_secrets.py
created: 2026-12-08
---

## Problem

`private_terms_main` in `scripts/scan-secrets.py` reports a finding as `{rel}: its path holds the private term on line N of the term list` when the term is in the file's path, and as `{rel}:{line}:` when it is in the content. Either way it prints `rel` verbatim. When the path itself holds the private term, the report writes that term into the output, and the gate runs in CI, whose logs are public for this repository: the gate leaks the very term it exists to keep out. Recorded in round 5 (2026-11-30), with no quest until now.

## Scope

**In scope:** a report that never prints a private term: a path holding one is shown with each occurrence of the term masked (or another form that names the file to its owner without the term; choose, and say why in the commit). The content-finding form is covered too when its path holds a term. Tests first, committed red, then the fix.

**Out of scope:** the credential-shape half of `scan-secrets.py`, the term-list format, `run-checks.py`.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A test with a term in a path (and one with a term in both path and content, in a different case from the list's) asserts the term appears nowhere in the gate's output, and fails on the commit before the fix.
- [ ] The output still lets the owner find the file and line.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
