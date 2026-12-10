# A pipe to `tail` hides the validator's exit code

Round 9 (2026-12-09): the orchestrator closed `chore-0145` with `python .quests/validate.py --strict 2>&1 | tail -1 && git commit ... && git push`. The validator reported one error (the closed quest had no changelog line), but the pipeline's status was `tail`'s, so the commit and the push went through (`44038fc`). The next commit (`7086239`) added the line.

Lesson, as of 2026-12-09: run a gate whose exit code decides a push on its own, or under `set -o pipefail`; never chain a push after `| tail`. Closing a quest at landing needs its changelog line in the same commit, because the `backlog` gate requires one.
