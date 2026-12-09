---
id: chore-0136
title: Round 7 close round: fix the accepted review and verifier findings
type: chore
status: done
priority: P1
parent: "ROADMAP Campaign G: rollout (round 7 plan, docs/reviews/2026-12-08-kit-r7-plan.md)"
depends_on: []
mode: afk
touched_files:
  - scripts/scan-secrets.py
  - tests/test_scan_secrets.py
  - tests/test_validate_skills_composition.py
  - docs/spec/validate-skills.conformance.md
  - tests/test_reader_names_its_source.py
  - .agents/skills/domain-language/SKILL.md
  - .claude-plugin/
  - docs/spec/zen-config.conformance.md
  - tests/test_run_checks.py
  - scripts/check-citations.py
  - docs/spec/cloud-executable.md
  - docs/reviews/2026-11-25-plan-f4-issue-to-pr.md
  - docs/reviews/2026-12-08-test-suite-flake-diagnosis.md
  - docs/reviews/README.md
  - README.md
  - CHANGELOG.md
created: 2026-12-08
---

## Problem

Round 7's one close review (`house-review`, at `81666b8`) and the per-child verifiers found test gaps, wording slips and stale reader-facing text. The orchestrator accepted the findings listed below; each is small. The plan's Record section (`docs/reviews/2026-12-08-kit-r7-plan.md`) names the verifier that found each one.

## Scope

**In scope**, each item test-first where it is code (commit the failing tests in one commit, the fix in the next; a test-only item needs a mutation that it kills, shown in the report):

1. `bug-0131` follow-ups (`scripts/scan-secrets.py`, `tests/test_scan_secrets.py`): tests for a term twice in one path (`docs/acme/acme-notes.md` must print `docs/***/***-notes.md`) and for a casefold that changes length before a match (a `ß`-prefixed path); both must kill the mutations "mask only the first occurrence" and "drop the casefold-to-original position mapping". Wrap the 136-character docstring line near line 42. Add `.checks` to the no-git fallback's skipped directories.
2. `bug-0132` follow-ups (`tests/test_validate_skills_composition.py`, `docs/spec/validate-skills.conformance.md`): a quoted guard with a delimiter row directly under it (`> If ... now\n> |---|\n> | run; otherwise skip |`) must be reported; controls for a wrap line made only of pipes and spaces (`| |`) and for a line starting with dashes and a pipe and then text (`--flag|other; otherwise skip it.`) must keep their own "; otherwise". Correct the S-030 row's mutation claim if it overstates.
3. `bug-0130` follow-ups (`tests/test_reader_names_its_source.py`, `.agents/skills/domain-language/SKILL.md`, `.claude-plugin/`, `docs/spec/zen-config.conformance.md`): the test strips HTML comments before matching; rewrap the 172-character line in the skill and regenerate the marketplace; remove the doubled blank line in the conformance matrix.
4. `chore-0135` follow-ups (`tests/test_run_checks.py`, `scripts/check-citations.py`, `docs/spec/cloud-executable.md`): a test that `main()` with the real gate set passes the keep-output directory (kills "main keeps nothing"); a test of the write-failure branch (prints "full output not kept", verdict unchanged); drop "on its own branch" from the `KeptOutputTests` docstring; add `.checks` to `check-citations.py`'s `UNINDEXED`. Add a dated note beside the Output row of `docs/spec/cloud-executable.md` (around line 373) naming the "full output: <path>" line printed under a failed or could-not-run gate and the gitignored `.checks/` directory the command writes, recorded as "approved by Hans Havlik on 2026-12-08 in the round 7 decision round"; leave the approved text itself as it is, and change no `status` or `approved_digest`.
5. `docs/reviews/2026-11-25-plan-f4-issue-to-pr.md`: the closing paragraph names the label by its text, `ready-for-agent` (the role key `role.ready-agent` holds it), so it cannot be read as a literal label `role.ready-agent`.
6. `docs/reviews/2026-12-08-test-suite-flake-diagnosis.md`: replace every local absolute path with `<scratchpad>` or `<worktree>`, and say once, near the top, that they were substituted; the maintainer decided the history keeps the old text. Make the field headings sentence case if the systematic-debugging record contract allows it (it names the fields; a capital first letter is still the field).
7. `CHANGELOG.md`: in `### Unreleased`, the round 6 paragraph says its amendments (add `sitrep`'s) were re-approved on 2026-12-08 in round 7 rather than still pending; Round 4's "refined" no longer covers `vet-skill`, whose real use needed no change (`feat-0113`); add a Round 7 paragraph in the same shape, measured at the branch head, naming this round's quests. In the `v0.2.0` entry, the "Not yet a version" sentence becomes true (the tag exists, `VERSION` says 0.2.0). Shorten the `chore-0129` task-log line to under 300 characters. Touch no other task-log line.
8. `docs/reviews/README.md`: rows for the round 6 plan, the round 7 plan and the flake diagnosis record, in the file's own shape; the F1 to F5 rows say they were answered on 2026-12-08. `README.md`: "What's new" gains rounds 6 and 7 in its existing shape, linking the plans.

**Out of scope:** `ROADMAP.md`, the round plan, the memory, any quest file, any spec's `status` or `approved_digest`, any other behaviour change.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] Every new test fails at the red commit and passes at the head; each named mutation is killed.
- [ ] `python scripts/build-adapters.py --marketplace` leaves no diff.
- [ ] At the head, no tracked file names a local absolute path under the maintainer's home directory.
- [ ] The `changelog lines` gate no longer warns on the `chore-0129` line.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
