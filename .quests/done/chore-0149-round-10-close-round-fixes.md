---
id: chore-0149
title: Round 10's close-round fixes to the loop brief, the publisher, two test gaps and the hook rationale
type: chore
status: done
priority: P2
parent: "ROADMAP Campaign A item 11: Ready to share v0.3.0"
depends_on: []
mode: afk
touched_files:
  - .agents/skills/improve-architecture/
  - .claude-plugin/
  - .agents/skills/triage/scripts/publish.py
  - tests/test_publish.py
  - tests/test_install.py
  - docs/rationale/agents-md.md
created: 2026-12-14
---

## Problem

Round 10's one close review (2026-12-14, `740159d..ce08faa`, recorded in the round 10 plan, `docs/reviews/2026-12-14-kit-r10-plan.md`, section "The close review") found, among others, the items below, each routed to this one fix child. The ids are the review's.

## Scope

**In scope**, each item its own commit or grouped by file, with a red test first where an item adds or changes behaviour (items 3, 4, 5):

1. **R10-01, the brief's reading of guard 2.** `.agents/skills/improve-architecture/references/improvement-loop.md` (about line 74) calls a change to "the acceptance command or any check or test it runs" one-way, yet its build path requires `tdd`, which adds tests. The maintainer settled the reading on 2026-12-14: **adding a new test beside a change is not a change to the checks; editing, deleting, skipping or loosening an existing test, fixture or gate is.** Make the one-way list say that, and make the build path agree with it. Do not edit `.agents/rules/autonomy.md`.
2. **R10-02, a missing build skill.** The brief names `new-quest`, `tdd`, `house-review` and `pr-describe` in backticks (a link from `references/` makes no install edge). Add a rule: when any of them is not installed where the run happens, build nothing, and stop with a report naming the missing skill.
3. **R10-03, the on-disk link branch.** In `.agents/skills/triage/scripts/publish.py`, the branch for a `.quests` link on disk (`quests_links_to_tasks`, about line 214) always advises `git rm .quests`; when that link is staged but not in `HEAD`, `git rm` refuses ("changes staged in the index"). Give it the same advice as the index branch: `git rm -f .quests` when `HEAD` holds no `.quests`, `git rm .quests` when it does, reusing how the index branch decides. A test, skipped where links cannot be made, as the existing on-disk test is.
4. **R10-04, the check order in `_recorded_link`.** `scripts/install.py`'s `_recorded_link` runs the link-text check before the `points_to is None` guard (tightening 4 of `bug-0138`), but no test fails if the order is reversed. Add a test in `tests/test_install.py` where the target's `resolve` raises `OSError` and the link's text names the recorded source: it must return the relink, not a conflict. Show it fails with the old order restored (in a scratch edit), then revert. No change to `scripts/install.py`.
5. **R10-05, the NUL refusal.** Add the text `".tasks/\0/.."` to the texts in `tests/test_publish.py` that must not be called a link (`posixpath.normpath` turns it into `.tasks`, so only the NUL refusal rejects it). Show it fails with the refusal removed (scratch edit), then revert.
6. **R10-06, the hook rationale's claims.** In `docs/rationale/agents-md.md`, the paragraph dated 2026-12-14: replace "silently does not run" with what was measured (the command exits 2 and writes Python's error to stderr; what the harness shows the person was not measured); say "2 from another directory" (one was measured), not "any other"; and say the UNC case was measured by a verifier on 2026-12-14 (`cmd.exe` printed "UNC paths are not supported. Defaulting to Windows directory." and the command exited 2), not that it resolves silently.
7. **R10-09, the brake's example.** The brief's optional brake example lists the last 50 closed pull requests and then filters by branch. Make the example filter by head branch on the server (for example a search on `head:zen/loop-`), or say the listing must cover every closed loop pull request.
8. **R10-12, brake 3.** Keep the third brake (today's loop branch already exists) and draw it in the brief's diagram.
9. **R10-14, two wording fixes.** `improve-architecture/SKILL.md`'s pointer line is two imperatives joined by a comma; make it one correct sentence. The brief's "The last two closed both closed unmerged" repeats "closed".

Regenerate `.claude-plugin/` with `python scripts/build-adapters.py --marketplace` in the same commit as any change under `.agents/skills/improve-architecture/`.

10. **D10-01, added by the orchestrator's relay on 2026-12-14** from the round's doc-sync pass: `improve-architecture`'s `SKILL.md` said, unqualified, "It reports and proposes. It refactors nothing."; scope that sentence to the skill as a person runs it, leaving the frontmatter `description` as it is.

**Out of scope:** `scripts/install.py`, `.agents/rules/`, any spec, `CHANGELOG.md`, `ROADMAP.md`, the round plan, any closed quest file, and every other path. A finding you think needs a path outside these goes under "Notes for integration".

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] Items 1 to 9 each done, each mapped in the report to its commit.
- [ ] Items 3, 4 and 5: a red test committed before its fix (item 3), or a scratch-edit mutation shown failing (items 4 and 5, which add tests only).
- [ ] `scripts/install.py` and `.agents/rules/` unchanged against the base.
- [ ] `.claude-plugin/` equals what `build-adapters.py --marketplace` produces.
- [ ] The acceptance command passes.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` (by the orchestrator at landing).
