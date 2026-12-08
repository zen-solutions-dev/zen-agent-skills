# Independent check: `systematic-debugging`, run 2

The check `feat-0063` asks for, of the diagnosis in [`systematic-debugging-run-2.md`](systematic-debugging-run-2.md). The checker wrote neither [`systematic-debugging`](../../../.agents/skills/systematic-debugging/SKILL.md) nor the diagnosis, and was not briefed by the session that produced the diagnosis (rule `A7`). It ran on 2026-12-07, afk, on branch `zen/r6-feat-0063-check`, cut from `origin/zen/r6-feat-0063` at `4cff16f`, whose parent `d10378f` is the tip of `origin/zen/kit-r6-2026-12-07`: the base is current. No tracked file was edited; every harness and copy lives in the session scratchpad, outside the tree, and does not survive the session.

**Verdict on the diagnosis: confirmed.** The named cause is the cause of the reported symptom. Two findings narrow how far it reaches: the same mechanism leaks through four more Markdown constructs the record did not try, and the repository had already recorded this symptom before the run (see "The bar").

## 1. The diagnosis, checked

### The checker's own red command

A harness written for this check, not the runner's `red.py`. It loads the tracked `scripts/validate-skills.py` read-only with `importlib`, asserts that its `_GUARD_STOP` is the one the harness models, optionally swaps `GUARD_OPEN_RE` **in memory only**, writes a temporary `.agents/skills/` tree (shipped skill `alpha` holding the fixture body, dated draft `drafty`, optionally with "Composed by alpha." in the draft's description), calls the real `main()` with `today` pinned to 2026-12-07, and exits 1 when a variant the contract says must warn does not.

```bash
python probe.py <worktree> none atx
```

Fixture `atx`, the record's own body:

```text
If `drafty` is installed, read and follow it now
## Next step
Run the tests; otherwise report.
```

Verbatim output, three runs, each exiting 1; then the blank-line control, exiting 0:

```text
none       atx                    expect=warn warned=False guards_load_of=True  composedby_error=False exit=0 g2=' now\n## Next step\nRun the tests' g3='; otherwise'
none       atx_blank              expect=warn warned=True  guards_load_of=False composedby_error=True  exit=0 g2=' now' g3=None
```

(`exit=0` is `main()`'s own code, a warning being no error; the harness's exit is the red signal.) Reproduced 3 of 3, deterministic, and the captured groups match the record's localization table character for character.

### Trials the runner did not run

| Trial | One thing varied | Result | Bears on |
|---|---|---|---|
| T1, the claimed second consequence through `main()` | the draft's description says "Composed by alpha." | heading body: no composed-by error; blank-line body: the error | Confirms the record's claim that the leak also satisfies `check_composed_by`, which the runner observed only on `guards_load_of` |
| T2, a different single change | the scan class `[^.;]` becomes `[^.;#]`, `_GUARD_STOP` untouched | `atx`, `atx_h1_inline`, three-space-indented and closed-hash headings all warn; the repository's composition suite passes in a copy (only the copy-only `test_the_real_kit_passes` error, present in the clean copy too); but `#hashtag; otherwise ...` on the next line and "follow it for issue #12; otherwise skip." now warn falsely | Clears the symptom by a different mechanism. What it shares with the runner's H1 is the one thing the record names: the scan must stop at the heading's marker. Its false positives show it is the neighbourhood, not the cause |
| T3, could the cause be narrower or elsewhere | heading shape: `# Build; otherwise skip` inline, `   ### Next` (three spaces), `## Next ##` | all leak on the clean code, all warn under H1's change | H1's alternative covers every ATX form tried |
| T4, the class | the line after the guard is a blockquote (`> A quote`), a thematic break (`***`, `___`), an HTML block start (`<div>`), a setext underline (`---------`, `=========`), or a GFM table | **all leak on the clean code; H1's change clears none of them.** A change adding setext, blockquote, thematic-break and HTML-start alternatives clears all but the table, keeps `wrap_plain`, `#hashtag` and "issue #12" accepted, and leaves the copied composition suite as clean as the unpatched copy | See "What the check adds" |
| T5, is the defect live | each candidate change run over the real kit's 37 skills | `0 error(s), 0 warning(s)` under the clean code and under every change | The defect is latent: no shipped skill trips it today |

The runner's H2 (`[^.;\n]`) was re-run in memory: it clears `atx` and rejects the wrapped guard of `test_a_guard_wrapped_across_lines_is_accepted`, as the record says. H3 (the inputs differ) was not re-run; T1 to T4 do not depend on it.

### What the check adds to the record

- **The cause is right and its altitude is low.** The record's `root_cause` says an ATX heading line "is not among those boundaries, though in Markdown it ends the paragraph". True, and the general form is that `_GUARD_STOP` enumerates three of CommonMark's paragraph-ending constructs (a blank line, a list-item start, a fence) and omits the rest: ATX and setext headings, blockquotes, thematic breaks, and HTML block starts. A quest written from the `regression_observable` as worded pins only headings, and its natural fix, H1's alternative, closes one of five holes.
- **The setext case is a defect, not an open question.** The record leaves it as "a defect or a guard that is not a sentence at all". Both CommonMark readings give the same answer: if the underline makes the guard line part of a heading, the `; otherwise` after it is in another block; if it does not, the scan still crosses a block boundary. Either way the validator should not credit the guard with that clause.
- **A nit on `implicated_files`.** The record says none of the existing "does not borrow a later otherwise" cases "has a heading". The first subtest of `test_a_guard_does_not_borrow_a_later_otherwise` does (`## Next step`), with blank lines on both sides, so the blank line stops the scan first and the heading is never exercised. That is why the suite missed this, and worth saying in the quest.
- **The table variant** leaks too; whether a GFM table interrupts a paragraph depends on the renderer, so it is reported and not counted.

**Verdict: confirmed.** Two different single changes clear the symptom, and what they share is the boundary the record names; the one candidate that clears it otherwise (H2) breaks the contract. Nothing observed contradicts any field of the record. The additions above widen the quest that should follow; they do not refute the diagnosis.

## 2. The five corrections `feat-0062` made

The five, as asserted in `TestWhatTheDogfoodAdded` in `tests/test_systematic_debugging.py` (four of them are also explained in the skill's `references/red-flags.md`; the copy boundary is not):

| Correction | On this run | Where the record shows it |
|---|---|---|
| A measurement is a claim about the harness until a second source agrees (step 1) | **Fired, unattributed.** No number was measured; the one harness artifact the run met was checked against a control | "Under every copy, `test_the_real_kit_passes` errors ...; the same error in the clean copy shows it is the copy's, not a trial's." Run 4 against the tracked tree is a second source too, though the record cites step 2 for it |
| The knob before the rate (step 2) | **Not applicable.** The defect never looked intermittent; its "Record what you pinned" clause was followed in passing | "Deterministic: no clock, randomness or ordering in the path; the harness pins `today` to 2026-12-07" |
| Probe the whole suspect region (step 4) | **Fired.** The probe covered what enters the check (draft set, literal ranges) and what leaves the match (span, both groups, the literal test), not only the regex the runner suspected, and that is what disproved H3 before it was ranked | The localization table and "the inputs to the check are identical; the value is first wrong in the `GUARD_OPEN_RE` match itself" |
| A sufficient condition is not the cause (step 5) | **Fired, and changed the record.** H1's success was held as a sufficient condition and H2 tried deliberately; the confirming observation names what both share | "Consistent with H1, and a sufficient condition; per step 5, not yet the cause until a second change is tried." |
| Copy enough that the thing still runs, and no more (step 3) | **Fired, with a minor obstacle.** A `scripts/` copy ran the red command; the copied suite's one real-kit test could not run | Friction item 4, and the `test_the_real_kit_passes` line |

Obstacles: one, minor (the copy boundary, judged below). Corrections that did not come up: one (the knob).

## 3. The bar, and what the run showed about the skill

### The bar

Stated in the quest: "a diagnosis produced by a session that did not write the skill, over a defect that session did not choose, which survives a check by an agent that produced neither."

**Cleared, on its stated terms.** The record says the round 6 orchestrator chose the defect and that the running session did not write the skill; the skill dates from `d1c5eac` on 2026-08-29 and the run from 2026-12-07; the checker produced neither, and the diagnosis survives. The first two halves rest on the record's word and the commit history; the checker has no other way to observe them.

**One qualification the maintainer should weigh.** The quest prefers "a defect nobody in this repository has diagnosed yet". This one was already recorded: `ROADMAP.md` carries, as an owed nit from round 2's close re-check, that the guard-sentence check "still lets an ATX heading directly under a guard line, with no blank line between, borrow a later '; otherwise'" (also in `docs/reviews/2026-11-25-retro-marjana-r2.md`). That is the symptom with its trigger named, and the cause is one step from it. The record says what the runner did not read (quest files, reviews, git history) and does not quote the defect report it was handed, so the checker cannot tell how much of the answer arrived with the input. The run is still independent evidence about the procedure (the localization, the ranked list, the deliberate second change), but it tests the skill's discipline more than its power to find an unknown cause, which is the half `feat-0062` showed was weak.

### The runner's four friction points

| Friction | Judgment |
|---|---|
| Step 5 against step 8: a trial's change is the fix in a copy | **A real wording gap, minor.** Step 5 requires changes in a copy that make the symptom go away and requires the record to name "every change trialled"; step 8 forbids applying the fix in a copy "and offer it as a patch". For a one-line regex the trialled change is the patch, and the record carries it verbatim. The skill should say a trialled change is recorded as the variable varied and is not a fix. T4 shows why the distinction matters: H1's change, read as a fix, closes one hole of five |
| The bound "in the record before the first trial" with a destination supplied | **Mostly a misreading.** Nothing in step 8 forbids writing the record at the destination with the bound first and adding to it within the same run; "never rewritten" binds a later run, not this one. The residual point is real and small: any order claim inside a single-session record rests on that session's word |
| The ranked list shown to the person | **A misreading.** The skill already answers it: "with nobody present, record that the list was not seen and test in your own order". The run did exactly that; it is compliance, not friction |
| "Copy enough that the thing still runs" | **Not a defect.** The thing was the red command, and it ran. Running the copied suite changed what "the thing" was, and the rule's own criterion (whatever its imports, package layout and data files need) names the missing skills tree. The run noticed and controlled for it, which is the rule working |

### What else the check showed about the skill

- **Nothing in the procedure asks whether the cause is one instance of a class.** Step 2 asks to minimise the input; step 5's second change looks for another way to clear the same symptom. Neither asks for sibling inputs the same cause produces, and the runner, who did vary inputs and found setext, stopped there. A `regression_observable` scoped to the reported input then sends a quest after one hole. Offered for the maintainer to weigh, not as a contract defect: the contract asks for the cause of the reported symptom, and the run gave it.
- **The record does not carry the defect report as handed.** The contract's `symptom` is the restatement, and step 1 is where the report becomes an observable; without the original, a reader cannot see what the restatement added. Relevant to the bar above.

**Not decided here:** promotion. That is the maintainer's.
