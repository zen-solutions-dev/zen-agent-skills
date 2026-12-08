# A spec with no approved digest blocks every verifier that reads it

Round 7 (2026-12-08): `bug-0130` declared `docs/spec/zen-config.md`, which is still `status: draft` with no `approved_digest`, though its dated notes record the maintainer's approvals. `verifier-agent` therefore returned `blocked` for that reason alone, with every other check passing. The maintainer chose, through the picker, to land it on his recorded approvals; the digest stays owed.

Decision, as of 2026-12-08: until the maintainer records digests, a quest that declares an unbound spec will verify as `blocked`. Ask him before landing it, with the verifier's evidence; never treat the block as a pass. Recording the digests is in round 7's owed list.
