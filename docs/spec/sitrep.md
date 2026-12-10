---
title: sitrep
status: approved
---

# sitrep

Behavioral contract for the sitrep: a personal board generated from a repository's own records, with
an evidence tier on every figure, placed into the person's local sessions when they start. Drafted
2026-09-11 by the `spec-author` skill for Hans Havlik, and self-checked to `ready` with the
`spec-quality` lens. A forward spec: nothing implements it yet.

**Approved by Hans Havlik on 2026-09-11**, with his answers to two of the three Open Questions
folded in: the name stays `sitrep`, and a repository's board configuration is committed in that
repository.

**Amended 2026-09-11 by `chore-0093`, and re-approved by Hans Havlik the same day.** The spike the third Open
Question called for settled it: a prompt a person typed can be told apart from one nobody typed,
but from the session transcript, which marks each prompt's author, and not from the prompt hook's
own input, which carries only the prompt. So the watermark moves when the next board is
generated rather than at the moment of the message. `S-022` and `S-025` state their outcome at
the next board, the session-moments table under Proposed Surface changed to match, a term was
added for a prompt typed by a person, `S-040` is new, and the configuration file is named
`.sitrep.json`.

**Amended again 2026-09-11 for `feat-0071`, approved by Hans Havlik the same day.** The
readiness gate found that the Non-Goal excluding other harnesses contradicted the hooks module's
rule that every hook is wired into each harness it supports (`tests/test_hooks.py`). That
Non-Goal and the registration Constraint now say the session-start hook is wired into Codex and
opencode as well. `S-032` still holds there, because the sitrep counts as installed only when
the skill sits in the person's own user-scope install.

**Amended 2026-11-25 by `feat-0101`** (the rename from tasks to quests, maintainer decision R2-4 in
the [round 2 plan](../reviews/2026-11-25-marjana-r2-plan.md)): task files are read from `.quests/`,
and from `.tasks/`, the old name, as an alias (S-010 as amended, new S-041). **This amendment needs
the maintainer's re-approval in the round 2 pull request.**

**Amended 2026-11-25 by `feat-0103`** (maintainer decision R2-10 in the
[round 2 plan](../reviews/2026-11-25-marjana-r2-plan.md): warn on an old name, remove the aliases at
the second tagged release): a board reading files tracked under `.tasks/` carries a notice that the
alias expires (new S-042). **This amendment needs the maintainer's re-approval in the round 2 pull
request.**

**Noted 2026-11-25, round 2 close** (the maintainer's answer to the whole-branch review's S3): the
expiry is named by version, "v0.2.0 warns; v0.3.0 removes the old names", in place of "the kit's
second tagged release", in S-042 and the notice. **For re-approval with the amendment above.**

**Note 2026-11-25:** example repository names in this contract were neutralised (to `sample-app`), at the maintainer's decision; no behaviour changed.

**Amended 2026-11-30 by `feat-0111`** (the order decided by the maintainer on 2026-11-30, in the
round 5 decision round): the integration branch is chosen from `.sitrep.json`, then the
`base_branch` key of the `zen-config` block in `docs/agents/zen.md` ([`zen-config`](zen-config.md)),
then `origin`'s default branch, then `main`. A `base_branch` is looked for first as `origin`'s
remote-tracking branch and then as a local branch; one that names neither is reported and the
discovery steps follow, by sitrep's own reading of such a value, which the `zen-config` Readers
table's `sitrep` row records (reworded 2026-12-06; see below);
`base_branch: none` means the repository has no integration branch. The integration branch is now
a figure on the board, with the tier its source earns. New S-043 to S-049, S-039 as amended, and
the Constraints, Evidence tiers and board configuration tables below. **The order was decided; this
amended text was re-approved by Hans Havlik on 2026-12-07 in the round 6 decision round**, with its
three behaviour choices: `base_branch: none` means there is no such branch; a `base_branch` naming
no branch is reported, then discovery follows; `origin/<name>` is tried before the local branch.
The digest is the maintainer's to record.

**Amended 2026-12-06 by round 5's fix round, re-approved by Hans Havlik on 2026-12-07 in the round 6
decision round.** The paragraph above justified S-046 by the `zen-config` Readers rule, which treats as
absent a value outside a closed set or a path that does not exist; a `base_branch` naming no branch
is neither. Reporting it and discovering the integration branch is this contract's own reading, and
the `zen-config` contract's Readers table now lists `sitrep` with it. No scenario's obligation
changes. The digest is the maintainer's to record.

**Amended 2026-12-07 by `chore-0126`**, on the maintainer's decision, in the round 6 decision
round on 2026-12-07, to rename the branch the board compares against; this text carrying the
rename was re-approved by Hans Havlik on 2026-12-08 in the round 7 decision round. That branch is named the **base branch**, in the
figure, the notices `no base branch`, `no base branch: docs/agents/zen.md sets
base_branch: none` and `base branch not found: <ref>`, the scenarios and the surface below. The
glossary keeps "integration branch" for the branch an orchestrator lands children on, which is a
different thing. The `.sitrep.json` key `integration_branch` and `build_board()`'s `integration`
argument keep their names, because adopters' files and callers already use them. No scenario's
obligation changes beyond the names. `status` is left as it is; the digest is the maintainer's to
record.

**Amended 2026-12-09 by `chore-0142`**, under maintainer decision R2-10 (v0.2.0 warns, v0.3.0
removes the old names) and the shape the maintainer approved on 2026-12-09, **pending the
maintainer's re-approval.** `.tasks/` is no longer read. With task files under `.tasks/` and no
task file under `.quests/`, the board carries a notice naming the move, `git mv .tasks .quests`, and
how many files went unread, and shows waiting on you and blocked as not known, tier White, never a
Green zero: the maintainer's choice on 2026-12-09 (S-010 and S-042 as amended, and the White row
under Evidence tiers). "No task file under `.quests/`" includes a `.quests/` holding only a
scaffolded README and a tracked `.quests` link to `.tasks/`, whose notice names removing the link
before the move. Beside task files under `.quests/`, a reworded notice says how many files under
`.tasks/` went unread (S-041 as amended). The two scenarios do not overlap: S-042 is the board with
no task file under `.quests/`, S-041 the board with task files under both.
Changed since you caught up counts a closure or an update only when the file's destination is
under `.quests/`; `.tasks/` counts only as the source of a rename, so the commit that moves it
closes nothing, and a file added under `.tasks/done/` closes nothing either. A `.tasks` link to
`.quests` raises no notice. The Constraints line on the old directory changes to match. `status` is
left as it is; the digest is the maintainer's to record.

## Problem

Agent sessions produce work faster than the person directing them can hold its state, and that state
is written down in several places that disagree: task files, the roadmap, the changelog, dated status
documents and published pages. On 2026-09-10, in a sample application repository (`sample-app`), a remaining-work figure of
`1,085` sat in several documents while the tool that computes it reported `1,088`.

A status report written from memory is wrong in both directions, and nothing marks which way. The same
day, a hand-written founder queue listed three items and called them the whole list. Reading the task
files found eight, five of them unanswered open questions that no session had surfaced.

Every figure in prose looks equally solid. In one week of planning, four quoted figures were wrong and
read exactly like the right ones: a simulator result quoted as `74` that is about `75` give or take two
across seeds, a run count roughly doubled by counting entries instead of runs, a threshold called
unmeasured that had been measured against 172 items, and a diagnosis built on two mistyped field names
that each returned empty and were read as absence. An untracked local file looks like state too: a
simulator output left in `sample-app`'s `content-engine/out/` reported 70 skills mastered where a fresh
run reported 74.

A prototype in `sample-app` (`scripts/status-page.mjs`, tasks `feat-0059` and `feat-0060`, now parked in
its own draft pull request) showed that deriving the board from the repository works, and how it goes
wrong. It dropped the only P1 from the queue, because it counted a task as answered when a decision
existed anywhere in the file, including above a newer question. It reported nothing in progress while a
worktree held uncommitted work, because no task file ever says `in_progress`. It cleared the person's
"since you last looked" marker whenever any session started. And it drew a blocked count in green.

This kit already reports what agents did, across every project, in
[`agent-observatory`](agent-observatory.md), and Claude Code's Agent View (Anthropic) lists which
sessions are running. Neither says what is true about the work, what is waiting on the person, or how
far to trust a number.

## Goals

1. Generate a board for one repository from its own tracked records, showing what waits on the person,
   what is blocked, what is in flight, and what changed since the person last caught up.
2. Give every figure on the board an evidence tier derived from where the figure came from, never
   higher than its source supports.
3. Place a short sitrep into the person's local interactive sessions when they start, leading with what
   waits on the person, without ever blocking the session or recording a hook failure.
4. Tell every such session how the person expects to be reported to.
5. Keep a "last caught up" watermark that belongs to the person and moves only when they reply.
6. Render the board as a page on two colour axes that never share a role: gear-rarity colours for
   evidence tier, and red, amber, green and grey for status.
7. Produce a board for any git repository, including one with no task tracking.
8. Emit the board as one versioned machine-readable document, so that a later cross-project view reads
   boards rather than re-deriving them.
9. Reach only a person who installed it.

## Non-Goals

- Reporting what agents did, which skills ran, what anything cost, or run health. That is
  `agent-observatory`.
- Listing which sessions are running or waiting for input. That is Claude Code's Agent View.
- A view across every repository at once. The intended home is a later amendment to
  `agent-observatory`; this spec only makes the board readable for it (Goal 8).
- Cloud sessions. Decided by Hans Havlik on 2026-09-11: local sessions first, cloud once proven.
- Blocking anything: no CI gate, no refused commit, no refused session. Decided by Hans Havlik on
  2026-09-11: display only.
- A status line, whose rendering in the Claude desktop app is unverified.
- Behaviour tuned for any harness other than Claude Code. The hooks module wires every hook into
  each harness it supports, so the session-start hook is wired into Codex and opencode too, where
  those wirings reach only a repository that ships `.agents/hooks/`. Only Claude Code's transcript
  marks which prompts a person typed, so elsewhere the watermark never moves (`S-040`). The board
  itself runs anywhere Python does.
- Pull request state, or anything else that needs a network service. The board reads the local clone
  only; an unmerged branch is visible there, and that is what in flight reports.
- Push notifications.
- Hand-written narrative inside the page.

## Constraints

- Standard-library Python only, running on Windows, macOS and Linux, per the conventions section of
  [`AGENTS.md`](../../AGENTS.md).
- Every hook honours the contract in [`.agents/hooks/README.md`](../../.agents/hooks/README.md) in the
  reminder shape. Its registration names the interpreter by the rule `hook_interpreter()` in
  [`install.py`](../../scripts/install.py) applies, never a bare `python3`, which on Windows is a
  Microsoft Store stub (`bug-0050`).
- The Claude Code registration is at user scope only, printed by `install.py --with-hooks` for the
  person to place, and no repository commits a Claude Code registration for the sitrep. This kit's
  committed Codex and opencode wirings carry it, as they carry every hook in the module.
- The skill enters the kit as a draft (`metadata.status: draft`), which `install.py` places under no
  profile until the author blesses it, per the contribution bar in `AGENTS.md` and `S-015` of
  [`install.md`](install.md).
- Task files are read in the format that
  [`init-worktracking`](../../.agents/skills/init-worktracking/SKILL.md) scaffolds: frontmatter `id`,
  `title`, `status`, `priority` and `depends_on`, with completed tasks under `.quests/done/`.
  A repository that still keeps them under `.tasks/`, their directory before the rename to quests,
  is not read since v0.3.0, and the board names the move (S-041, S-042).
- `docs/agents/zen.md` is read as the [`zen-config`](zen-config.md) contract's Readers rule says: only
  from a block that parses, at a `config_version` this reader knows (`1`), without running the
  validator, and only for `base_branch` (S-043 to S-048, from `feat-0111`).
- The tier ladder and the status meanings under Proposed Surface are the single definition. The rules
  module that restates them for agents uses the same names.

## Scenarios

### Scenario S-001: an open question with no decision below it waits on the person

- **Given** an open task file whose body has an `Open question` heading and no `Decision` heading
  anywhere below it
- **When** the board is generated
- **Then** the task is listed under waiting on you with the reason `open question`

### Scenario S-002: a decision above a newer question does not answer it

- **Given** an open task file whose body has a `Decision` heading and, below it, an `Open question`
  heading with no `Decision` heading after that
- **When** the board is generated
- **Then** the task is listed under waiting on you with the reason `open question`

### Scenario S-003: a decision below a question answers it

- **Given** an open task file whose `Open question` heading is followed, later in the body, by a
  `Decision` heading
- **When** the board is generated
- **Then** the task is not listed under waiting on you

### Scenario S-004: work held for a human eye waits on the person

- **Given** an open task file with a heading that contains the words `held open for a human eye`, in
  any letter case
- **When** the board is generated
- **Then** the task is listed under waiting on you with the reason `needs a human eye`

### Scenario S-005: a closed task never waits on the person

- **Given** a task file under `.quests/done/` whose body has an `Open question` heading with no
  `Decision` heading below it
- **When** the board is generated
- **Then** the task is not listed under waiting on you

### Scenario S-006: waiting entries are ordered by priority

- **Given** tasks waiting on the person with different priorities, two of them sharing a priority
- **When** the board is generated
- **Then** waiting on you lists them from P1 downward, and the two with the same priority in id order

### Scenario S-007: a task with an unfinished dependency is blocked

- **Given** an open task whose `depends_on` names a task id that has no file under `.quests/done/`
- **When** the board is generated
- **Then** blocked lists the task and names each dependency that is not done

### Scenario S-008: uncommitted work in a worktree is in flight

- **Given** a worktree of the repository with uncommitted changes, and no task file carrying
  `status: in_progress`
- **When** the board is generated
- **Then** in flight lists that worktree with its branch and the number of paths git reports as
  changed, carrying tier Purple

### Scenario S-009: a branch with unmerged commits is in flight

- **Given** a local branch holding commits that the base branch does not contain
- **When** the board is generated
- **Then** in flight lists that branch with the number of those commits

### Scenario S-010: a repository without task tracking still gets a board

- **Given** a git repository with no `.quests/` directory and no task file tracked under `.tasks/`
- **When** the board is generated
- **Then** the board carries in flight and changed since you caught up, carries the notice
  `no task tracking`, and lists nothing under waiting on you or blocked

### Scenario S-011: changes since the watermark are summarised

- **Given** that since the watermark one task file moved into `.quests/done/` and another task file
  changed in place
- **When** the board is generated
- **Then** changed since you caught up gives the number of commits since the watermark, lists the
  first task as closed and the second as updated

### Scenario S-012: a count over a tracked file is Purple

- **Given** a figure declared with kind `count` over a JSON file that git tracks
- **When** the board is generated
- **Then** the figure shows the number of elements its selection yields at the current revision,
  carries tier Purple, and names the file as its provenance

### Scenario S-013: a value read from a tracked file is Blue

- **Given** a figure declared with kind `value` over a JSON file that git tracks
- **When** the board is generated
- **Then** the figure shows the value at its selection, carries tier Blue, and names the file as its
  provenance

### Scenario S-014: a task entry is Green

- **Given** a task listed anywhere on the board
- **When** the board is generated
- **Then** its entry carries tier Green and names its task file as its provenance

### Scenario S-015: anything from an untracked file is White

- **Given** a figure declared over a file that git does not track, including one declared as a count
  or pinned to a test
- **When** the board is generated
- **Then** the figure carries tier White and is labelled `untracked`

### Scenario S-016: a pinned figure whose test exists is Gold

- **Given** a figure of kind `count` or `value` over a tracked file, pinned to a test name that a
  tracked test file contains
- **When** the board is generated
- **Then** the figure carries tier Gold and names the test

### Scenario S-017: a pinned figure whose test is missing is downgraded and reported

- **Given** a figure pinned to a test name that no tracked test file contains
- **When** the board is generated
- **Then** the figure carries the tier its source earns without the pin, and the board carries a
  notice naming the figure and the missing test

### Scenario S-018: a hand-entered value is White and shows who said so

- **Given** a value entered by hand in the repository's board configuration with a stated source
- **When** the board is generated
- **Then** the value carries tier White and shows its stated source

### Scenario S-019: a count of entries carries the tier of what it counts

- **Given** a count of board entries, such as the number waiting on you, whose entries do not all
  carry the same tier
- **When** the board is generated
- **Then** the count carries the lowest tier among the entries it counts

### Scenario S-020: a figure that cannot be read is a notice, not a guess

- **Given** a figure whose declared file is missing, is not JSON, or holds nothing at the declared
  selection
- **When** the board is generated
- **Then** the board shows no value for that figure and carries a notice naming the figure and what
  went wrong

### Scenario S-021: a first look covers the last seven days

- **Given** a person with no watermark for the repository
- **When** the board is generated
- **Then** changed since you caught up covers the commits on the current branch dated within the last
  seven days, and the watermark kind is `first-look`

### Scenario S-022: a reply moves the watermark to the revision the person was shown

- **Given** a session whose sitrep described revision A, and a commit B made after the sitrep was shown
- **When** the person sends a message in that session
- **Then** the next board generated for that person has its watermark at A with the kind
  `caught-up`, lists B under changed since you caught up, and nothing inside the repository has
  changed

### Scenario S-023: a session the person never writes in leaves the watermark alone

- **Given** a session that received a sitrep and in which the person sends no message, such as a
  background or sub-agent session
- **When** that session ends
- **Then** the person's watermark for the repository is what it was before the session started

### Scenario S-024: a watermark on a vanished commit resets to a first look

- **Given** a watermark naming a commit that the repository no longer contains
- **When** the board is generated
- **Then** changed since you caught up covers the last seven days, the watermark kind is `reset`, and
  the board carries the notice `watermark reset`

### Scenario S-025: each person has their own watermark

- **Given** two people who have each installed the sitrep and each have a watermark for the same
  repository
- **When** one of them sends a message after being shown a sitrep
- **Then** the next board for that person reflects the move, and the next board for the other
  person does not

### Scenario S-026: an explicit since leaves the watermark alone

- **Given** a person whose watermark for the repository is revision A
- **When** the board is generated with `--since B`
- **Then** changed since you caught up covers the commits since B, the watermark kind is `explicit`,
  and the person's stored watermark is still A afterwards

### Scenario S-027: a session opens with the sitrep, waiting on you first

- **Given** a person who installed the sitrep
- **When** they start a local interactive session inside a git repository, including a resume, a clear
  or a compaction
- **Then** the session's context contains the sitrep, with its sections in the order waiting on you,
  changed since you caught up, in flight, blocked, notices

### Scenario S-028: a long section is cut short and says how many more

- **Given** a sitrep section holding more entries than the display limit
- **When** the sitrep is produced
- **Then** the section shows its first entries in the section's order, up to the limit, and ends with
  a line giving how many more there are

### Scenario S-029: the session is told how the person expects to be reported to

- **Given** a person who installed the sitrep
- **When** a session starts inside a git repository
- **Then** the session's context carries the reporting rules listed under Proposed Surface, alongside
  the sitrep

### Scenario S-030: a sitrep that cannot be produced never stops the session

- **Given** a git repository in which the board cannot be produced, such as one holding a task file
  that cannot be read, or git itself failing
- **When** a session starts there
- **Then** the session start is not blocked, the session's transcript records no hook failure for
  it, and its context carries one line saying the sitrep could not be produced and why

### Scenario S-031: outside a git repository nothing is added

- **Given** a person who installed the sitrep
- **When** they start a session in a directory that is not inside a git repository
- **Then** nothing is added to the session's context, and the session's transcript records no hook
  failure

### Scenario S-032: a person who has not installed it sees nothing

- **Given** one person who installed the sitrep and another who did not, both working in the same
  repository
- **When** the second person starts a session there
- **Then** that session's context carries no sitrep and no reporting rules

### Scenario S-033: status and evidence never share a colour

- **Given** a board holding waiting, blocked, in-flight, closed and planned entries, and figures of
  every tier
- **When** the page is rendered
- **Then** waiting and blocked entries are marked red, in-flight amber, closed green and planned grey,
  each tier appears in its own rarity colour, and no status is marked with a tier colour nor any tier
  with a status colour

### Scenario S-034: every figure on the page shows its tier and provenance

- **Given** a board with figures of every tier
- **When** the page is rendered
- **Then** each figure shows its value, its tier by name and by colour, and its provenance

### Scenario S-035: the page is written only where asked

- **Given** a request for the page at a path
- **When** the page is rendered
- **Then** exactly one file is created or replaced, at that path

### Scenario S-036: generating a board changes nothing in the repository

- **Given** a repository with a clean or a dirty working tree
- **When** the board is generated as text, as a document, or as a page
- **Then** the working tree, the index, every ref and the history are unchanged, apart from the page
  file when the requested page path lies inside the repository

### Scenario S-037: the board needs no network

- **Given** a machine with no network connection
- **When** the board is generated
- **Then** the board is complete, and at no point does the sitrep open a network connection

### Scenario S-038: the board is available as one versioned document

- **Given** any git repository
- **When** the board is requested with `--json`
- **Then** the output is one JSON document carrying the schema version, the repository, the revision it
  describes, when it was generated, the watermark and its kind, and the same entries, figures, tiers
  and notices that the page shows

### Scenario S-039: a repository with no base branch reports no branches and says so

Amended 2026-11-30 by `feat-0111`: the Given now also excludes a usable `base_branch`.

- **Given** a repository whose board configuration declares no base branch, whose
  `docs/agents/zen.md` sets no `base_branch` that names a branch (S-046, S-047), with no remote named
  `origin` and no branch named `main`
- **When** the board is generated
- **Then** in flight lists no branches, still lists worktrees with uncommitted changes, and the board
  carries the notice `no base branch`

### Scenario S-040: a prompt nobody is marked as typing never moves the watermark

- **Given** a session that received a sitrep and holds prompts, none of which its transcript marks
  as typed by a person, such as a print-mode run
- **When** the next board is generated
- **Then** that session does not move the person's watermark


### Scenario S-041: the tracker's old name is not read

Added 2026-11-25 by `feat-0101`. Amended 2026-12-09 by `chore-0142`, pending the maintainer's
re-approval.

- **Given** a repository that tracks task files under `.tasks/`, the tracker's name before the
  rename to quests, beside task files under `.quests/` (with no task file under `.quests/`, S-042
  applies instead)
- **When** the board is generated
- **Then** only `.quests/` is read, and the board carries a notice saying how many files under
  `.tasks/` went unread and naming the fix: finish the move with `git mv` into `.quests/`
- **And when** the history since the watermark moves the files from `.tasks/` to `.quests/`, or adds
  a file under `.tasks/done/`
- **Then** changed since you caught up counts a task closed or updated only when its file's
  destination is under `.quests/`: a file already under a `done/` directory that only moved between
  the two names is not listed as closed, and a file added under `.tasks/done/` closes nothing
- **And** a `.tasks` link to `.quests` raises no notice


### Scenario S-042: a tracker only under its old name is named, not counted

Added 2026-11-25 by `feat-0103`. Amended 2026-12-09 by `chore-0142`, pending the maintainer's
re-approval.

- **Given** a repository with task files tracked under `.tasks/` and no task file tracked under
  `.quests/`: no `.quests/` at all, a `.quests/` holding only a scaffolded README or other non-task
  files, or a tracked `.quests` link to `.tasks/`
- **When** the board is generated
- **Then** the board carries a notice saying how many files under `.tasks/` went unread and that
  v0.3.0 removed the old name, naming the fix: `git mv .tasks .quests`, preceded, when `.quests` is
  a tracked link to `.tasks/`, by removing that link (`git rm .quests`)
- **And** it shows waiting on you and blocked as not known, tier White, never as a Green zero, and
  carries neither the notice `no task tracking` nor S-041's notice for task files under both
- **And** a repository tracking files only under `.quests/` carries no such notice

### Scenario S-043: zen-config's base branch is used when `.sitrep.json` names none

Added 2026-11-30 by `feat-0111`, re-approved by Hans Havlik on 2026-12-07 in the round 6 decision round.

- **Given** a repository with no `.sitrep.json`, or one declaring no `integration_branch`, whose
  tracked `docs/agents/zen.md` holds a `zen-config` block that parses and sets `base_branch` to a
  branch that `origin` holds, and whose `origin` default branch is a different one
- **When** the board is generated
- **Then** in flight counts each local branch against `origin`'s copy of the `base_branch`, not
  against `origin`'s default branch
- **And** the board carries the figure `base branch` with that ref as its value, tier Blue,
  and `docs/agents/zen.md` as its provenance

### Scenario S-044: `.sitrep.json` wins over zen-config's base branch

Added 2026-11-30 by `feat-0111`, re-approved by Hans Havlik on 2026-12-07 in the round 6 decision round.

- **Given** a tracked `.sitrep.json` whose `integration_branch` names a branch that resolves, and a
  `docs/agents/zen.md` whose `base_branch` names a different branch that also resolves
- **When** the board is generated
- **Then** in flight counts each local branch against the `.sitrep.json` branch
- **And** the figure `base branch` names it, with tier Blue and `.sitrep.json` as its
  provenance

### Scenario S-045: a base branch with no remote ref is used as a local branch

Added 2026-11-30 by `feat-0111`, re-approved by Hans Havlik on 2026-12-07 in the round 6 decision round.

- **Given** no `integration_branch` in `.sitrep.json`, and a `base_branch` naming a branch that has
  no remote-tracking ref under `origin`, whether or not `origin` exists, but that exists as a local
  branch
- **When** the board is generated
- **Then** in flight counts each local branch against that local branch, not against `origin`'s
  default branch
- **And** the figure `base branch` names the local branch, with tier Blue and
  `docs/agents/zen.md` as its provenance

### Scenario S-046: a base branch that names no branch is reported, and discovery follows

Added 2026-11-30 by `feat-0111`, re-approved by Hans Havlik on 2026-12-07 in the round 6 decision round.

- **Given** no `integration_branch` in `.sitrep.json`, and a `base_branch` naming a branch that is
  neither a remote-tracking branch of `origin` nor a local branch
- **When** the board is generated
- **Then** the board carries the notice `base_branch not found: <name> (docs/agents/zen.md)`, and
  the base branch is chosen as if `base_branch` were absent: `origin`'s default branch, then
  `main`, then none (S-039)
- **And** the figure `base branch`, when one is found, carries tier Purple and `git` as its
  provenance

### Scenario S-047: no usable zen-config falls through as before

Added 2026-11-30 by `feat-0111`, re-approved by Hans Havlik on 2026-12-07 in the round 6 decision round.

- **Given** no `integration_branch` in `.sitrep.json`, and either no `docs/agents/zen.md`, a
  `zen-config` block that sets no `base_branch`, or a file that does not parse (no block, more than
  one, one never closed, or a line outside the contract's grammar) or whose `config_version` is
  not `1`
- **When** the board is generated
- **Then** the base branch is `origin`'s default branch, then `main`, then none, exactly as
  without the file, with tier Purple and `git` as its provenance
- **And** only for a file that does not parse or whose version is not `1`, the board carries
  the notice `docs/agents/zen.md could not be parsed, so its base_branch was not used: python
  .quests/validate.py shows why`

### Scenario S-048: `base_branch: none` means no base branch

Added 2026-11-30 by `feat-0111`, re-approved by Hans Havlik on 2026-12-07 in the round 6 decision round.

- **Given** no `integration_branch` in `.sitrep.json`, and a `zen-config` block whose `base_branch`
  is `none`, the contract's value for "this repository has no such thing", in a repository where
  `origin` has a default branch and `main` exists
- **When** the board is generated
- **Then** in flight lists no branches, still lists worktrees with uncommitted changes, carries no
  `base branch` figure, and the board carries the notice
  `no base branch: docs/agents/zen.md sets base_branch: none`

### Scenario S-049: the base branch carries the tier its source earns

Added 2026-11-30 by `feat-0111`, re-approved by Hans Havlik on 2026-12-07 in the round 6 decision round.

- **Given** a base branch found from each source in turn
- **When** the board is generated
- **Then** the figure `base branch` carries tier Blue when it came from a `.sitrep.json` or
  `docs/agents/zen.md` that git tracks, tier White labelled `untracked` when it came from either file
  while git does not track it, and tier Purple with provenance `git` when it was discovered from
  `origin`'s default branch or `main`
- **And** when no base branch is found, the board carries no such figure, only the notice

## Proposed Surface

### Terms

| Term | Meaning |
|---|---|
| person | whoever installed the sitrep on this machine |
| local interactive session | a session the person started on their own machine and types into |
| repository | one clone, including every worktree of it |
| current branch | the branch checked out where the board is generated |
| board | everything the sitrep derives for one repository |
| sitrep | the board's short text form, added to a session's context |
| watermark | per person and per repository: the revision that person last caught up to, stored outside the repository |
| base branch | the branch finished work merges into, which the board compares local branches against |
| tracked | held by git at the current revision |
| tracked test file | a tracked file whose name starts with `test_` or contains `.test.` or `_test.` |
| typed by a person | marked in the session's transcript as coming from a person, which Claude Code records on each prompt |

### Command

| Invocation | Does | When omitted |
|---|---|---|
| `sitrep` | prints the sitrep as text | changed since uses the person's watermark |
| `sitrep --json` | prints the board as one JSON document | no document |
| `sitrep --html <path>` | writes the page to `<path>` and to nowhere else | no page is written |
| `sitrep --since <rev>` | uses `<rev>` for changed since, for this run only; the watermark does not move | the person's watermark |

### When it runs in a session (Claude Code)

| Moment | Effect |
|---|---|
| the session starts, resumes, is cleared, or is compacted | adds the sitrep and the reporting rules to the session's context, and records for the person which revision that sitrep described |
| the next board is generated | moves the person's watermark to the most recent revision any of their sitreps described, among sessions whose transcript holds a prompt typed by a person after that sitrep; a prompt without that mark never counts |

### Sitrep sections

| Section | Holds | Order |
|---|---|---|
| waiting on you | tasks with an unanswered open question or held for a human eye, each with its reason | priority from P1, then id |
| changed since you caught up | the number of commits since the watermark, tasks closed, tasks updated | closed, then updated, each by id |
| in flight | worktrees with uncommitted changes, then branches with unmerged commits | worktrees first, then branches by most recent commit |
| blocked | open tasks with an unfinished dependency, naming it | priority from P1, then id |
| notices | what the sitrep could not do, and watermark resets | as they arise |

A heading counts as an `Open question` or a `Decision` heading when it is a level-two heading whose text
begins with those words. The display limit is five entries per section in the sitrep. The page and the
document carry every entry.

### Reporting rules carried into every session

1. Lead with what waits on the person.
2. Say what changed since they caught up, not what this session did.
3. Give every figure you state a tier from the ladder below. A figure stated without one reads as Gold.
4. Name what you are least sure about.

### Evidence tiers

The single definition. Each tier has one colour, following the gear-rarity ladder in increasing order,
in both the light and the dark theme.

| Tier | Assigned to |
|---|---|
| White | a figure over a file git does not track; a hand-entered value; the base branch read from a `.sitrep.json` or `docs/agents/zen.md` git does not track (S-049); a task count the board could not make because the task files are under `.tasks/`, shown as not known (S-042) |
| Green | a task entry, read from a task file |
| Blue | a figure of kind `value` read from a tracked file; the base branch read from a tracked `.sitrep.json` or `docs/agents/zen.md` (S-049) |
| Purple | a figure of kind `count` computed over a tracked file; an entry read from git's current state, including the base branch discovered as `origin`'s default branch or `main` (S-049) |
| Gold | a Blue or Purple figure pinned to a test name that a tracked test file contains |

A count of entries carries the lowest tier among the entries it counts.

### Status

| Status | Colour | Marks |
|---|---|---|
| needs you | red | waiting on you, blocked |
| in progress | amber | in flight |
| done | green | tasks closed since the watermark |
| planned | grey | open tasks neither waiting nor blocked |

### Board document

| Field | Holds |
|---|---|
| `schema_version` | an integer, starting at 1 |
| `repository` | the repository's top-level path and the URL of its `origin` remote, if any |
| `revision` | the revision the board describes |
| `generated` | when the board was generated, in UTC, ISO 8601 |
| `watermark` | the revision changed since starts from, and its kind: `caught-up`, `first-look`, `reset` or `explicit` |
| `waiting`, `blocked`, `in_flight` | entries, each with its tier and provenance |
| `changed` | the number of commits, closed task ids, updated task ids |
| `figures` | each figure's name, value, tier and provenance, including `base branch` when one is found (S-049) |
| `notices` | one line each |

### Repository board configuration (optional)

It is committed in the repository it describes, as `.sitrep.json` at the repository's top level.
With none, the board is derived from task files and git alone. Its field `integration_branch` names
the base branch, and keeps the name it had before the figure was renamed on 2026-12-07.

| Field | Holds | When omitted |
|---|---|---|
| `integration_branch` | the branch finished work merges into | the `base_branch` of `docs/agents/zen.md`'s `zen-config` block, as `origin`'s remote-tracking branch, else as a local branch (S-043 to S-048); otherwise the default branch of the remote `origin`; otherwise `main`; if none of these exists, no branches are reported and the board carries a notice. A declared `integration_branch` that does not resolve is reported, and nothing after it is tried |
| `figures` | each: `name`, `file` (a JSON file), `kind` (`count` or `value`), `select` (a dotted path to an array or a value, optionally with one `[field=value]` filter on an array) | no declared figures |
| `pins` | each: a figure name and a test name | no pins |
| `manual` | each: `name`, `value`, and `source` (who said so, and when) | no hand-entered values |

## Open Questions

None. The name and where a repository's board configuration lives were answered by Hans Havlik at
approval on 2026-09-11 and are folded into the contract above. Whether a prompt a person typed can
be told apart from one nobody typed was settled by `chore-0093`'s spike the same day, and its
outcome is the amendment recorded in the header.
