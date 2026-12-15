# An approved tightening changes only with the maintainer, even when a measurement backs the change

Round 10 (2026-12-14): the maintainer approved `bug-0139`'s shape with "name `git rm --cached .quests`" for a staged link. The build child found that `--cached` leaves the file on disk, so the next `git mv` fails; the orchestrator switched to `git rm -f .quests` (the shape read's own alternative) and filed it as a two-way decision. The close review (R10-11) held that changing a tightening the maintainer approved as binding was the maintainer's call; asked at the close, the maintainer accepted it.

Lesson, as of 2026-12-14: when a child shows an approved tightening is wrong, relay the fix to the child if it is urgent, but put the change to the maintainer through the picker in the same round, before landing if the round allows, and never file it under "two-way decisions taken without asking".
