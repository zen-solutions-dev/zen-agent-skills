---
title: orchestrate
status: approved
---

# orchestrate

Behavioral contract for one part of the [`orchestrate`](../../.agents/skills/orchestrate/SKILL.md)
skill: the **orchestrator claim**, the record that one orchestrating session holds a repository for
a round, and the script that takes, reports and releases it. The rest of `orchestrate` (planning,
briefing, dispatch, landing, review, memory) is outside this contract.

Drafted 2026-12-07 by the `spec-author` skill in its synthesise-only mode, from the decisions record
"the one-orchestrator rule", which the maintainer confirmed in conversation on 2026-12-07 (questions
Q1 to Q8). No interview was run. The drafting agent ran the `spec-quality` lens over its own draft
to `ready`; an independent reviewer then returned `needs_revision` with fifteen findings and a note
on forks, the orchestrator accepted all of them, and a re-check found seven smaller items, answered
with the orchestrator's decisions; this text answers both rounds. A final check found two more (a person's `GIT_SSH` overridden, and S-030's deletion line labelled too narrowly), which the orchestrator fixed in the text itself, unverified by another agent. The drafting agent's
re-run of the lens over this revision is again its own, not a fresh agent's. A forward spec: nothing
implements it yet. By decision 10 of that record, the maintainer approves it before anything is
built.

**Note 2026-12-07:** built by `feat-0127` on 2026-12-07. The sentence above saying nothing
implements this spec records it as drafted, and is left as written.

**Approved by Hans Havlik on 2026-12-07** in the round 6 decision round, as drafted, with every Open Question's recommendation and the orchestrator's decision on item 16; item 11's amendment to the `zen-config` Readers table rides with `feat-0127`. The `approved_digest` is the maintainer's to record with `spec-author`'s `scripts/spec_digest.py`.

**Amended 2026-12-07 by the round 6 close round's fixes (branch `zen/r6-fixes`), re-approved by
Hans Havlik on 2026-12-08 in the round 7 decision round.** Each change is a dated note beside the text it changes, which is left as
approved: how S-024 tells a lost race from another refusal (the note under S-024); S-032's
PowerShell quoting of the curly single quotes (the note under S-032); and a new scenario, S-034,
a checkout whose `origin` pushes to another repository than it reads from, with its place in the
exit codes (S-034 itself). The maintainer approved the direction of the S-024 and S-032 changes;
the wording is the fixing agent's, and the re-approval of 2026-12-08 covers that wording too. The
digest is the maintainer's to record.

## Problem

Nothing stops two orchestrating sessions from running a round in the same repository at once, and
the repository has already paid for that. In pull request #108, feature ids were renumbered on
rebase because concurrent sessions took the same ids
([retro of PR #108](../reviews/2026-11-retro-pr-108.md)); during the
[pre-publication review](../reviews/2026-08-29-pre-publication-review.md), two findings had already
been filed by another session while the review was running. An orchestrator multiplies that: it cuts
an integration branch, reserves ids for every child, closes quest files and writes the shared
ledgers. Two orchestrators each believe they own the frontier, the reserved ids and the ledgers, and
neither can see the other, because nothing in the repository says that a round is being run, by
whom, or since when.

A note in memory or a message to the person does not close this. The record has to live where every
orchestrator already looks before it pushes, the remote, and taking it has to fail for the second
session by itself rather than depend on that session reading a note first.

## Goals

1. A repository has at most one live orchestrator claim, and the remote refuses a second one, so two
   sessions racing to claim cannot both succeed.
2. Anyone with a checkout can learn whether an orchestrator claim is held, by whom, for which round
   and integration branch, and for how long; when that cannot be read, the answer says so and is
   never "no claim".
3. `orchestrate` refuses to start under another session's orchestrator claim and tells the person
   who holds it and the one command that releases it; under its own claim, a resumed session
   proceeds.
4. An orchestrator claim ends only when it is released, by its own orchestrator as its last act
   after its handoff or by the person, and a release never removes a claim other than the one it
   names; a successor claims afresh.
5. Every child of a claimed round works in the claimed repository; work another repository needs
   goes to the person.
6. Nothing the script writes or prints carries a credential, and nothing a claim holds can pass
   itself off as a line of the script's own output.

## Non-Goals

- **Every other part of `orchestrate`.** This contract amends no step of the skill except where it
  takes, keeps and releases the orchestrator claim (S-004, S-005, S-008, S-013, S-014, S-022,
  S-025, S-026).
- **Expiry of any kind**: no timeout, no heartbeat, no age past which a claim counts as abandoned
  (decision 7).
- **Taking over or transferring a claim.** A successor never inherits a claim; the retiring
  orchestrator releases and the successor claims afresh (decision 8).
- **Access control.** The orchestrator claim is a coordination record. Anyone who can push to the
  repository can delete the branch by hand; nothing here prevents or detects that.
- **Claims for anything smaller than a round**: per-quest, per-child or per-file locks. The evidence
  "claim" in the glossary's rarity ladder and the claims `quest-tracker` asks a person to verify are
  unrelated to this term.
- **Orchestrating several repositories from one session**, and claiming more than one repository at
  once (decision 9).
- **Any remote other than `origin`.**
- **Coordinating a fork with its upstream.** A checkout whose `origin` is a fork reads and takes a
  separate orchestrator claim on the fork, and nothing links it to the upstream's. A fork made while
  the upstream's claim was live may carry a copy of it, which `status` shows with the remote warning
  (S-017).
- **A gate**: no hook, CI check or ruleset enforces the orchestrator claim. `orchestrate` honours it
  because its own procedure runs the script.

## Constraints

- The orchestrator claim lives on its own orphan branch on `origin` (decision 2). A claim is written
  only by a plain, create-only push of a full `refs/heads/` ref, which the remote refuses when the
  branch exists at that moment (decision 5); no claim is ever written by a force push, and nothing
  in this contract rewrites a claim in place. `release` deletes only under a lease, a server-side
  compare-and-swap: `git push --force-with-lease=refs/heads/<b>:<sha> origin :refs/heads/<b>`,
  which the remote carries out only while the branch is still at `<sha>`.
- The script is `.agents/skills/orchestrate/scripts/claim.py`, standard-library Python, running on
  Windows, macOS and Linux and calling only `git`, version 2.24 or later, per the conventions section
  of [`AGENTS.md`](../../AGENTS.md) (decision 4). The skill also gives the plain git equivalent of
  each command, for a harness where the script cannot run.
- Every command acts on the repository that contains the working directory, or the path given with
  `-C`, and reads its `origin` at the moment it runs, never a local remote-tracking ref, which may
  predate the last push.
- Every git call runs with `GIT_TERMINAL_PROMPT=0` and `GCM_INTERACTIVE=never`, and, when the
  person has set none of `GIT_SSH_COMMAND`, `GIT_SSH` and `core.sshCommand`, with `GIT_SSH_COMMAND` set to
  `ssh -o BatchMode=yes`, so git fails instead of waiting for a credential, a Git Credential Manager
  window, or an SSH passphrase or host-key answer. When the person has set any of them, the script
  cannot stop a prompt their SSH command raises. Every git call also runs with
  `-c commit.gpgsign=false`, so the claim commit is never signed and never carries the person's key.
  It names refs in full (`refs/heads/<b>`), passes `--end-of-options` before
  ref and remote arguments where the subcommand accepts it, and never passes an argument that
  begins with `-` in a position git could read as an option.
- `docs/agents/zen.md` is read as the [`zen-config`](zen-config.md) contract's Readers rule says:
  only from a block that parses, at a `config_version` this reader knows (`1`), without running the
  validator, and only for `integration_prefix`.
- **Privacy.** `who`, `session` and the claim commit's author are readable by anyone with read
  access to the repository, and are copied into every fork. The claim commit therefore carries the
  neutral identity in Claim file below, never the person's git identity or signing key, and `who` is
  the only field that names a person.
- The term is always the two words **orchestrator claim** in prose this contract governs; not lock,
  lease (except the git lease above) or seat, and not the bare word claim where the evidence sense
  could be read.

## Scenarios

### Scenario S-001: a claim on a repository with no orchestrator claim

- **Given** a checkout whose `docs/agents/zen.md` sets `integration_prefix: zen/`, whose `origin` is
  reachable and has no branch `zen/orchestrator-claim`, whose git `user.name` is `Ada`, and which
  has no git `user.email`
- **When** `claim.py claim --session s-1 --round 6 --integration-branch zen/kit-r6-2026-12-07` runs
  without `--who`
- **Then** `origin` has a branch `zen/orchestrator-claim` whose tip is one commit with no parent,
  authored and committed by the neutral identity, with the message `orchestrator claim`, whose tree
  holds only `claim.json` as a regular file
- **And** `claim.json` is a JSON object with `claim_version` `1`, `who` `"Ada"`, `session` `"s-1"`,
  `round` `"6"`, `integration_branch` `"zen/kit-r6-2026-12-07"`, `started` the UTC time of the
  claim written `YYYY-MM-DDTHH:MM:SSZ`, and `remote` the checkout's cleaned `origin` URL
- **And** the script prints `claimed`, the branch name with the source that named it
  (`integration_prefix` in `docs/agents/zen.md`), the claim's labelled lines and both release
  commands, and exits 0

### Scenario S-002: a second claimant is rejected

- **Given** two sessions, `s-1` and `s-2`, each of which has read `origin` and found no orchestrator
  claim
- **When** both run `claim`, and `s-1`'s push reaches `origin` first
- **Then** `s-1`'s `claim` exits 0, and `origin` refuses `s-2`'s push
- **And** `s-2`'s `claim` re-reads `origin`, prints `s-1`'s orchestrator claim in the refusal form
  of S-003, and exits 1; `origin`'s claim branch still holds `s-1`'s commit

### Scenario S-003: claim refuses under another session's orchestrator claim

- **Given** `origin` holds a well-formed orchestrator claim whose `session` is `s-1`
- **When** `claim --session s-2 ...` runs
- **Then** nothing is pushed, and the script prints `refused`, then the labelled lines `who:`,
  `session:`, `round:`, `integration branch:`, `started:`, `remote:`, `commit:` and `age:`, then
  `release:` and `release (PowerShell):` with the release commands, and exits 1

### Scenario S-004: orchestrate refuses to start under another session's orchestrator claim

- **Given** `origin` holds a well-formed orchestrator claim from another session
- **When** an `orchestrate` run begins
- **Then** the run tells the person the claim's owner, session, round and age and the release
  commands, exactly as `claim` printed them, and stops
- **And** it cuts no integration branch, pushes nothing, and does not run `release` itself

### Scenario S-005: the same session resuming holds its own claim

- **Given** `origin` holds a well-formed orchestrator claim whose `session` is `s-1`, and the
  orchestrating session `s-1`, whose plan records that session value, restarts mid-round
- **When** the resumed run executes `claim` with the session value its plan records
- **Then** the script pushes nothing, prints `resumed` with the claim's recorded fields unchanged,
  even where the arguments name a different round or integration branch, and exits 0
- **And** the run proceeds from the plan and the remote, as `orchestrate`'s restart rule says

### Scenario S-006: status reports a live orchestrator claim

- **Given** `origin` holds a well-formed orchestrator claim, whose `claim.json` also carries a key
  this format does not define
- **When** `status` runs
- **Then** it prints `held`, the same labelled lines and release commands as S-003, and exits 1
- **And** the undefined key is not printed and does not make the claim malformed

### Scenario S-007: status with no orchestrator claim

- **Given** a reachable `origin` with no claim branch
- **When** `status` runs
- **Then** it prints `no orchestrator claim` with the branch name it looked for, and exits 0

### Scenario S-008: the owner releases at retirement

- **Given** an orchestrator that holds the orchestrator claim at commit `c1` and has written its
  handoff
- **When** it retires
- **Then** its last act is `release --commit c1`, which deletes the claim branch from `origin`,
  prints `released`, and exits 0
- **And** a later `status` reports no orchestrator claim

### Scenario S-009: the person releases a stale orchestrator claim

- **Given** a well-formed or malformed orchestrator claim at commit `c1` whose session has stopped,
  and the release command `status` printed for it in a checkout of the repository, whose `-C` path
  names that checkout
- **When** the person pastes that command into the shell it was printed for, from any directory,
  as printed or with the `-C` path changed to any other checkout of the same repository
- **Then** the claim branch is deleted from `origin`, the script prints `released` and exits 0, and
  a later `orchestrate` run can claim

### Scenario S-010: no age makes a claim stale by itself

- **Given** a well-formed orchestrator claim whose `started` is thirty days before now
- **When** `claim` runs for another session
- **Then** it refuses as in S-003, with an `age` that begins `30d`, and the claim branch still
  holds the same commit

### Scenario S-011: release names a claim that is no longer there

- **Given** `origin`'s claim branch is at commit `c2`
- **When** `release --commit c1` runs
- **Then** nothing is deleted, the script prints `refused` and the claim at `c2` in the form of
  S-003, and exits 1

### Scenario S-012: release when there is nothing to release

- **Given** a reachable `origin` with no claim branch
- **When** `release --commit c1` runs
- **Then** nothing is changed, the script prints `no orchestrator claim; nothing released`, and
  exits 0

### Scenario S-013: the remote refuses the deletion

- **Given** an orchestrator claim at `c1`, and an `origin` that refuses branch deletion from this
  environment
- **When** the retiring orchestrator runs `release --commit c1`
- **Then** the script prints `could not release` with git's refusal text, redacted, and exits 2, and
  the claim branch is still on `origin`
- **And** the orchestrator gives the person the release commands to run from a checkout where
  deletion is allowed

### Scenario S-014: handover releases, then the successor claims afresh

- **Given** a retiring orchestrator `s-1` holding the orchestrator claim for round 6, and a
  successor session `s-2`
- **When** `s-1` writes its handoff and releases, and then `s-2` starts round 7 and runs `claim`
  with `--who Grace`
- **Then** `s-2`'s `claim` exits 0 with a new commit whose `session` is `s-2`, `who` `"Grace"`,
  `round` `"7"` and `started` the time of `s-2`'s claim; nothing from `s-1`'s claim carries over

### Scenario S-015: no integration prefix configured

- **Given** a checkout whose `docs/agents/zen.md` block parses at `config_version: 1` and sets no
  `integration_prefix`
- **When** `status`, `claim` or `release` runs
- **Then** it uses the branch `orchestrator-claim` and prints that name with the source
  `integration_prefix absent`

### Scenario S-016: an unusable integration prefix is treated as absent

- **Given** a checkout where `docs/agents/zen.md` is missing, or its block does not parse, or names
  a newer `config_version`, or sets `integration_prefix: none`
- **When** `status`, `claim` or `release` runs
- **Then** it uses the branch `orchestrator-claim` and prints that name with the reason the prefix
  was not used

### Scenario S-017: a checkout with a different remote is warned

- **Given** a well-formed orchestrator claim whose `remote` is `https://github.com/acme/kit.git`,
  read from a checkout whose cleaned `origin` is `https://github.com/someone/kit-fork.git`
- **When** `status` runs, or `claim` runs for another session
- **Then** each prints the claim as in S-006 or S-003, plus one line beginning `warning:` that names
  both URLs, and its exit status is unchanged (1)
- **And** URLs that differ only by one trailing `/` or one trailing `.git` raise no warning

### Scenario S-018: git cannot answer

- **Given** a checkout whose `origin` cannot be reached, which has no `origin` remote, whose
  `origin` needs a credential git could only get by prompting at the terminal or in a Git
  Credential Manager window, whose `origin` is reached over SSH with a key that needs a passphrase
  while none of `GIT_SSH_COMMAND`, `GIT_SSH` and `core.sshCommand` is set, or a machine where `git` is not on
  the path or is older than 2.24
- **When** `status`, `claim` or `release` runs
- **Then** each returns without waiting for input, prints `cannot tell whether an orchestrator
  claim is held` with git's error text, redacted, or with the git version found and the one needed,
  pushes and deletes nothing, and exits 2; none prints `no orchestrator claim`

### Scenario S-019: status over a malformed claim

- **Given** `origin`'s claim branch exists, and its tip breaks one rule of Claim file below, in this
  order of checking: the tip commit has a parent; the tree has no `claim.json`; `claim.json` is not
  a regular file (git mode `100644` or `100755`), such as a symbolic link (`120000`), a submodule
  (`160000`) or a directory; the tree holds any other entry; `claim.json` is larger than 16 KiB; it is not
  UTF-8 text holding one JSON object; it lacks a key the Claim file table lists; a value is not of
  the type the table gives; a string value is empty, longer than 256 characters, or holds a
  character whose Unicode general category begins with `C` (a line break, a tab, an escape, a
  direction override) or is `Zl` or `Zp` (U+2028 and U+2029); `claim_version` is not `1`; `started` is not in the `YYYY-MM-DDTHH:MM:SSZ`
  form
- **When** `status` runs
- **Then** it prints `malformed orchestrator claim`, then `commit:`, `problem:` naming the first rule
  broken in that order (among keys, in the Claim file table's order), and the release commands for
  that commit, and exits 2; it prints no value from the claim and never prints
  `no orchestrator claim`

### Scenario S-020: claim over a malformed claim

- **Given** a malformed orchestrator claim as in S-019
- **When** `claim` runs, for any session
- **Then** nothing is pushed, and the script prints what S-019 prints and exits 2

### Scenario S-021: a value claim would write is missing or unsafe

- **Given** no orchestrator claim on `origin`
- **When** `claim` runs without `--who` in a checkout with no git `user.name`, or without
  `--round` or `--integration-branch`, or with a value for `who`, `session`, `round` or
  `integration_branch` that breaks the string rule of S-019 (empty, over 256 characters, or holding
  a character of a category beginning with `C`, or of `Zl` or `Zp`), or in a checkout whose cleaned
  `origin` URL, the `remote` it would write, breaks that rule
- **Then** nothing is pushed, the script prints `could not claim` and names the value at fault (for
  `who`, `--who` or git's `user.name`; for `remote`, the rule broken, without echoing the URL), and
  exits 2

### Scenario S-022: work in another repository goes to the person

- **Given** an orchestrator holding the orchestrator claim on one repository, and a child whose work
  turns out to need a change in another repository
- **When** the orchestrator plans or relays that work
- **Then** it starts no child in the other repository, relays the need to the person as
  `needs you` in its relay format, and stops that line of work in the round

### Scenario S-023: the age is whole units, never negative

- **Given** well-formed orchestrator claims whose `started` is 2 days, 3 hours and 5 minutes ago;
  1 day and 5 minutes ago; 40 seconds ago; and 10 minutes in the future by this machine's clock
- **When** `status` runs over each
- **Then** `age` reads `2d 3h 5m`, `1d 5m`, `0m` and `0m` respectively

### Scenario S-024: a refused push with no live claim behind it

- **Given** a session whose `claim` push `origin` refused
- **When** its re-read of `origin` finds no claim branch (the winner released in between), or the
  push was refused for another reason, such as a protected branch or a missing permission
- **Then** the script prints `could not claim` with git's text, redacted, pushes nothing more, and
  exits 2
- **And** when the re-read found no claim branch, it says `claim` may be run again; otherwise it says
  that a retry helps only when git's text shows a transient refusal, that a protection rule or a
  missing permission refuses again, and to ask the person
- **And** a re-read that finds another session's well-formed claim is S-002, exit 1, and one that
  finds a malformed claim is S-020, exit 2

**Amendment 2026-12-07, re-approved by Hans Havlik on 2026-12-08 in the round 7 decision round.** A winner that released in between and
a protection rule both leave no claim branch behind, so the re-read cannot tell them apart. The
second **And** above reads instead: when git's refusal text shows that the branch already existed
when the push arrived (such as `[rejected]`, `fetch first`, `already exists`, or a failed ref
update or lock), the script says `claim` may be run again; otherwise, and whenever the text does
not settle it, it says that a retry helps only when git's text shows a transient refusal, that a
protection rule or a missing permission refuses again, and to ask the person.

### Scenario S-025: orchestrate does not start when the claim cannot be shown

- **Given** an `orchestrate` run whose `claim` exits 2, for any reason the exit-code table gives
- **When** the run begins
- **Then** it tells the person what `claim` printed and stops, with no integration branch cut or
  pushed and no `release` run

### Scenario S-026: orchestrate claims before its first push

- **Given** a repository with no orchestrator claim
- **When** an `orchestrate` run begins
- **Then** it runs `claim` with its session value, the round and the integration branch name it is
  about to cut, before it cuts or pushes that branch, records the session value `claim` printed in
  its plan, and proceeds once `claim` exits 0

### Scenario S-027: a credential in the origin URL never leaves the machine

- **Given** a checkout whose `origin` is `https://ada:tok123@github.com/acme/kit.git?ref=x#frag`
- **When** `claim` takes the orchestrator claim, and later a push fails with git echoing that URL
- **Then** `claim.json`'s `remote`, and the `remote:` line the script prints, are both
  `https://github.com/acme/kit.git`, and no line the script prints and no byte it pushes contains
  `tok123`
- **And** the echoed git text shows the URL as `https://<redacted>@github.com/acme/kit.git?ref=x#frag`,
  with only the userinfo replaced

### Scenario S-028: a release raced by a fresh claim leaves the fresh claim

- **Given** `release --commit c1` has read `origin` and found the claim branch at `c1`
- **When** before its deletion reaches `origin`, the claim at `c1` is released and another session
  claims, putting the branch at `c2`
- **Then** `origin` refuses the leased deletion, the branch still holds `c2`, and the script
  re-reads `origin`, prints `refused` and the claim at `c2` in the form of S-003, and exits 1

### Scenario S-029: no harness session id

- **Given** a harness that exposes no session id, and no orchestrator claim on `origin`
- **When** `claim` runs without `--session`
- **Then** the claim's `session` is a freshly generated token of 32 lowercase hexadecimal
  characters, the script prints it on the `session:` line, and a second such run, in another
  repository, writes a different token

### Scenario S-030: release from a checkout of another repository is refused

- **Given** a well-formed orchestrator claim whose `remote` is `https://github.com/acme/kit.git`, and
  a release command whose `-C` path is a checkout whose cleaned `origin` is
  `https://github.com/someone/kit-fork.git`
- **When** that command runs
- **Then** nothing is deleted, the script prints `refused`, names both URLs, and exits 1
- **And** it prints the plain leased git deletion for the `-C` repository, as two lines, `release with git:` and `release with git (PowerShell):`, each
  `git -C '<path>' push --force-with-lease='refs/heads/<b>:<sha>' origin ':refs/heads/<b>'` with
  the quoting of S-032 for its shell; that deletion acts on the `-C` repository's own `origin`,
  whatever it is (a fork's copy, or the live claim itself when the mismatch is only a different
  URL form of the same repository), so the person checks which before running it

### Scenario S-031: an integration prefix that makes no valid branch name

- **Given** a usable `zen-config` block whose `integration_prefix` is `-x/` or `zen..bad/`
- **When** `status`, `claim` or `release` runs
- **Then** it prints `cannot use branch` with the name it built and the reason (a leading `-`, or
  refused by `git check-ref-format`), reads and pushes nothing, does not fall back to
  `orchestrator-claim`, and exits 2

### Scenario S-032: paths with spaces are quoted for each shell

- **Given** a script run by the interpreter `C:\Program Files\Python312\python.exe` from
  `C:\Users\Ada\my tools\orchestrate\scripts\claim.py`, in the checkout `D:\work\my kit`, over a
  claim at commit `c1`
- **When** it prints the release commands
- **Then** `release:` reads
  `'C:\Program Files\Python312\python.exe' 'C:\Users\Ada\my tools\orchestrate\scripts\claim.py' -C 'D:\work\my kit' release --commit c1`
- **And** `release (PowerShell):` reads
  `& 'C:\Program Files\Python312\python.exe' 'C:\Users\Ada\my tools\orchestrate\scripts\claim.py' -C 'D:\work\my kit' release --commit c1`
- **And** a path holding `'` is written with that quote as `'\''` in the `release:` line and as `''`
  in the PowerShell line

**Amendment 2026-12-07, re-approved by Hans Havlik on 2026-12-08 in the round 7 decision round.** PowerShell reads U+2018, U+2019,
U+201A and U+201B as single quotes as well, so a path holding any of them is written with that
character doubled in the PowerShell line (`’` as `’’`), and as it is in the `release:` line. The
same quoting holds for the `release with git (PowerShell):` line of S-030.

### Scenario S-033: the claim commit is never signed

- **Given** a checkout with `commit.gpgsign` set to `true` and a working signing key, and no
  orchestrator claim on `origin`
- **When** `claim` runs
- **Then** the pushed claim commit carries no signature, and `claim` exits 0
- **And** where `origin` requires signed commits on every branch and refuses that push, `claim`
  answers as S-024, exit 2

### Scenario S-034: origin pushes to another repository than it reads from

**Added 2026-12-07 as an amendment, re-approved by Hans Havlik on 2026-12-08 in the round 7 decision round.** Every read asks `origin`'s
fetch URL, but `git push origin` sends to its push URL, `remote.origin.pushurl` or a
`pushInsteadOf` rewrite where one is set. Without this scenario, `claim` could write a claim that
`status` then reports as `no orchestrator claim`.

- **Given** a checkout whose `origin` has a push URL that, once cleaned, does not match its cleaned
  fetch URL as Claim file below defines a match, and an orchestrator claim in the repository the
  push URL names
- **When** `status`, `claim` or `release` runs
- **Then** each reads and pushes nothing, prints `cannot tell whether an orchestrator claim is held`,
  a `reason:` line, then `fetch URL:` and `push URL:` with the two cleaned URLs, then the branch
  line, and exits 2; none prints `no orchestrator claim`
- **And** where `origin` has several push URLs, the first that does not match is the one named
- **And** in the Exit codes table below, this is a further case of exit 2 for every command,
  beside git cannot answer (S-018)

## Proposed Surface

### Terms

| Term | Meaning |
|---|---|
| orchestrator claim | the record that one orchestrating session holds a repository for a round: `claim.json` on the claim branch on `origin` |
| claim branch | the branch on `origin` that holds the orchestrator claim (see Claim branch below) |
| live | said of an orchestrator claim whose branch exists on `origin`; it stays live until released, at any age |
| well-formed | a claim branch tip meeting every rule in Claim file below; any other tip of an existing claim branch is malformed |
| session | the harness's session id where it exposes one, else the token `claim` generates (S-029); the orchestrator records it in its plan, and a resumed session presents the same value |
| person | whoever runs the orchestrator, recorded as `who` |
| cleaned URL | `origin`'s URL with userinfo removed (in a URL with a scheme, everything between `://` and the last `@` of the authority; in the `user@host:path` form, everything up to and including the `@`), and with any query (`?...`) and fragment (`#...`) removed |
| redacted | said of git's text the script echoes: in every URL with a scheme, the userinfo is replaced by `<redacted>` |
| release commands | the two lines `release:` and `release (PowerShell):`, each naming the absolute path of the interpreter, the absolute path of the script, `-C` with the absolute top-level path of the checkout that printed it (the person may substitute any checkout of the same repository), `release`, and `--commit` with the claim's commit, every path single-quoted for its shell (S-032) |

### Claim branch

| Source | Branch |
|---|---|
| `integration_prefix` in a usable `zen-config` block, not `none` | `<integration_prefix>orchestrator-claim`, joined with nothing between (here `zen/orchestrator-claim`) |
| the key absent, `none`, or the block missing, unparseable or of a newer `config_version` | `orchestrator-claim` |

The name is used only when it does not begin with `-` and `git check-ref-format` accepts
`refs/heads/<name>`; otherwise every command exits 2 (S-031). Every command prints the branch name
it used and its source.

### Claim file

The claim branch's tip is a commit with no parent, authored and committed as
`orchestrator claim <orchestrator-claim@invalid>` (the `.invalid` top-level domain is reserved by
RFC 2606, Eastlake and Panitz, 1999), with the message `orchestrator claim`, and is never signed.
Its tree holds one entry, `claim.json`, a regular file (git mode `100644` or `100755`) of at most 16 KiB of UTF-8 JSON holding one object:

| Key | Type | Holds |
|---|---|---|
| `claim_version` | integer, not a boolean | `1` |
| `who` | string | the person running the orchestrator: `--who`, else git's `user.name` |
| `session` | string | the orchestrating session's value (Terms) |
| `round` | string | the round, as the orchestrator names it |
| `integration_branch` | string | the integration branch the round lands on |
| `started` | string, `YYYY-MM-DDTHH:MM:SSZ` | when the claim was taken, in UTC |
| `remote` | string | the cleaned URL of `origin` in the checkout that took the claim |

Every string value is non-empty, at most 256 characters, and holds no character whose Unicode
general category begins with `C` or is `Zl` or `Zp`. `claim` refuses to write a value that breaks this (S-021). A key
not in this table is ignored. Two URLs match when, once cleaned, they are equal after removing one
trailing `/` and then one trailing `.git`. A `remote` is cleaned again before it is compared or
printed.

### Commands

`-C <path>` before the command makes it act on the repository containing `<path>`; without it, on
the repository containing the working directory.

| Invocation | Does |
|---|---|
| `claim.py [-C <path>] status` | reads the claim branch on `origin` and prints its state |
| `claim.py [-C <path>] claim --round <r> --integration-branch <b> [--session <s>] [--who <name>]` | takes the orchestrator claim when none exists; recognises the same session's claim as its own and pushes nothing |
| `claim.py [-C <path>] release --commit <sha>` | deletes the claim branch from `origin` under a lease on `<sha>`, and only when the repository's cleaned `origin` matches the claim's `remote` (a malformed claim, whose `remote` cannot be read, has the lease alone) |

### Exit codes

| Command | 0 | 1 | 2 |
|---|---|---|---|
| `status` | no orchestrator claim | a well-formed orchestrator claim is live | cannot tell: git cannot answer (S-018), the branch name is invalid (S-031), or the claim is malformed (S-019) |
| `claim` | claimed, or resumed the same session's claim | refused: a read, first or after a refused push, finds another session's well-formed claim (S-002, S-003) | could not: git cannot answer (S-018), the branch name is invalid (S-031), the claim is malformed (S-020), a value is missing or unsafe (S-021), or a refused push with no live claim behind it, including a repository that requires signed commits (S-024, S-033) |
| `release` | released, or no claim branch to release | refused: the tip is not the named commit (S-011), the lease was lost (S-028), or the remote does not match (S-030) | could not: git cannot answer (S-018), the branch name is invalid (S-031), or the remote refused the deletion (S-013) |

### Output

The first line is one of `claimed`, `resumed`, `refused`, `held`, `no orchestrator claim`,
`released`, `no orchestrator claim; nothing released`, `could not claim`, `could not release`,
`malformed orchestrator claim`, `cannot use branch`, or
`cannot tell whether an orchestrator claim is held`. Where a well-formed claim is shown, labelled
lines follow, `who:`, `session:`, `round:`, `integration branch:`, `started:`, `remote:`, `commit:`,
`age:`, then the release commands; for a malformed claim, `commit:`, `problem:` and the release
commands follow instead. `age` is whole minutes since `started` by this machine's clock in UTC,
written with days, hours and minutes, every zero unit left out, and `0m` alone when the result is
under a minute or negative. `status` and `claim` add one line beginning `warning:` when they show a
claim whose `remote` does not match the checkout's cleaned `origin`; `release` refuses instead and
adds `release with git:` and `release with git (PowerShell):` (S-030). Git's text is echoed only redacted.

### What `orchestrate` does with each result

| Moment | Result | `orchestrate` |
|---|---|---|
| the run begins, before any integration branch is cut or pushed | `claim` exits 0 | records the printed session value in its plan and proceeds |
| the run begins | `claim` exits 1 or 2 | tells the person what `claim` printed and stops; runs no `release` |
| the run resumes after a restart | `claim` exits 0 with `resumed` | proceeds from the plan and the remote |
| retirement, after the handoff is written, as its last act | `release --commit <its claim's commit>` exits 0 | stops; the round is over |
| the same | `release` exits 1 or 2 | gives the person what `release` printed and the release commands |
| a child's work needs another repository | none | relays it to the person as `needs you` and stops that line of work |

## Open Questions

Each choice below was left to this draft by the decisions record, or was needed to make the contract
testable; each is written into the contract as recommended, and the maintainer's other answer
changes only the text named. Item 16 is a decision the orchestrator made on 2026-12-07, listed so
the maintainer sees it.

1. **Key names.** `claim_version`, `who`, `session`, `round`, `integration_branch`, `started`,
   `remote`, in a file named `claim.json`. Recommendation: keep; the names follow `config_version`
   and `base_branch` in `zen-config`.
2. **A version key the decisions did not list.** `claim_version: 1`, so a later format reads as
   malformed to an older script instead of being half-read. Recommendation: keep.
3. **How release names its target.** `release --commit <sha>`, under a lease, so a release never
   removes a newer claim and a malformed claim can still be released. The alternative,
   `release --session <s>`, cannot release a malformed claim. Recommendation: keep `--commit`.
4. **Release with nothing to release exits 0**, so a retried handover is harmless. Recommendation:
   keep.
5. **Exit codes**: 0, 1 and 2 as tabled, with 2 meaning the answer could not be had, as in
   `run-checks.py`, and 1 from `claim` only when a live claim of another session was read.
   Recommendation: keep.
6. **`who` defaults to git's `user.name`**, and `claim` exits 2 with neither. Recommendation: keep.
7. **A resumed session's claim is left unchanged**, even when its arguments name another round or
   integration branch (S-005). Recommendation: keep; a new round is a release and a fresh claim.
8. **Remote matching** cleans both URLs and then ignores one trailing `/` and one trailing `.git`
   only, so an SSH URL and an HTTPS URL for the same repository still warn, and still make
   `release` refuse. Recommendation: keep; the person can run the release from a checkout using the
   claim's URL form.
9. **The release commands** carry absolute paths and `-C`, in a POSIX-shell line and a PowerShell
   line; no `cmd.exe` form is printed. Recommendation: keep.
10. **Any exit 2 from `claim` stops `orchestrate` at its start**, as a live claim does (S-025), since
    one orchestrator per repository cannot be shown. Recommendation: keep.
11. **The `zen-config` contract's Readers table** lists `orchestrate` with `merge_policy` and
    `base_branch` only. This contract adds `integration_prefix`, which needs an amendment there,
    pending the maintainer's re-approval of that spec. Recommendation: make that amendment in the
    same quest that builds this one.
12. **CI on the claim branch.** GitHub Actions and GitLab CI read their workflow configuration from
    the pushed branch, so a branch holding only `claim.json` runs no workflow there. The exposure is
    a service that builds every branch whatever it holds, such as a preview deployment.
    Recommendation: say so in the skill's text for adopters; no behaviour changes.
13. **Size limits**: 256 characters per string value and 16 KiB for `claim.json`. Recommendation:
    keep; a cleaned URL longer than 256 characters makes `claim` exit 2.
14. **The generated session token** is 32 lowercase hexadecimal characters from the operating
    system's secure random source. Recommendation: keep.
15. **The claim commit's identity** is `orchestrator claim <orchestrator-claim@invalid>` with the
    message `orchestrator claim`, so the commit names nobody. Recommendation: keep.
16. **Signing, decided.** The claim commit is never signed (`-c commit.gpgsign=false`), so it
    never carries the person's key and the Privacy constraint holds. A repository that requires
    signed commits on every branch refuses the claim push, and `claim` exits 2 through S-024 (S-033).
17. **Git 2.24 or later**, the first release with `--end-of-options`. Recommendation: keep.
18. **An invalid prefix stops every command** rather than falling back to `orchestrator-claim`,
    since two readings of one repository would then use two branches. Recommendation: keep.
