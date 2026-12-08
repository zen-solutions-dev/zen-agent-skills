# The orchestrator claim is in use from round 6

On 2026-12-06 a local and a cloud orchestrator of this kit crossed into each other's work. On 2026-12-07 the maintainer decided on one orchestrator per project per sprint, and round 6 built it (`feat-0127`, spec `docs/spec/orchestrate.md`). The first live claim was taken at 17:28 UTC on 2026-12-07: branch `zen/orchestrator-claim`, claim commit `3a35fad`, a generated session token recorded in the round 6 plan.

Decision, as of 2026-12-07: every orchestrator of this repository runs `.agents/skills/orchestrate/scripts/claim.py claim` at Step 1 and stops on exit 1 or 2; the retiring orchestrator releases as its last act, after its handoff, and the next claims fresh. Only the owning orchestrator or the maintainer releases a claim; there is no timeout.
