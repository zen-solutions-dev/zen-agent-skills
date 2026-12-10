---
id: chore-0142
title: Remove the R2-10 aliases (.tasks/, tracker tasks, new-task) with tombstones that name the fix
type: chore
status: done
priority: P1
parent: "ROADMAP Campaign A item 11: Ready to share v0.3.0"
depends_on: []
spec: docs/spec/install.md
scenarios:
  - S-030
mode: afk
touched_files:
  - scripts/install.py
  - tests/test_install.py
  - .quests/validate.py
  - .agents/skills/init-worktracking/templates/validate.py
  - tests/test_quests_validate.py
  - tests/test_zen_config.py
  - .agents/skills/sitrep/scripts/sitrep.py
  - tests/test_sitrep_git.py
  - .agents/skills/triage/scripts/publish.py
  - .agents/skills/triage/references/publishing.md
  - tests/test_publish.py
  - .agents/hooks/spec-conformance-gate.py
  - tests/test_hooks_conformance_gate.py
  - .agents/skills/new-quest/SKILL.md
  - .agents/skills/init-worktracking/SKILL.md
  - .agents/skills/sitrep/SKILL.md
  - .agents/skills/domain-language/SKILL.md
  - .agents/skills/grill/SKILL.md
  - .agents/skills/spec-author/SKILL.md
  - .agents/skills/house-review/SKILL.md
  - .agents/skills/pr-describe/SKILL.md
  - .agents/skills/reconcile-worktrees/SKILL.md
  - .agents/skills/spec-plan-readiness/SKILL.md
  - .agents/skills/zen/SKILL.md
  - docs/spec/install.md
  - docs/spec/install.conformance.md
  - docs/spec/sitrep.md
  - docs/spec/sitrep.conformance.md
  - docs/spec/zen-config.md
  - docs/spec/zen-config.conformance.md
  - README.md
  - AGENTS.md
  - GLOSSARY.md
  - docs/CATALOG.md
  - .quests/README.md
  - .claude-plugin/
created: 2026-12-09
---

## Problem

Decision `R2-10` (round 2, 2026-11-25; confirmed by the maintainer on 2026-12-08): v0.2.0 warns on three old names, and v0.3.0 removes them. The old names are the tracker directory `.tasks/` (now `.quests/`), the zen-config value `tracker: tasks` (now `quests`), and the skill name `new-task` (now `new-quest`). Today every tool still accepts them, with a warning: [`scripts/install.py`](../../scripts/install.py) maps `--skills new-task` (`RENAMED_SKILLS`, `ALIAS_EXPIRY`); [`.quests/validate.py`](../validate.py) and its shipped template warn (`ALIAS_REMOVAL`, `old_name_findings`); `sitrep.py` reads `.tasks/` as the tracker (`TRACKER_DIRS`); the draft `triage` publisher falls back to `.tasks/`; and eleven skill bodies and five documents say an old name still works. v0.3.0 (`chore-0147`) is cut this round and carries the removal.

An exploration child mapped every place (2026-12-09, at `3778ab4`), and a fresh leaf read the proposed shape adversarially on `house-review`'s security axis. The maintainer approved the shape with every tightening that read proposed, through the question picker on 2026-12-09. This quest is that approved shape.

## Scope

**In scope**, each behaviour test-first (commit the red tests before the fix):

1. **`new-task`, a tombstone.** `install.py --skills ...` naming `new-task` anywhere in the list refuses the whole run before placing anything: exit 2, a message naming `new-quest` and v0.3.0 (for example "'new-task' was renamed 'new-quest' and removed in v0.3.0; use --skills new-quest"). The test asserts that message, not the generic "no skill is named". The rename table stays (it may be renamed, for example `RETIRED_SKILLS`), because two readers still use it:
   - **The retire loop** (near line 921): a placing run that places `new-quest` still removes a `new-task` placement the install record names, **only when** the placement is unedited (its digest matches the recorded one), or is a link to the recorded source, or the record holds no digest for it (a v0.1.x record). Otherwise it is kept and reported `kept (edited since placed)`. The maintainer chose this on 2026-12-09.
   - **The `--check` hint** for a recorded `new-task` (near line 1610) stays.
   A test reads the real, unpatched table and shows a recorded unedited `new-task` is retired, so emptying the table cannot silently switch retiring off.
2. **`.tasks/`, a tombstone.**
   - Both copies of `validate.py`, run from a directory named `.tasks`, report an **error** (exit 1, also under `--strict`), naming `git mv .tasks .quests` and v0.3.0, and still validate the rest of the tree, so the move is the only error left. When `.quests` is a link to `.tasks`, the advice names the link rather than a `git mv` that cannot succeed. The two copies' executable code stays identical (`test_the_executable_code_is_identical_in_both_copies`).
   - `sitrep.py` stops reading `.tasks/` as the tracker. With only `.tasks/`, it shows a notice naming the move and how many files went unread, and shows "waiting on you" and "blocked" as not known (White), never a Green zero; the maintainer chose this on 2026-12-09. With both directories, a reworded notice says how many `.tasks/` files went unread. `changes_since` counts a closure or an update only when the destination path is under `.quests/`; `.tasks` is used only as the source of a rename, so a commit that moved `.tasks/` to `.quests/` closes nothing, and a planted `.tasks/done/` file closes nothing either. A `.tasks` link to `.quests` does not raise the move notice.
   - The draft `triage` publisher (`publish.py`, near lines 110 and 199) drops its `.tasks` fallback; a repository with only `.tasks/` publishes nothing, with a reason naming `git mv .tasks .quests`.
   - `spec-conformance-gate.py` (near line 160) stops treating `.tasks` as a root marker; update its test.
   - `init-worktracking`'s body: when `.tasks/validate.py` exists, stop and name the move; never scaffold `.quests/` beside it; never write `tracker: tasks`.
3. **`tracker: tasks`, a specific error.** `tasks` leaves `ZEN_CHOICES` and `ZEN_PUBLISH_TRACKERS`; the zen-config check reports "`tracker: tasks` was renamed `quests` and removed in v0.3.0; change the value" rather than the generic not-one-of error. The publish-tracker error text loses "(or tasks)", and a test shows `tracker: tasks` with `publish: github` leaves publishing off.
4. **Prose.** Every shipped skill body and reader-facing document in `touched_files` stops saying an old name still works; where it helps the reader, one clause says v0.3.0 removed it. Historical text (`CHANGELOG.md`, `docs/history/`, `docs/reviews/`, `.quests/done/`, `.readiness.md` and `.verification.md` files, `docs/rationale/`) stays as written.
5. **Specs.** Dated amendment notes (2026-12-09, `chore-0142`) in `docs/spec/install.md` (S-030, and the retire rule's edited-copy case), `docs/spec/sitrep.md` (S-010, S-041, S-042, Constraints), each marked pending the maintainer's re-approval; and in the draft `docs/spec/zen-config.md` (S-043, S-008, S-033, S-050, Constraints, the `tracker` and `publish` surface rows), a dated note **without** re-approval wording, since it is a draft (the maintainer's choice, 2026-12-09). The note also records that S-043's "reports nothing about `tracker`" was already contradicted by `feat-0103`'s warning. Never change a spec's `status` or `approved_digest`. Bring the three conformance matrices up to date for the rows that cite the changed symbols or scenarios.
6. Regenerate `.claude-plugin/` with `python scripts/build-adapters.py --marketplace`.

**Out of scope:** `ROADMAP.md` and `CHANGELOG.md` (the orchestrator's; pass their lines under "Notes for integration", including a changelog line naming this as an adopter-facing break); `docs/GETTING-STARTED.md` (`chore-0143`); `scripts/run-checks.py`; `install.py`'s record-write error and `uninstall` (`bug-0137`, after this lands); `install-currency-reminder.py`'s wording for a recorded `new-task`; deleting or moving anyone's `.tasks/` directory: nothing in the kit does that.

## Risks and rollback

It touches several modules and removes names adopters call, so it is a one-way door once released: an adopter who upgraded and moved `.tasks/` to `.quests/` cannot be handed the old name back cleanly. Before the tag, one revert of the landing commit undoes it whole. The risks the adversarial read named are the scope's items 1 to 3: a stale `new-task` left placed, a false Green zero, a planted file counted as closed, and a second tracker scaffolded beside the old one.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] Red tests committed before the fix for each behaviour in items 1 to 3, including: the tombstone message; the real-table retire test; edited copy kept; validator error under `--strict` with the rest of the tree still validated; sitrep White figures with only `.tasks/`; planted `.tasks/done/` file closes nothing; move commit closes nothing; publisher off for `.tasks/` and for `tracker: tasks` with `publish: github`.
- [ ] `git grep -n -E "or its old name|still read|keep working, with a warning|stay recognised|its alias" -- .agents README.md AGENTS.md GLOSSARY.md docs/CATALOG.md .quests/README.md` finds no line saying an old name is still accepted.
- [ ] `python .agents/skills/spec-author/scripts/spec_digest.py --queue docs/spec` shows no spec's `status` or `approved_digest` changed by this branch (`git diff` of the frontmatter is empty).
- [ ] `python scripts/build-adapters.py --marketplace --check` (or the acceptance command's marketplace gate) passes.
- [ ] Existing tests still pass; tests whose intent R2-10 flips are changed, and each such change is listed in the report.

## Definition of done

- [ ] Acceptance command(s) pass locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id.
