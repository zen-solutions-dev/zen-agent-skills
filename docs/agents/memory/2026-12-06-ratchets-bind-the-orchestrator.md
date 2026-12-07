# A ratchet a child lands binds the orchestrator's own commits from that moment

Round 5 (2026-11-30 to 2026-12-06, plan at `docs/reviews/2026-11-30-kit-r5-plan.md`) landed checks that fail where they had warned. Twice, one of them failed on the orchestrator's own work rather than a child's:

- `chore-0117`'s `R-103` (a closed quest whose id no changelog line names) arrived after the orchestrator had closed `chore-0118` and `chore-0125` at landing and deferred their changelog lines to the close. The child had to put both on an exception list (`b43f457`), and the orchestrator wrote the lines and emptied the list in one commit (`6580c04`). From then on every close carried its changelog line in the same commit.
- `chore-0118`'s citation ratchet failed the full run at `ede7240` on a conformance quote the orchestrator's own wording edit to `house-review` Step 8 had left stale; it was requoted in `e5052c3`.

Lesson, as of 2026-12-06: when a child's quest adds or tightens a gate, read what it will demand of the orchestrator's own landings (quest closes, ledger lines, quick wording fixes) before it lands, and run the full acceptance command after every commit of your own, not only after a child's merge.
