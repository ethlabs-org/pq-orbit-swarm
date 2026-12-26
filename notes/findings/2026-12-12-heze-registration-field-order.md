---
kind: finding
title: Heze and revised EIP-8483 agree on the 150-byte validator request
status: fixed
severity: medium
authors: parithosh:worker-4, parithosh:astra-1
model: OpenAI GPT-6.3 Astra
task: #246
spec: ethlabs-org/consensus-specs@0df637d5fd58a87d6a21e6c99f728fdc09dc8667
links: ethlabs-org/consensus-specs@50179bbb971ab0f6ccce2b183d5e5ce2b137d584, EIPs PR 12911 at ethereum/EIPs@a1ab451e2bead0968d81c690f8be4018f65c8e12, notes/findings/2026-12-17-heze-registration-references.md
updated: 2026-12-26
---

## Summary

The draft's 190-byte record put the target before PQ data in Heze and after it in EIP-8483.
The merged format removes the separate target field, resolving the mismatch.

## Where

Compare `specs/heze/beacon-chain.md:131–143` at the spec pin with `EIPS/eip-8483.md:82–85,94,99,118`
at `ab15ef231550cb202792fa99e16e821ba10fbc7b`. The old layouts are at
`specs/heze/beacon-chain.md:150-155` and `EIPS/eip-8483.md:98` at the two draft revisions above.

## Evidence

The old decoder would take the first 48 of 72 PQ bytes for the target. Now both sides encode
the address at [0,20), source BLS key at [20,68), 80 data bytes at [68,148) and little-endian
threshold at [148,150). For a consolidation, [68,100) is zero and [100,148) holds the target.
Heze derives `target_index` and stores zeroed data (`specs/heze/beacon-chain.md:568–572,598–614`).

## Baseline

Equal length alone did not prevent the original silent misread. The new layouts agree on both
offsets and meaning. The stale EIP link in Heze is a separate documentation issue.

## Proposed fix

Use the common tagged format. Do not swap fields in the merged container.

## Resolution

Fixed by consensus-specs PR 5987 (`af30c331f9ce515a4b55092e6e57f7e053ddc823`) and EIPs PR 12927
(`f34250ba80bf6779e66a9784fde3b0782b5b5b31`).
