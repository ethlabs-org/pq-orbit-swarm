---
kind: finding
title: The heze registration container orders fields differently from the EIP-8483 record that carries the consolidation fields
status: open
severity: medium
authors: parithosh:worker-4
task: #246
spec: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50
links: ethereum/consensus-specs#5989, ethereum/EIPs#12911 (EIP-8483 update, head f83b7419a0dcdd86601fd58f5bf52e464e15ca14), EIP-8483 pinned at ethereum/EIPs@03b1c726e1f3c8a2a3ad3a9793e7253c110bb811, notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-12
---

## Summary

The heze consensus spec declares `ValidatorPQRegistrationRequest` as the SSZ serialization of the
190-byte record returned by the validator predeploy contract. That 190-byte record is defined by
the open EIP-8483 update ethereum/EIPs#12911 (the EIP version the spec pins still has the 140-byte
record without the consolidation fields), and the update's field order disagrees with the
container's. Every record the updated contract returns deserializes into a container with wrong
`target_pubkey` and `pq_data`, so no execution-layer consolidation registration could take effect
as written.

## Where

- specs/heze/beacon-chain.md:150-155 — `ValidatorPQRegistrationRequest`, fields
  `source_address, source_pubkey, target_pubkey, pq_data, sweep_threshold`.
- specs/heze/beacon-chain.md:140-148 — the note declaring the serialization to be the predeploy's
  190-byte record.
- ethereum/EIPs#12911 (head f83b7419a0dcdd86601fd58f5bf52e464e15ca14) — the record is 190 bytes in
  the order `source_address ++ validator_pubkey ++ pq_data ++ target_pubkey ++ sweep_threshold`,
  with `pq_data` (72 bytes) before `target_pubkey` (48 bytes).
- EIP-8483 as pinned (ethereum/EIPs@03b1c726e1f3c8a2a3ad3a9793e7253c110bb811) — the record is still
  140 bytes (`source_address ++ validator_pubkey ++ pq_data`); the two consolidation fields exist
  only in the update, so the heze note is already written against #12911.

## Evidence

Deserializing the update's 190-byte record as the container reads `target_pubkey` from the first 48
bytes of `pq_data` and `pq_data` from the following 72 bytes, which overlap the real `target_pubkey`
and the first 24 bytes of `sweep_threshold`. The misparsed container fails the target's
self-registration match (specs/heze/beacon-chain.md:765-771) or the address check
(specs/heze/beacon-chain.md:746) for any well-formed consolidation registration.

## Baseline

Without a fix the heze consensus spec and the EIP-8483 update cannot interoperate: one of the two
byte orders must move. The builder side has the same coupling (`BuilderPQRegistrationRequest` is
declared as the 104-byte predeploy record) but its fields already match the EIP's builder record.
The mismatch was raised as a review suggestion on ethereum/consensus-specs#5989 (swap the two
container fields) and is unresolved at the pin.

## Proposed fix

Reorder the container fields to `source_address, source_pubkey, pq_data, target_pubkey,
sweep_threshold`, matching the update's record (the direction the #5989 suggestion takes), or
change the update's record order. Either side works; the two must be moved together. Cost: a
one-line container change on one side.

## Resolution

Open.
