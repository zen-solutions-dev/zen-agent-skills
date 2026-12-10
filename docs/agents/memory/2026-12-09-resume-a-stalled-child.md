# Resume a stalled child rather than re-dispatch it

Round 9 (2026-12-09): `chore-0142`'s fix child stopped on the harness's stream watchdog with its red tests committed locally (`f30fce2`) and the fix half-written, nothing pushed. The orchestrator read the worktree's state, then resumed the same agent with a one-paragraph relay naming that state; it finished, pushed `6ca8066` as a fast-forward, and passed its focused re-verification.

Lesson, as of 2026-12-09: a child that stalls is resumed with its context, not counted as a re-dispatch under Step 5's cap. Read its worktree first, and put what you saw in the relay, so it does not redo or lose work.
