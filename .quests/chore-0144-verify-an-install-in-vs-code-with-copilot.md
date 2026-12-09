---
id: chore-0144
title: Verify an install of the built adapters in a real VS Code with GitHub Copilot session on Windows
type: chore
status: open
priority: P2
parent: "ROADMAP Campaign A item 11: Ready to share v0.3.0"
depends_on: []
mode: hitl
touched_files:
  - docs/reviews/
created: 2026-12-09
---

## Problem

`build-adapters.py` builds a VS Code with Copilot target, and tests check the files it writes. No real VS Code with Copilot session has ever loaded them (ROADMAP's E7 line, and the [platform dogfood record](../docs/reviews/2026-11-25-dogfood/platform.md)). The "Ready to share: v0.3.0" chain makes a verified install a gate of the release. The maintainer chose, on 2026-12-09, to run it on Windows.

## Scope

**In scope:** the maintainer, at his keyboard, follows a runbook the orchestrator prepares: build the adapters for VS Code with Copilot from the round's tip, open a fresh repository in VS Code with Copilot's agent mode, and record what loads. The record is a dogfood-style file at `docs/reviews/2026-12-09-dogfood/vscode-copilot.md` naming the date, the VS Code and Copilot versions, the commit installed from, the exact commands, and these observations:

1. Whether Copilot lists or uses the kit's instructions and skills at all, and from which file.
2. Whether a named skill (`sitrep`, then `grill`) is followed when asked for by name.
3. Whether `AGENTS.md` is read.
4. Anything that failed, with its exact text.

**Out of scope:** fixing what the run shows; a failure becomes its own fix quest before v0.3.0 is cut. Copilot cloud agents, Cursor.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] `docs/reviews/2026-12-09-dogfood/vscode-copilot.md` exists, names the four observations, and the commit it installed from.
- [ ] Each failure it records has a fix quest id, or the record says there was none.

## Definition of done

- [ ] Acceptance command(s) pass locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id.
