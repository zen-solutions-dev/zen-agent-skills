# A verifier never sees the child's report, so evidence that lives only there fails

Round 8 (2026-12-09): `bug-0135`'s quest asked for "a note for the changelog line" naming an adopter-facing break. The child put it, as briefed, under "Notes for integration" in its report. The verifier, who by design (`A7`) is not shown the report, found no evidence in the tree and returned `fail` on that criterion alone. The orchestrator relayed the note verbatim and the verifier re-ruled `pass` at the same sha (`ab89b2c`).

Lesson, as of 2026-12-09: a criterion whose evidence is a report field, not a file, either goes out of the quest's acceptance list into the orchestrator's landing checklist, or the verifier's brief carries the quoted text. Never overrule the verdict yourself; send the evidence and let the verifier rule again.
