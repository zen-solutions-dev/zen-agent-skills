# Adding a new test does not change "the acceptance command and its checks"

**Decision, recorded 2026-12-14**, by the maintainer through the question picker in round 10 (plan at `docs/reviews/2026-12-14-kit-r10-plan.md`, close review finding R10-01).

Round 10's plan glossed `A8` self-merge guard 2's "the acceptance command and its checks" as "the tests the `test suite` gate runs included", and the loop brief `feat-0129` copied it as "any check or test it runs". The close review showed that reading makes every `tdd` build one-way, so the improvement loop could only ever build documentation.

Decision, as of 2026-12-14: adding a new test beside a change is not a change to the checks; editing, deleting, skipping or loosening an existing test, fixture or gate is (the line `A11` draws). `.agents/rules/autonomy.md` was not edited; a later round may settle the wording there. Refines the 2026-12-08 entry on classifying doors from `A8`'s list, which stands.
