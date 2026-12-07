---
id: bug-0066
title: Stop the guard-sentence check borrowing a later "; otherwise" across a heading or other block boundary
type: bug
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (round 6 plan, docs/reviews/2026-12-07-kit-r6-plan.md)"
depends_on: []
spec: docs/spec/validate-skills.md
scenarios: [S-030]
mode: afk
touched_files:
  - scripts/validate-skills.py
  - tests/test_validate_skills_composition.py
  - docs/spec/validate-skills.conformance.md
created: 2026-12-07
---

## Problem

[`scripts/validate-skills.py`](../../scripts/validate-skills.py) checks that a shipped skill loads a draft sibling only behind the guarded form AGENTS.md section 5 defines ("If `<name>` is installed, read and follow it ...; otherwise ..."). `_GUARD_STOP` ends a guard's sentence only at a blank line, a list item or a fence line, so `GUARD_OPEN_RE` reads a guard with no fallback of its own as running on into the next block and takes that block's "; otherwise" as its fallback. Then `check_draft_references` gives no warning, and `guards_load_of` lets the borrowed guard satisfy a draft's "Composed by" claim (S-030).

Diagnosed by an independent `systematic-debugging` run and confirmed by a separate checker on 2026-12-07: [the run record](../../docs/reviews/2026-12-07-dogfood/systematic-debugging-run-2.md) (an ATX heading directly under the guard line) and [the check](../../docs/reviews/2026-12-07-dogfood/systematic-debugging-run-2-check.md), which found the same leak through a setext underline, a blockquote line, a thematic break (`***`, `___`, `---`) and an HTML block start. The kit's own skills trip none of them today; the defect is latent.

## Scope

**In scope:** add every block boundary the check names to `_GUARD_STOP` (ATX heading, setext underline, blockquote, thematic break, HTML block start), test first with `tdd`: one test per boundary in `tests/test_validate_skills_composition.py` (the `GuardedLoadTests` area), each watched failing, plus a control that a guard wrapping across ordinary lines still finds its own "; otherwise" (the "may wrap across lines" contract). Update the S-030 row of `docs/spec/validate-skills.conformance.md` with the new evidence.

**Out of scope:** the guard wording rule itself; `UNGUARDED_LOAD_RE`; any skill text; the `systematic-debugging` skill; `tests/test_validate_skills.py` (another child owns it this round).

## Implementation notes

Test seam: `main()` or `check_draft_references()` over a temporary skills tree, the seam `GuardedLoadTests` already uses. Do not use `[^.;#]` as the fix: the checker showed it gives false warnings on "issue #12" and `#hashtag`. Write files with `newline='\n'`.

## Decisions

- **A seam left open deliberately**: a GFM table straight after a guard still leaks; CommonMark does not let a table interrupt a paragraph, and the quest named CommonMark's boundaries. Latent in the kit; a follow-up if a renderer-specific rule is wanted.
- Beyond the quest's text, disclosed and verified: `guard_matches()` and `QUOTED_GUARD_OPEN_RE` re-read a guard that starts inside a blockquote, so the new blockquote stop keeps the "may wrap across lines" contract.

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] One test per boundary (five), each watched failing before the change.
- [ ] The wrap-across-lines control passes before and after.
- [ ] `python scripts/validate-skills.py` reports 0 errors and 0 warnings on the kit, as before.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` (by the orchestrator at landing).
