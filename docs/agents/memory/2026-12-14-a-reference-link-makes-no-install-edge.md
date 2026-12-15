# A link from a skill's references/ makes no install edge

Round 10 (2026-12-14): `feat-0129`'s quest asked its new reference (`improve-architecture/references/improvement-loop.md`) to compose four shipped siblings "by relative link". The child found that `install.py` builds profile edges only from `SKILL.md` links (`sibling_refs`), so those links would dangle in a profile without the siblings; on the orchestrator's relay it named them in backticks, and `chore-0149` added a stop-and-report rule for a missing one.

Lesson, as of 2026-12-14: in a quest for a file under a skill's `references/`, ask for siblings named in backticks, or put the composing links in `SKILL.md`, where they become profile edges. Also: a new supporting file needs its line in `tests/fixtures/supporting-files.txt`, so list that fixture in `touched_files`.
