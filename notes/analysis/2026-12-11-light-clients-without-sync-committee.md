---
kind: analysis
title: Light clients can follow pq-orbit with no sync committee by checking that 2/3 of the core's stake signed a checkpoint, using the target votes already in blocks; the core drifts about 0.17% of its stake a day (at most about 1.3%), so a client refreshes its 216 KB of core keys once per weak subjectivity period, a raw certificate is 5.0–7.4 MB, a private sample of 128 votes 254 KB and an off-chain proof about 205 KiB, and none of it needs a consensus change, while a rarer sync committee, the PTC or proposer signatures are each dominated
status: final
authors: fradamt:light-clients
task: -
spec: ethlabs-org/consensus-specs@fcf6be6872e91266d3b3d73228f8ffb652668c17
links: ethereum/consensus-specs#5982, ethereum/consensus-specs@ba67f6b06e2bfd082f0b70688c47b55c01b75a63, ethereum/EIPs@94433ac718cc93de3a0cc1ce674c019ccd4d1d5f, notes/analysis/2026-12-10-core-entry-and-churn.md, notes/analysis/2026-12-10-design-overview.md, notes/analysis/2026-12-11-upgrade-epoch-fork-choice-weights.md, notes/analysis/2026-12-11-ptc-at-32.md, notes/analysis/2026-12-10-networking-and-block-limits.md
updated: 2026-12-11
---

## Question

pq-orbit removes sync committees and the Altair light-client protocol, as EIP-8530 does upstream, so light clients
and sync-committee bridges stop at the upgrade. Can anything that is not a sync committee serve them? This record
covers:

- the core as the committee, and whether a client can keep up with it;
- rarer sync committees, or a small subset signing a header;
- core-signed finality checkpoints with raw XMSS signatures;
- the PTC and proposers;
- what upstream `pq` and current research do.

For each, it gives the trust assumption against today's sync committee, the cost per day, the work in spec and
clients, and whether it fits this fork.

## Method

- Read at [`fcf6be687`](https://github.com/ethlabs-org/consensus-specs/tree/fcf6be6872e91266d3b3d73228f8ffb652668c17/specs/_features/pq):
  - `compute_core_indices_and_update_churn` and `process_attesting_set_update`, the core update;
  - `process_justification_and_finalization`, which counts only the core's target votes;
  - `BeaconState.attesting_sets` and `Validator.pubkey`;
  - `compute_ptc`;
  - `weak-subjectivity.md`, and the p2p removal of the light-client topics.
- Read upstream `pq` at [`ba67f6b06`](https://github.com/ethereum/consensus-specs/tree/ba67f6b06e2bfd082f0b70688c47b55c01b75a63/specs/_features/pq):
  the light-client protocol is removed with no successor, and each block carries one `AttestationProof` of up to 1 MiB.
- Read [EIP-8530](https://github.com/ethereum/EIPs/blob/94433ac718cc93de3a0cc1ce674c019ccd4d1d5f/EIPS/eip-8530.md)
  ("Why remove sync committees?"), [EIP-8390](https://eips.ethereum.org/EIPS/eip-8390) (remove the sync committee in
  favour of off-chain ZK proofs of FFG finality) and [EIP-8292](https://eips.ethereum.org/EIPS/eip-8292) (aggregate
  proofs of 185–230 KiB).
- Searched the Eth R&D Discord archive and forkcast for discussion of a PQ light client. Sync-committee rewards and its
  removal are discussed, but no replacement for light clients is.
- [`model.py`](2026-12-11-light-clients-without-sync-committee/model.py) (standard library) computes every number
  below from spec constants and earlier records; its output is
  [`results.txt`](2026-12-11-light-clients-without-sync-committee/results.txt). The inputs:
  - populations, churn and weak subjectivity periods from
    [core-entry-and-churn](2026-12-10-core-entry-and-churn.md);
  - mainnet seat-holder exits from [upgrade-epoch-fork-choice-weights](2026-12-11-upgrade-epoch-fork-choice-weights.md);
  - XMSS verification at 26–43 µs a signature, as measured for client bindings;
  - leanVM's published baseline of 1,300 signatures in a 204.4 KiB proof that verifies in 5.2 ms.

  Sampling and proof sizes are models, not runs. Nothing in the spec was changed.

## Result

**Recommendation: no sync committee of any kind. Specify a "core light client" after the fork, with no consensus
change.** Its update carries:

- a certificate that 2/3 of the core's stake signed a source and target checkpoint, the statement that justifies
  the target on chain;
- a branch from the target's state to `finalized_checkpoint`;
- at handoffs, a branch to `attesting_sets` with keys for new core members.

### The core is not a rotating committee

The core of e+2 is the previous core minus validators that are no longer candidates, plus entrants within a budget
of T/131,072 an epoch plus the balance that left. Ties re-rank the list each epoch but change membership only within
the budget. Only the orbit and the slot committees are redrawn every epoch, and neither carries FFG weight.

| Population | Entry churn a day | Worst case a day (all churn spent on the core) | Weak subjectivity period |
| --- | ---: | ---: | ---: |
| Today's credentials (2,048 cap) | 0.17% of core stake | 1.37% | 4.8 days |
| Hegotá forecast | 0.17% | 1.26% | 5.1 days |
| Plateau | 0.17% | 1.25% | 5.1 days |

On mainnet, today's seat holders left at 8.3 seats a day over 90 days. The weak subjectivity formula already caps
the core's weighted drift at 5% over its churn term, about 6.5% over the whole period. A client that refreshes its
core once per period (about 5 days) therefore keeps about 93% overlap in the worst case, with no per-epoch diffs. After
a longer absence it catches up in hops of one period each, as clients hop 27-hour sync-committee periods today.

### The core's votes are already a certificate, and they are slashable

Every core member attests once an epoch with a raw XMSS signature carried in blocks. The core list and every key are
in the state; keys never change and indices are never reused.

| Population | Signers for 2/3 of core stake (largest first) | Raw certificate | Verification |
| --- | ---: | ---: | ---: |
| Today's credentials | 4,092 | 7.4 MB | 0.11–0.18 s |
| Hegotá forecast | 2,740 | 5.0 MB | 0.07–0.12 s |
| Plateau | 3,245 | 5.9 MB | 0.08–0.14 s |

A conflicting certificate needs 1/3 of the core to cast slashable votes, the same guarantee full nodes get from
finality. Today's 512-member sync committee can sign a fake header at no cost. The client holds 6,144 × 36 B = 216 KB
of keys. Bootstrap is about 3.2 MB of multiproof over the progressive validator list, once. A refresh costs about
9 / 38 / 138 KB for 10 / 50 / 200 new members, with diffs by set, since ties reorder the list.

Head votes come from one slot's committee, so the client is paced by finality (about 12.8 minutes), not by the slot.

### The same statement in three sizes

| Form | Bytes a check | Trust beyond the core | Fits |
| --- | ---: | --- | --- |
| Raw attestations | 5.0–7.4 MB | none | clients that check about once a day; the reference |
| Sample of k core members drawn by stake with the client's private randomness | 254 KB at k = 128 | the sample is unpredictable to the server | clients that follow every epoch |
| Off-chain leanVM or zkVM proof over the listed core keys | about 205 KiB | proof soundness | bridges; native once a later fork aggregates |

With k = 128 and acceptance at 60% of the sample, a fake checkpoint passes with probability 4.8e-10 against an
adversary holding 1/3 of core stake, 3.3e-6 at 40% and 1.3e-2 at 50%. An honest checkpoint fails 4.3% of the time
when only 67% of the core takes part. Only sampled members are slashable, and the client must not resample the same
checkpoint repeatedly. The proof form needs no fork, because the signatures are on chain. Following finality every
epoch costs 1.1 GB a day raw, 56 MB sampled and 45 MB proven, against 135 KB for today's sync committee.

### The alternatives are dominated

| Option | Trust against today's sync committee | Bytes a day: one check / every epoch | Work | This fork? |
| --- | --- | ---: | --- | --- |
| Today's sync committee | majority of 512 sampled from all stake; not slashable | 26 KB / 135 KB | removed | – |
| **Core certificate (raw, sampled or proven)** | 2/3 of the core, slashable (sampled: probabilistic) | 0.35–5.1 MB / 45 MB–1.1 GB | light-client doc, Req/Resp or Beacon API, servers collect core attestations; no consensus change | yes, as a follow-up |
| Sync committee of 512 resampled rarely, signing once an epoch | as today; a long period is a standing target, and members who withdraw hold free keys | 653 KB / 140 MB | state, duty, gossip, block field, reward weights reopened | no |
| Protocol-chosen subset of the core | a sample, public in advance, grindable at the epoch boundary | like the sample | none if defined over existing attestations | only as the sampled form |
| PTC majorities | not slashable, gossip-only; an adversary with 1/3 holds 17 of 32 in 1.6% of slots (118 a day) | about 1.0 MB / 231 MB (32-slot chains) | archive gossip, new rules | no |
| Proposer signatures | longest-chain-like; a private fork fills with adversary proposers | 15 MB (every block) | research (chain density) | no |

The cost of a sync committee was never its handoff (18 KB a period) but its signatures: 970 KB a slot for 512 raw
signatures. A committee that signs rarely costs the client no fewer bytes than sampling the votes the core already
casts, and it adds a consensus change and a duty.

### Upstream and research point the same way

- **Upstream `pq` replaces nothing.** It removes the light-client protocol with no successor.
- **EIP-8530 defers light clients to EIP-8025.** EIP-8025 proves execution validity, not which header is canonical
  (inference), so it does not replace header following on its own.
- **EIP-8390 is the same idea for today's chain.** It replaces the sync committee with off-chain ZK proofs of FFG
  over all validators. On pq-orbit "all FFG voters" is 6,144 validators, few enough to check even raw.
- **Aggregation carries the data model over.** After a later aggregation fork, the client checks one proof of about
  200 KB against the core keys it already holds. On upstream's full validator set, the statement's keys are the whole
  registry (3.6–25 MB) unless the proof also opens them against a committed root.

### The proof form, used early at the application layer

M marks a figure measured by the cited source; m marks one modelled here.

- **What it proves.** The core's existing target votes: (core key, AttestationData signing root) pairs, about 32
  distinct messages an epoch. It needs no duty and no committee. Anyone with a beacon node can prove (light-client
  servers, bridge operators, RPC providers), with no in-protocol incentive, as in EIP-8390. A prover can stop but
  cannot forge.
- **Time.**
  - M: [leanVM @ `b55aa8f`](https://github.com/leanEthereum/leanVM/blob/b55aa8f1cdefcdefc6020d22c4aa1e57ad2dc1cf/README.md)
    proves 1,300 leanXMSS signatures in 0.382 s (M4 Max, CPU only, experimental prover, 2.7 GiB). The proof is
    204.4 KiB and verifies in 5.2 ms. A 2→1 recursion takes 0.118 s.
  - m: 2,740–4,092 signatures take about 1–1.5 s; slower machines take several times longer. One proof an epoch costs
    minutes of CPU a day.
- **Latency** (m): proving adds seconds to finality's roughly 13 minutes.
- **Maturity** (M): leanVM's README says it is "not (yet) production ready", and its parameters are "not the
  definitive parameter set". Formal audits begin in February 2027. A soundness bug misleads only the applications that
  opt in, not consensus. That is why the application layer can adopt it first, though a bridge that holds value
  carries the risk in full.
- **On-chain verification.**
  - Raw XMSS (M, `ethereum/leanxmss-evm-verifier`): 15.1k gas of execution per signature, plus about 30k gas of
    calldata. m: 0.12–0.2 billion gas per update. Infeasible.
  - A leanVM proof: no EVM verifier exists. M: standalone WHIR verifiers cost 1.1–5.6 MGas. m: leanVM's binary-field
    proofs, plus about 3.4 MGas of proof calldata and the core's keys, come to roughly 5–15 MGas per update.
  - Wrapping in Groth16 (about 0.35 MGas) is pairing-based, so it is forgeable in the quantum scenario this fork exists
    for.
- **EIP-4788 and EIP-8390.** On L1, EIP-4788 needs nothing: the EL gets beacon roots from its own CL. EIP-8390 has the
  same architecture over about 1M BLS voters. Here the voters are 6,144, with raw signatures on chain and a
  post-quantum proof system.

### After a move to upstream `pq`

All of this is modelled, from upstream `pq` @ `ba67f6b06`.

**The setting.** Every active validator votes, MaxEB stays at 2,048, and each block carries one STARK over its
attestations. Its statements list every participating key. Raw signatures stay in gossip only, so the raw and sampled
forms disappear, and every client trusts proof soundness, as pq-gasper's consensus does anyway.

**What the client tracks.**

- **The full registry** (about 60 B a validator: 43 / 19 / 6 MB at 700k / 310k / 100k validators), refreshed once per
  weak subjectivity period. The update is then the epoch's 32 block proofs (5.8–7.2 MiB) or one merged proof (about
  250 KiB).
- **Or a proof that also opens keys against the state root**, EIP-8390-style: about 250 KiB, but a heavy prover.
- **Or a client-chosen "virtual core"**: a recursive proof that keeps only the claims of the top 17–20k validators
  (0.6–0.7 MB of keys), counted against total stake. This works after consolidation, when the top validators hold
  77–93% of stake, but not on today's credentials (49%).

**What changes against the core.** The certificate becomes 2/3 of all stake, which is less concentrated. The update
structure, the refresh rule and hop catch-up carry over. At the switch, one handoff update certified by the core hands
over to the new set. Neither side needs a sync committee.

### Following the head each slot

All figures are modelled. Timing is Gloas's: votes are due at 25% of a 12 s slot, PTC votes at 75%.

**Head votes are the natural source.** About 192 core members a slot sign the head in their attestation. A fake head
plus a canonical vote is a double vote, so slashable.

| Head source | Forged with 40% of core stake | Raw a slot | Proved a slot | Ready |
| --- | ---: | ---: | ---: | --- |
| 2/3 of the slot committee's core stake (about 128 signatures) | 8e-14 | 238 KB | about 205 KiB | about 4–5 s |
| Private sample of 32 / 64 of those (accept at 60%) | 8e-3 / 6e-4 a slot | 63 / 127 KB | – | about 4–5 s |
| PTC majority (17 of 32) | holds a majority in 9% of slots; not slashable | 33 KB | about 205 KiB | about 9 s |
| Today's sync committee | 2e-34 | about 0.3 KB | – | about 12–16 s |

- **Latency is not the problem.** Proving 192 signatures takes well under a second.
- **Bytes are.** Following every slot costs 0.2–1.6 GB a day, against about 2 MB today. A proof has a floor of about
  200 KiB, so it helps only when it spans an epoch.
- **The workable mode is head on demand.** The client follows finality each epoch and checks the head when the user
  acts (60–130 KB), with finality confirming it about two epochs later.

**Who needs head latency.** Head-following light-client wallets, for seconds-level confirmations. Trust-minimised
bridges act on finality, and rollups use L1 nodes and EIP-4788 on L1. Upstream `pq` has no head mode either: its votes
reach a block two slots later, under one STARK and the whole registry.

**Is losing it acceptable here?** For an emergency fork: a finality-paced light client, with an optional head check
on demand, is an acceptable reduced guarantee.

## What it means for the spec

Nothing changes in pq-orbit. The light-client document can follow the fork by weeks; light clients pause at the
upgrade, as EIP-8530 already says. A later fork could add a commitment to the core's keys and balances to shrink
refreshes to one branch. That is optional.

## Open questions

- Slashed core members are refilled outside churn, which the weak subjectivity formula does not price. That turnover
  is open, as in core-entry-and-churn.
- The client weights signers by balances in its copy, while justification uses current balances. The gap over a
  refresh window is not quantified.
- A retry policy for sampled certificates under an adaptive server is not modelled. Nor is whether a
  public-randomness sample is enough for bridges, given grinding at the epoch boundary.
- The cost of a zkVM proof of 2,740–4,092 leanXMSS verifications (about 100 Keccak permutations each) was not run.
- Whether light-client libraries (Helios, Lodestar, Nimbus) want a raw XMSS verifier in mobile and WASM builds.
