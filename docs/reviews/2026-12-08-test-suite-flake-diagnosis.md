# Diagnosis: the `test suite` gate that failed once under concurrent load

The `systematic-debugging` record for [`chore-0133`](../../.quests/done/chore-0133-diagnose-the-test-suite-gate-flake.md), round 7, 2026-12-08. Written by the `chore-0133` debugging child, run unattended (mode afk), so the ranked hypotheses below were not shown to a person before the trials.

**Investigation bound, declared before the first trial: five disproved hypotheses.** The reproduction was time-boxed to about 45 minutes of wall-clock runs, as the brief asked.

## verdict

`not_reproducible`. Eleven full runs of the gate's exact command, four and seven at a time, under load from other round 7 children, all passed; 151 looped passes of the suite's six tightest wall-clock tests all passed. One fragile bound was found and shown to fail when pinned past it (H1), but nothing showed it was exceeded on 2026-12-07, and the 127.0.0.1 traceback the round 6 note kept is printed by every passing run. No `root_cause` is offered.

## symptom

Reported in [the round 6 plan](2026-12-07-kit-r6-plan.md), its 2026-12-07 observation: one run of `python scripts/run-checks.py` on the held ledger branch reported `failed  test suite` while the fix child ran its own full suite on the same computer. A rerun of the whole suite passed (`Ran 1990 tests`, `OK (skipped=18)`). The only part of the output that was kept was the note that a 127.0.0.1 test server's traceback was in it; the failing test's name and traceback were not captured.

As an observable: the gate's command, `python -m unittest discover -s tests -p test_*.py` run from the repository root in a hermetic home (see `run_gate` and `hermetic_home_env` in [`run-checks.py`](../../scripts/run-checks.py)), exits non-zero with at least one `FAIL:` or `ERROR:` line, while another full suite runs on the same computer; and exits 0 when run again.

## reproduction

**Tree state.** Branch `zen/r7-chore-0133` at `8bf2d61` (`origin/zen/kit-r7-2026-12-08`), Windows 11, Python 3.11.10, 16 logical processors. Eight scratch clones of that commit (`copy0` to `copy7`, made with `git clone --no-hardlinks` from this worktree) in the session scratchpad on drive C:, outside the tracked tree; this worktree is on drive D:, as the round 6 worktrees were. No tracked file was changed to reproduce anything. While the runs went on, the integration branch moved to `f515e95`, which this record's branch merged before landing. Between `8bf2d61` and `f515e95` the only code and test changes are `bug-0131` and `bug-0132`: `scripts/scan-secrets.py`, `scripts/validate-skills.py`, `tests/test_scan_secrets.py` and `tests/test_validate_skills_composition.py`. None of them is a test named below, starts a server, sleeps, or reads the clock, but the concurrent runs were **not** re-derived on `f515e95`: every count in this record is for `8bf2d61`.

**The harness.** A scratch script, `driver.py`, starts the gate's exact command once per copy, all at the same moment, each in its own hermetic home built by `run-checks.py`'s own `hermetic_home_env` (so the decoys and dropped variables are the gate's), and records each run's exit code, last line, and every `FAIL:` or `ERROR:` line. One harness flaw: it waits for the runs in order, so its elapsed column is close to the slowest run's time for all but the first; the `Ran ... in` lines below are each run's own.

**Background load, uncontrolled.** Other children of round 7 were running their own acceptance commands on the same computer throughout. A sample at the start showed 64 `python` processes and 85 percent average processor load, and 66 processes and 85 percent during the seven-wide round. That load is realistic for the reported conditions and is not something this run held still.

**Red command attempted, the four-wide round, exactly as run** (run twice, as rounds `r1` and `r2`):

```bash
cd /c/Users/hamsa/AppData/Local/Temp/claude/s/096738951128/scratchpad && S=C:/Users/hamsa/AppData/Local/Temp/claude/s/096738951128/scratchpad && for r in r1 r2 r3 r4 r5 r6; do python driver.py D:/zen-starter-kit/.claude/worktrees/agent-a503b29fe36d9b902 $r $S/copy0 $S/copy1 $S/copy2 $S/copy3; done
```

Stopped by hand after `r2` to widen the load; `r3` had just started and its partial output is discarded, not counted.

**The seven-wide round, exactly as run:**

```bash
cd /c/Users/hamsa/AppData/Local/Temp/claude/s/096738951128/scratchpad && S=C:/Users/hamsa/AppData/Local/Temp/claude/s/096738951128/scratchpad && python driver.py D:/zen-starter-kit/.claude/worktrees/agent-a503b29fe36d9b902 w7 $S/copy0 $S/copy1 $S/copy2 $S/copy3 $S/copy5 $S/copy6 $S/copy7
```

**What they produced.** Every run's own last lines, tabulated from the per-run output files:

| Round | Runs at once | Result of each run | `Ran 1996 tests in` | `FAIL:` or `ERROR:` lines |
|---|---|---|---|---|
| baseline (worktree, real home, not hermetic) | 1, beside other children | `OK (skipped=18)` | 697.7 s | 0 |
| `r1` | 4 | `OK (skipped=18)` four times | 549.9 s to 554.2 s | 0 |
| `r2` | 4 | `OK (skipped=18)` four times | 557.4 s to 564.0 s | 0 |
| `w7` | 7 | `OK (skipped=18)` seven times | 652.1 s to 656.7 s | 0 |

Observed rate: **0 failures in 11 concurrent hermetic runs** (plus 0 in the one baseline run), against one failure in an unknown number of runs on 2026-12-07.

**A narrower loop, run at the same time.** A second scratch script, `tight_loop.py`, ran the six tests whose assertions carry the smallest wall-clock bounds (named under H1 below) back to back in `copy4`, in a hermetic home, for 25 minutes alongside rounds `r2` and `w7`:

```bash
cd C:/Users/hamsa/AppData/Local/Temp/claude/s/096738951128/scratchpad && python tight_loop.py copy4 25
```

Result: **151 passes, 0 failing** (906 executions of the six tests), each pass taking 7.9 s to 13.6 s. The last line of the loop's log was `150	0	8.4	` (pass number, exit code, seconds, no failing lines).

## hypotheses

Ranked before the first trial, most likely first. Not shown to a person (unattended run).

1. **H1: a test with a wall-clock bound ran past it under processor contention.** If so, the gap the test assumes is short is observably long under load, and pinning that gap past the bound fails the test the same way.
2. **H2: concurrent runs share state** (a fixed temporary path, a fixed port, the real home or `~/.config`, git's global configuration, an environment variable). If so, running copies at once fails where one run alone passes, and the failure names a path, port or setting both runs touched.
3. **H3: the 127.0.0.1 server traceback is the failure.** If so, it appears in failing runs and not in passing ones.
4. **H4: a test reads the calendar date and a run crossed a boundary** (midnight, a month). If so, the failure is tied to the time of day the run started.

### Localization, before any cause

The suite's own bounds were read first, to know where to probe. Every test server binds port `0` (an ephemeral port), in `test_check_provenance.py`, `test_orchestrate_claim.py` and every `serve.make_server` call; every scratch directory comes from `tempfile.mkdtemp` or `TemporaryDirectory`; the one fixed temporary path, `gettempdir()/scratch.txt` in `test_hooks_worktree_boundary.py`, is a string handed to the hook under test and is never written. The gate gives each run its own `mkdtemp` home, and `test_orchestrate_claim.py`'s sandbox sets `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_NOSYSTEM`. Only `test_orchestrate_claim.py` and `test_quest_tracker.py` read the calendar clock (`datetime.now`) at all.

The tightest wall-clock bounds found, with the margin each assumes:

| Test | Bound | Margin measured here under load |
|---|---|---|
| `test_orchestrate_claim.AgeAndHandoverTests.test_s023_age_is_whole_units_never_negative`, subtest `(-40, "0m")` | from `iso(-40)` in the test to `datetime.now()` inside `claim.py` must stay under about 19 s (20 s, less up to 1 s that `iso()` truncates) | 1.23 s to 2.26 s, 15 samples |
| `test_observatory.ReaderDoesNotTakeAWriteLockTests.test_the_reader_does_not_wait_out_the_writer` | `db.connect` under a held writer, 2.0 s | worst 0.016 s, 20 samples |
| `test_observatory_serve.TestLiveWatcher.test_a_resubscribe_leaves_the_watcher_polling` | a change event within 2 s of the append | in the loop only |
| `test_observatory_serve.TestLiveOverHttp` (stream, HEAD) | 10 s stream deadline, 8 s HEAD, 3 s drain | in the loop only |

### H1: a wall-clock bound exceeded under load. Not confirmed; not disproved

Trials:

- **Measured the gap** with a scratch probe, `age_probe.py`, that drives `test_orchestrate_claim.py`'s own `Sandbox`, `iso()` and `claim.py` exactly as the `(-40, "0m")` subtest does, during the seven-wide round:

  ```bash
  cd C:/Users/hamsa/AppData/Local/Temp/claude/s/096738951128/scratchpad && python age_probe.py copy4 10
  ```

  Output, last lines: `9	gap=2.16s	code=1	age='0m'	ok` and `0 of 10 iterations printed an age other than '0m'`. Every gap was 1.23 s to 2.16 s; five earlier samples under the four-wide load were 1.91 s to 2.26 s.
- **Pinned the gap deliberately**, one variable: a sleep between planting the claim and running `status`, everything else as above.

  ```bash
  cd C:/Users/hamsa/AppData/Local/Temp/claude/s/096738951128/scratchpad && python age_probe.py copy4 1 17; python age_probe.py copy4 1 21
  ```

  Output: `0	gap=18.73s	code=1	age='0m'	ok`, then `0	gap=22.59s	code=1	age='1m'	FAIL`. So a gap past about 20 s does fail that subtest, as `AssertionError: '1m' != '0m'`. That is a sufficient condition for one possible failure, and the subtest's docstring claim ("a few seconds past each boundary so the run's own duration cannot carry the age over a minute") holds only while the run's duration stays under about 19 s.
- **Measured the reader bound** with `reader_probe.py` (the test's own steps, timed): `worst 0.016s against the test's 2.0 s bound`.
- **Looped all six tight tests** under the four-wide and seven-wide load: see the loop result above.

Result: every bound measured holds with a margin of roughly ten times or more under the load this run could produce. H1 stays the most plausible class, and the `(-40, "0m")` subtest is the most fragile member found, but nothing observed here shows that any bound was exceeded on 2026-12-07. Counted as neither confirmed nor disproved.

### H2: shared state between concurrent runs. Disproved for the load reproduced

Trial: the four-wide and seven-wide rounds above are exactly this trial, the same command from separate copies at once, against the single runs. Result: 0 failures in 11 concurrent runs, and the localization found no fixed port, no written fixed path, and a separate home per run. Disproved for up to seven concurrent copies; a shared resource that only a different mix of gates (the install gates, for example, running beside a suite) would touch is not covered.

### H3: the 127.0.0.1 traceback is the failure. Disproved

Trial: count it in passing runs. Result: every one of the twelve green runs above prints exactly one, ending in

```text
Exception occurred during processing of request from ('127.0.0.1', 21623)
...
ConnectionAbortedError: [WinError 10053] An established connection was aborted by the software in your host machine
```

It comes from `socketserver`'s default `handle_error` in an observatory test server thread: a request thread still reading a kept-alive connection when the test's client closes it. In a verbose run of the observatory modules alone it printed during `test_observatory_serve.TestSkillUsage`. It is noise that appears in every passing run, so its presence in the failing run's output said nothing about which test failed, and it is likely what drew the eye away from the real `FAIL:` block on 2026-12-07.

### H4: a calendar boundary. Not trialled

Only `test_orchestrate_claim.py` and `test_quest_tracker.py` read the clock, and both read it as a span rather than a date: the claim tests through `iso()` and a `started >= before` check, the tracker through a 120 s window around a claim's `at` (both covered by H1, and 120 s is far from anything measured here). The time of day of the 2026-12-07 run was not recorded, so this cannot be checked against it. Not counted toward the bound.

Disproved count: 2 (H2 for the load reproduced, H3), below the bound of 5.

## missing_input

What would change this answer:

1. **The failing run's own output.** `run-checks.py` already prints the full output of a failed gate under `----- test suite: failed -----`, so on 2026-12-07 the `FAIL:` or `ERROR:` block and its traceback were on screen; only the noise traceback was noted. The failing test's name and assertion message would turn this into a one-test red command.
2. **The load profile of that moment**, which this run could not reproduce: how many suites and which other gates ran at once, and whether the computer was memory-bound or swapping. Eleven concurrent runs here never pushed the tightest measured gap past 2.3 s.

## Proposed follow-up (for `chore-0135`, if the orchestrator dispatches one)

No cause is confirmed, so nothing below is a fix for one. Two changes would make the next occurrence diagnosable, and one hardens the most fragile bound found.

1. **Keep a failing gate's output.** In [`run-checks.py`](../../scripts/run-checks.py), when a gate ends `failed` or `unrunnable`, also write its full output to a file under a gitignored path (for example `.zen-checks/<gate>-<timestamp>.txt`) and print that path in the note. Test, in `tests/test_run_checks.py`: a stub gate that fails writes a file holding its output, and the report names the file; a passing gate writes none. Files: `scripts/run-checks.py`, `tests/test_run_checks.py`, `.gitignore`.
2. **Silence the noise traceback.** Override `handle_error` on `ObservatoryServer` in `scripts/observatory/serve.py` to swallow `ConnectionAbortedError`, `ConnectionResetError` and `BrokenPipeError` (a client closing is the normal end of a request there, as the event stream's own handler already treats it) and defer to the default for anything else. Test, in `tests/test_observatory_serve.py`: a client that opens a keep-alive connection and closes it leaves nothing on the captured standard error, while a handler that raises another exception still reports it. Files: `scripts/observatory/serve.py`, `tests/test_observatory_serve.py`.
3. **Widen or remove the 19 s assumption** in `test_s023_age_is_whole_units_never_negative`'s `(-40, "0m")` subtest, for example by timing the step and asserting the age `format_age` gives for the measured span, so the subtest no longer depends on the run being fast. Its regression check is the pinned trial above: with a 21 s sleep between planting and `status`, the subtest must still pass. File: `tests/test_orchestrate_claim.py`. Optional; it is hardening of a sufficient condition, not a fix of an observed failure.

## Cleanup

Scratch copies, probes and run outputs lived only in the session scratchpad and were deleted when the run ended. No tracked file other than this record was written.
