# Ask build children to commit their red tests before the fix

Round 6 (2026-12-07): `feat-0127`'s verifier failed it on one criterion only, "each test was watched failing first", because the branch was one squash commit (`c39c499`) and nothing in the history showed a red state. It passed only after the orchestrator relayed the child's own red list and the verifier ran five mutations of `claim.py`, one of which (release with a plain force instead of the lease) survived every test. Children briefed later to commit red tests first (`bug-0066` at `e58d5ae`, the fix round at `da3a3d9` and `9c4cac5`) gave their verifiers a commit to check out and see fail.

Lesson, as of 2026-12-07: every build brief says "commit the failing tests in one commit and the code in the next", and every verifier brief asks for a few mutations of the code under test, because a red list in a report is a self-report and a mutation that survives is a missing test.
