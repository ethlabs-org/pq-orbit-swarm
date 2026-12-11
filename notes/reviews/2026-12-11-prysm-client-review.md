---
kind: review
title: Prysm can carry pq-orbit without a redesign, but its seed-keyed committee cache, its aggregation-only route to fork choice and five other Gloas and Heze shortcuts would get the spec wrong, and the spec's cache rule no longer covers the epoch before the upgrade
status: changes-requested
authors: casparschwa:orbit-11
model: Anthropic Claude
subject: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2 specs/_features/pq/, read from OffchainLabs/prysm@fd284e6f536a1d99f1fdc17119309698b9ad4ab5 (develop)
task: #43
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: ethlabs-org/consensus-specs@f66bfa8c918d4c07161b2ca9a254647a3e400092, OffchainLabs/prysm@fd284e6f536a1d99f1fdc17119309698b9ad4ab5, notes/reviews/2026-12-11-lighthouse-client-review.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/findings/2026-12-11-upgrade-cache-rule-drops-epoch-before.md, notes/analysis/2026-12-11-ptc-at-32.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-upgrade-boundary.md
updated: 2026-12-11
---

## Verdict

**changes-requested**, for one spec gap; everything else is a client matter. Nothing in pq-orbit fights
Prysm's architecture. It has no fixed-size tables to resize, its Gloas proposer lookahead already draws
from active unslashed validators through its own scan, and the state holds a PTC window. The risk sits
in seven places where Prysm's Gloas and Heze code takes a shortcut that is right today and wrong under
pq-orbit. Two of them reach further than
[client-traps-at-the-fork](../analysis/2026-12-10-client-traps-at-the-fork.md) and the
[Lighthouse review](2026-12-11-lighthouse-client-review.md) say:

- **Every committee lookup is keyed by the attester seed alone** (§1). That key is safe today only
  because activity is fixed four epochs ahead. Under pq-orbit it serves Heze committees for F and F+1,
  and in steady state it serves one branch's attesting set to another branch with the same seed.
- **A single attestation reaches fork choice only after the pool aggregates it** (§6). Prysm has no
  aggregator gate, unlike Lighthouse. Without aggregators, a vote that nothing else can aggregate with
  never reaches fork choice, and the minority-head votes that matter in a split are the likeliest to be
  lone.

The spec gap: the cache rule in validator.md names only the upgrade epoch and the next. Shortened on
2026-12-11, it lost the epoch before the upgrade and the sentence that no attestation with a target
before the upgrade is included after it. No vector puts such an attestation in an F block. Prysm's
cache serves Heze's F−1 committees from the upgraded state, so it would accept a block the spec
rejects. It is filed as
[a finding](../findings/2026-12-11-upgrade-cache-rule-drops-epoch-before.md) in its own pull request.

## Checked

**Pins.** The spec at `pq-orbit`
[`7122a2a9d`](https://github.com/ethlabs-org/consensus-specs/tree/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq).
Prysm `develop` at
[`fd284e6f5`](https://github.com/OffchainLabs/prysm/tree/fd284e6f536a1d99f1fdc17119309698b9ad4ab5)
(2026-12-10, "Bump consensus-specs version to `v1.7.0-beta.5`"). It is the head of Prysm's
development branch today and holds the Gloas work: the PTC window, payload votes in fork choice,
the EIP-8045 proposer lookahead, and a Heze upgrade. It is four commits after `500a96304f`, the pin
of client-traps and two-totals. Those four commits touch fast confirmation, the HTTP API, envelope
range requests, spec references and the rounding of slot-component durations in
`config/params/config.go`, none of the code cited here, so the Prysm lines in
those records still hold. Prysm's Heze is a version bump of Gloas
([heze/upgrade.go](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/heze/upgrade.go#L13-L67)). It has no EIP-8483 key
registrations, which pq-orbit's upgrade reads, and no XMSS, leanVM or PQ code anywhere in the repository
(search for `xmss`, `leanvm`, `pq_registration`).

**Method.** Reading only; I did not build or run Prysm. Every claim cites a line of Prysm at `fd284e6f5`
and of the spec at `7122a2a9d`. Three read-only search subagents collected file and line facts, and I
read every load-bearing path myself. A separate Claude Opus subagent that did not write this record
checked every citation against both pins; that is a same-family check, not a cross-family review.

**Not repeated here.** The trap table, the upgrade-boundary runs and the per-client estimates are in
client-traps. The three stake totals and Prysm's three-quantity port (+168/−11 lines, matching the spec
through slot 72) are in [two-totals](../analysis/2026-12-10-two-totals-at-the-fork.md). The PTC at 32 is
in [ptc-at-32](../analysis/2026-12-11-ptc-at-32.md). This review adds what is specific to Prysm.

Throughout, F is the upgrade epoch. "Prysm" links point at `fd284e6f5`, "spec" links at `7122a2a9d`.

### Summary

| § | Item | Prysm site | What a straightforward port breaks | Rough size | Spec change removes it? |
| --- | --- | --- | --- | --- | --- |
| 1 | Caches keyed by epoch or seed | committee cache, `getRecentPreState`, proposer lookahead | Heze committees for F−1, F and F+1; one branch's set served to another; F's committees taken from a branch with another F−1 | about 80 lines | partly: the finding restores the rule; a set-dependent seed would end the steady-state trap |
| 2 | Cached totals | `TotalActiveBalance`, the precompute's `ActiveCurrentEpoch`, unrealized justification, justified balances | one number serves four meanings; F−1's Heze votes justify in fork choice; stale core-entry budget | per two-totals, plus about 80 lines for core totals | no |
| 3 | MaxEB 8,192 | effective-balance updates, `ValidatorMaxEffectiveBalance`, both selections | 8,192 ETH validators cut and swept at 2,048; selections at 2,048 | about 20 lines | no |
| 4 | Three epochs of sets | `ActiveValidatorIndices`, beacon API committees | an epoch the state no longer holds read from its modulo-3 slot | about 30 lines | no |
| 5 | Raw XMSS signatures | proto types, signature sets, three BLS merges, packing | signatures in committee order; 8-attestation cap | large | no (index order is the better rule) |
| 6 | One subnet, no aggregation | pool to fork choice, subnets, scoring | lone votes never reach fork choice; global subnet count | about 120 lines plus removing aggregation | no |
| 7 | PTC at 32 | proto-array vote bitfields, SSZ sizes per build | pre-fork blocks judged at 32's threshold (trap 14); no vote margin; one PTC size per build | about 60 lines | partly: trap 14's proposed cut |

## Issues

### 1. Caches keyed by epoch or seed

**The committee cache's key is the seed alone.** `committeeKeyFn` returns `key(info.Seed)`
([Prysm cache/committee.go L56–61](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/cache/committee.go#L56-L61),
[L258–259](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/cache/committee.go#L258-L259)). The seed hashes the attester domain, the epoch
and the RANDAO mix of E−2
([randao.go L22–35](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/randao.go#L22-L35)). The cache supplies
`ActiveValidatorIndices`
([validators.go L96–121](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/validators.go#L96-L121)), `ActiveValidatorCount`
([L146–177](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/validators.go#L146-L177)) and every committee.
`UpdateCommitteeCache` returns early when the seed already has an entry
([beacon_committee.go L480–483](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/beacon_committee.go#L480-L483)). This
confirms trap 1 and trap 2 of client-traps at this pin. The specifics:

- **Heze fills F's and F+1's entries.** Epoch processing at the end of F−2 builds the PTC window for F
  through `computePTC`, which reads `ActiveValidatorCount` and `BeaconCommitteeFromState`
  ([payload_attestation.go L138, L157](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/gloas/payload_attestation.go#L131-L170)). On
  a miss these scan and fill the cache
  ([beacon_committee.go L614–634](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/beacon_committee.go#L614-L634)). The end
  of F−1, still a Heze state, does the same for F+1. `updateEpochBoundaryCaches` also primes the next
  epoch at every epoch start
  ([process_block.go L516](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/blockchain/process_block.go#L504-L532)). Nothing clears the
  cache in production: `ClearCache`
  ([L519–524](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/beacon_committee.go#L519-L524)) has only test and spectest
  callers. The upgrade does not change F's seed, so the PQ state is served Heze's committees for F and
  F+1, drawn from every active validator. Heze has 64 committees a slot where the attesting set gives 2.
  Client-traps ran this in Prysm: correct attestations were rejected at F, and F's second block was
  rejected.
- **The empty F−1 set never displaces Heze's.** The upgrade writes an empty attesting set for F−1
  ([spec fork.md L466–483](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L466-L483)). Prysm's scan does not cache an empty list
  ([beacon_committee.go L637–639](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/beacon_committee.go#L636-L640)), and
  `ActiveValidatorIndices` errors on one
  ([validators.go L117–118](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/validators.go#L117-L118)). Heze's entry for
  seed(F−1) is still in the four-entry LRU
  ([committee.go L27](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/cache/committee.go#L27)), so the PQ state serves F−1's Heze
  committees. An F block that carries an attestation with target F−1 then passes in Prysm. The spec
  rejects it, because F−1 has one empty committee
  ([spec beacon-chain.md L2594](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2585-L2594)). An F proposer whose validator sat in an
  F−1 committee needs only its XMSS key to build such a block, so this is a split, not a lost slot.
  This is the case the [finding](../findings/2026-12-11-upgrade-cache-rule-drops-epoch-before.md) covers.
- **In steady state the seed does not determine the set.** Today a seed fixes the active set, because
  activity changes only at `ActivationExitEpoch`, four epochs on
  ([validators.go L189–190](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/validators.go#L189-L190)). Under pq-orbit the set
  of E is drawn at the end of E−2 from unslashed candidates and current balances
  ([spec L2087–2097](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2087-L2097),
  [L1393–1402](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1393-L1402)). Two equivocating blocks in E−2 share their VRF reveal and
  so the seed of E. If only one carries a slashing, or a consolidation that moves a validator across the
  core's cut, the two branches have different sets of E under one key. Before `f3b06c28e` the spec said
  "whatever key it cached them under, such as the seed"; at `7122a2a9d` it says nothing about seed keys.
  The fix is a key that commits to the set: the root of the state's attesting set for E, or (epoch,
  decision root) as Lighthouse keys. A spec change would remove the trap instead: mixing the attesting
  set's root into the attester seed. The cost is that the last proposer of E−2 can then steer committee
  placement by choosing which slashings to include (client-traps, open questions).
- **The attestation pre-state shortcut compares F's committees one epoch too early.**
  `getRecentPreState` hands out the head state when the head and the target agree on the root at the
  end of F−2 ([process_attestation_helpers.go L33–49](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/blockchain/process_attestation_helpers.go#L23-L82),
  with `dependentRootForEpoch` at
  [forkchoice.go L851–871](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/forkchoice/doubly-linked-tree/forkchoice.go#L851-L871)). F's
  sets are drawn in the upgrade from the state at F's first slot
  ([spec fork.md L43–46](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L43-L49)), so they depend on the last block of F−1. Two F−1 tips that
  share F−2 pass the check. A head in F on one tip then supplies the committees for an attestation that
  targets F on the other, both in gossip
  ([validate_beacon_attestation.go L226](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/sync/validate_beacon_attestation.go#L221-L266))
  and in fork choice ([process_attestation.go L60](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/blockchain/process_attestation.go#L42-L123)).
  The fork-version guard at L55 covers only a head one epoch behind the target. The fix compares the
  roots at the end of F−1 when the target is `PQ_FORK_EPOCH`. Everything that keys duties on
  `DependentRoot`, including the beacon API's `dependent_root`, needs the same exception. Lighthouse's
  `attester_shuffling_decision_slot` has the same gap.
- **Proposers: the accessor trap is gone in steady state and moves to the upgrade.** The Lighthouse
  review warned that redefining `get_active_validator_indices` moves proposers into the attesting set.
  Prysm's Gloas lookahead already reads its own uncached scan of active unslashed validators
  ([gloas/proposer_lookahead.go L32](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/gloas/proposer_lookahead.go#L17-L42),
  [validators.go L131–142](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/validators.go#L131-L142)). That scan is
  exactly the spec's `get_attesting_candidates`
  ([spec L1393–1402](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1393-L1402)), from which `get_beacon_proposer_indices` draws
  ([L1445–1453](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1445-L1453)), so a redefined `ActiveValidatorIndices` leaves
  steady-state proposers alone. The trap moves to two places:
  - **The upgrade.** The only lookahead initializer, Fulu's `InitializeProposerLookahead`
    ([beacon_committee.go L571–585](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/beacon_committee.go#L571-L585),
    called at [fulu/upgrade.go L25](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/fulu/upgrade.go#L20-L37)), reads
    `ActiveValidatorIndices`. A PQ upgrade copied from it gets either the attesting set (redefined
    accessor) or Heze's slashed-inclusive set from the seed cache (unported); the spec uses candidates
    ([fork.md L580–585](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L580-L585)). The Heze upgrade only copies the lookahead
    ([heze/upgrade.go L56](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/heze/upgrade.go#L56)), so there is no Heze model to
    follow.
  - **The fallback.** `BeaconProposerIndexAtSlot` uses the lookahead for the current and next epoch and
    otherwise falls back to `ActiveValidatorIndices`
    ([validators.go L265–289](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/validators.go#L265-L289)).
- **Placement in epoch processing.** `process_attesting_set_update` runs between the proposer lookahead
  and the PTC window ([spec L1992–1995](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1976-L1997)). In Prysm it goes between
  [transition/gloas.go L198 and L201](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/transition/gloas.go#L198-L201). Placed after,
  `computePTC` reads E+2 from a slot that still holds E−1.

Size: about 80 lines across the cache key, the upgrade, the dependent-root exception and the epoch
order.

### 2. Cached totals

Two-totals lists Prysm's readers and ran its port. Added here:

- **One precompute number serves four meanings.** `InitializePrecomputeValidators` sums every active
  validator into `ActiveCurrentEpoch`
  ([epoch_precompute.go L53–55](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/altair/epoch_precompute.go#L53-L55)). Epoch
  processing reads that one number in four places:
  - the base reward multiplier ([L273](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/altair/epoch_precompute.go#L273)), which
    needs S;
  - the flag-reward denominator ([L309](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/altair/epoch_precompute.go#L309)), which
    needs the previous epoch's attesting set;
  - justification ([justification_finalization.go L66–80](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/epoch/precompute/justification_finalization.go#L57-L85)),
    which needs the core's stake against core target votes
    ([spec L2008–2028](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2008-L2028));
  - the pending-deposit churn ([transition/gloas.go L166](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/transition/gloas.go#L166)),
    which needs T.

  A port that redefines only `ActiveValidatorIndices` reaches none of them, because the precompute
  tests activity inline.
- **Unrealized justification counts F−1's Heze votes.** Fork choice pulls up tips with
  `UnrealizedCheckpointBalances`, which reads raw validator records with its own activity tests
  ([stateutil/unrealized_justification.go L15–56](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/state/stateutil/unrealized_justification.go#L15-L56)).
  The upgrade carries the participation lists
  ([spec fork.md L524–525](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L524-L525)). At F, the previous epoch's target flags are therefore
  Heze's F−1 votes, and this function counts them against all active stake. The spec counts only F−1's
  core, which is empty, so F−1 cannot be justified from F on. Prysm's pulled-up tips would show F−1
  justified, and fork choice filters on that. Client-traps' trap 5 found the epoch-processing half by
  running it; this is the same error on the fork-choice path, which no accessor redefinition reaches.
  The function needs the cores of the current and previous epochs passed in.
- **The core-entry budget reads a stale total.** The balance cache key is (root at the end of the
  previous epoch, current epoch, validator count)
  ([balance_cache_key.go L12–43](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/cache/balance_cache_key.go#L12-L43)). Effective-balance
  updates in E's epoch processing ([transition/gloas.go L175](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/transition/gloas.go#L175))
  change none of it. A `TotalActiveBalance` call
  ([rewards_penalties.go L61–97](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/rewards_penalties.go#L61-L97)) from
  `process_attesting_set_update` would get E's total from before the updates, where the spec reads it
  after them ([spec L1462–1466](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1462-L1466), after L1985). This confirms trap 7; the
  port computes that total uncached.
- **The Lighthouse epoch-cache trap does not apply to Prysm's balance cache.** The same key survives the
  upgrade, but no Heze state in epoch F exists to fill it. There is one slot loop, and it upgrades right
  after the slot moves into F
  ([transition.go L316–321](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/transition/transition.go#L295-L330)), so every value
  cached for F comes from an upgraded state. Prysm's carried caches are the committee cache (§1), not
  the totals.
- **Fork choice needs core balances from the checkpoint state.** Justified balances come from
  `ActiveNonSlashedBalancesByRoot`
  ([stategen/getter.go L103–122](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/state/stategen/getter.go#L101-L122), registered at
  [service.go L129](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/state/stategen/service.go#L129)). Their sum divided by 32 is
  `committeeWeight` ([forkchoice.go L808–815](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/forkchoice/doubly-linked-tree/forkchoice.go#L795-L817)),
  which sets proposer boost
  ([proposer_boost.go L50](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/forkchoice/doubly-linked-tree/proposer_boost.go#L40-L53)),
  the reorg thresholds
  ([reorg_late_blocks.go L80, L94](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/forkchoice/doubly-linked-tree/reorg_late_blocks.go#L30-L98)),
  the Gloas boost gate and the builder-withhold check
  ([gloas.go L719, L583](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/forkchoice/doubly-linked-tree/gloas.go#L575-L730)). The spec
  counts the core in all of them ([fork-choice.md L537–589](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L537-L589)), so one
  change to the rooter carries every reader, which is less work than in Lighthouse. The rooter reads the
  justified block's state at its own epoch, not the checkpoint state. Under pq-orbit the core changes
  every epoch through entries, so a justified epoch whose first slot is empty gets the previous epoch's
  core. At F that state is Heze's and has no core at all (trap 13).

Size: per two-totals, plus about 80 lines for core totals in justification, unrealized justification and
the rooter. Spec change: none.

### 3. Tables sized by maximum effective balance

Prysm has **no table sized by maximum effective balance**: no base-reward array, nothing indexed by
increments. The one sizing derived from it is a slice capacity in the rewards API
([rpc/eth/rewards/handlers.go L299–301](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/rpc/eth/rewards/handlers.go#L292-L313)). The
Lighthouse panic has no Prysm counterpart; the 2,048 ETH constant sits in four functions instead:

- Effective-balance updates clamp 0x02 validators at `MaxEffectiveBalanceElectra`
  ([effective_balance_updates.go L47–53](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/electra/effective_balance_updates.go#L32-L63)),
  so a validator merged to 8,192 ETH drops to 2,048 at the first epoch end (run in client-traps).
- `ValidatorMaxEffectiveBalance` returns 2,048 for every 0x02 validator
  ([validators.go L544–549](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/validators.go#L532-L549)). The spec reads a
  stored cap from credential bytes 1–2
  ([spec L1228–1241](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1228-L1241)). Prysm reads this function in the partial-withdrawal
  predicate ([L505](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/validators.go#L505)), the deposit path
  ([electra/deposits.go L574](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/electra/deposits.go#L574)) and the sweep amount
  ([getters_withdrawal.go L227](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/state/state-native/getters_withdrawal.go#L227)). Unported,
  the sweep withdraws everything above 2,048 ETH from a validator whose stored cap is 8,192.
- Proposer selection ([validators.go L346](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/validators.go#L346)) and PTC
  selection ([payload_attestation.go L271, L294](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/gloas/payload_attestation.go#L259-L304))
  use 2,048 as the threshold, where the spec uses `MAX_EFFECTIVE_BALANCE_PQ`
  ([spec L1086](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1086)).

Overflow is not a risk: 8,192 ETH × 65,535 is about 5.4·10^17 gwei, inside `uint64`. About 20 lines.
Spec change: none needed; `test_stored_cap_below_effective_balance` and
`test_transition_merged_target_above_electra_cap_attests` catch every site but the sweep, by reading.

### 4. Three epochs of attesting sets

- **No accessor has a range check.** `ActiveValidatorIndices` answers any epoch: the seed never errors,
  and a miss scans the registry
  ([validators.go L96–121](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/validators.go#L96-L121)). The spec asserts on
  any epoch the state does not hold ([spec L1340–1345](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1340-L1345)). The
  straightforward port, `attesting_sets[epoch % 3]` without the epoch check, returns the wrong epoch's
  set silently. The beacon API's committees endpoint bounds the epoch only from above
  ([rpc/eth/beacon/handlers.go L1248–1252](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/rpc/eth/beacon/handlers.go#L1243-L1256)). A
  request for E−2 on a state in E reads slot (E−2) mod 3, which holds E+1's set, and returns E+1's
  committees as E−2's. The v1alpha1 committee and assignment endpoints replay a state to the requested
  epoch first, which is right
  ([committees.go L76–84](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/rpc/prysm/v1alpha1/beacon/committees.go#L70-L90)). The port
  checks `AttestingSet.epoch` on every read and sends older epochs to a replayed state.
- **Gossip and fork choice already fetch the target's state.** On a miss, `getAttPreState` regenerates
  the target checkpoint state
  ([process_attestation_helpers.go L143–152](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/blockchain/process_attestation_helpers.go#L132-L164)),
  so older targets are read from a state that holds their set. The spec IGNOREs a target more than one
  epoch before the head state's ([spec p2p L829–837](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L829-L837)). Prysm regenerates
  instead, which costs time, not correctness.
- **Size.** Three sets of up to 8,192 indices are about 197 KB of state, one of which changes per epoch.
  Committee caches stay sized by the set (`SortedIndices`).

About 30 lines. Spec change: none.

### 5. Raw leanXMSS signatures in attestations and blocks

- **Types.** Attestation, single attestation and indexed attestation signatures are 96 bytes in the
  protos ([attestation.proto L147, L214](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/proto/prysm/v1alpha1/attestation.proto#L140-L216),
  [beacon_core_types.proto L153](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/proto/prysm/v1alpha1/beacon_core_types.proto#L146-L164)), and the
  validator key is 48 bytes
  ([L205–206](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/proto/prysm/v1alpha1/beacon_core_types.proto#L203-L207)). `ComputeSigningRoot` returns
  32 bytes ([signing_root.go L97](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/signing/signing_root.go#L97)). PQ needs 1,894-byte
  signatures concatenated in a byte list (Since [`f66bfa8c9`](https://github.com/ethlabs-org/consensus-specs/commit/f66bfa8c918d4c07161b2ca9a254647a3e400092), `XMSSSignatures` is a `ProgressiveList[XMSSSignature]`, one signature per attester in validator-index order, not a byte list; the wire bytes are the same and the hash tree root changes.), 36-byte keys and a 36-byte padded signing root
  ([spec L227–257](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L222-L257), [L1022–1035](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1022-L1035)).
  Block signature sets are built one per attestation, over an aggregated public key
  ([blocks/signature.go L196, L202](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/blocks/signature.go#L169-L216)), and become one
  per attester.
- **Trap: three places merge signatures, and each keeps committee order.**
  - The default pool aggregates single attestations with BLS
    ([attestations.go L38–71](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/proto/prysm/v1alpha1/attestation/aggregation/attestations/attestations.go#L36-L71)).
  - The experimental pool merges each new bit with `bls.AggregateSignatures`
    ([cache/attestation.go L107–108, L273](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/cache/attestation.go#L100-L275)).
  - The on-chain aggregate sorts by committee, concatenates bits in committee order and aggregates the
    signatures ([proposer_attestations_electra.go L70–101](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/rpc/prysm/v1alpha1/validator/proposer_attestations_electra.go#L52-L107)).

  Swapping concatenation in for aggregation in that last loop gives signatures in committee and bit
  order. The spec orders them by validator index across all committees
  ([validator.md L371–372](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L354-L382)) and checks that order in
  `is_valid_indexed_attestation` ([spec L1305–1328](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1305-L1328));
  `test_invalid_signatures_in_committee_order` rejects the other order. The port keeps one signature
  per attester in the pool and emits them sorted by index.
- **Packing.** Blocks are capped at `MaxAttestationsElectra`, 8, both in selection
  ([proposer_attestations.go L122](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/rpc/prysm/v1alpha1/validator/proposer_attestations.go#L121-L125))
  and in on-chain layers ([L154](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/rpc/prysm/v1alpha1/validator/proposer_attestations.go#L154);
  [mainnet_config.go L180](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/config/params/mainnet_config.go#L180)). PQ allows 16 attestations and
  1,024 signatures shared with attester slashings
  ([spec L501–502](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L501-L502), [L2519](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2519)). Prysm has no
  signature budget at all (trap 9).
- **Rough sizes.** A full block carries about 1.94 MB of signatures. Fork choice and packing see about
  256 single attestations a slot.

Spec change: none.

### 6. One attestation subnet, no aggregation

- **Prysm has no aggregator gate, but its route to fork choice runs through aggregation.** The Lighthouse
  trap, importing only for one's own aggregation duties, does not exist here: every valid gossip attestation that no pooled aggregate
  already covers goes into the pool
  ([subscriber_beacon_attestation.go L24–34](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/sync/subscriber_beacon_attestation.go#L18-L36)).
  Fork choice, however, reads only the pool's aggregated, block and fork-choice lists. Each period the
  pool aggregates the unaggregated list
  ([prepare_forkchoice.go L66–73](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/operations/attestations/prepare_forkchoice.go#L61-L110)),
  and an attestation that no other shares data and committee with stays behind as a leftover
  ([kv/aggregated.go L86–99](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/operations/attestations/kv/aggregated.go#L68-L113),
  [attestations.go L42–44](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/proto/prysm/v1alpha1/attestation/aggregation/attestations/attestations.go#L42-L44)).
  `processAttestations` never sees it
  ([receive_attestation.go L228](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/blockchain/receive_attestation.go#L223-L258)). Today an
  aggregator's aggregate covers that vote. Under pq-orbit there are no aggregators
  ([spec p2p L47–53](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L47-L53)), so a lone vote never moves fork choice. In a split,
  the votes for the minority head are the likeliest to be lone. The experimental pool does include them
  ([L67](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/operations/attestations/prepare_forkchoice.go#L66-L67)), but through a BLS merge
  (§5). The port feeds each valid single attestation's index to fork choice directly. Fork choice needs
  no signature
  ([process_attestation.go L121](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/blockchain/process_attestation.go#L101-L122)). Cost:
  about 256 XMSS verifications a slot, under 20 ms at client-traps' per-verification times.
- **Proposers already pack unaggregated attestations.** The default packer reads the unaggregated list
  next to the aggregated one
  ([proposer_attestations.go L48–53](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/rpc/prysm/v1alpha1/validator/proposer_attestations.go#L42-L54)),
  as the spec's `compute_block_attestations` needs ([validator.md L291–295](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L287-L295)).
  The pool's 2.2 KB entries then replace 96-byte ones.
- **The subnet count is one global value.** `AttestationSubnetCount`
  ([config.go L354](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/config/params/config.go#L354), 64 at
  [mainnet_config.go L389](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/config/params/mainnet_config.go#L389)) drives `ComputeSubnetForCommitteesPerSlot`
  ([helpers/attestation.go L113](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/attestation.go#L110-L114)), which
  `ComputeSubnetFromCommitteeAndSlot` calls ([L104–106](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/attestation.go#L104-L106)) and topic
  registration ([p2p/topics.go L171](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/p2p/topics.go#L171)). PQ needs 1 from F and 64
  before it ([spec p2p L59–65](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L55-L65)), so the value becomes fork-dependent. Nodes
  join persistent and aggregator subnets
  ([subscriber.go L237–244](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/sync/subscriber.go#L237-L244)). With one subnet and one per
  node, every node joins `beacon_attestation_0` through the persistent set, as the spec requires. The
  aggregate topic is subscribed unconditionally
  ([L225](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/sync/subscriber.go#L225)) and has to stop at F.
- **Scoring expects the wrong rate, but nothing penalizes it.** The attestation topic expects active
  validators ÷ subnets ÷ 32 messages a slot
  ([gossip_scoring_params.go L336–338](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/p2p/gossip_scoring_params.go#L328-L387)), from a
  count read once from the finalized state and never refreshed
  ([L164–197](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/p2p/gossip_scoring_params.go#L164-L197)). With one subnet and the count of
  all active validators, the topic expects about 15,600 a slot at 500,000 validators, against 256
  delivered. Mesh-delivery scoring is off (`meshDeliveryIsScored = false`,
  [L73](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/p2p/gossip_scoring_params.go#L73)), so only first-delivery credit is
  miscalibrated and no peer is penalized. The networking record's failure mode returns only if Prysm
  turns mesh scoring on; the count should be the attesting set's size, refreshed at F.
- **Gossip reads committees from the target state, after the epoch checks.** The time and epoch checks
  run first ([validate_beacon_attestation.go L90–94](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/sync/validate_beacon_attestation.go#L88-L96)).
  The committee count ([L310](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/sync/validate_beacon_attestation.go#L310)) and the
  committee ([L237](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/sync/validate_beacon_attestation.go#L237)) both come from the
  target's checkpoint state. On this path I did not find the head-state count before the epoch checks
  that trap 8 describes; the line it would sit on is unchanged since `500a96304f`. The spec reads the
  head state processed to the target ([spec p2p L829–837](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L829-L837)). The two
  agree unless the branches split before the target's set was drawn, and at F, where §1's
  dependent-root gap applies.

About 120 lines, plus removing aggregation (topics, duties, the aggregate pools). Spec change: none.

### 7. Payload timeliness committee at 32

Trap 14 of client-traps covers the main Prysm trap: three `Bitvector512` vote fields per node
([types.go L70–72](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/forkchoice/doubly-linked-tree/types.go#L52-L73)) and thresholds of
`fieldparams.PTCSize/2`
([gloas.go L281–295](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/forkchoice/doubly-linked-tree/gloas.go#L260-L317)). One store
cannot judge F−1's 512-entry lists and F's 32-entry lists, as the spec does
([fork-choice.md L143–145](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L141-L145)). Added here for Prysm:

- **The PTC size is fixed per build, not per fork.** `PTCSize` is a preset constant
  ([fieldparams/mainnet.go L58](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/config/fieldparams/mainnet.go#L58)), and the SSZ sizes of PTC
  committees and bits are substituted per preset at build time
  ([ssz_proto_library.bzl L37–39](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/proto/ssz_proto_library.bzl#L37-L39), used by
  [gloas.proto L265–270](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/proto/prysm/v1alpha1/gloas.proto#L265-L270)). The PQ state's 32-member
  window entries ([spec fork.md L561–562](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L561-L562)) sit next to Heze's 512-member ones,
  so the port needs a second size substitution for PQ, not a new value for the old one. The same
  applies to `computePTC`'s stopping size
  ([payload_attestation.go L147](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/gloas/payload_attestation.go#L145-L153)).
- **The margin is cheap in Prysm's store.** Each node keeps who voted and who said yes
  ([SetPTCVote, gloas.go L537–549](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/forkchoice/doubly-linked-tree/gloas.go#L537-L549)).
  Yes minus no is therefore 2·present − attesters, to compare with
  `len · PROPOSER_SCORE_BOOST // 100`, 12 of 32
  ([spec fork-choice.md L482–495](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L482-L495), used at
  [L507–527](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L507-L527)). A `Bitvector512` holds 32 positions, so storage fits. The
  node needs its list size, set from the fork of its slot, and `ptcVotedEarlyAndAvailable` and
  `ptcVotedLate` need that size in place of the constant.
- **Payload attestations leave blocks.** `handleBlockPayloadAttestations`
  ([process_block.go L625–660](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/blockchain/process_block.go#L624-L660)) goes at F. Gossip
  votes already need the current slot
  ([validate_payload_attestation.go L51–55](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/sync/validate_payload_attestation.go#L51-L55)),
  as PQ's `on_payload_attestation_message` does ([spec fork-choice.md L234](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L234)).

About 60 lines. Spec change: trap 14's proposed cut of stored vote lists to `PTC_SIZE_PQ` at the upgrade,
not decided, would remove the threshold half for Prysm. One size per node would hold after F, with bits
32–511 of F−1's nodes cleared at the upgrade tick. The second SSZ size stays.

### The Lighthouse review's three new traps, in Prysm

| Lighthouse trap | In Prysm at `fd284e6f5` |
| --- | --- |
| Gossip attestations imported only for own aggregation duties | No gate; every valid one is pooled. But fork choice sees a single attestation only after aggregation, so lone votes are lost without aggregators (§6). |
| Epoch cache keyed across the upgrade | Not for totals: the balance cache can only be filled from upgraded states for F. Yes for committees: the seed key carries Heze's F−1, F and F+1 committees into PQ (§1). |
| Proposers from the attesting set if the accessor is redefined | Not in steady state: the Gloas lookahead uses its own candidate scan. Yes at the upgrade if it copies Fulu's initializer, and in the fallback for epochs outside the lookahead (§1). |

### What a port does first

In order of blast radius:

1. The seed-only cache key and the F−1 empty set (§1).
2. Fork choice's route for single attestations (§6).
3. The upgrade's proposer lookahead and the dependent-root exception for F (§1).
4. Unrealized justification and the precompute's four totals (§2).
5. The signature type and pool (§5), then the PTC sizes (§7).

Client-traps' estimate for Prysm, 2–3 months, still fits on top of a Heze with EIP-8483, which Prysm does
not have yet; this review moves no item outside it.

## Not checked

- No Prysm build or run; every result here is by reading. Two-totals ran a Prysm port, and client-traps
  ran Prysm's Gloas-to-Heze fork as a stand-in. Nothing here was run, including the claim that a lone
  single attestation never reaches fork choice, which rests on reading the pool code.
- The slasher, which works on BLS indexed attestations; the validator client beyond aggregation (XMSS
  leaf records, keystores); slashing protection; database migrations for new containers; the HTTP API
  beyond the committees and rewards endpoints.
- Fast confirmation (`beacon-chain/confirmation`), which the spec now tells clients not to run across the
  upgrade before the justified checkpoint reaches it.
- EIP-8483 registrations and the upgrade's merge and exit logic, which Prysm's Heze lacks.
