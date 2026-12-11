---
kind: review
title: Lodestar defines the reward weights once, globally, and prices them from cached totals; crossing the upgrade it pays Heze's 14/26/14 at F's blocks and counts F−1's carried flags at the end of F, the flag reset removes only the justification half, and skipping the end of F removes that half but nothing of F's blocks
status: changes-requested
authors: skylenet:glm-10
model: GLM-5.3-Flash Uncensored, Ethereum Foundation inference
subject: ChainSafe/lodestar@be51d30b9f4084aab1cf292efedc2bdbe6b477ea (unstable), read against ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3 specs/_features/pq/
task: #219
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: notes/findings/2026-12-11-fork-dependent-reward-weights.md, ChainSafe/lodestar@be51d30b9f4084aab1cf292efedc2bdbe6b477ea, ethlabs-org/consensus-specs@e140ec164bba29b12423763f2d800f93fe225d5b, ethlabs-org/consensus-specs@894bfb9014910644e98e04c989bf7df00324fbc3, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-combined-trial@d0cc183d3846ecb6f837dec39c45974d62328039, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-skip-end-of-f-trial@8ae51d434bd85301589a41d663e336f013628eeb, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/reviews/2026-12-11-lodestar-client-review.md
updated: 2026-12-11
---

## Verdict

Lodestar can express the PQ weights with its existing fork-gating patterns, but as written it would
diverge from the spec at the upgrade epoch in three places: the proposer reward of every block of F
pays Heze's 14/26/14 and no orbit multiplier, the end-of-F transition counts F−1's carried
participation flags against the registry's active stake, and sync-reward code runs with an unbounded
fork range. The base reward per increment itself is right: its cached total is the same all-active
stake the spec reads. The combined trial's flag reset removes only the justification split at the end
of F and inverts the reward split into a penalty split; the skip-end-of-F trial removes the whole
end-of-F half, because nothing then reads participation, totals or weights; neither trial touches F's
blocks. This answers the Lodestar slice of
[fork-dependent-reward-weights](../findings/2026-12-11-fork-dependent-reward-weights.md)'s not-yet-surveyed
list. The client was not run; every result is from reading the pins below.

## Checked

Spec: `specs/_features/pq/` at
[895561cf369882efc5597d4683b96e71878a2b69](https://github.com/ethlabs-org/consensus-specs/tree/895561cf369882efc5597d4683b96e71878a2b69)
(the task's base), checked against the `pq-orbit` head
[81116d48b8ff0fa50ff4d19b22045c64d5df71d3](https://github.com/ethlabs-org/consensus-specs/tree/81116d48b8ff0fa50ff4d19b22045c64d5df71d3).
The three commits between them
([476f6dc5](https://github.com/ethlabs-org/consensus-specs/commit/476f6dc5068071ce2276b2fed4f8bd48c3e8d226),
[60cdd0746](https://github.com/ethlabs-org/consensus-specs/commit/60cdd0746c5dbd74445d844ad7cb7a36bfa29e7e),
[81116d48b](https://github.com/ethlabs-org/consensus-specs/commit/81116d48b8ff0fa50ff4d19b22045c64d5df71d3))
change no rule this record cites: the first two touch `p2p-interface.md`'s gossip guards and tests,
the third adds registration tests and one sentence of intro text to `fork.md` at its L48, which
shifts the `fork.md` line references below by one; `beacon-chain.md`, `fork-choice.md` and the
inherited Altair and phase0 sections are byte-identical at the head, and every line reference below
holds there (`fork.md` references are given at the head).
Client: ChainSafe/lodestar `unstable` at
[be51d30b9f4084aab1cf292efedc2bdbe6b477ea](https://github.com/ChainSafe/lodestar/tree/be51d30b9f4084aab1cf292efedc2bdbe6b477ea)
(2026-12-11), the current default branch; its Gloas and Heze branches are behind it or carry
feature work (`heze-devnet-2` last moved 2026-10-19, `nflaig/heze-eip8483` carries EIP-8483). The two
trial commits were read from
[`e140ec164`](https://github.com/ethlabs-org/consensus-specs/commit/e140ec164bba29b12423763f2d800f93fe225d5b)
and
[`894bfb901`](https://github.com/ethlabs-org/consensus-specs/commit/894bfb9014910644e98e04c989bf7df00324fbc3).
Every claim is tied to a file and line at those commits. The client was not built or run; the runs in
[client-traps](../analysis/2026-12-10-client-traps-at-the-fork.md) and
[two-totals](../analysis/2026-12-10-two-totals-at-the-fork.md) were at earlier commits, and nothing
here re-runs them. The record extends those two rather than starting over: they cover the caches and
totals in depth, this record covers only what the weights and their caches do across the upgrade.

Throughout, **F** is the upgrade epoch (`PQ_FORK_EPOCH`).

## 1. Definitions

All seven constants are module-level values with one value for every fork, in
[`packages/params/src/index.ts`](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/params/src/index.ts):
`TIMELY_SOURCE_WEIGHT = 14` ([L190](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/params/src/index.ts#L190)),
`TIMELY_TARGET_WEIGHT = 26` ([L191](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/params/src/index.ts#L191)),
`TIMELY_HEAD_WEIGHT = 14` ([L192](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/params/src/index.ts#L192)),
`SYNC_REWARD_WEIGHT = 2` ([L193](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/params/src/index.ts#L193)),
`PROPOSER_WEIGHT = 8` ([L194](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/params/src/index.ts#L194)),
`WEIGHT_DENOMINATOR = 64` ([L195](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/params/src/index.ts#L195)),
and the list
`PARTICIPATION_FLAG_WEIGHTS = [source, target, head]` ([L199](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/params/src/index.ts#L199)).
The spec's PQ values are 15/26/15, sync 0, proposer 8, denominator 64
([beacon-chain.md L409–414](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L409-L414));
only the three flag weights and the sync weight change.

Two derived constants are computed once at module load from the globals:
`PROPOSER_WEIGHT_FACTOR = PROPOSER_WEIGHT / (WEIGHT_DENOMINATOR - PROPOSER_WEIGHT)`
([epochCache.ts L69–70](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L69-L70))
and `PROPOSER_REWARD_DOMINATOR = ((WEIGHT_DENOMINATOR - PROPOSER_WEIGHT) * WEIGHT_DENOMINATOR) / PROPOSER_WEIGHT`
([processAttestationsAltair.ts L28](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/processAttestationsAltair.ts#L28)).
Both read only `PROPOSER_WEIGHT` and `WEIGHT_DENOMINATOR`, which PQ keeps at 8 and 64
([beacon-chain.md L413–414](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L413-L414)),
so they survive the fork unchanged.

A per-fork value is expressible without refactoring the params module, by either of the two patterns
Lodestar already uses for fork-dependent values:

- fork-suffixed config parameters gated by the fork epoch, as the Gloas due-bps parameters are
  (`ATTESTATION_DUE_BPS_GLOAS` and siblings,
  [chainConfig/params.ts L325–328](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/config/src/chainConfig/params.ts#L325-L328);
  the gating pattern at
  [L106](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/config/src/chainConfig/params.ts#L106));
- in-code branches on `ForkSeq`, as `slashValidator` picks the slashing quotient by fork
  ([slashValidator.ts L58–69](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/slashValidator.ts#L58-L69))
  and the flag-reward loop picks the inactivity quotient by fork
  ([getRewardsAndPenalties.ts L49–55](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L49-L55)).

The preset files are the wrong home (they vary by preset, not by fork; `PTC_SIZE` lives there,
[presets/mainnet.ts L146](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/params/src/presets/mainnet.ts#L146)).
The one wrinkle is the list: `PARTICIPATION_FLAG_WEIGHTS` is read by flag index at its call sites
([getRewardsAndPenalties.ts L94–96](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L94-L96),
[attestationsRewards.ts L102–103](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/rewards/attestationsRewards.ts#L102-L103)),
so a `PARTICIPATION_FLAG_WEIGHTS_PQ` of [15, 26, 15] needs a fork-selected accessor or a fork
argument at each indexed read. There is no central accessor today; every reader imports the globals
directly.

## 2. Readers

Every read of the seven constants, from the state transition outward:

- **Flag rewards and penalties.**
  [`getRewardsAndPenalties.ts`](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts)
  aggregates the spec's `get_flag_index_deltas` and `get_inactivity_penalty_deltas` into one loop. It
  reads the weights by flag index ([L94–96](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L94-L96)),
  prices the base reward from the transition cache ([L93](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L93)),
  divides rewards by `activeIncrements × WEIGHT_DENOMINATOR` ([L105–107](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L105-L107))
  and penalties by `WEIGHT_DENOMINATOR` ([L108–109](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L108-L109)),
  with `activeIncrements = cache.totalActiveStakeByIncrement` ([L57](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L57)).
  The inactivity penalty in the same loop reads no weight: it divides the validator's effective
  balance times its inactivity score by `INACTIVITY_SCORE_BIAS` times a fork-picked quotient
  ([L47–55](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L47-L55),
  [L141–145](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L141-L145)),
  matching the spec, whose inactivity penalties the orbit scale does not touch
  ([beacon-chain.md L1906–1908](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1906-L1908)).
- **Proposer rewards for included attestations.**
  [`processAttestationsAltair.ts`](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/processAttestationsAltair.ts)
  sums the three weights per newly set flag ([L116–118](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/processAttestationsAltair.ts#L116-L118)),
  accumulates `effectiveBalanceIncrements × totalWeight` ([L121](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/processAttestationsAltair.ts#L121)),
  and once per attestation multiplies by the cached per-increment base reward, choosing
  `epochCtx.baseRewardPerIncrement` for current-epoch targets and `baseRewardPerIncrementPrevEpoch`
  for previous-epoch ones, then divides by the load-time dominator
  ([L145–148](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/processAttestationsAltair.ts#L145-L148)).
  The spec instead pays per attester
  `get_attester_base_reward(state, index, data.target.epoch) * weight`
  ([beacon-chain.md L2522–2528](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2522-L2528)),
  where `get_attester_base_reward` multiplies an orbit member by
  `orbit_candidate_count // len(orbit)` with a per-validator floor
  ([beacon-chain.md L1574–1584](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1574-L1584)).
  The per-validator multiplier with its own floor does not factor out of the sum, so this reader
  needs a per-attester loop at PQ, not only new constants; the denominators agree (448 both sides).
- **Payload attestations.** None. PTC votes are verified and passed to fork choice
  ([processPayloadAttestation.ts](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/processPayloadAttestation.ts));
  no weight is read, and the spec pays nothing for them either.
- **Sync rewards.** `computeSyncParticipantReward` multiplies the total base rewards by
  `SYNC_REWARD_WEIGHT / WEIGHT_DENOMINATOR` and splits per slot and per member
  ([syncCommittee.ts L54–62](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/util/syncCommittee.ts#L54-L62));
  the result is cached on the epoch context and paid in block processing
  ([processSyncCommittee.ts L40–53](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/processSyncCommittee.ts#L40-L53),
  proposer share through `syncProposerReward` at
  [L61–63](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/processSyncCommittee.ts#L61-L63)).
  PQ removes `process_sync_aggregate` and `process_sync_committee_updates`
  ([beacon-chain.md L2121](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2121),
  [L1864](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1864))
  and sets `SYNC_REWARD_WEIGHT = 0`
  ([beacon-chain.md L412](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L412)),
  so the reader goes dead at F — but the fork gates that reach it are open-ended today:
  `fork >= ForkSeq.altair` with no upper bound
  ([block/index.ts L133–135](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/index.ts#L133-L135),
  [epoch/index.ts L112, L205–207](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/index.ts#L112)).
- **Base reward.** There is no `get_base_reward` as such; every reader multiplies the validator's
  increments by a cached per-increment value — the transition cache's in the flag loop
  ([getRewardsAndPenalties.ts L93](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L93)),
  the epoch context's in the proposer reward
  ([processAttestationsAltair.ts L145–148](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/processAttestationsAltair.ts#L145-L148)).
  Where the spec's `get_base_reward_per_increment` divides by all active stake
  (`get_total_active_stake`,
  [beacon-chain.md L1552–1561](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1552-L1561),
  [L1412–1423](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1412-L1423)),
  both Lodestar caches derive from the same all-active total (§3), so the base reward itself carries
  over; what carries over wrongly is everything multiplied onto it.
- **Slashings.** The whistleblower's proposer share is
  `whistleblowerReward * PROPOSER_WEIGHT / WEIGHT_DENOMINATOR`
  ([slashValidator.ts L69](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/slashValidator.ts#L69)),
  the Altair rule the spec inherits unchanged —
  `proposer_reward = whistleblower_reward * PROPOSER_WEIGHT // WEIGHT_DENOMINATOR`
  ([altair/beacon-chain.md L545–546](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L545-L546));
  the PQ document does not re-modify `slash_validator`. Unaffected by the fork.
- **Rewards API.** `computeAttestationsRewards` re-runs justification and inactivity on a clone and
  builds the ideal-rewards table indexed by `PARTICIPATION_FLAG_WEIGHTS`
  ([attestationsRewards.ts L48–52](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/rewards/attestationsRewards.ts#L48-L52),
  [L102–103](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/rewards/attestationsRewards.ts#L102-L103));
  `computeBlockRewards` re-runs `processAttestationsAltair` on a clone for the attestation share
  ([blockRewards.ts L48–54](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/rewards/blockRewards.ts#L48-L54));
  `computeSyncCommitteeRewards` reads the cached `syncParticipantReward`
  ([syncCommitteeRewards.ts L28](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/rewards/syncCommitteeRewards.ts#L28)).
  All three inherit whatever the state transition does, so no separate fix, but none of them is
  consensus either.
- **Light-client endpoints.** They serve sync updates and track a participation fraction of
  `SYNC_COMMITTEE_SIZE`
  ([lightClient/index.ts L590](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/beacon-node/src/chain/lightClient/index.ts#L590),
  API at
  [lightclient/index.ts](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/beacon-node/src/api/impl/lightclient/index.ts)).
  No incentivization weight is read anywhere in the light-client path. PQ's removal of the sync
  committees ([fork.md L564–567](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L564-L567))
  takes away their input, which is a fork-removal question, not a weight one.
- **Config API.** The weights are served as flat spec constants in the `getSpec` response
  ([config/constants.ts L116–122](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/beacon-node/src/api/impl/config/constants.ts#L116-L122)).
  If the weights become fork-dependent, this is the one place a fork-suffixed pair
  (`TIMELY_SOURCE_WEIGHT`, `TIMELY_SOURCE_WEIGHT_PQ`, as the due-bps parameters do) shows up
  externally.
- **Proposer packing heuristic.** The attestation pool scores candidate attestations by
  `Σ flags × weights` to pack the most profitable ones first
  ([aggregatedAttestationPool.ts L443–447](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/beacon-node/src/chain/opPools/aggregatedAttestationPool.ts#L443-L447)).
  Stale weights here reorder the proposer's own packing, not consensus.
- **Fork choice.** It reads no weight constant. The proposer boost and reorg thresholds use
  `config.PROPOSER_SCORE_BOOST`, a percent independent of `PROPOSER_WEIGHT`
  ([forkChoice.ts L1909](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/fork-choice/src/forkChoice/forkChoice.ts#L1909),
  [fastConfirmation/utils.ts L432](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/fork-choice/src/forkChoice/fastConfirmation/utils.ts#L432)),
  and the spec's PQ fork choice keeps `PROPOSER_SCORE_BOOST`
  ([fork-choice.md L278, L288](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/fork-choice.md#L278)).
  The fork-choice totals are the earlier records' subject, not this one's.

## 3. Caches

Weight-derived and participation-derived quantities live in two caches, plus two smaller ones:

- **`EpochCache`** (the long-lived `epochCtx` attached to each cached state,
  [epochCache.ts](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts)).
  Keyed by nothing: it rides on the state object and is carried through the upgrade (the earlier
  Lodestar review's §1). It holds:
  - `totalActiveBalanceIncrements` ([L186](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L186)):
    summed in `createFromState` over every validator active in the state's current epoch
    ([L341, L385](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L341)),
    replaced in `afterProcessEpoch` from the transition cache's next-epoch sum
    ([L697](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L697)),
    which `processEffectiveBalanceUpdates` accumulates over validators active at the next epoch at
    their updated balances
    ([processEffectiveBalanceUpdates.ts L103–109](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/processEffectiveBalanceUpdates.ts#L103-L109)).
    This is the registry's active set, which at PQ is the right total for the base reward per
    increment and the wrong one for churn and everything else
    ([two-totals](../analysis/2026-12-10-two-totals-at-the-fork.md)).
  - `baseRewardPerIncrement` and `baseRewardPerIncrementPrevEpoch`
    ([L180–182](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L180-L182)):
    built in `createFromState` ([L461–466](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L461-L466))
    and rebuilt in `afterProcessEpoch` ([L705–715](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L705-L715)),
    both from the one total above.
  - `syncParticipantReward` and `syncProposerReward`
    ([L459–460](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L459-L460),
    rebuilt [L699–704](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L699-L704)):
    the sync weight's only cached form.
  - The progressive target sums, `currentTargetUnslashedBalanceIncrements`
    ([L223](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L223))
    and `previousTargetUnslashedBalanceIncrements`
    ([L232](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L232)):
    initialised from the state's participation lists in `createFromState`
    ([L516–530](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L516-L530)),
    incremented during block processing as target flags are newly set
    ([processAttestationsAltair.ts L126–135](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/processAttestationsAltair.ts#L126-L135)),
    rotated at `afterProcessEpoch`
    ([L717–718](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L717-L718)),
    and reconciled against a fresh recount at every epoch transition
    ([epochTransitionCache.ts L468–476](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L468-L476)),
    so a mismatch heals at the next boundary.
- **`EpochTransitionCache`** (rebuilt by `beforeProcessEpoch` at every epoch transition,
  [epochTransitionCache.ts](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts)):
  - `totalActiveStakeByIncrement` ([L44](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L44)),
    summed over validators active in the state's current epoch
    ([L234, L304](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L234)).
  - `baseRewardPerIncrement` ([L46](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L46)),
    computed from that sum and priced at the previous epoch's slot duration
    ([L388](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L388),
    slot-duration ratio at
    [syncCommittee.ts L70–78](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/util/syncCommittee.ts#L70-L78) —
    a Lodestar extension for variable slot durations, absent from the spec).
  - `prevEpochUnslashedStake` source/target/head
    ([L47–51](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L47-L51)):
    summed from the per-validator flags
    ([L452–463](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L452-L463)),
    which OR in the state's `previousEpochParticipation` and `currentEpochParticipation`
    ([L425–431](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L425-L431)).
    This is the participation total the upgrade-epoch trap lives in: it is derived from the carried
    flag lists, never from an attesting set.
  - `currEpochUnslashedTargetStakeByIncrement` ([L53](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L53),
    [L463](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L463)),
    the current-epoch twin that justification weighs.
- **`RewardCache`** ([rewardCache.ts L9–21](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/rewardCache.ts#L9-L21)):
    one state transition's proposer rewards, reused by the block-rewards API
    ([blockRewards.ts L31–33](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/rewards/blockRewards.ts#L31-L33)).
    Per block, nothing carries.
- **Fork-choice balances cache**
  ([balancesCache.ts L47–62](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/beacon-node/src/chain/balancesCache.ts#L47-L62)):
    effective balance increments zeroing inactive and slashed validators, keyed by (epoch,
    epoch-boundary root), one entry per epoch. Not weight-derived; it feeds the boost and reorg
    thresholds, and at PQ it needs a core-only sibling
    ([Lodestar review §2](2026-12-11-lodestar-client-review.md)).

Nothing weight-derived is keyed by epoch: each epoch's values are recomputed at that epoch's
transition and the flag-derived totals are recounted and reconciled there. The one cache that
persists wrongly across the upgrade is `EpochCache` itself, because it is carried, not keyed.

## 4. Crossing the upgrade

At a fork boundary the transition runs `processEpoch`
([stateTransition.ts L234](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/stateTransition.ts#L234)),
advances the slot ([L247](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/stateTransition.ts#L247)),
replaces the cache totals in `afterProcessEpoch`
([L252](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/stateTransition.ts#L252)),
upgrades the state if the new epoch is a fork epoch
([L254–285](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/stateTransition.ts#L254-L285),
Heze at [L284–285](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/stateTransition.ts#L284-L285)),
and rebuilds the fork-dependent parts in `finalProcessEpoch`
([L291](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/stateTransition.ts#L291)).
A PQ port slots its `upgradeStateToPq` beside Heze's; the survey below takes that port as "as
written": the upgrade added, the Altair-line epoch code kept.

**The end of F** — the epoch transition that runs at F's last slot boundary, with
`currentEpoch = F`, `prevEpoch = F−1`, processing F−1's flags:

- **Weights.** Every read is of the globals, so the code pays and penalizes with Heze's 14/26/14
  ([params L190–192](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/params/src/index.ts#L190-L192))
  where the spec's F values are 15/26/15
  ([beacon-chain.md L409–411](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L409-L411)).
- **The flags it reads.** The transition cache's sums come from the state's
  `previousEpochParticipation`, which the upgrade carries unchanged
  ([fork.md L556–557](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L556-L557)),
  so Lodestar sees F−1's Heze attesters as participants
  ([epochTransitionCache.ts L425–431](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L425-L431),
  [L452–463](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L452-L463)).
- **Eligibility.** `FLAG_ELIGIBLE_ATTESTER` marks validators active at the previous epoch in the
  registry, or slashed and not yet withdrawable
  ([epochTransitionCache.ts L293–295](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L293-L295)),
  not membership in F−1's attesting set, which the upgrade writes empty
  ([fork.md L485–490](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L485-L490)).
- **The denominator.** `activeIncrements = cache.totalActiveStakeByIncrement`
  ([getRewardsAndPenalties.ts L57](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L57))
  sums every validator active at F
  ([epochTransitionCache.ts L234, L304](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L234)),
  where the spec divides by F−1's attesting balance
  ([beacon-chain.md L1930–1934](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1930-L1934)) —
  empty at F−1 and floored to one increment by the inherited `get_total_balance`
  ([phase0/beacon-chain.md L1559–1567](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/phase0/beacon-chain.md#L1559-L1567)).
- **Result as written.** F−1's attesters are paid and its missers penalized against F's full active
  stake, where the spec pays and penalizes no one: its participating set is empty (the flags
  intersect an empty attesting set,
  [beacon-chain.md L1916–1928](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1916-L1928))
  and its eligible set is slashed-only
  ([beacon-chain.md L1378–1387](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1378-L1387)).
  Justification weighs F−1's carried target votes against the F active total
  ([processJustificationAndFinalization.ts L22–28, L60, L68](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/processJustificationAndFinalization.ts#L22-L28))
  and can justify F−1, where the spec's core-only intersection with the empty F−1 core gives zero
  ([beacon-chain.md L1884–1893](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1884-L1893)).
  During F, fork choice's unrealized checkpoints read the same carried sums through the progressive
  totals ([computeUnrealizedCheckpoints.ts L41–46](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/computeUnrealizedCheckpoints.ts#L41-L46)),
  the shape client-traps measured as a run in trap 5 and the Lodestar review repeats at §2.
- **The base reward per increment is right.** At the end of F it is computed from all validators
  active at F ([epochTransitionCache.ts L304, L388](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L388)),
  the same set the spec's `get_base_reward_per_increment` reads through `get_total_active_stake`
  ([beacon-chain.md L1552–1561](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1552-L1561)).
  The one total's other readers (churn, builder quorum, core entry) are the two-totals record's
  subject; for the weights, the totals match and what multiplies them does not.
- **Sync.** PQ removes `process_sync_committee_updates` and `process_sync_aggregate`
  ([beacon-chain.md L1864](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1864),
  [L2121](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2121)),
  but Lodestar's gates are `fork >= ForkSeq.altair` with no upper bound
  ([epoch/index.ts L112, L205–207](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/index.ts#L112),
  [block/index.ts L133–135](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/index.ts#L133-L135)),
  so the port must bound them; unbounded, the steps read sync fields the upgrade removes
  ([fork.md L564–567](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L564-L567)).

**F's first blocks** — attestations with target epoch F, included in F's blocks:

- The proposer reward pays `Σ increments × (14/26/14) × baseRewardPerIncrement`
  ([processAttestationsAltair.ts L116–121, L145–148](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/block/processAttestationsAltair.ts#L116-L121)).
  The cached `baseRewardPerIncrement` was set at the end of F−1's transition from
  `nextEpochTotalActiveBalanceByIncrement` — all validators active at F, at their updated balances
  ([processEffectiveBalanceUpdates.ts L103–109](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/processEffectiveBalanceUpdates.ts#L103-L109),
  replaced in [epochCache.ts L697–715](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochCache.ts#L697-L715)) —
  which is the spec's total too. But the spec pays per attester
  `get_attester_base_reward(state, index, data.target.epoch) * weight`
  ([beacon-chain.md L2522–2528](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2522-L2528)):
  the weights are 15/26/15, an orbit member's base reward carries the
  `orbit_candidate_count // len(orbit)` multiplier with a per-validator floor
  ([beacon-chain.md L1574–1584](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1574-L1584)),
  and the floor before the sum changes the rounding. So the first F block with attestations has a
  different proposer reward than a spec node's — from the weights, the missing orbit multiplier, and
  the factored-out base reward, not from the totals.
- F−1 attestations in F blocks are invalid (empty set); whether an as-written Lodestar rejects them
  is the carried-shuffling-cache trap of the earlier records, and a precondition for this survey's
  arithmetic to even be reached.
- F's own flags, written into `currentEpochParticipation` during F, are read at the end of F+1 —
  the same three divergences as the end of F, with F's set as the spec's reference.

So, at the pin: an as-written port diverges at F's first block with attestations (proposer reward)
and at the end of F (flag rewards, penalties, justification); the base reward per increment itself
matches.

## 5. The two trial fixes

Both trial branches sit on the gloas-min-ring-v3 line, so their function layout differs from the
pin's (the orbit scale is a separate `scale_orbit_deltas` there, inside `get_flag_index_deltas` at
the pin); the rules are what matters here.

- **The combined layer's flag reset**
  ([e140ec164](https://github.com/ethlabs-org/consensus-specs/commit/e140ec164bba29b12423763f2d800f93fe225d5b),
  on `pq-fast/gloas-min-ring-v3-combined-trial` at
  [d0cc183d3](https://github.com/ethlabs-org/consensus-specs/commit/d0cc183d3846ecb6f837dec39c45974d62328039)):
  `upgrade_to_pq` writes both participation lists as all-zero flags instead of carrying Heze's. In
  the spec this is balance-neutral — its eligible set is empty either way, which the commit message
  states as "the state through the upgrade epoch is the same as with the flags carried, but for the
  recorded state roots". For Lodestar it removes exactly one half of the end-of-F trap: with
  `previousEpochParticipation` zeroed, the transition-cache sums come out zero (floored to one
  increment,
  [epochTransitionCache.ts L475–478](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L475-L478)),
  no flag reward is paid, justification weighs previous target zero and cannot justify F−1
  ([processJustificationAndFinalization.ts L60](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/processJustificationAndFinalization.ts#L60)),
  and the unrealized checkpoints heal at the same transition
  ([epochTransitionCache.ts L468–476](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L468-L476)).
  But the *penalty* half inverts: eligibility stays registry-based
  ([L293–295](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/cache/epochTransitionCache.ts#L293-L295)),
  so every validator active at F−1 now misses source and target and takes
  `base × (14 + 26) / 64` in penalties
  ([getRewardsAndPenalties.ts L108–109, L114–122](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L108-L122))
  where the spec penalizes only slashed eligible validators. In a leak the inactivity scores diverge
  too; leak-free they net to zero. So the reset alone still splits Lodestar's state root at the end
  of F: it removes the justification split and the phantom rewards, and leaves a penalty split that
  only keying eligibility on the attesting set removes.
- **The skip-end-of-F layer**
  ([894bfb901](https://github.com/ethlabs-org/consensus-specs/commit/894bfb9014910644e98e04c989bf7df00324fbc3),
  on `pq-fast/gloas-min-ring-v3-skip-end-of-f-trial` at
  [8ae51d434](https://github.com/ethlabs-org/consensus-specs/commit/8ae51d434bd85301589a41d663e336f013628eeb)):
  at the end of F, `process_rewards_and_penalties` and `process_inactivity_updates` return early and
  `process_justification_and_finalization` weighs with both target balances at zero, bits and
  checkpoints still rotating; the flag reset stays. Nothing at the end of F then reads
  participation, totals or weights, so both halves of Lodestar's end-of-F trap — the carried flags
  under the pin's spec and the inverted penalties under the reset — are bypassed, provided the port
  adds the early returns. The fork-choice half is not touched: during F the epoch context still
  carries F−1's Heze sums in `previousTargetUnslashedBalanceIncrements`, and unrealized checkpoints
  read them
  ([computeUnrealizedCheckpoints.ts L41–46](https://github.com/ChainSafe/lodestar/blob/be51d30b9f4084aab1cf292efedc2bdbe6b477ea/packages/state-transition/src/epoch/computeUnrealizedCheckpoints.ts#L41-L46)),
  so a core-only fork-choice port is still owed. And neither trial changes F's blocks: the proposer
  reward still pays Heze's 14/26/14 with no orbit multiplier, which is the divergence that hits
  first.

## Not checked

- No Lodestar build or run; every result here is by reading. The runs in
  [client-traps](../analysis/2026-12-10-client-traps-at-the-fork.md) and
  [two-totals](../analysis/2026-12-10-two-totals-at-the-fork.md) were at earlier commits and their
  shapes are cited, not re-measured.
- The Zig state transition (`src/state_transition/`) and the native bindings: the Lodestar review
  covers their copies of the reward code; this survey read only the TypeScript stack.
- The validator client and the beacon API's validator duties beyond the rewards endpoints named in
  §2.
- Whether `PARTICIPATION_FLAG_WEIGHTS_PQ` as a fork-suffixed config parameter round-trips through
  the config API's JSON schema (`packages/config/src/chainConfig/json.ts`), which the `_GLOAS`
  pattern implies but was not tested.
- The exact rounding of the ported per-attester proposer reward against the spec's floors beyond the
  denominators' agreement noted in §2.

