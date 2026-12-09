# Never merge into the orchestrator's checkout while its own acceptance run is going there

Round 8 (2026-12-09): a full acceptance run started in the orchestrating worktree after the `bug-0135` merge, and the orchestrator merged `bug-0134` into the same worktree before it finished. The run passed, but it had tested a tree that changed under it, so it counted for nothing; a fresh run on the final tip (`ba1c28a`) was the real check.

Lesson, as of 2026-12-09: while a run is going in the orchestrator's checkout, land nothing there; queue the merge, or run the check from a separate worktree of the tip.
