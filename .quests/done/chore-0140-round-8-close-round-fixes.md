---
id: chore-0140
title: Round 8's close-round fixes, from the verifiers and the close review
type: chore
status: done
priority: P2
parent: "ROADMAP Campaign G: rollout (round 8 plan, docs/reviews/2026-12-08-kit-r8-plan.md)"
depends_on: []
mode: afk
touched_files:
  - scripts/run-checks.py
  - scripts/install.py
  - scripts/scan-secrets.py
  - .gitignore
  - tests/test_run_checks.py
  - tests/test_install.py
  - tests/test_scan_secrets.py
  - tests/test_orchestrate_claim.py
  - tests/test_observatory_serve.py
  - tests/test_quests_validate.py
  - tests/test_hooks_reachability.py
  - docs/INSTALL.md
created: 2026-12-09
---

## Problem

Round 8's five build quests (`bug-0133` to `bug-0136`, `chore-0138`) each passed an independent verifier, and the close review (house-review, both axes and security, over `1b797b6..f9161c3`) found nothing above minor. Their minor findings are fixed here, in one round, as `orchestrate` Step 6 says. Each item names where it was found; the round 8 plan's Record holds the verdicts.

## Scope

**In scope**, each item with a test that fails before its fix where a test can (commit those red tests first, in their own commit):

From the verifiers:

1. `scripts/run-checks.py` (`bug-0133`): tests for three checks that mutation showed nothing exercises: the containment re-check before `rmtree` in `remove_run_dir` (swap the runs parent for a link, or patch `_directly_beneath`, between `make_run_dir` and `remove_run_dir`; assert `(cleanup did not complete)` and nothing removed); the retry on WinError 5 and 32 (patch the removal to raise `OSError` with `winerror=32` once, then succeed); the check after `mkdtemp` (patch `tempfile.mkdtemp` to return a path outside the parent; assert a refusal).
2. `docs/INSTALL.md`: "two runs started together do not collide" becomes "do not collide in the install gates".
3. `scripts/install.py`: `_beneath`'s docstring "One manifest serves every home installed to from this checkout" adds "unless `--record` names another".
4. `tests/test_orchestrate_claim.py` (`chore-0138`): a self-test of `_assert_canonical_age_within` feeding malformed or out-of-bound ages (for example `2d 03h 5m`, `1d 0h 5m`, `2d 3h 6m` at an elapsed of 0.5 s) and asserting `AssertionError`.
5. `tests/test_observatory_serve.py` (`chore-0138`): add `ConnectionRefusedError` to the still-reported negative subtests, so widening the filter to `ConnectionError` fails.
6. `tests/test_quests_validate.py` (`bug-0135`): `test_strict_with_links_is_refused` (both copies' classes) also asserts the line contains "cannot be combined".
7. `scripts/scan-secrets.py` (`bug-0134`): rewrap the module docstring paragraph the fix round reflowed; its "unreadable list" sentence adds that a could-not-run message's text is withheld too; `_path_masker` falls back to withholding (never a traceback) on any exception from `term_list`, not only `CannotRun`, with a test.
8. `tests/test_hooks_reachability.py` (`bug-0136`): the guard's `dir_fd` pass-through applies only to a relative path; it intercepts `os.link`, `os.symlink` and `os.truncate` aimed under the checkout; `_is_inside` decodes a `bytes` path with `os.fsdecode`. A subtest for each.

From the close review:

9. R8-01, `scripts/run-checks.py` `_clear_read_only`: never follow a link (skip `os.path.islink(path)`), and add the write bit rather than replace the mode (`os.chmod(path, os.lstat(path).st_mode | stat.S_IWRITE)`).
10. R8-02, `.gitignore`: ignore the atomic write's temporary file too (`scripts/.install-manifest.json*`); show `git check-ignore` passes for a `.tmp` name.
11. R8-03, `scripts/install.py` `save_manifest`: a short retry on WinError 5 and 32 around `os.replace` (as `remove_run_dir` has), then a plain-language error naming the record rather than a traceback; the temporary file is still removed on failure.
12. R8-04, `scripts/run-checks.py`: on a normal run the output still ends with the summary, as `docs/spec/cloud-executable.md`'s Output row says. Remove the run directory, and print any `(cleanup did not complete)` line, before the summary is printed; keep the `finally` as the fallback for an interrupted run.
13. R8-12, `scripts/run-checks.py` `remove_run_dir`: a `FileNotFoundError` counts as removed only if the run directory is in fact gone (`not Path(run_dir).exists()`); otherwise retry or report.

**Out of scope:** any spec text; any gate's behaviour beyond the items above; the private terms half of `scan-secrets.py`; `CHANGELOG.md`, `ROADMAP.md`, `docs/reviews/`, and quest files (the orchestrator's).

## Acceptance criteria (mechanically verifiable)

    python scripts/run-checks.py

- [ ] Every item has a test or a stated reason it cannot have one, and each test that can fail before its fix was committed red first.
- [ ] The first verifiers' surviving mutations now fail a test: `bug-0133` M2, M5 and M10; `chore-0138` d1 and d2 and the `ConnectionError` widening; `bug-0135`'s mutation (c) by wording.
- [ ] `ZEN_CHECKS_SCOPE=full python scripts/run-checks.py` passes.

## Definition of done

- [ ] Acceptance command passes locally.
- [ ] Conventions in AGENTS.md followed.
- [ ] File moved to `.quests/done/` by the orchestrator at landing; changelog line by the orchestrator.
