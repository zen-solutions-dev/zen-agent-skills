# Land a child that merged the integration tip with a merge commit, not a fast-forward

Round 7 (2026-12-08) landed `chore-0135` by fast-forward to `6c10c7b`, a merge whose first parent was the child's own branch and whose second was the integration tip `a4dd718`. The integration branch's first-parent chain then ran through the child's commits and skipped the orchestrator's own landing of `chore-0133` (`688cb86`) and its close (`a4dd718`). The kit derives release content from first-parent logs (`CHANGELOG.md`'s Unreleased section), so those commits fell out of that view. The close review found it (R7-06).

Lesson, as of 2026-12-08: when a child's head is a merge of the integration tip into its branch, land it with `git merge --no-ff` on the integration side (a mechanical merge under `A8`'s exception), not with a fast-forward. A fast-forward is right only when the child's history is linear on the tip.
