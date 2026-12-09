# An approved spec with no digest does not block a verifier; a draft one does

Supersedes the decision line of [the 2026-12-08 entry](2026-12-08-unbound-spec-blocks-the-verifier.md), which said a spec with no approved digest blocks every verifier.

Round 8 (2026-12-08): `bug-0133` declared `docs/spec/cloud-executable.md`, `status: approved` with no `approved_digest`. Its verifier, following `verifier-agent`, recorded `unbound` as a finding and continued, returning `pass` (`57ee24d`): `spec_digest.py` exits 0 for an unbound spec. What blocked in round 7 was `zen-config`'s `status: draft`, which `spec_digest.py` reports as `not-approved`.

Decision, as of 2026-12-08: a quest declaring an approved but unbound spec verifies normally, the missing digest recorded as a finding; a quest declaring a draft spec still verifies as `blocked`, and goes to the maintainer as before.
