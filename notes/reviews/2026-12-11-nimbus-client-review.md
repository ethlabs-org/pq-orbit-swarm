---
kind: review
title: Nimbus can carry pq-orbit without redesigning its state transition, but its shuffling, total and public-key caches assume committees and keys that pq-orbit changes, so a straightforward port goes wrong in many places, most at the upgrade epoch; no spec change is needed
status: accept
authors: casparschwa:orbit-13
model: Anthropic Claude
subject: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2 specs/_features/pq/, read from status-im/nimbus-eth2@a3199a51d0f8c51487099d077dd26bc29b4d65e1 (unstable)
task: #45
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: ethlabs-org/consensus-specs@f66bfa8c918d4c07161b2ca9a254647a3e400092, status-im/nimbus-eth2@a3199a51d0f8c51487099d077dd26bc29b4d65e1, notes/reviews/2026-12-11-lighthouse-client-review.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/analysis/2026-12-11-ptc-at-32.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-11-upgrade-epoch-fork-choice-weights.md, notes/findings/2026-12-11-upgrade-cache-rule-drops-epoch-before.md, notes/findings/2026-12-11-signature-cache-wording.md, notes/findings/2026-12-11-block-attestations-ignore-slashing-signatures.md
updated: 2026-12-11
---

## Verdict

**accept**: nothing in pq-orbit needs to change for Nimbus. Nimbus's state transition already handles
an empty committee, keys its per-epoch data by dependent roots, and keeps PTC votes for two slots
only, so every item below is a client matter. Two of Nimbus's design choices do not survive pq-orbit
and need real work: shufflings that Nimbus recomputes for any epoch from any recent state (§4), and
one public key per validator index, shared by every branch and stripped from stored states (§5).
The rest are shortcuts that are right in Heze and wrong under pq-orbit, mostly at the upgrade epoch.

Of the Lighthouse review's three new traps, two hold in Nimbus and one does not. Nimbus imports every
gossip attestation into fork choice and the pool, so the aggregation-only import is absent (§6). Its
per-state cache is keyed by epoch alone and passes through the upgrade, and its shuffling cache is
keyed at the end of F−2 (§1). A spec-style redefinition of `get_active_validator_indices` would shrink
its proposer set, because proposers and committees read the same accessor (§1). New here, against
client-traps-at-the-fork, two-totals-at-the-fork and the Lighthouse review: PTC duties that Nimbus
recomputes from the shuffling (§7), a second hard-coded 2,048 ETH cap in effective-balance updates
(§3), a core-entry budget read from a total cached before those updates (§2), block packing that
trusts gossip signatures by dependent root (§5), and peer scoring sized by the registry length (§6).

I found no new spec problem, so this review adds no finding record. Two open findings apply to Nimbus:
[the cache rule that no longer covers F−1](../findings/2026-12-11-upgrade-cache-rule-drops-epoch-before.md),
since Nimbus keeps Heze's F−1 committees in two ways (§1), and
[the signature-cache wording](../findings/2026-12-11-signature-cache-wording.md), which a Nimbus port
of block packing would meet (§5). The open proposal in trap 14 of client-traps (cut stored payload
vote lists to `PTC_SIZE_PQ` at the upgrade) would remove one Nimbus trap (§7).

## Checked

**Pins.** The spec at `pq-orbit`
[`7122a2a9d`](https://github.com/ethlabs-org/consensus-specs/tree/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq).
Nimbus `unstable` at
[`a3199a51d0`](https://github.com/status-im/nimbus-eth2/tree/a3199a51d0f8c51487099d077dd26bc29b4d65e1)
("Heze datacolumn assembly", 2026-12-11). `unstable` is Nimbus's development branch (the repository's
default branch, `stable`, follows releases). I chose its head because it holds the Gloas work (proto
array with payload votes, `fork_choice_epbs.nim`, the PTC window, fast confirmation) and the newest
Heze work: EIP-8483 payload envelopes, the PQ registration engine API and Heze gossip, all merged on
2026-12-10 and 2026-12-11. It is 14 commits after `v26.12.0`
([`51b25eb399`](https://github.com/status-im/nimbus-eth2/tree/51b25eb399f41c94937527c93669affba5664332)),
the pin of client-traps and two-totals. Those commits leave `state_transition_epoch.nim`,
`validator.nim`, `fork_choice/` and `block_clearance.nim` unchanged, so the Nimbus lines those records
cite there still hold. They move the Heze `process_block` in `state_transition_block.nim` (its total
is now read at L2008) and add committee public-key sums to the shuffling cache (#9420), which §1 covers.

**Method.** Reading only. I did not build or run Nimbus. Every claim cites a line of Nimbus at
`a3199a51d0` and of the spec at `7122a2a9d`. Sizes are arithmetic on the spec's constants and
Nimbus's types (`ValidatorIndex` is a `uint32` in Nimbus,
[base.nim L172](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/base.nim#L172)), not measurements. Line-count estimates are rough
and by reading. A separate Claude Opus subagent that did not write this record checked every citation
against both pins; that is a same-family check, not a cross-family review.

**Not repeated here.** The trap table and per-client results are in
[client-traps-at-the-fork](../analysis/2026-12-10-client-traps-at-the-fork.md); the three stake totals
and the Nimbus three-quantity port (+147/−21 lines, run on a Heze state) are in
[two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md); the PTC at 32 is in
[ptc-at-32](../analysis/2026-12-11-ptc-at-32.md). Where those records name Nimbus's pattern, this
review confirms it at the new pin and adds what they did not cover.

Throughout, F is the upgrade epoch. "NB" links point at Nimbus `a3199a51d0`, "spec" links at
`7122a2a9d`.

### Summary

| § | Item | Nimbus site | What a straightforward port breaks | Rough size | Spec change removes it? |
| --- | --- | --- | --- | --- | --- |
| 1 | Caches keyed by epoch or seed | `StateCache`, `ShufflingRef` cache, `EpochRef`, block-import pre-heat, `get_beacon_proposer_indices` | Heze committees for F−1, F and F+1 after the upgrade; F−1 attestations accepted in F's blocks; proposers drawn from the attesting set | about 120 lines in 8 files, mostly the dependent slot of F | no |
| 2 | Cached totals | `get_total_active_balance`, `EpochInfo` balances, `EpochRef` total, fork-choice balances | base reward on T; slashings and flag denominator on S; core-entry budget from a pre-update total; justification and fork choice on all stake; F−1 Heze votes paid at the end of F | two-totals' +147/−21, plus about 80 lines for core totals and the F tick | no |
| 3 | MaxEB 8,192 | `get_max_effective_balance`, `get_effective_balance_update`, `compute_balance_weighted_selection` | 8,192 ETH validators cut to 2,048 at the first epoch end; proposers and PTC drawn at 2,048 | about 15 lines; no table to resize | no |
| 4 | Three epochs of sets | `computeShufflingRef`, `get_shuffled_active_validator_indices`, committees API | shufflings recomputed from a state that cannot hold them; committees served for any epoch | about 60 lines; caches shrink to 32 KiB a shuffling | no |
| 5 | Raw XMSS signatures | one `Validator` type, the immutable key table, stored states without keys, signature batching, attestation pool | keys checked against one global index→key table; signatures in committee order; 8-attestation cap; packed signatures not re-checked | large: types, key storage, verification, pool | no |
| 6 | One subnet, no aggregation | gossip import, `ATTESTATION_SUBNET_COUNT`, topic scoring | (import is fine) `Attnets` shrinks if the one constant is set to 1; mesh-delivery penalty on every peer | about 80 lines plus removing aggregation | no |
| 7 | PTC at 32 | `PTC_SIZE` preset, `PtcVoteTally`, `EpochRef.ptc`, `registerPTCDuties` | one size for F−1 and F; no vote margin; PTC duties of F and F+1 recomputed wrongly | about 60 lines | partly: trap 14's proposed cut |

### The Lighthouse review's three traps, in Nimbus

- **Aggregation-only gossip import: absent.** `processAttestation` hands every validated
  `SingleAttestation` to `addAttestation`
  ([NB eth2_processor.nim L540–569](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/gossip_processing/eth2_processor.nim#L540-L569)), which
  stores it for block production and adds its vote to fork choice
  ([NB attestation_pool.nim L480–535](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/attestation_pool.nim#L480-L535)),
  whatever the node's duties. A port keeps this path.
- **An epoch cache keyed across the upgrade: present, in two forms.** `StateCache` keys shufflings,
  totals and proposers by epoch or slot alone
  ([NB base.nim L431–440](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/base.nim#L431-L440)) and is passed into the upgrade
  ([NB state_transition.nim L199](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition.nim#L184-L203)). The shared `ShufflingRef`
  cache is keyed by the root at the end of E−2 for epoch E, which the upgrade does not change. §1
  gives the details. `EpochRef` itself is keyed by the last block before its epoch
  ([NB blockchain_dag.nim L619–631](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L619-L631)),
  which is right for F, but it borrows its shuffling from the `ShufflingRef` cache.
- **Proposers drawn from the attesting set: present.** From Gloas, `get_beacon_proposer_indices`
  iterates `get_active_validator_indices` and drops slashed validators
  ([NB validator.nim L565–583](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/validator.nim#L565-L583)), which matches the spec's
  candidates (active and unslashed,
  [spec beacon-chain.md L1393–1401](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1393-L1401);
  proposers from candidates, [L1445–1452](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1445-L1452)). Committees read the same
  accessor ([NB validator.nim L128–145](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/validator.nim#L128-L145);
  [NB helpers.nim L107–119](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/helpers.nim#L107-L119)). Redefining it as the attesting set,
  as the spec does ([spec L1357–1363](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1357-L1363)), would give the right
  committees and draw proposers from 8,192 validators only, a split at the first lookahead. In Nimbus
  the attesting set belongs in the shuffling's input, and the accessor keeps its meaning. Nimbus has
  8 call sites of the accessor and 23 inline `is_active_validator` calls (by `rg` at the pin,
  definitions and comments excluded); §2 lists the inline ones that a port must change.

## Issues

### 1. Caches keyed by epoch or seed

Nimbus keys nothing by seed alone, so trap 2 of client-traps (seed-keyed caches) does not apply.
Trap 1 stands at this pin: block import pre-heats the shuffling of the block's next epoch from the
block's post-state
([NB block_clearance.nim L134–139](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/block_clearance.nim#L134-L139)). For
the first block of F−1 that is F's shuffling, computed from a Heze state and stored under F and the
root at the end of F−2; later F−1 blocks skip the insert because the key exists. Specific to Nimbus:

- **The dependent slot of F has no fork rule, and it is a function of the epoch alone.**
  `attester_dependent_slot` returns the end of E−2 and takes no configuration
  ([NB beacon_time.nim L334–335](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/beacon_time.nim#L334-L335)). `ShufflingRef.init`
  ([NB blockchain_dag.nim L690–701](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L690-L701)),
  `findShufflingRef` ([L650–672](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L650-L672)),
  `computeShufflingRef` ([L1916–1931](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L1916-L1931)),
  the state's `dependent_root` and `attester_dependent_root`
  ([NB beaconstate.nim L3252–3267, L3281–3282](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/beaconstate.nim#L3252-L3282)), fast
  confirmation's shuffling key
  ([NB fast_confirmation.nim L61–84](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fast_confirmation.nim#L61-L84)), block
  packing's compatibility check
  ([NB attestation_pool.nim L703–721](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/attestation_pool.nim#L703-L721))
  and the head event's dependent root
  ([NB blockchain_dag.nim L2892–2896](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L2892-L2896))
  all follow it: 34 references in 11 files (by `rg`). The spec computes the sets of F and F+1 in the
  upgrade from the state at F's first slot
  ([spec fork.md L43–46, L466–483](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L43-L46)), so F's committees depend on the last block
  of F−1. A port gives the function the fork epoch, with the end of F−1 for F; the proposer side
  already uses the end of E−1 ([NB beacon_time.nim L331–332](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/beacon_time.nim#L331-L332)).
  Without it, two F−1 tips that share an F−2 ancestor share F's key with different attesting sets.
- **The per-state cache carries Heze's F−1 and F+1 committees through the upgrade.** At each epoch
  transition `advance_slot` clears only the new epoch's entries
  ([NB state_transition.nim L152–157, L172–177](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition.nim#L152-L177)), and
  `maybeUpgradeState` passes the same cache into the upgrade
  ([L184–203](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition.nim#L184-L203)); `StateCache.clear` does not reset the
  shared `shufflings` table either ([NB base.nim L1067–1072](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/base.nim#L1067-L1072)).
  So after the upgrade the cache still holds Heze's shuffled indices for F−1 (filled by F−1's blocks)
  and for F+1 (filled at the end of F−1 by `process_ptc_window`, which calls `compute_ptc` and
  `get_beacon_committee` with the cache:
  [NB state_transition_epoch.nim L1415–1435](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L1415-L1435),
  [NB beaconstate.nim L2424–2444](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/beaconstate.nim#L2424-L2444),
  [NB validator.nim L256–268](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/validator.nim#L256-L268)). A fresh cache is no better:
  `loadStateCache` fills the epoch and the one before from `findShufflingRef`
  ([NB blockchain_dag.nim L760–795](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L760-L795)), which
  returns Heze's F−1 shuffling, keyed at the end of F−3. Either way an F block's F−1 attestations meet
  a Heze committee and pass, while the spec's F−1 set is empty
  ([spec fork.md L471–479](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L471-L479)) and `assert len(committee_attesters) > 0` fails
  ([spec beacon-chain.md L2594](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2585-L2595)). Nimbus's own proposer packs them
  too (§5), so it would build blocks its ported peers reject. The spec's cache rule names only F and
  F+1 ([spec validator.md L207–210](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L207-L210)); Nimbus is the second client, after
  Prysm, that the [open finding on that rule](../findings/2026-12-11-upgrade-cache-rule-drops-epoch-before.md)
  describes. Unlike Lighthouse, Nimbus handles an
  empty set without an error: `shuffle_list` returns early
  ([NB validator.nim L29–32](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/validator.nim#L29-L32)) and the committee slice is empty
  ([L196–207](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/validator.nim#L196-L207)). The fix is to read committees of a PQ state from
  `attesting_sets` and drop the cache at the upgrade.
- **The `EpochRef` of F takes Heze's shuffling.** `EpochRef.init` looks its shuffling up with
  `findShufflingRef` before computing one
  ([NB blockchain_dag.nim L703–716](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L703-L716)). Built
  from the upgraded state, the `EpochRef` of F asks for F under the root at the end of F−2 and gets the
  pre-heated Heze shuffling. Gossip, duties and fork choice read this `EpochRef`. Its proposers
  ([L733–735](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L733-L735)) and PTC
  ([L737–743](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L737-L743)) are right, because they read
  the upgraded state's lookahead and PTC window; its total is §2.
- **Committee public-key sums share the key.** New since client-traps' pin, `StateCache.shufflings`
  holds `ShufflingRef`s with per-committee key sums for batch verification, used only when the
  `ShufflingRef`'s dependent root matches the state's
  ([NB signatures_batch.nim L230–249](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/signatures_batch.nim#L230-L249);
  [NB base.nim L403–414, L431–437](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/base.nim#L403-L414)). At F the check passes for
  the Heze shuffling. XMSS has no key aggregation, so this path goes at F; a port that keeps the table
  for committees keeps the key.
- **Fast confirmation keeps three epochs of duties under the same key**
  ([NB fast_confirmation.nim L28–37, L61–84](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fast_confirmation.nim#L28-L37)). The
  spec at this SHA says not to fast-confirm a block across the upgrade until the justified checkpoint
  reaches F ([spec fork-choice.md L628–631](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L625-L633)). Nimbus has no such gate;
  a port adds one.
- **Duties.** The REST duties endpoint and `registerPTCDuties` read `getShufflingRef` for the head
  ([NB rest_validator_api.nim L76](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/rpc/rest_validator_api.nim#L76);
  [NB beacon_validators.nim L1656](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/validators/beacon_validators.nim#L1656)), so during F−1 they
  serve F from the pre-heated Heze shuffling, and the head event's dependent root for F does not change
  when F−1's last block does (trap 11 of client-traps). PTC duties have a second problem (§7).

Spec change: none removes these. An earlier decision point for F's committees would need F's sets to
depend only on F−2, which the registrations of F−1 rule out. The attester seed domain on the trial
branch in client-traps would not help, since Nimbus keys by root, not seed.

Size: about 120 lines in 8 files, most of them threading the fork epoch into the dependent slot.

### 2. Cached totals

[two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md) lists Nimbus's readers and
ran a three-quantity port. At this pin they hold: the block's base reward reads `get_total_active_balance`
([NB state_transition_block.nim L2007–2010](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_block.nim#L2007-L2010), the
Heze `process_block`); the epoch's base reward reads the record scan
([NB state_transition_epoch.nim L818–821](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L818-L821)), as do the
flag-reward denominator ([L673–675](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L673-L675)) and slashings
([L1674](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L1674)); the builder quorum
([L1383–1389](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L1383-L1389)) and the churns
([NB beaconstate.nim L330–374](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/beaconstate.nim#L330-L374)) read `get_total_active_balance`.
Added here:

- **The total is the sum of the shuffling.** `get_total_active_balance` sums
  `get_shuffled_active_validator_indices` and caches the result by epoch
  ([NB beaconstate.nim L1115–1128](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/beaconstate.nim#L1115-L1128)). The natural port of §1,
  the attesting set as the shuffling's input, moves every reader of this function to the attesting
  set's stake T at once. That is right for churn and quorum, and wrong for the block's base reward,
  which the spec takes from all active stake S
  ([spec beacon-chain.md L1680–1686, L1409–1422](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1680-L1686)). The `EpochRef`
  stores the same total ([NB blockchain_dag.nim L715–716](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L715-L716))
  and `loadStateCache` copies it into fresh caches
  ([L784–790](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L784-L790)), so a port needs a separate S
  for the block's base reward, and `EpochRef` either keeps both or none. Slashings read the record
  scan, not this function, so they need their own move to T, as two-totals' Nimbus port did.
- **The core-entry budget would read a total cached before effective-balance updates.** E's total
  is cached by epoch before epoch processing changes any effective balance: by E's blocks
  ([NB state_transition_block.nim L2008](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_block.nim#L2007-L2010)), by
  `loadStateCache`, or at the latest by the first churn or quorum read in `process_epoch`
  ([NB state_transition_epoch.nim L1673–1679](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L1673-L1679)).
  `process_effective_balance_updates` then changes effective balances without touching the cache
  ([L1680](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L1680),
  [L1022–1034](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L1022-L1034)). The spec runs
  `process_attesting_set_update` after the updates
  ([spec L1985, L1994](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1976-L1997)), and its budget is
  `get_consolidation_churn_limit // 2` on the updated balances
  ([spec L1462–1466](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1462-L1466)). Placed between Nimbus's lookahead and PTC
  window ([L1686–1687](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L1686-L1687)), a port reads the stale
  total, and the budget differs whenever an effective balance in E's set changed. This is trap 7 of
  client-traps, found there in Lighthouse and Prysm; Nimbus has it too. The fix is one line: drop
  E's total from the cache after the updates.
- **Justification and fork choice count all stake.** One pass sums every active validator's balance,
  previous-epoch flags and current target votes
  ([NB state_transition_epoch.nim L175–226](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L175-L226)), and both
  `process_justification_and_finalization`
  ([L418–439](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L418-L439)) and `compute_unrealized_finality`
  ([L441–459](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L441-L459)) weigh those. The spec weighs the
  core's target votes against the current core's stake
  ([spec L2008–2028](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2008-L2028)). Fork choice gives every active validator its
  balance ([NB blockchain_dag.nim L130–143](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L130-L143)),
  and the proposer boost and reorg threshold come from their sum
  ([L123–128](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L123-L128);
  [NB proto_array.nim L196–204](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/proto_array.nim#L196-L204);
  [NB fork_choice_epbs.nim L130–157](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fork_choice_epbs.nim#L130-L157)). The spec
  counts the core only
  ([spec fork-choice.md L537–543, L550–570, L580–590, L596–620](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L537-L620)). In
  Nimbus the fork-choice half is local: zero every balance outside the checkpoint state's core in
  `get_fork_choice_balances`, and the weights, the boost denominator and `is_head_weak`'s equivocation
  sum (which adds `balances[val]` for every equivocating committee member,
  [NB fork_choice_epbs.nim L146–155](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fork_choice_epbs.nim#L146-L155)) all follow,
  matching the spec's `index in voters` ([spec L616](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L616)). The duty bits that
  fast confirmation stores in the same words
  ([NB fast_confirmation.nim L68–84](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fast_confirmation.nim#L68-L84)) keep working,
  with orbit members at zero weight. The justification half needs core totals beside
  `ParticipatingBalances` ([NB base.nim L424–427](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/base.nim#L424-L427)).
- **The end of F pays and counts F−1's Heze votes through inline predicates, even with every cache
  right.** The upgrade carries both participation lists
  ([spec fork.md L524–525](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L524-L525)) and writes an empty set for F−1, so at the end of
  F no validator is paid for F−1 and no F−1 target vote counts (slashed validators stay eligible for
  penalties)
  ([spec beacon-chain.md L1371–1382](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1371-L1382);
  [Altair `get_unslashed_participating_indices`](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/altair/beacon-chain.md#L397-L414)). Nimbus decides
  these with `is_active_validator(…, previous_epoch)` written inline, in three places: the balances
  ([NB state_transition_epoch.nim L200–208](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L200-L208)),
  eligibility ([L162–164](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L162-L164), used at
  [L1491](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L1491)) and the flag deltas
  ([L696–698](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L696-L698)). Unported, Nimbus pays F−1's Heze
  participants at the end of F and counts their target votes for F−1, which can justify F−1 where the
  spec does not. Client-traps (trap 5) names Nimbus only through `loadStateCache`; the state transition
  has it as well. The port replaces three predicates with membership in the previous epoch's set.
- **At F's first tick fork choice keeps Heze's balances.** Nimbus recomputes justified balances only
  when the justified checkpoint changes
  ([NB fork_choice.nim L168–198, L201–207](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fork_choice.nim#L168-L207); unrealized at
  [L258–275](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fork_choice.nim#L258-L275)), from that checkpoint's `EpochRef`
  ([NB fork_choice_types.nim L217–226](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fork_choice_types.nim#L217-L226)). The spec
  replaces every pre-upgrade state at F's first tick and upgrades a checkpoint state in its own epoch
  ([spec fork-choice.md L68–70, L329–365](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L329-L365)), so during F, while the
  justified checkpoint is still before F, votes are weighed by the core of the checkpoint state
  upgraded off schedule. Nimbus can run an upgrade only at the fork epoch
  ([NB state_transition.nim L184–203](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition.nim#L184-L203)), and the checkpoint's
  `EpochRef` already caches Heze balances
  ([NB blockchain_dag.nim L755–756](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L755-L756)). A port
  needs a path that runs `upgrade_to_pq` on a copy at the checkpoint's epoch, and a rebuild of the
  justified balances at F's tick. Whether pre-F votes should be weighed this way is the open question
  in [upgrade-epoch-fork-choice-weights](../analysis/2026-12-11-upgrade-epoch-fork-choice-weights.md);
  this is Nimbus's form of trap 13 of client-traps.

Spec change: none needed. Two-totals' proposed note and rename would help here too.

Size: two-totals' Nimbus port (+147/−21), plus about 80 lines for core totals, the cache drop and the
F tick.

### 3. Tables sized by maximum effective balance

Nimbus has no table indexed by effective balance: base rewards are computed per validator from
increments ([NB beaconstate.nim L1142–1150](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/beaconstate.nim#L1142-L1150)), so the overflow
that two-totals found in Lighthouse's base-reward table has no Nimbus counterpart. What it has are
hard-coded caps, in three places:

- **`get_max_effective_balance` returns 2,048 ETH for every 0x02 validator**
  ([NB beaconstate.nim L62–68](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/beaconstate.nim#L62-L68)); the spec reads bytes 1–2 of the
  credentials ([spec beacon-chain.md L1228–1241](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1228-L1241)). Found in
  client-traps (trap 6) and confirmed here.
- **Effective-balance updates carry a second copy of the cap.** `get_effective_balance_update` picks
  `MAX_EFFECTIVE_BALANCE_ELECTRA` for compounding credentials itself
  ([NB beaconstate.nim L1664–1679](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/beaconstate.nim#L1664-L1679)) and is what
  `process_effective_balance_updates` calls
  ([NB state_transition_epoch.nim L1022–1034](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L1022-L1034)); the
  spec's update reads `get_max_effective_balance`
  ([Electra beacon-chain.md L1261–1277](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/electra/beacon-chain.md#L1261-L1277)). A port that fixes
  only the accessor still cuts a validator above 2,048 ETH back to 2,048 at the first epoch end where
  its balance leaves the hysteresis band (1.25 ETH up or 0.25 ETH down,
  [NB beaconstate.nim L1652–1660](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/beaconstate.nim#L1652-L1660)), which a few days of rewards
  bring about for an 8,192 ETH validator. The first ones are the consolidation targets the upgrade
  itself raises above 2,048 ETH ([spec fork.md L144–155](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L144-L155)). This is the trap
  client-traps found in Teku and Prysm; in Nimbus it hides behind an accessor that looks ported.
- **The balance-weighted selection** uses `MAX_EFFECTIVE_BALANCE_ELECTRA` as its threshold
  ([NB validator.nim L500](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/validator.nim#L466-L505)), for proposers and for the PTC; the
  spec uses `MAX_EFFECTIVE_BALANCE_PQ`
  ([spec L1086](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1057-L1090)). Confirmed from client-traps.

Two Nimbus structures depend on the cap and fit 8,192 ETH. Fork-choice balances pack a slashed bit
and fast-confirmation duty bits above the effective balance in one 64-bit word, with the slashed bit at
2^45 Gwei, about 35,184 ETH, and a static assertion that the caps stay below it
([NB blockchain_dag.nim L100–108](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L100-L108)); 8,192 ETH
needs 43 bits, so it fits, and the assertion should name `MAX_EFFECTIVE_BALANCE_PQ`. The selection's
product, 8,192·10^9 × 65,535 ≈ 5.4·10^17, fits in `uint64`.

Size: about 15 lines. Spec change: none; the existing 8,192 ETH tests
(`test_transition_merged_target_above_electra_cap_attests`, `test_stored_cap_below_effective_balance`,
named in client-traps) would catch all three.

### 4. Three epochs of attesting sets

The spec keeps the sets of E−1, E and E+1 in the state and asserts on any other epoch
([spec beacon-chain.md L356–362, L1340–1345](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1340-L1345)). Storage is small:
three sets of up to 8,192 indices are 196,608 bytes as SSZ `uint64`s, and `ATTESTING_SET_LIMIT` allows
twice that ([spec L478–482](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L478-L482)). What breaks in Nimbus is reach:

- **Nimbus recomputes any epoch's shuffling from any recent state.** `computeShufflingRef` takes
  whichever in-memory state (head, `EpochRef` state or clearance state) shares history with the block
  back to four epochs before the requested one, rebuilds the RANDAO mix from blocks, and recomputes the
  active set of that epoch from the registry
  ([NB blockchain_dag.nim L1906–1944](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L1906-L1944);
  used by `getShufflingRef`, [L1946–1966](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L1946-L1966)).
  The comment at L1910–1911 states the assumption: a recent state has the same
  `get_active_validator_indices` for the epoch. pq-orbit breaks it. The core of E comes from E−1's
  core and the entry budget carried in `core_entry_balance`
  ([spec L1843–1865](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1843-L1865)), so no other state's registry can rebuild it,
  and a state outside E−1 … E+1 does not hold it. A port must take E's set from
  `attesting_sets` of a state that holds E and descends from E's dependent block, or fall back to the
  `EpochRef` path, which replays to the epoch.
- **No accessor refuses an epoch.** `get_shuffled_active_validator_indices` serves any epoch
  ([NB validator.nim L128–156](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/validator.nim#L128-L156)), and the committees endpoint accepts
  epochs up to one past the state's and back to `EPOCHS_PER_HISTORICAL_VECTOR` before it
  ([NB rest_beacon_api.nim L709–718](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/rpc/rest_beacon_api.nim#L709-L718)). Under pq-orbit both must
  return an error outside E−1 … E+1 rather than a committee computed from the registry.
- **The shuffle input must be the merged, sorted set.** The spec shuffles `sorted(core + orbit)`
  ([spec L1357–1363](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1357-L1363)). Nimbus's input today is the registry in index
  order ([NB helpers.nim L107–119](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/helpers.nim#L107-L119)), sorted for free. A port that reads
  `attesting_sets` and appends the orbit to the core, each sorted on its own
  ([spec L947–955](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L947-L955)), shuffles a different list and gets different
  committees in every epoch.
- During epoch processing of E, `process_attesting_set_update` overwrites E−1's slot with E+2 while the
  state is still in E ([spec L2087–2096](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2087-L2096)). Nimbus runs only the PTC
  window after it ([NB state_transition_epoch.nim L1686–1687](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/state_transition_epoch.nim#L1686-L1687)),
  which reads E+2, so this is safe at this pin.

Memory shrinks: a `ShufflingRef` holds one 4-byte index per active validator
([NB base.nim L403–414](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/base.nim#L403-L414)), about 4 MB for a million validators,
and at most 32 KiB under pq-orbit (8,192 × 4 bytes).

Size: about 60 lines. Spec change: none.

### 5. Raw leanXMSS signatures in attestations and blocks

- **One `Validator` type for every fork, with BLS types underneath.** Nimbus has a single `Validator`
  for all forks, holding an interned 48-byte key
  ([NB base.nim L312–313](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/base.nim#L312-L313);
  [NB crypto.nim L44–45, L50–58](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/crypto.nim#L44-L58)); signatures are 96-byte
  `ValidatorSig`, loaded into BLST types
  ([NB crypto.nim L65–68, L81](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/crypto.nim#L65-L84)), in `SingleAttestation` and `Attestation`
  alike ([NB electra.nim L117–121, L429–433](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/electra.nim#L117-L121)), and
  `compute_signing_root` returns 32 bytes
  ([NB helpers.nim L187–193](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/helpers.nim#L187-L193)). PQ needs a 36-byte key and a VRF root
  in `Validator` ([spec beacon-chain.md L807–818](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L807-L818)), 1,894-byte
  signatures ([L400](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L400)), concatenated in attestations (Since [`f66bfa8c9`](https://github.com/ethlabs-org/consensus-specs/commit/f66bfa8c918d4c07161b2ca9a254647a3e400092), `XMSSSignatures` is a `ProgressiveList[XMSSSignature]`, one signature per attester in validator-index order, not a byte list; the wire bytes are the same and the hash tree root changes.)
  ([L251–256, L557–564](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L557-L564)), a 36-byte signing root
  ([L1022–1034](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1022-L1034)), and a RANDAO reveal that is a VRF proof checked
  against the VRF root ([L1260–1278, L2253–2266](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2253-L2266)), where Nimbus
  checks the reveal as an epoch signature
  ([NB signatures_batch.nim L469–478](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/signatures_batch.nim#L469-L478)). `Validator` has to
  become fork-dependent.
- **Keys come from one index→key table that every branch shares.** `validatorKey` reads the database's
  append-only table and says so: it "may return pubkeys for indicies that are not (yet) part of the head
  state"
  ([NB blockchain_dag.nim L188–194](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/blockchain_dag.nim#L188-L194)). Gossip
  checks single attestations against it
  ([NB gossip_validation.nim L1121–1140](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/gossip_processing/gossip_validation.nim#L1121-L1140)), and
  block import collects every signature set from it, proposer and attestations included
  ([NB signatures_batch.nim L418–566](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/signatures_batch.nim#L418-L566)). The spec checks
  against the key in the state ([spec p2p-interface.md L857](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L855-L861);
  [spec beacon-chain.md L1325](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1305-L1328)). At F every validator's key changes,
  to its registered key or to a key derived from its BLS key
  ([spec fork.md L270–313](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L270-L313)), and which validators registered depends on the
  branch's unfinalized Heze blocks, which client-traps (trap 10) and keys-and-registration accept.
  A port needs the key from the state for every index until F is finalized, or a table with a fork and
  a branch dimension.
- **Stored states carry no keys.** Nimbus stores states without the key field
  ([NB base.nim L469–476](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/base.nim#L469-L476);
  [NB beacon_chain_db.nim L1067–1077](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/beacon_chain_db.nim#L1067-L1077)) and refills keys from
  the append-only table, and only for indices the output buffer did not already hold
  ([L1313–1348](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/beacon_chain_db.nim#L1313-L1348)). The table only appends
  ([L1013–1026](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/beacon_chain_db.nim#L1013-L1026)), and its loader asserts a valid BLS key
  ([NB base.nim L578–582](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/base.nim#L578-L582); trap 10, confirmed). A PQ state
  must store its keys and VRF roots, 72 bytes a validator (about 72 MB a stored state at a million
  validators, and random bytes do not compress), or Nimbus needs a PQ key table that is shared only
  once F is final, with per-branch keys before that. This is the largest item in the port.
- **Signature order.** The pool keeps single votes by position in their committee and drops the
  attester index ([NB attestation_pool.nim L46–63, L401–420](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/attestation_pool.nim#L46-L63)),
  aggregates them ([L328–372](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/attestation_pool.nim#L328-L372)), and
  merges committees in committee-index order
  ([NB validator.nim L827–880](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/validator.nim#L827-L880)). Replacing aggregation with
  concatenation gives committee and bit order. The spec orders signatures by validator index across
  committees ([spec validator.md L371](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L353-L380);
  [spec beacon-chain.md L1305–1328](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1305-L1328)), the trap the Lighthouse review
  found in Lighthouse's op pool. A port stores each signature with its attester index.
- **Packing trusts gossip signatures by dependent root.** Block production keeps a candidate whose
  dependent root matches the block's state and checks it with signatures skipped: "As we don't
  re-check signatures, this needs to be done separately"
  ([NB attestation_pool.nim L756–772](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/attestation_pool.nim#L756-L772)).
  Under pq-orbit an equal dependent root does not mean equal committees at F (§1), nor equal keys
  around F (above), so Nimbus could pack a signature its peers reject. The spec has the proposer
  re-check every signature in the block's pre-state
  ([spec validator.md L298–318](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L298-L318)) and lets a node skip a check it already
  made ([L293–295](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L291-L295)). A verification cache keyed by key and signing root
  alone, as that sentence now reads, would accept invalid bytes, the
  [open finding on its wording](../findings/2026-12-11-signature-cache-wording.md); a Nimbus cache must
  include the signature bytes. With the attester index kept and such a cache, the re-check is cheap.
- **Block limits.** The pool caps a block at `MAX_ATTESTATIONS_ELECTRA`, 8
  ([NB attestation_pool.nim L808–813, L864](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/attestation_pool.nim#L805-L866)),
  where PQ allows 16 attestations and 1,024 signatures shared with attester slashings
  ([spec beacon-chain.md L501–502, L2519](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2513-L2523);
  [spec validator.md L399–408](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L399-L408)). The spec's own packing helper ignores
  the slashings' share, the gap filed after the Lighthouse review
  ([finding](../findings/2026-12-11-block-attestations-ignore-slashing-signatures.md)).
- **Rough sizes.** A full block carries 1,024 × 1,894 B ≈ 1.94 MB of signatures. The one topic carries
  about 256 single attestations a slot (8,192 ÷ 32), about 485 KB of signatures. At the 26–43 µs a
  verification that client-traps reports, gossip costs about 10 ms a slot and a full block 27–44 ms;
  client-traps measured 27–59 ms a block at older signature sizes. Nimbus's batch verifier
  ([NB gossip_validation.nim L1131–1132](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/gossip_processing/gossip_validation.nim#L1129-L1140))
  exists to batch BLS pairings; for XMSS it becomes a queue of independent checks.

Spec change: none. Index order is the better rule: bit order would make every verifier permute.

### 6. One attestation subnet, no aggregation

- **Import is fine.** As above, every validated single attestation reaches fork choice and the block
  pool, with or without duties
  ([NB eth2_processor.nim L540–569](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/gossip_processing/eth2_processor.nim#L540-L569);
  [NB attestation_pool.nim L246–257, L480–535](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/attestation_pool.nim#L480-L535)).
  The Lighthouse trap does not apply.
- **Subscriptions follow.** Every node's long-lived subnets come from `compute_subscribed_subnets`
  ([NB action_tracker.nim L172–183](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/validators/action_tracker.nim#L172-L183);
  [NB validator.nim L781–812](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/validator.nim#L781-L812)), which with one subnet always returns
  subnet 0, as the spec requires ([spec p2p-interface.md L766–767](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L766-L767)).
  Aggregator subscriptions ([NB action_tracker.nim L90–108, L156–164](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/validators/action_tracker.nim#L90-L108))
  go.
- **One constant has two meanings.** `ATTESTATION_SUBNET_COUNT` is a compile-time 64 with a static
  check on the prefix bits ([NB constants.nim L25–32](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/constants.nim#L25-L32)). It
  sets the subnet arithmetic ([NB network.nim L122–135](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/network.nim#L122-L135);
  [NB validator.nim L801](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/validator.nim#L781-L801)) and also the `Attnets` bitfield and the
  `SubnetId` range ([NB base.nim L500, L637](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/base.nim#L500)). The spec uses 1 for
  the arithmetic ([spec p2p-interface.md L61–62](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L55-L65);
  [spec validator.md L649](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L637-L650)) and keeps `Attnets` at 64 bits with bit 0 set
  ([spec p2p-interface.md L174–175](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L174-L175)). Setting the constant to 1
  shrinks `Attnets`, so Nimbus's metadata and ENR field would no longer decode as its peers'. A port
  adds a fork-dependent subnet count and leaves the bitfield alone.
- **Peer scoring expects the registry's message rate.** The attestation topic's expected rate is
  `validatorsCount / ATTESTATION_SUBNET_COUNT / SLOTS_PER_EPOCH`
  ([NB topic_params.nim L283–313](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/networking/topic_params.nim#L283-L313)), with `validatorsCount`
  the head state's registry length, exited validators included
  ([NB nimbus_beacon_node.nim L1017, L1035](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/nimbus_beacon_node.nim#L1011-L1035)). On one topic
  with a registry of a million entries that is 31,250 messages a slot against at most 256 delivered,
  and the mesh-delivery threshold scales with the expected rate
  ([L211–216](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/networking/topic_params.nim#L211-L216)), so every mesh peer would fall below it.
  This is the failure the networking record warned of, and it is worse than Lighthouse's case, which
  counts the committee cache. The port uses the attesting set's size.
- **Gossip validation reads committees from the target's shuffling and keys from the global table**
  ([NB gossip_validation.nim L1124, L1149–1157](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/gossip_processing/gossip_validation.nim#L1149-L1157)),
  where the spec reads the head state processed to the target epoch
  ([spec p2p-interface.md L826–836](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L826-L836)). With §1 and §5 fixed the two
  agree whenever the branches agree on the target epoch's set. Nimbus lacks the spec's IGNORE for a
  target two epochs before the head state's, which only clock disparity at an epoch start admits; it
  would validate such votes from a cached shuffling instead. That changes propagation, not consensus.
- **Aggregation goes at F** ([spec p2p-interface.md L47–53](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L47-L53);
  [spec validator.md L652–657](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L652-L657)): `processSignedAggregateAndProof`
  ([NB eth2_processor.nim L580–587](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/gossip_processing/eth2_processor.nim#L580-L587)),
  `validateAggregate`
  ([NB gossip_validation.nim L1206](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/gossip_processing/gossip_validation.nim#L1206)), the aggregate
  topic ([NB nimbus_beacon_node.nim L1115–1116](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/nimbus_beacon_node.nim#L1115-L1116)) and the
  aggregation duty ([NB beacon_validators.nim L1641](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/validators/beacon_validators.nim#L1641)).

Size: about 80 lines plus removing aggregation. Spec change: none.

### 7. Payload timeliness committee at 32

Trap 14 of client-traps holds at this pin: `PTC_SIZE` is one compile-time preset value, 512 on mainnet
([NB gloas_preset.nim L16](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/presets/mainnet/gloas_preset.nim#L16)), and it sizes the vote
tallies ([NB fork_choice_types.nim L158–161](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fork_choice_types.nim#L158-L161)), the
thresholds ([NB gloas.nim L62–63](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/gloas.nim#L62-L63), used at
[NB fork_choice_epbs.nim L35–68](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fork_choice_epbs.nim#L35-L68)), the state's window
([NB heze.nim L199–201](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/datatypes/heze.nim#L199-L201)) and `EpochRef.ptc`
([NB block_pools_types.nim L335](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/block_pools_types.nim#L329-L341)). The
spec makes lists of `PTC_SIZE_PQ` from F ([spec fork-choice.md L143–145](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L143-L145))
next to F−1's lists of 512. Added here for Nimbus:

- **Nimbus keeps tallies for two slots only**
  ([NB fork_choice_epbs.nim L19–32](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fork_choice_epbs.nim#L19-L32)), so the two sizes
  meet in one read: F's first proposer asking whether to extend F−1's last payload. A port can switch
  to 32-entry tallies at F and treat that one bucket apart, which is smaller than per-block sizing.
  Votes already come only from the wire for the current slot
  ([L229–232](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fork_choice_epbs.nim#L229-L232); spec
  [L234](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L234)); the block path that feeds payload attestations to fork choice
  ([NB fork_choice.nim L530–561](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fork_choice.nim#L530-L561)) goes at F.
- **No vote margin yet.** `should_extend_payload` checks timeliness and availability only
  ([NB fork_choice_epbs.nim L71–76](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/fork_choice/fork_choice_epbs.nim#L71-L76)). PQ adds
  `has_payload_vote_margin`: yes minus no above 12 of 32
  ([spec fork-choice.md L482–497, L507–527](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L482-L527)). Nimbus's bit tallies give
  both counts directly.
- **PTC duties are recomputed from the shuffling, which is wrong for F and F+1 even when the shuffling
  is right.** `registerPTCDuties` finds a node's PTC seats by recomputing `compute_ptc` over a
  `ShufflingRef`'s committees
  ([NB beacon_validators.nim L1646–1672](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/validators/beacon_validators.nim#L1646-L1672);
  [NB spec_cache.nim L235–253](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/consensus_object_pools/spec_cache.nim#L235-L253)). The spec's PTCs
  for F and F+1 are Heze's window cut to its first 32 members
  ([spec fork.md L48–49, L561–562](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L561-L562)), drawn from Heze's committees, so
  recomputing them from F's committees gives other seats. Nimbus validators would then miss their
  duty, or vote where they hold no seat and be rejected. The port reads duties from the state's
  window ([NB beaconstate.nim L2449–2470](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/spec/beaconstate.nim#L2449-L2470)), as the head-state
  path ([NB beacon_validators.nim L1067–1076](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/validators/beacon_validators.nim#L1067-L1076)) and
  the REST endpoint ([NB rest_beacon_api.nim L920–929](https://github.com/status-im/nimbus-eth2/blob/a3199a51d0f8c51487099d077dd26bc29b4d65e1/beacon_chain/rpc/rest_beacon_api.nim#L920-L929)) already
  do. Seats at F and F+1 held by validators the upgrade exits are covered in ptc-at-32.
- Sizes: `EpochRef.ptc` is 32 × 512 × 4 bytes = 64 KiB today and 4 KiB at 32.

Size: about 60 lines. Spec change: partly. The cut of stored vote lists to `PTC_SIZE_PQ` at the
upgrade, proposed in trap 14 and not decided, removes the threshold half for Nimbus; the second size
stays for F−1's `EpochRef` and state window.

### What a port does first

In order of blast radius: the key model (§5), since block and gossip verification cannot start without
it; the dependent slot of F and the cache drop at the upgrade (§1); the totals, the cache drop after
effective-balance updates and the inline predicates (§2); the second cap in effective-balance updates
(§3); the subnet constant and the scoring rate (§6); then PTC duties and tallies (§7).

## Not checked

- No Nimbus build or run; every result here is by reading. The two-totals record ran a Nimbus port on
  a Heze state; nothing here does.
- The validator client beyond PTC duties (XMSS leaf records, keystores, slashing protection,
  doppelganger detection), the `pq-devnet-2` branch, the HTTP API beyond committees, duties and PTC,
  light client and sync committee removal, and Nimbus's weak subjectivity computation against PQ's
  weak-subjectivity.md.
- Database migrations and era files for the new containers.
- Builder bids and proposer preferences for F (trap 12 of client-traps).
