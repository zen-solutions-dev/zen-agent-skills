---
title: orchestrate conformance
spec: docs/spec/orchestrate.md
audited: 2026-12-07
---

# orchestrate conformance matrix

Spec-vs-implementation audit of the orchestrator claim, built by `feat-0127`: the script
[`claim.py`](../../.agents/skills/orchestrate/scripts/claim.py), the steps of
[`orchestrate`'s `SKILL.md`](../../.agents/skills/orchestrate/SKILL.md) that take, keep and
release the claim, and the tests in
[`test_orchestrate_claim.py`](../../tests/test_orchestrate_claim.py), against the approved
contract [`orchestrate.md`](orchestrate.md). The rest of `orchestrate` is outside that contract
and outside this audit.

**Who produced this verdict.** The implementing agent of `feat-0127` wrote this matrix over its own
work, on 2026-12-07, so it is the implementer's reading, not an independent audit (`A7`); the
verifier the orchestrator dispatches is the independent check. The spec's text was not edited:
`spec_digest.py` printed the same digest before and after the work. The `zen-config` Readers row
this quest amended is pending the author's re-approval, as that spec's header says.

**Rows changed 2026-12-07 by the round 6 close round's fix agent** (branch `zen/r6-fixes`), again
the implementer's reading over its own work: S-018, S-024, S-028, S-032, the new S-034, and the
Claim branch and Exit codes rows. S-024, S-032 and S-034 are audited against the spec's amendment
notes of that date, which are **pending the author's re-approval**, so those rows do not audit an
approved contract.

## What this audit can and cannot establish

The script's rows are evidenced by tests that run `claim.py` as a subprocess against a throwaway
checkout whose `origin` is a local bare repository, asserting its output, exit code and the
remote's refs. Where a hosting service's behaviour is needed, a stand-in takes its place, and the
row says which: a `pre-receive` hook on the bare repository for a server's refusal, a `pre-push`
hook in the checkout to run a rival session at the moment a race needs it, a stand-in ssh server
for a branch that moves between two connections, a fake `ssh` program for the ssh options git is
given, and a credential helper that waits for a person unless git's environment says none is
there. A stand-in proves the script's behaviour against what the stand-in does, not against the
hosted service it stands for.

The rows for `orchestrate`'s steps (S-004, S-005's second half, S-008's last-act clause, S-013's
second half, S-014's ordering, S-022, S-025, S-026) cite prose. That establishes the skill
**instructs** the behaviour, not that anything enforces it: an agent can skip the step.

Each test was watched failing before the code it covers was written, or, where the code came
first because an earlier slice needed it, after the code was broken on purpose; the implementer's
report for `feat-0127` lists which.

## Matrix

| Section | Item | Status | Evidence | Note |
|---|---|---|---|---|
| Scenarios | S-001 a claim on a repository with no orchestrator claim | Conformed | `test_s001_claim_on_a_repository_with_no_claim`; `new_claim()`, `cmd_claim()` | Asserts the orphan commit, the neutral author and committer, the message, the one-entry tree, every `claim.json` value, `claimed`, the branch with its source, and both release commands. Beyond the spec, the commit's dates are written in UTC |
| Scenarios | S-002 a second claimant is rejected | Conformed | `test_s002_second_claimant_is_rejected` | The rival session's real `claim.py` runs from the second checkout's `pre-push` hook, after that checkout has read `origin` and before its push arrives; `origin` refuses the second push and the re-read shows the first claim |
| Scenarios | S-003 claim refuses under another session's claim | Conformed | `test_s003_claim_refuses_under_another_sessions_claim` | Asserts the labelled lines in the spec's order, then the two release commands |
| Scenarios | S-004 orchestrate refuses to start under another session's claim | Conformed (prose) | [`SKILL.md`](../../.agents/skills/orchestrate/SKILL.md) "The orchestrator claim": "Tell the person what `claim` printed, as printed" and "Cut no integration branch, push nothing, and never run `release` yourself" | Step 1 item 2 says to stop there on exit 1 or 2 |
| Scenarios | S-005 the same session resuming holds its own claim | Conformed | `test_s005_same_session_resuming_holds_its_own_claim`; [`SKILL.md`](../../.agents/skills/orchestrate/SKILL.md) Step 5 item 6, "Then run `claim` with the session value the plan records" | The script half is tested, including other round and integration-branch arguments; the restart half is prose |
| Scenarios | S-006 status reports a live claim | Conformed | `test_s006_status_reports_a_live_claim` | An undefined key is neither printed nor fatal |
| Scenarios | S-007 status with no claim | Conformed | `test_s007_status_with_no_claim` | |
| Scenarios | S-008 the owner releases at retirement | Conformed | `test_s008_owner_releases_at_retirement`; [`SKILL.md`](../../.agents/skills/orchestrate/SKILL.md) "Step 8: release the orchestrator claim" | The last-act ordering is prose |
| Scenarios | S-009 the person releases a stale claim | Conformed | `test_s009_person_releases_a_stale_well_formed_claim`, `test_s009_person_releases_a_stale_malformed_claim` | The printed line is run in the shell it was printed for (PowerShell on Windows, `sh` elsewhere), from an unrelated directory, then again with `-C` changed to a second checkout of the same repository |
| Scenarios | S-010 no age makes a claim stale by itself | Conformed | `test_s010_no_age_makes_a_claim_stale` | |
| Scenarios | S-011 release names a claim that is no longer there | Conformed | `test_s011_release_names_a_claim_that_is_no_longer_there` | `--commit` must be the full commit id; an abbreviation is a different name and is refused the same way |
| Scenarios | S-012 release when there is nothing to release | Conformed | `test_s012_release_when_there_is_nothing_to_release` | |
| Scenarios | S-013 the remote refuses the deletion | Conformed | `test_s013_the_remote_refuses_the_deletion`; [`SKILL.md`](../../.agents/skills/orchestrate/SKILL.md) Step 8, "give the person what `release` printed and the release commands in it" | Stand-in: a `pre-receive` hook refusing deletions. A hosted ruleset is not exercised |
| Scenarios | S-014 handover releases, then the successor claims afresh | Conformed | `test_s014_handover_then_the_successor_claims_afresh`; [`SKILL.md`](../../.agents/skills/orchestrate/SKILL.md) "A successor never inherits a claim" | |
| Scenarios | S-015 no integration prefix configured | Conformed | `test_s015_no_integration_prefix_configured`; `claim_branch()` | All three commands |
| Scenarios | S-016 an unusable integration prefix is treated as absent | Conformed | `test_s016_an_unusable_integration_prefix_is_treated_as_absent`; `parse_zen_config()` | A missing file, a block that does not parse, a newer `config_version`, and `none`, each with its own reason |
| Scenarios | S-017 a checkout with a different remote is warned | Conformed | `test_s017_a_checkout_with_a_different_remote_is_warned`, `test_s017_one_trailing_slash_or_git_raises_no_warning`; `urls_match()` | The hosted URLs reach the bare origin through `url.<base>.insteadOf`, so the checkout's configured `origin` is the hosted URL |
| Scenarios | S-018 git cannot answer: unreachable, no origin, a prompt, missing or old git | Conformed | `test_s018_origin_cannot_be_reached`, `test_s018_no_origin_remote`, `test_s018_a_credential_git_could_only_get_by_prompting`, `test_s018_ssh_runs_in_batch_mode_unless_the_person_chose_a_command`, `test_s018_git_is_not_on_the_path`, `test_s018_git_older_than_2_24`; `find_git()`, `check_git_version()`, `read_origin()` | Once the branch is known, every case ends with the branch line, and the case with no `origin` remote prints `reason: no origin remote`. The prompt case runs against a local server answering 401 with a credential helper that waits unless it sees `GIT_TERMINAL_PROMPT=0` and `GCM_INTERACTIVE=never`; the ssh case records the options git gives a fake `ssh` |
| Scenarios | S-018, a real Git Credential Manager window | Not-built | None | No local stand-in opens one; the helper above stands in for its environment check only. Accepted, with reason |
| Scenarios | S-018, a real ssh key that needs a passphrase | Not-built | None | The test proves git is given `BatchMode=yes`, which is what stops ssh asking; no key with a passphrase is exercised. Accepted, with reason |
| Scenarios | S-019 status over a malformed claim | Conformed | `test_s019_status_over_a_malformed_claim`, `test_s019_limits_are_inclusive`; `inspect()`, `claim_problem()` | 22 cases, each breaking the rule it names and later ones, so the first rule in the spec's order is what is named. A `started` that matches the form but is no real time (month 13) is read as not in the form |
| Scenarios | S-020 claim over a malformed claim | Conformed | `test_s020_claim_over_a_malformed_claim` | For the claim's own session and another |
| Scenarios | S-021 a value claim would write is missing or unsafe | Conformed | `test_s021_a_value_claim_would_write_is_missing_or_unsafe`, `test_s021_an_unsafe_remote_is_named_without_echoing_it`; `values_problem()` | |
| Scenarios | S-022 work in another repository goes to the person | Conformed (prose) | [`SKILL.md`](../../.agents/skills/orchestrate/SKILL.md) "Every child runs in the claimed repository." and "start no child there, and claim nothing else" | |
| Scenarios | S-023 the age is whole units, never negative | Conformed | `test_s023_age_is_whole_units_never_negative`, `test_s023_age_format_for_fixed_spans`; `format_age()` | |
| Scenarios | S-024 a refused push with no live claim behind it, as amended | Conformed | `test_s024_a_push_refused_for_another_reason`, `test_s024_the_winner_released_in_between`, `test_s024_a_push_refused_by_the_checkouts_own_hook`; `EXISTED_RE` | Against the 2026-12-07 amendment note, pending re-approval, which tells the cases apart by git's refusal text as `EXISTED_RE` does. Stand-ins: a `pre-receive` hook for the protection rule, a stand-in ssh server that creates the branch after the first read and deletes it after the refused push, and a `pre-push` hook in the checkout, whose refusal is reported as the push refused, not as `origin` refusing |
| Scenarios | S-025 orchestrate does not start when the claim cannot be shown | Conformed (prose) | [`SKILL.md`](../../.agents/skills/orchestrate/SKILL.md) "Exit 2 stops the run too, since one orchestrator per repository cannot be shown." | |
| Scenarios | S-026 orchestrate claims before its first push | Conformed (prose) | [`SKILL.md`](../../.agents/skills/orchestrate/SKILL.md) Step 1 item 2, "before you cut or push anything"; "record the printed `session:` and `commit:` values in the plan" | |
| Scenarios | S-027 a credential in the origin URL never leaves the machine | Conformed | `test_s027_a_credential_in_the_origin_url_never_leaves_the_machine`, `test_s027_redaction_and_cleaning_at_the_functions`; `clean_url()`, `redact()` | git's echo of the URL comes from a `pre-receive` hook on the bare origin; every object in the bare repository is searched for the token |
| Scenarios | S-028 a release raced by a fresh claim leaves the fresh claim | Conformed | `test_s028_release_raced_by_a_fresh_claim_leaves_the_fresh_claim`, `test_s028_the_lease_refuses_a_branch_moved_before_the_push_reads_it` | The first test runs the rival's real release and claim from the releasing checkout's `pre-push` hook, after git has read the remote for the push, where the server's own check of the old value refuses even an unleased deletion. The second moves the branch through the stand-in ssh server after `release`'s fetch and before its push connects, so only the lease refuses: replacing `--force-with-lease` with `--force` makes it fail, which the first does not |
| Scenarios | S-029 no harness session id | Conformed | `test_s029_no_harness_session_id` | |
| Scenarios | S-030 release from a checkout of another repository is refused | Conformed | `test_s030_release_from_a_checkout_of_another_repository_is_refused`; `git_release_lines()` | The printed git deletion is run in its shell and deletes the claim through the checkout's own `origin` |
| Scenarios | S-031 an integration prefix that makes no valid branch name | Conformed | `test_s031_an_integration_prefix_that_makes_no_valid_branch_name`; `branch_problem()` | The checkout's `origin` is unreadable, so a read would have shown |
| Scenarios | S-032 paths with spaces are quoted for each shell | Conformed | `test_s032_paths_with_spaces_are_quoted_for_each_shell`, `test_s032_a_quote_in_a_path`, `test_s032_printed_lines_run_from_paths_with_spaces_and_quotes`, `test_s032_curly_single_quotes_are_doubled_for_powershell`, `test_s032_a_curly_apostrophe_in_a_path_runs_in_powershell`; `release_commands()`, `quote_powershell()` | The curly quotes are audited against the 2026-12-07 amendment note, pending re-approval; the end-to-end curly test runs the PowerShell line through PowerShell and skips, saying so, where none is installed. The spec's own example is checked at the function, since no test machine has that interpreter path; the end-to-end test runs a copy of the script from a path holding a space and a quote |
| Scenarios | S-033 the claim commit is never signed | Conformed | `test_s033_the_claim_commit_is_never_signed`, `test_s033_a_repository_that_requires_signed_commits` | The signing program is a stand-in that the same test shows signing an ordinary commit. `git commit-tree` does not read `commit.gpgsign` in the git this ran on, so the explicit off switches guard a later git; the test was seen failing with signing forced on |
| Scenarios | S-034 origin pushes to another repository than it reads from | Conformed | `test_s034_a_push_url_other_than_the_fetch_url_cannot_tell`, `test_s034_the_urls_are_named_cleaned`; `read_origin()` | Against the 2026-12-07 amendment, pending re-approval. The claim is taken in the push repository first, then all three commands run from a checkout whose `pushurl` names it; a push URL carrying a credential is named cleaned. Several push URLs and a `pushInsteadOf` rewrite reach the same comparison through `git remote get-url --push --all`, and are not exercised separately |
| Proposed Surface | Terms: cleaned URL, redacted, release commands, session | Conformed | `clean_url()`, `redact()`, `release_commands()`; `test_s027_redaction_and_cleaning_at_the_functions` | |
| Proposed Surface | Claim branch: name, source, validity | Conformed | `claim_branch()`, `branch_problem()`; see S-015, S-016, S-031 | Every command prints a `branch:` line with its source, as the last line of its output, `cannot tell` included once the branch is known |
| Proposed Surface | Claim file: orphan, neutral identity, never signed, one entry, 16 KiB, keys, types, string rule, unknown keys ignored, URL matching | Conformed | `inspect()`, `claim_problem()`, `urls_match()`; see S-001, S-006, S-017, S-019, S-033 | |
| Proposed Surface | Commands: `-C`, status, claim, release (lease, remote match, malformed has the lease alone) | Conformed | `cmd_status()`, `cmd_claim()`, `cmd_release()`; see S-009, S-028, S-030 | |
| Proposed Surface | Exit codes, all three commands | Conformed | Each scenario test asserts its exit code | S-034's exit 2 is the amendment's. Two cases the table leaves open: a refused claim push whose re-read finds this session's own claim (`claimed` if it is this run's commit, else `resumed`, exit 0), and a lost lease whose re-read finds no branch (`no orchestrator claim; nothing released`, exit 0) |
| Proposed Surface | Output: first lines, labelled lines in order, age, warning, git's text redacted | Conformed | `show()`, `claim_lines()`, `git_text()`; `test_s003_claim_refuses_under_another_sessions_claim` | git's text is echoed one line at a time behind `git: `, with control characters escaped, so a server's message cannot pass for a line of the script's own |
| Proposed Surface | What `orchestrate` does with each result (six rows) | Conformed (prose) | [`SKILL.md`](../../.agents/skills/orchestrate/SKILL.md) "The orchestrator claim", Step 1 item 2, Step 5 item 6, Step 8 | |
| Constraints | Prompts off; batch-mode ssh unless the person chose one; never signed | Conformed | `Git`, `default_ssh()`; see S-018, S-033 | |
| Constraints | Refs in full, `--end-of-options` where accepted, no argument beginning with `-` | Conformed | `read_tip()`, `read_claim()`, `cmd_claim()`, `cmd_release()` | Passed to `ls-remote`, `fetch` and `push`. Only git 2.56 was run here; that 2.24 accepts every one of these calls is not exercised |
| Constraints | Reads `origin` at the moment it runs, never a remote-tracking ref | Conformed | `read_claim()` | Reads through `ls-remote`, then fetches the branch into `FETCH_HEAD` with an empty refmap, so no remote-tracking ref is written or read |
| Constraints | `zen-config` read only from a parseable block at version 1, only `integration_prefix` | Conformed | `parse_zen_config()`, `claim_branch()` | The parser restates `zen-config`'s block grammar, as `sitrep`'s does; no test yet holds the two to the same verdicts |
| Constraints | Privacy: neutral identity, `who` the only field naming a person | Conformed | `new_claim()`; `test_s001_claim_on_a_repository_with_no_claim` | |
| Constraints | The term is always "orchestrator claim" | Conformed | [`SKILL.md`](../../.agents/skills/orchestrate/SKILL.md) "The orchestrator claim" | |

## Spec findings

Reported, not edited; the approved text is the maintainer's.

1. **Answered 2026-12-07 by an amendment note under S-024, pending the author's re-approval**,
   which tells the cases apart by git's refusal text, as the script does. The finding as first
   reported: **S-024 keys its two cases on what the re-read finds, but both re-reads find no branch.** A
   protection rule that refuses the claim push leaves no branch behind, exactly as a winner who
   released in between does, so "when the re-read found no claim branch, it says `claim` may be run
   again" would also cover the protected branch the scenario's next clause sends to the person. The
   script tells them apart by git's refusal text: a refusal that says the branch was there
   (`[rejected]`, `fetch first`, `already exists`, `failed to update ref` and the like) gets "may be
   run again", and any other gets the advice to ask the person. A question for the maintainer:
   whether the scenario should say so.
2. **The approval is not tied to the text.** `spec_digest.py` reports the spec `unbound`; the
   `approved_digest` is the maintainer's to record, as the spec's approval line says.

## Coverage proof

- **audited**: every scenario S-001 to S-034 (S-024, S-032 and S-034 as amended); the Proposed Surface's Terms, Claim branch, Claim
  file, Commands, Exit codes, Output and "What `orchestrate` does with each result"; every
  Constraint. Goals and Non-Goals were read against the rows above; no Non-Goal is built (no
  expiry, no takeover, no gate).
- **unreconciled**: two items, both Not-built and accepted with reason: S-018's real Git
  Credential Manager window, and S-018's real ssh key with a passphrase. No item is Diverged.
