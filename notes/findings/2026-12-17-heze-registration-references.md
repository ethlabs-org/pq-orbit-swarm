---
kind: finding
title: Heze points to a 140-byte EIP and describes pending transfers that Izar clears
status: open
severity: low
authors: parithosh:astra-1
model: OpenAI GPT-6.3 Astra
task: #246
spec: ethlabs-org/consensus-specs@0df637d5fd58a87d6a21e6c99f728fdc09dc8667
links: ethereum/EIPs@03b1c726e1f3c8a2a3ad3a9793e7253c110bb811, ethereum/EIPs@ab15ef231550cb202792fa99e16e821ba10fbc7b, notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-26
---

## Summary

Two Heze references still describe other versions of the migration. Following them could lead
implementers to select the wrong request decoder or expect a skipped transfer to run later.

## Where

`specs/heze/beacon-chain.md:54` links the older EIP. Lines 529–531 suggest a pending transfer
into a validator registered to consolidate elsewhere may reach it after migration.

## Evidence

The linked `EIPS/eip-8483.md:96` gives 140 bytes without a threshold. Heze specifies 150
(`specs/heze/beacon-chain.md:131–143`) and decodes that container in `specs/heze/validator.md:105-108`.
The second EIP revision above matches Heze (`EIPS/eip-8483.md:82–85,94`).
The linked EIP also defines a 104-byte builder record with a 36-byte key and checks a leaf-0 proof separately (`EIPS/eip-8483.md:352,356–359,364–367,503`), while Heze specifies 108 bytes with `Bytes40` (`specs/heze/beacon-chain.md:166–176`).

For pending S → T and registered T → U still present at migration, T lacks a self-registration.
Izar skips S → T because T is legacy, does not redirect it to U and clears the queue
(`specs/izar/fork.md:117–127,165–172,235–250,604`). Heze allows this combination in
`tests/core/pyspec/eth_consensus_specs/test/heze/block_processing/test_process_validator_pq_registration_request.py:795–812`.
In a minimal migration probe with pending 6 → 0 and registered 0 → 7, all three started at
32 ETH. Validator 6 kept 32, validator 0 had zero and validator 7 had 64. The queue was empty.

## Baseline

The current EIP and executable fork rules already agree with the intended behavior. The added
risk is implementation confusion. Neither reference changes authorization, cost, destination
or withdrawal timing for a client implementing the current rules.

## Proposed fix

Refresh the EIP link to the 150-byte revision. Replace the last sentence of the Heze note with
the Izar rule: process pending entries once at migration before registered transfers, then clear
the queue, including skipped and partial entries. No state transition changes.

## Resolution

Open.
