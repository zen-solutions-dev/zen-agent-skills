---
id: chore-0126
title: Record the maintainer's round 5 re-approvals and rename sitrep's integration branch figure to base branch
type: chore
status: done
priority: P1
parent: "ROADMAP Campaign G: rollout (round 6 plan, docs/reviews/2026-12-07-kit-r6-plan.md)"
depends_on: []
mode: afk
touched_files:
  - docs/spec/sitrep.md
  - docs/spec/sitrep.conformance.md
  - docs/spec/sitrep.readiness.md
  - docs/spec/house-review.md
  - docs/spec/validate-skills.md
  - docs/spec/validate-skills.conformance.md
  - docs/spec/cloud-executable.md
  - docs/spec/zen-config.md
  - docs/spec/zen-config.conformance.md
  - scripts/check-citations.py
  - .agents/skills/sitrep/SKILL.md
  - .agents/skills/sitrep/scripts/sitrep.py
  - tests/test_sitrep_base_branch.py
  - tests/test_sitrep_figures.py
  - tests/test_sitrep_git.py
  - .claude-plugin/
created: 2026-12-07
---

## Problem

Round 5 left five spec amendments marked "pending the maintainer's re-approval in round 5's pull request" ([`docs/spec/sitrep.md`](../../docs/spec/sitrep.md), [`house-review.md`](../../docs/spec/house-review.md), [`validate-skills.md`](../../docs/spec/validate-skills.md), [`cloud-executable.md`](../../docs/spec/cloud-executable.md), [`zen-config.md`](../../docs/spec/zen-config.md)). The maintainer answered them on 2026-12-07 in the round 6 decision round (recorded in the round 6 plan, `docs/reviews/2026-12-07-kit-r6-plan.md`): all approved.

Two loose ends ride with them. `zen-config` S-014 and S-039 sit on `DOUBLE_QUOTED_EXCEPTIONS` in [`scripts/check-citations.py`](../../scripts/check-citations.py) awaiting a fresh audit. And `sitrep` uses "integration branch" for the branch its board compares against (`zen-config`'s `base_branch`, `developer` here), while [`GLOSSARY.md`](../../GLOSSARY.md) defines an integration branch as the branch an orchestrator lands children on (doc-sync finding D-008 in round 5). The maintainer chose to rename sitrep's figure to "base branch" and leave the glossary entry alone.

## Scope

**In scope:**

1. **Rename sitrep's figure, notices and prose** from "integration branch" to "base branch": the board figure name (`"integration branch"` in `sitrep.py`'s figure builder), the notices (`NOTICE_NO_INTEGRATION`, `NOTICE_BASE_NONE`, the "not found" notice), `SKILL.md`'s prose, the spec's scenarios and surface, the conformance matrix rows that quote them, and the tests. Test first: change a test's expected figure name, watch it fail, then rename.
2. **Keep the `.sitrep.json` key `integration_branch` and the `--integration` flag as they are.** They are a file format and an interface adopters already use; renaming them is a separate one-way decision nobody has taken. Say in the spec, in one sentence, that the key keeps its old name.
3. **Record the re-approvals** in each of the five specs' dated amendment notes: replace "pending the maintainer's re-approval in round 5's pull request" with "re-approved by Hans Havlik on 2026-12-07 in the round 6 decision round", for sitrep S-043 to S-049 with its three behaviour choices and the rename; house-review S-025 as widened for R-310; validate-skills Goal 2, S-006, S-028, S-031, S-032, S-033; cloud-executable S-021; zen-config's Readers row for sitrep and S-022. Follow [`docs/spec/README.md`](../../docs/spec/README.md), "Amending a spec that is already approved": **never change `status` or `approved_digest`**, and add to each note that the digest is the maintainer's to record. Only the round 5 notes change; older pending notes stay as they are.
4. **Re-audit zen-config S-014 and S-039** against today's skill text, re-derive each verdict, requote the Evidence cell where it now resolves, and remove those entries from `DOUBLE_QUOTED_EXCEPTIONS`. S-022: the maintainer ruled "use none of it" meets "discovers the facts it needs" (an unreadable block means every fact is discovered); record that in its row and take it off the list too if it is there.
5. Regenerate the marketplace with `python scripts/build-adapters.py --marketplace` in the same commit as the sitrep change.

**Out of scope:** `GLOSSARY.md` (unchanged by decision), `.sitrep.json` and its key, any spec amendment older than round 5, `feat-0111`'s quest file (the orchestrator closes it), `CHANGELOG.md` and `ROADMAP.md` (the orchestrator owns them; pass lines under Notes for integration), and every file under `docs/spec/orchestrate*` or `.agents/skills/orchestrate/`.

## Implementation notes

Test seam: the board as `sitrep.py` builds it (`build_board()` and its JSON), the seam the existing sitrep tests already use; no new seam.

Grep every hit of `integration branch` in `docs/spec/sitrep*.md`, `.agents/skills/sitrep/` and `tests/test_sitrep*` before editing, and classify each: the figure and notices change; a mention of the `.sitrep.json` key or `--integration` flag stays; a dated measurement in a record stays as written.

## Decisions

- **A premise that turned out false**: the quest named a `--integration` flag; `sitrep.py` has no command-line flags, and the parameter that kept its name is `build_board()`'s `integration` argument.
- **A seam left open deliberately**: `zen-config` S-014 stays Diverged, because commit `e9775bf` dropped `domain-language`'s sentence on saying a fact came from discovery; it needs its own quest.

## Risks and rollback

Touches a shipped skill's output (the figure's name), three specs' text and a gate's exception list. A reader that matched on the figure name `integration branch` breaks; none exists in this repository (grep `tests/` and `.agents/`). Rollback: revert the one commit; the approval notes revert with it.

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] A sitrep test asserts the figure is named `base branch`, and it failed before the rename.
- [ ] `grep -rn -i "integration branch" .agents/skills/sitrep docs/spec/sitrep.md` shows only the `.sitrep.json` key, the `--integration` flag, or dated records.
- [ ] `grep -n "round 5's pull request" docs/spec/*.md` returns nothing.
- [ ] `DOUBLE_QUOTED_EXCEPTIONS` no longer names S-014 or S-039.
- [ ] No spec's `status` or `approved_digest` changed (`git diff` shows none).

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id (by the orchestrator at landing).
