---
kind: analysis
title: Why each part of pq-orbit's honest validator guide is written as it is, the rationale cut from the spec
status: final
authors: fradamt:readability
task: -
spec: ethlabs-org/consensus-specs@6ebfd376dc46ac2635ed5bbe867ef0eb83f4199e
links: ethlabs-org/consensus-specs:work/fradamt/pq-orbit-readability-v2@4446df80fc91c0e97e22d5fc1d2c4564b8d46d83, notes/analysis/2026-12-10-client-traps-at-the-fork.md, notes/analysis/2026-12-10-networking-and-block-limits.md, notes/analysis/2026-12-10-upgrade-boundary.md
updated: 2026-12-11
---

## Question

Why is each part of the PQ honest validator guide (`specs/_features/pq/validator.md`) written as it is? Until
[6ebfd376d](https://github.com/ethlabs-org/consensus-specs/blob/6ebfd376dc46ac2635ed5bbe867ef0eb83f4199e/specs/_features/pq/validator.md)
the guide's prose carried this reasoning. The readability pass cuts it to what a validator client needs. This record
keeps the rest.

## Method

Each section takes the text of one section at 6ebfd376d, the `pq-orbit` commit the readability pass is based on, whose notes are uncut, and keeps
what the shortened text drops. The shortened guide is on `work/fradamt/pq-orbit-readability-v2` (see `links`). No behaviour
changed.

## Result

### VRF tree

- The VRF seed is independent of the validator's XMSS private key.
- A validator's VRF root cannot be changed. The validator must keep its VRF seed for as long as it validates, and take
  it along when it moves to another client. A tree derived from any other seed has a different root, so its proofs fail
  verification and the validator's blocks are invalid.
- The leaf at index `slot` commits to the secret `compute_vrf_secret(vrf_seed, slot)`. The VRF proof for a slot is the
  secret followed by the leaf's Merkle branch. The branch holds only commitments, so it reveals no other secret.
- The tree is fixed in advance, so a validator cannot grind its proofs, and nobody can predict them before they are
  revealed.

### Validator assignments

- **The upgrade changes duties already computed.** The upgrade empties the attesting set of the epoch before it, and
  changes those of the upgrade epoch and the next after their seeds are fixed. A client must drop every shuffling,
  committee and proposer lookahead it computed for any of these epochs before the upgrade, whatever key it cached them
  under (the seed, the epoch and decision root, or a cache carried through the upgrade), and compute them again from the
  upgraded state. After the upgrade, no attestation whose target is before the upgrade epoch is included in a block. The
  PTC window is carried over. [client-traps-at-the-fork](2026-12-10-client-traps-at-the-fork.md) lists the client caches
  this catches.
- **Proposers of the upgrade epoch.** The upgrade draws them again, from the validators registered at its start. A
  validator therefore learns whether it proposes in that epoch only near the end of the epoch before, by processing its
  head state through `upgrade_to_pq`, and again if that head changes.
- **Outside the attesting set.** A registered validator outside the core is drawn into the orbit from time to time with
  no action of its own, so its client should keep running. It can be slashed for what it signs, as an attesting
  validator can.

### Attestations and `compute_block_attestations`

- The proposer builds one `Attestation` for each `AttestationData`, with a bit for each attester in committee order and
  the signatures in the order of the attesters' indices. It keeps the first single attestation of each attester for each
  data, skips one whose committee index is out of range, whose attester is not in its committee, or whose signature does
  not verify in the block's pre-state, and stops at the per-block limits.
- Signatures are verified again against the block's pre-state because gossip checked each one against another state,
  and another branch can give other committees or public keys.
- The readability pass splits the function into `is_valid_single_attestation_for_block`, `group_single_attestations` and
  `compute_attestation_from_group`, with the same result.

### Depositing after the upgrade

- A deposit whose key a validator already holds tops up that validator; any other creates a validator with that key,
  whatever the amount, activated as before the upgrade once it holds `MIN_ACTIVATION_BALANCE`.
- A deposit with `0x00` credentials for a new validator is dropped, hence the `0x01` or `0x02` prefix.
- Without a preregistration, a depositor should at least send its deposit privately, so that it is not copied first.
- Until the deposit, a deposit for the key is discarded unless its withdrawal credentials and VRF root match the
  binding. A binding is not stored if a validator already holds the key or it is in a pending deposit.
- Anyone can resubmit an expired binding, so a validator that wants other credentials or another VRF root uses a new key.

### Ordering single attestations for a block

After missed slots, the single attestations of several slots wait for one block and can exceed the limits. A signature
costs the same block space whatever it earns, so the proposer orders single attestations by the reward they bring:

1. Single attestations that earn their attester no new flag for the data's target epoch earn nothing, so the proposer
   leaves them out.
2. The previous slot's come first, since only they earn the head flag. Then come those still timely for the source flag,
   then the rest, those with a target in the previous epoch first, since they all leave the includable range at the next
   epoch boundary.
3. Within a slot, data with more attesters comes first, so the attestation limit leaves out the fewest signatures.

### Attester slashings

A block carries at most `MAX_ATTESTATION_SIGNATURES_PER_BLOCK` attestation signatures, counting both indexed
attestations of each attester slashing, and the `attester_slashing` topic rejects a slashing with more. Splitting the
shared indices into slashings of at most `MAX_ATTESTATION_SIGNATURES_PER_BLOCK // 2` indices each lets later blocks
include them one by one. [networking-and-block-limits](2026-12-10-networking-and-block-limits.md) sizes the cap.

## What it means for the spec

Nothing changes in behaviour. When the guide changes meaning, update the section here in the same change.

## Open questions

None.
