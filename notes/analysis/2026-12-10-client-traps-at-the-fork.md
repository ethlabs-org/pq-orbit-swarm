---
kind: analysis
title: Every client we checked falls into at least one fork-boundary cache trap; the spec now forbids them, but several still rest on ports and missing vectors
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethlabs-org/consensus-specs@60cdd0746c5dbd74445d844ad7cb7a36bfa29e7e, ethlabs-org/consensus-specs@55b1cd6c34f451bc3dd67c121ceb1e6bb2e34495, ethlabs-org/consensus-specs@61d4f90e900b4efb9ff7a974cc2b4562dc2caa19, ethereum/consensus-specs#5982, ethlabs-org/consensus-specs@0c2ecc6513d2cfeec3960a028f5cef73239fa1ba, ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667, ethlabs-org/consensus-specs@d14f5c96ac9b659306aee9c540611f8b212db3f1, ethlabs-org/consensus-specs@01c5c89433cd1c4602b5d08104ece6adb996987a, ethlabs-org/consensus-specs@d0cc96123afd6f0131273f3e3a13f0a11f356f47, ethlabs-org/consensus-specs@d7bf14425f2fdc3c8660312a5f0c42647027f1e9, ethlabs-org/consensus-specs@7375a227c76fa2525539797b29e61cf09c8181b7, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-seed-domain-trial@b1e328501a1cb085a8d5e756279338c0c27623cb, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-ptc-ignore-trial@eeb82d268fb0b997e6d9062919939393419ca825, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-bid-guard-trial@d22bb16f49902d10647f39affff4d4b92618ca72, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-skip-end-of-f-trial@3655bbb23a9c6426925aa6dafbef6f749e7f1f54, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, ethlabs-org/consensus-specs@f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef
updated: 2026-12-11
---

## Question

Which mistakes are client teams likely to make when they implement pq-orbit, above all at the upgrade
epoch? For each: which public clients have the code pattern today, what the spec at 30c8fc45e says
about it or which test catches it, and what risk is left. And is any client blocked?

Throughout, **F** is the upgrade epoch (`PQ_FORK_EPOCH`). F−1 is the last Heze epoch.

## Method

- **Code reading** of the six consensus clients at pinned public commits: Lighthouse `unstable`
  [`2f46963ef2`](https://github.com/sigp/lighthouse/tree/2f46963ef22f2847267dda7e6ea431b0918d9ec1),
  Prysm `develop`
  [`500a96304f`](https://github.com/OffchainLabs/prysm/tree/500a96304fb65f5e6e9be32502d50d35311cc6bd),
  Teku `master`
  [`d41be81a0c`](https://github.com/Consensys/teku/tree/d41be81a0c2c72fe34777aa67e05834d934f95ee),
  Lodestar `v2.0.0`
  [`edba9f746c`](https://github.com/ChainSafe/lodestar/tree/edba9f746c83bb6612595b38602893f66fcfec3c),
  Nimbus `v26.12.0`
  [`51b25eb399`](https://github.com/status-im/nimbus-eth2/tree/51b25eb399f41c94937527c93669affba5664332),
  Grandine `3.0.0-rc.5`
  [`bfbabc40dc`](https://github.com/grandinetech/grandine/tree/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1),
  plus each team's `pq-devnet-2` branch (upstream's leanVM design) for existing XMSS work.
- **Runs.** No client has a pq-orbit fork, so for the fork-boundary cache traps we ran each client's
  own Gloas → Heze fork as a stand-in, with a test-only hook in its upgrade function that turns the
  upgraded state into a pq-orbit-like one (validators outside the attesting set exited at F, the PTC
  window cut to 128). We then imported blocks through F−1 and sent correctly signed attestations for
  F's first slot through each client's real gossip validation. Lighthouse, Prysm, Lodestar, Teku and
  Grandine were run; Nimbus was run for the block-import failure and emulated for the rest.
- **Spec.** The runs were against earlier versions of the spec (2026-12-08 to 2026-12-10). Every
  statement below about the spec was rechecked by reading
  [fork.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/fork.md),
  [beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md),
  [p2p-interface.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/p2p-interface.md),
  [validator.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/validator.md)
  and the `test/pq` directory at 30c8fc45e.
- Client line references are at the pins above and may have moved since.

## Result

**No client is blocked.** Every team has, or can bind, a leanXMSS library, and nothing in pq-orbit
fights a client's architecture. The risk sits at the upgrade boundary: **all six clients, unported,
serve Heze's committees for epoch F**, each by a different path, and accept wrong attestations while
rejecting correct ones. The spec now states the rule that forbids this, but no client test runner
exercises it yet.

### Why the boundary is hard

In steady state the attesting set of epoch E is fixed at the end of E−2, together with its seed, so
caches keyed by (epoch, dependent root) stay correct. The upgrade breaks that once: `upgrade_to_pq`
empties the attesting set of F−1 and computes those of F and F+1 from the state at the start of F,
after their seeds and dependent roots were fixed. That state carries every registration, slashing and
balance change of F−1. So F's committees depend on the last block of F−1, while every client's cache
key, and the beacon API's `dependent_root`, point at the end of F−2.

### The traps

**1. Committee and shuffling caches filled from a Heze state for epochs ≥ F.**
- *Found in all six.* Lighthouse's state-advance timer and block import insert F's shuffling during
  F−1 under (F, block at the end of F−2), and later imports skip the insert because the key exists
  ([`beacon_chain.rs` L5232–5256](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/beacon_node/beacon_chain/src/beacon_chain.rs#L5232-L5256)).
  Lodestar's `ShufflingCache.processState` does the same. Prysm keys committees and the active count
  by seed alone
  ([`cache/committee.go` L254–260](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/cache/committee.go#L254-L260)),
  and F's seed is the same in Heze and upgraded states. Teku's attestation-state selector uses the
  pre-fork head. Grandine's per-state cache is filled from pre-fork states and moved through the
  upgrade. Nimbus pre-heats a `ShufflingRef` from its Heze head.
- *Measured.* At F's first slot, unported clients accepted 0–3 of 20–80 correct attestations and
  nearly all attestations from Heze's committees, many from validators outside the attesting set.
  Prysm and Grandine stayed wrong after F's first block; Prysm also rejected F's second block, and
  Nimbus rejected F's first block (its cached shuffling gave a total of 8,192 ETH instead of 5,120,
  so its state root differed). A Lodestar node restarted during F−1 served the same Heze committees:
  a restarted Lodestar starts from the last finalized state it archived, which is before F, and
  range-syncs through F−1 like a running node. The restarts that do split Lodestar nodes are in trap 5.
- *Spec.* fork.md: the committees of F−1, F and F+1 "change at the upgrade, after their seeds are
  fixed, so duties, committees and committee caches for them must be computed from the upgraded
  state". validator.md: a client drops every shuffling, committee and proposer lookahead it computed
  for these epochs before the upgrade, "whatever key it cached them under".
- *Fixes that worked* each needed two halves: no pre-fork insert for epochs ≥ F, and miss paths that
  advance the head state through the upgrade (Lighthouse +19/−2 lines, Lodestar +36/−7). Either half
  alone failed.
- *Remaining risk.* High until ports land. No vector exercises it: client `fork_choice` runners take
  one fork per store, and Lighthouse's runner bypasses its cache. A `gossip_validation` vector with
  fork metadata would, but that format does not exist. An attester seed domain that changes F's seed
  closes Prysm's version with no port (run), as long as the domain follows the fork of the state
  doing the computing; it is on a public trial branch
  (`pq-fast/gloas-min-ring-v3-seed-domain-trial`), not in the spec, and does not help the
  root-keyed caches.

**2. Seed-keyed caches outside the upgrade.**
- *Found in* Prysm (committees and active count by seed).
- Two equivocating blocks in epoch E−2 share a RANDAO reveal, because reveals are VRF proofs, so they
  share the seed of epoch E. If one carries a slashing, the attesting set of E differs between the two
  branches under one seed.
- *Spec.* The note on `process_attesting_set_update` at 30c8fc45e still says that "caches keyed by the
  seed or the dependent root stay correct". By our reading the seed half is false; see Open questions.
- *Remaining risk.* A split after an equivocation with a slashing. No vector: one needs two fork-choice
  branches with one seed.

**3. Proposer lookahead and PTC computed from the wrong state.**
- *Found in* Prysm: its upgrade-time lookahead (`InitializeProposerLookahead`, as at Fulu) reads the
  seed-keyed cache, gives F's slots to Heze's proposers, and rejects F's first block (run). Lighthouse's
  lookahead must bypass its cached proposer indices. Lighthouse's node and Lodestar's JS path hold a
  512-member PTC view for F and F+1 if they keep Heze's caches.
- *Spec.* The upgrade recomputes the proposer lookahead of F and F+1 from the upgraded state with the
  same seeds, so only registered validators propose. It keeps Heze's PTC window, each committee cut to
  its first 128 members (`test_fork_ptc_window_matches_smaller_selection`,
  `test_fork_proposers_are_registered`). The PTC gossip check REJECTs a non-member.
- *Remaining risk.* A node with a stale 512 view forwards votes its peers REJECT, so it loses peer
  score and mesh links during F and F+1. An IGNORE for votes cut from Heze's window would make a stale
  view cost only the stale votes; it is on a public trial branch
  (`pq-fast/gloas-min-ring-v3-ptc-ignore-trial`), not in the spec.

**4. Two notions of "active".**
- *Found in all six.* Each client has one "active" predicate behind 16–50 call sites, some inline
  (Prysm recomputes activity from epochs in `state/stateutil/unrealized_justification.go`). pq-orbit
  needs two meanings: committees, totals, churn and fork-choice weights need the attesting set, while
  proposing, ejection, exits and the sweep need every active validator.
- *Spec.* Instead of naming the two sets apart, the spec keeps the inherited name and redefines
  `get_active_validator_indices` to return the attesting set (core and orbit), so every inherited
  caller that weighs votes or totals stake gets the attesting set without edits. `is_active_validator`
  keeps its meaning. Only the base reward reads all active stake, through a new `get_total_active_stake`.
- *Remaining risk.* The redefinition helps only callers of the accessor. In Lighthouse 25 of 40
  "active" sites are predicate calls the accessor does not reach. Each missed site is a consensus
  split. Every client derives its base reward from the one total its churn reads, so a port that keeps one total diverges from the spec at F's first block with attestations; see [two-totals-at-the-fork](2026-12-10-two-totals-at-the-fork.md).

**5. Carried totals and participation at the end of F.**
- *Found in* Teku (progressive totals carried through the upgrade), Lighthouse (progressive-balances
  cache), Prysm (counts F−1 flags through validator records), Lodestar (epoch cache for F set during
  F−1 and kept by the upgrade), Nimbus (its node's `loadStateCache`). Grandine reaches no reader as it
  stands. Run in Teku, Lighthouse and Prysm: counting Heze's F−1 target votes against the attesting
  set justified F−1 and finalized F−2 where the spec does not, a consensus split.
- *Spec.* The upgrade writes an empty attesting set for F−1; Heze's F−1 votes count only in Heze's
  own processing of F−1. fork.md: at the end of F no validator is rewarded for F−1. The participation
  lists are carried, not zeroed.
- *Lodestar (run): one cached total, read first by block rewards.* Lodestar's epoch cache holds one
  total active balance, set in `afterProcessEpoch` at the end of each epoch, and derives the base reward
  per increment and the sync rewards from it
  ([`epochCache.ts` L697–716](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/cache/epochCache.ts#L697-L716)).
  Unported, the cache for F is set at the end of F−1 from Heze's active set (S) and kept by the upgrade;
  a node that builds its state for F from bytes inside F builds a fresh cache from the upgraded records
  (T). We ran real `lodestar dev` nodes peered on one chain (minimal preset, 64 validators, mock EL,
  4 s slots, F = 4, validators 32–63 exited at F, so S = 2,048 ETH and T = 1,024 ETH), on the JS and
  native state transitions, with trap 1's fix applied so that only the total differed. Every Lodestar
  result below held on both paths.
  - *A restart during F does not split.* Lodestar starts from the last finalized state it archived at
    shutdown
    ([`initBeaconState.ts` L64–83](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/cli/src/cmds/beacon/initBeaconState.ts#L64-L83),
    [`archiveStore.ts` L184–186](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/beacon-node/src/chain/archiveStore/archiveStore.ts#L184-L186)),
    at best F−2 during F, crosses F−1's end again and carries S like the running node. Restarts in
    F−1 and in F, a sync from genesis and a checkpoint sync during F all held every block of the
    running node.
  - *A node whose state for F is built inside F rejects the running node's next block.* Three starts
    do this: a restart from the database once the finalized checkpoint is F (from F+2 on; one epoch
    with finality on time), a checkpoint sync from that checkpoint, and a start from an unfinalized
    state in F (`--unsafeCheckpointState`). Each rejected the next block with
    `BLOCK_ERROR_INVALID_STATE_ROOT` (slot 33 after an anchor at slot 32, slot 35 after an anchor at
    34), stayed at its anchor reporting it was syncing, and its validators went silent; no block was
    ever built on its side. Replaying each of the six rejected blocks from the node's own pre-state
    with only the total and the rewards derived from it set from S gives the block's `state_root`
    exactly, and only `balances` differ: 30 or 31 entries, each sync-committee position by 3,275 gwei
    and the proposer by 0.00027 ETH. The end of F would split the same nodes at the first block after
    it (one of three queued top-ups applied instead of three), but block rewards stop them first.
  - *An unported node that crosses F−1's end splits from ported nodes in both directions.* With
    unported nodes and ported ones (cache rebuilt after the upgrade) on one chain, ported nodes
    rejected an unported proposer's F slot-32 block, and unported nodes rejected a ported proposer's,
    both with `INVALID_STATE_ROOT`; the rejecting node stayed at slot 31. A restart does not rescue
    the unported node: it never finalized F, so it starts again from F−2 and rejects slot 32 again.
    An unported node checkpoint-synced from F never runs the transition from F−1 and agreed with the
    ported nodes (they accepted all 12 of its blocks). In the replay, T's values give the ported root
    and S's the unported one; slot 32 also needs `baseRewardPerIncrementPrevEpoch`, which prices
    F−1's last attestations
    ([`processAttestationsAltair.ts` L147](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/block/processAttestationsAltair.ts#L147)).
  - *A correct Lodestar port needs two totals.* On pq-orbit the base reward per increment reads all
    active stake
    ([`get_base_reward_per_increment`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1672-L1687),
    [`get_total_active_stake`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1404-L1423)),
    which is S, while churn and every other reader of `get_total_active_balance` read the attesting
    set
    ([`get_active_validator_indices`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1349-L1364)),
    which is T, and `process_sync_aggregate` is removed
    ([`process_block`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L2228-L2243)).
    The Heze stand-in cannot express this, since there every active validator outside the attesting
    set is exited. We replayed a spec-built chain (64 validators, an attesting set of 32, so the same S
    and T) on the pyspec at an earlier pq-orbit commit,
    [`5c48443ea`](https://github.com/ethlabs-org/consensus-specs/commit/5c48443ea9f3a719d3affd6e0233569c3c89e5fc),
    with Lodestar's values put into the spec. The carried values (S everywhere) match every block of
    F and diverge at slot 40, the first block after the end of F, on deposit churn. The fresh values
    (T everywhere, the base reward derived from it) diverge at slot 33, the first block with
    attestations, on the proposer's reward alone. So on a PQ chain, by inference, a Lodestar that
    rebuilds its one total after the upgrade, or a node anchored in F, would split from the spec one
    block into F, and an unported one at the end of F. We found no test at 2aef45d3d that names
    `get_total_active_stake` or checks a block reward when the two totals differ.
- *Remaining risk.* We found no emitted vector at 30c8fc45e that targets this.
  `test_fork_epoch_before_not_rewarded_for_attesting` asserts it in Python but emits only the upgrade.
  Transition vectors for the end-of-F readers of the total (ejections, slashings, deposits, builder
  quorum, core entry) were built and replayed in all six clients in our earlier work (each carried
  shape failed exactly the readers it reaches); they sit on the public trial branch
  `pq-fast/gloas-min-ring-v3-combined-trial`
  ([bc3da1f9e](https://github.com/ethlabs-org/consensus-specs/commit/bc3da1f9e931ef46b6aa9d6d42970265a7729ad9)),
  not in the spec's tests. Skipping
  justification weighting and rewards at the end of F (public trial branch
  `pq-fast/gloas-min-ring-v3-skip-end-of-f-trial`) removes the trap for Lighthouse and Prysm, but not
  for Teku, which carries its total every epoch. Rebuilding the total from the upgraded state is not enough: it fixes churn and breaks the base reward (same record).

**6. Effective-balance caps.**
- *Found in* Prysm (`MaxEffectiveBalanceElectra` hard-coded in effective-balance updates, proposer
  selection and the PTC), Lodestar, Nimbus and Grandine (the same threshold in balance-weighted
  selection). Lodestar's Zig state transition also sizes reward and slashing tables at 2,049 entries
  and would panic, halting every Lodestar node, once a validator above 2,048 ETH attests. Lodestar's
  hysteresis guard compares against a fixed limit and would mis-handle a stored cap. Also found by running the pq test states that hold a validator above 2,048 ETH through each client: Lighthouse's precomputed base rewards stop at 2,048 ETH (`into_epoch_cache`, [state_processing epoch_cache.rs L83–123](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/epoch_cache.rs#L83-L123)), so an 8,192 ETH validator fails with `EffectiveBalanceOutOfBounds` ([types epoch_cache.rs L130–145](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/types/src/state/epoch_cache.rs#L130-L145)). Teku, Prysm, Nimbus and Grandine keep 2,048 ETH as the maximum effective balance. Teku's and Prysm's effective-balance updates cut an 8,192 ETH validator to 2,048 ETH (Teku [`processEffectiveBalanceUpdates`, EpochProcessorElectra.java L149–180](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/electra/statetransition/epoch/EpochProcessorElectra.java#L149-L180) with its limit from [`getMaxEffectiveBalance`, MiscHelpersElectra.java L110–113](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/electra/helpers/MiscHelpersElectra.java#L110-L113); Prysm [effective_balance_updates.go L47–49](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/electra/effective_balance_updates.go#L47-L49)). Nimbus's and Grandine's `get_max_effective_balance` returns 2,048 ETH where the credentials store 8,192 (Nimbus [beaconstate.nim L62–68](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/beaconstate.nim#L62-L68), Grandine [misc.rs L872–877](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/helper_functions/src/misc.rs#L872-L877)). All four also keep 2,048 ETH as the threshold of the balance-weighted proposer selection (Teku [`computeBalanceWeightedSelection`, MiscHelpersGloas.java L157–184](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/helpers/MiscHelpersGloas.java#L157-L184), Prysm [`ComputeProposerIndex`, validators.go L346](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/helpers/validators.go#L346), Nimbus [`compute_balance_weighted_selection`, validator.nim L466–505](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/validator.nim#L466-L505), Grandine [misc.rs L958–1005](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/helper_functions/src/misc.rs#L958-L1005)), so the epoch's proposers differ from the spec's in every such state: 2 to 6 of 8 in Nimbus and Grandine, and some of the 8 in each of the six states run in Teku and Prysm. The existing 8,192 ETH tests catch all of them. Not measured: the payload timeliness committee, which uses the same threshold by reading.
- *Spec.* `compute_balance_weighted_selection` uses `MAX_EFFECTIVE_BALANCE_PQ`;
  `get_max_effective_balance` reads a stored cap (2,048–8,192 ETH) from 0x02 credentials. Vectors:
  `test_transition_merged_target_above_electra_cap_attests` and
  `test_stored_cap_below_effective_balance`. See [maxeb-8192](2026-12-10-maxeb-8192.md).
- *Remaining risk.* Low once those vectors run; we did not confirm that the transition vector fails
  under the wrong selection threshold specifically.

**7. The core-entry budget read from a start-of-epoch total.**
- *Found in* Lighthouse (the total errors after effective-balance updates until re-keyed) and Prysm
  (a balance cache keyed at the start of the epoch can return the old total).
- *Spec.* `process_attesting_set_update` runs after `process_effective_balance_updates`, and the entry
  budget (half the consolidation churn) reads the total after those updates.
- *Remaining risk.* We found no vector at 30c8fc45e that pins the order; one was built in our earlier
  work (core validators step down in the epoch, expecting the post-update total).

**8. Gossip validation of attestations.**
- *Found in* Prysm (committee count from the head state before the epoch checks, committees from the
  target state) and Lighthouse (fast confirmation reads two epochs back).
- *Spec.* A state holds only three attesting sets, and `get_attesting_set` asserts on any other epoch
  (`test_read_outside_held_epochs_fails`). Gossip now runs the epoch checks before reading any
  committee, reads committees from the head state processed to the target epoch, and IGNOREs a target
  two epochs before the head state's, which clock disparity admits at an epoch start (three networking
  tests). Proposers re-verify each signature in the block's pre-state in `compute_block_attestations`,
  since gossip checked it against another state.
- *Remaining risk.* Medium. Ports that keep reading the voted block's state across F read Heze sets.

**9. Signature counting.**
- *Spec.* A block carries at most 1,024 attestation signatures, counting set aggregation bits of its
  attestations plus both indexed attestations of its attester slashings (`get_attestation_signature_count`).
  No SSZ type bounds this count, so it is checked after decoding, on gossip and in `process_operations`.
  Vectors: `test_attestation_signatures_at_limit` and `test_invalid_attestation_signatures_over_limit`
  (minimal, 128).
- *Found in* Lighthouse: its packing knows only the 8-attestation limit, not a signature budget shared
  with slashings.
- *Remaining risk.* We found no block vector at 30c8fc45e where slashing signatures push a block over
  the cap. See [networking-and-block-limits](2026-12-10-networking-and-block-limits.md).
- *Since [`55b1cd6c3`](https://github.com/ethlabs-org/consensus-specs/commit/55b1cd6c34f451bc3dd67c121ceb1e6bb2e34495):* a second count, at most 128 attester-slashing signatures and 64 attester slashings, and
  `has_valid_signature_counts`, which block processing asserts and `beacon_block` gossip checks; a port's
  packing needs both budgets, slashings first. Since [`60cdd0746`](https://github.com/ethlabs-org/consensus-specs/commit/60cdd0746c5dbd74445d844ad7cb7a36bfa29e7e) the tests include a block whose slashings carry one
  signature over the slashing limit, and an `attester_slashing` gossip case one over the limit at the preset's own
  values (with one at the limit accepted), so an off-by-one check, or a topic that reads the attestation limit
  instead, fails a test.

**10. XMSS-named validators in pubkey caches.**
- *Found in* Lodestar (eager decompression) and Nimbus (assert at import and startup), which halt on a
  deposit named by `XMSS_DEPOSIT_PREFIX` and a key, since it is not a BLS key. Lighthouse's pubkey
  cache rejects it as an invalid BLS key and stops importing blocks. Grandine is safe (lazy, keyed by
  bytes).
- *Spec.* `test_xmss_named_deposit_then_blocks`. Also: Lodestar's and Nimbus's `pq-devnet-2` keep a
  global index-to-XMSS-key cache, which is wrong when two branches carry different registrations, as
  fork.md accepts.
- *Re-checked for the current key model* ([`61d4f90e9`](https://github.com/ethlabs-org/consensus-specs/commit/61d4f90e900b4efb9ff7a974cc2b4562dc2caa19)), by reading, not run: the upgrade now
  writes the XMSS key, or a legacy key derived from the BLS key, into `Validator.pubkey` for every validator, and
  deposits name new validators by `XMSS_DEPOSIT_PREFIX` followed by the key. So the trap is wider than the runs above
  showed: a client whose validator pubkey cache assumes 48-byte BLS keys meets a 36-byte XMSS key for every validator
  from the upgrade on, not only for validators created by XMSS-named deposits. The fix is the same (key the cache by
  bytes, per fork).

**11. Epoch-F attester duties.** Validator clients fetch F's duties during F−1 and refetch only when
the dependent root changes, but F's duties depend on the last block of F−1. validator.md tells a
validator to compute its F attestation and proposer duties from the upgraded state, and to compute
F's proposals again if its head changes; it states no such rule for attester duties. The beacon
API's `dependent_root` is outside the consensus specs and has no such rule yet. Only Teku refetches on
a head event; Lodestar lacks a retry, and Grandine checks the head event's root.

**12. Builder bids for F through the Heze topic.** PQ gossip ignores proposer preferences for F, since
F's proposers are redrawn. But after an F−1 with no block, the two epochs share a dependent root, so a
BLS preference for an F slot sent on the Heze topic during F−1 lands in the same cache key that F's
bid check reads, so a bid paying the Heze-lookahead proposer's address
passes gossip, and F's real proposer can include it; nothing in the state transition checks the fee
recipient. By reading, five of six clients would include such a bid if it beat their own payload.
At 30c8fc45e, by our reading, the route is open; an IGNORE for bids of F is on a public trial branch
(`pq-fast/gloas-min-ring-v3-bid-guard-trial`), not in the spec. See
[upgrade-boundary](2026-12-10-upgrade-boundary.md).

**13. Fork-choice state at the boundary.** *Changed at
[f7dcb5cba](https://github.com/ethlabs-org/consensus-specs/commit/f7dcb5cbaa6ceaa4bd306b9b7a73e9f1e05b18ef), by
reading:* the spec no longer upgrades the store's states at F's first tick. Blocks from before F keep their Heze
states, and a justified checkpoint before F is read through `get_checkpoint_state` as its block's state processed
across the upgrade to F's first slot, cached under `(F, root)`. That is a PQ state at a PQ slot, so Teku's objection
below no longer applies. Lighthouse must still switch its justified balances at the upgrade, now to those of J's
block state processed to F, even though J does not change. Prysm's reading of the justified block's own state still
differs from the spec: while J < F that state is a Heze state with no core, where the spec reads it at F. No client
was rerun.
*The trap as it stood at 30c8fc45e:* Lighthouse holds justified balances, not states, and must
rebuild them at the upgrade tick. Teku dispatches logic and storage by slot and cannot persist a Heze
state upgraded at a non-fork epoch. Prysm reads justified balances from the justified block's state,
which lacks the next epoch's set when that epoch's first slot is empty; the spec reads the checkpoint
state. See [upgrade-boundary](2026-12-10-upgrade-boundary.md).

**14. Payload vote lists of two sizes in one store.** Fork choice judges a block's payload against
the length of that block's own vote list: `payload_timeliness` and `payload_data_availability` take
their threshold from `len(...)` ([Gloas fork-choice.md L327–367](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/gloas/fork-choice.md#L327-L367)),
and PQ's `has_payload_vote_margin` does the same ([pq fork-choice.md L482–497](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L482-L497)).
Heze's `on_block` makes lists of 512 and PQ's of `PTC_SIZE_PQ` = 32, and `upgrade_store_states` converts
states, not vote lists ([L349–366](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L349-L366)). So after the
upgrade the store holds F−1 blocks' lists at 512 next to F's at 32, and F's first proposer reads F−1's
last list once, in `should_extend_payload` ([L507](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork-choice.md#L507)).
*At f7dcb5cba `upgrade_store_states` is gone and the store converts nothing at the upgrade; the 512-entry lists of
F−1 blocks stay as before, so the trap is unchanged.*
- *Found in all six.* Each client takes one PTC size from its preset for every fork and computes the
  threshold from that constant, not from the block's list, so none can hold both sizes.
- *Run, Lighthouse and Lodestar* (each client's own fork-choice tables, driven with votes by position,
  against the spec's functions at 2aef45d3d): 13 of 28 results differ from the spec, always on the side
  of the fork the client is not set to. Built at 512, neither client ever calls an F payload timely, even
  with 32 of 32 votes for it (it needs more than 256). Set to 32, both misread F−1's votes: 20 or 200 of
  512 for the payload count as timely and extended, where the spec needs more than 256. Lighthouse calls
  17 of 512 against both timely and untimely, and Lodestar throws on every vote at positions 32–511
  (`notifyPtcMessages`, [protoArray.ts L789–790](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/fork-choice/src/protoArray/protoArray.ts#L789-L790)),
  so 300 of 512 for the payload reads as not timely. Lighthouse's three vote bitfields are a literal
  512 (`BitVector<U512>`, [proto_array.rs L152–167](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/proto_array/src/proto_array.rs#L152-L167))
  whatever the preset; its threshold is the preset's half ([eth_spec.rs L462–470](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/types/src/core/eth_spec.rs#L462-L470)),
  as is Lodestar's ([protoArray.ts L23–32](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/fork-choice/src/protoArray/protoArray.ts#L23-L32)).
- *By reading, Teku, Prysm, Nimbus and Grandine:* each reads F−1's votes with a threshold of 16 when set
  to 32. Teku takes `PTC_SIZE / 2` once from the Gloas config for every later fork
  ([SpecConfigGloas.java L71–77](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/config/SpecConfigGloas.java#L71-L77),
  stored in [ForkChoiceModelGloas.java L57–61](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/storage/src/main/java/tech/pegasys/teku/storage/protoarray/ForkChoiceModelGloas.java#L57-L61));
  its vote store is an unsized map, so only the threshold has to move. Prysm compares with
  `fieldparams.PTCSize/2` ([gloas.go L283–294](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/forkchoice/doubly-linked-tree/gloas.go#L283-L294))
  over three `Bitvector512` tables ([types.go L70–72](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/forkchoice/doubly-linked-tree/types.go#L70-L72)).
  Nimbus uses `PTC_SIZE div 2` ([gloas.nim L62–63](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/datatypes/gloas.nim#L62-L63),
  used in [fork_choice_epbs.nim L45–68](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/fork_choice/fork_choice_epbs.nim#L45-L68)).
  Grandine uses `Quot<PtcSize, U2>` ([preset.rs L688–690](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/types/src/preset.rs#L688-L690),
  used in [store.rs L1404](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/fork_choice_store/src/store.rs#L1404)
  and [L1434](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/fork_choice_store/src/store.rs#L1434)).
- No client implements PQ's `has_payload_vote_margin` yet.
- *Spec.* The spec's own tests pin its side: `test_pre_fork_votes_use_their_committee_threshold` and
  `test_fork_choice_pre_upgrade_payload_vote_margin` pass at minimal. A port needs a vote list sized per
  block by the fork of its slot, with the threshold and margin taken from that size.
- *Proposed spec fix, not decided (with the owners):* cut each stored vote list to its first
  `PTC_SIZE_PQ` entries at the upgrade, which matches the upgraded PTC window (`upgrade_to_pq` already
  keeps the first `PTC_SIZE_PQ` members of every `ptc_window` entry). Every list in the store would then
  have one length, and a client with a single preset size would read F−1's votes as the spec does.
- *Remaining risk.* High until ports land or the fix is decided: F's first proposer extends or skips
  F−1's last payload on a different count from the spec's. Nothing was run across a real fork, since no
  client has PQ containers.

### Per-client difficulty

Estimates are inferences by one reader per client, for one engineer who knows the codebase.

| Client | Blocker? | XMSS library and existing work | Estimate | Hardest parts |
| --- | --- | --- | --- | --- |
| Lighthouse | none | Spec-exact leanXMSS wrapper, VRF RANDAO, EIP-8205, 0x09 exits, XMSS keystores and leaf record on `pq-devnet-2`; library is research code (unpublished crate, panics) | 8–12 weeks on top of a Heze with EIP-8483 | caches carried through upgrades, fork-choice balances, op-pool packing |
| Prysm | none | `leanvm.org/go` (cgo), 26–43 µs a verify; a fast-path prototype already uses one subnet | 2–3 months | seed-keyed caches, two meanings of active, fork choice |
| Teku | none | `lean-pq` on Maven Central, 26.5 µs a verify; XMSS, VRF, leaf protection, PQ VC on `pq-devnet-2`; EIP-8483 on `hegota-devnet-0` | 6–10 weeks | slot-based dispatch at the boundary, carried totals |
| Lodestar | none found | `pq-devnet-2` (upstream design) | not estimated | one cached total where the spec has two (nodes anchored in F reject the next block; unported and ported nodes split at F), 2,049-entry tables, pubkey cache |
| Nimbus | none found | `pq-devnet-2` (upstream design) | not estimated | pre-heated shuffling (wrong state root at F), pubkey cache |
| Grandine | none found | `pq-devnet-2` reads keys from state (the safe model); no EIP-8483 | not estimated | cache moved through the upgrade |

Verification is cheap in every client measured: a full 1,024-signature block takes 27–59 ms on one
core (measured at older signature sizes). Every client must first implement Heze's EIP-8483
registrations, which only some have on branches.

## What it means for the spec

- The cache rule in fork.md and validator.md covers trap 1, but only as prose; the trap rests on
  ports until a gossip vector format with fork metadata exists.
- The redefinition of `get_active_validator_indices` removes most accessor edits but not inline
  predicates.
- Candidate changes that remove a trap at the source and exist as public trial branches, none adopted
  at 30c8fc45e: the attester and proposer seed domains (trap 1 for Prysm, trap 2), the PTC IGNORE
  guard (trap 3), the bid guard for F (trap 12), and skipping end-of-F weighting (trap 5, partly).
- Vectors that would catch remaining traps: the carried F−1 flags at the end of F, the end-of-F
  readers of the total, the entry budget's read order, and a block whose slashing signatures exceed
  the cap.

## Open questions

- The `process_attesting_set_update` note says seed-keyed caches stay correct. Should it be corrected,
  or should a seed domain or the set's root enter the seed? Mixing the set's root into the seed gives
  the last proposer of E−2 some control over committee placement.
- Will the beacon-APIs specify `dependent_root` for epoch F's duties?
- Should the consensus tests grow a cross-fork `gossip_validation` format, the only kind of vector that
  reaches the cache traps?
- Adopt any of the four trial branches above?
