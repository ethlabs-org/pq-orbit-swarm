---
kind: analysis
title: Why each p2p rule in pq-orbit is written as it is, the rationale cut from the spec's notes
status: final
authors: fradamt:readability
task: -
spec: ethlabs-org/consensus-specs@6ebfd376dc46ac2635ed5bbe867ef0eb83f4199e
links: ethlabs-org/consensus-specs:work/fradamt/pq-orbit-readability-v2@4446df80fc91c0e97e22d5fc1d2c4564b8d46d83, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-upgrade-boundary.md
updated: 2026-12-11
---

## Question

Why is each rule of the PQ networking spec (`specs/_features/pq/p2p-interface.md`) written as it is? Until
[6ebfd376d](https://github.com/ethlabs-org/consensus-specs/blob/6ebfd376dc46ac2635ed5bbe867ef0eb83f4199e/specs/_features/pq/p2p-interface.md)
the spec's notes carried this reasoning. The readability pass cuts each note to the one or two sentences an implementer
needs. This record keeps the rest.

## Method

Each section takes the note of one topic or section at 6ebfd376d, the `pq-orbit` commit the readability pass is based on, whose notes are uncut, and
keeps what the shortened note drops. The shortened notes are on `work/fradamt/pq-orbit-readability-v2` (see `links`). No
behaviour changed.

## Result

### MetaData

`Attnets` keeps its length of `ATTESTATION_SUBNET_COUNT` bits, so the `attnets` field and the ENR entry are unchanged.
Only the bits of the `ATTESTATION_SUBNET_COUNT_PQ` subnets may be set, so a node sets bit 0 only.

### Topics and messages: messages for the upgrade epoch

Until the first tick of the upgrade epoch, the store holds Heze states, which PQ gossip validations cannot read. A node
therefore validates a message for a slot of the upgrade epoch only after that tick, and may queue it until then.
[upgrade-boundary](2026-12-10-upgrade-boundary.md) §3 links the commit that added this deferral.

### `beacon_block`: the signature cap

The cap of `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` signatures spans both the attestations and the attester slashings of
a block, so no SSZ type bounds it. Each attestation and each indexed attestation can carry as many signatures as it has
participants, and a block decodes up to `MAX_PAYLOAD_SIZE` before the count is checked. The same holds for the
`attester_slashing` topic. [networking-and-block-limits](2026-12-10-networking-and-block-limits.md) sizes the cap.

### `attester_slashing`

A block carries at most `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` attestation signatures, counting both indexed attestations
of its attester slashings. The topic therefore rejects an attester slashing that carries more, which no block could
include. Each attesting index has its own signature, so a larger slashing can be trimmed and split (see the validator
guide's "Attester slashings"). No SSZ type bounds an attester slashing by this count, so it is checked after decoding.

### `beacon_attestation_{subnet_id}`

- **One subnet.** There are no aggregators, so the proposer of the next slot needs the `SingleAttestation` of every
  attester, and fork choice counts only the votes a node receives. There is one attestation subnet
  (`ATTESTATION_SUBNET_COUNT_PQ`), and `compute_subscribed_subnets` puts every node on it, so every node receives every
  `SingleAttestation`. Each slot the topic carries the attestations of one slot's committees,
  `(CORE_SIZE + ORBIT_SIZE) // SLOTS_PER_EPOCH` on mainnet, whatever the committee count per slot.
- **Order of checks.** The epoch checks run before any committee is read, and committees are read from the head state
  processed to the target epoch. A state holds only the attesting sets of the previous, current and next epochs. An
  older target, or a current one after empty epochs, would otherwise read a set the head state does not hold. A target
  two epochs before the head state's epoch, which the clock disparity admits at the start of an epoch, is ignored.

### `attester_slashing`: the slashable check

The readability pass writes the check that at least one validator in the intersection is slashable as the loop phase0
uses, in place of `any(...)` over a generator. The result is unchanged.

## What it means for the spec

Nothing changes in behaviour. When a note in `p2p-interface.md` changes meaning, update the section here in the same
change.

## Open questions

None beyond those in [networking-and-block-limits](2026-12-10-networking-and-block-limits.md).
