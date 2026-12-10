---
id: chore-0148
title: Round 9's close-round fixes, from the verifiers and the close review
type: chore
status: open
priority: P2
parent: "ROADMAP Campaign A item 11: Ready to share v0.3.0"
depends_on: []
mode: afk
touched_files:
  - docs/spec/zen-config.conformance.md
  - .agents/skills/triage/scripts/publish.py
  - tests/test_publish.py
  - scripts/install.py
  - tests/test_install.py
  - .agents/skills/sitrep/scripts/sitrep.py
  - .agents/skills/sitrep/SKILL.md
  - tests/test_sitrep_git.py
  - docs/GETTING-STARTED.md
  - .agents/skills/domain-language/SKILL.md
  - .claude-plugin/
created: 2026-12-09
---

## Problem

Round 9's close review (house-review over `3778ab4..9a580eb`, 2026-12-09) found nothing above minor and no security finding; the round's verifiers left a few lows. The plan records the triage. This quest carries the ones accepted for a fix; the orchestrator fixed its own (R9-01, R9-07, R9-08) separately.

## Scope

**In scope**, each code behaviour test-first (red tests in their own commit):

1. **R9-02** (`docs/spec/zen-config.conformance.md` about line 236): the `feat-0101` table's S-007 row still presents `.tasks/validate.py` as a working home. Append a dated clause that since `chore-0142` a copy in `.tasks/` reports the move as an error (S-043). Do not rewrite history.
2. **R9-03** (`.agents/skills/triage/scripts/publish.py`, a draft): with `.quests` a link to `.tasks`, the publisher gives no reason for publishing no quest. When `.quests` is a link resolving to `.tasks`, publishing is off with the same link advice the validator and `sitrep` give (remove the `.quests` link, then `git mv .tasks .quests`). A test.
3. **R9-04** (`scripts/install.py` about 2022): the `new-task` tombstone suggests `--skills new-quest`, dropping the other names given. Print the whole list with `new-quest` substituted (for `--skills grill,new-task`: `use --skills grill,new-quest`). A test.
4. **Verifier low, `sitrep` link notice**: the link notice fires for any bare `.quests` entry git lists, including a plain file or a submodule. Name the link only when the entry is a symbolic link (mode `120000` in `git ls-files -s`); otherwise a notice that says a `.quests` entry that is not a directory hides the tracker, with `git rm .quests` then `git mv .tasks .quests`. A test for the plain-file case.
5. **Verifier low, `sitrep` body**: `.agents/skills/sitrep/SKILL.md` about lines 50-52 still describe the case as "no `.quests/` beside it" and name only `git mv .tasks .quests`. Say "no task file under `.quests/`", and that a tracked `.quests` link is named with `git rm .quests` first.
6. **Verifier low, uninstall wording** (`scripts/install.py` about 1563): "Could not remove <target>" can misname a removal that succeeded (an error raised after `_rm`, such as a console encoding error from `print`). Say "Failed while removing <target>" or equivalent that stays true either way; keep the removal error first. Adjust the test that pins the text.
7. **Verifier low, test docstring** (`tests/test_install.py` about 2588): "The `finally` writes `others` back too" names a `finally` that no longer exists. Reword to the `except` branches.
8. **R9-05** (`docs/GETTING-STARTED.md` about lines 58-64): the VS Code with Copilot block lacks the "not verified yet" caveat the Codex block carries, while `docs/INSTALL.md` says the same holds for Copilot. Add one sentence to match.
9. **R9-06** (`.agents/skills/domain-language/SKILL.md` line 54): re-wrap the 124-character line to the paragraph's width.
10. Regenerate `.claude-plugin/` with `python scripts/build-adapters.py --marketplace`.

**Out of scope:** `save_manifest`'s plain `OSError` from `mkdir`, `mkstemp` or the write (a follow-up the maintainer is offered); `ROADMAP.md`, `CHANGELOG.md`, the plan, `docs/INSTALL.md` (the orchestrator's at the close); any spec's `status` or `approved_digest`; any closed quest file.

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] Red tests committed before the fix for items 2, 3, 4 and 6.
- [ ] `python scripts/install.py --skills grill,new-task --tools claude --dry-run --home <scratch> --record <scratch>/r.json` exits 2 and prints `use --skills grill,new-quest`.
- [ ] `python scripts/build-adapters.py --marketplace --check` passes.
- [ ] Existing tests still pass, unchanged in intent except the one pinning item 6's text.

## Definition of done

- [ ] Acceptance command(s) pass locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id.
