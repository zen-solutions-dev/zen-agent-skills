---
id: chore-0125
title: Write the round 2 retro's approved wording changes into orchestrate, house-review, house-style, new-quest and CONTRIBUTING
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
  - .agents/skills/orchestrate/SKILL.md
  - .agents/skills/orchestrate/references/claude-code.md
  - .agents/skills/house-review/SKILL.md
  - .agents/skills/new-quest/SKILL.md
  - .agents/rules/house-style.md
  - CONTRIBUTING.md
  - AGENTS.md
  - .claude-plugin/
created: 2026-11-30
---

## Problem

The round 2 retro ([report](../../docs/reviews/2026-11-25-retro-marjana-r2.md)) proposed six written-standard and navigation changes, each a two-way door, all approved by the maintainer on 2026-11-30 and none built: `R-308`, `R-309`, `R-310`, `R-311`, `R-312` and `R-313`. Separately, `feat-0110` (round 3) made `.quests/validate.py` accept `touched_files: []` on a `hitl` quest, a person's own step, but [`new-quest`](../../.agents/skills/new-quest/SKILL.md) never says so, so its author keeps inventing a path.

## Scope

**In scope:** Each proposal as its `proposal` and `where` fields say, in the retro report's own words where they fit this kit's house style:

- `R-308`: `orchestrate`, the check-in gate on a one-way door: a fresh leaf reads the proposed shape with `house-review`'s security axis and lists its adversarial cases before the child builds.
- `R-309`: `orchestrate` Step 4: a relay beyond a child's owned paths names every path it adds, and a shipped or approved-spec path goes to a child that owns it; the verifier's brief lists the added paths.
- `R-310`: `orchestrate` Step 5 item 7 and one line in `house-review` Step 8: the focused re-check covers the fixed findings and every change the fix round disclosed beyond them; an undisclosed change found by diff is a finding.
- `R-311`: one "Adding a skill" checklist in `CONTRIBUTING.md`, with one pointer line from AGENTS.md section 4.
- `R-312`: `orchestrate`'s `references/claude-code.md`, the cloud section, as the proposal words it; drop "project scope" from any brief wording.
- `R-313`: `house-style.md`: refer to a person by role or name; a pronoun only when the person has stated theirs.
- `new-quest`: one sentence that `touched_files: []` is accepted on a `hitl` quest that changes no file.

Regenerate `.claude-plugin/` with `python scripts/build-adapters.py --marketplace` in the same commit as the shipped-skill edits.

**Out of scope:** Any script or test; any other skill; `ROADMAP.md` and `CHANGELOG.md` (pass lines under Notes for integration). A line another child passes for `CONTRIBUTING.md` this round is added by the orchestrator, not you.

## Implementation notes

- `orchestrate`'s body is past the kit's 250-line guide with a stated reason; keep each addition to the sentence or two the retro costs it at, and do not grow the body past 380 lines.
- Before editing, check each proposal against the tip: if the text it asks for is already there in other words, say so and skip it.

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] Each of `R-308` to `R-313` and the `new-quest` sentence is either in the named file (the report quotes the added line) or reported as already present with the line that covers it.
- [ ] `python scripts/build-adapters.py --marketplace` leaves no diff after the commit.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id (by the orchestrator at landing).
