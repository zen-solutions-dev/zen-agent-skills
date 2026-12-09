---
id: bug-0136
title: Stop the reachability test writing a skill into the checkout's own .claude/skills/, which fails a concurrent run's test
type: bug
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (round 8 plan, docs/reviews/2026-12-08-kit-r8-plan.md)"
depends_on: []
mode: afk
touched_files:
  - tests/test_hooks_reachability.py
created: 2026-12-08
---

## Problem

At the integration tip (`62e57f2`), `test_a_real_project_scope_install_here_is_reachable` in [`tests/test_hooks_reachability.py`](../../tests/test_hooks_reachability.py) creates `REPO_ROOT / ".claude" / "skills" / "doc-sync"` in the real checkout, asserts the hook is silent, then removes it. While that directory exists, a second acceptance run from the same checkout runs `test_the_kits_own_source_tree_is_not_mistaken_for_installed_skills`, which expects the hook to fire for the bare checkout, and fails with `AssertionError: unexpectedly None`. `bug-0133`'s verifier saw exactly that in one of two concurrent full runs on 2026-12-08 (round 8 plan, Record). It is a second live cause of the concurrent-run flake, after the shared install home `bug-0133` fixed.

The class's docstring says it "uses REPO_ROOT and nothing else", because the bug it guards against (`.agents/skills/` counted as installed skills) is a real property of this repository that a synthetic tree could miss.

## Scope

**In scope:** the one test writes nothing into the checkout. It builds a temporary project root holding a faithful copy of this repository's real `.agents/skills/` tree (the property the class guards; copy the real sources, so a change to them still reaches the test) plus `.claude/skills/doc-sync/SKILL.md`, and asserts the hook is silent for it, with an empty home. Update the class docstring to say which test uses a copy and why. Test-first where it can be: first commit a test that fails at the tip because the checkout's `.claude/skills/` is touched during the run (for example by asserting the checkout's `.claude/` is unchanged across the test, or by running the test with the checkout made read-only in a patched path), then the fix.

**Out of scope:** the hook itself; every other test in the file; `run-checks.py`.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] The test no longer creates or removes anything beneath `REPO_ROOT` (show it: a grep of the test for `REPO_ROOT /` writes, and a run with the checkout's `.claude/` listed before and after).
- [ ] The test still fails if the hook stops recognising a project-scope kit skill (record that mutation of `.agents/hooks/skill-reachability-reminder.py`, reverted after).
- [ ] Two `python scripts/run-checks.py` runs started together from one checkout both pass the `test suite` gate (record the command and both tails).

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
