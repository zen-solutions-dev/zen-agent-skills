---
id: chore-0116
title: Make the skill limits and a draft's missing drafted date validator errors, each with a shrinking exception list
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
  - scripts/validate-skills.py
  - tests/test_validate_skills.py
  - .agents/skills/agent-observatory/SKILL.md
  - .agents/skills/quest-tracker/SKILL.md
  - .agents/skills/systematic-debugging/SKILL.md
created: 2026-11-30
---

## Problem

Two retro ratchets, both approved, neither built:

- **`R-102`** (round 1 retro, accepted as `B13` on 2026-11-25 and reserved as this quest): the Marjana plan's rule 6 ([plan](../../docs/reviews/2026-11-24-marjana-plan.md), "Slim what you own") asks that every workflow step end with a "Done when" and that no body run over about 250 lines without a one-line reason. [`validate-skills.py`](../../scripts/validate-skills.py) checks neither, so the rule holds only while someone remembers it.
- **`R-306`** (round 2 retro, approved 2026-11-30): draft expiry counts from `metadata.drafted`, else from the first commit of `SKILL.md`, and in a shallow clone (every cloud session) that fallback reads "unknown", so the expiry check cannot fire where rounds run. The retro listed six drafts without the key at `fcb5419`; three of those have since been promoted.

## Scope

**In scope:** In `validate-skills.py`, test first: (a) a draft with no `metadata.drafted` is an error; (b) a skill whose body runs past 250 lines without a one-line reason in its body is an error; (c) a workflow-shape skill with a step that has no "Done when" is an error. Each has an exception list beside its check that only shrinks, seeded with today's offenders. Remove drafts from list (a) by adding `metadata.drafted` with the date of the first commit of their `SKILL.md` from a full clone (`git log --diff-filter=A --format=%cs -- <path>`; say in the report if the clone is shallow).

**Out of scope:** The description length bar (AGENTS.md section 4 keeps it a warning over 700 characters); rewording any skill body to get it off a list; any shipped skill's frontmatter.

## Implementation notes

- Measure the offenders before switching each check on, and put the counts in the report. A check that starts with an empty list still needs a fixture showing it fails.
- "One-line reason" is whatever the existing long bodies already say (for example `orchestrate`'s "This body runs past the kit's 250-line guide because"); decide the detectable form from them and state it in the check's docstring.

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] Each of (a), (b) and (c) has a test that fails without the check, and a test that an exception-listed skill passes.
- [ ] Every draft has `metadata.drafted`, or is on list (a) with a reason.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id (by the orchestrator at landing).
