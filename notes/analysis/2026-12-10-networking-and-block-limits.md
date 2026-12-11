---
kind: analysis
title: Raw 1,894-byte XMSS votes fit one attestation subnet and a 1,024-signature block cap, if blocks propagate in chunks
status: final
authors: fradamt:distill
task: -
spec: ethlabs-org/consensus-specs@30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8
links: ethlabs-org/consensus-specs@f66bfa8c918d4c07161b2ca9a254647a3e400092, ethlabs-org/consensus-specs@55b1cd6c34f451bc3dd67c121ceb1e6bb2e34495, ethereum/consensus-specs#5982, ethlabs-org/consensus-specs@f90eeb4c2df145e83f3a1eba5ed2a069cece2c55, ethlabs-org/consensus-specs@5fac263895bd28b68420eeada66c3fb91f806e44, ethlabs-org/consensus-specs@294c2a6abaf858f61a2a3f6ab7d87f2dd74c1258, ethlabs-org/consensus-specs@7375a227c76fa2525539797b29e61cf09c8181b7, ethlabs-org/consensus-specs@8e74df4e0d7f069bb8ae4c0bb85d4679b814ab1a, ethlabs-org/consensus-specs@eff8706136a7e0ebebc3be6e9520ce6ab96b5b6e, ethlabs-org/consensus-specs:pq-fast/gloas-min-ring-v3-slashing-budget-trial@46043d44526d68d570a92086598a03ae3093e474, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-10-attesting-set-alternatives.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-core-only-finality.md
updated: 2026-12-11
---

## Question

Without signature aggregation, how do attestations reach every node and the next proposer, and what
bounds a block? Specifically: signature size, votes per slot, the subnet layout, the per-block
signature cap and how attester slashings count against it, the limit on distinct `AttestationData`,
block sizes in the normal and worst case, and whether simulated propagation supports them.

## Method

- **Spec reading** at 30c8fc45e:
  [beacon-chain.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/beacon-chain.md),
  [p2p-interface.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/p2p-interface.md),
  [validator.md](https://github.com/ethlabs-org/consensus-specs/blob/30c8fc45edc4c9e07ed3471fb9f2935dfa9fb8e8/specs/_features/pq/validator.md),
  `presets/*/pq.yaml` and `configs/*.yaml`. Sizes below are computed from the spec's constants.
- **Propagation simulations** (2026-12-09) in Anton Nashatyrev's discrete-event jvm-libp2p simulator
  ([runner](https://github.com/Nashatyrev/jvm-libp2p/blob/b859741455542168cb816b70ccd1e1301ddc0bd5/examples/dc/src/test/kotlin/playground/DcPqAttestationRunnerTest.kt),
  real gossipsub over simulated QUIC links with per-node bandwidth and inter-country latency). 400
  nodes: 40 at 10 Gbit/s, 160 at 500/500 Mbit/s, 40 at 200/100, 27 at 100/50 and **133 (a third) at
  50/15**. Every node received every vote (64 subnets, all subscribed, which carries the same messages
  as one subnet), no aggregates, PTC of 128, gossipsub mesh degree D = 4, the block published in
  16 KiB pieces, votes at 3 s. One run per case; about 4–5 minutes per case on 12 cores.
- **Slashing inclusion** model and pyspec harness from our earlier work (packed equivocation evidence,
  a third of proposers including nothing, 1% or 23% of slots missed, 2^13 attesters).
- **Client code reading** of gossip scoring in Lighthouse, Teku and Prysm (pins in
  [client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md)).

## Result

### What the spec sets

| Item | Value at 30c8fc45e (mainnet; minimal) |
| --- | --- |
| `XMSS_SIGNATURE_SIZE` | 1,894 B: 144-bit leanXMSS, one layer, 2^32 leaves ([`f90eeb4c2`](https://github.com/ethlabs-org/consensus-specs/commit/f90eeb4c2df145e83f3a1eba5ed2a069cece2c55)) |
| `SingleAttestation` | 8 + 8 + 128 + 1,894 = 2,038 B |
| Attesting set | `CORE_SIZE` 6,144 + `ORBIT_SIZE` 2,048 = 8,192, so 256 votes a slot |
| Attestation subnets | `ATTESTATION_SUBNET_COUNT_PQ` = 1; every node is on `beacon_attestation_0` |
| Aggregation | none: no aggregators, no `beacon_aggregate_and_proof` topic |
| `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` | 1,024; 128 on minimal. Counts attestations' set bits plus both indexed attestations of every attester slashing |
| Distinct `AttestationData` per block | `MAX_ATTESTATIONS_ELECTRA` = 8, inherited |
| Attester slashings per block | Since [`55b1cd6c3`](https://github.com/ethlabs-org/consensus-specs/commit/55b1cd6c34f451bc3dd67c121ceb1e6bb2e34495): at most `MAX_ATTESTER_SLASHINGS_PQ` = 64 slashings carrying at most `MAX_ATTESTER_SLASHING_SIGNATURES_PER_BLOCK` = 128 signatures (32 and 64 on minimal), within the 1,024, so attestations keep at least 896. Earlier: `MAX_ATTESTER_SLASHINGS_ELECTRA` = 1, no separate limit |
| Proposer slashings | 16 per block, inherited; their signatures are outside the cap |
| `attester_slashing` gossip | REJECT if both attestations together carry more than 128 indices (1,024 before 55b1cd6c3) |

An attestation in a block carries one signature per attester in validator-index order: since [`f66bfa8c9`](https://github.com/ethlabs-org/consensus-specs/commit/f66bfa8c918d4c07161b2ca9a254647a3e400092) `XMSSSignatures`
is a `ProgressiveList[XMSSSignature]` (before, a byte list of the concatenated signatures). The wire bytes are the same,
since a list of fixed-size elements serializes as their concatenation; hash tree roots change.
The proposer builds one `Attestation` per `AttestationData` from the single attestations it received
(`compute_block_attestations`), re-verifying each in its pre-state.

**The second slashing limit landed on `pq-orbit` at [`55b1cd6c3`](https://github.com/ethlabs-org/consensus-specs/commit/55b1cd6c34f451bc3dd67c121ceb1e6bb2e34495)**, approved by fradamt (decided 2026-12-10). Attester
slashings in a block carry at most `MAX_ATTESTER_SLASHING_SIGNATURES_PER_BLOCK` = 128 of the block's 1,024 signatures,
so attestations keep at least 896, and the `AttesterSlashings` list holds `MAX_ATTESTER_SLASHINGS_PQ` = 64 (64 and 32
on minimal). A new `has_valid_signature_counts(body)` checks both limits; block processing asserts it and
`beacon_block` gossip rejects a block that fails it, so the two cannot disagree. The `attester_slashing` topic rejects
a slashing with more than 128 signatures. validator.md splits evidence at 64 indices a side, and the proposer includes
attester slashings first, within both limits, before attestations take the signatures left. Proposer slashings are
unaffected: their list is bounded only by its SSZ limit. The trial branch that carried the limits,
`pq-fast/gloas-min-ring-v3-slashing-budget-trial`, is now empty.

*Superseded at 55b1cd6c3; as it stood at 30c8fc45e:* one attester slashing of up to 1,024 signatures shared the
single budget with votes, and validator.md split evidence into slashings of at most 512 indices a side.

### Sizes

| Case | Signatures | Signature bytes |
| --- | ---: | ---: |
| Votes a slot on the subnet (unique) | 256 | 0.52 MB as `SingleAttestation`s |
| Normal block (one slot of votes) | 256 | 0.48 MB |
| Block after one missed slot | 512 | 0.97 MB |
| Worst-case block (cap) | 1,024 | 1.94 MB (1.85 MiB) |

Blocks add tens of KB for headers, bits, data, the bid, requests and proposer slashings; in Gloas the
execution payload travels separately. Because no SSZ type bounds the signature count, a node decodes
a block up to `MAX_PAYLOAD_SIZE` (10 MiB) before the count is checked
([`8e74df4e0`](https://github.com/ethlabs-org/consensus-specs/commit/8e74df4e0d7f069bb8ae4c0bb85d4679b814ab1a)).
`XMSSSignatures` has an SSZ limit of `MAX_VALIDATORS_PER_COMMITTEE * MAX_COMMITTEES_PER_SLOT` = 131,072 signatures
(before f66bfa8c9, 2,048 × 64 × 1,894 B, about 248 MB, as bytes), which bounds nothing useful; the 1,024 cap is
checked after decoding.

With the copy factors of earlier gossipsub simulations, a node receives the votes 3.5–4.4 times at
D = 4 and 5.3–9.1 times at D = 8, so 1.8–2.3 MB or 2.8–4.7 MB a slot (inferred). A mainnet node today
takes about 0.66 MB of unique attestation bytes a slot.

Verification is cheap: 26–43 µs a signature in the clients measured, so a full block of 1,024
signatures takes about 27–44 ms on one core.

### Simulated propagation at 1,894 B (measured)

Fast proposer (10 Gbit/s), worst-case block, time for the 50/15 nodes to hold the whole block:

| Attesting set | Cap | Block | 50/15 p50 / p99 / max | Other tiers p99 | 50/15 votes p99 |
| --- | ---: | ---: | --- | --- | ---: |
| 2^13 | 1,024 | 1.94 MB | 1.59 / **2.56** / 2.69 s | 1.70–2.33 s | 3.87 s |
| 2^14 | 1,024 | 1.94 MB | 1.61 / **2.65** / 4.01 s | 1.57–1.73 s | 4.14 s |
| 2^13 | 896 | 1.70 MB | 1.33 / 2.45 / 2.62 s | 1.37–2.66 s | 4.71 s |
| 2^13 | 832 | 1.58 MB | 1.22 / 2.28 / 2.61 s | 1.24–1.64 s | 4.49 s |

Slow proposer (50/15), normal block: every node holds a 0.48 MB block (2^13, 256 signatures) by 2.05 s
p99, but a 0.97 MB block (2^14) only by 4.06 s. Every vote and every PTC vote reached every node in
every case.

What these support, and what they assume:

- **The 1,024 cap passes the 3 s attestation deadline**, with a thin margin. Rerunning Nashatyrev's
  own 1,000-node case on this 400-node population came out about 0.6 s faster, so the full-scale p99 is
  near 3.2 s (inferred).
- **Lower caps do not measurably help**: 896 and 832 move the p99 by less than the run-to-run spread
  (about 0.3 s). So the cap stays at 1,024.
- **Chunked block propagation is assumed.** The simulator published the block in 16 KiB pieces. Sent
  as one gossip message, a 2,000 KiB block took 5.52 s to reach 50/25 nodes in Nashatyrev's 1,000-node
  run, so a point a client developer made on the public Eth R&D Discord (2026-12-08) holds: blocks this
  size need chunked propagation. The spec does not specify it.
- **D = 4** was needed: in an earlier run with a tenth of nodes at 50/15 and 1,556 B signatures, D = 8
  kept the 50/15 uplinks saturated for the whole slot and the 1.6 MB worst-case block arrived at 3.5 s
  p99. D is client configuration, not spec.
- **Slow proposers** below about 25 Mbit/s up should keep their own blocks near 0.5 MB, about 260
  signatures (inferred). At 8,192 attesters that covers a normal block; at 2^14 it would not (the
  choice of set size is in [attesting-set-alternatives](2026-12-10-attesting-set-alternatives.md)).
- Limits: one run per case, one measured slot, no verification or processing time, no loss, churn or
  adversaries, and the one-subnet layout was not simulated separately.

### Why one subnet

Without aggregators, the next proposer needs every `SingleAttestation`, and fork choice counts only
the votes a node receives. So every node with validators must receive every vote, whatever the layout,
and every layout costs such a node the same bytes. The layouts differ in meshes, peer scoring and client
work:

| | 64 subnets, all subscribed | New global topic | One subnet (chosen) |
| --- | --- | --- | --- |
| Node with validators | every vote | every vote | every vote |
| Node without validators | 2 subnets, about 3% of votes | every vote | every vote |
| Meshes | 64, each busy one slot an epoch | 1 | 1 |
| Peer scoring | at small sets half the subnets stay empty, and Teku's mesh-delivery penalty then hits every mesh peer | needs new parameters | existing subnet parameters |
| Client change | back from upstream's 16 subnets to 64, force subscribe-all | a new topic kind | a config value; Prysm's fast-path prototype already runs it |

The owners first chose 64 subnets with subscribe-all (2026-12-08) and replaced it with one subnet on
2026-12-10
([`5fac26389`](https://github.com/ethlabs-org/consensus-specs/commit/5fac263895bd28b68420eeada66c3fb91f806e44)),
reusing upstream's `ATTESTATION_SUBNET_COUNT_PQ` and its subnet functions. Clients must feed their
scoring the attesting-set size, a constant 8,192, not the active validator count; with all active
validators (100k–720k) the formula expects 12–90 times the real traffic.

### Why 1,024 signatures

- **Catch-up.** 1,024 is four slots of 256 votes. In our earlier inclusion model, more slots per block
  speed up recovery after a run of missed or censoring proposers, and the gain saturates at four: a
  5-slot run clears one slot later, and a third of proposers censoring plus 23% missed slots loses no
  votes.
- **Reorgs.** The concern raised at the PQ-CL breakout of 2026-12-08, that a branch with more blocks
  includes more votes and wins, assumes fork choice counts included votes. Here every validating node
  weighs gossiped votes, so the cap does not set reorg thresholds.
- **In signatures, not bytes.** The cap is sized from votes per slot; a byte budget would move the
  catch-up margin with a cryptographic parameter.

### Attester slashings and the cap

- A slashing counts both of its indexed attestations against the 1,024. Each index carries its own
  signature, so any subset of the shared indices, with their signatures, is itself a valid slashing:
  evidence can be trimmed and split, and the smallest slashing is 2 signatures. validator.md keeps
  only shared indices and splits at 64 a side (512 before 55b1cd6c3); gossip REJECTs a slashing no block could carry
  ([`7375a227c`](https://github.com/ethlabs-org/consensus-specs/commit/7375a227c76fa2525539797b29e61cf09c8181b7)),
  checks it after decoding, and runs the cheap checks before signature verification
  ([`eff870613`](https://github.com/ethlabs-org/consensus-specs/commit/eff8706136a7e0ebebc3be6e9520ce6ab96b5b6e)).
- *Before 55b1cd6c3, which caps slashing signatures at 128:* **One slashing can fill a block**, and proposers prefer it, since slashing pays about 3,000 times
  what a vote's signature does. Fork choice still sees every vote on gossip, so heads are unaffected;
  inclusion and justification suffer.
- *Before 55b1cd6c3, which allows 64 slashings a block:* **One slashing a block also bounds the pace.** If equivocators each sign different data, every
  slashing covers one pair. FFG counts only the 6,144-member core, so slashing a third of it takes
  about 2,050 blocks, roughly 7 hours, while the chain counts their FFG votes until each is slashed
  (inferred from the limits).
- Modelled (core-only justification, packed evidence, a third of proposers silent; 1% / 23% of slots
  missed): with no slashing sub-limit, a third of the set is slashed within 8 / 11 slots and 1.90 /
  1.95 of 4 epochs justify late. With 128 slashing signatures and 64 slashings a block it takes 64 / 82
  slots and 0.38 / 0.20 epochs are late. Slower slashing helps justification here, because
  equivocators' votes count until they are slashed. Votes keep at least 896 of the 1,024, three and a
  half slots.

### Alternatives and why they lost

| Alternative | Good at | Killed by | Could come back? |
| --- | --- | --- | --- |
| leanVM aggregation (upstream's design) | small blocks, many signers | not ready for an emergency timeline | yes: it is upstream's path, and the attesting set can grow with it |
| Concatenating aggregators on 16 subnets | upstream's plumbing | an aggregate of raw XMSS signatures compresses nothing; each extra aggregator per committee adds a full copy (at D = 4, 6.5 MB a node a slot with 2 aggregators, 12.6 MB with 4, against 3.0–3.8 MB on one topic, at 512 votes and 1,556 B) | no, without real aggregation |
| 64 subnets, all subscribed | no client change in topic count | nothing gained; empty subnets cost peer score; non-validating nodes see 3% of votes | no |
| A new global topic | one mesh | new topic kind and scoring | no: one subnet gives the same with existing code |
| Caps of 1,536 or 2,048 | more catch-up | blocks of 2.9 or 3.9 MB, beyond the simulated pass (a 4,000 KiB block failed at 9.2 s); no gain past four slots a block | only with faster block propagation |
| Caps of 896 or 832 | smaller blocks | no measurable propagation gain at 1,894 B | yes, as a fallback if devnets show pressure |
| Waggle or announce-and-pull | best simulated broadcast | weeks old, no peer scoring, not in every client | later, for blocks |

## What it means for the spec

- The signature size, one subnet, the 1,024 cap and the gossip rules for slashings are in the spec and
  consistent with the simulations, given chunked block propagation and D = 4.
- The second limit for slashings (128 signatures, 64 slashings) landed at [`55b1cd6c3`](https://github.com/ethlabs-org/consensus-specs/commit/55b1cd6c34f451bc3dd67c121ceb1e6bb2e34495); the modelled pace with it is in
  the bullet above (64 / 82 slots to slash a third of the set).
- The spec's note on `MAX_ATTESTATIONS_ELECTRA` speaks of a block after one missed slot; a block that
  carries four slots of votes has room for only two `AttestationData` per slot.

## Open questions

- Chunked block propagation: who specifies it, and is it ready in every client by the fork?
- Should the spec or client defaults set D = 4 on the attestation and block topics, and a validator
  rule for slow proposers' block size?
- `AttestationData` per block: keep 8, or raise to 32 (our earlier recommendation for four-slot
  blocks; upstream has 16), which needs a PQ `Attestations` type?
- Tighten `XMSSSignatures`' SSZ limit to the cap? Since f66bfa8c9 it is a progressive list, whose root does not
  depend on its limit, so tightening it changes no root; it would only let decoders reject oversized lists earlier.
- Non-validating nodes (RPC, builders, relays) now receive every vote, 0.52 MB a slot. Acceptable?
- Gossipsub IDONTWANT was sent only for messages of 16 KiB or more in the simulation; at 2 KB a vote it
  may matter more. One subnet was not simulated on its own.
