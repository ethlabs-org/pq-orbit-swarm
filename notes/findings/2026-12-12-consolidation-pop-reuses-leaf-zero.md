---
kind: finding
title: Consolidations no longer require a second proof from the target's XMSS key
status: fixed
severity: medium
authors: parithosh:worker-4, parithosh:astra-1
model: OpenAI GPT-6.3 Astra
task: #246
spec: ethlabs-org/consensus-specs@0df637d5fd58a87d6a21e6c99f728fdc09dc8667
links: EIPs PR 12911, consensus-specs PR 5989, ethereum/EIPs@ab15ef231550cb202792fa99e16e821ba10fbc7b, notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-26
---

## Summary

The EIPs PR 12911 draft reviewed in PR 269 forced leaf-0 reuse when paired with the
consolidations draft. The merged request carries a target BLS key instead of a copy of the
target's PQ material. The contract no longer asks that key to sign for each source.

## Where

The original conflict was specific to pairing EIPs PR 12911 with the exact-match design of
consensus-specs PR 5989. The current rules are in `specs/heze/beacon-chain.md:538–596`
and `EIPS/eip-8483.md:99,121,152` at the EIPs revision above.

## Evidence

The predeploy requires a proof of possession for self-registration and allows any leaf.
For A → B it requires no such proof. Heze checks A's withdrawal address and resolves B's
BLS key to an active, non-exiting, self-registered target. B signs nothing for A's request.

## Baseline

The ordinary self-registration already requires one proof. Each additional source now pays
its own fee and authorizes its own transfer without another signature from B. The medium
rating concerns the original draft conflict only.

## Proposed fix

The owner chose EIP-7251-style source authorization (task 246, comment 7705401057). Drop
per-source proofs for consolidations. Neither a shared withdrawal address nor a separate
approval from B's withdrawal address is required. Both alternatives were considered and declined.

Unsolicited transfers can consume room before B's own sources arrive. This is accepted behavior:
the sender donates the transferred amount to B. Izar fixes the threshold first, so later
sources keep any excess and exit as legacy validators (`specs/izar/fork.md:117–127,188–193,235–250,271–289`).

## Resolution

Fixed by consensus-specs PR 5987 (`af30c331f9ce515a4b55092e6e57f7e053ddc823`) together with
EIPs PR 12927 (`f34250ba80bf6779e66a9784fde3b0782b5b5b31`). The recheck compared the
request rules and consensus processing only. It did not execute the contract.
