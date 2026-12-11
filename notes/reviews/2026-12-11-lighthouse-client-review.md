---
kind: review
title: Lighthouse can carry pq-orbit without a redesign, but seven of its Gloas and Heze shortcuts would get the spec wrong, most at the upgrade epoch and in gossip, and the spec's block-packing helper has one gap
status: changes-requested
authors: casparschwa:orbit-6
model: Anthropic Claude
subject: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667 specs/_features/pq/, read from sigp/lighthouse@21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a (unstable)
task: #28
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: ethlabs-org/consensus-specs@f66bfa8c918d4c07161b2ca9a254647a3e400092, sigp/lighthouse@21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/findings/2026-12-11-block-attestations-ignore-slashing-signatures.md, notes/analysis/2026-12-11-ptc-at-32.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-upgrade-boundary.md
updated: 2026-12-11
---

## Verdict

**changes-requested**, for one small spec gap; everything else is a client matter. Nothing in pq-orbit
fights Lighthouse's architecture: its state already keeps three committee caches, a per-state proposer
lookahead and a PTC window, and its Gloas code already has the fork-boundary patterns a port needs. The
risk is in seven places where Lighthouse's Gloas and Heze code takes a shortcut that is right today and
wrong under pq-orbit, and a straightforward port keeps the shortcut. Three of them are new against
[client-traps-at-the-fork](../analysis/2026-12-10-client-traps-at-the-fork.md) and
[two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md): gossip attestations that
Lighthouse by default imports only for its own aggregation duties (§6), an epoch cache whose key survives
the upgrade (§2), and a redefined `get_active_validator_indices` that would shrink the proposer set (§1).

The spec gap: the honest proposer's `compute_block_attestations` fills all 1,024 signatures with
attestations and ignores the block's attester slashings, which `process_operations` counts against the
same cap. It is filed as
[a finding](../findings/2026-12-11-block-attestations-ignore-slashing-signatures.md) in its own pull
request.

## Checked

**Pins.** The spec at `pq-orbit`
[`2aef45d3d`](https://github.com/ethlabs-org/consensus-specs/tree/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq).
Lighthouse `unstable` at
[`21af7dd03c`](https://github.com/sigp/lighthouse/tree/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a)
(2026-12-11), its development branch. I chose it because it is the head of that branch today and holds
the Gloas work (gossip handlers, PTC window, shuffling cache with PTCs, proto-array V29 payload votes)
and a Heze upgrade. It is four commits after `2f46963ef2`, the pin of the earlier client records, and
those commits touch only `http_api`, `lcli` and `validator_manager`, so the line references in those
records still hold.

**Method.** Reading only; I did not build or run Lighthouse. Every claim below cites a line of Lighthouse
at `21af7dd03c` and of the spec at `2aef45d3d`. A separate Claude Opus subagent that did not write this
record checked every citation against both pins; that is a same-family check, not a cross-family review.

**Not repeated here.** The trap table, the shared upgrade-boundary analysis and the per-client estimates
are in client-traps-at-the-fork; the three stake totals, run in six clients, are in two-totals-at-the-fork;
the PTC at 32 is analysed in [ptc-at-32](../analysis/2026-12-11-ptc-at-32.md), and its two vote-list
sizes in clients in trap 14 of client-traps. This review adds what is specific to
Lighthouse.

Throughout, F is the upgrade epoch. "LH" links point at Lighthouse `21af7dd03c`, "spec" links at
`2aef45d3d`.

### Summary

| § | Item | Lighthouse site | What a straightforward port breaks | Rough size | Spec change removes it? |
| --- | --- | --- | --- | --- | --- |
| 1 | Caches keyed by epoch or seed | committee cache, shuffling cache, proposer path, PTC lookahead | F's committees keyed at F−2; Heze PTCs cached for F; the F−1 empty set errors; proposers drawn from the attesting set | about 80 lines across 5 files | no, except the decision-root shift (also no) |
| 2 | Cached totals | epoch cache, progressive balances, justified balances | epoch cache for F accepted after the upgrade; justification and fork choice need core totals | per two-totals, plus about 60 lines for core totals | no |
| 3 | MaxEB 8,192 | `max_effective_balance_for_fork`, `get_max_effective_balance` | base-reward table errors; selection threshold 2,048 | about 15 lines | no |
| 4 | Three epochs of sets | `get_active_validator_indices`, `CommitteeCache::initialized` | reads of epochs the state no longer holds | about 30 lines | no |
| 5 | Raw XMSS signatures | `Attestation.signature`, signature sets, op pool | signatures concatenated in committee order; 8-attestation cap | large: new signature type through types, verification and op pool | no (index order is the better rule) |
| 6 | One subnet, no aggregation | subnet service, gossip import, scoring | no attestation reaches fork choice or the op pool | about 100 lines plus removal of aggregation | no |
| 7 | PTC at 32 | `PTCSize`, proto-array vote bits | pre-fork blocks judged at 32's threshold (trap 14); no vote margin; one PTC size per `EthSpec` | about 60 lines | partly: trap 14's proposed cut of vote lists |

## Issues

### 1. Caches keyed by epoch or seed

Lighthouse keys committees by `AttestationShufflingId` (epoch, decision root) and the epoch cache by
(epoch, decision root); nothing keys by seed alone, so trap 2 of client-traps (seed-keyed caches) does not
apply. Trap 1 (Heze committees served for F, found at the shuffling-cache priming in
[LH beacon_chain.rs L5232–5253](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/beacon_chain/src/beacon_chain.rs#L5232-L5253)
and the state-advance timer
[L399–407](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/beacon_chain/src/state_advance_timer.rs#L399-L407))
stands. Specific to Lighthouse:

- **The decision slot for F's committees has no fork branch.** The spec computes the sets of F and F+1 in
  the upgrade from the state at F's first slot
  ([spec fork.md L466–483](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork.md#L466-L483)),
  so F's committees are decided by the last block of F−1, not F−2.
  `attester_shuffling_decision_slot`
  ([LH beacon_state.rs L1342](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/beacon_state.rs#L1342-L1350))
  always returns the end of E−2 for epoch E. `proposer_shuffling_decision_slot` already has the matching
  special case for the Fulu fork epoch
  ([LH chain_spec.rs L1202–1208](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/core/chain_spec.rs#L1202-L1208)),
  which is the model: for `epoch == PQ_FORK_EPOCH` both decision slots become the end of F−1. Without it
  two F−1 tips that share an F−2 ancestor share F's key with different attesting sets. The epoch cache
  takes the same root through `epoch_cache_decision_root`
  ([L1311](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/beacon_state.rs#L1311-L1318)),
  which is right for F already (§2). The beacon API's `dependent_root` for F follows these slots.
- **The Gloas guard on cached PTCs does not fire at PQ.** `CachedPTCs::try_from_state` refuses to cache
  PTCs for a Gloas epoch from a pre-Gloas state
  ([LH shuffling_cache.rs L53–60](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/beacon_chain/src/shuffling_cache.rs#L53-L60)),
  and `with_cached_shuffling` advances the state into the Gloas fork epoch on a miss
  ([L424](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/beacon_chain/src/shuffling_cache.rs#L424-L429),
  [L449](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/beacon_chain/src/shuffling_cache.rs#L449-L462)).
  A Heze state is `gloas_enabled`, so the guard passes and Heze's committees and 512-member PTCs for F are
  cached. Both halves of the fix client-traps names (no pre-fork insert for epochs ≥ F, and a miss path
  that advances through the upgrade) exist in Lighthouse for Gloas; a port extends them to
  `pq_fork_epoch`.
- **The empty set of F−1 fails in two ways.** The upgrade writes an empty attesting set for F−1
  ([spec fork.md L471–479](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork.md#L471-L479)).
  Rebuilt from it, `CommitteeCache::initialized_unchecked` returns `InsufficientValidators`
  ([LH committee_cache.rs L135–138](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/committee_cache.rs#L135-L138))
  (found in two-totals). This review adds where it bites: `process_attestations` builds the previous
  epoch's cache for every block
  ([LH process_operations.rs L167](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_block_processing/process_operations.rs#L167)),
  as do epoch processing
  ([altair.rs L30](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_epoch_processing/altair.rs#L30))
  and the single pass
  ([single_pass.rs L163](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L163)),
  so a port that drops the caches at the upgrade, as the spec requires, cannot process any block of F. A
  port that instead carries Heze's F−1 cache, as the Heze upgrade does with every cache
  ([LH upgrade/heze.rs L114–122](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/upgrade/heze.rs#L114-L122)),
  accepts F−1 attestations in F's blocks, which the spec rejects: F−1 has one empty committee, so
  `assert len(committee_attesters) > 0` fails
  ([spec beacon-chain.md L2593](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L2585-L2594)).
  The fix is an empty committee cache that answers `NoCommittee`. We found no vector at `2aef45d3d` with an
  F−1 attestation in an F block.
- **The PTC lookahead's committees must come after the set update.** `process_ptc_window` builds the
  committees of E+2 with `initialize_committee_cache_for_lookahead`
  ([LH single_pass.rs L562](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L562)),
  whose input is the inline active filter
  ([committee_cache.rs L135](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/committee_cache.rs#L135)),
  and `process_epoch` installs that cache as the next epoch's
  ([altair.rs L86](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_epoch_processing/altair.rs#L86)).
  The spec runs `process_attesting_set_update` between the proposer lookahead and the PTC window
  ([spec beacon-chain.md L1994](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1991-L1995)),
  so it goes between
  [single_pass.rs L490 and L494](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L489-L497).
  Placed after, both the PTC window and the next epoch's committee cache come from the wrong set.
- **Redefining `get_active_validator_indices`, as the spec does, would shrink the proposer set.** The spec
  redefines the accessor as the attesting set
  ([spec L1357](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1357-L1363))
  and draws proposers from all unslashed active validators
  ([`get_beacon_proposer_indices`, L1445](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1445-L1453)).
  Lighthouse's proposer path reads the accessor
  ([LH beacon_state.rs L1699](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/beacon_state.rs#L1699)).
  Following the spec's redefinition in Lighthouse's accessor makes proposers come from the 8,192 members
  only, a split at the first lookahead it computes. In Lighthouse the attesting set belongs in the
  committee cache's input, not in this accessor.

Spec change: none removes these. An earlier decision point for F's committees would need F's sets to
depend only on F−2, which the registrations of F−1 rule out.

### 2. Cached totals

[two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md) covers Lighthouse's one total
(the epoch cache's base reward and the total-active-balance cache), the current-epoch flag-reward
denominator, eligibility, the 2,048-ETH base-reward table and the run of a three-quantity port (+171/−9
lines). Added here for Lighthouse:

- **The epoch cache for F is accepted after the upgrade.** It is keyed by (epoch, root at the end of the
  previous epoch) and rebuilt only when the key differs
  ([LH epoch_cache.rs L126–145](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/epoch_cache.rs#L126-L145)).
  The upgrade changes neither, so the cache built during F−1's epoch processing passes. Besides its base
  rewards (two-totals) it holds every validator's effective balance from before the merge, which zeroes
  sources and raises targets
  ([spec fork.md L123–158](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork.md#L123-L158)).
  Block processing reads those balances for the builder payment weight and the progressive totals
  ([LH process_operations.rs L396](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_block_processing/process_operations.rs#L396)).
  The upgrade must drop the epoch cache, the total-active-balance cache and the progressive balances,
  which the Heze upgrade moves across
  ([heze.rs L116–122](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/upgrade/heze.rs#L116-L122)).
- **Justification and fork choice need two core totals.** The spec weighs the core's target votes against
  the current core's stake
  ([spec L2008–2028](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L2008-L2028)),
  and fork choice and proposer boost count the core
  ([spec fork-choice.md L537–590](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L537-L590)).
  Lighthouse's progressive cache sums target balances of every active validator
  ([LH update_progressive_balances_cache.rs L47–57](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/common/update_progressive_balances_cache.rs#L47-L57))
  and justification divides them by the total active balance
  ([justification_and_finalization.rs L20–25](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_epoch_processing/altair/justification_and_finalization.rs#L20-L25)).
  The same function gives fork choice its unrealized checkpoints
  ([LH fork_choice.rs L954](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/fork_choice/src/fork_choice.rs#L954)).
  `JustifiedBalances` counts every unslashed active validator
  ([LH justified_balances.rs L34](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/proto_array/src/justified_balances.rs#L23-L46))
  and its total sets proposer boost
  ([proto_array.rs L2391](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/proto_array/src/proto_array.rs#L2391-L2402)).
  Ported to the attesting set, both still count the orbit, which the spec excludes. So Lighthouse needs
  the core's target totals per epoch beside the attesting set's flag totals, and a core-only
  `JustifiedBalances`: five stake numbers where it keeps one.
- **The core-entry budget would read the next epoch's set.** After effective-balance updates the single
  pass re-keys the total to the next epoch
  ([single_pass.rs L482](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L480-L483)),
  summing validators active at E+1
  ([L1403–1422](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L1403-L1422)).
  `process_attesting_set_update` runs after that and reads `get_consolidation_churn_limit`
  ([spec L1466](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1462-L1466)),
  which is E's attesting set with updated balances. Trap 7 of client-traps notes that Lighthouse errors
  here (`TotalActiveBalanceCacheInconsistent`,
  [LH beacon_state.rs L2682](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/beacon_state.rs#L2682-L2696)).
  The obvious fix, reading the re-keyed value, is also wrong: under a port it sums E+1's set, whose orbit
  differs from E's, so the budget differs whenever the two orbits' stakes do.

Spec change: none needed; two-totals proposes a note and a rename, which would help here too.

### 3. Tables sized by maximum effective balance

One function decides the cap for the balance-weighted selection, which from Gloas on picks both
proposers
([LH beacon_state.rs L1462–1466](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/beacon_state.rs#L1462-L1466))
and the PTC, with its cap read at
[L3758](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/beacon_state.rs#L3758),
and the base-reward table
([epoch_cache.rs L100](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/epoch_cache.rs#L99-L101)):
`max_effective_balance_for_fork`, which returns 2,048 ETH from Electra on
([LH chain_spec.rs L490](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/core/chain_spec.rs#L490-L496)).
The spec uses `MAX_EFFECTIVE_BALANCE_PQ` in the selection
([spec L1086](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1086)).
Unported, the table stops at 2,048 ETH and an 8,192-ETH validator fails with `EffectiveBalanceOutOfBounds`
([LH types epoch_cache.rs L130–145](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/epoch_cache.rs#L130-L145);
found in two-totals), and proposers and PTC members are drawn at 2,048. The per-validator cap
`get_max_effective_balance`
([LH validator.rs L278–281](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/validator/validator.rs#L278-L281))
must read bytes 1–2 of 0x02 credentials
([spec L1228](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1228-L1241)).
The rewards API's ideal-reward table follows the same function
([attestation_rewards.rs L331](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/beacon_chain/src/attestation_rewards.rs#L331-L338)).

Size: the table grows from 2,049 to 8,193 entries (64 KB) per epoch cache; 8,192 ETH × 65,535 is about
5.4·10^17, inside `u64`. One subtlety: the selection uses the state's fork (L3758) while the table uses
the fork at the cache's epoch (L100), so at the end of F−1 the cache for F is sized for PQ from a Heze
state, which is right. About 15 lines. Spec change: none needed; the existing 8,192-ETH vectors catch it.

### 4. Three epochs of attesting sets

`CACHED_EPOCHS` is already 3
([LH beacon_state.rs L59](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/beacon_state.rs#L59),
[L825](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/beacon_state.rs#L825)),
matching `ATTESTING_SET_EPOCHS`
([spec L479](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L479)).
What breaks is reach, not storage:

- `get_active_validator_indices` serves any epoch up to the activation-exit epoch, four ahead
  ([LH beacon_state.rs L1175–1184](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/beacon_state.rs#L1175-L1184)),
  and `CommitteeCache::initialized` serves historic epochs by design
  ([committee_cache.rs L79–90](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/committee_cache.rs#L79-L90)).
  A PQ state holds E−1, E and E+1 only, and the spec asserts on any other epoch
  ([spec L1340–1345](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1340-L1345)).
  A port must return an error there, not a committee computed from the registry, so committees for older
  epochs (the committees API, rewards, the validator monitor) need the state of that epoch.
- During epoch processing of E, `process_attesting_set_update` writes E+2 into E−1's slot while the state
  is still in E. Anything Lighthouse runs after it in `process_epoch` must not read E−1's set; at this pin
  that is the PTC window (reads E+2) and the cache rotation
  ([advance_caches, L2887](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/beacon_state.rs#L2887-L2893)),
  both safe.
- Size: three sets of up to 8,192 indices are about 197 KB of state; one changes per epoch, about 66 KB of
  diff in the hot database. Committee caches keep their per-validator position table
  ([committee_cache.rs L155–158](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/committee_cache.rs#L155-L158)),
  sized by the registry, not the set.

About 30 lines. Spec change: none.

### 5. Raw leanXMSS signatures in attestations and blocks

- **Types.** `Attestation.signature` is an `AggregateSignature` shared by every variant
  ([LH attestation.rs L90](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/attestation/attestation.rs#L90)),
  as is `SingleAttestation.signature`
  ([L793](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/attestation/attestation.rs#L787-L794));
  the block and RANDAO signatures are BLS
  ([signed_beacon_block.rs L121](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/block/signed_beacon_block.rs#L121),
  [beacon_block_body.rs L137](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/block/beacon_block_body.rs#L137)),
  and `Validator.pubkey` is 48 bytes
  ([validator.rs L22](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/validator/validator.rs#L22)).
  PQ needs 1,894-byte signatures
  ([spec L400](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L400)),
  concatenated in a byte list for attestations (Since [`f66bfa8c9`](https://github.com/ethlabs-org/consensus-specs/commit/f66bfa8c918d4c07161b2ca9a254647a3e400092), `XMSSSignatures` is a `ProgressiveList[XMSSSignature]`, one signature per attester in validator-index order, not a byte list; the wire bytes are the same and the hash tree root changes.), a 36-byte key
  ([L227](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L227)),
  a VRF proof
  ([L275](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L275))
  and a 36-byte signing root padded with four zero bytes
  ([L1022–1034](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1022-L1034));
  Lighthouse's `signing_root` returns 32 bytes
  ([signing_data.rs L18](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/core/signing_data.rs#L18-L24)).
  This is the largest change, through types, the `bls` signature sets
  ([signature_sets.rs L295–322](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_block_processing/signature_sets.rs#L295-L322))
  and the block verifier
  ([block_signature_verifier.rs L283](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/state_processing/src/per_block_processing/block_signature_verifier.rs#L283-L307)):
  one set per attester instead of one per attestation.
- **Trap: signature order.** The op pool's on-chain aggregate appends committees in index order and adds
  signatures with `add_assign_aggregate`
  ([attestation_storage.rs L359–390](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/operation_pool/src/attestation_storage.rs#L359-L390);
  same-committee merge at
  [L344–355](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/operation_pool/src/attestation_storage.rs#L344-L355)).
  Replacing `add_assign_aggregate` with byte concatenation gives signatures in committee and bit order.
  The spec orders them by validator index across all committees
  ([validator.md L371](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/validator.md#L354-L382);
  checked in `is_valid_indexed_attestation`,
  [spec L1305](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1305-L1328)),
  and `test_invalid_signatures_in_committee_order` rejects the other order. The pool already keeps
  `attesting_indices` sorted, so storing one signature per index and emitting them in that order is the
  port. A spec that used bit order would match the append, but would make every verifier permute;
  index order is the better rule.
- **Packing.** The pool caps a block at `MaxAttestationsElectra`, 8
  ([LH operation_pool lib.rs L420](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/operation_pool/src/lib.rs#L420)),
  where PQ allows 16 and 1,024 signatures shared with attester slashings
  ([spec L501–502](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L501-L502),
  [L2518](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L2518));
  trap 9 of client-traps. The spec's own packing helper has the same gap: see the finding.
- **Rough sizes.** A full block carries 1,024 × 1,894 B ≈ 1.94 MB of signatures. Each epoch's 8,192 votes,
  each included once, add about 15.5 MB of block data, about 3.5 GB a day for a node that keeps all
  blocks (up to four times that with full blocks). Gossip carries about 256 single attestations a slot.

Spec change: none.

### 6. One attestation subnet, no aggregation

- **Trap: Lighthouse imports gossip attestations only for its own aggregation duties.** On each attestation
  the network service asks `should_process_attestation`
  ([LH network service.rs L572](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/network/src/service.rs#L567-L576)),
  which is true only when a local validator aggregates on that subnet at that slot
  ([subnet_service mod.rs L353–371](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/network/src/subnet_service/mod.rs#L353-L371)),
  unless `import_all_attestations` is set, which is off by default
  ([L151](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/network/src/subnet_service/mod.rs#L151-L153),
  [lighthouse_network config.rs L370](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/lighthouse_network/src/config.rs#L370)).
  Otherwise the attestation is validated and forwarded but not imported
  ([gossip_methods.rs L441](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/network/src/network_beacon_processor/gossip_methods.rs#L441-L443)).
  Imported ones reach fork choice and the naive aggregation pool
  ([L451](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/network/src/network_beacon_processor/gossip_methods.rs#L449-L452),
  [L475](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/network/src/network_beacon_processor/gossip_methods.rs#L473-L476));
  the op pool is fed only by aggregates
  ([L672](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/network/src/network_beacon_processor/gossip_methods.rs#L672)).
  With no aggregators
  ([spec p2p L47–53](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/p2p-interface.md#L47-L53),
  [L766–767](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/p2p-interface.md#L766-L767)),
  a port that keeps this gate imports no vote into fork choice and has nothing to pack. Every node
  receives every single attestation, and fork choice has no other source of votes; a proposer builds its
  block's attestations from the single attestations it received
  ([spec validator.md L289–296](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/validator.md#L289-L296)).
  So every node imports every single attestation into fork choice and into a pool for proposing.
  Cost: about 256 XMSS verifications a slot, under 20 ms at the per-verification times in client-traps.
- **The subnet count is one config value.** `attestation_subnet_count`
  ([chain_spec.rs L306](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/core/chain_spec.rs#L306))
  feeds `compute_subnet`
  ([subnet_id.rs L86–99](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/attestation/subnet_id.rs#L86-L99)),
  long-lived subscriptions and scoring. PQ needs 1 from F and 64 before
  ([spec p2p L61–62](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/p2p-interface.md#L55-L65)),
  so it becomes fork-dependent. The aggregate topic stays in the core topics
  ([topics.rs L56](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/lighthouse_network/src/types/topics.rs#L49-L56))
  and the validator client still produces aggregates
  ([attestation_service.rs L640](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/validator_client/validator_services/src/attestation_service.rs#L640));
  both go at F.
- **Peer scoring expects the message rate of the active count.** The attestation topic's expected rate is
  active validators ÷ subnets ÷ slots per epoch
  ([gossipsub_scoring_parameters.rs L203–206](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/lighthouse_network/src/service/gossipsub_scoring_parameters.rs#L203-L206)),
  with the count taken from the head's current committee cache
  ([canonical_head.rs L389–395](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/beacon_chain/src/canonical_head.rs#L389-L395)).
  With committees over the attesting set that gives 8,192 ÷ 1 ÷ 32 = 256 a slot, which is right. If the
  count came from all active validators (say 500,000), the one topic would expect about 15,600 a slot
  against at most 256 delivered, and the mesh-delivery penalty would hit every peer, the failure the
  networking record warned of.
- **Committees from the target's shuffling, not the head state.** Lighthouse checks membership against
  `with_committee_cache(target.root, …)`
  ([attestation_verification.rs L1113–1141](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/beacon_chain/src/attestation_verification.rs#L1113-L1141)).
  The spec reads the head state processed to the target epoch and IGNOREs a target two epochs back
  ([spec p2p L827–837](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/p2p-interface.md#L827-L837)).
  In steady state they agree except when two branches differ by a slashing before the set was fixed; at
  F this is trap 8 of client-traps. Lighthouse's `head_block_epoch > shuffling_epoch + 1` check
  ([shuffling_cache.rs L389](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/beacon_chain/src/shuffling_cache.rs#L389))
  already matches the three-epoch window.

About 100 lines plus removing aggregation (topics, duties, pools). Spec change: none.

### 7. Payload timeliness committee at 32

Trap 14 of client-traps covers the main Lighthouse trap: proto-array's vote bitfields are a literal 512
and both thresholds are the preset's `PTCSize / 2`, so one store cannot judge F−1's 512-entry vote lists
and F's 32-entry lists as the spec does, and no client has `has_payload_vote_margin` yet. The lines at
this pin are unchanged
([proto_array.rs L157–167](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/proto_array/src/proto_array.rs#L157-L167),
[L293](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/proto_array/src/proto_array.rs#L293),
[L337](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/proto_array/src/proto_array.rs#L337);
[eth_spec.rs L463–470](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/core/eth_spec.rs#L463-L470)). The margin goes into
`should_extend_payload`
([proto_array.rs L2004–2057](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/proto_array/src/proto_array.rs#L2004-L2057)); Lighthouse tracks
set bits and participation, so yes minus no is `2 · yes − participation`, against 12 of 32
([spec fork-choice.md L482–527](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L482-L527)). Seats at F and F+1 held by
exited validators, and what 32 means for theft and griefing, are in
[ptc-at-32](../analysis/2026-12-11-ptc-at-32.md). Added here for Lighthouse:

- **`PTCSize` is per `EthSpec`, not per fork.** It is one type parameter
  ([eth_spec.rs L167](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/core/eth_spec.rs#L167),
  [L536](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/core/eth_spec.rs#L536)), and the state's `ptc_window` holds
  `FixedVector<u64, E::PTCSize>`
  ([beacon_state.rs L811](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/types/src/state/beacon_state.rs#L811)), as does `PTC<E>`. The PQ
  state holds 32-member entries, cut from Heze's at the upgrade
  ([spec fork.md L561–562](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork.md#L561-L562)), while F−1's blocks keep 512. So
  Lighthouse needs a second type parameter for PQ's size in the state, `PTC<E>` and the gossip types,
  not a new value of the old one.
- **The shuffling cache stores PTCs next to committees** (`CachedPTCs`,
  [shuffling_cache.rs L45–48](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/beacon_chain/src/shuffling_cache.rs#L45-L48)). Its entries
  for F must come from the upgraded state (§1), or F's PTC duties and gossip checks use Heze's
  512-member committee: the stale view client-traps' trap 3 describes.
- **Payload attestations leave blocks.** Block import registers them with fork choice
  ([block_verification.rs L1791–1810](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/beacon_node/beacon_chain/src/block_verification.rs#L1791-L1810))
  and the op pool packs them; from F votes come only from the wire, for the current slot
  ([spec fork-choice.md L202–246](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L202-L246)). Lighthouse's
  `on_payload_attestation` already rejects gossip votes for other slots
  ([fork_choice.rs L1431–1441](https://github.com/sigp/lighthouse/blob/21af7dd03cdcda2b42fc3d00f31c48d2057f8d0a/consensus/fork_choice/src/fork_choice.rs#L1431-L1441)).

About 60 lines. Spec change: the cut of stored vote lists to `PTC_SIZE_PQ` at the upgrade, proposed in
trap 14 and not decided, removes the threshold half of the trap for Lighthouse; the type parameter stays.

### What a port does first

In order of blast radius: the gossip import gate (§6), the F−1 empty committee and the epoch-F decision
slots (§1), dropping carried caches in the upgrade (§2), then the totals (two-totals), the signature type
(§5) and the PTC (§7). Client-traps' estimate for Lighthouse, 8–12 weeks on top of a Heze with EIP-8483,
still fits; this review moves no item outside it.

## Not checked

- No Lighthouse build or run; every result here is by reading. The two-totals record ran a Lighthouse
  port; nothing here does.
- The validator client beyond aggregation (XMSS leaf records, keystores), slashing protection, the
  `pq-devnet-2` branch, the HTTP API beyond the rewards table, light client removal and sync committee
  removal.
- Database migrations for the new state and block containers, and the hot-state diff format.
- Fork choice at the upgrade (trap 13 of client-traps) beyond the core totals in §2.
