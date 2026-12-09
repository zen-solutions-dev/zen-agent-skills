# A test that watches the checkout must ignore sibling worktrees

Round 8 (2026-12-08): `bug-0136`'s first guard compared all of `REPO_ROOT/.claude/` before and after a test. Every child and verifier runs in a worktree, where that directory is quiet, so the build and its own checks passed; the verifier, asked to simulate, showed it failing 10 of 10 times in a main checkout, where `.claude/worktrees/` holds other sessions' live trees. One fix round narrowed it to the directories the hook reads (`cb630a4`).

Lesson, as of 2026-12-08: a check that reads or watches the checkout is tested by agents in a different environment from the maintainer's. Ask its verifier to reproduce the main checkout's conditions (sibling worktrees, a real home, a term list) rather than trust a worktree run.
