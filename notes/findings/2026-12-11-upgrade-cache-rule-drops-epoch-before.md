---
kind: finding
title: The cache rule at the upgrade no longer covers the epoch before it, and no vector puts an attestation targeting that epoch in an upgrade-epoch block, so a client that keeps Heze's committees for it accepts blocks the spec rejects
status: open
severity: medium
authors: casparschwa:orbit-11
task: #43
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: ethlabs-org/consensus-specs@f3b06c28ef9c16d968f1c0087f42d2b6f2ea46b7, ethlabs-org/consensus-specs@62f2da008dda5f64f905434b38e1e90cde5c5ab5, OffchainLabs/prysm@fd284e6f536a1d99f1fdc17119309698b9ad4ab5, notes/reviews/2026-12-11-prysm-client-review.md, notes/reviews/2026-12-11-lighthouse-client-review.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-spec-rationale-fork.md
updated: 2026-12-11
---

## Summary

The upgrade replaces the attesting set of the epoch before the upgrade, F−1, with an empty one. From
then on, no attestation that targets F−1 is valid in a block. validator.md tells clients to drop
committees they computed before the upgrade only for F and F+1. On 2026-12-11, `f3b06c28e`
shortened it and dropped F−1 together with the sentence "After the upgrade, no attestation whose target
is before the upgrade epoch is included in a block", and `62f2da008` removed the matching text from
fork.md. No test checks the rule. A client that keeps Heze's F−1
committees, as Prysm's seed-keyed cache does, accepts an F block carrying an F−1 attestation that the
spec rejects, and splits from clients that follow the spec.

## Where

At `7122a2a9d`:

- [`initialize_attesting_sets`, fork.md L466–483](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L466-L483) writes an empty attesting
  set for F−1. The introduction says so ([fork.md L43–46](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L43-L49)).
- [validator.md L207–210](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L207-L210): "The upgrade changes the attesting sets and
  proposers of the upgrade epoch and the next. A client computes duties for these epochs from the
  upgraded state, see `upgrade_to_pq`, and drops any shufflings, committees or proposer lookahead it
  computed for them before the upgrade." F−1 is not among "these epochs".
- [`process_attestation`, beacon-chain.md L2571–2594](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2571-L2594) accepts a target
  of the previous epoch. For F−1 after the upgrade, `get_committee_count_per_slot` gives 1 and the
  committee is empty, so `assert len(committee_attesters) > 0` fails for every such attestation.

What the text said before:

- At [`cfc4b08e8`](https://github.com/ethlabs-org/consensus-specs/blob/cfc4b08e859146f01dfc890190dbc1acfaab2aef/specs/_features/pq/validator.md#L171-L179),
  the parent of `f3b06c28e`, validator.md said: "The upgrade empties the attesting set of the epoch before it and changes that of
  the upgrade epoch and the next ... A client drops every shuffling, committee and proposer lookahead
  it computed for any of these epochs before the upgrade, whatever key it cached them under, such as
  the seed, the epoch and decision root, or a cache carried through the upgrade ... After the upgrade,
  no attestation whose target is before the upgrade epoch is included in a block."
- [`f3b06c28e`](https://github.com/ethlabs-org/consensus-specs/commit/f3b06c28ef9c16d968f1c0087f42d2b6f2ea46b7)
  ("pq: split compute_block_attestations and shorten validator notes") replaced that with the text
  above.
- [`62f2da008`](https://github.com/ethlabs-org/consensus-specs/commit/62f2da008dda5f64f905434b38e1e90cde5c5ab5)
  removed fork.md's matching sentence, "The committees of the epoch before the upgrade, of the upgrade
  epoch and of the next change at the upgrade, after their seeds are fixed, so duties, committees and
  committee caches for them must be computed from the upgraded state."

## Evidence

An argument, checked by reading the spec and Prysm at the pins above; nothing was run.

1. **The spec rejects the attestation.** In F's first block, an attestation whose target is F−1 passes
   the epoch checks of `process_attestation`, since F−1 is the previous epoch. The upgraded state's
   F−1 set is empty, so the committee is empty and the assert at L2594 fails. Fork choice also ignores
   such targets (`validate_on_attestation`,
   [fork-choice.md L433–440](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L433-L440)), so they matter only inside blocks.
2. **A client that keeps Heze's committees accepts it.** Prysm keys committees by the attester seed
   alone, and the upgrade does not change F−1's seed
   ([cache/committee.go L56–61](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/cache/committee.go#L56-L61)). Prysm does not cache an
   empty list, so Heze's F−1 entry is never displaced
   ([beacon_committee.go L636–640](https://github.com/OffchainLabs/prysm/blob/fd284e6f536a1d99f1fdc17119309698b9ad4ab5/beacon-chain/core/helpers/beacon_committee.go#L636-L640)). Read
   from the PQ state, the cache returns Heze's F−1 committees. Lighthouse carries Heze's caches through
   its own upgrades and would do the same (Lighthouse review §1).
3. **Building such a block is cheap.** An F proposer whose validator sat in an F−1 committee signs F−1
   attestation data with its own XMSS key, which it registered in Heze. It can do the same with any
   other validator it runs. The signature verifies, because after the upgrade the state holds that key.
4. **No test covers it.** We found no test under `tests/.../test/pq` at `7122a2a9d` that includes an
   F−1 attestation in an F block; the transition tests at
   [test_transition.py](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/tests/core/pyspec/eth_consensus_specs/test/pq/transition/test_transition.py)
   do not build one. The Lighthouse review found none at `2aef45d3d` either.

The rule for F and F+1 still names no cache keys, so a reader of validator.md alone may also not see
that a seed-keyed cache is affected for those epochs. That is the same regression, and the same fix
covers it.

## Proposed fix

- Restore F−1 in validator.md L207–210, as "The upgrade empties the attesting set of the epoch before it
  and changes those of the upgrade epoch and the next", with "these epochs" covering all three. Restore
  the sentence that no attestation whose target is before the upgrade epoch is included in a block, and
  "whatever key it cached them under, such as the seed". About three lines of text.
- Add a transition vector, an F block with one attestation that targets F−1 and carries valid XMSS
  signatures from F−1 committee members, expected invalid. A cached-committee client fails it.

## Resolution

Open.
