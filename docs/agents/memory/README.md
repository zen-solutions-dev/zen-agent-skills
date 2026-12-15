# Orchestrator memory

The dated memory `orchestrate` keeps across runs in this repository, one file per entry, newest
first. History, not the present: every line is a claim as of its date. A superseded entry keeps its
line, marked. The layout and the lint are described in the `orchestrate` skill's
`references/memory.md`. Indexed by the `memory` key of [`../zen.md`](../zen.md).

## Entries

- 2026-12-14 [decision] [Adding a new test does not change "the acceptance command and its checks"](2026-12-14-new-tests-do-not-change-the-checks.md): the maintainer's reading of `A8` guard 2, round 10's R10-01.
- 2026-12-14 [lesson] [An approved tightening changes only with the maintainer](2026-12-14-an-approved-tightening-changes-only-with-the-maintainer.md): `bug-0139`'s `git rm -f`, round 10's R10-11.
- 2026-12-14 [lesson] [A verifier makes its own 8.3 short path when the temp folder has none](2026-12-14-make-a-real-short-path.md): `bug-0138`'s short-path run.
- 2026-12-14 [lesson] [A link from a skill's references/ makes no install edge](2026-12-14-a-reference-link-makes-no-install-edge.md): `feat-0129`'s sibling links and fixture line.
- 2026-12-09 [lesson] [A pipe to `tail` hides the validator's exit code](2026-12-09-a-pipe-hides-the-gate.md): round 9 pushed a close the `backlog` gate had refused.
- 2026-12-09 [lesson] [Resume a stalled child rather than re-dispatch it](2026-12-09-resume-a-stalled-child.md): `chore-0142`'s fix child finished after a relay.
- 2026-12-09 [lesson] [The shape read found a reader the exploration did not weigh](2026-12-09-the-shape-read-named-a-reader-nobody-listed.md): the draft publisher, round 9.
- 2026-12-09 [decision] [An approved spec with no digest does not block a verifier; a draft one does](2026-12-09-an-unbound-approved-spec-does-not-block.md): supersedes the 2026-12-08 entry's decision line.
- 2026-12-09 [lesson] [A verifier never sees the child's report](2026-12-09-show-the-verifier-report-only-evidence.md): `bug-0135` failed on evidence that lived only in the report.
- 2026-12-09 [lesson] [The adversarial shape read found the real bug](2026-12-09-the-shape-read-found-the-real-bug.md): the shared install record behind `bug-0133`.
- 2026-12-09 [lesson] [A test that watches the checkout must ignore sibling worktrees](2026-12-09-test-guards-meet-sibling-worktrees.md): `bug-0136`'s guard failed only in a main checkout.
- 2026-12-09 [lesson] [Never merge under a running check](2026-12-09-no-merge-under-a-running-check.md): a run spanning a merge tested a mixed tree.
- 2026-12-08 [lesson] [Classify a round's door from A8's list](2026-12-08-classify-the-door-from-a8.md): round 7 called itself two-way; the close review showed it was one-way.
- 2026-12-08 [lesson] [Re-read the code before writing a quest from a ledger note](2026-12-08-recheck-a-ledger-note-before-a-quest.md): `bug-0131`'s problem statement was stale at the base.
- 2026-12-08 [lesson] [Land a child that merged the integration tip with --no-ff](2026-12-08-land-a-merged-child-with-no-ff.md): a fast-forward hid two orchestrator commits from the first-parent chain.
- 2026-12-08 [lesson] [Closing a quest breaks every document that links its file](2026-12-08-moving-a-quest-breaks-links-to-it.md): five broken links, the changelog ratchet, and the backlog gate in one round.
- 2026-12-08 [decision] [A spec with no approved digest blocks every verifier that reads it](2026-12-08-unbound-spec-blocks-the-verifier.md) (decision line superseded 2026-12-09): `bug-0130` landed on the maintainer's word.
- 2026-12-07 [decision] [The orchestrator claim is in use from round 6](2026-12-07-orchestrator-claim-in-use.md): claim at Step 1, release last; no timeout.
- 2026-12-07 [lesson] [Ask build children to commit their red tests before the fix](2026-12-07-commit-red-tests-separately.md): a squash commit left a verifier nothing to check out red.
- 2026-12-07 [lesson] [Read a one-way door's spec adversarially before the build, and cap the loop](2026-12-07-adversarial-spec-read-before-build.md): three rounds found 15, 7, then 2 findings.
- 2026-12-06 [lesson] [A ratchet a child lands binds the orchestrator's own commits](2026-12-06-ratchets-bind-the-orchestrator.md): `R-103` and the citation ratchet each failed on the orchestrator's own work in round 5.
- 2026-11-27 [lesson] [The "run it once first" half is now in orchestrate](2026-11-27-gate-early-now-in-orchestrate.md): supersedes the 2026-11-26 gate entry's last line.
- 2026-11-26 [lesson] [Run the adopter's own pre-PR gate early](2026-11-26-run-the-adopters-gate-early.md) (last line superseded 2026-11-27): a local-only gate failed on the person's computer for reasons unrelated to the work.
- 2026-11-26 [lesson] [In the desktop app, a turn started by a child cannot start sessions](2026-11-26-desktop-transport-limits.md): the run used relays and background subagents instead.
- 2026-11-26 [lesson] [Ask verifiers to sweep for the same claim past the quest's scope](2026-11-26-verifiers-sweep-past-scope.md): a verifier's wider grep found a live false claim the quest had scoped out.
- 2026-11-25 [decision] [Memory lives here](2026-11-25-memory-location.md): this directory, with this file as the index the `memory` key names.
- 2026-11-25 [preference] [Questions through the picker, emojis in chat](2026-11-25-question-picker-and-emojis.md): the maintainer's working preferences for an orchestrator.
- 2026-11-25 [lesson] [Hold the orchestrator's own commits while children run](2026-11-25-hold-own-commits.md): commits on the tip forced extra merges twice.
- 2026-11-25 [lesson] [Re-point a verifier when a child's head moves](2026-11-25-verifier-on-moved-head.md): a relay applied after reporting moved the head under a running verifier.
- 2026-11-25 [lesson] [Fix shared terms verbatim in every brief](2026-11-25-shared-terms-verbatim.md): two siblings defined "dogfood record" two ways.
- 2026-11-25 [problem] [Recurring jobs wait on named repositories](2026-11-25-recurring-jobs-need-repositories.md): decision F1 approved a daily loop without naming where it runs.
