---
kind: review
title: Grandine can carry pq-orbit without a redesign, but it has no Heze yet, its per-state committee cache rides through every upgrade, and gossip reads an un-upgraded state at the upgrade; no new spec problem, and the open finding on the epoch before the upgrade applies
status: changes-requested
authors: casparschwa:orbit-16
model: Anthropic Claude
subject: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2 specs/_features/pq/, read from grandinetech/grandine@51e86ee4ddf00caefdd67c2c0550035b5d336ba9 (develop)
task: #47
spec: ethlabs-org/consensus-specs@7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2
links: ethlabs-org/consensus-specs@f66bfa8c918d4c07161b2ca9a254647a3e400092, grandinetech/grandine@51e86ee4ddf00caefdd67c2c0550035b5d336ba9, grandinetech/eth2_libp2p@41a5ac01a5023692d4d5e173a31b890c6baf1aca, notes/reviews/2026-12-11-lighthouse-client-review.md, notes/reviews/2026-12-11-prysm-client-review.md, notes/reviews/2026-12-11-nimbus-client-review.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-two-totals-at-the-fork.md, notes/analysis/2026-12-11-ptc-at-32.md, notes/findings/2026-12-11-upgrade-cache-rule-drops-epoch-before.md, notes/findings/2026-12-11-signature-cache-wording.md, notes/analysis/2026-12-10-upgrade-boundary.md, notes/analysis/2026-12-10-maxeb-8192.md, notes/analysis/2026-12-10-networking-and-block-limits.md
updated: 2026-12-11
---

## Verdict

**changes-requested**, resting on the open
[finding on the epoch before the upgrade](../findings/2026-12-11-upgrade-cache-rule-drops-epoch-before.md),
which Grandine hits more directly than Prysm: its per-state cache is moved through every upgrade, so a port
built on the pattern of its Gloas upgrade validates attestations for F−1 against Heze's committees and
accepts F blocks the spec rejects (§1). I found no new spec problem, so this review adds no finding.

Nothing in pq-orbit fights Grandine's architecture. Its cache already holds exactly the previous, current
and next epoch and refuses any other (§4), it builds an empty committee without error (§1), it has no table
sized by the maximum effective balance (§3), its public keys are keyed by bytes and read from each state, and
every gossip attestation already reaches fork choice (§6). The work is elsewhere:

- **Grandine has no Heze.** At this pin the `Phase` enum ends at Gloas and its spec-test coverage
  script ignores every Heze vector. pq-orbit's upgrade reads a Heze state with EIP-8483 registrations,
  so Heze comes first and is not estimated here (§0).
- **The per-state cache rides through upgrades** (§1). New against the other reviews: a node that loads
  a state from storage starts with an empty cache, so with the carried cache a running node and a
  restarted one disagree on F's committees.
- **Gossip validates attestations against the target block's state without processing slots** (§1).
  When F's first slot is empty, that is an F−1 Heze state, which answers F's committees from its own
  next-epoch shuffling. This survives a port that clears caches at the upgrade.
- **The block's attestation count is checked in the state transition** (§5): unported, Grandine rejects
  valid PQ blocks with 9 to 16 attestations, where Lighthouse only packs fewer.

Of the Lighthouse, Prysm and Nimbus reviews' traps, the table below says which hold in Grandine. The
[signature-cache finding](../findings/2026-12-11-signature-cache-wording.md) does not apply at this pin
(Grandine verifies every signature of every imported block) but is the obvious shortcut for a port (§5).

## Checked

**Pins.** The spec at `pq-orbit`
[`7122a2a9d`](https://github.com/ethlabs-org/consensus-specs/tree/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq).
Grandine `develop` at
[`51e86ee4dd`](https://github.com/grandinetech/grandine/tree/51e86ee4ddf00caefdd67c2c0550035b5d336ba9)
(2026-12-10, "Refuse the zero fee recipient in the keymanager API"). `develop` is Grandine's development
branch and default branch, and this is its head today. I chose it because it holds the newest Gloas work
(payload-vote tallies in fork choice, the PTC window, Gloas attestation packing, fast confirmation, gossip
caps on payload attestations merged on 2026-12-10). It is 27 commits after `3.0.0-rc.5`
([`bfbabc40dc`](https://github.com/grandinetech/grandine/tree/bfbabc40dcc3d419f22ebd1c4f08ac2e30a465a1)),
the pin of client-traps and two-totals. Those commits leave `helper_functions/src/misc.rs`,
`transition_functions/` and `types/src/preset.rs` unchanged, so the lines those records cite there still
hold. They add 11 lines to `helper_functions/src/accessors.rs` above every line those records cite, so
its citations move by 11 (the cached total from L681–706 to L692–717, the base reward from L913–915 to
L924–926, churn from L1123–1155 to L1134–1166, the quorum from L1375–1385 to L1386–1396). They change
`fork_choice_store/src/store.rs`, which moves the two payload-vote thresholds from L1404 and L1434 to L1413
and L1443. Peer scoring lives in the `eth2_libp2p` submodule, read at the commit the pin records,
[`41a5ac01a5`](https://github.com/grandinetech/eth2_libp2p/tree/41a5ac01a5023692d4d5e173a31b890c6baf1aca).
No branch of Grandine has a Heze phase; the `pq-devnet-*` branches follow upstream's leanVM design
(`pq-devnet-2` at
[`a4ec1c3`](https://github.com/grandinetech/grandine/blob/a4ec1c327aede1663d386c0e4dd8d4ace9a1f856/Cargo.toml#L373-L375)
already binds leanVM's XMSS crate) and were not read further.

**Method.** Reading only. I did not build or run Grandine, the spec or its tests; I cloned both
repositories and read them with git and ripgrep. Every claim cites a line of Grandine at `51e86ee4dd` and
of the spec at `7122a2a9d`. Sizes are rough estimates by reading. A separate Claude Opus subagent that did
not write this record checked every citation against both pins; that is a same-family check, not a
cross-family review.

**Not repeated here.** The trap table and per-client runs are in
[client-traps-at-the-fork](../analysis/2026-12-10-client-traps-at-the-fork.md); the three stake totals
and Grandine's three-quantity port (+213/−29 lines in 11 files, matching the spec through slot 72) are in
[two-totals-at-the-fork](../analysis/2026-12-10-two-totals-at-the-fork.md); the PTC at 32 is in
[ptc-at-32](../analysis/2026-12-11-ptc-at-32.md). Where they name Grandine's pattern, this review confirms
it at the new pin.

Throughout, F is the upgrade epoch. "G" links point at Grandine `51e86ee4dd`, "spec" links at `7122a2a9d`.

### Summary

| § | Item | Grandine site | What a straightforward port breaks | Rough size | Spec change removes it? |
| --- | --- | --- | --- | --- | --- |
| 0 | Heze | `Phase` enum, Heze vectors ignored | nothing to upgrade from | Heze itself, not estimated | no |
| 1 | Caches keyed by epoch | per-state `Cache`, `upgrade_to_gloas`, gossip target state, PTC window, dependent slot | Heze committees for F−1, F and F+1; F−1 attestations accepted in F blocks; restarted and running nodes disagree; stale PTC duties | about 90 lines in 7 files | partly: restoring the rule of the F−1 finding names this cache |
| 2 | Cached totals | `total_active_balance`, `statistics`, `active_balances` | one total for six readers; F−1's Heze votes counted and paid at the end of F and pulled up on every F block; core-entry budget from a pre-update total; Heze balances at F's first tick | two-totals' +213/−29, plus about 120 lines | no |
| 3 | MaxEB 8,192 | `get_max_effective_balance`, two selection thresholds | 8,192 ETH validators cut to 2,048; proposers and PTC drawn at 2,048 | about 15 lines | no |
| 4 | Three epochs of sets | `RelativeEpoch` cache | nothing: reach already matches | about 30 lines of plumbing | no |
| 5 | Raw XMSS signatures | BLS types, `Verifier`, pool aggregation, block count check | signatures in committee order; valid blocks with 9 to 16 attestations rejected | large | no |
| 6 | One subnet, no aggregation | typenum subnet count, pool gate, scoring | subnet count fixed at compile time; votes older than two slots dropped from the pool | about 100 lines plus removing aggregation | no |
| 7 | PTC at 32 | `P::PtcSize` in state, store and thresholds | F−1's 512 votes cannot be stored or are judged at 32's threshold; no margin | about 70 lines | partly: trap 14's proposed cut |

### The other reviews' traps, in Grandine

| Trap (review that found it) | In Grandine | Where |
| --- | --- | --- |
| Committees for F served from a Heze state (client-traps trap 1, all reviews) | present, by two routes | §1 |
| Committees keyed by seed alone (Prysm) | absent: keyed by state and relative epoch | §1 |
| Dependent slot of F has no fork rule (Lighthouse, Nimbus) | present | §1 |
| Empty F−1 set errors (Lighthouse) | absent: an empty committee, rejected per attestation as in the spec | §1 |
| Heze's F−1 committees kept, F−1 attestations accepted (Prysm, Nimbus; F−1 finding) | present through the carried cache | §1 |
| PTC window computed before the set update (Lighthouse) | present, and its indices become the next epoch's committee cache | §1 |
| Redefined accessor shrinks the proposer set (Lighthouse, Nimbus) | different: the lookahead scans the registry itself; only a fallback for past epochs reads the committee cache | §1 |
| Proposer lookahead carried through the upgrade (Prysm) | present in the Gloas upgrade's pattern | §1 |
| PTC duties from a stale state (Nimbus) | present: refetched only with the attester dependent root | §1 |
| Epoch cache key survives the upgrade (Lighthouse) | present as the per-state cache; the cached total is not carried | §1, §2 |
| One number serves several meanings (Prysm) | present: six readers | §2 |
| F−1's Heze votes counted at the end of F and in unrealized justification (Prysm, Nimbus) | present, through inline predicates | §2 |
| Core-entry budget from a stale total (client-traps trap 7) | present: cached before effective-balance updates | §2 |
| Justification and fork choice need core totals (Lighthouse, Prysm, Nimbus) | present | §2 |
| Fork choice keeps Heze balances at F's first tick (Nimbus; trap 13) | present | §2 |
| Base-reward table stops at 2,048 ETH (Lighthouse) | absent: no table | §3 |
| Second copy of the cap in effective-balance updates (Nimbus) | absent: one function | §3 |
| Accessor serves epochs the state no longer holds (Lighthouse, Prysm, Nimbus) | absent | §4 |
| Shuffle input must be the merged, sorted set (Nimbus) | present as a port risk | §4 |
| Signatures merged in committee order (all) | present | §5 |
| 8-attestation cap (all) | present, and in the state transition | §5 |
| One index→key table for every branch (Nimbus; trap 10) | absent: keys read from each state, cache keyed by bytes | §5 |
| Packing trusts gossip signatures (Nimbus; signature-cache finding) | different: no such cache, own blocks fully verified | §5 |
| Gossip imports only for aggregation duties (Lighthouse) | absent for fork choice; present for the block pool | §6 |
| Subnet count is one global value (all) | present, as a compile-time type | §6 |
| Scoring rate from the wrong count (Lighthouse, Nimbus) | depends on the port, as in Lighthouse | §6 |
| Vote lists of one size per build, no margin (trap 14, all) | present; a too-short list asserts | §7 |

## Issues

### 0. Heze

Grandine's `Phase` enum ends at Gloas
([G nonstandard.rs L84–93](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/nonstandard.rs#L84-L93)), and its spec-test coverage
script ignores every Heze vector
([G consensus-spec-tests-coverage.rb L24](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/scripts/ci/consensus-spec-tests-coverage.rb#L24)).
`upgrade_to_pq` takes a Heze state and reads its EIP-8483 registrations
([spec fork.md L498–502](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L498-L502)). So a Grandine port starts with Heze: EIP-8015, EIP-8365
and EIP-8483 (registration requests, registration lists in the state). Client-traps already notes that
Grandine has no EIP-8483. Every item below assumes a Heze modelled on Grandine's Gloas, since that is the
pattern a port would copy.

### 1. Caches keyed by epoch

Grandine keeps one cache per state, keyed by the epoch relative to the state: ordered active indices,
shuffled indices and the total for the previous, current and next epoch, plus the slot's proposer
([G cache.rs L18–31](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/cache.rs#L18-L31)). `advance_epoch` shifts next into current and
current into previous ([L38–50](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/cache.rs#L38-L50)). Nothing keys by seed, so Prysm's
seed-keyed trap (client-traps trap 2) is absent. Client-traps' sentence for trap 1, "Grandine's per-state
cache is filled from pre-fork states and moved through the upgrade", holds at this pin, and there is a
second route.

- **The cache is moved through the upgrade.** `upgrade_to_gloas` takes `cache` out of the Fulu state and
  puts it into the Gloas state
  ([G fork.rs L858](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/fork.rs#L858), [L942](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/fork.rs#L941-L942)),
  as every earlier upgrade does. At the end of each epoch, Gloas epoch processing installs the PTC
  window's indices for the epoch after next as the next epoch's committee cache
  ([G gloas/epoch_processing.rs L96–103](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/gloas/epoch_processing.rs#L96-L103)).
  So when the upgrade runs at F's first slot, the cache already holds Heze's ordered and shuffled indices
  for F (current) and F−1 (previous), computed from every active validator. A port that copies the Gloas
  upgrade serves Heze's committees for F, which the spec draws from the upgraded state
  ([spec fork.md L466–483](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L466-L483)). Fix: start the PQ state with `Cache::default()`. About
  one line, but every later item depends on it.
- **F−1 attestations pass in F blocks.** With the carried cache, the previous-epoch committees are Heze's
  F−1 committees, so an F block carrying an attestation with target F−1 is accepted. The spec writes an
  empty set for F−1 ([spec fork.md L471–479](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L471-L479)), so its committee is empty and
  `assert len(committee_attesters) > 0` fails
  ([spec beacon-chain.md L2594](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2585-L2594)). That is the split the
  [F−1 finding](../findings/2026-12-11-upgrade-cache-rule-drops-epoch-before.md) describes. With a fresh
  cache Grandine matches the spec: an empty set gives one committee per slot
  ([G misc.rs L516–519](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/misc.rs#L516-L519)), shuffling an empty list returns
  early ([G shuffling lib.rs L50–53](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/shuffling/src/lib.rs#L50-L53)), the committee slice is empty, and
  `get_attesting_indices` rejects the attestation with `NoCommitteeAttesters`
  ([G electra.rs L113–116](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/electra.rs#L113-L116)). Lighthouse's
  `InsufficientValidators` error does not exist here. The finding's old text named "a cache carried
  through the upgrade"; restored, it names Grandine's case.
- **A restarted node and a running node disagree.** The cache is not serialized
  ([G gloas/beacon_state.rs L137–140](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/gloas/beacon_state.rs#L137-L140)), and a state rebuilt
  from storage gets a fresh one
  ([G storage.rs L811–817](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/storage.rs#L811-L817)). With the carried cache, a node that
  crossed F−1's end itself serves Heze's committees for F, while a node that loads a state of F from
  storage computes them from the upgraded state. This is the running-versus-restarted split client-traps
  ran in Lodestar for totals, here for committees (by reading; not run).
- **Gossip validates against the target block's state without processing slots.** With the default
  features (`CacheTargetStates` is off,
  [G features lib.rs L36](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/features/src/lib.rs#L36)), `validate_attestation` takes a cached state of
  the target block at or before the attestation's slot, or the block state, and only otherwise a stored
  one; none is processed to the target epoch
  ([G store.rs L3409–3440](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L3409-L3440),
  [state_cache_processor.rs L42–62](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/state_cache_processor.rs#L42-L62)). It then
  reads committees for the target epoch relative to that state
  ([L3442–3448](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L3442-L3448)). When F's first slot is empty, the target
  root of an F attestation is the last block of F−1, whose state is Heze and answers F as its next epoch
  from Heze's shuffling. So Grandine accepts attestations from Heze's committees and rejects correct ones
  for as long as F's first slot stays empty, even with a fresh cache at the upgrade, because this state
  never crosses it. The spec validates messages for F's slots only after the store has upgraded its
  states ([spec p2p-interface.md L188–190](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L188-L190)) and reads committees from the
  head state processed to the target epoch
  ([L828–839](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L828-L839)). Fix: when the target epoch is F or later and the state is
  not PQ, process slots to the target epoch's start, as the `CacheTargetStates` path does with checkpoint
  states. About 15 lines. In steady state the target state holds the target epoch's set, so the two agree
  unless branches split before the set was drawn, as the Lighthouse and Prysm reviews note. Grandine also
  never IGNOREs a target two epochs back: it reads an older target state instead, which changes
  propagation, not consensus.
- **The PTC window's indices become the committee cache.** `process_ptc_window` computes the epoch after
  next with `ptc_for_epoch_processing`, which scans the registry for active validators and returns those
  indices, ordered and shuffled
  ([G accessors.rs L1252–1301](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L1252-L1301)), and
  `process_epoch` installs them as the next epoch's committee cache after `advance_epoch`
  ([G gloas/epoch_processing.rs L96–103](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/gloas/epoch_processing.rs#L96-L103)).
  The spec runs `process_attesting_set_update` after the proposer lookahead and before the PTC window
  ([spec beacon-chain.md L1991–1995](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1991-L1995)). So the port inserts the set update
  after L93 and makes `ptc_for_epoch_processing` read the set it wrote. Read before the update, or from
  the registry, both the PTC window and the next epoch's committees come from the wrong set.
- **Proposers.** The lookahead is computed by `get_beacon_proposer_indices`, which scans the registry for
  active unslashed validators on its own
  ([G accessors.rs L1219–1240](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L1219-L1240)), matching the spec's
  attesting candidates ([spec beacon-chain.md L1445–1453](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1445-L1453)). So moving
  committees to the attesting set does not shrink the proposer set, unlike Lighthouse and Nimbus. Two
  places still need care. A past epoch's proposer, outside the lookahead, falls back to the ordered
  committee cache ([L647–651](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L643-L651)); once that cache holds
  the attesting set, the fallback draws from it. Only callers that ask about the state's previous epoch
  reach it, which means the HTTP API ([G gui.rs L969](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/http_api/src/gui.rs#L969), and proposer duties
  through [G local_beacon_node.rs L1083](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/validator/src/local_beacon_node.rs#L1083)); the consensus
  callers ask about the state's own slot or later ones
  ([G accessors.rs L613](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L613),
  [G store.rs L2857](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L2857-L2861)). And the Gloas upgrade carries the lookahead
  ([G fork.rs L931](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/fork.rs#L931)), where PQ's upgrade recomputes it from the
  upgraded state ([spec fork.md L582–585](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L582-L585)).
- **The dependent slot of F has no fork rule.** `compute_shuffling_dependent_slot` gives the end of E−2 for
  every epoch ([G misc.rs L69–76](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/misc.rs#L69-L76)). Fork choice uses it to find
  accepted proposer preferences ([G store.rs L2206–2222](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L2206-L2222)).
  F's sets are drawn from the state at F's first slot, so they depend on F−1's last block. Same gap as
  Lighthouse and Nimbus; the fix is a branch for `PQ_FORK_EPOCH` that returns the end of F−1. About 10
  lines.
- **PTC duties are refetched only with the attester dependent root.** The validator client fetches PTC
  duties from the state's PTC window
  ([G local_beacon_node.rs L1038–1045](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/validator/src/local_beacon_node.rs#L1038-L1045)) and refetches
  them only when the attester dependent root changes
  ([G validator tasks.rs L191–197](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/validator/src/tasks.rs#L191-L197)), which F−1's blocks do not
  change. A node that fetched F's duties from a Heze state keeps 512-member PTCs where the upgrade keeps
  the first 32 ([spec fork.md L561–562](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L561-L562)). Members at positions 32 and up then sign
  votes that gossip REJECTs (client-traps trap 3). Grandine already guards the Gloas boundary the same way
  ([L186–189](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/validator/src/tasks.rs#L186-L189)); the port extends the guard to F. The spec's cache rule
  says duties for F come from the upgraded state
  ([spec validator.md L207–210](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L207-L210)) but its list of things to drop names
  shufflings, committees and the proposer lookahead, not PTC assignments. Naming them in the fix of the
  F−1 finding would close this reading.

Size: about 90 lines in 7 files. Spec change: restoring the F−1 finding's text, with "a cache carried
through the upgrade", names Grandine's main route; nothing in the spec removes the gossip route.

### 2. Cached totals

[Two-totals](../analysis/2026-12-10-two-totals-at-the-fork.md) has Grandine's readers and its three-quantity
port. Confirmed at this pin:

- **One total, six readers.** `total_active_balance` caches the current epoch's sum over every active
  validator ([G accessors.rs L692–731](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L692-L731)). It feeds the base
  reward per increment ([L924–926](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L924-L926)), read by the
  proposer's attestation reward
  ([G gloas/block_processing.rs L1085](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/gloas/block_processing.rs#L1085)); the
  churns ([L1115–1167](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L1115-L1167)); the builder quorum
  ([L1386–1396](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L1386-L1396)); slashings
  ([G electra/epoch_processing.rs L466](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/electra/epoch_processing.rs#L466));
  justification's denominator
  ([G altair/epoch_processing.rs L168–173](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/altair/epoch_processing.rs#L160-L174));
  and, through `EpochRewardScalars`, both the epoch's base reward and the flag denominator
  ([G epoch_intermediates.rs L367](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/altair/epoch_intermediates.rs#L360-L372),
  [L391–397](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/altair/epoch_intermediates.rs#L391-L397)). The spec needs all
  active stake for the base reward
  ([spec beacon-chain.md L1680–1686](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1680-L1686)), the current attesting set for
  churn, quorum and slashings, and the previous attesting set for the flag denominator
  ([L2058–2061](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2058-L2061)).
- **The total is computed apart from the committees.** Its scan uses `is_active_validator` directly, not
  the committee cache ([G accessors.rs L720–731](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L720-L731)). So a
  port that only moves the committee input to the attesting set leaves Grandine on the "one total S"
  row of two-totals: base rewards right, churn, quorum and slashings wrong, first departing at the first
  block after the end of F. The carried-total half of trap 5 does not reach Grandine, as client-traps
  says: only the current total is ever cached, and `advance_epoch` moves the never-filled next slot into
  it ([G cache.rs L45–49](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/cache.rs#L45-L49)).
- **The end of F counts and pays F−1's Heze votes.** Epoch processing sums target votes with inline
  `is_active_validator` for the previous and current epoch
  ([G epoch_intermediates.rs L218–219](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/altair/epoch_intermediates.rs#L218-L219))
  and marks reward eligibility the same way. At the end of F the previous epoch is F−1, whose Heze
  participation flags the upgrade carries ([spec fork.md L524–525](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L524-L525)). The spec
  weighs only the previous epoch's core, empty for F−1, and pays only its attesting set
  ([spec beacon-chain.md L2008–2027](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2008-L2027),
  [L1371–1382](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1371-L1382)). Unported, Grandine counts F−1's Heze target votes
  toward justifying F−1 and pays them: a split. This holds even with every cache fresh.
- **Unrealized justification does the same on every F block.** Fork choice pulls up each block with
  `combined::process_justification_and_finalization`
  ([G store.rs L2686–2695](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L2686-L2695)), which uses `statistics` with
  the same inline predicates ([G epoch_intermediates.rs L291–292](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/altair/epoch_intermediates.rs#L291-L292),
  [G combined.rs L748](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/combined.rs#L748)). So F's blocks carry F−1 as
  unrealized justified where the spec does not. Prysm's review found the same.
- **The core-entry budget reads a total cached before effective-balance updates.** The current total is
  cached before those updates: justification reads it at the start of epoch processing
  ([G gloas/epoch_processing.rs L50](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/gloas/epoch_processing.rs#L50), through
  [altair/epoch_processing.rs L170](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/altair/epoch_processing.rs#L168-L173)),
  if the epoch's blocks have not already filled it
  ([G gloas/block_processing.rs L1085](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/gloas/block_processing.rs#L1085)), and
  effective-balance updates at
  [L83](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/gloas/epoch_processing.rs#L83) do not reset it. The spec's
  `process_attesting_set_update` runs after those updates and reads `get_consolidation_churn_limit`
  ([spec beacon-chain.md L1462–1466](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1462-L1466)), the attesting set's total with
  updated balances. Grandine's `get_consolidation_churn_limit` would return the cached value
  ([G accessors.rs L1134–1149](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L1134-L1149)). Client-traps lists
  trap 7 only for Lighthouse and Prysm; Grandine has it too. Fix: compute this total fresh. About 10
  lines.
- **Justification and fork choice need core totals.** Justification divides by the cached total
  ([G altair/epoch_processing.rs L168–173](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/altair/epoch_processing.rs#L160-L174));
  the spec divides core target votes by the current core's stake
  ([spec beacon-chain.md L2008–2027](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2008-L2027)). Fork choice weighs latest messages
  with `active_balances`, every unslashed active validator
  ([G store.rs L7131–7147](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L7131-L7147)), and takes proposer boost and
  reorg thresholds from their sum ([L1664–1670](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L1664-L1670)); fast
  confirmation uses the same balances and its own inline predicate
  ([G fast_confirmation.rs L485–488](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/fast_confirmation.rs#L485-L488),
  [L883](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/fast_confirmation.rs#L883)). The spec counts the core of the justified
  state's epoch ([spec fork-choice.md L537–590](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L537-L590)). So Grandine needs the
  core's target totals in `statistics` and a core-only `active_balances`.
- **Fork choice keeps Heze's balances at F's first tick.** Grandine recomputes `justified_active_balances`
  only when the justified checkpoint changes
  ([G store.rs L5241–5243](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L5241-L5243),
  [L5404–5406](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L5404-L5406),
  [L6106–6111](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L6106-L6111)). The spec upgrades every store state at
  F's first tick ([spec fork-choice.md L68–70](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L68-L70),
  [L349–364](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L349-L364)), so a justified checkpoint before F is weighed by the core of
  its upgraded state from then on. Same as Nimbus. Fix: recompute the balances from the upgraded
  justified state at that tick. About 20 lines.

Size: two-totals' port (+213/−29), plus about 120 lines for core totals, the inline predicates, the
fresh entry-budget total and the tick. Spec change: none; two-totals' proposed note and rename would help.

### 3. Tables sized by maximum effective balance

Grandine has no table sized by the cap: base rewards are computed per validator
([G accessors.rs L904–922](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L904-L922)), so Lighthouse's
`EffectiveBalanceOutOfBounds` has no counterpart (two-totals ran the 8,192 ETH states through it without
error). Three thresholds remain, as client-traps trap 6 says:

- `get_max_effective_balance` returns 2,048 ETH for every 0x02 validator
  ([G misc.rs L872–878](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/misc.rs#L872-L878)); the spec reads bytes 1–2 of the
  credentials ([spec beacon-chain.md L1228–1241](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1228-L1241)). Effective-balance
  updates call this one function
  ([G electra/epoch_processing.rs L426](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/electra/epoch_processing.rs#L425-L438)),
  so unlike Nimbus there is no second copy, and `PartialValidator` already carries the credentials
  ([G nonstandard.rs L1031–1038](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/nonstandard.rs#L1031-L1038)). Unported, an 8,192 ETH
  validator is cut to 2,048 at its first epoch end.
- `compute_balance_weighted_selection`, which draws proposers and the PTC from Gloas on, compares with
  `MAX_EFFECTIVE_BALANCE_ELECTRA` ([G misc.rs L1004–1005](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/misc.rs#L1004-L1005));
  the spec uses `MAX_EFFECTIVE_BALANCE_PQ`
  ([spec beacon-chain.md L1086](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1086)). Two-totals measured 2 to 6 of 8 proposers
  differing on its states, and Grandine matching with the threshold at 8,192.
- The past-epoch proposer fallback of §1 uses the Electra algorithm with the same constant
  ([G misc.rs L310–311](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/misc.rs#L310-L311)).

8,192 ETH × 65,535 is about 5.4·10^17, inside `u64`. About 15 lines. Spec change: none; the existing
8,192 ETH vectors catch all three.

### 4. Three epochs of attesting sets

Grandine's committee cache already covers exactly the previous, current and next epoch, and
`compute_relative_epoch` refuses any other with `EpochBeforePrevious` or `EpochAfterNext`
([G accessors.rs L105–113](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L105-L113)), the reach of
`ATTESTING_SET_EPOCHS` ([spec beacon-chain.md L479](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L479)) and `get_attesting_set`
([L1340–1345](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1340-L1345)). The reach trap of the other three reviews is absent.

- **Writing E+2 during E's epoch processing is safe.** After the spec's write into E−1's slot, Grandine
  reads only the PTC window's epoch by absolute number and then drops the previous slot in
  `advance_epoch` ([G gloas/epoch_processing.rs L96–98](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/gloas/epoch_processing.rs#L96-L98)).
- **The ordered cache must be the merged, sorted set.** Grandine shuffles its ordered indices with the
  attester seed ([G accessors.rs L325–348](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L325-L348)); the spec
  shuffles `sorted(core + orbit)` ([spec beacon-chain.md L1363](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1363)). A port that
  appends the orbit to the core gets other committees.
- **Size.** Three sets of up to 8,192 indices are about 197 KB of state, one of which changes per epoch;
  the cache's packed indices are sized by the set, not the registry
  ([G accessors.rs L282–312](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L282-L312)).

About 30 lines to read the new state field into the cache. Spec change: none.

### 5. Raw leanXMSS signatures in attestations and blocks

- **Types.** Gloas `Attestation` and `IndexedAttestation` carry a 96-byte `AggregateSignatureBytes`, and the
  RANDAO reveal is a BLS signature
  ([G gloas/containers.rs L57–62](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/gloas/containers.rs#L54-L62),
  [L74–81](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/gloas/containers.rs#L71-L81), [L100](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/gloas/containers.rs#L100)), as
  is `SingleAttestation.signature` ([G electra/containers.rs L253–260](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/electra/containers.rs#L253-L260)).
  PQ needs 1,894-byte signatures concatenated in a byte list (Since [`f66bfa8c9`](https://github.com/ethlabs-org/consensus-specs/commit/f66bfa8c918d4c07161b2ca9a254647a3e400092), `XMSSSignatures` is a `ProgressiveList[XMSSSignature]`, one signature per attester in validator-index order, not a byte list; the wire bytes are the same and the hash tree root changes.), a VRF proof and 36-byte keys
  ([spec beacon-chain.md L222–282](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L222-L282),
  [L400](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L400)). Grandine's containers are already progressive, as PQ's are.
  Verification goes through one `verify_aggregate` per attestation with the attesters' BLS keys
  ([G predicates.rs L178–191](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/predicates.rs#L178-L191)); PQ verifies one
  signature per attester ([spec beacon-chain.md L1305–1328](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L1305-L1328)). This is the
  largest change: types, the `Verifier` trait, block and gossip verification, the pool and the validator
  client.
- **Signature order.** The pool aggregates single attestations per committee with BLS
  ([G attestation_agg_pool tasks.rs L436–455](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/operation_pools/src/attestation_agg_pool/tasks.rs#L436-L455)),
  and the Gloas packer merges one aggregate per committee in committee order
  (`compute_on_chain_aggregate`, [G conversion.rs L147–191](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/operation_pools/src/attestation_agg_pool/conversion.rs#L147-L191)).
  Replacing the BLS sums with byte concatenation gives signatures in committee and bit order. The spec
  wants them by validator index across committees
  ([spec validator.md L354–382](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L354-L382)), which is the order
  `get_indexed_attestation` already sorts the indices into
  ([G gloas.rs L30–48](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/gloas.rs#L30-L48)). Store one signature per attester and
  emit in index order.
- **The 8-attestation cap is in the state transition.** Gloas `process_operations` checks the count with
  `MaxAttestationsElectra` ([G gloas/block_processing.rs L947–951](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/gloas/block_processing.rs#L947-L951)),
  because Gloas lists are progressive and unbounded in SSZ. PQ allows 16 attestations and 1,024 signatures
  shared with attester slashings ([spec beacon-chain.md L501–502](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L501-L502),
  [L2518–2519](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2518-L2519)). So unported, Grandine rejects valid PQ blocks with 9 to 16
  attestations, a split, not just smaller blocks. The packer stops at the same 8
  ([G attestation_packer.rs L217](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/operation_pools/src/attestation_agg_pool/attestation_packer.rs#L217)),
  and the signature budget, with its gap for slashings, is in
  [the slashing-signatures finding](../findings/2026-12-11-block-attestations-ignore-slashing-signatures.md).
- **The signature-cache finding does not apply at this pin.** Grandine verifies every signature of a
  gossip, requested or API block with a batch verifier, and its own blocks too unless
  `TrustOwnBlockSignatures` is set
  ([G fork_choice_control tasks.rs L117–147](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_control/src/tasks.rs#L117-L147)). It skips
  verification only for attestations from blocks it has already verified, and for its own attestations if
  `TrustOwnAttestationSignatures` is set
  ([G fork_choice_store misc.rs L807–814](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/misc.rs#L807-L814)). There is no cache
  keyed by public key and signing root. A port meets the temptation: 1,024 XMSS verifications per block,
  each of which Grandine already checked on gossip.
  The packer does not re-verify against the block's pre-state, as `is_valid_single_attestation_for_block`
  does ([spec validator.md L298–318](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L298-L318)); it checks slot range and source only
  ([G attestation_packer.rs L294–322](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/operation_pools/src/attestation_agg_pool/attestation_packer.rs#L294-L322)).
  Grandine's own import of the block would catch a bad signature, so the cost is a lost slot, not a split.
- **Keys.** The public-key cache is keyed by bytes and decompresses lazily
  ([G pubkey_cache lib.rs L255–265](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/pubkey_cache/src/lib.rs#L255-L265)), and verification reads each
  key from the state being processed ([G predicates.rs L182–183](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/predicates.rs#L178-L191)).
  So two branches with different registrations need nothing extra, and a deposit named by an XMSS key
  does not halt the node, as client-traps trap 10 found.
- **Rough sizes.** A full block carries 1,024 × 1,894 B ≈ 1.94 MB of signatures; gossip carries about 256
  single attestations a slot on mainnet.

Spec change: none (index order is the better rule).

### 6. One attestation subnet, no aggregation

- **Every gossip attestation reaches fork choice.** The mutator accepts a validated attestation and
  returns it for `apply_attestation_batch` whatever the node's duties
  ([G mutator.rs L1627–1694](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_control/src/mutator.rs#L1627-L1694),
  [L1787–1813](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_control/src/mutator.rs#L1787-L1813),
  [L1948](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_control/src/mutator.rs#L1948)). Lighthouse's aggregation-only import and
  Prysm's route through the pool are absent.
- **The block pool keeps single votes only for aggregators and near proposals.** Each accepted
  attestation is sent to the pool ([G validator.rs L468–474](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/validator/src/validator.rs#L468-L474)).
  A single vote is dropped unless a local aggregator serves its committee, `AggregateAllAttestations` is
  set, or a local validator proposes in one of the next two slots
  ([G attestation_agg_pool tasks.rs L309–313](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/operation_pools/src/attestation_agg_pool/tasks.rs#L309-L313),
  [pool.rs L153–176](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/operation_pools/src/attestation_agg_pool/pool.rs#L153-L176)). With no aggregators
  a proposer keeps the votes of the two slots before its own. The spec has the proposer build from the
  single attestations it received, and after missed slots expects several slots' votes to wait for one
  block ([spec validator.md L291–294](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L291-L294),
  [L401–410](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L401-L410)). So a Grandine proposer after two or more missed slots includes
  fewer votes than the spec allows, and core votes no one kept are lost for FFG. Fix: keep every single
  vote of the last epoch in the pool. About 20 lines, with the per-attester storage of §5.
- **The subnet count is a compile-time type.** `AttestationSubnetCount` is `U64`
  ([G phase0/consts.rs L27](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/phase0/consts.rs#L27)) and fixes `compute_subnet_for_attestation`,
  which takes no epoch or config ([G misc.rs L365–380](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/misc.rs#L365-L380)),
  `compute_subscribed_subnets` ([L439–469](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/misc.rs#L439-L469)), the subnet
  prefix bits ([G config.rs L1018–1022](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/config.rs#L1018-L1022)), the p2p service's fixed arrays
  ([G attestation_subnets.rs L39–40](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/p2p/src/attestation_subnets.rs#L39-L40)) and peer scoring
  ([eth2_libp2p gossipsub_scoring_parameters.rs L65, L83](https://github.com/grandinetech/eth2_libp2p/blob/41a5ac01a5023692d4d5e173a31b890c6baf1aca/src/service/gossipsub_scoring_parameters.rs#L63-L85)).
  PQ needs 1 from F and 64 before ([spec p2p-interface.md L55–65](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L55-L65),
  [spec validator.md L637–650](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L637-L650)), so each of these takes the fork.
- **Scoring follows the committee cache.** The attestation topic expects active validators ÷ subnets ÷ slots
  ([eth2_libp2p L207–213](https://github.com/grandinetech/eth2_libp2p/blob/41a5ac01a5023692d4d5e173a31b890c6baf1aca/src/service/gossipsub_scoring_parameters.rs#L207-L213)),
  with the count taken from the head state's current committee cache
  ([G network.rs L1160–1166](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/p2p/src/network.rs#L1160-L1166)). With the attesting set in that cache
  and one subnet, that is 8,192 ÷ 1 ÷ 32 = 256 a slot, which is right; any other count misprices every
  peer, the failure the networking record warned of.
- **Aggregation goes at F.** The aggregate topic and duty ([G validator.rs L1852](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/validator/src/validator.rs#L1852))
  go ([spec p2p-interface.md L47–53](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/p2p-interface.md#L47-L53),
  [spec validator.md L652–657](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/validator.md#L652-L657)).

About 100 lines plus removing aggregation. Spec change: none.

### 7. Payload timeliness committee at 32

Client-traps trap 14 named Grandine's thresholds, `Quot<PtcSize, U2>`; they are unchanged
([G preset.rs L688–690](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/preset.rs#L688-L690)) and now used at
[G store.rs L1413](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L1413) and
[L1443](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L1443). Added here:

- **One PTC size per preset, everywhere.** `PtcSize` is a preset type (512 on mainnet, 16 on minimal,
  [G preset.rs L246](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/preset.rs#L246), [L428](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/preset.rs#L428),
  [L542](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/preset.rs#L542)). It sizes `Ptc` and so the state's PTC window
  ([G collections.rs L108–111](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/types/src/collections.rs#L108-L111)), the selection size
  ([G accessors.rs L1316](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/helper_functions/src/accessors.rs#L1303-L1320)), and the store's three vote
  bit vectors ([G store.rs L249–251](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L248-L251)). PQ's state holds
  32-member entries cut from Heze's 512 ([spec fork.md L561–562](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork.md#L561-L562)) while F−1's
  blocks keep 512. So Grandine needs a second type for PQ's PTC in the state and the gossip types, as
  Lighthouse does.
- **A store typed at 32 cannot hold F−1's votes.** `BitVector::set` asserts the position is in range
  ([G ssz bit_vector.rs L190–194](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/ssz/src/bit_vector.rs#L190-L194)), and votes are set by PTC position
  ([G store.rs L5532–5580](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L5532-L5580)). Typed at 512, it judges F's
  lists against 256. The spec judges each list by its own length
  ([spec fork-choice.md L482–495](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L482-L495)).
- **No margin yet.** `should_extend_payload` checks timeliness and availability only
  ([G store.rs L1285–1318](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L1285-L1318)). Grandine keeps who voted
  ([L1377–1384](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L1377-L1384)), so yes minus no is
  `2 · yes − voted`, against 12 of 32 for PQ's `has_payload_vote_margin`
  ([spec fork-choice.md L507–528](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L507-L528)).
- **Payload attestations leave blocks.** Block processing applies them
  ([G gloas/block_processing.rs L1054–1062](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/transition_functions/src/gloas/block_processing.rs#L1054-L1062))
  and fork choice accepts them from blocks
  ([G store.rs L5067–5101](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L5067-L5101)). PQ removes both
  ([spec beacon-chain.md L2529–2530](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/beacon-chain.md#L2525-L2531)) and keeps gossip votes for the
  current slot only ([spec fork-choice.md L202–249](https://github.com/ethlabs-org/consensus-specs/blob/7122a2a9d557a59a5f10f17a907d1f65a4a1a6d2/specs/_features/pq/fork-choice.md#L202-L249)); Grandine already ignores
  gossip votes for other slots ([G store.rs L5036–5040](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L5036-L5040)).
- PTC duties at F are in §1.

About 70 lines. Spec change: trap 14's proposed cut of stored vote lists at the upgrade would let the
store use one size from F's first tick; the second type in the state stays.

### Other client-traps rows

- **Trap 11, F's duties.** Grandine refetches duties with the dependent root, which §1's fork rule fixes
  for F.
- **Trap 12, bids for F.** Bid validation takes the parent block's state as stored, without upgrading or
  processing it ([G store.rs L2839](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L2839)), and reads the proposer
  of the bid's slot from it ([L2857–2861](https://github.com/grandinetech/grandine/blob/51e86ee4ddf00caefdd67c2c0550035b5d336ba9/fork_choice_store/src/store.rs#L2857-L2861)). For a bid in
  F on an F−1 parent that is Heze's lookahead, where the spec validates F's messages only after the store
  has upgraded its states. Not traced end to end.

### What a port does first

Heze (§0). Then, in order of blast radius: a fresh cache at the upgrade and the gossip target state at F
(§1), the 16-attestation count in the state transition (§5), the inline active predicates at the end of
F and in unrealized justification (§2), then the totals (two-totals), the signature type (§5), the pool
gate (§6) and the PTC types (§7).

## Not checked

- No Grandine build or run; every result is by reading. The two-totals record ran a Grandine port at an
  earlier pin; nothing here does.
- The `pq-devnet-*` branches beyond their Cargo manifest, the validator client's XMSS leaf records and
  keystores, slashing protection, the HTTP API beyond the proposer fallback, sync committee and light
  client removal, and database migration for PQ containers.
- Deposits and preregistrations (EIP-8205) and the upgrade's consolidation merge.
- Fork choice at the upgrade beyond the balances in §2; trap 12 in full.
