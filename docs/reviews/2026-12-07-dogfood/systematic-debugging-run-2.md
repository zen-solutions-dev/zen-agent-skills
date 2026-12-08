# Dogfood record: `systematic-debugging`, run 2

The defect was chosen by the round 6 orchestrator, not by the running session. The running session did not write the skill. It ran [`systematic-debugging`](../../../.agents/skills/systematic-debugging/SKILL.md) as written, afk (nobody present), on branch `zen/r6-feat-0063`, cut from `origin/zen/kit-r6-2026-12-07` at `d10378fdf9bae35356dd968dc7cc6462b9002d9e`. It read no quest file, review, or git history about this skill or this defect.

Investigation bound: the default, **five disproved hypotheses**. It was fixed in the session's working notes before the first trial of step 5; this file was written once, at the end of the run (see "Friction" below).

## Diagnosis record

### verdict

`root_cause_found`

### symptom

A shipped skill's `SKILL.md` that loads a draft sibling with a guard line that carries no `; otherwise` of its own and ends without a full stop, followed directly (no blank line) by an ATX heading and then by unrelated text containing `; otherwise`, is not reported. Observable: `validate-skills.py`'s `main()` over such a tree prints no line containing `guards the draft 'drafty' with no '; otherwise' clause`, where a line is expected. The same text with a blank line between the guard and the heading prints the warning.

The fixture body of the shipped skill `alpha` (the draft is `drafty`):

```text
If `drafty` is installed, read and follow it now
## Next step
Run the tests; otherwise report.
```

### reproduction

Red command (a throwaway harness, rung 5 of step 2, that calls the real `main()` on a temporary `.agents/skills/` tree with one shipped skill and one dated draft, and exits 1 when the missing-fallback warning is absent):

```bash
python red.py <kit_root> heading
```

`red.py` and every copy below live in a scratch directory under the system temp (`.../Temp/claude/s/<session>/scratchpad/sd-run2-feat0063/`), outside the tracked tree. `<kit_root>` is a directory holding a `scripts/` copy.

| Run | Tree | Variant | Result |
|---|---|---|---|
| 1 to 3 | copy of `scripts/` at `d10378f` | `heading` | warning absent, exit 1, 3 of 3 |
| 4 | tracked worktree at `d10378f`, run read-only | `heading` | warning absent, exit 1 |
| 5 | copy | `blank` (blank line between guard and heading) | warning present, exit 0 |

Deterministic: no clock, randomness or ordering in the path; the harness pins `today` to 2026-12-07 for the draft-expiry check it does not measure. The working tree and the base it started from are the same commit with no local change, so the two runs step 2 asks of an isolated agent are runs 1 and 4, and both are red: the defect was already there.

Further input variants, all on the unmodified copy:

| Variant | Input | Warning |
|---|---|---|
| `heading_inline` | guard line, then `# Build; otherwise skip` | absent (red) |
| `heading_fullstop` | guard line ending in `.`, then heading, then `; otherwise` text | present |
| `heading_blank_after` | guard, heading, blank line, `; otherwise` text | present |
| `plainline` | guard, plain line `Next step`, `; otherwise` text | absent: one wrapped paragraph, accepted by the documented wrap rule |
| `setext` | guard, `Next step`, `---------`, `; otherwise` text | absent (see "Adjacent observation") |

So the symptom needs all three: no full stop or semicolon closing the guard line, an ATX heading as the next line, and no blank line before the later `; otherwise`.

### hypotheses

**Step 4, localization, before any hypothesis.** In the copy, `check_draft_references` in `scripts/validate-skills.py` was instrumented to print, per shipped skill, what enters the guard check (the draft set and `literal_ranges`) and, per `GUARD_OPEN_RE` match, what leaves it (span, group 2, group 3, whether the match start is inside a literal). One run each of `heading` and `blank`:

| Variant | drafts | literal ranges | match span | group 2 | group 3 |
|---|---|---|---|---|---|
| `heading` | `['drafty']` | `[(146, 154)]` | `(143, 229)` | `' now\n## Next step\nRun the tests'` | `'; otherwise'` |
| `blank` | `['drafty']` | `[(146, 154)]` | `(143, 191)` | `' now'` | `None` |

Boundary placed: the inputs to the check are identical; the value is first wrong in the `GUARD_OPEN_RE` match itself, whose sentence scan (group 2) runs through the heading line into the next paragraph and takes that paragraph's `; otherwise` as the guard's group 3. The warning is never appended (it is not appended and then lost downstream).

**Ranked candidates**, written before the first trial. The list was not seen by a person: the run was afk, so it was tested in this order.

1. H1. `_GUARD_STOP`, the set of boundaries that end the guard's sentence scan, has no alternative for an ATX heading line, so the scan crosses the heading. Prediction: adding only an ATX-heading alternative to `_GUARD_STOP` makes `heading` warn and leaves `blank` warning.
2. H2. The heading is incidental: the cause is that the scan class `[^.;]` crosses newlines at all. Prediction: confining the scan to one line (`[^.;\n]`) makes `heading` warn, and it is the change the contract allows.
3. H3. The heading changes what the check is given (the guard is read as inside a literal, or the draft is not recognised). Prediction: the draft set or literal ranges differ between `heading` and `blank`.

**Trials, in order.**

- H3, trial: the paired probe output for `heading` and `blank`, compared field by field (the one thing varied is the blank line). Result: draft set `['drafty']` and literal ranges `[(146, 154)]` in both, `in_literal=False` in both. **Disproved.**
- H1, first attempt: void. The patch script that was to add the heading alternative failed its own assertion (an escaping mistake in the script), so the copy `kit_h1` was unchanged and its runs measured nothing. Not counted.
- H1, trial: copy `kit_h1` differing from the instrumented copy only in `_GUARD_STOP`, which gains one alternative, `\n[ \t]{0,3}#{1,6}(?:[ \t]|\n|$)` (an ATX heading line). Result: `heading` warns, group 2 `' now'`, group 3 `None`; `blank` warns as before; `heading_inline` warns; `plainline` still accepted. **Consistent with H1**, and a sufficient condition; per step 5, not yet the cause until a second change is tried.
- H2, trial (the deliberate second change): copy `kit_h2` differing only in the scan class, `[^.;]` to `[^.;\n]`. Result: `heading` warns, but so does `plainline`. The repository's own suite `tests/test_validate_skills_composition.py`, copied beside each copy and run there, fails `test_a_guard_wrapped_across_lines_is_accepted` and `test_a_guard_wrapped_inside_a_list_item_is_accepted` under `kit_h2`, and neither under `kit_h1` or the clean copy. AGENTS.md section 5 states the guard sentence "may wrap across lines". The change clears the symptom only by breaking that contract. **Disproved** as the cause; it shows what the two changes share: the scan must end before the line after the heading.

Under every copy, `test_the_real_kit_passes` errors because a copy of `scripts/` has no `.agents/skills/` beside it; the same error in the clean copy shows it is the copy's, not a trial's.

Disproved: 2 (H3, H2) of a bound of 5.

### root_cause

`GUARD_OPEN_RE` in `scripts/validate-skills.py` reads the guard's sentence with `((?:(?!{_GUARD_STOP})[^.;])*)` and ends it only at a full stop, a semicolon, or a `_GUARD_STOP` boundary (a blank line, a list-item start, a fence line). An ATX heading line is not among those boundaries, though in Markdown it ends the paragraph, so a guard line without its own closing punctuation is read as continuing through the heading into the following paragraph, and a `; otherwise` there fills group 3. Both consumers of the match then treat the guard as complete: `check_draft_references` appends no missing-fallback warning, and `guards_load_of` returns `True` (observed on the clean copy for the fixture body; `False` under `kit_h1`), so such a guard also satisfies a draft's "Composed by" claim in `check_composed_by`.

### confirming_observation

With only `_GUARD_STOP` changed to recognise an ATX heading line, the `heading` match ends at `' now'` with group 3 `None` and the warning is printed, while the `blank` control and the repository's wrap-across-lines tests are unchanged. Had the heading not been the boundary the scan wrongly crosses, the match would still have run to span `(143, 229)` and group 3 would still have read `'; otherwise'`. The alternative change that also clears the symptom (H2) does so only by forbidding all wrapping, which the contract and two existing tests reject, so the cause is the missing heading boundary, not wrapping in general.

### implicated_files

- [`scripts/validate-skills.py`](../../../scripts/validate-skills.py): `_GUARD_STOP` and `GUARD_OPEN_RE`, consumed by `check_draft_references` and `guards_load_of`.
- [`tests/test_validate_skills_composition.py`](../../../tests/test_validate_skills_composition.py): where the existing "a guard does not borrow a later otherwise" cases live; none has a heading.

### regression_observable

Given a shipped skill whose body is a guard line ``If `drafty` is installed, read and follow it now`` (no closing punctuation, no `; otherwise`), followed on the next line by an ATX heading (`## Next step`, and the one-hash form `# Build; otherwise skip`), followed with no blank line by text containing `; otherwise`, and `drafty` a dated draft: `validate-skills.py` prints `guards the draft 'drafty' with no '; otherwise' clause`, and `guards_load_of(body, "drafty")` is `False`. The plain wrapped guard (`plainline`, and the existing wrap tests) stays accepted.

## Adjacent observation, outside the report

A setext heading (`Next step` over `---------`) after the guard line also lets the guard borrow a later `; otherwise`, and H1's change does not clear it: `---------` is not a list-item start because no space follows the first dash. In CommonMark the setext underline makes the whole preceding paragraph, guard line included, a heading, so whether this is a defect or a guard that is not a sentence at all is a question for whoever writes the quest. Not investigated further.

## Friction with the skill

- **Step 5 against step 8.** Step 5's sufficient-condition trial for H1 is, materially, the fix applied in a copy; step 8 forbids applying the fix in a copy and offering it as a patch. The run kept the trial's change only as the description of the one thing varied, and offers no patch, but the line between "trial" and "fix in a copy" is thin and the skill does not draw it.
- **Bound "in the record before the first trial", with a supplied destination.** The skill wants the bound declared in the record before the first trial, and also writes the record to the destination once. This run declared it in working notes and wrote the file at the end; a reader has the session's word for the order.
- **The ranked list shown to the person.** Afk, so not seen; recorded as such.
- **"Copy enough that the thing still runs."** A copy of `scripts/` was enough for the red command but not for one test of the copied suite (`test_the_real_kit_passes`), which needs the real skills tree. Noted, not worked around.
