# Closing a quest breaks every document that links its file

Round 7 (2026-12-08) closed `chore-0110` to `chore-0114` by moving them to `.quests/done/`, and the `doc links` gate then failed on five broken links: each F plan in `docs/reviews/` linked its own quest file. Two more traps of the same family hit the same round: the closed-quest ratchet (`.quests/validate.py`) failed until each close carried its changelog line, and a quest naming a file it would create failed the backlog gate until `touched_files` named the directory instead (`b9ffd61`).

Lesson, as of 2026-12-08: in each close commit, `git grep` for the quest's file name and re-anchor every link, add its task-log line, and run `python .quests/validate.py --strict` and the doc links gate before pushing. When writing a quest that creates a file, name its directory in `touched_files`.
