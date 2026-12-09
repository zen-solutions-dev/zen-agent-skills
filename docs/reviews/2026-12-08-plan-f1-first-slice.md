# Plan F1, slice 1: one improvement-loop run by hand

Status: **plan only, nothing built, run or scheduled.** Written 2026-12-08 by the round 8 orchestrator for quest [`chore-0139`](../../.quests/done/chore-0139-plan-the-improvement-loops-first-slice.md), with the maintainer's answers taken through the question picker the same day. It decomposes the first step of [Plan F1](2026-11-25-plan-f1-improvement-loop.md)'s "Smallest first slice", whose four questions round 7 answered: this repository first, a claude.ai scheduled task as the eventual runtime, the maintainer merges every loop pull request for two weeks, and at most one loop pull request open at a time.

## What slice 1 is

One run of the loop, started by a person, with no schedule: a fresh session reads a short written loop brief, runs `improve-architecture` over this repository, builds only the top candidate that is a two-way door, and opens one draft pull request into `developer`. The maintainer reviews that pull request in full. The run's record is the dogfood record the brief needs before the loop is scheduled (slice 2) or any merge policy changes (slice 3).

```mermaid
flowchart LR
  B[feat-0129: write the loop brief] --> R[feat-0130: one cloud session runs it by hand]
  R --> P[One draft PR into developer]
  P --> M[Maintainer reviews in full, merges or closes]
  M --> D[Dogfood record]
  D --> S[Slice 2: the schedule, a later plan]
```

## The maintainer's answers (2026-12-08, through the question picker)

| Question | Answer |
|---|---|
| Where the loop brief lives | A reference beside `improve-architecture`'s own, `.agents/skills/improve-architecture/references/improvement-loop.md`; no new skill |
| How a run recognises a loop pull request, for the one-open brake | By branch prefix only: loop branches are `zen/loop-<YYYY-MM-DD>`, and a run lists open pull requests whose head starts with `zen/loop-`. No repository label |
| Where the by-hand run happens | A claude.ai cloud session he starts by hand in the saved environment the schedule will later use, so slice 1 also proves the runtime |
| What the first run covers | The whole repository; build only the top candidate that is a two-way door under `A8` guard 2, and list every one-way candidate in the report, unbuilt |

## The quests (ids reserved; quest files are written when each is about to be built)

| Id | What | Mode and door | Touches | Acceptance |
|---|---|---|---|---|
| `feat-0129` | Write the loop brief: the brake check (an open `zen/loop-` pull request means skip the day, saying so; two loop pull requests in a row closed unmerged means stop and report), the scope and the two-way filter, the build path (`new-quest`, `tdd`, `house-review`, the acceptance command, `pr-describe`), the branch name, the report it leaves on the pull request, and the prompt a scheduled task would pass | `afk`; two-way (a new reference file, no spec, no check) | `.agents/skills/improve-architecture/references/`, `.agents/skills/improve-architecture/SKILL.md` (one pointer line), `.claude-plugin/` | `python scripts/run-checks.py`, and a reader with only the brief can say what a run does on a day an open loop pull request exists |
| `feat-0130` | One by-hand cloud run with the brief, its pull request reviewed by the maintainer, and the dogfood record written | `hitl`; the run's own door is whatever its candidate is, and the brief builds only two-way ones | `docs/reviews/` (the dogfood record) | a draft pull request exists and the maintainer's review is recorded, or the run's report records that no two-way candidate was found; either way and the record names `improve-architecture` as `` `improve-architecture` `` |

`feat-0130` depends on `feat-0129`, and on the maintainer having a saved claude.ai environment for this repository; setting that up is his step, and no agent creates it.

## Risks this slice keeps small

- **Nothing to build.** Under `A8` guard 2 most of this repository's code is one-way: a change to any check or test the acceptance command runs, or to an approved spec, is one. The first run may find no two-way candidate at all. That is a valid outcome: the brief says to open no pull request, and to leave the report as the run's record instead.
- **Credentials.** The claude.ai runtime keeps no model key in the repository (Plan F1, risk 3). The cloud session pushes with the environment's own GitHub access; the brief opens draft pull requests only and never merges.
- **Cost.** One run, by hand, once. The daily cost question returns with slice 2.

## What is not decided here

The schedule itself (slice 2), the two-week review window's end, and any `merge_policy` change (slice 3) each wait for their own plan with the maintainer, after `feat-0130`'s record exists.
