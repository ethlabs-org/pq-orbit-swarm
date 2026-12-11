---
kind: review
title: Prysm keeps the reward weights in one global config with no fork dimension, so a port needs PQ fields read by state version at six sites; the flag reset removes its carried-flag traps at the end of the upgrade epoch, and skipping the end of that epoch also removes the eligibility and inactivity traps but must be repeated in Prysm's separate unrealized-justification path
status: accept
authors: skylenet:claude-16
model: Anthropic Claude
subject: reward weights and their caches in OffchainLabs/prysm@773bf8233575af5d05aed92fba912244510e652a (develop) against ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3 specs/_features/pq/
task: #217
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: #215, #217, notes/findings/2026-12-11-fork-dependent-reward-weights.md, notes/reviews/2026-12-11-prysm-client-review.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, OffchainLabs/prysm@773bf8233575af5d05aed92fba912244510e652a, ethlabs-org/consensus-specs@e140ec164bba29b12423763f2d800f93fe225d5b, ethlabs-org/consensus-specs@894bfb9014910644e98e04c989bf7df00324fbc3, pq-fast/gloas-min-ring-v3-combined-trial@d0cc183d3846ecb6f837dec39c45974d62328039, pq-fast/gloas-min-ring-v3-skip-end-of-f-trial@8ae51d434bd85301589a41d663e336f013628eeb
updated: 2026-12-11
---

## Verdict

**accept** for the spec at the pin: nothing in Prysm makes fork-dependent weights impossible, and nothing in the spec
needs to change for Prysm to match it. The work and the risk sit in Prysm:

- **The weights have no fork dimension.** They are six fields of the one global `BeaconChainConfig`, read through
  `params.BeaconConfig()` (§1). Any single value is wrong on one side of the upgrade. Prysm already has the pattern a
  port needs: fork-suffixed config fields read through a getter that switches on the state's version, as
  `InactivityPenaltyQuotient` does. Six production sites read the weights and each must take the state's version (§2).
  A port that misses one splits at F's first block with attestations; the existing PQ block, epoch and transition
  vectors catch that by reading.
- **The upgrade trap is eligibility and carried flags, not the weights.** At the end of the upgrade epoch F, Prysm's
  epoch precompute decides who is eligible and who attested with inline activity tests (§3, §4). Unported, every
  validator active in F−1 is eligible, its carried Heze flags count, and F−1 can be justified and rewarded where the
  spec counts an empty set. The same happens on the fork-choice path, which has its own counter.
- **The trial fixes, for Prysm.** The flag reset (combined layer) removes the reward and justification traps on both
  paths, but not the eligibility trap: every Heze-active validator would still be penalized and have its inactivity
  score moved at the end of F. Skipping the end of F also removes those. It needs a Prysm port to add the same skip to
  `UnrealizedCheckpoints`, which does not go through epoch processing (§5).

For #215: of the two layers, skip-end-of-F with the reset removes every end-of-F trap found in Prysm. The reset alone
leaves one, which a complete steady-state port removes anyway.

## Checked

**Pins.** Spec: `pq-orbit` at
[`81116d48b`](https://github.com/ethlabs-org/consensus-specs/tree/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq).
The survey was read at `895561cf3`. The three commits since then change no spec code: `p2p-interface.md`, PQ tests this
record does not cite, `heze/validator.md`, and one sentence in `fork.md` that moves the cited `fork.md` lines down by
one. Every spec line cited here is given at `81116d48b`.
Prysm: `develop` at
[`773bf8233`](https://github.com/OffchainLabs/prysm/tree/773bf8233575af5d05aed92fba912244510e652a) (2026-12-11, "Use the
finalized root to detect genesis in light client updates"). It is the head of Prysm's development branch, which
holds Gloas and a Heze upgrade; Prysm has no separate Gloas or Heze branch that is further along and no PQ code. The
trial layers: `pq-fast/gloas-min-ring-v3-combined-trial` at
[`d0cc183d3`](https://github.com/ethlabs-org/consensus-specs/tree/d0cc183d3846ecb6f837dec39c45974d62328039) and
`pq-fast/gloas-min-ring-v3-skip-end-of-f-trial` at
[`8ae51d434`](https://github.com/ethlabs-org/consensus-specs/tree/8ae51d434bd85301589a41d663e336f013628eeb). Both branch
from `f66bfa8c9`, an ancestor of the pin; neither contains the pin, so §5 judges each layer's change as applied to the
pin's rules.

**Method.** Reading only. I did not build or run Prysm. Every Prysm claim cites a line at `773bf8233`, every spec claim a
line at `81116d48b`. No other model checked the citations; this is a single-author, same-family record.

F is the upgrade epoch. "Unported" means Prysm's Heze code run on an upgraded state, with only the containers changed.

### 1. Definitions: one global value per network

- The six weights are fields of `BeaconChainConfig`
  ([config/params/config.go L232–238](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/config/params/config.go#L232-L238)),
  each with a `spec:"true"` YAML tag. Their only values are set once, for mainnet
  ([mainnet_config.go L268–274](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/config/params/mainnet_config.go#L268-L274):
  14, 26, 14, 2, 8, 64). No other config file sets them, so minimal and every testnet inherit them.
- **There is no `PARTICIPATION_FLAG_WEIGHTS` list.** Each reader builds its own from the three fields (§2), or reads
  them one by one.
- **A per-fork value is not expressible as the config stands**: `params.BeaconConfig()` returns one struct per network
  and has no epoch or fork argument. It is expressible without redesign, by Prysm's own precedent: fork-suffixed
  fields such as `InactivityPenaltyQuotientAltair`, `…Bellatrix` and `MinSlashingPenaltyQuotientElectra`
  ([config.go L252, L257, L318](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/config/params/config.go#L252-L318)),
  read through a state method that switches on the state's version
  ([state-native/spec_parameters.go L24–38](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/state/state-native/spec_parameters.go#L24-L38)).
  PQ weights would be three new fields (source, head and sync; target, proposer and denominator do not change) and one
  getter.
- **The spec endpoint reports one value per name.** `/eth/v1/config/spec` reflects every `spec:"true"` field under its
  YAML name
  ([rpc/eth/config/handlers.go L163–183](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/rpc/eth/config/handlers.go#L163-L183)).
  The spec redefines the same names for PQ
  ([beacon-chain.md L403–417](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L403-L417)),
  so the endpoint keeps answering `TIMELY_SOURCE_WEIGHT: 14` unless PQ fields get their own keys. Tools that compute
  rewards from that endpoint would be off by 2/64 after F. This is an API matter, not consensus.

### 2. Readers

Every production read of a weight, and the totals each one multiplies:

| Reader | Prysm site | Weights read | Total under the base reward | Consensus |
| --- | --- | --- | --- | --- |
| Proposer reward for included attestations | `EpochParticipation` ([altair/attestation.go L191–243](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/attestation.go#L191-L243), weights at L214, L225, L236) and `RewardProposer` (denominator at [L252](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/attestation.go#L252)) | source, target, head, proposer, denominator | `helpers.TotalActiveBalance`, once per block ([L49](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/attestation.go#L49)) | yes |
| Flag rewards and penalties | `attestationDelta` ([altair/epoch_precompute.go L294–357](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L294-L357), weights at L311–314) | source, target, head, denominator | the precompute's `ActiveCurrentEpoch` ([L273](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L273), [L309](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L309)) | yes |
| Sync rewards | `SyncRewards` ([altair/block.go L164–175](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/block.go#L164-L175), weights at L172, L174) | sync, proposer, denominator | `helpers.TotalActiveBalance` ([L94](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/block.go#L94)) | yes |
| Block packing score | `newAttCandidates` ([proposer_attestations_electra.go L193–198](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/rpc/prysm/v1alpha1/validator/proposer_attestations_electra.go#L193-L198)), scored by `marginalRewardNumerator` ([L358–372](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/rpc/prysm/v1alpha1/validator/proposer_attestations_electra.go#L358-L372)) | source, target, head | caller's total ([L323](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/rpc/prysm/v1alpha1/validator/proposer_attestations_electra.go#L323)) | no, packing order only |
| `GetProposerRewardNumerator` | [electra/attestation.go L23, weights L77–79](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/electra/attestation.go#L23-L93) | source, target, head | caller's total | no; only a test calls it |
| Rewards API | attestation rewards through `AttestationsDelta` ([rpc/eth/rewards/handlers.go L332, L369](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/rpc/eth/rewards/handlers.go#L292-L370)); sync rewards ([L171](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/rpc/eth/rewards/handlers.go#L171)); block rewards replay the block's attestations and sync aggregate ([service.go L65, L120](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/rpc/eth/rewards/service.go#L35-L125)) | all, through the readers above | as above | no |
| Validator performance | `ComputeValidatorPerformance` runs the epoch precompute ([rpc/core/validator.go L86–98](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/rpc/core/validator.go#L86-L98)) | through `attestationDelta` | as above | no |

Readers that take no weight:

- **The base reward** is `increments × BaseRewardPerIncrement(total)`
  ([altair/reward.go L29–64](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/reward.go#L29-L64)).
  It takes the total as an argument and never the state's fork, so it follows whichever total its caller passes.
- **Inactivity.** Score updates
  ([epoch_precompute.go L81–136](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L81-L136))
  and the inactivity penalty ([L346–353](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L346-L353))
  read no weight, as in the spec.
- **Payload attestations.** `ProcessPayloadAttestations`
  ([gloas/payload_attestation.go L47](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/gloas/payload_attestation.go#L47))
  pays no one, and the spec removes payload attestations from PQ blocks
  ([beacon-chain.md L2406](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L2406)).
- **Light client.** Neither `beacon-chain/light-client` nor its RPC package reads a weight, a base reward or a total.

Two weight reads do not change at the upgrade. The proposer denominator is (64 − 8) · 64 / 8 = 448 in both forks
([spec L2524–2527](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L2524-L2527)),
and the target weight is 26 in both. Only source, head and sync move.

### 3. Caches

- **Weights are never cached.** Every reader in §2 reads `params.BeaconConfig()` at the call.
- **Total active balance.** An LRU of 4 entries
  ([cache/active_balance.go L17](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/cache/active_balance.go#L17)),
  keyed by the block root at the slot before the epoch's start, the current epoch and the validator count
  ([balance_cache_key.go L12–43](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/cache/balance_cache_key.go#L12-L43)).
  `TotalActiveBalance` fills it on a miss with every active validator's effective balance
  ([helpers/rewards_penalties.go L61–97](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/helpers/rewards_penalties.go#L61-L97)).
  Blocks with slashings or exits overwrite it with `ExitInformation`'s total
  ([transition_no_verify_sig.go L544, L586](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/transition/transition_no_verify_sig.go#L538-L590)).
  The key has no fork version, but the upgrade runs right after the slot enters F
  ([transition.go L295–330](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/transition/transition.go#L295-L330)),
  so every entry for F is filled from an upgraded state.
- **Square root.** `CachedSquareRoot` memoizes the last input
  ([math/math_helper.go L56–73](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/math/math_helper.go#L56-L73)).
  It is keyed by value, so it is right for any total.
- **Participation totals.** The epoch precompute builds them from scratch at every epoch end:
  `InitializePrecomputeValidators`
  ([epoch_precompute.go L28–69](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L28-L69)),
  then `ProcessEpochParticipation` ([L149–213](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L149-L213))
  and `UpdateBalance`
  ([precompute/attestation.go L174–200](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/epoch/precompute/attestation.go#L174-L200)).
  Nothing carries them between epochs. **Prysm has no progressive-balances cache**, unlike Teku and Lighthouse. What
  crosses the upgrade is the participation lists in the state, carried by the spec
  ([fork.md L556–557](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L556-L557)).
- **Activity is decided inline.** The precompute marks a validator active with `IsActiveValidatorUsingTrie`
  ([L53, L61](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L53-L67));
  eligibility is `IsActivePrevEpoch` or slashed and not withdrawable
  ([L299](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L299),
  [precompute/reward_penalty.go L193–195](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/epoch/precompute/reward_penalty.go#L193-L195)).
  Flags count only for validators so marked
  ([L192, L200, L208](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L183-L210)).
- **Fork choice has its own counter.** `UnrealizedCheckpoints`
  ([precompute/justification_finalization.go L19–30](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/epoch/precompute/justification_finalization.go#L19-L30)),
  called for every block by fork choice
  ([doubly-linked-tree/unrealized_justification.go L82](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/forkchoice/doubly-linked-tree/unrealized_justification.go#L82)),
  sums the state's flags through `UnrealizedCheckpointBalances`
  ([state-native/getters_participation.go L69–84](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/state/state-native/getters_participation.go#L69-L84),
  [stateutil/unrealized_justification.go L15–56](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/state/stateutil/unrealized_justification.go#L15-L56)).
  It tests previous-epoch activity inline at
  [L46–47](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/state/stateutil/unrealized_justification.go#L46-L47)
  and never goes through `processEpochGloas`.
- **Packing keeps a per-call base-reward map**
  ([proposer_attestations_electra.go L315–326](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/rpc/prysm/v1alpha1/validator/proposer_attestations_electra.go#L315-L326)),
  dropped after the call.

### 4. Crossing the upgrade

**The spec at the pin.** The upgrade carries both participation lists (fork.md L556–557) and writes an empty
attesting set for F−1
([fork.md L479–491](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L479-L491)).
From F the PQ weights apply. At the end of F:

- Justification counts F−1's core, which is empty
  ([beacon-chain.md L1880–1900](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1880-L1900)).
- `get_unslashed_participating_indices` reads `get_active_validator_indices(F−1)`, the empty set, so no flag counts.
- Eligibility is F−1's attesting set plus slashed validators that are not yet withdrawable
  ([L1373–1389](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1373-L1389)).
  Only those slashed validators are penalized, with PQ's 15 and 26, and only they have their inactivity scores updated.
- The base reward reads all active stake
  ([L1549–1564](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1549-L1564),
  [L1407–1426](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1407-L1426)).
  The flag-reward denominator is F−1's empty set, floored at one increment
  ([L1903–1951](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L1903-L1951)).

In F's blocks, attestations target F only. The proposer is paid PQ's weights over `get_attester_base_reward`
([L2502–2510](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L2502-L2510)),
and there is no sync aggregate
([L2121](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/beacon-chain.md#L2121)).

**Prysm as written.** The epoch dispatch is on the state's version
([transition.go L339–341](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/transition/transition.go#L333-L345)),
and the end of F runs on an upgraded state, so a version-keyed weight getter picks PQ's weights there. The end of
F−1 runs on a Heze state and picks Heze's. That boundary is right as long as the getter is keyed by the state, not by
the slot or the clock.

| Moment | Quantity | Prysm unported | Spec | Match |
| --- | --- | --- | --- | --- |
| End of F−1 (Heze state, F−2's flags) | weights, totals | Heze's 14/26/14/2/8 from the global config; totals rebuilt from the Heze state | Heze | yes, if the config keeps Heze's values |
| End of F (PQ state, F−1's flags) | weights | whatever the global config holds: one value for every fork | 15/26/15 | only with a version-keyed getter |
| | eligibility | every validator active in F−1 by inline test ([L61](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L61), [L299](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/altair/epoch_precompute.go#L299)) | empty set plus slashed | no |
| | flags counted | carried Heze F−1 flags of all those validators (L183–210) | none | no |
| | flag denominator | `ActiveCurrentEpoch`, all stake active in F (L309) | one increment | no |
| | base reward | `ActiveCurrentEpoch`, all stake active in F (L273) | `get_total_active_stake` | yes |
| | justification | Heze F−1 target votes against all active stake ([justification_finalization.go L57–66](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/epoch/precompute/justification_finalization.go#L57-L66)) | none count | no (trap 5 of client-traps) |
| | inactivity | +4 to every F−1-active validator without a target flag, −16 recovery to all outside a leak (L81–136) | slashed only | no |
| F's blocks | proposer weights | global config (L214–236) | 15/26/15 | only with a version-keyed getter |
| | base reward total | `TotalActiveBalance` over all active, from the upgraded state (§3) | `get_total_active_stake` | yes; a port that points `TotalActiveBalance` at the attesting set for churn breaks it (two-totals) |
| | orbit scaling of the proposer reward | none: `BaseRewardWithTotalBalance` | `get_attester_base_reward` | no, a port item outside the weights |
| | sync aggregate | processed for every block after Phase 0 ([transition_no_verify_sig.go L515–527](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/core/transition/transition_no_verify_sig.go#L515-L527)) | removed | no; needs a version gate |
| Fork choice during F | unrealized justification | carried F−1 flags against all active stake ([stateutil L46–47](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/state/stateutil/unrealized_justification.go#L46-L47)) | F−1's empty core | no |
| Rewards API, epoch F−1 | attestation rewards | read from the state at F's last slot ([handlers.go L217–250](https://github.com/OffchainLabs/prysm/blob/773bf8233575af5d05aed92fba912244510e652a/beacon-chain/rpc/eth/rewards/handlers.go#L217-L250)), so the same precompute as the end of F | nothing paid | no, reporting only |

**Weights alone split at F's first block with attestations.** Suppose a port keeps 14/26/14 after F. A newly set source
or head flag adds `br · 14` where the spec adds `br · 15`, so the proposer's reward differs by Σ br / 448 per flag,
which is far above one gwei on any real set. The reverse error splits on every pre-F block, so it would surface at
once in syncing. By reading, the PQ vectors catch both: `test_process_attestation` computes its expectation from
`PARTICIPATION_FLAG_WEIGHTS`
([L236–244](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/tests/core/pyspec/eth_consensus_specs/test/pq/block_processing/test_process_attestation.py#L236-L244)),
`test_process_rewards_and_penalties` hard-codes 15/26/15
([L8](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/tests/core/pyspec/eth_consensus_specs/test/pq/epoch_processing/test_process_rewards_and_penalties.py#L8)),
and the transition vectors put attested PQ blocks after Heze ones
([test_transition.py L240–245](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/tests/core/pyspec/eth_consensus_specs/test/pq/transition/test_transition.py#L240-L245)).

**Eligibility and flags at the end of F split there.** Unported, every validator that attested in F−1 is paid at the
end of F, and every one that did not is penalized. In the spec, only slashed validators move. This is a split at the
first block after F's end. I found no vector at the pin that reaches it: client-traps records that
`test_fork_epoch_before_not_rewarded_for_attesting` emits only the upgrade.

**A port's likely route back into the trap.** Steady state already forces a port to replace `IsActivePrevEpoch` with
membership of the previous attesting set. The previous Prysm review found that `ActiveValidatorIndices(F−1)` on the
upgraded state is served Heze's whole active set from the seed-keyed committee cache, because the empty set is never
cached ([prysm-client-review §1](2026-12-11-prysm-client-review.md)). A port that reads membership through that
accessor rather than from `attesting_sets` restores this trap exactly at the end of F.

### 5. The two trial fixes

**The flag reset (combined layer,
[`e140ec164`](https://github.com/ethlabs-org/consensus-specs/commit/e140ec164bba29b12423763f2d800f93fe225d5b); fork.md
L566–573 at `d0cc183d3`).** Both participation lists are zeroed at the upgrade. In Prysm, unported:

- Removes the end-of-F rewards: no validator has a previous-epoch flag, so `attestationDelta` pays nothing.
- Removes the end-of-F justification of F−1: `PrevEpochTargetAttested` floors at one increment.
- Removes the fork-choice twin: `UnrealizedCheckpointBalances` reads the zeroed list from the state, so the reset
  reaches a path that no change to epoch processing reaches.
- **Does not remove eligibility.** Every validator active in F−1 is still eligible by inline test, has no flags, and
  so takes source and target penalties of (15 + 26)/64 of its base reward and an inactivity-score update (+4, then
  the recovery outside a leak), with an inactivity penalty from the updated score. The spec penalizes only slashed validators. On mainnet this moves nearly every
  balance at the end of F, so it is not a corner case. The reset makes the eligibility trap louder, not quieter: before
  it, attesters were overpaid and non-attesters penalized; after it, everyone is penalized.
- Does not remove the seed-cache route of §4: that port gets Heze's set as F−1's eligible set and penalizes it all.

**Skip the end of F (skip-end-of-F layer,
[`894bfb901`](https://github.com/ethlabs-org/consensus-specs/commit/894bfb9014910644e98e04c989bf7df00324fbc3);
beacon-chain.md L1927, L1957, L1988 at `8ae51d434`, which also carries the reset at fork.md L570–577).** At the end of F,
justification is weighed with zero target balances, and inactivity updates and rewards return early. In Prysm:

- Removes every end-of-F epoch trap in §4: eligibility, flags, denominator, weights, inactivity and justification.
  None of them is read at the end of F. It holds even for a port that reads membership through the seed-keyed cache.
- **Needs a second skip in fork choice.** The spec's pulled-up tip calls `process_justification_and_finalization`
  ([phase0 fork-choice.md L778–792](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/phase0/fork-choice.md#L778-L792)),
  so it inherits the skip. Prysm's `UnrealizedCheckpoints` is a separate function (§3) and does not. Because the reset
  is in the same layer, F−1's flags are zero, so F−1 cannot be pulled up. But F's own target votes still count there:
  the spec's tips in F stay unjustified until the end of F+1, while Prysm's could show F justified by its pull-up
  during F (counted against all active stake if the core port is also missing, or against the core if it is not). A
  port must add `if epoch == PQForkEpoch` to `UnrealizedCheckpoints` as well as to `processEpochGloas`'s successor.
- Leaves the block-level items, which no layer touches: weights for proposer rewards in F's blocks (version-keyed
  getter), the sync aggregate gate, and orbit scaling.
- The rewards API must return nothing for epoch F−1; its precompute would otherwise report penalties for everyone.

**Verdict on the layers, for Prysm.** The reset removes two of the four end-of-F traps (rewards and justification, on
both paths) and makes the eligibility trap uniform. The skip, with the reset it contains, removes all four but adds
one duplicated condition in fork choice.

## Issues

These are client matters for a Prysm port; none needs a spec change.

1. **Weights have no fork dimension** (§1, §2). Add `TimelySourceWeightPQ`, `TimelyHeadWeightPQ` and
   `SyncRewardWeightPQ` (15, 15, 0) and one getter on the state, keyed by `state.Version()` as
   `InactivityPenaltyQuotient` is. Read it at the three consensus sites (`EpochParticipation`, `attestationDelta` via
   `AttestationsDelta`, `SyncRewards`) and the two packing sites. `SyncRewards` takes only a total today, so it needs
   the state or the weight passed in. About 40 lines.
2. **Eligibility and flags at the end of F** (§4). Set `IsActivePrevEpoch` from `attesting_sets[(E−1) % 3]` in the
   state, not from `ActiveValidatorIndices`, and make `UnrealizedCheckpointBalances` read the same set. This is needed in
   steady state anyway; F is where a shortcut through the seed-keyed cache shows.
3. **The sync aggregate** (§4). Gate `ProcessSyncAggregate` and its rewards-API callers on the version.
4. **If skip-end-of-F is adopted** (§5). Mirror the skip in `UnrealizedCheckpoints`, and have the rewards API answer
   epoch F−1 with nothing.
5. **The spec endpoint** (§1). Expose PQ's weights under their own keys or by fork, so tools can tell them apart.

A vector that would catch issue 2 at the pin: F−1 attested by part of Heze's stake, carried into F, with a block after
F's end checked for balances and inactivity scores. client-traps lists the same gap.

## Not checked

- No Prysm build or run; every result is by reading. Nothing in §4 or §5 was replayed.
- Whether the PQ transition vectors' pre-fork blocks carry attestations, which decides whether they reach the carried
  flags at all.
- The slasher, the validator client, the database, and HTTP endpoints other than rewards, performance and config spec.
- Other clients (#216, #218–#221) and the formal proofs (#215).
