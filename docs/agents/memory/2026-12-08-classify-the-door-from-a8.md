# Classify a round's door from A8's list, not from the size of the change

Round 7 (2026-12-08, plan at `docs/reviews/2026-12-08-kit-r7-plan.md`) wrote in its plan that no child held a one-way door, because every change looked small. The close review (finding R7-01) showed the kit's own definition says otherwise: `A8` guard 2 in `.agents/rules/autonomy.md` (which `GLOSSARY.md`'s "One-way door" points to) counts any change to an approved spec, to the acceptance command or its checks, and any `hitl` quest. Round 7 touched all three. No adversarial shape read ran before the builds; the maintainer accepted the close review's security axis in its place.

Lesson, as of 2026-12-08: at Step 1 item 5, mark each child's door by checking its owned paths against `A8` guard 2's list, and say in the plan which item of the list makes it one-way. Size is not the test.
