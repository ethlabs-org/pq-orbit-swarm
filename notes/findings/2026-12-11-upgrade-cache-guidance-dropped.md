---
kind: finding
title: The shortened upgrade guidance no longer tells clients to drop caches of the epoch before the upgrade, or caches keyed by seed or carried through the upgrade, which are the cases Lighthouse and Teku have
status: open
severity: low
authors: casparschwa:orbit-12
task: #44
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: notes/reviews/2026-12-11-teku-client-review.md, notes/reviews/2026-12-11-lighthouse-client-review.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-upgrade-boundary.md, ethlabs-org/consensus-specs@62f2da008dda5f64f905434b38e1e90cde5c5ab5, ethlabs-org/consensus-specs@f3b06c28ef9c16d968f1c0087f42d2b6f2ea46b7, Consensys/teku@b4f1df09f7911bc7d6181c4ce4cace9209c77b59
updated: 2026-12-11
---

## Summary

At `7122a2a9d` the only guidance on caches at the upgrade is one sentence in validator.md: a client
"drops any shufflings, committees or proposer lookahead it computed for them", meaning the upgrade epoch
and the next, "before the upgrade". Until two commits that shortened the notes on 2026-12-11, fork.md
and validator.md also covered the epoch before the upgrade, whose attesting set the upgrade empties, and
caches "whatever key it cached them under, such as the seed, the epoch and decision root, or a cache
carried through the upgrade". The state transition is unchanged and still rejects what those sentences
warned about, so this is a gap in guidance, not in a rule. But the cut cases are exactly the ones the
client reviews find, so a client team reading the spec at `7122a2a9d` gets no warning about them.

## Where

- [validator.md L207–210](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L199-L210), "Validator assignments": the remaining sentence,
  which names the upgrade epoch and the next only.
- [fork.md L43–49](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L31-L49), the introduction: says the epoch before the upgrade gets an
  empty attesting set, with no word on caches.
- The rule the guidance served: [`initialize_attesting_sets`, fork.md L466–483](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L466-L483)
  writes the empty set of the epoch before the upgrade, and
  [`process_attestation`, beacon-chain.md L2594](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2585-L2598) then rejects an
  attestation from any of its committees.
- The cut text: validator.md before
  [`f3b06c28e`](https://github.com/ethlabs-org/consensus-specs/commit/f3b06c28ef9c16d968f1c0087f42d2b6f2ea46b7)
  ([L171–179](https://github.com/ethlabs-org/consensus-specs/blob/cfc4b08e859146f01dfc890190dbc1acfaab2aef/specs/_features/pq/validator.md#L169-L184)),
  and fork.md before
  [`62f2da008`](https://github.com/ethlabs-org/consensus-specs/commit/62f2da008dda5f64f905434b38e1e90cde5c5ab5)
  ([L64–77](https://github.com/ethlabs-org/consensus-specs/blob/f3b06c28ef9c16d968f1c0087f42d2b6f2ea46b7/specs/_features/pq/fork.md#L64-L77)),
  which also said that F−1's participation flags are not counted at the end of the upgrade epoch.

## Evidence

An argument from client code, by reading. Throughout, F is the upgrade epoch.

- **Caches carried through the upgrade.** Teku's Gloas upgrade copies the pre-state's transition caches
  (all but the latest total balances) into the new state
  ([GloasStateUpgrade.java L93–95](https://github.com/Consensys/teku/blob/b4f1df09f7911bc7d6181c4ce4cace9209c77b59/ethereum/spec/src/main/java/tech/pegasys/teku/spec/logic/versions/gloas/forktransition/GloasStateUpgrade.java#L93-L95)),
  committees keyed by (slot, index), active indices by epoch and shuffles by seed among them. A PQ
  upgrade written on that template carries Heze's committees of F−1 and F+1 into the PQ state
  ([the Teku review, §1](../reviews/2026-12-11-teku-client-review.md)). Lighthouse's Heze upgrade moves
  its caches across the same way, and a PQ upgrade that does so accepts an F−1 attestation in an F
  block, which the spec rejects ([the Lighthouse review, §1](../reviews/2026-12-11-lighthouse-client-review.md)).
- **The epoch before the upgrade.** Both cases above include F−1, which the remaining sentence does not
  name. Teku's block producer also keeps pooled attestations whose validation seed matches the block
  state's previous-epoch seed, which F−1's seed does across the upgrade, so it offers F−1's attestations
  to F's blocks ([the Teku review, §1](../reviews/2026-12-11-teku-client-review.md)).
- **Caches keyed by seed.** Prysm keys committees by seed, and F's seed is the same in Heze and upgraded
  states (trap 1 of [client-traps-at-the-fork](../analysis/2026-12-10-client-traps-at-the-fork.md)).
  "Computed for them before the upgrade" does not say that the key does not matter.
- **Participation flags of F−1.** The cut fork.md text said they are not counted at the end of F. Teku
  and Lighthouse count them there unless ported (trap 5 of client-traps; the Teku review, §2).

By grep of `test/pq` at `7122a2a9d`, no block, sanity or transition test puts an attestation targeting
F−1 into a block of F. `test_fork_choice_across_upgrade`
([fork_choice/test_upgrade.py L72–119](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/tests/core/pyspec/eth_consensus_specs/test/pq/fork_choice/test_upgrade.py#L72-L119))
checks such an attestation in fork choice only.

## Proposed fix

Restore one sentence after the remaining one in validator.md's "Validator assignments", for example:
"This holds also for the epoch before the upgrade, whose attesting set the upgrade empties, whatever key
the client cached them under, such as the seed, or the epoch and decision root, and for any cache carried
through the upgrade; and the participation flags of the epoch before the upgrade are not counted." Prose
only, no change of rule. Optionally, a block test with an F−1 attestation in F's first block, expected
invalid, which reaches the carried-cache and seed-matched paths in a client's block processing.

## Resolution

Open.
