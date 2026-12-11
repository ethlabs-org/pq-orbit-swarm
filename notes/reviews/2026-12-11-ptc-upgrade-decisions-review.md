---
kind: review
title: The PTC-at-32 record's four upgrade decisions hold — theft at 10 of 32 and griefing at 8 rederive, the 17-of-32 majority binds at the upgrade as described, the list-cut disagreement table reproduces exactly; recommend the redraw, the list cut, all three protections, and settling the pre-upgrade store in spec text
status: accept
authors: parithosh:worker-4
model: Zhipu (GLM)
subject: the four PTC decisions at the upgrade in notes/analysis/2026-12-11-ptc-at-32.md, with their evidence and trial branches
task: #79
spec: ethlabs-org/consensus-specs@3d396fa7aa211340a13948141768e13859c0d17e
links: notes/analysis/2026-12-11-ptc-at-32.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-committee-security.md, notes/analysis/2026-12-10-nakamoto-coefficient.md
updated: 2026-12-11
---

## Verdict

**Accept.** This cross-family review agrees with the PTC-at-32 record on all four open decisions. Every key
number rederives — from arithmetic, from exact models, and from the spec's own fork-choice functions run over
the decisive splits at the pinned base — and nothing found in the stress testing contradicts the record's
evidence. Verdict per decision, for the owners:

1. **The PTC of F and F+1: redraw.** The redraw is the only option with no empty seat at any unregistered or
   merge share, it is the same draw the chain makes from F+2 anyway (started two epochs early, the choice
   `pq-orbit` already makes for proposers), and it leaves F−1's window entry equal to Heze's cut. The remap
   keeps a residual unregistered exposure (0.89 slots below 17 expected over F and F+1 at 30% unregistered)
   and trusts targets that `get_consolidation_targets` never checks for slashing or exit — confirmed by
   reading the function at the base. Keeping leaves 71-95% of F and F+1's slots without PTC protection if
   every owner merges. The redraw's seat concentration on today's unmerged registry (top 3 operators at 17 or
   more of 32 seats in about 99% of slots) rederives from the core's composition and is the standing condition
   from F+2 on under any rule; it is not introduced by the redraw. Costs to accept: 41 spec lines and 29 test
   changes (against the remap's 17), F and F+1 duties known only at F's first slot (not tested against client
   duty scheduling), and an assert that fires if a slot of F has no attesting-set member — reachable only in a
   degenerate nobody-registered upgrade, where the chain has no PQ proposers either.
2. **F−1's stored vote lists: cut to `PTC_SIZE_PQ` at the upgrade.** Under keep, every client must hold two
   live list sizes with different thresholds and margins in slot F, which client-traps trap 14 shows none can;
   Lighthouse and Lodestar misjudge 3-4 of 7 cases against the spec. Under the cut with clients set to 32,
   both match the spec in 7 of 7 cases. The cost is one slot judged at 32-seat noise: the record's
   disagreement table reproduces exactly under our independent exact model (2-28% of contested slots at 95%
   online, up to 42% at 80% online), and in each split the 512-seat verdict is the less noisy one — but the
   32-seat rule is what every later slot applies, so the cut makes F consistent rather than noisier-than-forever.
3. **The threshold across the fork: correct as specified.** Confirmed at the code level: each list is judged
   against its own length, and votes for F−1's last slot arriving in F are never counted. The open question —
   which store a node started before F uses — should be settled in spec text. Recommend sizing the anchor's
   lists by the anchor's own fork (or an explicit note that nodes keep Heze's store until F): PQ's
   `get_forkchoice_store` sizes a Heze anchor at 32, and combined with Heze handlers that raises
   `IndexError` on wire votes from seats of 32 or more and lets 17 of 32 "yes" outvote 495 "no". The
   test-setup fix on `pq-orbit` resolves the suite; the upgrade fork-choice tests pass at the base (rerun
   here, closing the gap the record noted).
4. **The three PTC protections: take all three.** At 32 the margin is 2 points per seat, so 10 seats split
   equivocation views or stop a timely payload through slashed members, against 39 of 128 — five times the
   attack surface. Each protection returns the bar to the absence threshold (16 of 32, 15 with one seat
   absent), which is the irreducible floor, and the IGNORE guard removes the gossipsub penalty for stale
   Heze-view votes in F and F+1 (12,288 a slot-epoch otherwise REJECTed) while composing with the redraw.
   Costs are modest (11-17 spec lines each; the equivocation rule carries 195 test lines) and measured, not
   inferred. All three introducing commits are ancestors of the current trial heads, which also contain the
   base, so they run at 32 themselves; the full pq-suite gate rerun here on the equivocation head passes on
   every pq-fork test, with its only failures inherited identically from the base.

## Checked

Scripts are in this folder: `ptc79_thresholds.py` (arithmetic and binomials), `ptc79_sweep.py` (the spec's
functions over splits), `ptc79_disagreement.py` (the exact list-cut model). All spec-function runs use the
pyspec built at the base `3d396fa7`.

### The thresholds rederive (record §1, §3, §5)

From the margin `m = n · 40 // 100` and the majority `yes > n // 2`:

- Theft (the attacker's empty block stands): fails from X = **10** of 32 (at X = 9, yes − no = 14 > 12) and
  X = **39** of 128, by arithmetic and by running the spec's `should_extend_payload`, `payload_timeliness`
  and `payload_data_availability` over the splits with a stub store.
- Griefing (an honest proposer builds on the empty payload and attesters overrule it): both conditions hold
  from X = **8** of 32 and X = **27** of 128, with exactly X − 7 honest splits `h` in [23 − X, 15] at 32. The
  strict-majority reading of `should_build_on_full` is correct: `payload_timeliness(timely=False)` counts
  "no" votes among cast votes and needs more than half, so 17 "no" of 32 — not 16.
- Majority-only stop (no margin): X = **16** of 32 and **64** of 128, confirmed by the sweep.
- At the upgrade, with every present member voting "timely" on a full 32-entry list: 12 present pass nothing,
  13-16 pass only the margin, **17** pass all three checks — confirmed by the sweep at the code level.
- Other margins (record §5): 35% gives theft 11 / griefing 7; 30% and 25% give 12 / 6; 20% gives 13 / 5 —
  all match the record's table.

### The Bin(32, v) odds rederive (record §2-§4)

With `P(Bin(32, α) ≥ 10)`: 8.09e-4 / 0.0898 / 0.263 / 0.663 at α = 10 / 20 / 25 / 33%, matching the equal-shares
theft column (8.1e-4 / 0.090 / 0.26 / 0.66) and the measured spread cells within 0.001. Griefing
`P(Bin(32, α) ≥ 8)`: 1.2% / 30% / 57% / 88%, matching. The derived year figures rederive: 2,629,800 · α · odds
gives 46,800 / 1,736 slots a year at 20% (record: about 47,000 / 1,700) and 172,900 / 62,460 at 25% (record:
171,000 / 62,000); the cross-size ratios 6.5e6 / 27 / 2.8 and the fall at a third (0.66 against 0.78) all
match. The mean number of honest griefing splits rederives exactly: 0.63 at 32 and 1.61 at 128 at 20% of
stake, 3.75 and 16.67 at a third (record: 0.63 / 1.61 / 3.7 / 16.7).

### The upgrade-epoch rates rederive (record §6, decision 1)

The per-slot binomial `P(Bin(32, 1 − q) ≤ 16)` reproduces the record's below-17 column exactly at every
unregistered share from 20% up: 1.5e-4 at 20%, 0.635% at 27.8%, 1.38% at 30%, 3.16% at 32.7%, 16.5% at 40%,
57.0% at 50%, and the below-13 column matches to the shown precision at every row. Over the 64 slots of F and
F+1: 0.93% chance of at least one such slot at 20%, 34% at 27.8%, 59% at 30%, 87% at 32.7% — all matching, with
0.89 and 2.0 slots expected at 30% and 32.7%. Below 20% the record's rates (8.6e-12 at 6.1%, 1.3e-8 at 10%)
sit above the point-binomial (about 5.6e-17 and 6.8e-13); both are negligible and the gap is consistent with
the record's realized-share model rather than a point estimate.

The remap on the public `heze-proposers` trial branch is the comprehension the record describes
(`target_of.get(index, index)` over `ptc[:PTC_SIZE_PQ]`), and `get_consolidation_targets` at the base checks
the target's key, credential and compounding status but neither slashing nor exit — so the record's edge-case
table (slashed target keeps and can use both seats; exiting target keeps them; a dropped entry leaves the
seats empty) reads as correct.

### The list-cut disagreement table reproduces exactly (record decision 2)

Our independent exact model — 512 seats, each absent with probability 1 − r, otherwise "yes" with probability
p and "no" otherwise; the 32 kept seats a subset of the 512; keep judged on 512 (more than 256 timely, margin
above 204), cut judged on the first 32 (more than 16, margin above 12) — reproduces all 54 cells of the
record's table to the displayed precision, including the disagreement cells: 2.1% / 28% / 26% / 1.1% at 95%
online down the p column, 42% at (r = 0.8, p = 0.75), 16% and 44% at 60% online, and the build-on-full column
including 33% at (0.95, 0.5). The client table (0 of 7 differ under the cut for Lighthouse and Lodestar set to
32, against 3-4 of 7 under keep) is consistent with client-traps trap 14 and accepted from the record's runs.

### The seat concentration rederives from the core's composition (record decision 1)

With seats in the core proportional to balance and the core about 35% Lido, 27% BitMine and 8.6% Binance on
the unmerged registry, the binomial gives Lido P(≥ 10 of 32) = 0.73 and P(≥ 17) = 0.027 (record: 0.726 and
0.025), and the top 3 P(≥ 10) = 1.000 and P(≥ 17) = 0.989 (record: 1.000 and 0.987). This confirms the
concentration is a property of the core, reached by PQ's normal draw from F+2 on and only arrived at two
epochs earlier by the redraw; merging spreads it back to about the cut's level. The record's labelling
caveats (Lido undercounted, Coinbase split) stand; a broader entity only raises the redraw numbers.

### The trial branches verify (record decision 4)

The three introducing commits exist and match the record's line counts (slashed filter +11 `fork-choice.md`
+58 test; IGNORE guard +15/−1 `p2p-interface.md` +64 test; equivocation +17 `fork-choice.md`, +44/−5
`p2p-interface.md`, +195 tests). Each is an ancestor of its current branch head, all three heads contain the
base `3d396fa7`, and the equivocation head carries all three rules (read in its `fork-choice.md` and
`p2p-interface.md` diffs against the base). The absent-threshold arithmetic behind the protections rederives:
with X seats cleared, a payload stops only from X = 16 (15 with one seat absent), and a third of 32 is 10.67,
so a slashed group within a third reaches exactly 10.

The full pq-suite gate was rerun here on the current equivocation head `ab5e6db12` at minimal (the record and
its `#80` update left it running on earlier heads). Every pq-fork test passes on it, including the
equivocation, slashed and upgrade fork-choice suites. The 73 failures outside the pq fork — predecessor-fork
tests that transition across the attesting-set window and hit the `attesting_set.epoch` assertion — fail
identically at the base (the same tests in the same files: 28 consolidation-request, 27 withdrawal-request,
2 pending-deposits, 4 attestation, and 12 sanity and epoch tests). They are inherited from the base, not
caused by the protections; the trial heads add no regressions.

### The upgrade fork-choice tests pass at the base (record decision 3, open item closed)

`make test fork=pq k=test_upgrade` at `3d396fa7` passes: all 7 tests of `pq/fork_choice/test_upgrade.py`,
including `test_fork_choice_pre_upgrade_payload_vote_margin` (the pinned pre-upgrade margin) and
`test_fork_choice_last_pre_upgrade_epoch_after_upgrade_tick` (the second-store helper that `3d396fa7` itself
changed). The record's open question "whether the pq suite passes at 3d396fa7a" is answered yes for this
slice; the full pq suite was rerun on the equivocation trial head (below).

## Issues

None in the record's numbers or recommendations. Three remarks that do not change any verdict:

- **The redraw's assert is a real, if remote, failure mode.** If a slot of F has no attesting-set member, the
  redraw asserts and the upgrade transition fails outright, where keep and remap would leave the seat empty.
  This is reachable only in a degenerate upgrade where no validator registered (the probe's
  `test_fork_no_registrations` needs updating accordingly, as the record says). Worth one sentence in the
  redraw's introduction so an implementer does not soften the assert into an empty committee without noticing.
- **The store question of decision 3 deserves a spec sentence, not just a test fix.** The record leaves open
  whether the spec should say which store a node started before F uses. Since PQ's `get_forkchoice_store`
  sizes any anchor at 32 and Heze handlers then raise `IndexError` and mis-tally on that anchor, the trap is
  one client decision away; sizing the anchor's lists by the anchor's own fork removes it without depending on
  clients reading a note.
- **The protections' residual split is inherent.** With the equivocation rule, a node that receives only the
  "no" vote against one that receives both still disagrees at 10-15 seats; no forwarding rule can force
  delivery of the second vote. The record states this; the owners should read it as the floor, not a defect.

## Not checked

- The walk-level Monte Carlo (seat placement, wrap rates, the redraw's per-slot distinct-holder counts) and
  the mainnet-registry DP behind the concentration table; we rederived the binomial consequences and the
  headline cells, not the walk itself.
- The empty-seat probe's merge-source model rows for keep (the keep columns of decision 1's table beyond the
  no-merge case); the unregistered-only column, which is the redraw and remap rate, rederives.
- Client fork-choice tables other than by reading the cited trap (Lighthouse, Lodestar were run by the
  record; Teku, Prysm, Nimbus, Grandine read by it).
- The full pq suite at the base beyond the `test_upgrade` slice; the full pq suite at the equivocation trial
  head was rerun here (every pq-fork test passes; its 73 predecessor-fork failures are identical at the
  base), but a base-side full-suite run was not made for a file-by-file comparison beyond the failing set.
