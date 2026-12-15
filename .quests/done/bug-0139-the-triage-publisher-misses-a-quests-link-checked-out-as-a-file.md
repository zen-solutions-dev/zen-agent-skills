---
id: bug-0139
title: The triage publisher misses a .quests link that Windows checked out as a plain file
type: bug
status: done
priority: P2
parent: "ROADMAP Campaign A item 11: Ready to share v0.3.0"
depends_on: []
mode: afk
touched_files:
  - .agents/skills/triage/scripts/publish.py
  - tests/test_publish.py
created: 2026-12-14
---

## Problem

The draft `triage` skill's publisher (`.agents/skills/triage/scripts/publish.py`) names a `.quests` link to the old `.tasks/` directory, and tells the person to run `git rm .quests`, then `git mv .tasks .quests`. Its test is `quests_links_to_tasks` (about line 123), which returns False unless `.quests` is a symlink on disk. On Windows without the right to make links, git checks a tracked link out as a plain file holding the target's path, so the publisher takes the other branch (about lines 151 to 153), whose advice says only `git mv .tasks .quests` and omits `git rm .quests`: following it fails, because `.quests` exists.

`sitrep` already handles this case by reading the index: `SYMLINK_MODE = "120000"` and `index_mode` in `.agents/skills/sitrep/scripts/sitrep.py` (about lines 153 and 293), with tests in `tests/test_sitrep_git.py` (`test_a_tracked_quests_link_to_the_old_directory_is_not_known_and_named` and `test_a_tracked_quests_file_that_is_not_a_link_is_not_called_a_link`). Re-read at `740159d` on 2026-12-14.

## Scope

**In scope:** `quests_links_to_tasks` (or its caller) also treats `.quests` as the link when git's index holds it at mode `120000` and its blob's text names `.tasks` (resolved against the repository root), so the publisher gives the `git rm .quests` advice in that case too. A tracked plain `.quests` file at mode `100644` is not called a link.

**Out of scope:** `sitrep`, any shared helper between the two skills (each skill stays self-contained), the publisher's other branches, and the skill's `SKILL.md`.

## Implementation notes

- Read and follow `tdd`; commit the red tests before the fix.
- Mirror the two `sitrep` tests named above in `tests/test_publish.py`, using `git update-index --cacheinfo 120000,<blob>,.quests` so the test runs on every operating system, link rights or not.
- Standard library only; call `git` the way the publisher already does.

## The shape read's tightenings (approved by the maintainer, 2026-12-14)

A fresh leaf read this shape on `house-review`'s security axis on 2026-12-14 (verdict: sound with tightenings, if the comparison is lexical). The maintainer approved the lexical shape through the question picker; each item is binding:

1. **Lexical only, never resolved or opened.** The blob's text comes from a cloned repository, and resolving a UNC text on Windows opens a network connection. Read the indexed blob (`git cat-file blob <sha>` from `git ls-files -s -z -- .quests`), never the working-tree file; replace `\` with `/`, apply `posixpath.normpath`, and call it a link to `.tasks` only when the result is exactly `.tasks` (so `.tasks/` and `./.tasks` count; an absolute path or `../elsewhere/.tasks` does not).
2. **Bounded input.** Read at most 4 KiB of the blob, decode with `errors="replace"`, strip one trailing newline or carriage return, and refuse any text holding a NUL.
3. **Fail closed.** Not a git repository, git missing, or a `safe.directory` refusal: the index check returns False rather than raising (catch `OSError` and `subprocess.CalledProcessError`), since `read_config` is called outside any `try`.
4. **The disk wins for a directory.** Consult the index only when `.quests` on disk is not a directory.
5. **Staged, not committed.** When `.quests` is in the index but not in `HEAD`, the advice names `git rm -f .quests` in place of `git rm .quests` (a test for it). Amended 2026-12-14 by the orchestrator, a two-way decision recorded in the round 10 plan: the approved text named `git rm --cached .quests`, which leaves the plain file on disk, so the following `git mv .tasks .quests` stops with "destination exists" (measured by the verifier); the shape read had named `-f` as the alternative.
6. Match the mode exactly (`"120000"`), pass `--` before the path, and set `GIT_OPTIONAL_LOCKS=0` for the git calls, as `sitrep` does.

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] A red test, committed before the fix: a `.quests` plain file indexed at mode `120000` whose text names `.tasks` gets output containing `git rm .quests` before `git mv .tasks .quests`.
- [ ] A test: a tracked `.quests` plain file at mode `100644` is not called a link.
- [ ] Tests: a mode-`120000` blob naming an absolute path, `../elsewhere/.tasks`, or text holding a NUL is not called a link; outside a git repository the publisher reports as before, with no traceback; a staged, uncommitted link gets `git rm -f .quests` (amended, item 5).
- [ ] `OffByDefault.test_a_quests_link_to_the_old_tracker_directory_names_the_link` still passes where links can be made.
- [ ] The acceptance command passes.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md's conventions section followed.
- [ ] `doc-sync` run over the reader-facing documents (by the orchestrator at the round's close).
- [ ] File moved to `.quests/done/`, `status: done`; one dated line added to `CHANGELOG.md` (by the orchestrator at landing).
