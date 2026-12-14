---
kind: analysis
title: The #5989 draft merges only into a byte-identical target, caps every registered balance at its threshold raised to the balance, rewrites every registered validator's credentials, keeps Heze's PTC for F and F+1, fails outright when no active candidate survives the merge, and its fork tests are broken; of #230's eight changes two still apply as blocking, three are resolved or changed, three remain
status: final
authors: parithosh:worker-5
task: #247
spec: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
links: ethereum/consensus-specs#5987, ethereum/consensus-specs#5989, notes/analysis/2026-12-11-registration-consolidations-5987.md, notes/analysis/2026-12-11-registration-consolidations-fork-design.md, notes/findings/2026-12-11-low-registration-ptc-at-the-upgrade.md, notes/findings/2026-12-11-unfinalized-registrations-at-the-upgrade.md, notes/findings/2026-12-11-merge-pending-target-empty-candidates.md, notes/findings/2026-12-11-late-resubmission-drops-star.md
updated: 2026-12-14
---

## Question

What does the fork side of the registration-consolidation drafts do with
consolidation entries at the upgrade, and how does each piece interact with the
rest of `upgrade_to_pq`? Where does that agree with the recommendations of
[the fork-design record](registration-consolidations-fork-design.md) (merged as
#230), and what still needs action?

Reviewed here: ethlabs-org/consensus-specs branch `pq-orbit-consolidations` at
`05eaf56ecde3e42010e1331a101acd3481f97f50` — `pq-orbit` `81116d48b8ff0fa50ff4d19b22045c64d5df71d3`
with consensus-specs#5987 (head `f787d1dd07fa63fec58191e849143a62370c101d`) and
consensus-specs#5989 (head `b9bcbcc1829e2e674492847542f7e61049f62678`) merged as
drafts. Reviewer model: Zhipu GLM-5.3-Flash-Uncensored, served by Ethereum
Foundation inference. Graph reachability of the stored rows and balance
accounting across the merge are traced in
[the #5987 analysis record](registration-consolidations-5987.md); this record
does not redo them.

## Method

- Read the draft's `specs/_features/pq/fork.md`, `specs/heze/beacon-chain.md`
  and the drawn-from helpers at the pin, the two pull request descriptions, and
  the records above. Every line reference below was checked against
  `git show 05eaf56ec…:<path>`.
- Four targeted pyspec runs on the minimal preset at the pin
  ([probe_merge.py](2026-12-11-fork-side-consolidation-merge/probe_merge.py)),
  each building a Heze state, writing registrations with Heze's one-row-per-
  validator semantics, and calling the built `upgrade_to_pq`:
  (A) every active validator consolidates into one pending target;
  (B) a target resubmits its identical self-registration after the finalized
  slot and five sources consolidate into it;
  (C) one active target receives the merges of all other validators;
  (D) threshold and raise edges (threshold 2,047/2,048/0/9,000 against
  balances 2,048 and 8,100 ETH).
- Targeted test runs at the pin: `test/pq/fork/` (38 failed, 0 passed),
  `test/pq/transition/` (5 failed, 2 passed), the draft's new Heze-side
  `test_process_consolidation_request.py` (5 passed), Heze `sanity/test_blocks.py`
  (3 passed). Minimal preset only; the mainnet preset runs none of these fork
  tests (no consolidation churn at that registry size).

## Result — what the draft does at the pin

**The record Heze leaves.** One row per validator index in
`pre.validator_pq_registrations`: `validator_index`, `target_index`,
72 bytes of `pq_data`, a `sweep_threshold` in whole-ETH increments, and the
`slot` at which the row was last written
(`specs/heze/beacon-chain.md` L166–172). A later request overwrites the row of
its source and restamps the slot, whether or not the bytes change (L775–783).
An exit or an EL consolidation removes the row (L359, L384; slashing exits, so
it removes too). A consolidation is accepted only if the target already holds a
self-row with the same `pq_data` and `sweep_threshold` (L765–773), and pending
and not-yet-active validators can register and be targets (L694–701 note).

**1. The order of filter, merge and `compute_validators`**
(`fork.md` L520–525). `upgrade_to_pq` first drops every row written after the
finalized slot (`remove_unfinalized_registrations`, L178–191). The filter reads
the whole list, so it covers consolidation entries and self-registrations
alike; an overwrite is not rolled back, so a validator whose latest row is
unfinalized counts as unregistered even if an earlier version was finalized
(the resolution of [the unfinalized-registrations finding](../findings/2026-12-11-unfinalized-registrations-at-the-upgrade.md)).
Second, `process_validator_pq_registrations` (L206–233) merges, then sets caps
and credentials, on the filtered rows. Third, `compute_validators` (L291–335)
builds the validator records from what is left. The merge runs on `pre` before
anything else reads balances, so the consolidated balances are what
`compute_validators` copies and what the draws see.

**2. The merge itself** (`get_consolidation_targets` L88–109,
`apply_upgrade_consolidation` L117–131). A consolidation applies only if its
target still holds a self-row whose 72-byte `pq_data` and raw
`sweep_threshold` equal the source row's (L104–107), and whose key is not
derived from any validator's BLS key (the self-row filter, L251–257). The
draft does not follow the target's registration as it stands at F: a target
that changed its key or threshold since the source submitted strands the
source. The merge moves the source's entire balance to the target, zeroes the
source's balance and effective balance, and exits the source at the upgrade
epoch with withdrawability at the same epoch (L125–130), consuming no churn.
One hop by construction: a target needs a self-row and a source's row is a
consolidation row, so sources and targets are disjoint and no loop can close.
Rows are matched against the filtered list, so an unfinalized target row
breaks every edge into that target (see [the star finding](../findings/2026-12-11-late-resubmission-drops-star.md)).

**3. The stored maximum and the threshold-as-cap**
(`get_upgrade_max_effective_balance` L143–163). Each registered validator's cap
is its `sweep_threshold` in ETH (L152). Out of range — below 32 or above 8,192,
zero included — the draft falls back to the stored maximum of the Heze
validator (L153–157): Heze's accessor (`electra/beacon-chain.md` L744–750,
inherited) returns 2,048 ETH for a `0x02` validator and 32 ETH otherwise, and
reads nothing out of credential bytes 1–2, which have no meaning in Heze at
this pin. Then the raise: a cap more than one increment below the balance
becomes the balance, floored to the increment and capped at 8,192 (L159–162),
so a registration cannot be used to withdraw without churn and only a balance
above 8,192 leaves an excess to the sweep (the note, L137–140). Run D checked
the edges: threshold 2,047 with 2,048 ETH keeps cap 2,047 (the raise needs more
than one increment of headroom); threshold 0 with 2,048 ETH gives cap 2,048;
threshold 9,000 with 2,048 ETH gives cap 2,048; threshold 2,048 with 8,100 ETH
gives cap 8,100.

**4. Credentials and effective balances of registered validators**
(`process_validator_pq_registrations` L218–232). Every registered `0x01`
validator becomes `0x02` unconditionally (L222–225), and every registered
validator with compounding credentials has bytes 1–2 rewritten with the
computed cap, changed or not (L226–227). A merge target's effective balance is
set to its floor post-merge balance first ("A target counts its consolidated
balance at once", L228–231), then every registered validator's effective
balance is capped at the cap (L232); non-targets keep their Heze effective
balance under that cap. Because the raise is against the balance, the weight of
a threshold-0 validator survives: run D's threshold-0 case kept effective
balance 2,048 ETH. The cap and balance are settled before the attesting sets
and the proposer lookahead are computed from the upgraded state (L601,
L604–607); run C's target alone filled the core and the proposer lookahead with
the merged balance.

**5. The core ranking and orbit draw** (`initialize_attesting_sets` L467–503).
Candidates are the active, unslashed validators (`beacon-chain.md` L1396–1403);
the core takes the `CORE_SIZE` best by `get_core_rank` (L1480–1492), highest
effective balance first with a per-epoch hash tiebreak, and the same core
serves F and F+1; the orbit is drawn uniformly without replacement from the
rest (L1770–1786). Merged sources are out (exited at F); a pending target is
out too, because it is not active — which is how run A emptied the candidate
set. The empty attesting set of F−1 (L473–480) is pq-orbit behaviour the draft
carries unchanged.

**6. The PTC of F and F+1** (L583–585). The window is Heze's, cut to its first
`PTC_SIZE_PQ` seats; the draft does not redraw it. Seats held by merge sources
and unregistered validators cannot vote —
[the low-registration finding](../findings/2026-12-11-low-registration-ptc-at-the-upgrade.md) counts
36 of 64 slots losing the majority at full registration with key merges —
while the proposers of the same two epochs are recomputed from the upgraded
state. The introduction states the assumption `PTC_SIZE_PQ <= PTC_SIZE`
(L52–53).

**7. Credential bytes of unregistered validators** (`compute_validators` L325
copies credentials unchanged). An unregistered `0x02` validator keeps stale
bytes 1–2. The immediate release the fork-design record feared does not happen
at this pin: the automatic sweep requires the effective balance to equal the
maximal one (`electra/beacon-chain.md` L699–715), so a stale cap of 64 on a
validator with balance and effective balance 2,048 ETH releases nothing until a
hysteresis step aligns them; the full withdrawal at withdrawability — F plus
16,384 epochs (`configs/minimal.yaml` L152, `configs/mainnet.yaml` L156) —
sweeps the balance anyway. The stale bytes matter only inside that delay
window. Merged sources keep their bytes too, but their balance is zero and they
are withdrawable at F, so nothing turns on them.

**8. Legacy keys and the merged source's leftovers.** A source is not
self-registered, so `compute_validators` gives it a key derived from its BLS
key (L311–312), which no one can sign with, and exits it at F with
withdrawability at F (the merge set both to F; the min at L313 and L317–320
keeps them). Its pending deposits stay on it, remapped to the derived key
(L382–405, note at L201–203), and are swept to the source's address after
withdrawability. Its queued partial withdrawals are carried (L568) but lapse:
eligibility requires `exit_epoch == FAR_FUTURE_EPOCH`
(`electra/beacon-chain.md` L719–731). Pending EL consolidations are carried
as-is (L569); Heze's request rules keep a validator that registered a
consolidation out of that queue (heze L710–714, note at L197–203).

**9. Builders** (`compute_builders` L342–371, called at L573). Builder rows
carry no source or target — there is no builder consolidation in #5987 — and
the finality filter does not touch them (L178–191 reads only
`validator_pq_registrations`), which keeps pq-orbit's choice to leave builders
out of the filter. An unregistered builder gets a derived key and withdrawable
epoch min(existing, F) (L358–359); the pending payments of unregistered
builders are cleared and their quorum-reached payments appended to the
withdrawals (L407–457).

**The direct trace's two findings, at this pin.**

- *A merge can leave the upgrade with no candidates.* Nothing in the merge
  checks that the target is active, and Heze lets pending validators hold
  self-rows. Run A: 63 active validators, all consolidating into one pending
  target; the filter keeps all 64 rows, the merge empties the active set,
  `initialize_attesting_sets` writes an empty core for F and F+1, and the
  upgrade then **fails**: the proposer lookahead (L604–607) reaches
  `compute_proposer_indices` (`gloas/beacon-chain.md` L1281) and
  `compute_balance_weighted_selection` asserts `total > 0`
  (`gloas/beacon-chain.md` L1254). No post state is produced. Reachability is a
  matter of shape, not size: one active validator consolidating into a pending
  target suffices if no other validator holds a surviving self-registration.
  Rated against the accepted baseline, this matches what owners can already do
  by not registering, for active weight; fund destination and withdrawal timing
  add nothing (the finding's Baseline section checks each). It is recorded as
  [a finding](../findings/2026-12-11-merge-pending-target-empty-candidates.md)
  rated as a **proof obligation and a gap in the readiness condition**, not as
  a severity finding: the integrator's ruling on #251 restates the premise as
  active, unslashed candidates at F and F+1, which the weaker fork.md L48–49
  sentence does not imply.
- *An identical late retry by a target drops its whole star.* The target's
  identical resubmission restamps its row (heze L775–783); the filter then
  drops it; the target is unregistered (derived key, exited at F) and every
  source's edge goes stale. Run B: target and five sources all left the
  attesting set — the target with a derived key, the sources exited as
  unregistered with withdrawability at F + 16,384 epochs and their balances
  kept; balances conserved. This amplifies the open owner question about
  identical resubmissions recorded in
  [the unfinalized-registrations finding](../findings/2026-12-11-unfinalized-registrations-at-the-upgrade.md).
  Rated against the accepted baseline, this is the target owner's own action
  and every source consolidated into that target by choice, so it touches no
  owner that did not consent to it; it is recorded as
  [a finding](../findings/2026-12-11-late-resubmission-drops-star.md) rated as
  a **usability concern**, not a consensus risk — already on the owners' list
  as "make an identical re-registration a no-op".

**Test status at the pin.** The draft adapts the Heze side and its new
consolidation-request tests pass, but no test under `test/pq/` was touched:
all 38 fork tests fail (they still build the superseded `PQ_CONSOLIDATION_PREFIX`
rows and registrations without `target_index`), and 5 of 7 transition tests
fail. The fork side of the merge has no test that passes at the pin.

## Recommendations

Each item below is a recommendation, not draft behaviour, with the draft line
it would change. The first two are #230's blocking pair and still apply.

1. **Write credential bytes only when the cap changes, and switch `0x01` to
   `0x02` only on an opt-in** — #230 change 1 (blocking), still applies. The
   draft rewrites every registered validator's credentials: the unconditional
   switch (L222–225) and the unconditional byte write (L226–227). A validator
   whose effective cap does not change still ends with different bytes
   (zero bytes 1–2 become the cap), which the deployed byte-exact contracts in
   [the #5987 record](registration-consolidations-5987.md) read as a different
   validator. Change L218–232 to write bytes 1–2 only when the computed cap
   differs from the stored one, to store 2,048 as zero, and to leave a `0x01`
   validator alone unless its own registration asks for more than 32.
2. **Redraw the PTC of F and F+1 from the upgraded state** — #230 change 2
   (blocking), still applies. Replace the carried window at L583–585 with
   `compute_ptc` on the upgraded state for the two epochs, as proposed in
   [the low-registration finding](../findings/2026-12-11-low-registration-ptc-at-the-upgrade.md); the
   proposers of the same epochs are already recomputed (L604–607).
3. **Follow the target's registration as it stands at F** — #230 change 6,
   still applies. Drop the `pq_data` and `sweep_threshold` equality checks at
   L104–107 and require only a surviving self-row whose key is not derived;
   the source's authorization was checked by Heze when it submitted.
4. **The finality filter is resolved** — #230 change 3. The filter (L521,
   L178–191) and the `slot` field (heze L166–172) landed on `pq-orbit` before
   the drafts. The no-op-resubmission half stays open with the owners (heze
   L775–783 restamps identical resubmissions); [the star
   finding](../findings/2026-12-11-late-resubmission-drops-star.md) gives it a consolidation-sized
   cost.
5. **The raise semantics are changed at this pin** — #230 change 4. The raise
   now floors to the increment and caps at 8,192 (L159–162), and an
   out-of-range threshold falls back to the stored Heze maximum (L153–157)
   instead of overwriting with zero — which is #230's "keeps the stored cap"
   for the Heze pre-state, since Heze's accessor returns 2,048 for `0x02` and
   32 otherwise. What remains of change 4 is byte stability, covered by
   recommendation 1. No further change to L143–163 is recommended.
6. **Clear stale bytes 1–2 of unregistered `0x02` validators** — #230 change 5,
   still applies, bounded. The draft copies credentials unchanged (L325); the
   exposure is the withdrawability-delay window (item 7 above). Clearing bytes
   1–2 in the unregistered branch of `compute_validators` (L310–320) closes it.
7. **Restate the readiness premise, and treat the survivor gate as an owner
   option** — from the direct trace and run A. The draft lacks any check that
   at least one active validator survives the merge, and run A fails the
   transition. Against the accepted baseline this adds no new disruption
   (owners can already remove their own active weight by not registering), so
   the required change is to restate the premise — active, unslashed
   candidates are needed at F and F+1, per the integrator's ruling on #251 —
   and replace the weaker sentence at fork.md L48–49. A gate in
   `upgrade_to_pq` (after L523, before L601) that the candidate set of F is
   non-empty, or rejecting consolidations into targets that are not active at
   F in `get_consolidation_targets` (L93–108), is optional hardening for the
   owners to accept or decline. Recorded as
   [a finding](../findings/2026-12-11-merge-pending-target-empty-candidates.md),
   rated as a proof obligation and readiness gap.
8. **Restore and write the fork-side tests** — #230 change 8, worse than
   "missing": all 38 tests under `test/pq/fork/` and 5 of 7 transition tests
   fail at the pin because they encode the superseded pq-orbit merge design.
   They need porting to the #5987 row format and new cases for the draft's own
   behaviours: the threshold-as-cap raise, the byte rewrite, the pending
   target, and the stale-edge star.

#230's remaining change (7, the case table) is covered by the draft's
mechanics as described in items 1–8 of the Result: target changes and slashed
or exited targets strand their sources via the removals (heze L359, L384) and
the re-check; registrations after finality are dropped by the filter; derived-
key targets by the self-row filter (L251–257); a source's pending partial
withdrawals lapse; pending EL consolidations are carried; cross-address merges
are accepted with no address check (L88–109), which matches the disagreement
#230 resolved in Heze's favour. What the table asked for and the draft still
lacks is the restated readiness premise; whether to also gate the merge on a
surviving active candidate is the owners' option (recommendation 7).

## Open questions

- Whether an identical resubmission should keep its earlier slot is with the
  owners (the unfinalized-registrations finding's open question; the owners'
  list carries it as "make an identical re-registration a no-op"); the star
  finding adds the consolidation cost of the current restamping, rated as a
  usability concern.
- Whether builders should take the finality filter is unchanged from pq-orbit
  and #230's open questions; the draft leaves builders out.
- Whether the fork should accept consolidations into pending targets at all,
  or only restate the readiness premise and leave the merge unguarded, is a
  design choice for the owners; the finding records the failure either way and
  rates it as a proof obligation, not as added disruption.
