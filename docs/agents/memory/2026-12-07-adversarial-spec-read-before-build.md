# Read a one-way door's spec adversarially before the build, and cap the loop

Round 6 (2026-12-07, plan at `docs/reviews/2026-12-07-kit-r6-plan.md`) drafted the orchestrator claim's spec (`docs/spec/orchestrate.md`) with a fresh leaf, then had a separate leaf read it on `house-review`'s security axis and with `spec-quality` before the maintainer saw it. The rounds converged but did not stop on their own:

- First read: `needs_revision`, 15 findings, among them a credential in the `origin` URL that the claim file would have pushed to everyone with read access, and a release that could delete a newer claim between its check and its delete.
- Re-check: all 15 fixed or partly fixed, 7 new and smaller (one real: signing the claim commit would have carried the person's key).
- Final check: 2 more, both wording. The orchestrator fixed those in the text itself, unverified, rather than open a third round.

The built code then needed only small fixes from its verifier and the close review (one major: `pushurl`, which no spec read had raised).

Lesson, as of 2026-12-07: the adversarial read is worth its cost on a one-way door, but each round finds smaller things; cap it at two re-dispatches, as Step 5 item 7 caps a child, then fix the remaining wording yourself and list it as unverified.
