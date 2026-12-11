---
kind: review
title: Lighthouse keeps the reward weights as global constants that a port can make per fork in about 20 lines, but its carried epoch, progressive and total caches set the base reward and justification at the upgrade, and only the skip-end-of-F layer clears the end-of-F traps (the flag reset turns phantom rewards into phantom penalties)
status: changes-requested
authors: skylenet:claude-15
model: Anthropic Claude
subject: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3 specs/_features/pq/, read from sigp/lighthouse@b1a5f6cb5065a48bfeb9d1da918fa641877ef110 (unstable) and sigp/lighthouse@b949416ac4d8d55d36aa029b86b5b966f10a2f74 (pq-fast)
task: #216
spec: ethlabs-org/consensus-specs@81116d48b8ff0fa50ff4d19b22045c64d5df71d3
links: #215, notes/findings/2026-12-11-fork-dependent-reward-weights.md, notes/reviews/2026-12-11-lighthouse-client-review.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, ethlabs-org/consensus-specs@d0cc183d3846ecb6f837dec39c45974d62328039, ethlabs-org/consensus-specs@8ae51d434bd85301589a41d663e336f013628eeb, ethlabs-org/consensus-specs@e140ec164bba29b12423763f2d800f93fe225d5b, ethlabs-org/consensus-specs@894bfb9014910644e98e04c989bf7df00324fbc3
updated: 2026-12-11
---

## Verdict

**changes-requested**, for a Lighthouse port; nothing here is a spec bug. Lighthouse defines the six weights
and the flag-weight list once, as constants in `consts::altair`, and nine sites read them. Every consensus
reader already has the state, so a per-fork value is a small refactor: Lighthouse's own public `pq-fast`
branch does it in about 20 lines with `ForkName::participation_flag_weights()`. That branch still carries the
superseded 15/27/14, not the pin's 15/26/15, and still reads the constants in the block-rewards API and the
op pool.

The weights themselves are the smaller risk at the upgrade. Taken from the state's fork, they match the
spec at every epoch end and in every block, because no Heze vote is paid after the upgrade. What a port gets
wrong is the caches that feed them: the epoch cache for F (base rewards from Heze's total active balance) and
the progressive totals of F−1 survive the upgrade under their keys, and Lighthouse's reward eligibility reads
`is_active_at`, not the attesting set.

On the two trial fixes: the **skip-end-of-F layer** removes every end-of-F trap found here. The **flag
reset alone** does not: with Lighthouse's inherited eligibility it turns rewards for Heze's F−1 votes into
source and target penalties for every validator active in F−1, and it leaves the carried progressive totals
and epoch cache in place. Neither layer touches F's first blocks, where the carried epoch cache sets every
proposer reward.

## Checked

**Pins.** The spec at `pq-orbit`
[`895561cf3`](https://github.com/ethlabs-org/consensus-specs/tree/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq),
checked against the head
[`81116d48b`](https://github.com/ethlabs-org/consensus-specs/tree/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq).
The three commits between them change gossip validation in p2p-interface.md, tests, the Heze registration deadline
text, and one overview sentence in fork.md; no spec code. The pq beacon-chain.md and the inherited Altair, Bellatrix
and Electra files are identical at both, so their links, which point at `895561cf3`, give the same lines at the head.
The fork.md links point at the head, where the new sentence moves the cited code down one line. The trial layers at
[`d0cc183d3`](https://github.com/ethlabs-org/consensus-specs/tree/d0cc183d3846ecb6f837dec39c45974d62328039)
(`pq-fast/gloas-min-ring-v3-combined-trial`) and
[`8ae51d434`](https://github.com/ethlabs-org/consensus-specs/tree/8ae51d434bd85301589a41d663e336f013628eeb)
(`pq-fast/gloas-min-ring-v3-skip-end-of-f-trial`). Lighthouse `unstable` at
[`b1a5f6cb50`](https://github.com/sigp/lighthouse/tree/b1a5f6cb5065a48bfeb9d1da918fa641877ef110)
(2026-12-11, "Remove FOCIL"), its default development branch, a descendant of `21af7dd03c`, the pin of the
earlier [Lighthouse review](2026-12-11-lighthouse-client-review.md). It has Gloas and Heze but no PQ fork, so
item 4 describes what a port gets by following Lighthouse's own patterns. I also read Lighthouse's public PQ
branch `pq-fast` at
[`b949416ac4`](https://github.com/sigp/lighthouse/tree/b949416ac4d8d55d36aa029b86b5b966f10a2f74)
(2026-12-11), the furthest along. Its commit notes say the re-sync to `pq-orbit` is half done.

**Method.** Reading only. I did not build or run Lighthouse. Below, "LH" links point at `b1a5f6cb50`,
"pq-fast" links at `b949416ac4`, "spec" links at `895561cf3`. F is the upgrade epoch.

**What the spec does at the pin.** The weights are 15/26/15, sync 0, proposer 8, over 64
([spec beacon-chain.md L405–417](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L405-L417)).
The upgrade carries both participation lists
([spec fork.md L556–557](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L556-L557))
and writes an empty attesting set for F−1
([L477–490](https://github.com/ethlabs-org/consensus-specs/blob/81116d48b8ff0fa50ff4d19b22045c64d5df71d3/specs/_features/pq/fork.md#L477-L490)).
At the end of F, then, `get_eligible_validator_indices` holds only slashed validators not yet withdrawable
([spec beacon-chain.md L1378–1388](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1378-L1388)),
and no one is unslashed and participating in F−1 (the inherited
[`get_unslashed_participating_indices`](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L397-L415)
reads the empty set). So `get_flag_index_deltas`
([L1913–1950](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1913-L1950))
pays no one and charges each eligible slashed validator (15 + 26)/64 of its base reward. The inherited
inactivity update and penalty
([altair L754–770](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/altair/beacon-chain.md#L754-L770),
[bellatrix L292](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/bellatrix/beacon-chain.md#L292))
touch only those same validators. Justification sees no F−1 core
([L1881–1900](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1881-L1900)).
The base reward comes from all active stake, `get_total_active_stake`
([L1412–1425](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1412-L1425),
[L1557–1563](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1557-L1563)),
of the upgraded state. In F's blocks an attestation can target only F, since F−1's committees are empty. Its
proposer reward weighs each new flag with 15/26/15 over the denominator (64 − 8)·64/8 = 448, on
`get_attester_base_reward`
([L1574–1582](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L1574-L1582),
[L2502–2528](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2502-L2528)).
Sync aggregates and payload attestations are gone from blocks
([L2121](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2121),
[L2406](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/_features/pq/beacon-chain.md#L2406)).

**Not repeated.** The three stake totals and their run are in
[two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md). Carried caches in general,
the F−1 empty committee and the 2,048-ETH base-reward table are in the
[Lighthouse review](2026-12-11-lighthouse-client-review.md) (§1–§3) and
[client-traps](../analysis/2026-12-10-client-traps-at-the-fork.md) trap 5. This record adds the weights,
their readers, and what each cache feeds into a reward across the upgrade.

## Issues

### 1. Definitions: one global value, a per-fork value is a small refactor

- **unstable.** `TIMELY_SOURCE_WEIGHT` 14, `TIMELY_TARGET_WEIGHT` 26, `TIMELY_HEAD_WEIGHT` 14,
  `SYNC_REWARD_WEIGHT` 2, `PROPOSER_WEIGHT` 8, `WEIGHT_DENOMINATOR` 64 and `PARTICIPATION_FLAG_WEIGHTS` are
  `pub const` in `consts::altair`
  ([LH consts.rs L1–21](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/types/src/core/consts.rs#L1-L21)).
  None are in `ChainSpec` or the presets, and no reader takes a fork. A per-fork value cannot be expressed
  without changing the readers. Every consensus reader already has `state`, though, so the change is local:
  a function of `ForkName` and one edit per reader.
- **pq-fast** does exactly that.
  `ForkName::participation_flag_weights()` and `sync_reward_weight()` pick `consts::pq` from PQ on
  ([pq-fast fork_name.rs L268–288](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/consensus/types/src/fork/fork_name.rs#L268-L288)).
  Block processing, epoch processing and the rewards API read them through the state's fork
  ([process_operations.rs L428](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/consensus/state_processing/src/per_block_processing/process_operations.rs#L428),
  [single_pass.rs L920](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L920),
  [L943–950](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L943-L950),
  [rewards_and_penalties.rs L25–32](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/consensus/state_processing/src/per_epoch_processing/altair/rewards_and_penalties.rs#L25-L32)).
- **Trap: pq-fast's values are the superseded ones.** `consts::pq` is 15/27/14 with sync 0
  ([pq-fast consts.rs L52–62](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/consensus/types/src/core/consts.rs#L52-L62)),
  and its comment gives the sync weight to "source and target". The pin is 15/26/15, with the weight going to
  source and head, since
  [`2bd5af717`](https://github.com/ethlabs-org/consensus-specs/commit/2bd5af7172e96eff235714486e67532d2408b818).
  So pq-fast pays every target vote 27/26 and every head vote 14/15 of the spec, from genesis, on every
  flag reward and proposer reward. The existing PQ reward vectors catch it, so this is a re-sync item, not a
  hidden trap. `PROPOSER_WEIGHT` and `WEIGHT_DENOMINATOR` stay in `consts::altair`, which is right, since PQ
  keeps 8 and 64.

### 2. Readers: nine sites, three still constant on pq-fast

| Reader | unstable | Uses | pq-fast | Matters at PQ |
| --- | --- | --- | --- | --- |
| Proposer reward for attestations, Gloas | [process_operations.rs L410–458](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_block_processing/process_operations.rs#L410-L458) | flag list, proposer, denominator; base reward from the epoch cache (L425) | per fork (L428–478), `get_attester_base_reward` via `pq::get_attesters` (L419–427) | yes: consensus |
| Same, Altair to Deneb | [L269–301](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_block_processing/process_operations.rs#L269-L301) | as above | unchanged | no (pre-Gloas) |
| Flag rewards and penalties | [single_pass.rs L706–743](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L706-L743) | flag list, denominator; `active_increments` from the current total (L781–783) | per fork; denominator from the previous attesting set ([L988–994](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L988-L994)) | yes: consensus |
| Inactivity update and penalty | [L634–665](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L634-L665), [L745–762](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L745-L762) | no weight; target flag and eligibility | eligibility from the attesting sets | yes: through eligibility (item 4) |
| Sync rewards | [sync_committee.rs L86–105](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_block_processing/altair/sync_committee.rs#L86-L105) | sync, proposer, denominator; total active balance | constant; `sync_reward_weight()` has no reader | no: gated on the body's `sync_aggregate` ([per_block_processing.rs L223](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_block_processing.rs#L223)) |
| Slashing proposer share | [slash_validator.rs L58–61](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/common/slash_validator.rs#L58-L61) | proposer, denominator | unchanged | safe: 8/64 as in [spec electra L1032–1033](https://github.com/ethlabs-org/consensus-specs/blob/895561cf369882efc5597d4683b96e71878a2b69/specs/electra/beacon-chain.md#L1032-L1033) |
| Payload attestations | [process_operations.rs L1196–1206](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_block_processing/process_operations.rs#L1196-L1206) | none: verified, not paid | – | safe: unpaid in Gloas, removed at PQ |
| Rewards API, attestation rewards | [attestation_rewards.rs L143–208](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/beacon_node/beacon_chain/src/attestation_rewards.rs#L143-L208), [L250–278](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/beacon_node/beacon_chain/src/attestation_rewards.rs#L250-L278) | `get_flag_weight` (constant), denominator; total active balance as both base and denominator (L176–182) | per fork; base from total active stake ([L163–192](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/beacon_node/beacon_chain/src/attestation_rewards.rs#L163-L192)), denominator still the current total (L184–187) | API only |
| Rewards API, block rewards | [beacon_block_reward.rs L282–336](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/beacon_node/beacon_chain/src/beacon_block_reward.rs#L282-L336) | flag list, proposer, denominator | **constant** ([pq-fast L328](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/beacon_node/beacon_chain/src/beacon_block_reward.rs#L328)), no orbit scaling | API only |
| Rewards API, sync committee rewards | [sync_committee_rewards.rs L25–38](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/beacon_node/beacon_chain/src/sync_committee_rewards.rs#L25-L38) | via `compute_sync_aggregate_rewards` | unchanged | errors on a PQ block (`sync_aggregate()?`, L25): fine if the endpoint returns an error for PQ |
| Op pool packing score | [operation_pool attestation.rs L15–16](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/beacon_node/operation_pool/src/attestation.rs#L15-L16), [L110–118](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/beacon_node/operation_pool/src/attestation.rs#L110-L118) | flag list | **constant** ([pq-fast L114](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/beacon_node/operation_pool/src/attestation.rs#L114)) | ranking only, not consensus |

The base reward is never a weight reader directly. Every consensus site reads it from the epoch cache
(`state.get_base_reward`,
[LH beacon_state.rs L3064–3069](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/types/src/state/beacon_state.rs#L3064-L3069)),
so its total is fixed when that cache is built (item 3). The light-client server reads no weight: a search
of `beacon_chain` and `http_api` for weight names finds only the files above. Its sync-aggregate inputs end
with sync committees at PQ, which belongs to the light-client task, not here.

### 3. Caches: four hold weight- or participation-derived values, keyed by epoch

| Cache | Holds | Key and rebuild | Carried through an upgrade |
| --- | --- | --- | --- |
| Epoch cache | every validator's effective balance and the base reward per whole ETH, from one total active balance ([LH state_processing epoch_cache.rs L83–123](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/epoch_cache.rs#L83-L123)) | (epoch, decision root = last block of the previous epoch) ([types epoch_cache.rs L44–49](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/types/src/state/epoch_cache.rs#L44-L49), [L94–116](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/types/src/state/epoch_cache.rs#L94-L116)); built for E+1 during E's epoch processing ([single_pass.rs L189](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L189), [L481–486](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L481-L486)), else rebuilt on a key miss ([L126–185](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/epoch_cache.rs#L126-L185)) | yes ([LH upgrade/heze.rs L99](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/upgrade/heze.rs#L99); [pq-fast upgrade/pq.rs L132](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/consensus/state_processing/src/upgrade/pq.rs#L132)), and its key still matches |
| Total active balance | one `(epoch, Gwei)` ([beacon_state.rs L805](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/types/src/state/beacon_state.rs#L805)); sum over `is_active_at` ([L2583–2600](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/types/src/state/beacon_state.rs#L2583-L2600)) | epoch only; read only when the epoch matches ([L2613–2626](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/types/src/state/beacon_state.rs#L2613-L2626)); set for E+1 at the end of E (single_pass L481–482); built only if missing ([L2641–2651](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/types/src/state/beacon_state.rs#L2641-L2651)) | yes ([heze.rs L93](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/upgrade/heze.rs#L93); pq-fast pq.rs L125). `build_caches` after the upgrade ([per_slot_processing.rs L112–115](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_slot_processing.rs#L112-L115)) does not rebuild it, since the epoch matches |
| Progressive balances | unslashed flag totals per flag for the previous and current epoch ([progressive_balances_cache.rs L21–42](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/types/src/state/progressive_balances_cache.rs#L21-L42)); read for flag-reward numerators (single_pass L770–780), justification ([justification_and_finalization.rs L17–30](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/altair/justification_and_finalization.rs#L17-L30)) and fork choice's unrealized checkpoints ([fork_choice.rs L954](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/fork_choice/src/fork_choice.rs#L954)) | built from the flag lists only when empty ([update_progressive_balances_cache.rs L16–69](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/common/update_progressive_balances_cache.rs#L16-L69)); updated per new flag ([L92–108](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/common/update_progressive_balances_cache.rs#L92-L108)) with the epoch cache's balance; rotated at each epoch end ([progressive_balances_cache.rs L227–235](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/types/src/state/progressive_balances_cache.rs#L227-L235)) | yes ([heze.rs L94](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/upgrade/heze.rs#L94); pq-fast pq.rs L126) |
| Op pool reward cache | whether each validator has any flag in the previous and current epoch ([reward_cache.rs L12–25](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/beacon_node/operation_pool/src/reward_cache.rs#L12-L25)) | (current epoch, latest block root), recomputed from the state's flag lists on a miss ([L67–96](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/beacon_node/operation_pool/src/reward_cache.rs#L67-L96)) | rebuilt at F's first slot from the upgraded state's lists |

The weights themselves are never cached: each reader multiplies at use. So the only weight-related cache
hazard is a quantity the weights multiply, mainly the base reward table and the flag totals.

### 4. Crossing the upgrade, as Lighthouse's patterns would port it

Assume a port that follows the Heze upgrade (carry every cache), takes the weights from the state's fork as
pq-fast does, and keeps `unstable`'s eligibility (`is_active_at`). Each line says what the code computes,
then the spec's result.

**End of F, processing F−1's flags.**

- *Weights: match the spec.* The state is PQ, so `state.fork_name_unchecked()` gives 15/26/15, which is what
  the spec uses at the end of F. A port that keyed the weights by the votes' epoch instead
  (`spec.fork_name_at_epoch(previous_epoch)`, the pattern the epoch cache uses for its table size,
  [epoch_cache.rs L99–100](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/epoch_cache.rs#L99-L100))
  would use Heze's 14 for the source penalty of each eligible slashed validator, 1/64 of its base reward
  short. That is the only epoch where the two keyings differ: no Heze vote is paid after the upgrade, and
  F−1's flags are read only here.
- *Trap: eligibility.* `is_eligible` is `is_active_at(previous_epoch)` or slashed and not yet withdrawable
  ([single_pass.rs L262–271](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L262-L271)),
  and participation is `is_active_previous_epoch` plus a flag
  ([L134–144](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L134-L144)).
  With the flags carried, every Heze attester of F−1 earns PQ-weighted rewards and every other active
  validator pays source and target penalties, where the spec pays no one and charges only eligible slashed
  validators. pq-fast reads eligibility from the attesting sets
  ([pq-fast single_pass.rs L374–404](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L374-L404)),
  which would match on an empty F−1 set.
- *Trap: inactivity scores.* The same eligibility drives `process_single_inactivity_update` (L640–662):
  every active validator's score moves (−1 or +4, then −16 outside a leak), where the spec moves only
  eligible slashed validators.
- *Trap: justification.* The carried progressive cache's previous totals are Heze's F−1 target votes over
  Heze-active stake, and justification weighs them against the carried total
  ([justification_and_finalization.rs L17–30](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/altair/justification_and_finalization.rs#L17-L30)).
  This can justify F−1 where the spec cannot (client-traps trap 5, run there). The flag-reward numerators
  come from the same carried totals (single_pass L770–780), but only matter where eligibility lets someone
  count as participating.
- *Trap: base reward.* The epoch cache for F was built during F−1's processing in the Heze state: its base
  rewards come from Heze's active total at F with Heze effective balances, before `compute_validators` exits
  unregistered validators and before the consolidation merges. The spec's base reward reads
  `get_total_active_stake` of the upgraded state. The cache's key is unchanged by the upgrade, so it is
  reused (Lighthouse review §2), and the base reward behind the slashed penalties at the end of F is wrong
  whenever the two totals differ.

**F's first blocks.**

- *Weights:* the state is PQ, so with per-fork weights the proposer reward uses 15/26/15 over 448, matching
  the spec. Unported, Lighthouse's constants give 14/26/14: a fully timely attester's numerator is 54 base
  rewards where the spec has 56, 3.6% low; a late attester with only the source flag gets 14 against 15.
- *Trap: base reward.* The proposer reward reads `state.get_base_reward(index)`
  ([process_operations.rs L425](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_block_processing/process_operations.rs#L425)),
  that is, the carried epoch cache: Heze's total and pre-merge balances, and no orbit scaling. This diverges
  at F's first block with attestations (as run in two-totals for a one-total port). The per-attester
  balance added to the progressive totals and the builder payment weight also comes from that cache
  (L396, L428–433, L451), which shifts F's target totals for any merged validator.
- *Safe:* no F−1 attestation can be included (F−1's committees are empty), so no block in F pays a Heze vote
  with PQ weights. No sync reward is paid, since the PQ body has no `sync_aggregate` (the L223 gate). But
  `process_epoch` reads `current_sync_committee()` unconditionally
  ([altair.rs L37](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/altair.rs#L37),
  [L78](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/altair.rs#L78)),
  which must be gated for PQ or every epoch end errors.

**Reward APIs across the upgrade.** The attestation-rewards endpoint for epoch F−1 loads the state at the
last slot of F
([attestation_rewards.rs L48–64](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/beacon_node/beacon_chain/src/attestation_rewards.rs#L48-L64)),
a PQ state, whose previous flags at the pin are Heze's F−1 flags. It reports Heze attesters' rewards with
PQ weights from the carried progressive totals, and eligibility by `is_eligible_validator`
([beacon_state.rs L3020–3027](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/types/src/state/beacon_state.rs#L3020-L3027)),
where the spec pays nothing. Its base reward uses the total active balance (L176–182), not the active stake
(pq-fast fixes this, L163–192). The block-rewards endpoint keeps constant weights on pq-fast.

### 5. The two trial fixes against these traps

**Combined layer: the participation-flag reset**
([comb fork.md L566–573](https://github.com/ethlabs-org/consensus-specs/blob/d0cc183d3846ecb6f837dec39c45974d62328039/specs/_features/pq/fork.md#L566-L573),
guidance at
[L55–58](https://github.com/ethlabs-org/consensus-specs/blob/d0cc183d3846ecb6f837dec39c45974d62328039/specs/_features/pq/fork.md#L55-L58)).
It removes the phantom F−1 rewards in epoch processing and in the rewards API, and stale op pool reward-cache
bits. It does **not** remove:

- *Eligibility.* With the flags zeroed and `is_active_at` eligibility, every validator active in F−1 is
  eligible and participates in nothing, so each pays (15 + 26)/64 of its base reward plus an inactivity
  update. The reset turns phantom rewards into phantom penalties; only attesting-set eligibility fixes it.
- *Justification.* The carried progressive cache is already initialized, so
  `initialize_progressive_balances_cache` returns early (L20–24) and never recomputes from the zeroed lists.
  Heze's F−1 totals still reach justification unless the port drops the cache at the upgrade, which is what
  the layer's guidance asks for.
- *Base reward.* The epoch cache and total active balance are untouched, in the slashed penalties at the
  end of F and in every proposer reward in F.

**Skip-end-of-F layer** (head `8ae51d434`, which contains the reset as well, since it is built on the combined
layer): no target vote counts, and no reward, penalty or inactivity update applies at the end of F
([skip beacon-chain.md L1926–1929](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1926-L1929),
[L1957–1958](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1957-L1958),
[L1988–1989](https://github.com/ethlabs-org/consensus-specs/blob/8ae51d434bd85301589a41d663e336f013628eeb/specs/_features/pq/beacon-chain.md#L1988-L1989)).
It removes every end-of-F trap above: eligibility, inactivity, carried totals in justification, the
weights' keying, and the base reward of the end of F. For Lighthouse it is the existing genesis guard
([single_pass.rs L285](https://github.com/sigp/lighthouse/blob/b1a5f6cb5065a48bfeb9d1da918fa641877ef110/consensus/state_processing/src/per_epoch_processing/single_pass.rs#L285))
extended to `pq_fork_epoch`, plus a justification branch that rotates the bits with zero balances. It still
reads `get_total_core_balance` at the end of F, which needs the core total of Lighthouse review §2, not the
carried total.

**Neither layer** reaches F's blocks. Their proposer rewards take base rewards from the carried epoch cache,
and F's progressive target totals (read at the end of F+1) take effective balances from it. The fix there is
in the client: drop the epoch cache, the total active balance and the progressive cache at the upgrade, and
rebuild them from the upgraded state with the active stake for the base reward. Both layers' guidance says
this; the pin's fork.md no longer does (see
[the finding on dropped cache guidance](../findings/2026-12-11-upgrade-cache-guidance-dropped.md)).

**For #215, from Lighthouse:** take the skip-end-of-F layer (it includes the reset). Pair it with an
implementer note that the weights follow the state's fork, and that the upgrade drops the epoch, total and
progressive caches. The reset alone leaves Lighthouse wrong at the end of F, in a different direction.

## Not checked

- No Lighthouse build or run: every result is by reading. The 54-against-56 and 1/64 figures are arithmetic
  on the weights, not measured.
- pq-fast's own correctness beyond the weights: it supports PQ only from genesis
  ([pq-fast upgrade/pq.rs L10–15](https://github.com/sigp/lighthouse/blob/b949416ac4d8d55d36aa029b86b5b966f10a2f74/consensus/state_processing/src/upgrade/pq.rs#L10-L15)),
  writes default attesting sets at the upgrade (L122), and carries the flags and caches (L85–86, L124–132),
  so it never crosses the upgrade as the spec does.
- EthLib's reward proofs (#215 item 9), the validator monitor's reward reports, and light-client endpoints
  beyond the weight search.
- Other clients (their own tasks, #217 to #221).
