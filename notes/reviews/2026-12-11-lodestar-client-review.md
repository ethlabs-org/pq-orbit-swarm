---
kind: review
title: Lodestar can carry pq-orbit without a redesign, but its epoch cache crosses the upgrade unkeyed, its proposers share the committee input, and a dozen Gloas and Heze shortcuts would get the spec wrong, each in both its TypeScript and Zig state transitions
status: changes-requested
authors: casparschwa:orbit-14
model: Anthropic Claude
subject: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2 specs/_features/pq/, read from ChainSafe/lodestar@4ccea14c100161b5eed0dda40f2e2a765bdc37f9 (unstable)
task: #46
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: ethlabs-org/consensus-specs@f66bfa8c918d4c07161b2ca9a254647a3e400092, ChainSafe/lodestar@4ccea14c100161b5eed0dda40f2e2a765bdc37f9, notes/reviews/2026-12-11-lighthouse-client-review.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/analysis/2026-12-11-ptc-at-32.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-keys-and-registration.md, notes/findings/2026-12-11-block-attestations-ignore-slashing-signatures.md, notes/findings/2026-12-11-upgrade-cache-rule-omits-ptc-and-totals.md
updated: 2026-12-11
---

## Verdict

**changes-requested**, for one small spec gap. Everything else is a client matter. Nothing in pq-orbit
fights Lodestar's architecture: its epoch cache already holds three shufflings and three epochs of PTCs, it
already packs blocks from single attestations, and its fork choice already takes every gossip vote. The
risk is in a dozen places where Lodestar's Gloas and Heze code takes a shortcut that is right today and
wrong under pq-orbit. Lodestar has to port each of them twice, since the Zig state transition is the
default and the TypeScript one is kept beside it.

Of the Lighthouse review's three new traps, two apply to Lodestar in a stronger form and one does not:

- **Epoch cache across the upgrade: applies, with no key at all.** The epoch cache is the same object
  before and after the upgrade (§1, §2).
- **Proposers drawn from the attesting set: applies by construction.** Proposers are drawn from the very
  `activeIndices` array the committees are built from (§1).
- **Aggregation-only gossip import: does not apply to fork choice**, which gets every gossip vote by
  default. Its block-packing half survives at the upgrade epoch through the proposal tracker (§6).

Six traps are new to this review: the shuffling cache refuses to replace an entry it holds (§1), the
TypeScript PTC cache keeps Heze's 512-member committees for F and F+1 (§7), the Zig path starts F+2's
shuffling before the attesting set exists (§1), the proposer reward cannot express the orbit's multiplier
(§2), the core-entry budget would read a stale total (§2), and the block producer collects votes for a Heze
proposer schedule during F (§6).

The spec gap: validator.md's rule to drop caches built before the upgrade names shufflings, committees and
proposer lookahead, but not the PTCs and stake totals that Lodestar carries through it. It is filed as
[a finding](../findings/2026-12-11-upgrade-cache-rule-omits-ptc-and-totals.md) in its own pull request.
The open finding on
[block packing and slashing signatures](../findings/2026-12-11-block-attestations-ignore-slashing-signatures.md)
still holds at `7122a2a9d`, and Lodestar's packer has the same gap (§5).

## Checked

**Pins.** The spec is `pq-orbit` at
[`7122a2a9d`](https://github.com/ethlabs-org/consensus-specs/tree/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq),
the base the task names.

Lodestar is `unstable` at
[`4ccea14c10`](https://github.com/ChainSafe/lodestar/tree/4ccea14c100161b5eed0dda40f2e2a765bdc37f9)
(2026-12-10), the development branch's head when this review started. I chose it because:

- It holds the Gloas work in both state transitions: PTC window, proposer lookahead, builder payments,
  payload votes in fork choice, single-attestation block packing.
- It holds the Heze upgrade in both state transitions.
- It is 159 commits after `v2.0.0`
  ([`edba9f746c`](https://github.com/ChainSafe/lodestar/tree/edba9f746c83bb6612595b38602893f66fcfec3c)),
  the pin of client-traps and two-totals. Every pattern those records name for Lodestar is still present
  here, at the lines cited below.

**Lodestar has two state transitions and two fork choices.** Every state-transition item below therefore
gives a TypeScript ("TS") and a Zig line.

- The Zig state transition runs by default (`nativeStateTransition: true`,
  [options.ts L132](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/options.ts#L132)).
- The JS fork choice is the default (`nativeForkChoice: false`, [L133](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/options.ts#L133)),
  with a Zig one in `src/fork_choice`.

**Lodestar's Heze is thin.** Its upgrade copies every field
([upgradeStateToHeze.ts L9–72](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/slot/upgradeStateToHeze.ts#L9-L72);
[upgrade_state_to_heze.zig L6–21](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/slot/upgrade_state_to_heze.zig#L6-L21)), and its
types drop only the eth1 fields
([heze/sszTypes.ts L14–26](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/types/src/heze/sszTypes.ts#L14-L26)). The EIP-8483 registrations
that `upgrade_to_pq` reads are not on `unstable`. A branch `nflaig/heze-eip8483` exists but was not read
here. So, as client-traps says for every client, the PQ port starts after a Heze with EIP-8483.

**Method.** Reading only: I did not build or run Lodestar, and every result here is by reading. Every claim
cites a line of Lodestar at `4ccea14c10` and of the spec at `7122a2a9d`. A separate Claude Opus subagent
that did not write this record checked every citation against both pins. That is a same-family check,
not a cross-family review.

**Not repeated here.** The following are covered elsewhere:

- client-traps: the trap table, the runs of Lodestar's one total, and the restart and checkpoint-sync
  splits.
- two-totals: the three stake totals and the Lodestar port that was run.
- [ptc-at-32](../analysis/2026-12-11-ptc-at-32.md) and trap 14 of client-traps: the PTC at 32.

This review confirms those patterns at the new pin and adds what is specific to Lodestar.

Throughout, F is the upgrade epoch. "LS" links point at Lodestar `4ccea14c10`, "spec" links at
`7122a2a9d`.

### Summary

| § | Item | Lodestar site | What a straightforward port breaks | Rough size | Spec change removes it? |
| --- | --- | --- | --- | --- | --- |
| 1 | Caches keyed by epoch or seed | epoch cache carried through the upgrade; `ShufflingCache` set-if-absent; decision roots; proposer input; Zig early shuffling | F's committees and F+1's from Heze; the right shuffling for F never enters the cache; proposers drawn from the attesting set | about 150 lines TS + Zig | no |
| 2 | Cached totals | one `totalActiveBalanceIncrements`; proposer reward; progressive targets; justified balances | per two-totals, plus the orbit multiplier, a stale core-entry budget and core-only fork choice | per two-totals, plus about 120 lines | no |
| 3 | MaxEB 8,192 | Zig 2,049-entry tables; selection threshold; `getMaxEffectiveBalance`; hysteresis | Zig node panics; proposers and PTC drawn at 2,048 | about 40 lines | no |
| 4 | Three epochs of sets | three shufflings already; reach of the native decision root and registry scans | reads of epochs the state no longer holds | about 30 lines | no |
| 5 | Raw XMSS signatures | BLS types, pubkey cache, signing root, op-pool aggregation | signatures BLS-aggregated in committee order; 8-attestation cap; slashings not counted | large: new signature type through types, verification and op pool | no (index order is the better rule) |
| 6 | One subnet, no aggregation | gossip handler, subnet constant, proposal tracker, scoring | dead aggregation paths; votes not collected for F's redrawn proposers; scoring for 64 topics | about 80 lines plus removing aggregation | no |
| 7 | PTC at 32 | `PTC_SIZE` per preset; proto-array; TS PTC cache shift; block import | trap 14; 512-member PTCs cached for F and F+1; votes read from blocks | about 70 lines TS + Zig | partly: trap 14's proposed cut of vote lists |

## Issues

### 1. Caches keyed by epoch or seed

Lodestar keys shufflings by (epoch, decision root) and keeps nothing keyed by seed alone, so trap 2 of
client-traps does not apply. Trap 1 stands, at the lines below. Specific to Lodestar:

- **Trap: the epoch cache is not keyed, it is carried.**
  - *Order of operations.* At an epoch boundary, `afterProcessEpoch` rotates the shufflings and builds the
    next one from the pre-fork state, then the upgrade runs, then `finalProcessEpoch`
    ([stateTransition.ts L252, L285, L291](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/stateTransition.ts#L249-L293);
    Zig [state_transition.zig L129, L182, L187](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/state_transition.zig#L127-L187)).
    The TS doc comment says so: "At fork boundary, this runs pre-fork logic"
    ([epochCache.ts L631](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L631)).
  - *The cache keeps its identity.* The TS upgrade reattaches the same `epochCtx`
    ([upgradeStateToHeze.ts L66](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/slot/upgradeStateToHeze.ts#L66),
    [stateCache.ts L214](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/stateCache.ts#L214)). The Zig upgrade never
    sees the cache ([upgrade_state_to_heze.zig L6](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/slot/upgrade_state_to_heze.zig#L6)).
  - *What the carried cache holds.* F's shuffling was built at the end of F−2 and F+1's at the end of F−1,
    both from the registry's active validators
    ([epochCache.ts L643–665](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L643-L665);
    Zig [epoch_cache.zig L598–626](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/cache/epoch_cache.zig#L598-L626)).
  - *What the spec does.* It computes both sets from the upgraded state
    ([spec fork.md L466–483, L579](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L466-L483)).
  - *Fix.* `finalProcessEpoch` already runs after the upgrade and already reads the proposer lookahead from
    the upgraded state
    ([epochCache.ts L733–775](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L733-L775)). A PQ branch
    there must rebuild F−1's, F's and F+1's shufflings from `attesting_sets`, the totals (§2) and the PTCs
    (§7). Unported, F's blocks are processed against Heze's committees, the split client-traps measured in
    every client.
- **Trap: the shuffling cache keeps the first entry for a key.**
  - `ShufflingCache.processState` inserts a state's shufflings only `if (!this.has(epoch, decisionRoot))`
    ([shufflingCache.ts L177–192](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/shufflingCache.ts#L177-L192)).
  - During F−1 it is fed F's Heze shuffling on every checkpoint state
    ([chain.ts L2034–2038](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/chain.ts#L2034-L2038)) and on gossip blocks
    ([validation/block.ts L259](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/validation/block.ts#L259)).
  - The key is F with the root of F−2's last block
    ([epochShuffling.ts L113–116](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/epochShuffling.ts#L113-L116)).
  - Gossip attestations read the cache under the same key
    ([validation/attestation.ts L732–734](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/validation/attestation.ts#L732-L734)).
  - So even a ported epoch cache, once processed, cannot displace the Heze entry. Both halves of
    client-traps' fix are needed, plus a key that changes: F's decision root must be the root at the end of
    F−1, in `calculateDecisionRoot`, in fork choice's `getDependentRoot`
    ([forkChoice.ts L1648–1654](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/fork-choice/src/forkChoice/forkChoice.ts#L1648-L1654)) and in
    the beacon API's attester `dependent_root`
    ([validator/index.ts L1776](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/api/impl/validator/index.ts#L1776)).
  - Lodestar already has the pattern for this: the PTC duties' `dependent_root` moves one epoch for
    `GLOAS_FORK_EPOCH`
    ([validator/index.ts L1825–1828](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/api/impl/validator/index.ts#L1825-L1828)).
    The validator client refetches duties when the dependent root changes
    ([attestationDuties.ts L353–372](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/validator/src/services/attestationDuties.ts#L353-L372)), so
    it follows the shifted root without changes.
- **Redefining `get_active_validator_indices` would shrink the proposer set, because proposers are drawn
  from the shuffling's own `activeIndices`.**
  - The spec redefines the accessor as the attesting set
    ([spec beacon-chain.md L1357–1363](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1357-L1363)) and draws proposers from all active,
    unslashed candidates
    ([`get_beacon_proposer_indices`, L1445–1453](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1445-L1453)).
  - Lodestar has no such accessor on the hot path. Committees come from an inline `isActiveValidator` loop
    that fills `activeIndices`
    ([epochCache.ts L377–390](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L377-L390)). The
    proposer lookahead builds E+2's shuffling, then filters that shuffling's `activeIndices` for unslashed
    validators and draws proposers from it
    ([processProposerLookahead.ts L26–36](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/processProposerLookahead.ts#L26-L36);
    Zig [process_proposer_lookahead.zig L63–86](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/epoch/process_proposer_lookahead.zig#L63-L86)).
  - So the natural port, putting the attesting set into the shuffling's input, draws proposers from at most
    8,192 validators. Every node agrees on the wrong lookahead, and the spec's state root differs from the
    first epoch transition after F.
  - Fix: build proposer candidates from the epoch-transition flags (active at E+2 and unslashed), apart
    from the shuffling. Lodestar has the same pattern in its Fulu upgrade
    ([fulu.ts L21–39](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/fulu.ts#L21-L39)), which the PQ upgrade's
    lookahead must not copy.
- **Trap (Zig only): E+2's shuffling starts before the attesting set exists.**
  - Zig starts E+2's attester shuffling on a background thread at the top of `processEpoch`
    ([process_epoch.zig L45–48](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/epoch/process_epoch.zig#L45-L48),
    [process_proposer_lookahead.zig L29–33](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/epoch/process_proposer_lookahead.zig#L29-L33)).
    Its input is the indices active at E+2, which registry updates cannot change.
  - Under PQ the input is E+2's attesting set. `process_attesting_set_update` computes it after effective
    balance updates and after the proposer lookahead
    ([spec beacon-chain.md L1985–1995](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1976-L1998)), since core entry depends on updated
    balances and churn.
  - So the early start must move after the set update. Started early, it shuffles the wrong list. The TS
    path builds the shuffling inside `processProposerLookahead`
    ([processProposerLookahead.ts L26](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/processProposerLookahead.ts#L26)),
    which also runs before the set update. In both paths, the committees for E+2 and the PTC window
    ([processPtcWindow.ts L17–26](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/processPtcWindow.ts#L17-L26);
    Zig [process_ptc_window.zig L24–30](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/epoch/process_ptc_window.zig#L24-L30))
    must read a shuffling built after `process_attesting_set_update`. Proposers must not read that
    shuffling (above).
- **The empty set of F−1 works in Lodestar, unless the Heze shuffling is carried.**
  - The upgrade writes an empty attesting set for F−1
    ([spec fork.md L470–479](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L470-L479)).
  - Unlike Lighthouse, Lodestar builds a shuffling from an empty list without error: the committee count is
    floored at 1
    ([epochShuffling.ts L67](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/epochShuffling.ts#L67);
    Zig [epoch_shuffling.zig L136](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/utils/epoch_shuffling.zig#L136)).
  - Lodestar rejects an attestation whose committee has no set bit
    ([processAttestationPhase0.ts L127–130](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/block/processAttestationPhase0.ts#L127-L130);
    Zig [process_attestation_phase0.zig L173–185](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/block/process_attestation_phase0.zig#L173-L185)),
    which on an empty committee is every attestation, as the spec's `assert len(committee_attesters) > 0`
    does ([spec beacon-chain.md L2594](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2585-L2595)).
  - But the carried cache's `previousShuffling` for F−1 is Heze's
    ([epochCache.ts L985–988](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L985-L988)). An unported
    node therefore accepts F−1 attestations in F's blocks, and its own packer, which takes previous-epoch
    votes, would put them there. Spec nodes reject such a block.
  - The sampling helpers throw on an empty list
    ([seed.ts L116–117](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/seed.ts#L116-L117)). Nothing should sample
    proposers or PTCs from F−1's set, and in the spec nothing does.

Spec change: none removes these. Making F's sets depend only on F−2 is ruled out by F−1's registrations.

### 2. Cached totals

[two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md) covers Lodestar's one total and
its run. The pattern is unchanged at this pin:

- The total is summed over every active validator in `createFromState`
  ([epochCache.ts L380–385](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L380-L385)) and replaced
  in `afterProcessEpoch`
  ([L697–714](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L697-L714); Zig
  [epoch_cache.zig L637–642](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/cache/epoch_cache.zig#L637-L642)).
- That one total feeds churn
  ([validator.ts L133–139](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/validator.ts#L133-L139)) and the builder
  quorum ([gloas.ts L34–41](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/gloas.ts#L34-L41)).
- The flag-reward denominator and justification read a second sum, which the epoch transition recomputes
  from the state each time over every validator active in the current epoch
  ([getRewardsAndPenalties.ts L57](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L57),
  [epochTransitionCache.ts L303–305](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochTransitionCache.ts#L303-L305);
  Zig [get_rewards_and_penalties.zig L47](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/epoch/get_rewards_and_penalties.zig#L47)).
  The spec divides by the previous epoch's attesting set
  ([spec L2057–2061](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2057-L2061)), so this read changes too.

Added here for Lodestar:

- **Trap: the proposer reward cannot carry the orbit's multiplier.**
  - The spec pays the proposer, for each newly set flag, `get_attester_base_reward(state, index,
    data.target.epoch) * weight`
    ([spec beacon-chain.md L2632](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2624-L2636)). For an orbit member of the target
    epoch's set, that is the base reward times `orbit_candidate_count // len(orbit)`, floored per validator
    ([L1697–1706](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1697-L1706)).
  - Lodestar factors the base reward per increment out of the sum: it adds `increments × weight` over the
    attesters and multiplies once
    ([processAttestationsAltair.ts L121, L143–148](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/block/processAttestationsAltair.ts#L115-L148);
    Zig [process_attestation_altair.zig L152, L169](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/block/process_attestation_altair.zig#L152-L169)).
  - A per-validator multiplier with its own floor does not factor out. A port has to compute
    `(increments × base reward per increment × count // orbit size)` per orbit attester and keep the sum
    for the core.
  - The set must be the target epoch's, not the current one. That is the same mistake as the mutant
    LESSONS.md lists as still surviving ("the proposer's inclusion reward scaled by the current epoch's
    orbit"), and a test for that mutant would catch the wrong port here.
  - The flag rewards' per-increment tables
    ([getRewardsAndPenalties.ts L66](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L66))
    take the multiplier after lookup, since the spec applies it after the deltas
    ([L2071–2077](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2071-L2077)).
- **Trap: the core-entry budget would read a stale total.**
  - `get_core_entry_churn_limit` is half of `get_consolidation_churn_limit`
    ([spec L1466](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1462-L1466)). The spec reads it in `process_attesting_set_update`,
    after effective-balance updates: E's attesting set at its new balances.
  - Lodestar's `getConsolidationChurnLimit` reads `epochCtx.totalActiveBalanceIncrements`
    ([validator.ts L135–138](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/validator.ts#L133-L139)). That value is
    replaced only in `afterProcessEpoch`, after `processEpoch`, so during epoch processing it is still the
    start-of-epoch total.
  - The one updated sum, `nextEpochTotalActiveBalanceByIncrement`
    ([processEffectiveBalanceUpdates.ts L103–109](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/processEffectiveBalanceUpdates.ts#L103-L109)),
    counts validators active at E+1, which under a port is E+1's set.
  - Neither is the spec's value. This is trap 7 of client-traps, which named Lighthouse and Prysm; Lodestar
    has it too. A port needs a third sum in the effective-balance loop: E's set at updated balances.
- **Justification, unrealized checkpoints and fork choice need core totals.**
  - Justification divides target stake by the epoch transition's total active stake
    ([processJustificationAndFinalization.ts L23–25](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/processJustificationAndFinalization.ts#L23-L25);
    Zig [process_justification_and_finalization.zig L31–33](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/epoch/process_justification_and_finalization.zig#L31-L33)).
  - Fork choice's unrealized checkpoints use the epoch cache's total and its progressive target sums
    ([computeUnrealizedCheckpoints.ts L41–46](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/computeUnrealizedCheckpoints.ts#L41-L46);
    Zig [unrealized_checkpoints.zig L73–76](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/utils/unrealized_checkpoints.zig#L73-L76)).
    Those sums count every attester's first target flag
    ([processAttestationsAltair.ts L126–135](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/block/processAttestationsAltair.ts#L126-L135)).
  - The spec counts only the core's target votes, against the current core's stake
    ([spec L2008–2028](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2008-L2028)).
  - Justified balances zero only inactive and slashed validators
    ([balancesCache.ts L56](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/balancesCache.ts#L56),
    [balance.ts L69–78](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/balance.ts#L69-L78); Zig fork choice
    [store.zig L1004–1005](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/fork_choice/store.zig#L1004-L1005)). Their total sets proposer boost
    ([forkChoice.ts L1907–1909](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/fork-choice/src/forkChoice/forkChoice.ts#L1905-L1910),
    through [L2497–2505](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/fork-choice/src/forkChoice/forkChoice.ts#L2497-L2505); Zig
    [store.zig L1018–1031](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/fork_choice/store.zig#L1018-L1031)) and both reorg thresholds
    ([forkChoice.ts L1739](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/fork-choice/src/forkChoice/forkChoice.ts#L1739),
    [L1794](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/fork-choice/src/forkChoice/forkChoice.ts#L1794); Zig
    [head.zig L463](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/fork_choice/head.zig#L463), [L494](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/fork_choice/head.zig#L494)), and Zig's
    fast confirmation
    has its own copy
    ([fast_confirmation.zig L246](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/fork_choice/fast_confirmation.zig#L246)).
  - The spec counts the core only, in both the weights and the fractions
    ([spec fork-choice.md L537–589](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L537-L589)). Ported to the attesting set, all of these
    still count the orbit.
  - So Lodestar needs core target sums beside the attesting set's flag sums, a core total per epoch, and
    core-only justified balances, in TS and Zig and in both fork choices.
- **Eligibility.** `FLAG_ELIGIBLE_ATTESTER` is "active in the previous epoch, or slashed and not yet
  withdrawable"
  ([epochTransitionCache.ts L293–294](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochTransitionCache.ts#L293-L294)).
  The spec uses membership in the previous epoch's attesting set
  ([spec L1371–1381](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1371-L1381)), so the flag reads the set, not the registry.
- **The weak subjectivity period uses the core's total.**
  [weakSubjectivity.ts L83–89](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/weakSubjectivity.ts#L83-L89) sums all
  active validators. PQ uses the core's stake and adds the core-entry churn
  ([spec weak-subjectivity.md L20–41](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/weak-subjectivity.md#L20-L41)).

Spec change: none needed. Two-totals proposes a note and a rename, which would help here too.

### 3. Tables sized by maximum effective balance

Client-traps found the Zig tables. They are unchanged at this pin:

- Rewards: `[max_increment]RewardPenaltyItem` with `max_increment` = 2,048 ETH / 1 ETH + 1
  ([get_rewards_and_penalties.zig L87–90](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/epoch/get_rewards_and_penalties.zig#L86-L91)),
  indexed by the validator's increment at
  [L149](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/epoch/get_rewards_and_penalties.zig#L149).
- Slashings: the same pattern at
  [process_slashings.zig L43–49](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/epoch/process_slashings.zig#L42-L50).
- An 8,192-ETH validator indexes past the end. The bindings build `ReleaseSafe`
  ([bindings/package.json L56–58](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/bindings/package.json#L56-L58)), so the native node panics instead of
  computing a wrong value.
- The TS path uses Maps keyed by increment and has no limit
  ([getRewardsAndPenalties.ts L66](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/getRewardsAndPenalties.ts#L66),
  [processSlashings.ts L59](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/processSlashings.ts#L59)).
- Increments are `u16` in both stacks, so 8,192 fits
  ([effectiveBalanceIncrements.ts L7](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/effectiveBalanceIncrements.ts#L7)).

Added here for Lodestar:

- **The selection threshold is 2,048 ETH in five places.** The spec draws proposers and the PTC with
  `MAX_EFFECTIVE_BALANCE_PQ` ([spec L1086](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1086)). Lodestar passes
  `MAX_EFFECTIVE_BALANCE_ELECTRA` in:
  - proposer selection
    ([seed.ts L120–124](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/seed.ts#L120-L124); Zig
    [seed.zig L46](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/utils/seed.zig#L46));
  - the native PTC call
    ([seed.ts L303](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/seed.ts#L303); Zig
    [seed.zig L178](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/utils/seed.zig#L178));
  - the TS PTC loop, as a module constant
    ([seed.ts L349](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/seed.ts#L349)).

  In the native code it is an argument, so the change is a fork branch at each caller.
- **The per-validator cap ignores the stored value.** `getMaxEffectiveBalance` returns 2,048 ETH for any
  0x02 credential
  ([validator.ts L175–181](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/validator.ts#L175-L181); Zig
  [validator.zig L73–78](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/utils/validator.zig#L73-L78)). The spec reads bytes 1–2
  ([spec L1228–1241](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1228-L1241)).
- **Hysteresis uses a boolean.** The effective-balance update picks its limit from a precomputed
  compounding flag
  ([processEffectiveBalanceUpdates.ts L62](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/processEffectiveBalanceUpdates.ts#L57-L63);
  Zig [process_effective_balance_updates.zig L33–34](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/epoch/process_effective_balance_updates.zig#L29-L38)).
  The flag becomes a per-validator cap, cached with the increments.

Size: about 40 lines across both stacks. The Zig tables grow to 8,193 entries per call, on the stack. Spec
change: none needed; the existing 8,192-ETH vectors catch every one of these.

### 4. Three epochs of attesting sets

Lodestar's epoch cache already holds the previous, current and next shufflings
([epochCache.ts L157–161](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L157-L161)), matching
`ATTESTING_SET_EPOCHS` ([spec L479](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L479)). The TS decision-root lookup throws outside
those three epochs
([epochCache.ts L968–982](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L968-L982)). What breaks is
reach:

- The native view computes a decision root for any epoch from `block_roots`
  ([BeaconStateView.zig L579](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/bindings/napi/BeaconStateView.zig#L579)), with no range check, unlike TS.
- `getActiveValidatorIndices` scans the registry for any epoch
  ([validator.ts L36–41](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/validator.ts#L36-L41)). It is the fallback
  of the Gloas PTC initialisation and the source for the weak subjectivity period (§2).
- A PQ state holds only E−1, E and E+1, and the spec asserts on any other epoch
  ([spec L1340–1346](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1340-L1346)). These paths must read `attesting_sets` and fail
  outside them, not rebuild a set from the registry.
- During `processEpoch` the set update writes E+2 into E−1's slot. Lodestar computes rewards from the
  epoch-transition cache before that point
  ([epoch/index.ts L118–139](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/epoch/index.ts#L118-L139)), and reads
  committees from `epochCtx`, not from the state, so nothing it runs later reads E−1's set.
- Size: three sets of up to 8,192 indices add about 197 KB to the state. The shuffling cache keeps four
  epochs ([shufflingCache.ts L18](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/shufflingCache.ts#L18)), now of
  8,192-entry lists. About 30 lines. Spec change: none.

### 5. Raw leanXMSS signatures in attestations and blocks

- **Types.**
  - Signatures and keys are BLS throughout
    ([primitive sszTypes.ts L75–76](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/types/src/primitive/sszTypes.ts#L75-L76)). That includes
    `SingleAttestation`, which Gloas and Heze inherit from Electra
    ([electra sszTypes.ts L80–88](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/types/src/electra/sszTypes.ts#L80-L88)), and Gloas's
    progressive `Attestation` and `IndexedAttestation`
    ([gloas sszTypes.ts L116–135](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/types/src/gloas/sszTypes.ts#L116-L135)).
  - Signing roots are 32 bytes
    ([signingRoot.ts L7–13](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/util/signingRoot.ts#L7-L13); Zig
    [signing_root.zig L9](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/utils/signing_root.zig#L9)). The spec pads them to 36
    ([spec L1022–1034](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1022-L1034)) and uses 1,894-byte signatures concatenated per
    attester ([L238–255](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L238-L255)) (Since [`f66bfa8c9`](https://github.com/ethlabs-org/consensus-specs/commit/f66bfa8c918d4c07161b2ca9a254647a3e400092), `XMSSSignatures` is a `ProgressiveList[XMSSSignature]`, one signature per attester in validator-index order, not a byte list; the wire bytes are the same and the hash tree root changes.).
  - Lodestar's SSZ already supports `ProgressiveContainer` and `ProgressiveList` in both stacks, which the
    PQ containers need.
- **Verification.** One aggregate set per attestation
  ([indexedAttestation.ts L30](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/signatureSets/indexedAttestation.ts#L30);
  Zig [indexed_attestation.zig L39–44](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/signature_sets/indexed_attestation.zig#L39-L44))
  becomes one set per attester, as `is_valid_indexed_attestation` checks
  ([spec L1305–1328](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1305-L1328)). The BLS worker pool and its same-message batching
  have no XMSS counterpart yet. This is the largest change.
- **Pubkey cache.** Trap 10 of client-traps stands: the Zig cache decompresses every key into a BLS point
  as it is appended or synced, and fails on a key that is not one
  ([pubkey_cache.zig L361](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/cache/pubkey_cache.zig#L361)). The TS path uses the same
  native cache, whose binding requires 48 bytes
  ([pubkeys.zig L197](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/bindings/napi/pubkeys.zig#L197)). PQ keys are 36 bytes
  ([spec L227](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L227)).
- **Trap: signature order.**
  - The packer merges aggregates and singles by committee in ascending committee order and BLS-aggregates
    their signatures
    ([aggregatedAttestationPool.ts L886–914](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/opPools/aggregatedAttestationPool.ts#L877-L916)).
  - Replacing the aggregation with concatenation gives committee-and-bit order. The spec orders signatures
    by validator index across all committees
    ([validator.md L371](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L360-L382)), and `is_valid_indexed_attestation` checks that order.
  - The port keeps each single's raw signature and emits them sorted by attester index. A spec in bit order
    would make every verifier permute, so index order is the better rule.
- **Packing limits.**
  - The packer caps a block at `MAX_ATTESTATIONS_ELECTRA`, 8
    ([aggregatedAttestationPool.ts L493](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/opPools/aggregatedAttestationPool.ts#L493)).
    PQ allows 16 ([spec L501–502](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L501-L502)).
  - It already caps singles at 1,024
    ([L131, L272](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/opPools/aggregatedAttestationPool.ts#L131)), the PQ
    signature budget. Like the spec's own `group_single_attestations`
    ([validator.md L322–350](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L322-L350)), it does not deduct the signatures of the block's
    attester slashings, which `process_operations` counts against the same cap
    ([spec L2519](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2519)). That gap is the open finding on block packing and slashing
    signatures.

Spec change: none.

### 6. One attestation subnet, no aggregation

- **The Lighthouse import gate does not apply to fork choice.**
  - Every validated gossip attestation goes to fork choice unless the operator sets
    `dontSendGossipAttestationsToForkchoice`
    ([gossipHandlers.ts L1572–1574](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/processor/gossipHandlers.ts#L1571-L1578),
    default at [L114–115](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/processor/gossipHandlers.ts#L114-L115)).
  - The aggregation-only gate exists, but it guards only the unaggregated pool used to serve aggregates
    ([L1531](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/processor/gossipHandlers.ts#L1529-L1540)). That pool
    becomes dead code at F, as does the aggregate pool's gossip and API feed.
- **Block packing already works from singles.**
  - A slot or data root with only singles is packed
    ([aggregatedAttestationPool.ts L280–283, L415](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/opPools/aggregatedAttestationPool.ts#L279-L287)),
    which is what the spec's proposer does
    ([validator.md L287–296](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L287-L296)).
  - Singles are collected only for vote slots that a tracked local proposal can include
    ([gossipHandlers.ts L1546](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/processor/gossipHandlers.ts#L1545-L1548),
    [proposerTracker.ts L37–59](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/proposerTracker.ts#L37-L59)).
- **Trap: during F the tracker follows Heze's proposer schedule.**
  - The tracker is refreshed from the head state's proposer lookahead, keyed by the head epoch and the
    proposer decision root
    ([chain.ts L1977–2001](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/chain.ts#L1977-L2001)).
  - While the head is an F−1 block, that lookahead is Heze's for F. The spec redraws F's proposers in the
    upgrade ([spec fork.md L582–585](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L582-L585)).
  - So a node whose validator the redraw makes an F proposer collects nothing for it until a block of F
    becomes head. After an empty first slot of F, the second slot's proposer has none of slot F's votes to
    pack. A node that lost its slot collects for nothing.
  - F's blocks cannot include F−1 votes at all (§1), so only votes from F are at stake. The tracker must
    take F's proposers from the upgraded state, as validator.md requires for duties
    ([L207–210](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L207-L210)).
- **The subnet count is a constant, not a fork value.**
  - `ATTESTATION_SUBNET_COUNT = 64`
    ([params index.ts L211](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/params/src/index.ts#L211)) feeds the subnet computation, long-lived
    subnets, the `attnets` bitvector type and scoring.
  - By default a node subscribes only to long-lived and duty subnets, and to all of them for 8 slots before
    a local proposal
    ([attnetsService.ts L249–260](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/subnets/attnetsService.ts#L249-L260)).
  - PQ has one subnet that every node joins
    ([spec p2p L55–65](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L55-L65), [L766–767](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L766-L767)), so
    subscription and count become fork-dependent.
  - The aggregate topic is a core topic for every fork
    ([topic.ts L258](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/gossip/topic.ts#L255-L260)), and the validator
    client still produces aggregates
    ([attestation.ts L114](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/validator/src/services/attestation.ts#L114)). Both must stop at F
    ([spec p2p L47–53](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L47-L53)).
- **Scoring is computed once, at start.**
  - The attestation topics' expected rate is active validators ÷ 64 ÷ slots per epoch
    ([scoringParameters.ts L287](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/gossip/scoringParameters.ts#L285-L305)).
    The count is read once at network start from the head's current shuffling
    ([network.ts L168](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/network.ts#L168),
    [beaconStateView.ts L683–685](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/stateView/beaconStateView.ts#L683-L685)),
    and the parameters are built once
    ([gossipsub.ts L153](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/gossip/gossipsub.ts#L153)).
  - The mesh-delivery threshold is the expected rate ÷ 50
    ([L334](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/gossip/scoringParameters.ts#L334)), far below the 256 votes
    a slot the one PQ subnet carries. Unlike the case the networking record warned of, a node started
    before F does not penalise honest peers.
  - Each attestation topic weighs 1/64
    ([L138](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/gossip/scoringParameters.ts#L138)), so the only one weighs
    1/64 of its share. A port recomputes the parameters at F, with the count from the attesting set.
- **Committees come from the head's dependent root, not the target's state.**
  - Gossip validation reads the shuffling cached under the head block's dependent root for the
    attestation's epoch
    ([validation/attestation.ts L732–734](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/validation/attestation.ts#L728-L736)).
  - The spec reads the head state processed to the target epoch
    ([spec p2p L829–837](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L829-L837)). In steady state these agree. At F they agree only
    once the key changes (§1).

About 80 lines plus removing aggregation (topics, pools, duties). Spec change: none.

### 7. Payload timeliness committee at 32

Trap 14 of client-traps covers the main Lodestar trap, and its lines are unchanged at this pin:

- One preset-wide `PTC_SIZE` sets the vote bitfields' length
  ([protoArray.ts L589–593](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/fork-choice/src/protoArray/protoArray.ts#L589-L593)) and the
  threshold ([L27](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/fork-choice/src/protoArray/protoArray.ts#L25-L32)).
- Positions at or past `PTC_SIZE` throw
  ([L784–785](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/fork-choice/src/protoArray/protoArray.ts#L783-L790)).
- Zig's fork choice does the same
  ([store.zig L82, L214](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/fork_choice/store.zig#L80-L83)).
- No `has_payload_vote_margin` exists. The spec's margin
  ([spec fork-choice.md L482–495](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L482-L495)) goes beside `isPayloadTimely` and
  `isPayloadNotTimely`
  ([protoArray.ts L875–891](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/fork-choice/src/protoArray/protoArray.ts#L875-L892)). Lodestar
  keeps the votes and the attended bits, so yes minus no is computable.

Added here for Lodestar:

- **`PTC_SIZE` is a preset value, not a fork value.**
  - It is 512 on mainnet and 16 on minimal, in params and in Zig's preset
    ([mainnet.ts L146](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/params/src/presets/mainnet.ts#L146),
    [minimal.ts L147](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/params/src/presets/minimal.ts#L147); Zig
    [preset.zig L80, L161](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/preset/preset.zig#L80)).
  - The SSZ types `PayloadTimelinessCommittee` and `PayloadTimelinessCommitteeWindow` are sized by it
    ([gloas sszTypes.ts L305–311](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/types/src/gloas/sszTypes.ts#L305-L311)).
  - PQ's window holds 32-member entries ([spec L383–390](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L378-L390)) cut from Heze's
    ([fork.md L562](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L562)), so Lodestar needs a `PTC_SIZE_PQ` constant and PQ types beside the
    Gloas ones.
- **Trap: the TS PTC cache keeps Heze's 512-member committees for F and F+1.**
  - `finalProcessEpoch` reads the window from the state only when the epoch-transition cache has no next
    PTCs, the Gloas fork case. Otherwise it shifts in the PTCs that the last pre-fork epoch transition
    computed
    ([epochCache.ts L739–752](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/state-transition/src/cache/epochCache.ts#L739-L752)).
  - At F the pre-fork `processPtcWindow` did run, so the shift keeps Heze's PTCs for F (computed at the end
    of F−2) and F+1, at 512 members.
  - Their first 32 members match the upgraded window, but membership checks against the cached view
    accept positions 32 to 511, which the spec rejects.
  - The Zig path reads the window from the state
    ([gloas.zig L309](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/src/state_transition/utils/gloas.zig#L309)) and is right once the state is
    upgraded. The TS cache needs the "fork boundary" branch for PQ too.
- **Payload attestations leave blocks.**
  - Block import feeds every block's payload attestations to fork choice
    ([importBlock.ts L295–318](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/chain/blocks/importBlock.ts#L293-L318)).
  - PQ blocks carry none, and votes come only from the wire, for the current slot
    ([spec fork-choice.md L140–148, L234](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L140-L148)). Lodestar's gossip path already
    passes only votes for the current slot
    ([gossipHandlers.ts L1374–1375](https://github.com/ChainSafe/lodestar/blob/4ccea14c100161b5eed0dda40f2e2a765bdc37f9/packages/beacon-node/src/network/processor/gossipHandlers.ts#L1374-L1375)).

About 70 lines across TS, Zig and both fork choices. Spec change: the cut of stored vote lists to
`PTC_SIZE_PQ` at the upgrade, proposed in trap 14 and not decided, removes the threshold half of the trap
for Lodestar; the second constant stays.

### What a port does first

In order of blast radius:

1. A PQ branch in `finalProcessEpoch` that rebuilds shufflings, totals and PTCs from the upgraded state,
   with F's decision root moved to the end of F−1, so the shuffling cache can take the new entry (§1, §7).
2. Proposer candidates kept apart from the committee input (§1).
3. The totals: two-totals' three, the core's, and the stale budget (§2).
4. The Zig tables (§3), which halt the native node.
5. Then the signature type (§5), the subnet and tracker (§6), and the PTC (§7).

Each state-transition item is done twice, in TS and in Zig. Client-traps did not estimate Lodestar. By this
reading, after a Heze with EIP-8483, the PQ port is larger than Lighthouse's 8–12 weeks by the Zig copy of
every state-transition item.

## Not checked

- No Lodestar build or run; every result here is by reading. Client-traps and two-totals ran Lodestar at
  `v2.0.0`; nothing here does.
- The `pq-devnet-2`, `nflaig/heze-eip8483` and `cayman/leanvm-bindings` branches: XMSS libraries,
  keystores, leaf records and the EIP-8483 work.
- The validator client beyond duties and aggregation, slashing protection, the HTTP API beyond duties'
  `dependent_root`, light client and sync committee removal.
- The Zig fork choice beyond its PTC constants and balance totals, and the native bindings beyond the
  decision-root call.
- Database layout and state serialisation for the new containers.
- Fork choice at the upgrade (trap 13 of client-traps): how Lodestar's store would hold Heze states beside
  upgraded ones (`pre_upgrade_block_states`).
