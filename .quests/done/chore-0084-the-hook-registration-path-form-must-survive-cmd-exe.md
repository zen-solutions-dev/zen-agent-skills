---
id: chore-0084
title: The prescribed $CLAUDE_PROJECT_DIR hook registration is inert under cmd.exe, so item 3 of chore-0038 needs a different command shape
type: chore
status: done
priority: P2
parent: "ROADMAP Campaign A: broadly shareable (the public kit)"
depends_on: []
mode: afk
touched_files:
  - docs/rationale/agents-md.md
  - .quests/done/chore-0084-the-hook-registration-path-form-must-survive-cmd-exe.md
created: 2026-08-31
---

## Problem

`chore-0038` item 3 asked for the committed hook registration in `.claude/settings.json` to be
made working-directory independent by prefixing the hook path with `$CLAUDE_PROJECT_DIR`. The
agent that worked `chore-0038` declined the item rather than applying it, and measurement confirms
the refusal was correct.

Windows resolves `shell=True` to `cmd.exe`, which does not expand `$NAME`. Measured on
2026-08-31, from this repository, with `CLAUDE_PROJECT_DIR` set:

```text
$VAR form   -> $CLAUDE_PROJECT_DIR/x.py     (passed through literally, unexpanded)
%VAR% form  -> D:/zen-starter-kit/x.py      (expanded)
```

So the prescribed form would register a command whose path is taken literally, which is precisely
the registered-and-inert failure `bug-0050` fixed and counted at fourteen silent session starts.
The item is not merely untested on Windows; as written it would reintroduce a closed bug on one of
the three operating systems this repository targets.

The item is also blocked by `touched_files`: any prefix form trips
`test_the_committed_claude_settings_names_a_hook_that_exists` in `tests/test_hooks.py`, which
`chore-0038` did not own.

## Scope

(Overtaken 2026-12-14 by the maintainer's decision below: the command was kept, so neither it nor
`tests/test_hooks.py` changed; the rewritten acceptance criteria are the contract. Kept as written.)

Choose and apply a command shape for the committed registration that is working-directory
independent **and** survives `cmd.exe`, then make `tests/test_hooks.py` assert that property
rather than merely tolerate the new form.

Out of scope: the interpreter fallback itself (`python3 <hook> || python <hook>`), which
`bug-0050` settled and which this task must preserve; and the `_comment` block, which only existed
to explain a path form and should be written to explain whichever form is chosen.

## Implementation notes

The candidate shapes each have a cost, and the task is to pick one with the reason recorded:

- **Leave the path relative**, as it is today, and document that hooks are invoked from the
  project root. Cheapest, and it is what currently works on all three platforms.
- **A form both shells expand.** No single literal expands under both `cmd.exe` and POSIX `sh`,
  so this means either two registrations or a launcher script.
- **A launcher** that resolves its own directory from `__file__` and needs no variable at all.
  This is the shape `bug-0050`'s fallback already gestures at.

Whatever is chosen, `TheCommittedRegistrationActuallyRuns` (added by `bug-0050`) must keep passing,
since it runs the committed command through the platform's default shell and is the test that
would have caught the original inert registration.

## The maintainer's decision (2026-12-14, round 10, through the question picker)

**Keep the relative command, and record why.** A fresh leaf read three shapes adversarially on
2026-12-14 and measured them on Windows, through `cmd.exe` (`subprocess.run(shell=True)`) and Git
Bash, from a working directory other than the project:

- **Relative, as today**: exits 2 from another directory under both shells; exits 0 from the
  project root. At `SessionStart` with matcher `startup` the working directory is the launch
  directory, and the hook already takes the project root from the payload's `cwd`
  (`.agents/hooks/skill-reachability-reminder.py`). It adds no execution surface and is correct in a
  worktree.
- **A Python one-liner reading `CLAUDE_PROJECT_DIR`** (`python3 -c "...runpy.run_path(...)"`): runs
  from any directory under both shells, with stdin passed through, but `python -c` puts the working
  directory on `sys.path`, so a planted `json.py` there was imported (measured); it needs `-I`. In a
  worktree the variable names the main checkout, so it would run another checkout's hook; a hybrid
  that tries the working directory first is about 450 characters. Unset variable from another
  directory: exit 1. Rejected.
- **Two registrations, or a launcher**: two registrations fire twice and fail
  `test_the_committed_file_registers_exactly_one_hook`; a launcher must itself be found by path,
  which is the same problem. Rejected.
- Also measured: the `$CLAUDE_PROJECT_DIR` form exits 2 under `cmd.exe` and 0 under Git Bash, so the
  original criterion 2 would have discriminated the test's shell rather than the harness's.

The build half goes out as an `afk` child with this decision in its brief.

## Decisions

Recorded 2026-12-14 from the round 10 shape read, measured on Windows through `cmd.exe` and Git
Bash from a working directory other than the project.

- **Chosen: keep the relative command.** It exits 0 from the project root and 2 from another
  directory under both shells; at `SessionStart` with matcher `startup` the working directory is
  the launch directory, and the hook takes the project root from its payload's `cwd`. It adds no
  execution surface and is correct in a worktree. `.claude/settings.json` and `tests/test_hooks.py`
  are left unchanged; the assumption and its two residual cases are recorded in
  `docs/rationale/agents-md.md`.
- **Rejected: a Python one-liner reading `CLAUDE_PROJECT_DIR`.** It runs from any directory under
  both shells, but `python -c` put the working directory on `sys.path` and a planted `json.py` was
  imported, so it needs `-I`; in a worktree the variable names the main checkout and would run
  another checkout's hook; a hybrid trying the working directory first is about 450 characters;
  with the variable unset, from another directory, it exits 1.
- **Rejected: two registrations, or a launcher.** Two registrations fire twice and fail
  `test_the_committed_file_registers_exactly_one_hook`; a launcher must itself be found by path,
  which is the same problem.
- Also measured: the `$CLAUDE_PROJECT_DIR` form exits 2 under `cmd.exe` and 0 under Git Bash, so
  the original criterion 2 would have discriminated the test's shell rather than the harness's.

## Risks and rollback

The risk is the one `bug-0050` recorded: a registration that looks right, exits non-zero or
silently does nothing, and reports no error at session start. Any change here must be validated by
running the committed command through the platform default shell, not by reading it.

Rollback is reverting `.claude/settings.json` to the relative form, which is known-good on all
three platforms. (Overtaken 2026-12-14: `.claude/settings.json` did not change; rolling back the
decision record is reverting `docs/rationale/agents-md.md` and this file.)

## Acceptance criteria (mechanically verifiable)

Rewritten on 2026-12-14 for the shape the maintainer chose (above); the original criteria 1 and 2
asked for a command that runs from any working directory, which the chosen shape does not.

    python scripts/run-checks.py

1. `.claude/settings.json` and `tests/test_hooks.py` are unchanged, and
   `TheCommittedRegistrationActuallyRuns` still passes.
2. This file's `## Decisions` records the chosen shape and the two rejected ones, each with the
   measurement that decided it (the round 10 shape read, 2026-12-14).
3. `docs/rationale/agents-md.md` states, in a dated paragraph outside the verbatim `_comment` block,
   that the committed command assumes the session starts in the project root, that the hook takes
   the project root from its payload's `cwd`, and the two residual cases (a session started from a
   subdirectory; a UNC working directory under `cmd.exe`).
4. `python scripts/run-checks.py` passes.

## Definition of done

Acceptance criteria met, `## Decisions` recorded, `CHANGELOG.md` line added, and this file moved
to `.quests/done/`.
