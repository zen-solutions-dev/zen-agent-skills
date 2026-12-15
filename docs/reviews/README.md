# Reviews, plans and audits

Dated reports about this kit, one per pass. None is loaded into a session unasked; task files and changelog lines link into them, so they stay where they are. Status is as of each row's last change (most recently 2026-12-09): **historical** means a record of a finished pass, **live** means work still executes against it.

| Report | Date | Status | What it produced |
|---|---|---|---|
| [Pre-publication review](2026-08-29-pre-publication-review.md) | 2026-08-29 | historical | Security and reliability findings filed as task files before publication |
| [Security and reliability review](2026-08-31-security-reliability-review.md) | 2026-08-31 | historical | The second pre-publication pass, over the code and hostile-input surfaces the first did not cover |
| [Optimization and gap review](2026-09-01-optimization-and-gap-review.md) | 2026-09-01 | historical | Roadmap candidates and issues worth resolving |
| [Kit refresh audit](2026-10-kit-refresh-audit.md) | 2026-10-20 | historical | The 2026-10 refresh against current Claude Code guidance (`chore-0094`), including the rationale move out of `AGENTS.md` |
| [2026-11 overhaul plan](2026-11-overhaul-plan.md) | 2026-11-23 | historical | The 2026-11 overhaul (`chore-0095`, `feat-0076` to `feat-0080`), pull request #98 |
| [2026-11 overhaul verification](2026-11-overhaul-verification.md) | 2026-11-23 | historical | Independent verification of that overhaul (`A7`) |
| [Architecture review](2026-11-architecture-review.md) | 2026-11-23 | historical | `improve-architecture`'s promotion run (`feat-0088`) |
| [Retro over pull request 108](2026-11-retro-pr-108.md) | 2026-11-23 | live | `retro`'s promotion run (`feat-0087`); proposals `R-001` to `R-008`, of which `R-003` and `R-004` are still owed |
| [`feat-0051` decisions](2026-11-feat-0051-decisions.md) | 2026-11-23 | live | The decisions record the open `feat-0051` evaluation harness builds against |
| [Marjana inventory](2026-11-24-marjana-inventory.md) | 2026-11-24 | live | Proposals `P1` to `P13` the 2026-11-24 Marjana overhaul executes |
| [Sources delta](2026-11-24-sources-delta.md) | 2026-11-24 | live | What Matt Pocock's skills teach that the kit had not adopted; feeds the Marjana workstreams |
| [Marjana plan](2026-11-24-marjana-plan.md) | 2026-11-24 | live | The approved plan and decisions `D1` to `D4` for the Marjana overhaul (`chore-0099` to `feat-0095`) |
| [Architecture review of `scripts/`](2026-11-24-improve-architecture-scripts.md) | 2026-11-24 | historical | An `improve-architecture` run over `scripts/` at `4b41861`, report only, with no candidate picked |
| [Marjana verification](2026-11-24-marjana-verification.md) | 2026-11-24 | historical | Independent verification (`A7`) of the Marjana integration branch for `feat-0095` |
| [Retro over the Marjana orchestration](2026-11-24-retro-marjana.md) | 2026-11-24 | historical | `retro` at the close of `feat-0095`: proposals for the maintainer, report only |
| [Skills coverage map](2026-11-25-skills-coverage-map.md) | 2026-11-25 | live | All 39 of Matt Pocock's skills against this kit, the rules that block adoption, and what each adoption takes |
| [Podcast extraction](2026-11-25-podcast-extraction.md) | 2026-11-25 | live | Notes from the full "How to Actually Code with AI" podcast: the loop, the practices, 34 items new to the kit |
| [Marjana decisions](2026-11-25-marjana-decisions.md) | 2026-11-25 | live | The maintainer's answers to the Marjana decision sheet, verbatim, and what is still open |
| [Round 2 handoff](2026-11-25-round-2-handoff.md) | 2026-11-25 | historical | The brief the round 2 orchestrating session starts from |
| [Marjana round 2: plan](2026-11-25-marjana-r2-plan.md) | 2026-11-25 | historical | The approved plan for round 2, integration branch `zen/marjana-r2-2026-11-25` |
| [Marjana round 2: verification](2026-11-25-marjana-r2-verification.md) | 2026-11-25 | historical | Independent verification of round 2's integration branch against `ba0209f` |
| [Retro over Marjana round 2](2026-11-25-retro-marjana-r2.md) | 2026-11-25 | historical | `retro` over the round 2 orchestration, proposals from `R-304`, report only |
| [Rollout, first adopter](2026-11-25-rollout-first-adopter.md) | 2026-11-25 | live | Campaign G's first slice in the Zen product app, and eight findings for the kit |
| [Rollout round 3: plan](2026-11-25-rollout-r3-plan.md) | 2026-11-25 | live | The answers, children and doors for the round after the first adopter run; its skills are in [the dogfood record](2026-11-26-dogfood/rollout-r3.md) |
| [Plan F1: daily improvement loop](2026-11-25-plan-f1-improvement-loop.md) | 2026-11-25 | live | Plan only (`chore-0110`): a scheduled `improve-architecture` run opening one pull request; asks which repositories; its questions answered 2026-12-08, nothing built yet |
| [Plan F2: knowledge wiki](2026-11-25-plan-f2-knowledge-wiki.md) | 2026-11-25 | live | Plan only (`chore-0111`): a private wiki fed by the maintainer's channels, outside this repository; its questions answered 2026-12-08, nothing built yet |
| [Plan F3: shared vocabulary](2026-11-25-plan-f3-shared-vocabulary.md) | 2026-11-25 | live | Plan only (`chore-0112`): `GLOSSARY.md` as the one vocabulary for kit, website and courses; its questions answered 2026-12-08, nothing built yet |
| [Plan F4: issue-to-PR loop](2026-11-25-plan-f4-issue-to-pr.md) | 2026-11-25 | live | Plan only (`chore-0113`): labelled issues on public repositories become draft pull requests; its questions answered 2026-12-08, nothing built yet |
| [Plan F5: sandboxed runs](2026-11-25-plan-f5-sandboxed-runs.md) | 2026-11-25 | live | Plan only (`chore-0114`): running untrusted code and skills with no secrets, network or write path; its questions answered 2026-12-08, nothing built yet |
| [Rollout campaign map](2026-11-25-plan-rollout-campaign.md) | 2026-11-25 | live | Plan only (`chore-0115`): installing and proving the kit in each of the maintainer's repositories, the Zen product app first |
| [Draft promotions, 2026-11-27: plan](2026-11-27-promotions-plan.md) | 2026-11-27 | live | The promotion review of twelve drafts, the maintainer's answers, and the children |
| [Kit round 5: plan](2026-11-30-kit-r5-plan.md) | 2026-11-30 | historical | The maintainer's answers, children, doors and record for the gates-and-seams round |
| [Research refresh](2026-12-01-research-refresh.md) | 2026-12-01 | live | What the people Hans follows published 2026-11-25 to 2026-12-01: Matt Pocock's 11 commits since `d653911` and the other creators' posts, with a recommendation per item and six questions |
| [Kit round 6: plan](2026-12-07-kit-r6-plan.md) | 2026-12-07 | historical | The maintainer's answers, children and record for the round that promoted `systematic-debugging` and added the orchestrator claim; its dogfood records are under [`2026-12-07-dogfood/`](2026-12-07-dogfood/) |
| [Kit round 7: plan](2026-12-08-kit-r7-plan.md) | 2026-12-08 | historical | The maintainer's answers, children and record for the round of re-approvals, three bug fixes, the flake hunt and the F1 to F5 answers |
| [`test suite` flake diagnosis](2026-12-08-test-suite-flake-diagnosis.md) | 2026-12-08 | historical | `chore-0133`'s `systematic-debugging` record: the 2026-12-07 gate failure not reproducible in 11 concurrent runs; its follow-ups became `chore-0135` |
| [Kit round 8: plan](2026-12-08-kit-r8-plan.md) | 2026-12-08 | historical | The maintainer's answers, children, doors and record for the round that gives each acceptance run its own install home |
| [Plan F1, slice 1](2026-12-08-plan-f1-first-slice.md) | 2026-12-08 | live | Plan only (`chore-0139`): the loop brief and one by-hand cloud run, `feat-0129` and `feat-0130`, with the maintainer's answers |
| [Kit round 9: plan](2026-12-09-kit-r9-plan.md) | 2026-12-09 | historical | The maintainer's answers, children, doors and record for the round that builds the "Ready to share: v0.3.0" chain |
| [Xcode agents research](2026-12-09-xcode-research.md) | 2026-12-09 | live | `chore-0145`, research only: which agents Xcode hosts, what they load and from where, whether `install.py` reaches them, and the by-hand Mac checks still owed |
| [Kit round 10: plan](2026-12-14-kit-r10-plan.md) | 2026-12-14 | live | The maintainer's answers, children, doors and record for the round of the F1 loop brief, install hardening and the hook command shape |

Dogfood records for the Marjana workstreams are under [`2026-11-24-dogfood/`](2026-11-24-dogfood/). Round 2's are under [`2026-11-25-dogfood/`](2026-11-25-dogfood/), and rollout round 3's under [`2026-11-26-dogfood/`](2026-11-26-dogfood/).

When a pass finishes, change its row to historical in the same change; a new report adds a row.
