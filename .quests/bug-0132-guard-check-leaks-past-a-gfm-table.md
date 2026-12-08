---
id: bug-0132
title: Stop the guard-sentence check borrowing a "; otherwise" across a GFM table that follows the guard
type: bug
status: open
priority: P2
parent: "ROADMAP Campaign G: rollout (round 7 plan, docs/reviews/2026-12-08-kit-r7-plan.md)"
depends_on: []
mode: afk
touched_files:
  - scripts/validate-skills.py
  - tests/test_validate_skills_composition.py
  - docs/spec/validate-skills.conformance.md
created: 2026-12-08
---

## Problem

[`bug-0066`](done/bug-0066-guard-check-borrows-otherwise-across-block-boundaries.md) stopped the guarded-draft check in `scripts/validate-skills.py` borrowing a later "; otherwise" across a heading or another block boundary. Its verifier recorded one case still out of scope: a GitHub Flavored Markdown table directly after a guard sentence, with no blank line, still lets the check reach past it. CommonMark does not let a table interrupt a paragraph, but GFM renderers do, so a reader sees a table where the check sees one paragraph.

## Scope

**In scope:** treat a GFM table row (a line starting with `|` once the paragraph has begun, or a delimiter row) as a block boundary for the guard check, test-first with the failing tests committed in their own commit. The S-NNN row of the validate-skills conformance matrix bug-0066 touched, updated.

**Out of scope:** any other Markdown construct, any other check, any skill body.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A test with a guard sentence immediately followed by a table, then an "; otherwise" clause, fails before the fix and passes after.
- [ ] Every bug-0066 test still passes.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
