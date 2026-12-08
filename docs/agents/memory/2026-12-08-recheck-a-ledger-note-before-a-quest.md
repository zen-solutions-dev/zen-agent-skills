# Re-read the code before writing a quest from a ledger note

Round 7 (2026-12-08) wrote `bug-0131` from round 6's owed list: "the secret scan printing a file path verbatim". At the base (`cc036f5`) the private terms gate already printed a placeholder (round 5, commit `8301428`), so the quest's problem statement was stale. The child found it and built something still useful (a masked path the owner can follow, and a real leak in the could-not-run text), but the round spent a verifier and a maintainer question settling what the quest should have said.

Lesson, as of 2026-12-08: an owed-list line is a pointer, not a diagnosis. Before writing a quest from one, read the code it names at the base and quote the line that shows the problem in the quest.
