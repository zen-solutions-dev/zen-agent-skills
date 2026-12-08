---
id: feat-0127
title: Hold one orchestrator claim per repository, and have orchestrate claim, refuse and release it
type: feat
status: done
priority: P1
parent: "ROADMAP Campaign G: rollout (round 6 plan, docs/reviews/2026-12-07-kit-r6-plan.md)"
depends_on: []
spec: docs/spec/orchestrate.md
scenarios: [S-001, S-002, S-003, S-004, S-005, S-006, S-007, S-008, S-009, S-010, S-011, S-012, S-013, S-014, S-015, S-016, S-017, S-018, S-019, S-020, S-021, S-022, S-023, S-024, S-025, S-026, S-027, S-028, S-029, S-030, S-031, S-032, S-033]
mode: afk
touched_files:
  - docs/spec/orchestrate.md
  - docs/spec/README.md
  - docs/spec/zen-config.md
  - .agents/skills/orchestrate/SKILL.md
  - .agents/skills/orchestrate/references/claude-code.md
  - .claude-plugin/
  - tests/
created: 2026-12-07
---

## Problem

Nothing stops two orchestrating sessions from running a round in one repository at once. On 2026-12-06 a local and a cloud orchestrator of this kit crossed into each other's work, and the local one also started sessions in another repository. The maintainer decided on 2026-12-07 that each project has one orchestrator per sprint. The approved contract is [`docs/spec/orchestrate.md`](../../docs/spec/orchestrate.md); the decisions behind it are in the round 6 plan's "Decisions record: the one-orchestrator rule".

## Scope

**In scope:**

1. **The script**, created at `.agents/skills/orchestrate/scripts/claim.py`, Python standard library only, with `status`, `claim` and `release` exactly as the spec's Proposed Surface defines them (claim branch, claim file, commands, exit codes, output). Build it test first with `tdd`, one scenario at a time, starting with S-001, S-002 and S-028 (the claim, the race, and the leased release), the riskiest slice.
2. **The tests**, created at `tests/test_orchestrate_claim.py`, one or more per scenario, each tagged with its `S-NNN` id, run against a temporary repository whose `origin` is a local bare repository (no network). Scenarios that need a real hosting service's behaviour (a ruleset refusing a push, a Git Credential Manager window) are tested with a local `pre-receive` hook or an environment stand-in where one exists; any scenario no local stand-in can reach is listed in the conformance matrix as not built, with the reason, never faked.
3. **The skill**: `orchestrate`'s `SKILL.md` runs `claim.py claim` in Step 1 before the integration branch is cut (S-004, S-025, S-026), stops and tells the person on exit 1 or 2 with the printed release commands, releases as the last act of the round after the handoff (S-008, S-014), and states the rule that every child runs in the claimed repository and work needed elsewhere goes to the person (S-022), with the git commands as the fallback where the script cannot run. Keep the body's length reason current; `validate-skills.py` fails a long body without one. `references/claude-code.md` gains one line only if the desktop or cloud transport changes how the session id is passed.
4. **The conformance matrix**, created at `docs/spec/orchestrate.conformance.md`, with `spec-conformance`, every scenario conformed with evidence or recorded as not built.
5. **`zen-config`'s Readers row for `orchestrate`** gains `integration_prefix`, marked as an amendment pending the maintainer's re-approval (the spec's Open Question 11, approved to ride here).
6. **`docs/spec/README.md`**: a row for `orchestrate` in the specs table (approved, 33 scenarios, its conformance link), and the totals sentence below the table recomputed from the files, not incremented.
7. Regenerate the marketplace with `python scripts/build-adapters.py --marketplace` in the commit that changes the skill.

**Out of scope:** claiming this kit for round 6 (the orchestrator does that once this lands, as its dogfood run); `GLOSSARY.md`, `CHANGELOG.md`, `ROADMAP.md` and the plan (the orchestrator's; pass lines under Notes for integration); every other skill; `docs/spec/orchestrate.md`'s text (approved; a defect in it is a finding to report, never an edit); `docs/research/`.

## Implementation notes

Test seam, the one for this quest: `claim.py` run as a subprocess against a temporary checkout with a bare `origin`, asserting stdout, stderr, the exit code and the remote's refs. It catches every behaviour the spec states at the command line, the output contract included; it misses the agent's reading of that output in `SKILL.md`, which the conformance matrix covers by citation.

Write files with `newline='\n'` (Windows turns `Path.write_text` into CRLF). Run git with the environment the spec's Constraints name. Never print a remote URL before cleaning it (S-027).

## Decisions

- **A premise that turned out false**: S-024's condition (a re-read finding no claim branch) cannot tell a lost race whose winner already released from a refusal with no claim behind it; the script tells them apart by git's refusal text and fails safe to "ask the person". Recorded for the maintainer; the matrix row is the close round's.
- **A seam left open deliberately**: two S-018 clauses (a real Git Credential Manager window, a real ssh passphrase) are not built; no local stand-in produces either, so the tests pin only the environment that prevents them.

## Risks and rollback

Touches more than one module (a new script, a shipped skill, two specs) and creates a persisted format other orchestrators will read (`claim.json` on the claim branch). What could go wrong: a claim that cannot be released strands every later orchestrator, so S-009, S-011 and S-028 are built and tested before the skill calls `claim`. Rollback: revert the commit; any claim branch already pushed is deleted by the person with the plain git command the spec prints (S-030), and nothing else reads it.

## Acceptance criteria (mechanically verifiable)

    ZEN_CHECKS_SCOPE=full python scripts/run-checks.py

- [ ] `python -m pytest tests/test_orchestrate_claim.py -q` (or the repository's unittest runner if pytest is absent) passes, and every scenario id S-001 to S-033 appears in that file or in the matrix as not built with a reason.
- [ ] Each test was watched failing before its code was written (say which in the report).
- [ ] `python .agents/skills/spec-author/scripts/spec_digest.py docs/spec/orchestrate.md` reports the same digest before and after the work (the approved text is unchanged).
- [ ] `docs/spec/orchestrate.conformance.md` exists and the citation audit passes over it.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id (by the orchestrator at landing).
