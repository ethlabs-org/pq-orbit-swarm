---
kind: analysis
title: A client that keeps one total diverges from pq-orbit at the fork; the base reward, churn and flag rewards need three different stake totals
status: final
authors: casparschwa:two-totals
task: -
spec: ethlabs-org/consensus-specs@2aef45d3df72e8731ab5ae826485d18d6bd78667
links: ethlabs-org/consensus-specs@2bd5af7172e96eff235714486e67532d2408b818, ethereum/consensus-specs#5982, ethlabs-org/consensus-specs@494e5e878a111ec12c83681dd68f6deaf589e7df, ethlabs-org/consensus-specs@bda788d4083c74cf06d86acf4c46eed105f319e9, ethlabs-org/consensus-specs@5c48443ea9f3a719d3affd6e0233569c3c89e5fc, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-rewards-and-issuance.md
updated: 2026-12-11
---

## Question

pq-orbit weighs stake against two different sets: all active validators, and the attesting set (core
plus orbit). Clients today derive every stake-weighted quantity from one cached total. Which total does
each reader need, what happens to a client that keeps one total (carried through the upgrade or rebuilt
from the upgraded state), and how can a test catch it?

Throughout, **F** is the upgrade epoch, **S** is all active stake and **T** the attesting set's stake.
Slot numbers are for the minimal preset with F = 4, so F's slots are 32 to 39.

## Method

- **Spec reading** at `2aef45d3d` (the `pq-orbit` tip,
  `2aef45d3df72e8731ab5ae826485d18d6bd78667`). The runs below used `494e5e878`, `5c48443ea`,
  `bda788d40` and `a04235c40` (which differs from `bda788d40` in tests only). Between those SHAs and
  the tip, the three totals and their readers are unchanged, with two exceptions. The orbit's scaling
  of each flag's deltas moved from `scale_orbit_deltas` to the end of `get_flag_index_deltas`, which
  gives the same deltas. The upgrade now carries Heze's exit queue instead of restarting it from the
  exit churn, so the upgrade no longer reads the total (see the one-total-S row below).
- **Client reading** at public pins: Teku
  [`d41be81a0c`](https://github.com/Consensys/teku/tree/d41be81a0c2c72fe34777aa67e05834d934f95ee),
  Lighthouse
  [`2f46963ef2`](https://github.com/sigp/lighthouse/tree/2f46963ef22f2847267dda7e6ea431b0918d9ec1),
  Prysm
  [`500a96304f`](https://github.com/OffchainLabs/prysm/tree/500a96304fb65f5e6e9be32502d50d35311cc6bd),
  Nimbus
  [`51b25eb399`](https://github.com/status-im/nimbus-eth2/tree/51b25eb399f41c94937527c93669affba5664332),
  Grandine
  [`bfbabc40dc`](https://github.com/grandinetech/grandine/tree/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1),
  Lodestar `v2.0.0`
  [`edba9f746c`](https://github.com/ChainSafe/lodestar/tree/edba9f746c83bb6612595b38602893f66fcfec3c).
- **Client values (run).** No client has pq-orbit containers. For Teku, Lighthouse, Prysm, Nimbus and
  Grandine, a small harness wrote the records of spec states at F, F+1 and F+2 into the client's own
  state type, with caches built as a fork-boundary port leaves them. It then called the client's own
  functions: the total, the base reward per increment, three validators' base rewards, the three churns,
  the builder quorum, the slashing penalty, and the total its epoch rewards read. There are two modes.
  `port` exits every validator outside the attesting set at F, the stand-in used for the fork-boundary
  runs in client-traps-at-the-fork. `all-active` leaves them active.
- **Spec chain and mutants (run)** at `494e5e878`, minimal, BLS off: 256 validators, 64 of them at
  512 ETH (compounding) and 192 at 32 ETH, all registered. The chain runs Heze with full attestations
  to slot 31, then upgrades at slot 32 with `CORE_SIZE` 24 and `ORBIT_SIZE` 8 (mainnet's 3:1). The
  orbit is drawn from 232 candidates and changes each epoch. Every slot from 32 to 55 has a block with
  every attestation the proposer can include. The same signed blocks are then replayed from the same
  Heze state under formula mutants of the spec (one total T, one total S, two totals with a
  current-epoch flag-reward denominator) and under each client's reported values. The first slot whose
  state root departs is recorded.
- **Three-quantity ports in all six clients (run)**: Lighthouse and Lodestar at `bda788d40`; Teku,
  Prysm, Nimbus and Grandine at `a04235c40`, on the same recorded chain. Minimal, BLS off. The
  spec chain above, rebuilt at `bda788d40` (the same roots to slot 55) and extended to slot 72, with a
  block in every slot from 32 to 72. A port in each client reads the three quantities. A switch puts
  the client's own current-epoch denominator back, which gives a two-total port. **The clients did not
  run PQ containers.** Each step starts from the spec's pre-state, written into the client's own
  minimal Gloas state (Heze for Nimbus) with every validator active. The step's attesting sets go into a side table that
  stands in for PQ's `attesting_sets`, and every cache is rebuilt. The harness then calls the client's
  own code: attestation processing (committees, flags, proposer reward) once per attestation in each
  of the 40 blocks, rewards and penalties at each of the 5 epoch ends, and the readers of the total.
  Each value is compared with the spec's for the same step. The spec chain is then replayed from the
  Heze state at F with each client's values, and the first slot whose state root departs is recorded.
  No client state root is compared with a spec root.
- **Rerun at the tip (`2aef45d3d`)** for Lighthouse and Lodestar, on the same chain rebuilt there,
  together with the one-total-S and one-total-T mutants. The containers changed with the key model, so
  every root differs from slot 32 on. Every value the ports read (balances, effective balances,
  participation flags, attesting sets, the spec's balances after each epoch's rewards and the readers
  of the total) is identical to the `bda788d40` run's at all 46 steps through slot 72. The patches
  are unchanged: both already scale the orbit's deltas in the spec's new order. Teku, Prysm, Nimbus
  and Grandine were not rerun at the tip.
- **Lodestar** was run as real `lodestar dev` nodes on its Gloas → Heze fork, with a test-only upgrade
  hook that exits validators outside the attesting set at F (64 validators, S = 2,048 ETH,
  T = 1,024 ETH), and nodes either carrying the epoch cache through the upgrade or rebuilding it. Its
  values were replayed on a pq-orbit spec chain at `5c48443ea` (64 validators, `CORE_SIZE` 32,
  `ORBIT_SIZE` 0).
- Mainnet proportions cannot be matched in minimal: there the orbit draws from about 490 candidates
  per seat, here from 29. The point is only that S ≠ T at every reader and that T moves with the orbit.

## Result

**Three readers need three different totals, and every client we read derives all of them from one.**
A client that keeps one total departs from the spec at F whichever total it keeps. All six clients have
the shape. The five whose values we ran return exactly a one-total spec mutant's values on every reader
and epoch. In all six clients, a port that reads all three quantities matches the spec at every
block and epoch end through slot 72. The same ports with the client's own current-epoch denominator
depart at slot 48, all with the same root.

### The three totals in the spec

| Quantity | Spec total | Where, at `2aef45d3d` |
| --- | --- | --- |
| Base reward per increment, so every base reward: the proposer's attestation reward, flag rewards and penalties | **S**, all active stake | [`get_base_reward_per_increment`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1680-L1686) reads [`get_total_active_stake`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1409-L1422), its only caller. Proposer reward: [`get_attester_base_reward`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1697-L1706), from [`process_attestation`, L2631](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L2626-L2634) |
| Churn (activation, exit, consolidation, the core's entry budget), builder quorum, slashing penalty | **T**, the current epoch's attesting set | [`get_total_active_balance`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/phase0/beacon-chain.md#L1576-L1583) over the redefined [`get_active_validator_indices`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1357-L1363). Readers: [churns, gloas L1486–1528](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/gloas/beacon-chain.md#L1486-L1528), [`get_core_entry_churn_limit`](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L1462-L1466), [builder quorum, gloas L1474–1480](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/gloas/beacon-chain.md#L1474-L1480), [`process_slashings`, electra L1105](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/electra/beacon-chain.md#L1105-L1125) |
| Flag-reward denominator | **T of the previous epoch**; the orbit is redrawn each epoch, so it differs from the current T | [`get_flag_index_deltas`, L2058–2061](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/beacon-chain.md#L2040-L2077) |

In the spec chain, S is 38,912 ETH in every epoch, while T is 14,464, 13,024, 12,544, 13,504 and
13,504 ETH at F to F+4 (37% to 32% of S). The previous epoch's T is 0 at F (the empty set of F−1),
then 14,464, 13,024, 12,544 and 13,504 ETH.

### Where each client takes them (by reading)

Each client computes one total and derives the base reward per increment from it, in block processing
and in epoch processing alike. Its epoch rewards also weigh flags against the current epoch's total,
not the previous epoch's.

| Client | One total, and the base reward derived from it | Flag-reward denominator |
| --- | --- | --- |
| Teku | `getTotalActiveBalance` → `getBaseRewardPerIncrement` ([BeaconStateAccessorsAltair.java L57–67](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/helpers/BeaconStateAccessorsAltair.java#L57-L67)) | current epoch ([RewardsAndPenaltiesCalculatorAltair.java L100–106](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L100-L106)) |
| Lighthouse | the total-active-balance cache → the epoch cache's base rewards ([epoch_cache.rs L141–180](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/epoch_cache.rs#L141-L180)) | current epoch ([single_pass.rs L781–787](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L781-L787)) |
| Prysm | `helpers.TotalActiveBalance` → base reward per increment ([reward.go L38–64](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/altair/reward.go#L38-L64)) | current epoch ([epoch_precompute.go L273, L309](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/altair/epoch_precompute.go#L273-L309)) |
| Nimbus | `get_total_active_balance` passed into block processing ([beaconstate.nim L1136–1139](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/beaconstate.nim#L1136-L1139)) | current epoch ([state_transition_epoch.nim L674–676](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/state_transition_epoch.nim#L674-L676)) |
| Grandine | one per-state cached total ([accessors.rs L681–706](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/helper_functions/src/accessors.rs#L681-L706), base reward [L913–915](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/helper_functions/src/accessors.rs#L913-L915)) | current epoch ([epoch_intermediates.rs L367–397](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/transition_functions/src/altair/epoch_intermediates.rs#L367-L397)) |
| Lodestar | `totalActiveBalanceIncrements`, with `baseRewardPerIncrement` derived from it in `afterProcessEpoch` ([epochCache.ts L697–716](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/cache/epochCache.ts#L697-L716)) | current epoch (`getRewardsAndPenaltiesAltair`, [getRewardsAndPenalties.ts L57](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L57)) |

### How one total diverges, and where (run, minimal)

| Client shape | Reads | First departing slot | What differs there | Source |
| --- | --- | --- | --- | --- |
| One total **S**, all active stake everywhere | base reward right; churn, quorum and slashings wrong | **40**, the first block after the end of F (at `494e5e878`, where the upgrade restarted the exit queue, it was 32) | at the end of F, epoch 6's core entry budget reads S: `get_core_entry_churn_limit` is 608 against the spec's 226 ETH, validator 233 enters the core in place of validator 9, `core_entry_balance` is 96 against 226 ETH, and epoch 6's orbit and PTC window follow. This chain has no deposits, exits, consolidations, slashings or builder payments; any of them would expose the S-based churn, quorum or slashing penalty directly | the one-total-S mutant at the tip; five clients' `all-active` values at `494e5e878` |
| One total **T**, rebuilt from the upgraded state (the port that fixes the carried-total trap) | churn, quorum and slashings right; every base reward wrong (16,828 / 17,734 / 18,070 against 10,259 gwei per increment at F, F+1, F+2) | **33**, F's first block with attestations, at both `494e5e878` and the tip | the proposer's attestation reward: validator 57 gets 2,364,840 gwei too much | five clients' `port` values and the one-total-T mutant |
| Two totals, but flag rewards weighed against the **current** epoch's T | flag rewards at the end of F+1 | **48**, the end of F+1, the first epoch end that pays flag rewards | the balances of F's attesters: core validators +508,160 gwei, orbit validators +14,736,640 gwei, 32 ETH orbit validators +921,040 gwei | the two-total ports of all six clients, by their own code, with the same root at slot 48 as the matching spec mutant; at the tip, Lighthouse and Lodestar give `0xa53cfa1f…` against the spec's `0x9e5ea549…` |
| Three quantities: S for the base reward, T for churn, quorum and slashings, the previous epoch's T for the denominator | – | none through slot 72: all 40 blocks (33 to 72) and all 5 epoch ends (40, 48, 56, 64, 72) equal the spec's | – | the three-quantity ports of all six clients, by their own code; at the tip, Lighthouse and Lodestar keep the spec's root at every block, ending at `0x543f1d45…` at slot 72 |

Slot 32 carries no attestations, because the upgrade writes an empty attesting set for F−1
([`initialize_attesting_sets`, fork.md L472–479](https://github.com/ethlabs-org/consensus-specs/blob/2aef45d3df72e8731ab5ae826485d18d6bd78667/specs/_features/pq/fork.md#L472-L479)).
So the rebuilt total first shows at slot 33. For the same reason, the end of F pays no flag rewards, and
the denominator first matters at the end of F+1.

The five clients returned identical values on every reader, epoch and mode. Activation churn hid the
difference only because both totals exceed its cap in this chain.

The current-epoch denominator does not stop at slot 48. On the spec's states, the two-total ports of
all six clients overpay F+1's attesters at the end of F+2 (slot 56: a core validator +175,867
gwei, a 512 ETH orbit validator +5,100,143), because T fell. They underpay F+2's attesters at the end
of F+3 (slot 64: a core validator −326,734 gwei, a 32 ETH orbit validator −592,238), because T rose.
The error follows every change in the orbit's stake. These two slots are compared by value only, since
each step starts from the spec's state. The end of F+4 (slot 72) does not separate the two ports,
because T is the same in F+3 and F+4.

### What a correct port changes (all six clients, run)

| Quantity | Lighthouse `2f46963ef2`: reader | Lodestar `v2.0.0`: reader |
| --- | --- | --- |
| Base reward per increment (S) | `initialize_epoch_cache` takes the state's total ([epoch_cache.rs L158–159](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/epoch_cache.rs#L158-L159)) into `BaseRewardPerIncrement::new` ([types epoch_cache.rs L93–96](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/types/src/state/epoch_cache.rs#L93-L96)), read by the proposer reward ([process_operations.rs L425](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/per_block_processing/process_operations.rs#L425)) and epoch rewards ([single_pass.rs L268](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L268)) | `EpochCache.createFromState` ([epochCache.ts L461–466](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/cache/epochCache.ts#L461-L466)) and `afterProcessEpoch` ([L705–713](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/cache/epochCache.ts#L705-L713)), read by the proposer reward ([processAttestationsAltair.ts L145–147](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/block/processAttestationsAltair.ts#L145-L147)); `beforeProcessEpoch` ([epochTransitionCache.ts L388](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/cache/epochTransitionCache.ts#L388)) for epoch rewards |
| Total for churn, quorum and slashings (T) | `compute_total_active_balance_slow` ([beacon_state.rs L2652–2671](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/types/src/state/beacon_state.rs#L2652-L2671)), cached and read as `get_total_active_balance` ([L2677](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/types/src/state/beacon_state.rs#L2677)) by churn ([L3179–3229](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/types/src/state/beacon_state.rs#L3179-L3229)), the quorum ([single_pass.rs L583–592](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L583-L592)) and slashings ([L1009–1020](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L1009-L1020)); the single pass hands the next epoch's sum on at [L481–482](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L481-L482) | `totalActiveBalanceIncrements` ([epochCache.ts L385](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/cache/epochCache.ts#L385), [L697](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/cache/epochCache.ts#L697)) for churn ([validator.ts L97–150](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/util/validator.ts#L97-L150)) and the quorum ([gloas.ts L34–41](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/util/gloas.ts#L34-L41)); `totalActiveStakeByIncrement` ([epochTransitionCache.ts L304](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/cache/epochTransitionCache.ts#L304)) for slashings ([processSlashings.ts L37](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/epoch/processSlashings.ts#L37)) |
| Flag-reward denominator (previous epoch's T) | `RewardsAndPenaltiesContext::new`, whose `active_increments` comes from the current total ([single_pass.rs L781–783](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L781-L783), set at [L171](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L171)) | `getRewardsAndPenaltiesAltair`, `activeIncrements = cache.totalActiveStakeByIncrement` ([getRewardsAndPenalties.ts L57](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L57)) |

| Quantity | Teku `d41be81a0c`: reader | Prysm `500a96304f`: reader |
| --- | --- | --- |
| Base reward per increment (S) | `getBaseRewardPerIncrement` from `getTotalActiveBalance` ([BeaconStateAccessorsAltair.java L57–67](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/helpers/BeaconStateAccessorsAltair.java#L57-L67)), read by the proposer reward ([BlockProcessorAltair.java L190](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/block/BlockProcessorAltair.java#L190)) and by `processFlagIndexDeltas` ([RewardsAndPenaltiesCalculatorAltair.java L105–106](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L105-L106)) | blocks: `ProcessAttestationsNoVerifySignatureWithParentSlot` takes `helpers.TotalActiveBalance` ([altair/attestation.go L49](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/altair/attestation.go#L49)) into `BaseRewardWithTotalBalance` ([L201](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/altair/attestation.go#L201)); epoch: `AttestationsDelta` from the precompute's `ActiveCurrentEpoch` ([epoch_precompute.go L273](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/altair/epoch_precompute.go#L273), summed at [L53–58](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/altair/epoch_precompute.go#L53-L58)) |
| Total for churn, quorum and slashings (T) | `getTotalActiveBalance` over `getActiveValidatorIndices` ([BeaconStateAccessors.java L112–131](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateAccessors.java#L112-L131), [L150–156](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/helpers/BeaconStateAccessors.java#L150-L156)), read by churn and the quorum ([BeaconStateAccessorsGloas.java L105](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/helpers/BeaconStateAccessorsGloas.java#L105), [L310](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/helpers/BeaconStateAccessorsGloas.java#L310)); slashings read the statuses' current-epoch total ([EpochProcessorElectra.java L361–364](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/electra/statetransition/epoch/EpochProcessorElectra.java#L361-L364), from [AbstractValidatorStatusFactory.java L135–137](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/common/statetransition/epoch/status/AbstractValidatorStatusFactory.java#L135-L137)) | `helpers.TotalActiveBalance` ([rewards_penalties.go L61–91](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/helpers/rewards_penalties.go#L61-L91)), read by churn ([electra/churn.go L46](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/electra/churn.go#L46)), the quorum ([gloas/pending_payment.go L74–75](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/gloas/pending_payment.go#L74-L75)) and slashings ([epoch/epoch_processing.go L211](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/epoch/epoch_processing.go#L211)); deposits read the precompute's total ([transition/gloas.go L166](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/transition/gloas.go#L166)) |
| Flag-reward denominator (previous epoch's T) | `activeIncrements` from the statuses' current-epoch total ([RewardsAndPenaltiesCalculatorAltair.java L100–101](https://github.com/Consensys/teku/blob/d41be81a0c2c72fe34777aa67e05834d934f95ee/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/altair/statetransition/epoch/RewardsAndPenaltiesCalculatorAltair.java#L100-L101)) | `activeIncrement` from `ActiveCurrentEpoch` ([epoch_precompute.go L309](https://github.com/OffchainLabs/prysm/blob/500a96304fb65f5e6e9be32502d50d35311cc6bd/beacon-chain/core/altair/epoch_precompute.go#L309)) |

| Quantity | Nimbus `51b25eb399`: reader | Grandine `bfbabc40dc`: reader |
| --- | --- | --- |
| Base reward per increment (S) | blocks: `process_block` takes `get_total_active_balance` into `get_base_reward_per_increment` ([state_transition_block.nim L1982–1985](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/state_transition_block.nim#L1982-L1985)); epoch: `process_rewards_and_penalties` reads `info.balances.current_epoch` ([state_transition_epoch.nim L819–822](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/state_transition_epoch.nim#L819-L822)), a scan of every active record | `get_base_reward_per_increment` from the cached total ([accessors.rs L913–915](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/helper_functions/src/accessors.rs#L913-L915)), read by `apply_attestation` ([gloas/block_processing.rs L1085](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/transition_functions/src/gloas/block_processing.rs#L1085)); epoch: `EpochRewardScalars::new` stores the same total ([altair/epoch_intermediates.rs L367](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/transition_functions/src/altair/epoch_intermediates.rs#L367)) |
| Total for churn, quorum and slashings (T) | `get_total_active_balance` over the shuffled active indices ([beaconstate.nim L1115–1128](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/beaconstate.nim#L1115-L1128)), read by churn ([L330–375](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/beaconstate.nim#L330-L375)) and the quorum ([state_transition_epoch.nim L1383–1390](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/state_transition_epoch.nim#L1383-L1390)). **Slashings read the record scan instead**, all active stake ([`process_epoch`, state_transition_epoch.nim L1674](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/state_transition_epoch.nim#L1674)) | `total_active_balance`, the per-state cache ([accessors.rs L681–706](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/helper_functions/src/accessors.rs#L681-L706)), read by churn ([L1123–1155](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/helper_functions/src/accessors.rs#L1123-L1155)), the quorum ([L1375–1385](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/helper_functions/src/accessors.rs#L1375-L1385)) and slashings ([electra/epoch_processing.rs L466](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/transition_functions/src/electra/epoch_processing.rs#L466)) |
| Flag-reward denominator (previous epoch's T) | `get_active_increments`, the record scan ([state_transition_epoch.nim L673–675](https://github.com/status-im/nimbus-eth2/blob/51b25eb399f41c94937527c93669affba5664332/beacon_chain/spec/state_transition_epoch.nim#L673-L675)) | `epoch_deltas`, from the same `total_active_balance` ([altair/epoch_intermediates.rs L397](https://github.com/grandinetech/grandine/blob/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1/transition_functions/src/altair/epoch_intermediates.rs#L397)) |

Each port computes S as a sum over all active validators and keeps it apart from the total. It
computes T over the attesting set and builds committees over that set too (for example Lighthouse
[committee_cache.rs L135](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/types/src/state/committee_cache.rs#L135),
Lodestar's shufflings in `createFromState` and `afterProcessEpoch`). It adds a separate flag-reward
total for the previous epoch's attesting set. Two readers need care. Nimbus reads S in two places
that a port must keep apart, the block's total and the epoch's record scan, and its slashing penalty
reads the record scan: a port that stops exiting validators hands slashings S unless it moves them to
T, as the Nimbus port does. Grandine's `EpochRewardScalars` carries one total into both the base
reward and the denominator, so the port splits it.

The three quantities are not the whole port. The ports also needed these PQ rules, and the run
exercised each of them:

- PQ's flag weights: 15/27/14 at the commits run, 15/26/15 since 2bd5af717.
- Eligibility for rewards by the previous epoch's attesting set (Lighthouse
  [single_pass.rs L264](https://github.com/sigp/lighthouse/blob/2f46963ef22f2847267dda7e6ea431b0918d9ec1/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L264),
  Lodestar
  [epochTransitionCache.ts L293](https://github.com/ChainSafe/lodestar/blob/edba9f746c83bb6612595b38602893f66fcfec3c/packages/state-transition/src/cache/epochTransitionCache.ts#L293)).
- The orbit's scaling of each flag's deltas (at the end of `get_flag_index_deltas`; not of the
  inactivity penalty) and of the proposer's reward (`get_attester_base_reward`).
- In Teku and Prysm, participation flags counted only for members of the attesting set.
- Committees over the attesting set.
- In Lighthouse only, accepting the empty committee of F−1 that the upgrade writes. Lighthouse
  otherwise refuses to build it (`InsufficientValidators`); the other five return an empty committee.

### Per client (run)

| Client | Spec commit run | Three-quantity port | Two-total port: first departing slot | Lines added / removed, files | Of which the side table |
| --- | --- | --- | --- | --- | --- |
| Lighthouse | `bda788d40`, rerun at `2aef45d3d` | matches through slot 72 | 48 | +171 / −9, 9 | 88 |
| Lodestar (JS state transition) | `bda788d40`, rerun at `2aef45d3d` | matches through slot 72 | 48 | +135 / −13, 6 | 56 |
| Teku | `a04235c40` | matches through slot 72 | 48 | +176 / −13, 9 | 90 (13 of them a license header) |
| Prysm | `a04235c40` | matches through slot 72 | 48 | +168 / −11, 7 | 74 |
| Nimbus (Heze state) | `a04235c40` | matches through slot 72 | 48 | +147 / −21, 6 | 75 |
| Grandine | `a04235c40` | matches through slot 72 | 48 | +213 / −29, 11 | 80, plus 24 lines of harness exports and placeholders |

"Matches" means all 40 blocks (73 attestations: proposer reward, balances, both participation lists,
builder payment weights), all 256 balances at the five epoch ends and the readers on epochs 4 to 9
equal the spec's, and the replay keeps the spec's root at every block. Every two-total port gives the
mutant's root at slot 48. The line counts are a rough cost.

None of the ports changed the clients' 2,048 ETH caps. Running the pq test states that hold a
validator above 2,048 ETH (at `a04235c40`) through the ports:

| Client | Base-reward table | Maximum effective balance for a stored 8,192 ETH cap | Proposer selection threshold |
| --- | --- | --- | --- |
| Lighthouse | stops at 2,048 ETH: an 8,192 ETH validator fails with `EffectiveBalanceOutOfBounds` | not measured | not measured |
| Lodestar | no error on the JS path | not measured | not measured |
| Teku, Prysm | no table, no error | 2,048 ETH: effective-balance updates cut an 8,192 ETH validator to 2,048 | 2,048 ETH: the epoch's proposers differ from the spec's in all six states |
| Nimbus, Grandine | no table, no error | 2,048 ETH: `get_max_effective_balance` returns 2,048 on the five states that store 8,192 | 2,048 ETH: 2 to 6 of 8 proposers differ on all ten states; Grandine with the threshold set to 8,192 ETH matches all ten |

Outside these caps, base rewards, rewards and penalties and the readers equal the spec's in Teku,
Prysm, Nimbus and Grandine on every such state.

The side table holds the attesting sets. It stands in for PQ's `attesting_sets` state field, which no
client has. A real port reads that field instead, and also has to change the containers, which this
cost leaves out.

**A total carried from F−1 into F** (the upgrade itself correct, the cache kept) departs later. In the
Lodestar replay on `5c48443ea`, where the churn readers are not at their floor, Lodestar's carried
values (S) pass every block of F, because the spec's base reward is also S. They depart at **slot 40**,
the first block after the end of F: the end of F's deposit churn read S and applied three 40 ETH
top-ups where the spec applies one. Lodestar's rebuilt values (T) depart at slot 33, as above.

### A carried total also splits restarted nodes from running ones (Lodestar, run)

In the Lodestar emulation, a node that crossed F−1's end itself carries its total. A node that starts
from a state inside F builds a fresh total from that state's records. It might start from a database
restart once F is finalized, a checkpoint sync from F, or an unfinalized state of F. Fresh nodes
rejected the running nodes' next block with an invalid state root, and replaying that block from the
rejecting node's pre-state showed the cause: with the carried values the root matches the block, and
with the fresh cache it matches the rejecting node. A client that keeps two totals computed from the
state has no such split, because carried and fresh give the same numbers.

## What it means for the spec

The spec is consistent: it names `get_total_active_stake` as the one reader of all active stake and
says so in the note on `get_active_validator_indices`. The trap is in clients, and no test reaches it
yet. Every item below is **proposed, not decided**.

- **Clients (no spec change):** keep two totals, S for the base reward and T for churn, quorum and
  slashings, and weigh flag rewards against the previous epoch's attesting set. Compute all three from
  the upgraded state, not from a cache carried across F.
- **Proposed spec note:** at `get_total_active_stake`, or in fork.md next to the cache rule, list the
  readers of each total and say that caches of them must be computed from the upgraded state.
- **Proposed rename:** give `get_total_active_stake` a name that cannot be read as the cached total
  active balance, for example `get_issuance_stake`, so that a port that grep-replaces or caches "the
  total" cannot pick it up by mistake. It is a name change only, with one caller.
- **Proposed vectors:** the existing flag-rewards test already catches both errors in epoch
  processing (below), so new vectors only need to cover the base reward in block processing and the
  transition.
  - Block processing: a vector for the proposer's attestation reward in a state with S ≠ T. By
    reading, `test_proposer_reward_is_eighth_of_attesters_base_reward` at `2aef45d3d` does not
    construct one; we did not check its state.
  - The transition: a vector across F that keeps validators outside the attesting set active
    (S ≠ T), uses a non-empty orbit so that T changes each epoch, includes attestations from slot 33
    on, and runs past the end of F. Choose sizes where churn is above its floor and below its cap, or
    the churn half of the trap hides. In our chain at the tip, a one-total-T client departs at 33 and
    a one-total-S client at 40, through the core's entry budget alone. Include a deposit, an exit, a
    consolidation, a slashing or a builder payment, so that the S-based churn, quorum or slashing
    penalty shows directly.
- **Already there:** `test_flag_rewards_weigh_previous_attesting_set` catches both errors in epoch
  processing: the one-total base reward and the current-epoch denominator. Its state has S ≠ T and a
  previous attesting set that differs from the current one (S = 10,208 ETH, T = 2,016 ETH, the
  previous epoch's T = 10,176 ETH). We ran its own pre- and post-states through the Lighthouse and
  Lodestar ports. The one-total and two-total ports each fail on 63 balances, every member of the
  previous set, and the three-quantity port passes on all 64. Teku's, Prysm's, Nimbus's and
  Grandine's three-quantity ports also give the spec's balances for all 64 on the test as written,
  and Nimbus's and Grandine's two-total ports fail on 63. Lodestar ran the test as written.
  Lighthouse ran a variant with the orbit validator at 2,048 ETH instead of 8,192 ETH, on which the
  test's assertions also pass, with the same result. Rerun at the tip, Lighthouse and Lodestar give
  the same counts (validator 0: spec +560,867 gwei, one-total +6,370,457, two-total +2,831,047).
  Lighthouse could not run the test as written, because
  its precomputed base rewards stop at 2,048 ETH; see trap 6 of
  [client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md).

## Open questions

- No client runs pq-orbit, so no client state root was compared with a spec root. The departing slots
  are the spec chain replayed with each client's values, not client chains.
- The client ports use a side table on Gloas or Heze states, not PQ containers. Lighthouse and
  Lodestar were rerun at the tip; Teku, Prysm, Nimbus and Grandine ran at `a04235c40`, and since the
  values the ports read are identical at the tip, their results should hold there, though they were
  not rerun.
- The client runs start every step from the spec's pre-state, not from the client's
  own previous output. They do not cover the rest of block and epoch processing (headers, withdrawals,
  bids, payloads, justification, registry updates, the attesting-set update), and the chain has no
  deposits, exits, consolidations, slashings or builder payments. So churn, quorum and slashings are
  compared as reader values on every epoch, not by their effect on the chain.
- After F, on a real pq-orbit chain, validators outside the attesting set stay active. A client whose
  one total sums active validators would then read S for churn in every epoch, and a rebuild would read
  T for the base reward in every epoch. That follows from reading; no one-total port was run past F+2.
- Should the transition vector above be added to `test/pq/transition`, and the note to the spec?
