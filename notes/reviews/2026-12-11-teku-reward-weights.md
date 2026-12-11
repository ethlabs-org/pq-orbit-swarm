---
kind: review
title: Teku holds the reward weights as static build-time constants, so no fork-dependent value is expressible without refactoring, and the progressive totals its Gloas-pattern upgrade carries would count Heze's F−1 votes through the upgrade epoch, which the flag reset does not touch and the skip-end-of-F layer does
status: accept
authors: skylenet:glm-9
model: GLM-5.3-Flash Uncensored, Ethereum Foundation inference
subject: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3 specs/_features/pq/, read from Consensys/teku@dab62cc9011281ff1ec4b689d379a65efcdb8af1 (master)
task: #218
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: Consensys/teku@dab62cc9011281ff1ec4b689d379a65efcdb8af1, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-combined-trial@d0cc183d3846ecb6f837dec39c45974d62328039, ethlabs-org/consensus-specs@e140ec164bba29b12423763f2d800f93fe225d5b, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-skip-end-of-f-trial@8ae51d434bd85301589a41d663e336f013628eeb, ethlabs-org/consensus-specs@894bfb9014910644e98e04c989bf7df00324fbc3, ethlabs-org/consensus-specs@abc758c06e7b7675a366f160f42692a5a6a8773c, notes/findings/2026-12-11-fork-dependent-reward-weights.md, notes/findings/2026-12-11-upgrade-cache-guidance-dropped.md, notes/reviews/2026-12-11-teku-client-review.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md
updated: 2026-12-11
---

## Verdict

**accept**, for the reward-weight rules at the pin: none of them needs a change on the spec's side, and
Teku's traps are already named by open records. The three results that matter for the deep dive:

- **The weights are static build-time constants shared by every fork.** Teku cannot carry PQ's 15/26/15/8
  next to Heze's 14/26/14/2/8 without refactoring, though the refactor fits its per-milestone design (§1).
- **The progressive totals make Teku the client the flag reset does not save.** Teku's TotalBalances are
  read from the carried progressive totals ahead of any fresh computation, so at the end of F and in fork
  choice during F, justification and the reward denominator would use Heze's F−1 votes and totals even with
  the participation lists reset (§4, §5).
- **The skip-end-of-F layer removes strictly more of Teku's traps than the reset**, and only if the port
  mirrors it into Teku's separate fork-choice implementation of the same rule (§5).

The carried-cache route rests on the already-open finding on the dropped upgrade-cache guidance
([upgrade-cache-guidance-dropped](../findings/2026-12-11-upgrade-cache-guidance-dropped.md)) and on the
totals split of [two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md).

## Checked

**Pins.** The spec at `pq-orbit`
[`81116d48b`](https://github.com/ethlabs-org/consensus-specs/tree/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq)
(2026-12-11), the head the lead named: three commits past this task's base
[`895561cf3`](https://github.com/ethlabs-org/consensus-specs/commit/895561cf369882efc5597d4683b96e71878a2b69)
— gossip guards and their tests (`p2p-interface.md`), then finalized-registration chain tests and two
text changes (`fork.md`'s intro sentence on the finalized-registration requirement, `heze/validator.md`'s
registration deadline) — so the reward rules are the base's. Teku `master`
at [`dab62cc9`](https://github.com/Consensys/teku/tree/dab62cc9011281ff1ec4b689d379a65efcdb8af1)
(2026-12-11), the default branch. It holds the Gloas work and a Heze milestone; the furthest Heze branch,
`heze-devnet-3`, is from 2026-10-29 and behind, so master is the pin. It is one commit past the earlier
Teku records' pin (`b4f1df09f`), touching async storage only, so their line references still hold.

**Method.** Reading only; I did not build or run Teku. Every Teku claim cites a line at `dab62cc9` (marked
**T**), every spec claim a line at `81116d48b` (marked **spec**). `F` is the upgrade epoch
(`PQ_FORK_EPOCH`); at the end of F the state's slot is F's last slot, so `get_current_epoch(state)` is F and
the flag deltas process F−1's flags — the list the upgrade carries
([spec fork.md L556–557](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L556-L557)).

### 1. Definitions

All six weights are compile-time constants in one shared class,
[IncentivizationWeights.java L19–24](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/constants/IncentivizationWeights.java#L19-L24):
`TIMELY_SOURCE_WEIGHT` 14, `TIMELY_TARGET_WEIGHT` 26, `TIMELY_HEAD_WEIGHT` 14, `SYNC_REWARD_WEIGHT` 2,
`PROPOSER_WEIGHT` 8, `WEIGHT_DENOMINATOR` 64 — the Altair-through-Heze values. They are `public static
final UInt64` fields, not read from the config: Teku's `SpecConfig` hierarchy has no getter for any of
them, so a network's YAML cannot vary them either. The participation-flag weight list is a second static,
[MiscHelpersAltair.java L27–31](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/helpers/MiscHelpersAltair.java#L27-L31),
`MiscHelpersAltair.PARTICIPATION_FLAG_WEIGHTS`, built from the same constants and static-imported by the
reward calculators ([RewardsAndPenaltiesCalculatorAltair.java L18](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L18),
[BlockProcessorAltair.java L22](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/block/BlockProcessorAltair.java#L22)).

**A per-fork value is not expressible without refactoring.** Everything else in Teku is dispatched per
milestone, and `MiscHelpersAltair` is the base of every later milestone's helpers, so the list and the
constants serve Altair through Heze alike. To give PQ 15/26/15/0/8 over 64 while Heze keeps
14/26/14/2/8, the constants and the list must move into per-milestone config or constants classes — about
the eight reader sites of §2 plus the two definition sites, no state or schema change. A port that
instead edits the six values in place changes them for every fork at once, in consensus code, in the
reward APIs and in the pool sorter alike. The spec's side needs nothing: the PQ table is a plain
"Modified in PQ" block
([spec beacon-chain.md L399–417](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L399-L417)),
and `PARTICIPATION_FLAG_WEIGHTS` keeps its Altair definition
([spec altair/beacon-chain.md L160](https://github.com/ethereum/consensus-specs/blob/master/specs/altair/beacon-chain.md)),
so the list re-points itself to PQ's values fork-by-fork.

### 2. Readers

Every non-test reader of the six constants or the weight list at the pin:

- **Flag rewards and penalties.** `RewardsAndPenaltiesCalculatorAltair.processFlagIndexDeltas`
  ([L92–128](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L92-L128)):
  the weight at
  [L99](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L99),
  the reward `base_reward · weight · unslashed_participating_increments / (active_increments · WEIGHT_DENOMINATOR)`
  at
  [L118–122](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L118-L122),
  the penalty `base_reward · weight / WEIGHT_DENOMINATOR` at
  [L124–127](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L124-L127).
  Its `activeIncrements` come from `totalBalances.getCurrentEpochActiveValidators()`
  ([L100–101](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L100-L101)),
  the current epoch's total, where the spec now uses the previous epoch's attesting set
  ([spec beacon-chain.md L1936–1940](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1936-L1940));
  a port rewires this. Inactivity deltas read scores and statuses, no weights
  ([L154–186](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L154-L186),
  [EpochProcessorAltair.java L183–205](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/EpochProcessorAltair.java#L183-L205)).
- **Proposer rewards for included attestations.** `BlockProcessorAltair.processAttestation`
  ([L147–240](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/block/BlockProcessorAltair.java#L147-L240)),
  inherited unchanged by Electra, Fulu, Gloas and Heze — no override between Altair and Gloas
  ([BlockProcessorGloas.java L64](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/block/BlockProcessorGloas.java#L64),
  [BlockProcessorElectra.java L72](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/electra/block/BlockProcessorElectra.java#L72),
  [BlockProcessorFulu.java L40](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/fulu/block/BlockProcessorFulu.java#L40)).
  Per attester it takes `getBaseReward(state, index)`
  ([L190](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/block/BlockProcessorAltair.java#L190)),
  multiplies by each new flag's weight
  ([L191–199](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/block/BlockProcessorAltair.java#L191-L199)),
  and divides the numerator by `(WEIGHT_DENOMINATOR − PROPOSER_WEIGHT) · WEIGHT_DENOMINATOR / PROPOSER_WEIGHT`
  ([L229–238](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/block/BlockProcessorAltair.java#L229-L238)),
  matching the spec's 448 denominator
  ([spec beacon-chain.md L2521–2526](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L2521-L2526)).
  The base reward has no epoch parameter, so the spec's
  `get_attester_base_reward(state, index, data.target.epoch)` with the orbit scale
  ([spec beacon-chain.md L1574–1590](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1574-L1590))
  has no counterpart here; a port adds it at this call.
- **Payload attestations.** `BlockProcessorGloas.processPayloadAttestations`
  ([L428–464](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/block/BlockProcessorGloas.java#L428-L464))
  validates parent root, slot and signature and reads no weight and pays no reward. PQ removes the
  function ([spec beacon-chain.md L2406](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L2406)).
- **Sync rewards.** `BlockProcessorAltair.computeParticipantReward`
  ([L325–341](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/block/BlockProcessorAltair.java#L325-L341)):
  `SYNC_REWARD_WEIGHT` over `WEIGHT_DENOMINATOR`
  ([L334–335](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/block/BlockProcessorAltair.java#L334-L335)),
  reached by `process_sync_aggregate` and by the API's `RewardCalculator`
  ([RewardCalculator.java L100–124](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/data/provider/src/main/java/tech/pegasys/teku/api/RewardCalculator.java#L100-L124)).
  PQ sets the weight to 0 and removes `process_sync_aggregate`
  ([spec beacon-chain.md L2121](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L2121)),
  so the port deletes the path.
- **Whistleblower proposer share.** `BeaconStateMutatorsAltair.calculateProposerReward`
  ([L58–61](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/helpers/BeaconStateMutatorsAltair.java#L58-L61)),
  `PROPOSER_WEIGHT / WEIGHT_DENOMINATOR`; both values are unchanged at PQ.
- **Rewards API.** The block-rewards endpoint derives the sync proposer's share from the weights
  ([BlockRewardCalculatorUtil.java L77–96](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/util/BlockRewardCalculatorUtil.java#L77-L96));
  the epoch attestation-rewards endpoint computes ideal rewards from the weight list, the base reward per
  increment and `TotalBalances`
  ([EpochAttestationRewardsCalculator.java L105–150](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/data/provider/src/main/java/tech/pegasys/teku/api/rewards/EpochAttestationRewardsCalculator.java#L105-L150)).
  The light client reads none of the weights; nothing under the light-client code matches any of them.
- **Non-consensus readers.** The attestation pool sorts by a per-attestation proposer-reward estimate
  built from the static weights
  ([RewardBasedAttestationSorter.java L250–283](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/utils/RewardBasedAttestationSorter.java#L250-L283),
  base rewards from a local cache at
  [L215–219](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/utils/RewardBasedAttestationSorter.java#L215-L219)),
  and a profiler reports with the same constants
  ([AggregatingAttestationPoolProfilerCSV.java L82–85](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/statetransition/src/main/java/tech/pegasys/teku/statetransition/attestation/utils/AggregatingAttestationPoolProfilerCSV.java#L82-L85)).
  Wrong weights here change packing order and reports, not consensus.

### 3. Caches

Every cache below hangs off the in-memory state's `TransitionCaches`
([TransitionCaches.java L60–79](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/state/beaconstate/common/TransitionCaches.java#L60-L79)),
reached through `BeaconStateCache.getTransitionCaches(state)`; none is part of the state's hash tree.

- **Weight-derived, keyed by epoch, filled on miss.** `totalActiveBalance`
  ([L73–75](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/state/beaconstate/common/TransitionCaches.java#L73-L75),
  filled in
  [BeaconStateAccessors.java L150–156](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateAccessors.java#L150-L156)
  from `getActiveValidatorIndices`), `totalActiveUnslashedBalance`
  ([L76–78](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/state/beaconstate/common/TransitionCaches.java#L76-L78)),
  and `baseRewardPerIncrement`
  ([L89–90](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/state/beaconstate/common/TransitionCaches.java#L89-L90),
  filled in
  [BeaconStateAccessorsAltair.java L57–67](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/helpers/BeaconStateAccessorsAltair.java#L57-L67)
  as `EFFECTIVE_BALANCE_INCREMENT · BASE_REWARD_FACTOR / integer_squareroot(getTotalActiveBalance(state))`).
  `getBaseReward` multiplies a validator's increments by the cached value
  ([L80–87](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/helpers/BeaconStateAccessorsAltair.java#L80-L87)).
  Since the keys are absolute epochs, an upgraded state misses at F and recomputes from the upgraded state
  through `getActiveValidatorIndices`
  ([BeaconStateAccessors.java L112–125](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateAccessors.java#L112-L125)) —
  the accessor the spec redefines as the attesting set
  ([spec beacon-chain.md L1349–1364](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1349-L1364)),
  so these caches are right at F exactly when the accessor port is right.
- **Participation-derived, not keyed — shifted forward.** `ProgressiveTotalBalancesAltair` holds the
  current and previous epoch's active, source, target and head totals
  ([ProgressiveTotalBalancesAltair.java L26–35](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/ProgressiveTotalBalancesAltair.java#L26-L35)).
  It is updated on every attestation that sets a new flag
  ([BlockProcessorAltair.java L206–218](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/block/BlockProcessorAltair.java#L206-L218)
  →
  [onAttestation L80–124](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/ProgressiveTotalBalancesAltair.java#L80-L124)),
  on slashing
  ([BeaconStateMutatorsAltair.java L73–77](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/helpers/BeaconStateMutatorsAltair.java#L73-L77)),
  on effective-balance changes
  ([AbstractEpochProcessor.java L514–521](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L514-L521)),
  and shifted at each epoch transition
  ([onEpochTransition L163–181](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/ProgressiveTotalBalancesAltair.java#L163-L181)):
  previous = current, current attesters zeroed, and the active total adjusted incrementally for
  activations, exits and balance changes
  ([L183–212](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/ProgressiveTotalBalancesAltair.java#L183-L212)).
  It is installed once and kept: `initProgressiveTotalBalancesIfRequired` replaces only a non-Altair
  instance
  ([EpochProcessorAltair.java L172–181](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/EpochProcessorAltair.java#L172-L181)).
- **Where the totals are read — ahead of fresh computation.** This is the point that decides §4 and §5.
  `createValidatorStatuses` always prefers the progressive totals over the statuses it just built:
  [AbstractValidatorStatusFactory.java L71, L84–93](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/AbstractValidatorStatusFactory.java#L84-L93)
  returns `progressiveTotalBalances.getTotalBalances(specConfig)` when one is installed, which is always
  once initialized
  ([ProgressiveTotalBalancesAltair.java L249–260](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/ProgressiveTotalBalancesAltair.java#L249-L260)).
  So every epoch processing's justification and rewards denominator
  ([AbstractEpochProcessor.java L112–123](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L112-L123)),
  the flag deltas' `activeIncrements`
  ([RewardsAndPenaltiesCalculatorAltair.java L100–101](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L100-L101)),
  and fork choice's per-block unrealized justification
  ([calculateBlockCheckpoints L201–218](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L201-L218),
  math at
  [L239–257](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L239-L257))
  read the same carried object. The per-validator reward and penalty branches alone read the statuses,
  which come from the state's participation lists.
- **Also in the caches.** `latestTotalBalances`, set each epoch
  ([AbstractEpochProcessor.java L188–196](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L188-L196)),
  feeds only metrics
  ([BeaconChainMetrics.java L241](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/services/beaconchain/src/main/java/tech/pegasys/teku/services/beaconchain/BeaconChainMetrics.java#L241)).
  The epoch-attestation API builds its own statuses per request
  ([EpochAttestationRewardsCalculator.java L61](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/data/provider/src/main/java/tech/pegasys/teku/api/rewards/EpochAttestationRewardsCalculator.java#L61)),
  through the same progressive-preferring path. There is no separate base-reward-per-increment table and
  no participation cache outside the state lists and the progressive totals.

### 4. Crossing the upgrade

As written there is no PQ milestone, so the statements below are what a port copying Teku's Gloas
patterns would do — Gloas being the last upgrade that changed the state's schema, as PQ does.

- **The upgrade carries the caches.** `GloasStateUpgrade.upgrade` builds the new state with
  `createEmptyWithTransitionCachesFrom(preState)`
  ([GloasStateUpgrade.java L92–116](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/forktransition/GloasStateUpgrade.java#L92-L116)),
  whose `TransitionCaches.copy()`
  ([TransitionCaches.java L264–283](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/datastructures/state/beaconstate/common/TransitionCaches.java#L264-L283))
  copies everything: the progressive totals, `latestTotalBalances`, every keyed cache. The participation
  lists are rematerialized with their values
  ([L105–116](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/forktransition/GloasStateUpgrade.java#L105-L116)),
  as `upgrade_to_pq` carries them
  ([spec fork.md L556–557](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L556-L557)).
  The Heze upgrade contrasts: it creates the new state empty
  ([HezeStateUpgrade.java L44–48](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/heze/forktransition/HezeStateUpgrade.java#L44-L48)).
- **The end of F−1 matches the spec; the weights change cleanly.** The end-of-F−1 transition runs on the
  still-Heze state with Heze's weights, as the spec's transition does, and the fork-dependent weights
  follow the state's milestone from F on — provided §1's refactor happened. The spec's empty attesting
  set for F−1
  ([spec fork.md L473–490](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L473-L490))
  then leaves F−1's carried flags with nothing to weigh against
  ([spec beacon-chain.md L1910–1946](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1910-L1946)):
  no rewards, and penalties and inactivity-score raises only for slashed validators still inside their
  penalty window, through `get_eligible_validator_indices`
  ([spec beacon-chain.md L1378–1389](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1378-L1389)).
- **The end of F does not match: justification reads carried totals.** At the end of F the PQ epoch
  transition builds its statuses fresh but takes its `TotalBalances` from the carried progressive totals
  (§3). Those hold Heze's F−1 target votes against Heze's F−1 active total, so the check
  `previousEpochTargetBalance · 3 ≥ totalActiveBalance · 2`
  ([AbstractEpochProcessor.java L239–257](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L239-L257))
  justifies F−1 and finalizes F−2 where the spec — previous target votes intersected with F−1's empty
  core
  ([spec beacon-chain.md L1885–1903](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1885-L1903)) —
  does neither. This is the split client-traps
  [ran in Teku](../analysis/2026-12-10-client-traps-at-the-fork.md) ("counting Heze's F−1 target votes
  against the attesting set justified F−1 and finalized F−2 where the spec does not"), here traced to its
  code path: the totals are read ahead of the statuses, so the accessor port alone does not prevent it.
  The flag rewards side differs by accessor: with the attesting-set accessor, F−1's carried flags meet an
  empty set and nothing is paid, as the spec; with the unported all-active accessor, Heze's F−1
  participants would be paid PQ's weights for flags the spec does not count.
- **F's first blocks split in fork choice the same way.** Every F block's unrealized justification runs
  `calculateBlockCheckpoints`
  ([L201–218](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L201-L218)),
  which reads the same carried progressive totals: previous-epoch (F−1) votes of Heze against a
  Heze-derived denominator. The epoch-keyed caches heal at F (miss, recompute through the accessor), but
  the progressive totals never miss. Until the port rebuilds them, the carried active total also serves
  as the justification denominator from F's first block — the two-totals divergence
  ([two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md): every reward departs at
  F's first block with attestations, churn and quorum at the end of F).
- **Attestation rewards during F.** The proposer reward path
  ([BlockProcessorAltair.java L190–238](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/block/BlockProcessorAltair.java#L190-L238))
  is per-milestone, so F's blocks take PQ's weights; the base reward inside it comes from the
  epoch-keyed cache, recomputed at F from the upgraded state — right with the accessor port, on Heze's
  total without it. The orbit scale of `get_attester_base_reward` must be added here (§2).

### 5. The two trial fixes

- **The combined layer's flag reset
  ([e140ec164](https://github.com/ethlabs-org/consensus-specs/commit/e140ec164bba29b12423763f2d800f93fe225d5b),
  head
  [`d0cc183d3`](https://github.com/ethlabs-org/consensus-specs/commit/d0cc183d3846ecb6f837dec39c45974d62328039))
  does not remove Teku's trap.** It zeroes both participation lists in `upgrade_to_pq`, so the statuses
  built from the lists at the end of F lose their previous-epoch attester flags — the flag-reward and
  penalty reads go quiet for F−1 regardless of the accessor. But Teku's justification and its reward
  denominator do not read the lists at read time: they read the progressive totals (§3), which are
  separate objects the reset does not touch and `initProgressiveTotalBalancesIfRequired` keeps
  ([EpochProcessorAltair.java L172–181](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/EpochProcessorAltair.java#L172-L181)).
  Teku would still justify F−1 and finalize F−2 at the end of F and in fork choice during F. This is the
  case the skip-end-of-F branch's fork.md text names: "Resetting the flags is not enough for a client
  that keeps precomputed totals"
  ([spec fork.md at 8ae51d434](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/fork.md)).
- **The skip-end-of-F layer
  ([894bfb901](https://github.com/ethlabs-org/consensus-specs/commit/894bfb9014910644e98e04c989bf7df00324fbc3),
  head
  [`8ae51d434`](https://github.com/ethlabs-org/consensus-specs/commit/8ae51d434bd85301589a41d663e336f013628eeb),
  which keeps the flag reset) removes the end-of-F reads for Teku, and the during-F ones only if the
  port mirrors it into fork choice.** In the state transition it returns early from justification,
  inactivity updates and rewards whenever `get_current_epoch(state) == PQ_FORK_EPOCH`, weighing both
  target balances as zero. Teku's end-of-F transition then reads nothing from F−1 — neither the carried
  flags (statuses) nor the carried totals (which feed only the skipped calls). In fork choice the same
  rule lives in Teku's separate `calculateBlockCheckpoints`
  ([L201–218](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/AbstractEpochProcessor.java#L201-L218));
  its condition would hold on every F block, so a port that mirrors the skip there also silences the
  during-F reads of the carried totals. A port that mirrors it only in the epoch processor leaves Teku's
  fork choice counting Heze's F−1 votes through F. The layer also drops what the base spec keeps: the
  end-of-F inactivity-score updates for slashed validators
  ([spec altair/beacon-chain.md](https://github.com/ethereum/consensus-specs/blob/master/specs/altair/beacon-chain.md),
  `process_inactivity_updates`, reached at the pin through
  [spec beacon-chain.md L1842](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1842)) —
  a real state difference in `inactivity_scores`, for the owners to weigh.
- **Neither layer removes the port work the records already name:** rebuilding the carried totals from
  the upgraded state (the open
  [upgrade-cache-guidance finding](../findings/2026-12-11-upgrade-cache-guidance-dropped.md) and the
  skip branch's fork.md text), splitting the totals per
  [two-totals](../analysis/2026-12-10-two-totals-at-the-fork.md), and §1's weight refactor. With the
  totals rebuilt, the base spec's carried flags alone cost Teku nothing (§4), which is why the verdict
  accepts the rules as pinned.

## Not checked

- No Teku build or run; everything is by reading. The runs in client-traps and two-totals were at earlier
  pins.
- The `pq-devnet-*` branches beyond their tip dates; the validator client's duty scheduling (client-traps
  trap 11 covers Teku's head-event refetch); the builder-payment weight path
  (`updateBuilderPaymentWeight`,
  [BlockProcessorAltair.java L218–228](https://github.com/Consensys/teku/blob/dab62cc9011281ff1ec4b689d379a65efcdb8af1/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/block/BlockProcessorAltair.java#L218-L228)),
  which reads participation but no weights; the profiler beyond its weight lines; and the light client
  beyond the weight grep.
- The exact restoration of the caches when a state is loaded from storage (client-traps' restart
  behaviour for Teku covers the observable effect).
