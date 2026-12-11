---
kind: review
title: Nimbus compiles one Altair weight set for every fork and pays proposers inline from it, so at the end of the upgrade epoch it pays and justifies F−1's carried Heze flags and penalizes the whole active set; the flag reset leaves the penalty half, and only skipping the end of the upgrade epoch removes it
status: accept
authors: skylenet:glm-11
model: GLM-5.3-Flash Uncensored, Ethereum Foundation inference
subject: ethlabs-org/consensus-specs@895561cf369882efc5597d4683b96e71878a2b69 specs/_features/pq/ reward weights and the trial layers pq-fast/gloas-min-ring-v3-combined-trial@d0cc183d3846ecb6f837dec39c45974d62328039 and pq-fast/gloas-min-ring-v3-skip-end-of-f-trial@8ae51d434bd85301589a41d663e336f013628eeb, read from status-im/nimbus-eth2@a52531b974efcf37b7286b0c20cca2c171e82e75 (unstable)
task: #220
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: #215, #220, ethlabs-org/consensus-specs@895561cf369882efc5597d4683b96e71878a2b69, ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3, status-im/nimbus-eth2@a52531b974efcf37b7286b0c20cca2c171e82e75, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-combined-trial@d0cc183d3846ecb6f837dec39c45974d62328039, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-skip-end-of-f-trial@8ae51d434bd85301589a41d663e336f013628eeb, ethlabs-org/consensus-specs@e140ec164bba29b12423763f2d800f93fe225d5b, ethlabs-org/consensus-specs@894bfb9014910644e98e04c989bf7df00324fbc3, ethlabs-org/consensus-specs@abc758c06e7b7675a366f160f42692a5a6a8773c, notes/findings/2026-12-11-fork-dependent-reward-weights.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/analysis/2026-12-10-rewards-and-issuance.md, notes/reviews/2026-12-11-nimbus-client-review.md, notes/reviews/2026-12-11-grandine-reward-weights.md
updated: 2026-12-11
---

## Verdict

**accept**: Nimbus can carry pq-orbit's fork-dependent weights without a redesign, and the spec at the
pin needs no change for it. The risk is in the port, and it concentrates at the end of the upgrade
epoch. Four things matter for #215:

- **One compiled weight set for every fork.** Nimbus defines the Altair weights once as `const`s in
  `datatypes/altair.nim`, and every reader imports them by name (§1). No preset, config or fork value
  selects them, and the procs that read them are generic over the state type with one body compiled
  for every fork. Making them fork-dependent means editing each of about a dozen read sites (§2);
  nothing in the current shape expresses a per-fork value. The compile-time check that the weights
  sum to 64 passes for both Heze's and PQ's tables, so it cannot catch a port that uses the wrong one.
- **The end of the upgrade epoch F splits, through the carried flags and eligibility.** Nimbus decides
  who is paid for F−1 with an inline `is_active_validator` check over the participation flags, and
  the upgrade carries both flag lists into the upgraded state. Unported, it pays F−1's Heze
  participants at 14/26/14, counts their target votes toward justifying F−1, and charges every other
  active validator F−1's source and target penalties and an inactivity-score increase, where the spec
  pays nothing and penalizes only slashed validators (§4). This is the reward-weight form of trap 5
  of client-traps and the [open finding on fork-dependent weights](../findings/2026-12-11-fork-dependent-reward-weights.md).
- **The flag reset alone leaves the penalty half.** Zeroing the carried flags at the upgrade stops
  the payments and the justification votes, because Nimbus reads the state's flags (§5). The penalty
  and inactivity half comes from the eligibility predicate, which stays the fork-blind active set
  under either trial unless the port replaces it, so as written every active validator still takes
  F−1's penalties at the end of F. The skip layer is the only one of the two that also removes that
  half, and only for a port that implements its two gated early returns (§5). This matches the
  Grandine survey's independent result (§5 of
  [grandine-reward-weights](../reviews/2026-12-11-grandine-reward-weights.md)).
- **No participation-derived cache carries a consensus-affecting value across the upgrade.** Nimbus
  rebuilds its participation totals by a full scan at every use, and its cached participation totals
  are only cross-checked against a fresh scan, with a warning on mismatch (§3). The two-totals
  record's carried-total trap does not reach Nimbus's rewards through a cache; it reaches through the
  state's carried flags and the fork-blind predicates that read them.

F's first blocks are sound where the weights are not fork-dependent: the block's base reward reads
all active stake from the upgraded state, which is what the spec's `get_base_reward_per_increment`
takes. The proposer's inclusion reward is paid inline at attestation processing, in the same place
the spec pays it, but from the single compiled set and without the orbit scaling
(`get_attester_base_reward`), which is the general attesting-set port gap, visible from F on (§4).

## Checked

**Pins.** Spec `pq-orbit` at
[`81116d48b`](https://github.com/ethlabs-org/consensus-specs/tree/81116d48b8ff0fa50ff4d19b22045c64d5df71d3),
the head when this record was finished. The task's base is
[`895561cf3`](https://github.com/ethlabs-org/consensus-specs/tree/895561cf369882efc5597d4683b96e71878a2b69).
Between the two, the specs change `p2p-interface.md` (gossip guards before the upgrade), one
sentence in `fork.md` at L45–50 (the upgrade needs a finalized registration), and `specs/heze/`
`validator.md` (a new PQ-registration note, the registration deadline), and the tests change
`sanity/test_blocks.py`, add two gossip unit tests and the finalized-registration chain tests. No
reward rule changes. The `fork.md` sentence sits above every `fork.md` line cited here and moves
them down one, so the `fork.md` links below open the head blob at the head's numbering;
`beacon-chain.md` and `specs/altair/` are unchanged between base and head, and their links, made at
`895561cf3`, give the same lines at the head. Both trial heads contain the
flag reset (verified by commit ancestry: `e140ec164` is an ancestor of both `d0cc183d3` and
`8ae51d434`).

Nimbus `unstable` at
[`a52531b97`](https://github.com/status-im/nimbus-eth2/tree/a52531b974efcf37b7286b0c20cca2c171e82e75)
(2026-12-11, "chore: bump libp2p to v2.5.2"), the development head today. The repository's default
branch is `stable` ([`51b25eb39`](https://github.com/status-im/nimbus-eth2/tree/51b25eb399f41c94937527c93669affba5664332),
2026-12-09); no branch is further along on Gloas and Heze than `unstable`, and no branch carries PQ
code (`pq-devnet-2` implements upstream's leanVM design, not pq-orbit's). The earlier
[Nimbus review](../reviews/2026-12-11-nimbus-client-review.md) pinned `unstable` at
`a3199a51d`, 20 commits before this pin. Between the two, `state_transition_epoch.nim`,
`datatypes/altair.nim` and `datatypes/base.nim` are unchanged, so that record's epoch-processing
citations hold line for line; `beaconstate.nim` gains about 10 lines in the registration-removal
helpers before L300, so its citations after that point move by 10 (its `get_total_active_balance`
from L1115–1128 to L1125–1138, its attestation proposer reward from L1293–1328 to L1303–1338); the
`process_block` list in `state_transition_block.nim` shifts by up to 3 lines at the Heze block; the
pool files change only execution-payload envelope typing. Below, **NB** links Nimbus at `a52531b97`,
**S** the spec at the pin (linked at the base), **C** the combined head and **K** the skip head.

**The spec side I read.**

- PQ weights are 15/26/15, sync 0, proposer 8, over 64
  ([S beacon-chain.md L409–414](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L409-L414)).
  `PARTICIPATION_FLAG_WEIGHTS` is inherited from Altair.
- The flag rewards and penalties flow through `get_flag_index_deltas`
  ([S L1913–1949](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1913-L1949)):
  the reward denominator is the previous epoch's attesting-set stake, and the orbit scaling
  `orbit_candidate_count // len(orbit)` is applied to the deltas of orbit members at the end. The
  proposer's inclusion reward is paid in `process_attestation`
  ([S L2448–2532](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2448-L2532))
  through `get_attester_base_reward`
  ([S L1563–1584](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1563-L1584)),
  which scales an orbit member's base reward by the target epoch's attesting set. Payload
  attestations pay nothing.
- The base reward reads all active stake through `get_total_active_stake`
  ([S L1409–1425](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1409-L1425))
  in `get_base_reward_per_increment`
  ([S L1549–1561](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1549-L1561)).
- The end of F processes F−1. `initialize_attesting_sets` writes an empty set for F−1
  ([S fork.md L477–493](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L477-L493)),
  and the upgrade carries both participation lists
  ([S fork.md L556–557](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L556-L557)).
  Participation is read through `get_active_validator_indices`, which PQ redefines as the attesting
  set
  ([S L1357–1368](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1357-L1368);
  inherited
  [Altair `get_unslashed_participating_indices` L397–414](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L397-L414)),
  and eligibility is F−1's attesting set plus slashed validators not yet withdrawable
  ([S L1371–1382](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1371-L1382)).
  So at the end of F the spec pays no one, counts no F−1 vote toward justification
  ([S L1881–1907](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1881-L1907)),
  and penalizes only the eligible slashed validators, for source and target; the inherited
  `process_inactivity_updates` touches those same validators only. `process_epoch` at the pin adds
  `process_attesting_set_update` and removes the sync-committee update
  ([S L1840–1862](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1840-L1862));
  `process_rewards_and_penalties` and `process_inactivity_updates` are inherited, with no fork gate
  at the pin.
- The combined layer zeroes both participation lists in `upgrade_to_pq`
  ([C fork.md L566–572](https://github.com/ethlabs-org/consensus-specs/blob/d0cc183d3846ecb6f837dec39c45974d62328039/specs/_features/pq/fork.md#L566-L572)).
- The skip layer contains the reset and, at the end of F, weighs justification with both target
  balances at zero while the bits and checkpoints rotate
  ([K beacon-chain.md L1925–1928](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1925-L1928)),
  returns early from `process_inactivity_updates`
  ([K L1955–1957](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1955-L1957))
  and from `process_rewards_and_penalties`
  ([K L1985–1989](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1985-L1989)).

### 1. Definitions: one compiled set, no fork dimension

The weights are plain `const`s in one place, defined with Altair's values and never overridden:
`TIMELY_SOURCE_WEIGHT* = 14`, `TIMELY_TARGET_WEIGHT* = 26`, `TIMELY_HEAD_WEIGHT* = 14`,
`SYNC_REWARD_WEIGHT* = 2`, `PROPOSER_WEIGHT* = 8`, `WEIGHT_DENOMINATOR* = 64`, and
`PARTICIPATION_FLAG_WEIGHTS*: array[TimelyFlag, uint64]` built from them
([NB datatypes/altair.nim L40–48](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/datatypes/altair.nim#L40-L48)),
with a compile-time check that the five weights sum to the denominator
([NB L57–59](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/datatypes/altair.nim#L57-L59)).
A search over the tree at this pin finds the weights only in this file and in five readers:
`state_transition_epoch.nim`, `state_transition_block.nim`, `beaconstate.nim`, `rest_config_api.nim`
and `ncli/ncli_common.nim` (§2); the rewards API reaches them through those shared functions. The
per-fork preset files carry no weights. Nimbus has no PQ state type at all; `heze.BeaconState` is
the latest fork on this branch.

A per-fork value is mechanically expressible without a redesign, because every reader is a Nim proc
generic over the state type (`altair.BeaconState | ... | heze.BeaconState` in each signature), so a
`when typeof(state).kind` branch can pick a table at each read site. But nothing in the current code
keys on the fork: the readers share the one `const` array, the sum check is not fork-aware, and the
`eth/v1/config/spec` endpoint serves the single set
([NB rest_config_api.nim L396–408](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/rpc/rest_config_api.nim#L396-L408)).
As with Grandine's global table, replacing the constants with PQ's values would keep the sum check
green (15+26+15+0+8 = 64) while making every pre-upgrade epoch reward at the wrong weights, so the
check cannot catch the fork mistake either way.

### 2. Readers

Every production read of the weights at this pin:

- **Flag rewards and penalties** (epoch processing):
  `get_flag_index_reward` multiplies the base reward by the flag's weight and divides by
  `WEIGHT_DENOMINATOR`
  ([NB state_transition_epoch.nim L651–663](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L651-L663)).
  The combined flag-and-inactivity template reads `PARTICIPATION_FLAG_WEIGHTS[flag]` for the reward
  ([NB L709–717](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L709-L717))
  and for the penalty
  ([NB L718–721](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L718-L721)),
  folding the spec's `get_flag_index_deltas` and `get_inactivity_penalty_deltas` into one pass
  ([NB L737–785](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L737-L785),
  applied by
  [NB `process_rewards_and_penalties` L787–811](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L787-L811)).
- **Proposer reward for included attestations, paid inline at attestation processing**, where the
  spec pays it too. The Altair-through-Fulu form computes it from
  `PARTICIPATION_FLAG_WEIGHTS` and the proposer share of `WEIGHT_DENOMINATOR`
  ([NB beaconstate.nim L1303–1338](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/beaconstate.nim#L1303-L1338),
  called from
  [NB L1340–1419](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/beaconstate.nim#L1340-L1419)).
  The Gloas/Heze form (EIP-7732) inlines the same loop over `PARTICIPATION_FLAG_WEIGHTS`
  ([NB L1421–1497](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/beaconstate.nim#L1421-L1497),
  weight read at
  [NB L1450–1459](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/beaconstate.nim#L1450-L1459),
  denominator at
  [NB L1470–1474](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/beaconstate.nim#L1470-L1474)),
  and the same loop updates the Gloas builder-payment weight with participants' effective balances.
- **Payload attestations** pay nothing in the state transition
  ([NB state_transition_block.nim L712–733](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_block.nim#L712-L733)),
  as in Gloas; their only reward-adjacent effect is the builder-payment weight updated in the
  attestation loop above.
- **Sync rewards**:
  `get_participant_reward` derives the per-member reward from `SYNC_REWARD_WEIGHT` over
  `WEIGHT_DENOMINATOR`
  ([NB state_transition_block.nim L862–872](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_block.nim#L862-L872)),
  the proposer's share from `PROPOSER_WEIGHT`
  ([NB L875–876](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_block.nim#L875-L876)),
  paid per block by `process_sync_aggregate`
  ([NB L878–937](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_block.nim#L878-L937)).
- **Whistleblower**: the slashing proposer's share reads `PROPOSER_WEIGHT` over
  `WEIGHT_DENOMINATOR`
  ([NB beaconstate.nim L527–537](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/beaconstate.nim#L527-L537)).
  PQ keeps proposer weight 8, so this reader survives the upgrade unchanged.
- **Inactivity**: the score update is gated on the target flag and reads no weight
  ([NB state_transition_epoch.nim L1113–1165](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L1113-L1165));
  the weight-bearing half of inactivity is the flag penalties above.
- **Base reward**: `get_base_reward_per_increment` and `get_base_reward` read no weight constant but
  produce the quantity every weight multiplies
  ([NB beaconstate.nim L1141–1162](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/beaconstate.nim#L1141-L1162)),
  fed from the block's `get_total_active_balance` in every per-fork `process_block`
  (Heze at
  [NB state_transition_block.nim L2009–2013](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_block.nim#L2009-L2013)).
- **Rewards API**: the block endpoint re-runs the state transition and reports its per-operation
  rewards
  ([NB rest_rewards_api.nim L60–115](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/rpc/rest_rewards_api.nim#L60-L115));
  the sync-committee endpoint recomputes `get_participant_reward` from the same constant
  ([NB L210–215](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/rpc/rest_rewards_api.nim#L210-L215));
  the attestation endpoint calls `get_attestation_rewards`
  ([NB L316](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/rpc/rest_rewards_api.nim#L316)),
  whose ideal-reward template reads `PARTICIPATION_FLAG_WEIGHTS`
  ([NB state_transition_epoch.nim L1777–1789](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L1777-L1789)).
- **Light-client endpoints**: no weight read anywhere in the light client at this pin.
- **Config API**: serves the five weights and the denominator as single values on
  `eth/v1/config/spec`
  ([NB rest_config_api.nim L396–408](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/rpc/rest_config_api.nim#L396-L408)).
- **Offline tooling**: the validator-rewards report reads `PARTICIPATION_FLAG_WEIGHTS` for the
  maximum flag rewards
  ([NB ncli/ncli_common.nim L309–313](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/ncli/ncli_common.nim#L309-L313)).

### 3. Caches

What Nimbus caches that the weights or participation feed, how it is keyed, and when it is rebuilt:

- **Total active balance per epoch.** `StateCache.total_active_balance` is a table keyed by the
  state's current epoch
  ([NB datatypes/base.nim L431–432](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/datatypes/base.nim#L431-L432)),
  filled by `get_total_active_balance` from whichever state first asks for that epoch
  ([NB beaconstate.nim L1125–1138](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/beaconstate.nim#L1125-L1138)).
  Every per-block base reward reads it (§2), and `EpochRef.init` copies it into the per-epoch
  fork-choice object
  ([NB blockchain_dag.nim L717–719](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/consensus_object_pools/blockchain_dag.nim#L717-L719),
  stored at
  [NB block_pools_types.nim L340](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/consensus_object_pools/block_pools_types.nim#L340)).
  `loadStateCache` preloads the current and previous epoch's totals from those `EpochRef`s into a
  fresh cache
  ([NB blockchain_dag.nim L762–800](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/consensus_object_pools/blockchain_dag.nim#L762-L800),
  copy at
  [NB L789–792](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/consensus_object_pools/blockchain_dag.nim#L789-L792)).
  This is the cache two-totals analyses; the fork-boundary part is in §4.
- **Participation totals are always a fresh scan.** `ParticipatingBalances`
  ([NB base.nim L424–429](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/datatypes/base.nim#L424-L429))
  holds the previous epoch's per-flag balances, the current epoch's target votes and the current
  epoch's active total. Its only producer is `get_unslashed_participating_balances`, a full scan of
  the validators with inline `is_active_validator` checks over the state's participation flags
  ([NB state_transition_epoch.nim L175–226](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L175-L226)).
  The epoch transition refills `EpochInfo.balances` from a fresh scan at every `info.init`
  ([NB L1469–1494](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L1469-L1494)),
  and justification reads exactly that scan result
  ([NB `process_justification_and_finalization` L415–438](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L415-L438)).
  Nimbus has no progressive-balance accumulator that survives across epochs.
- **The cached participation totals are advisory.** A small LRU of eight
  `CachedParticipatingBalances`, keyed by block, is filled at block clearance and at fork-choice
  bootstrap from `compute_unrealized_finality`, which computes the same scan
  ([NB block_pools_types.nim L255](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/consensus_object_pools/block_pools_types.nim#L255),
  [NB block_clearance.nim L145–149](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/consensus_object_pools/block_clearance.nim#L145-L149),
  [NB attestation_pool.nim L182–186](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/consensus_object_pools/attestation_pool.nim#L182-L186),
  [NB state_transition_epoch.nim L441–463](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L441-L463)).
  `loadStateCache` copies the matching block's value into `StateCache.participating`
  ([NB base.nim L440](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/datatypes/base.nim#L440),
  [NB blockchain_dag.nim L813–816](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/consensus_object_pools/blockchain_dag.nim#L813-L816)),
  and `EpochInfo.init` only cross-checks it against the fresh scan when the cached slot is the
  state's latest block header slot, logging a warning and counting an internal error on mismatch
  ([NB state_transition_epoch.nim L1481–1489](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L1481-L1489)).
  No reward, penalty or justification value is ever taken from the cache; the cache prunes by epoch
  ([NB base.nim L1063–1067](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/datatypes/base.nim#L1063-L1067)).
  So unlike Lighthouse's or Teku's totals caches, Nimbus's cannot carry a Heze total into F's
  processing as a value.
- **Eligibility flags in the scan's per-validator records** are set from the fork-blind
  `is_eligible_validator(validator, previous_epoch)`: active, or slashed and not yet withdrawable
  ([NB state_transition_epoch.nim L162–166](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L162-L166),
  set in
  [NB L1489–1494](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L1489-L1494),
  gating the delta loop at
  [NB L755–758](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L755-L758)).
  This is participation-adjacent state rebuilt per transition, and it is where Nimbus's divergence
  lives (§4).
- **Sync committee indices** are cached per period in `StateCache.sync_committees`
  ([NB base.nim L439](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/datatypes/base.nim#L431-L441)),
  read by `process_sync_aggregate` to map bits to validator indices
  ([NB state_transition_block.nim L925–930](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_block.nim#L925-L930)).
  The sync committee is removed at F
  ([S fork.md L564–567](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L564-L567)),
  so the cache and its readers go with the sync path.

### 4. Crossing the upgrade as written

**Which weights the code would use.** One set, compiled in: 14/26/14, sync 2, proposer 8, at every
epoch on both sides of the fork, because nothing in the code selects by fork (§1). Whichever single
set a port bakes in, one side of the fork is rewarded at the wrong weights unless the read sites
become fork-keyed.

**The end of F, processing F−1's flags.** The upgrade carries both participation lists
([S fork.md L556–557](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L556-L557))
and writes F−1's attesting set empty
([S fork.md L477–493](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L477-L493)).
The spec pays nothing for F−1 because every participation reader flows through
`get_active_validator_indices`, which PQ redefines as the attesting set
([S L1357–1368](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1357-L1368)):
the inherited `get_unslashed_participating_indices` iterates it
([S altair L397–414](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L397-L414)),
so F−1's participants are the empty set, and PQ's eligibility leaves only slashed validators
([S L1371–1382](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1371-L1382)).

Nimbus has neither the redefinition nor the set. Its scan reads the state's previous-epoch
participation flags for every fork-blind active validator
([NB state_transition_epoch.nim L200–208](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L200-L208),
flags at
[NB L203](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L203),
eligibility at
[NB L162–166](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L162-L166)).
As written at the end of F it therefore:

- **pays F−1's Heze participants** for source, target and head at 14/26/14 over the active-stake
  denominator, where the spec pays nothing (§2, flag rewards). With F−1 fully participating, this
  is a full epoch of rewards the spec does not pay, at the wrong weights besides.
- **charges every other active validator** F−1's source and target penalties
  ([NB L718–721](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L718-L721))
  and an inactivity-score increase
  ([NB L1113–1137](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L1113-L1137)),
  where the spec penalizes only slashed validators, whose inactivity scores alone move at the pin
  ([S L1371–1382](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1371-L1382)).
- **counts the carried F−1 target votes toward justification**: the scan's previous-epoch target
  total
  ([NB L213–215](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L213-L215))
  feeds `process_justification_and_finalization`
  ([NB L415–438](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L415-L438)),
  so with F−1 attested by two thirds of Heze's stake, Nimbus justifies F−1's checkpoint at the end
  of F where the spec's previous target balance is the empty set's floor. This is the split the
  flag reset's commit message describes, in Nimbus's own code.

The same scan feeds fork choice's unrealized justification at every block
([NB L441–463](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L441-L463)),
so F's blocks carry the same divergence into the fork-choice checkpoints; the fork-choice half is
the [Nimbus review](../reviews/2026-12-11-nimbus-client-review.md) §2's, and this is its
reward-weight side.

**F's first blocks.** Three things happen, two of them right:

- **The base reward matches.** The block's `total_active_balance` for F is computed from the
  upgraded state with the fork-blind active predicate, which is exactly all active stake, and the
  spec's `get_base_reward_per_increment` takes `get_total_active_stake`
  ([S L1549–1561](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1549-L1561)).
  The per-epoch cache keys F's entry under F, computed from the upgraded state, so no Heze value is
  reused (§3). Nimbus has no table sized by the maximum effective balance here, and
  `WEIGHT_DENOMINATOR` is unchanged, so the two-totals overflow analysis for the orbit scale does
  not change at this boundary.
- **The proposer's inclusion reward is at the wrong weights and misses the orbit scale.** Nimbus
  pays inline at attestation processing from the compiled set over the plain base reward
  ([NB beaconstate.nim L1421–1497](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/beaconstate.nim#L1421-L1497),
  base reward fed at
  [NB state_transition_block.nim L2009–2013](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_block.nim#L2009-L2013));
  the spec pays 15/26/15 with orbit members' base reward scaled by
  `orbit_candidate_count // len(orbit)` of the target epoch's attesting set
  ([S L1563–1584](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1563-L1584),
  applied at
  [S L2506–2510](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2506-L2510)).
  The missing orbit scaling is the general attesting-set port gap, not only a boundary case; it
  shows from F's first attestation on.
- **The flag rewards' denominator family changes under the port.** Nimbus divides by the scan's
  current-epoch active increments
  ([NB state_transition_epoch.nim L673–676](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L673-L676),
  [NB L755–763](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L755-L763));
  the spec divides by the previous epoch's attesting-set stake
  ([S L1930–1936](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1930-L1936)).
  At the end of F the spec's denominator is the empty set's, with no payers, so the boundary
  divergence is the carried-flags trap above; from F+1 on the two differ whenever a slashed
  validator is still active, which is the set port two-totals and the Nimbus review describe.

**Sync.** Heze blocks carry `sync_aggregate`, and Nimbus pays sync rewards per block from
`SYNC_REWARD_WEIGHT = 2` (§2). PQ removes the sync committee from the state and the field from the
block ([S fork.md L564–567](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L564-L567))
and sets `SYNC_REWARD_WEIGHT = 0`
([S L412](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L412)).
As written the path has nothing to pay on at F; setting the constant alone would zero the rewards
while leaving dead code, and the rewards API's sync endpoint would still report a nonzero per-member
reward for a PQ block from the same constants (§2). The port removes the path, as the Nimbus
review's light-client and sync removal already requires.

**Would it match the spec at the pin?** No, in three ways: the carried flags pay and justify F−1
and penalize the active set at the end of F; F's proposer rewards use the wrong set and no orbit
scale from F's first block on; and the flag-reward denominators need the attesting-set totals
Nimbus does not have. The cached totals themselves (§3) carry no consensus value across the
upgrade: the trap is in the state's carried flags read by fork-blind predicates, not in a cache.

### 5. The two trial layers against these traps

**The flag reset** ([C fork.md L566–572](https://github.com/ethlabs-org/consensus-specs/blob/d0cc183d3846ecb6f837dec39c45974d62328039/specs/_features/pq/fork.md#L566-L572))
zeroes both participation lists in `upgrade_to_pq`. For Nimbus's state transition it removes the
reward and justification half of the end-of-F trap by state surgery alone: the scan reads the
state's flags
([NB state_transition_epoch.nim L203](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L203)),
so with them zeroed no F−1 participant is paid and no F−1 target vote is counted, the same outcome
the spec reaches through the empty attesting set. It does **not** remove the penalty half: with the
flags zeroed, every active validator still takes F−1's source and target penalties
([NB L718–721](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L718-L721))
and an inactivity-score increase
([NB L1113–1137](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L1113-L1137)),
because Nimbus's eligibility is the fork-blind active set
([NB L162–166](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L162-L166)),
not the spec's attesting-set-or-slashed
([S L1371–1382](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1371-L1382)).
That half comes from the predicate, not from the flags. The Grandine survey reaches the same
conclusion for Grandine's inline eligibility
([grandine-reward-weights](../reviews/2026-12-11-grandine-reward-weights.md) §5).

**The skip layer** ([K L1925–1928](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1925-L1928),
[K L1955–1957](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1955-L1957),
[K L1985–1989](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1985-L1989))
contains the reset and, at the end of F, weighs justification with both target balances at zero
while the bits and checkpoints rotate, and returns early from `process_inactivity_updates` and
`process_rewards_and_penalties`. For Nimbus it is the only one of the two that also removes the
penalty half, because an early return skips the penalty and inactivity loops entirely — but only
for a port that implements the two gated returns; no state surgery produces it, since the flags are
already zeroed beneath it and the penalty half does not read them. Nimbus's `process_epoch` runs
justification, inactivity and rewards as one fixed sequence
([NB state_transition_epoch.nim L1651–1698](https://github.com/status-im/nimbus-eth2/blob/a52531b974efcf37b7286b0c20cca2c171e82e75/beacon_chain/spec/state_transition_epoch.nim#L1651-L1698)),
so the port adds the fork gate at the top of the three calls, the same shape as the genesis-epoch
returns both the spec and Nimbus already carry.

Net for #215: the reset is necessary and closes the payment and justification split for Nimbus
without any client change; the skip layer is what makes the end of F fully match for a client that
has not yet ported eligibility to attesting-set membership, at the cost of one fork-conditional in
the epoch transition. Whichever trial the owners take, Nimbus still needs the eligibility port for
F+1 on, because outside the boundary the spec pays and penalizes only the attesting set's members,
so the skip's value is confined to the boundary epoch.

## Not checked

- No Nimbus build or run; every result here is by reading. The two-totals record ran a Nimbus port
  on a Heze state; nothing here does.
- The validator client: XMSS leaf records, keystores, slashing protection, doppelganger detection.
- The fork-choice weight rules beyond the unrealized-justification note (the Nimbus review §2 covers
  them at the earlier pin), and Nimbus's weak-subjectivity computation against PQ's
  weak-subjectivity.md.
- The `pq-devnet-2` branch (upstream's leanVM design), which keeps `TIMELY_SOURCE_WEIGHT = 14` and
  is not pq-orbit; the REST duties endpoints beyond the config and rewards endpoints; era files and
  database migrations.
- Whether the `participating` cross-check's warning would fire at the upgrade in a replay that
  reuses a cached state; it is advisory either way.
