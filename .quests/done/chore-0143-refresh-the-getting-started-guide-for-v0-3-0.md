---
id: chore-0143
title: Refresh the getting-started guide for v0.3.0, a short install per tool, and no emoji
type: chore
status: done
priority: P2
parent: "ROADMAP Campaign A item 11: Ready to share v0.3.0"
depends_on: []
mode: afk
touched_files:
  - docs/GETTING-STARTED.md
created: 2026-12-09
---

## Problem

The "Ready to share: v0.3.0" chain (ROADMAP Campaign A item 11, item 3) asks for a plain-language start-here page for a reader with no domain knowledge. Round 8's closeout found that page already exists: [`docs/GETTING-STARTED.md`](../../docs/GETTING-STARTED.md), a 472-line guide for founders and newcomers. So this item is a refresh, not a new page.

Three things are wrong with it for a shared release:

1. It does not point the reader at a tagged release. Sharing points at the `v0.3.0` tag on `main`, never at `developer`, which keeps changing.
2. Its install steps are not short per tool. A reader using Claude Code, OpenAI's Codex, or VS Code with GitHub Copilot should find a short install for their tool near the top.
3. Eleven of its headings carry emoji, which the kit's house style forbids in repository files. The maintainer decided on 2026-12-09, through the question picker: strip them.

## Scope

**In scope:**

- Remove every emoji from the guide, headings and body; keep the heading text, in sentence case.
- Near the top, a short "Install for your tool" section: one short block each for Claude Code, Codex, and VS Code with Copilot (Cursor too if the install tooling supports it), each a step or two, linking `docs/INSTALL.md` for the detail. Every command must match what `scripts/install.py --help` and `scripts/build-adapters.py --help` accept at the base this quest starts from; run each `--help` and quote no flag it does not list.
- Point the reader at the release: clone or download the `v0.3.0` tag (`git clone --branch v0.3.0 ...`), with one sentence on why a tag rather than a branch.
- A short "First skills to try" list (three to five skills that ship in the default `spine` profile, as `python scripts/install.py --list` or the profile definition shows), each one line in plain words.
- Every mention of the old names (`.tasks/`, `tracker: tasks`, `new-task`) as still accepted goes: v0.3.0 removes them (decision `R2-10`, `chore-0142`). Name only the new ones.

**Out of scope:** any other document (`README.md`, `docs/INSTALL.md`, `docs/CATALOG.md` are doc-sync's at the round's close); rewriting sections that are still right; any code.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] `python -c "import re,sys; t=open('docs/GETTING-STARTED.md',encoding='utf-8').read(); bad=[c for c in t if ord(c)>=0x2600 and not 0x2010<=ord(c)<=0x2027]; sys.exit(1 if bad else 0)"` exits 0 (no emoji or pictograph left).
- [ ] The guide contains the string `v0.3.0` and a `git clone --branch v0.3.0` line.
- [ ] No line of the guide names `.tasks/`, `tracker: tasks` or `new-task`.
- [ ] Every `scripts/install.py` or `scripts/build-adapters.py` flag the guide uses appears in that script's `--help` output (the verifier checks each).
- [ ] The documentation gates of the acceptance command pass (house style, links).

## Definition of done

- [ ] Acceptance command(s) pass locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id.
