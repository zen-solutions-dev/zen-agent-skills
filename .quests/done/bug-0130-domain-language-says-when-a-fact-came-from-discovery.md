---
id: bug-0130
title: Restore domain-language's line saying a fact came from discovery (zen-config S-014)
type: bug
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (round 7 plan, docs/reviews/2026-12-08-kit-r7-plan.md)"
depends_on: []
spec: docs/spec/zen-config.md
scenarios: [S-014]
mode: afk
touched_files:
  - .agents/skills/domain-language/SKILL.md
  - docs/spec/zen-config.conformance.md
  - scripts/check-citations.py
  - tests/
  - .claude-plugin/
created: 2026-12-08
---

## Problem

`zen-config` S-014 says a reader without a fact discovers it and its reply contains one line naming the fact and saying it came from discovery rather than from `docs/agents/zen.md`. `docs/spec/zen-config.conformance.md` records S-014 as Diverged for one cause only: `domain-language` lost that sentence in `feat-0091`'s landing-review fix round (commit `e9775bf`), so a glossary or decision-record place it found by discovery is not stated to have come from discovery. `spec-author`, `new-quest` and `grill` already carry the line.

## Scope

**In scope:** one sentence in `.agents/skills/domain-language/SKILL.md`, worded like its siblings', telling the reader to say, once, which fact it discovered rather than read from the setup file. A new test under `tests/` (the quest names the directory, since the backlog gate fails on a path that does not exist yet) that fails before and passes after (a text test over the skill, mirroring any existing skill-text test in `tests/`). The S-014 row of the conformance matrix, re-audited to Conformed with evidence, and S-014 off the citation audit's exception list in `scripts/check-citations.py` if it is there. Regenerate `.claude-plugin/` with `python scripts/build-adapters.py --marketplace` in the same commit as the skill edit.

**Out of scope:** the spec `docs/spec/zen-config.md` (another child owns it this round); any other skill; S-022 and S-039 rows.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] The new test fails on the commit before the skill edit and passes after.
- [ ] The S-014 row says Conformed, with the sentence quoted as evidence and the commit it was true at.
- [ ] `python scripts/build-adapters.py --marketplace` leaves no diff after the commit.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
