---
id: TYPE-NNNN
title: One-line imperative summary of the work
type: bug
status: open
priority: P1
parent: "ROADMAP Campaign X #N chain-slug"
depends_on: []
# Optional, for a quest decomposed from an approved spec. Omit both when there is
# no spec. A readiness gate reads them to map this quest back to its contract.
spec: ""
scenarios: []
# Optional. The upstream issue this quest serves, in GitHub's own syntax: "#123"
# for this repository, "owner/repo#123" for another. `pr-describe` emits a
# closing reference for it, so merging the pull request closes the issue. A bare
# number is rejected; see docs/spec/tracker-links.md.
external: ""
# Optional. Who has to be present while the work runs: "afk" (nobody; the work
# is well specified, low risk and easy to verify) or "hitl" (a person in the
# loop; a one-way door, a wide blast radius, or a change hard to review). Empty
# takes default_mode from docs/agents/zen.md, else hitl.
mode: ""
# Optional. "true" keeps this quest off GitHub when docs/agents/zen.md opts into publishing.
private: false
# An empty list ([]) is accepted on a "hitl" quest only, a person's own step that changes no file.
touched_files:
  - path/to/file/the/quest/will/change
  - path/to/its/test
created: YYYY-MM-DD
---

## Problem

What is wrong or missing, and why it matters. Point at the exact code, function, or behavior (with a relative link). Enough that an agent understands the intent without reading the roadmap.

## Scope

**In scope:** the specific change to make.

**Out of scope:** adjacent things a well-meaning agent might touch but should not, so the change stays atomic.

## Implementation notes

Any known constraints, the intended approach, edge cases, or prior art in the codebase to mirror. Optional if the Problem + Scope are unambiguous.

## Decisions

Optional, and **required** when the work produced an entry of one of these three kinds. Keep each
entry to a line or two:

- **A rejected alternative**: what was chosen against, and why.
- **A seam left open deliberately**, so the next agent does not read it as an oversight and close it.
- **A premise that turned out false**: what the quest claimed, and what the code actually did.

Nothing else belongs here, because something else already owns it: what changed (git), whether the
tests passed (`<spec>.verification.md`), whether it matched the contract (`<spec>.conformance.md`),
why the feature exists (the spec). When none of the three kinds apply, delete this section rather
than leaving it empty: a heading every quest carries and most leave blank teaches authors to skip it.

An entry recoverable from `git log` or a verification record is a defect in the entry, not a bonus.

## Risks and rollback

Optional, and **required** when any of these hold, because a readiness gate checks for it:

- the quest touches more than one module;
- it changes a persisted data format or protocol; or
- it cannot be safely reversed by reverting one commit.

When required, state what could go wrong and how to undo it. When none of the three hold, delete this
section rather than leaving it empty: a heading every quest carries and most leave blank teaches
authors to skip it.

## Acceptance criteria (mechanically verifiable)

    <exact command that must pass, e.g. the project's test command scoped to this area>

- [ ] New/updated test proving the fix or feature.
- [ ] Existing tests still pass.
- [ ] (add concrete, checkable criteria specific to this quest)

## Definition of done

- [ ] Acceptance command(s) pass locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason. Updating `CHANGELOG.md` and the quest file is not documenting the change: a feature only a maintainer can find out about has not shipped for anyone else.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id.
