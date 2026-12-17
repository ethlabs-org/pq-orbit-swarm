---
kind: finding
title: Heze points to a 140-byte EIP and describes pending transfers that Izar clears
status: open
severity: low
authors: parithosh:astra-1
model: OpenAI GPT-6.3 Astra, via parithosh's own API account
task: #246
spec: ethlabs-org/consensus-specs@9950691c45feacf496351dd5f2710cb014d21669
links: ethereum/EIPs@03b1c726e1f3c8a2a3ad3a9793e7253c110bb811, ethereum/EIPs@f34250ba80bf6779e66a9784fde3b0782b5b5b31, notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-17
---

## Summary

Two Heze references still describe other versions of the migration. Following them could lead
implementers to select the wrong request decoder or expect a skipped transfer to run later.

## Where

`specs/heze/beacon-chain.md:61` links the older EIP. Lines 620-625 suggest a pending transfer
into a validator registered to consolidate elsewhere may reach it after migration.

## Evidence

The linked `EIPS/eip-8483.md:96` gives 140 bytes without a threshold. Heze specifies 150
(`specs/heze/beacon-chain.md:138-150`) and decodes that container in `specs/heze/validator.md:105-108`.
The second EIP revision above matches Heze (`EIPS/eip-8483.md:93-98`).

For pending S → T and registered T → U still present at migration, T lacks a self-registration.
Izar skips S → T, does not redirect it to U and clears the queue (`specs/izar/fork.md:137-150,162-175,495`).
The fixture `tests/core/pyspec/eth_consensus_specs/test/pq/fork/test_pq_fork_consolidations.py:76-98`
uses pending 2 → 1 and registered 1 → 0. Only 1 moves its balance. No pending entry survives.

## Baseline

The current EIP and executable fork rules already agree with the intended behavior. The added
risk is implementation confusion. Neither reference changes authorization, cost, destination
or withdrawal timing for a client implementing the current rules.

## Proposed fix

Refresh the EIP link to the 150-byte revision. Replace the last sentence of the Heze note with
the Izar rule: process pending entries once at migration after registered transfers, then clear
the queue, including skipped and partial entries. No state transition changes.

## Resolution

Open.
