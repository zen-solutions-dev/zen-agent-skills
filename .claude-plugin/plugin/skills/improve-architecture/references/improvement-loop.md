# The improvement loop's brief

The brief one unattended run of the improvement loop follows: a fresh session, holding only the
repository and this file, runs `improve-architecture` over the repository, builds at most one
candidate, and opens at most one draft pull request. A person merges it, or closes it. Every run
works through the sections below in order, and the brake check always comes first.

Two terms, used exactly:

- A **loop pull request** is a pull request whose head branch starts with `zen/loop-`. The prefix
  is the only test: no label, title or author decides it.
- A **loop branch** is `zen/loop-<YYYY-MM-DD>`, dated the day the run starts.

A **two-way door** and a **one-way door** are as defined by guard 2 of the sampled self-merge
exception to `A8` in [`autonomy.md`](../../../rules/autonomy.md): a change is two-way when one
revert of its merge undoes it whole, and any doubt makes it one-way.

Conventions: the report follows [`house-style.md`](../../../rules/house-style.md); everything
written into the target repository (the quest file, the change, the pull request body) follows that
repository's own conventions. Autonomy follows `A1` to `A11` in
[`autonomy.md`](../../../rules/autonomy.md); the run is unattended, so all of them apply.

```mermaid
flowchart LR
  A[Brake check] -- loop PR open --> S[Skip the day, say so]
  A -- last two closed unmerged --> X[Stop and report]
  A -- clear --> R[improve-architecture, whole repository]
  R --> F{Any two-way candidate?}
  F -- no --> N[No PR, report is the record]
  F -- yes --> B[Build the top one]
  B --> P[One draft PR on the loop branch]
```

## 1. The brake check, first

Before reading any code, list the repository's pull requests whose head branch starts with
`zen/loop-`, open and closed.

1. **One is open: skip the day.** Say in the final message that an open loop pull request exists,
   name it, and stop. Build nothing, run nothing else, open nothing.
2. **The last two closed both closed unmerged: stop and report to the person.** Take the two most
   recently closed loop pull requests. When neither was merged, the person has rejected the loop's
   work twice in a row: build nothing, name both pull requests in the final message, and stop until
   the person says otherwise. Fewer than two closed loop pull requests never trips this brake.
3. **Today's loop branch already exists** on the remote: the day already ran. Skip it, saying so.

Only when none of these holds does the run go on to section 2.

**Optional, for a harness with the GitHub CLI.** The same lists, by branch prefix:

```bash
gh pr list --state open --json number,headRefName --jq '.[] | select(.headRefName | startswith("zen/loop-"))'
gh pr list --state closed --limit 50 --json number,headRefName,closedAt,mergedAt --jq '[.[] | select(.headRefName | startswith("zen/loop-"))] | sort_by(.closedAt) | reverse | .[:2]'
```

A closed pull request whose `mergedAt` is null closed unmerged.

## 2. The scope and the two-way filter

Run `improve-architecture` (the skill this file sits beside) over the **whole repository**, with no
direction: its Steps 1 to 3 (hot spots, the friction walk, the report). Write the HTML report to the
temporary directory as Step 3 says, and do not write its durable Markdown record into the
repository: this brief's own report (section 5) is the run's record. Steps 4 to 6 need a person in
the session; this section and section 3 replace them.

Then classify every candidate's door from the list in guard 2, never from its size. A candidate is
**one-way** when building it would do any of these:

- migrate or change persisted data;
- delete or rename a public surface others call (a skill's interface, a template, a file format, a
  script's command line);
- publish a package, tag or release, send a message, or destroy a resource;
- change permissions, secrets, CI or hook configuration;
- change an approved spec, or the acceptance command or any check or test it runs;
- need a quest that would be declared `mode: hitl`.

Anything else, with no doubt left, is **two-way**. Record for each candidate the guard 2 item that
decides its door, or "none applies" for a two-way one.

**Build only the top two-way candidate.** Rank the two-way candidates as the report ranked them
(strength first, then the report's own order) and take the first. List every one-way candidate in
the report, unbuilt, with the item that made it one-way; a person decides whether it is built.

**No two-way candidate is a valid outcome.** Open no pull request, create no branch, and leave the
report (section 5) in the final message as the run's record.

## 3. The build path

Build the chosen candidate with these skills, in this order, each read and followed in full:

1. [`new-quest`](../../new-quest/SKILL.md): write the candidate as one quest file in the
   repository's tracker, `mode: afk`, its acceptance the repository's acceptance command. When
   `new-quest` would mark it `mode: hitl`, the candidate was one-way after all: return to section 2,
   list it as one-way, and take the next two-way candidate, or none.
2. [`tdd`](../../tdd/SKILL.md): build the change test-first. A change with no behaviour to drive
   (documentation alone) skips this step and says so.
3. **The repository's acceptance command**, as its `docs/agents/zen.md` names it under `acceptance`,
   or as its agent-instructions file names it. Run it on the branch head; on a failure, fix and
   re-run, and when it still fails, open no pull request and report the failure.
4. [`house-review`](../../house-review/SKILL.md): review the change; fix what it finds once, then
   re-check only the fixed findings. A finding that would make the change one-way stops the build:
   open no pull request and report it. This review runs in the author's own session, so the report
   names it as the author's own verdict (`A7`); the person's review is the independent one.
5. [`pr-describe`](../../pr-describe/SKILL.md): write the pull request body, ending in the merge
   danger, with the door stated as two-way and the guard 2 reasoning behind it.

Every skill named here is shipped. Should this brief ever need a draft skill, it names it only in
the guarded form ``If `<name>` is installed, read and follow it; otherwise ...``, never by link.

## 4. The branch and the one draft pull request

Cut the loop branch, `zen/loop-<YYYY-MM-DD>`, from the repository's `base_branch`, as its
`docs/agents/zen.md` sets it. When that key is absent, empty or `none`, stop and report: the run
never targets a branch it discovered, such as the remote's default.

Commit the quest file and the change on the loop branch, push it, and open **one draft pull
request** from it into `base_branch`. Then stop.

- **Never merge**, under any `merge_policy`: in this slice the person merges every loop pull
  request.
- **Never push a tag**, create a release, or push to any branch but the loop branch.
- One run opens at most one pull request.

**Optional, for a harness with the GitHub CLI:**

```bash
gh pr create --draft --base <base_branch> --head zen/loop-<YYYY-MM-DD> --title "<title>" --body-file <file>
```

## 5. The report

The run leaves one report: in the pull request body, after the `pr-describe` text, when it opened
one; in its final message when it opened none (a skipped or stopped day says only why, per
section 1). It carries:

- **Scope**: the commit it read, and the hot-spot command with what it left out.
- **The candidates**, one line each: its name, its door, and the guard 2 item that decides it
  ("none applies" for a two-way one).
- **The one built**, and why it was the top two-way candidate; or "none built", and why.
- **The acceptance command** exactly as run, and the verbatim tail of its output with its exit
  code, as two separate fields (`A4`). A run that built nothing says it ran none.
- **The review**: the `house-review` verdict, named as the author's own.

## 6. The prompt a scheduled task would pass

A scheduled task (a later slice; nothing here schedules anything) starts a fresh session with this
prompt and nothing else:

```text
Run the improvement loop on this repository. Read and follow
.agents/skills/improve-architecture/references/improvement-loop.md exactly, starting with its
brake check. You are unattended: open at most one draft pull request on a zen/loop-<today> branch,
never merge, never push a tag, and end with the report the brief describes.
```
