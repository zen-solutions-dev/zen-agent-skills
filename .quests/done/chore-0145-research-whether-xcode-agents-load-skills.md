---
id: chore-0145
title: Research whether Xcode's hosted Claude and Codex agents load agent skills, and how the kit would install there
type: chore
status: done
priority: P2
parent: "ROADMAP Campaign A item 11: Ready to share v0.3.0"
depends_on: []
mode: afk
touched_files:
  - docs/reviews/
  - docs/reviews/README.md
created: 2026-12-09
---

## Problem

The maintainer wants to share the kit with people working on a Mac, some of them in Xcode. Xcode now hosts coding agents from Anthropic and OpenAI. Nobody has checked whether those agents load agent skills (`SKILL.md` directories), `AGENTS.md`, or `CLAUDE.md`, or from where. Offered on 2026-12-08 and not picked; picked on 2026-12-09 as research only, not a gate of v0.3.0.

## Scope

**In scope:** a findings note at `docs/reviews/2026-12-09-xcode-research.md`, from primary sources only (Apple's developer documentation and release notes, Anthropic's and OpenAI's own documentation), each claim cited by URL and retrieval date, answering:

1. Which agents Xcode hosts, from which Xcode version, and on which macOS.
2. Whether each loads agent skills, `AGENTS.md`, `CLAUDE.md`, MCP servers, or hooks, and from which paths (project and user).
3. Whether the kit's `install.py` targets (Claude Code, Codex) would reach those paths unchanged, and what a new target would need.
4. What could not be established, and what a by-hand run on a Mac would have to check.

Plus one row for the note in `docs/reviews/README.md`'s table.

**Out of scope:** any code or install change; any claim reconstructed from memory where a source could not be reached (say it could not be reached instead).

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] The note exists, answers the four questions, and every factual claim carries a URL and a retrieval date, or is marked as not established.
- [ ] `docs/reviews/README.md` lists it.

## Definition of done

- [ ] Acceptance command(s) pass locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents and its findings applied or dismissed with a reason.
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` referencing this quest id.
