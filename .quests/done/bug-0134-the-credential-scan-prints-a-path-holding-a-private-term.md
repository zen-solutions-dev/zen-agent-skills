---
id: bug-0134
title: Mask a private term in the file path the credential scan prints, as the private terms gate already does
type: bug
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (round 8 plan, docs/reviews/2026-12-08-kit-r8-plan.md)"
depends_on: []
mode: afk
touched_files:
  - scripts/scan-secrets.py
  - tests/test_scan_secrets.py
  - tests/test_undecodable_names.py
created: 2026-12-08
---

## Problem

At the base (`1b797b6`), the credential half of [`scripts/scan-secrets.py`](../../scripts/scan-secrets.py) (`main()`, run by the `secret scan` gate) writes every finding with its repository path verbatim:

    out.write(f"{rel}:{line}: looks like a {kind}. Remove it and rotate the credential; "

The private terms half (`private_terms_main()`, `mask_terms()`, `bug-0131`) already masks a private term wherever it would print one, including in a path, so the owner can still follow it. A credential found in a file whose path holds a private term (a directory named after a client, say) therefore prints that term into a public CI log through the other gate.

## Scope

**In scope:**

- When a private term list is available (the same `term_list()` source the private terms half reads), the credential half masks each term in the paths it prints, and in its `could not run:` text, with the same `mask_terms()` placeholder (casefold and substring, exactly as the other half does). Paths are slash-normalised, so a term holding `\` never matches; say so in a comment, as a limit both halves share.
- The list is read only when there is at least one finding or a could-not-run line to print, so a broken list cannot disturb a clean run.
- With no list configured, behaviour is unchanged and silent (a list is optional). With a list configured but unreadable (`CannotRun`), each finding is still reported with its line and kind, its path is withheld with a stated reason (reusing `CannotRun`'s message, which names the source, never a path), and the exit code is as it would be with the path shown.
- Every existing test calls `main()` with an injected `env={}` and a fixture home, so no test reads a real term list.
- Test-first, the red test committed on its own before the fix.

**Out of scope:** what the credential half detects; the private terms half; the summary line's counts; `run-checks.py`.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A test fails at the base and passes after: a credential planted in a file whose path holds a listed private term is reported with the term masked, and the term appears nowhere in the output.
- [ ] A test: with no term list, a finding's path prints verbatim and the exit code is unchanged.
- [ ] A test: an unreadable or malformed term list does not stop the credential half reporting its findings, prints no finding's path verbatim, and does not print the list's contents.
- [ ] A test: a private term in the text of a could-not-run error is masked.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
