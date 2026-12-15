# A verifier makes its own 8.3 short path when the temp folder has none

Round 10 (2026-12-14): `bug-0138`'s child found that this computer's temp folder has no component longer than eight characters, so `%~sI` returned the long path unchanged and setting `TEMP` to it tested nothing. Its verifier made a directory with long component names under the scratchpad, read its short form (`...\SCRATC~1\VERYLO~1\ANOTHE~1`), set `TEMP` and `TMP` to it, and ran `tests.test_install`: 232 tests, OK.

Lesson, as of 2026-12-14: round 9 learned that CI's Windows runners use a short-name temp path (its fix at `208d402` and `536b496`). Confirm the short spelling differs from the long one before trusting a short-path run; create long-named directories to get one.
