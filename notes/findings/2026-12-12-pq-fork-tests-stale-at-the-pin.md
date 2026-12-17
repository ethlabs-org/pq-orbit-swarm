---
kind: finding
title: The updated fork fixtures still cover both a successful transfer and a late target at Izar
status: fixed
severity: low
authors: parithosh:worker-4, parithosh:astra-1
model: OpenAI GPT-6.3 Astra, via parithosh's own API account
task: #246
spec: ethlabs-org/consensus-specs@9950691c45feacf496351dd5f2710cb014d21669
links: ethlabs-org/consensus-specs@05eaf56ecde3e42010e1331a101acd3481f97f50, notes/analysis/2026-12-12-heze-pq-registration-request-rules.md
updated: 2026-12-17
---

## Summary

The original draft's fork fixtures omitted the target index or used a removed prefix. The
51 failures reported in PR 269 belong to that draft. The merged fixtures use the new layout.

## Where

Paths below are relative to `tests/core/pyspec/eth_consensus_specs/test/` at the spec pin.
`helpers/pq/upgrade.py:21-29` takes Heze through Izar before PQ. The fixture in
`pq/fork/test_pq_fork_consolidations.py:30-39` sets the target index, threshold and slot.

## Evidence

In `pq/fork/test_pq_fork_consolidations.py:76-98`, 1 → 0 succeeds while 4 → 3 fails because
3's write is late. The target at 0 has 64 ETH, source 1 has zero and 4 keeps 32 ETH.
Lines 128-149 check a partial pending transfer and no replay. Separately,
`heze/block_processing/test_process_validator_pq_registration_request.py:138-150` checks
that identical resubmission updates the slot.

## Baseline

The fork fixture sets the late slot directly. The cases provide separate evidence for the
write and the filter, not an end-to-end resubmission run. This recheck read the fixtures only.

## Proposed fix

Keep the explicit target and both finality outcomes as the wire format evolves.

## Resolution

Fixed on the draft by `50179bbb971ab0f6ccce2b183d5e5ce2b137d584`. The branch owner reported
1,356 PQ minimal tests passed there. The pre-consolidation fixture problem remains fixed at
the merged pin. The historical count does not describe this revision.
