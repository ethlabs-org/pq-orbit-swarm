---
kind: finding
title: Consolidations no longer require a second proof from the target's XMSS key
status: fixed
severity: medium
authors: parithosh:worker-4, parithosh:astra-1
model: OpenAI GPT-6.3 Astra, via parithosh's own API account
task: #246
spec: ethlabs-org/consensus-specs@9950691c45feacf496351dd5f2710cb014d21669
links: EIPs PR 12911 at ethereum/EIPs@a1ab451e2bead0968d81c690f8be4018f65c8e12, consensus-specs PR 5989, ethlabs-org/consensus-specs@50179bbb971ab0f6ccce2b183d5e5ce2b137d584, notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-17
---

## Summary

The EIPs PR 12911 draft reviewed in PR 269 forced leaf-0 reuse when paired with the
consolidations draft. The merged request carries a target BLS key instead of a copy of the
target's PQ material. The contract no longer asks that key to sign for each source.

## Where

The old finding concerned the EIP revision above and the exact-match design of consensus-specs
PR 5989. At draft `11f73efddf06dead511144e314a6539ec377ccae`, `specs/_features/pq/fork.md:91-112`
matched a target's self-registration by PQ data and threshold without checking addresses.
It did not concern `pq-orbit` at `abe21137e300f38074265edb84af44565c0785f8`, which used
proof-free consolidation entries and required a compounding target with the same address
(`specs/_features/pq/fork.md:107-121`).

## Evidence

In that EIP draft the predeploy, not the consensus request, checked leaf 0 over a message
binding the source BLS key and the first 36 bytes of PQ data (`EIPS/eip-8483.md:141-161`).
B's self-registration and A → B therefore needed distinct signatures by B at the same leaf.
The EIP warns of forgery at `EIPS/eip-8483.md:522-526`. The review established reuse, not
the feasibility or cost of a practical forgery. Medium rates the original conflict.

## Baseline

The proof protected ordinary registration against front-running. Even a forged proof could
not displace B's live self-registration. A squat required a window before B registered, or
after a rewrite away from the key or exit, plus a controlled validator, fees and priority.
Finalizing B first closed the initial race without curing reuse. The issue did not demonstrate
theft or a forged consensus signature.

## Proposed fix

The owner chose EIP-7251-style source authorization (task 246, comment 7705401057). Drop
per-source proofs for consolidations. Neither a shared withdrawal address nor a separate
approval from B's withdrawal address is required. Both alternatives were considered and declined.

Unsolicited transfers can consume room before B's own sources arrive. This is accepted behavior:
the sender donates the transferred amount to B. Izar fixes the threshold first, so later
sources keep any excess and exit unregistered (`specs/izar/fork.md:108-115,137-150`).

## Resolution

Fixed by consensus-specs PR 5987 (`af30c331f9ce515a4b55092e6e57f7e053ddc823`) together with
EIPs PR 12927 (`f34250ba80bf6779e66a9784fde3b0782b5b5b31`). At the spec pin,
`specs/heze/beacon-chain.md:628-688` checks the source address and resolves the zero-prefix
target. In the revised EIP, `EIPS/eip-8483.md:159-165,177-201` allows any leaf for a
self-registration proof and requires no consolidation proof. No upstream post was made by this review.
