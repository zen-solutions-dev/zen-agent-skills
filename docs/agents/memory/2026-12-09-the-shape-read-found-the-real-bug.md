# The adversarial shape read found the design's real defect before anything was built

Round 8 (2026-12-08): `bug-0133`'s first shape gave each acceptance run its own install home. The adversarial read (house-review's security axis, run before the build, plan at `a6d03d1`) found that every run still shares one install record, `scripts/.install-manifest.json`, read and written with no lock and non-atomically, and that a torn write reads as an empty record. The first shape would have kept the flake and could have erased the record of a real installation. The maintainer chose a per-run home and record instead; the verifier then showed a planted record byte-identical across two concurrent runs (`57ee24d`).

Lesson, as of 2026-12-08: the read is worth its cost on a one-way door even when the change looks small. Give it the code paths, not only the quest, and ask what state the change leaves shared.
