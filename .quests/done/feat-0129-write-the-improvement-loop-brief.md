---
id: feat-0129
title: Write the improvement loop's brief beside improve-architecture
type: feat
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (round 8 plan, docs/reviews/2026-12-08-kit-r8-plan.md)"
depends_on: []
mode: afk
touched_files:
  - .agents/skills/improve-architecture/references/
  - .agents/skills/improve-architecture/SKILL.md
  - .claude-plugin/
  - tests/fixtures/supporting-files.txt
created: 2026-12-14
---

## Problem

Plan F1, slice 1 ([the plan](../../docs/reviews/2026-12-08-plan-f1-first-slice.md)) runs the improvement loop once, by hand, from a fresh claude.ai cloud session (`feat-0130`). That session needs a short written brief to follow, and none exists. The maintainer chose on 2026-12-08, through the question picker, where it lives (a reference beside `improve-architecture`'s own, no new skill), how a run recognises a loop pull request (branch prefix `zen/loop-` only, no label), and what the first run covers (the whole repository; build only the top two-way candidate, list every one-way candidate unbuilt).

## Scope

**In scope:** a new reference, `.agents/skills/improve-architecture/references/improvement-loop.md`, that a fresh session with only this repository and the reference can follow, carrying:

1. **The brake check, first.** List open pull requests whose head branch starts with `zen/loop-`. One open: skip the day, saying so, and stop. The last two loop pull requests both closed unmerged: stop and report to the person, building nothing.
2. **The scope and the two-way filter.** Run `improve-architecture` over the whole repository. Classify each candidate's door from the two-way list in `A8`'s self-merge guard 2 in `autonomy.md` (link it through `.agents/rules/`), not from its size. Build only the top candidate that is two-way; list every one-way candidate, unbuilt, in the report. No two-way candidate is a valid outcome: open no pull request, and leave the report as the run's record.
3. **The build path**, by skill name: `new-quest` for the quest file, `tdd` for the change, the repository's acceptance command, `house-review`, then `pr-describe`. Compose only shipped siblings by relative link; name a draft only with the guarded form in `AGENTS.md` section 5.
4. **The branch name** `zen/loop-<YYYY-MM-DD>`, cut from the repository's `base_branch`, and **one draft pull request** into it. Never merge; never push a tag.
5. **The report** the run leaves on its pull request, or in its final message when it opens none: the candidates, each with its door and the guard 2 item that decides it, which one was built and why, the acceptance command and the verbatim tail of its output.
6. **The prompt** a scheduled task would pass (slice 2 uses it; nothing schedules it here), as a short fenced block.

Plus **one pointer line** in `improve-architecture`'s `SKILL.md` naming the reference, and the regenerated `.claude-plugin/` (`build-adapters.py --marketplace`) in the same commit, as `AGENTS.md` section 2 requires for a change to a shipped skill.

**Out of scope:** scheduling anything, any `merge_policy` change (slice 3), the cloud run itself (`feat-0130`), any change to `improve-architecture`'s workflow steps beyond the one pointer line, and any new script.

## Implementation notes

- The reference is harness-agnostic (`AGENTS.md` section 5): "list open pull requests" is said in words; a `gh` command may appear only in a clearly labelled optional example.
- Links resolve where the skill is used: the reference may link files inside `improve-architecture/`, a sibling `SKILL.md` it composes, or `.agents/rules/`, nothing above.
- House style: no em-dashes, sentence-case headings, no emoji, the maintainer named by role.
- Read [the plan](../../docs/reviews/2026-12-08-plan-f1-first-slice.md) and its parent, Plan F1 (`docs/reviews/2026-11-25-plan-f1-improvement-loop.md`), for the brakes' reasons; do not edit either.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] `.agents/skills/improve-architecture/references/improvement-loop.md` exists and carries items 1 to 6 of the scope, each under its own heading.
- [ ] `improve-architecture`'s `SKILL.md` links the reference by a relative link, and `python scripts/validate-skills.py` passes.
- [ ] `.claude-plugin/` equals what `python scripts/build-adapters.py --marketplace` produces on the result (the `marketplace` gate passes).
- [ ] A reader holding only the reference can say what a run does on a day an open `zen/loop-` pull request exists (skip, saying so) and on a day with no two-way candidate (no pull request, the report is the record). The verifier states both answers, quoting the lines.
- [ ] The acceptance command passes.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents (by the orchestrator at the round's close).
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` (by the orchestrator at landing).
